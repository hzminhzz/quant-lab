#!/usr/bin/env python3
"""Stateless compute runner and content-addressed dataset slice staging."""

from __future__ import annotations

import argparse
import dataclasses
import hashlib
import json
import math
import os
import re
import shutil
import subprocess
import sys
import tarfile
import tempfile
import time
import uuid
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

DEFAULT_COLAB_BIN = os.environ.get("COLAB_BIN", "/home/quant/.local/bin/colab")
DEFAULT_BACKEND = "colab"
DEFAULT_HIGH_MEM = True
FORBIDDEN_PATH_PARTS = frozenset({"holdout", "private"})
EXCLUDED_CODE_PARTS = frozenset({".git", ".venv", "__pycache__", ".pytest_cache", ".ruff_cache"})
MANIFEST_FILENAME = "slice_manifest.json"
TIER1_RECEIPT_LOG = "tier1_sweep_receipts.jsonl"
SWEEP_METRICS_FILENAME = "sweep_metrics.json"
VALID_SPLITS = frozenset({"train", "exploratory"})


def _assert_safe_path(path: Path, *, role: str = "slice") -> Path:
    """Reject any path containing holdout or private components."""
    for candidate in (path, path.resolve()):
        lower_parts = {part.lower() for part in candidate.parts}
        if lower_parts & FORBIDDEN_PATH_PARTS:
            raise ValueError(f"FORBIDDEN_SLICE_PATH:{role}:{candidate}")
        for part in lower_parts:
            if "holdout" in part or "private" in part:
                raise ValueError(f"FORBIDDEN_SLICE_PATH:{role}:{candidate}")
    return path.resolve()


def _sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def _sanitize_name(name: str) -> str:
    cleaned = re.sub(r"[^a-zA-Z0-9_-]+", "-", name).strip("-")
    return cleaned[:40] or "job"


@dataclasses.dataclass(frozen=True)
class DatasetSliceSpec:
    dataset_id: str
    source_path: Path
    generation_digest: str | None = None
    glob_pattern: str = "*.parquet"
    max_files: int | None = None

    def __post_init__(self) -> None:
        object.__setattr__(self, "source_path", Path(self.source_path))
        _assert_safe_path(self.source_path, role=f"dataset:{self.dataset_id}")

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> DatasetSliceSpec:
        return cls(
            dataset_id=str(data["dataset_id"]),
            source_path=Path(data["source_path"]),
            generation_digest=data.get("generation_digest"),
            glob_pattern=str(data.get("glob_pattern", "*.parquet")),
            max_files=int(data["max_files"]) if data.get("max_files") is not None else None,
        )


def build_slice_manifest(spec: DatasetSliceSpec) -> dict[str, Any]:
    """Enumerate files for a DatasetSliceSpec and compute deterministic SHA-256 digests."""
    resolved = _assert_safe_path(spec.source_path, role=f"dataset:{spec.dataset_id}")
    if not resolved.exists():
        raise FileNotFoundError(f"SLICE_SOURCE_MISSING:{resolved}")

    if resolved.is_file():
        files = [(resolved.name, resolved)]
    else:
        matched = sorted(p for p in resolved.rglob(spec.glob_pattern) if p.is_file())
        if spec.max_files is not None:
            matched = matched[: spec.max_files]
        files = [(p.relative_to(resolved).as_posix(), p) for p in matched]

    if not files:
        raise ValueError(f"EMPTY_SLICE:{resolved}:{spec.glob_pattern}")

    entries = [
        {"rel_path": rel, "sha256": _sha256_file(path), "size_bytes": path.stat().st_size}
        for rel, path in files
    ]
    canonical = json.dumps(entries, sort_keys=True, separators=(",", ":")).encode("utf-8")
    slice_sha256 = hashlib.sha256(canonical).hexdigest()

    if spec.generation_digest is not None and slice_sha256 != spec.generation_digest:
        raise ValueError(
            f"SLICE_DIGEST_MISMATCH:{spec.dataset_id}:expected={spec.generation_digest},got={slice_sha256}"
        )

    return {
        "dataset_id": spec.dataset_id,
        "slice_sha256": slice_sha256,
        "files": entries,
    }


def verify_slice_manifest(root: Path, manifest: dict[str, Any]) -> None:
    """Fail closed if any file in the staged slice is missing or modified."""
    dataset_id = str(manifest.get("dataset_id", "unknown"))
    expected_entries = manifest.get("files")
    if not isinstance(expected_entries, list) or not expected_entries:
        raise ValueError(f"SLICE_DIGEST_MISMATCH:{dataset_id}:invalid_manifest")

    actual_entries: list[dict[str, Any]] = []
    for entry in expected_entries:
        rel = str(entry["rel_path"])
        target = (root / rel).resolve()
        if not str(target).startswith(str(root.resolve()) + os.sep) and target != root.resolve():
            raise ValueError(f"SLICE_DIGEST_MISMATCH:{dataset_id}:path_escape:{rel}")
        if not target.is_file():
            raise ValueError(f"SLICE_DIGEST_MISMATCH:{dataset_id}:missing:{rel}")
        digest = _sha256_file(target)
        size = target.stat().st_size
        if digest != entry["sha256"] or size != entry["size_bytes"]:
            raise ValueError(f"SLICE_DIGEST_MISMATCH:{dataset_id}:corrupted:{rel}")
        actual_entries.append({"rel_path": rel, "sha256": digest, "size_bytes": size})

    canonical = json.dumps(actual_entries, sort_keys=True, separators=(",", ":")).encode("utf-8")
    actual_sha = hashlib.sha256(canonical).hexdigest()
    if actual_sha != manifest.get("slice_sha256"):
        raise ValueError(f"SLICE_DIGEST_MISMATCH:{dataset_id}:root_digest")


@dataclasses.dataclass
class JobSpec:
    job_id: str
    command: list[str]
    code_paths: list[str]
    dataset_slices: list[DatasetSliceSpec]
    output_dir: str
    market: str | None = None
    contract: str | None = None
    split: str = "train"
    gpu: str | None = None
    high_mem: bool = DEFAULT_HIGH_MEM
    session_pool: str | None = None
    timeout_s: int = 600
    pip_packages: list[str] = dataclasses.field(default_factory=list)
    n_cells: int = 1
    k_eff_tier1: float | None = None
    registry_db: str | None = None

    def __post_init__(self) -> None:
        if (self.market or "").strip() and (self.contract or "").strip():
            raise ValueError("JOBSPEC_CONFLICT: specify either 'market' or 'contract', not both")
        if self.split not in VALID_SPLITS:
            raise ValueError(f"INVALID_SPLIT:{self.split}: expected one of {sorted(VALID_SPLITS)}")
        if type(self.n_cells) is not int or self.n_cells < 1:
            raise ValueError(f"INVALID_N_CELLS:{self.n_cells}: must be int >= 1")
        if self.k_eff_tier1 is not None:
            kf = float(self.k_eff_tier1)
            if not math.isfinite(kf) or kf < 0.0 or kf > float(self.n_cells) + 1e-9:
                raise ValueError(f"INVALID_K_EFF_TIER1:{kf}: must lie in [0, {self.n_cells}]")

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> JobSpec:
        return cls(
            job_id=str(data["job_id"]),
            command=[str(x) for x in data["command"]],
            code_paths=[str(x) for x in data.get("code_paths", [])],
            dataset_slices=[DatasetSliceSpec.from_dict(s) for s in data.get("dataset_slices", [])],
            output_dir=str(data["output_dir"]),
            market=str(data["market"]) if data.get("market") is not None else None,
            contract=str(data["contract"]) if data.get("contract") is not None else None,
            split=str(data.get("split", "train")),
            gpu=data.get("gpu"),
            high_mem=bool(data.get("high_mem", DEFAULT_HIGH_MEM)),
            session_pool=data.get("session_pool"),
            timeout_s=int(data.get("timeout_s", 600)),
            pip_packages=[str(p) for p in data.get("pip_packages", [])],
            n_cells=int(data.get("n_cells", 1)),
            k_eff_tier1=(
                float(data["k_eff_tier1"]) if data.get("k_eff_tier1") is not None else None
            ),
            registry_db=str(data["registry_db"]) if data.get("registry_db") is not None else None,
        )

    @classmethod
    def from_json(cls, path: Path) -> JobSpec:
        return cls.from_dict(json.loads(path.read_text(encoding="utf-8")))


def _fence_train_parquet(source_path: Path, val_start_iso: str, dest_dir: Path) -> Path:
    """Filter a verified exploratory Parquet strictly below ``val_start`` for Tier-1."""
    import polars as pl

    cutoff = datetime.fromisoformat(val_start_iso)
    cutoff_utc = cutoff.astimezone(UTC) if cutoff.tzinfo is not None else cutoff.replace(tzinfo=UTC)
    lf = pl.scan_parquet(source_path)
    ts_dtype = lf.collect_schema()["timestamp"]
    cutoff_lit = cutoff_utc.replace(tzinfo=None) if getattr(ts_dtype, "time_zone", None) is None else cutoff_utc
    filtered = lf.filter(pl.col("timestamp") < cutoff_lit).collect()
    if filtered.height == 0:
        raise ValueError(f"EMPTY_TRAIN_SLICE:{source_path}:val_start={val_start_iso}")
    dest_dir.mkdir(parents=True, exist_ok=True)
    out_path = dest_dir / source_path.name
    filtered.write_parquet(out_path)
    return out_path


def _resolve_job_context(
    spec: JobSpec, repo_root: Path, *, work_dir: Path | None = None
) -> tuple[list[DatasetSliceSpec], dict[str, str]]:
    """Resolve explicit dataset_slices plus MarketSnapshot metadata for sweep receipts."""
    slices = list(spec.dataset_slices)
    selector = (spec.market or spec.contract or "").strip()
    if not selector:
        return slices, {}

    try:
        from warden.snapshot import resolve_market_snapshot
    except ModuleNotFoundError:
        src_dir = str((repo_root / "src").resolve())
        if src_dir not in sys.path:
            sys.path.insert(0, src_dir)
        from warden.snapshot import resolve_market_snapshot

    snap = resolve_market_snapshot(selector, repo_root=repo_root)
    source_path = (repo_root / snap.exploratory_data_path).resolve()
    _assert_safe_path(source_path, role=f"snapshot:{snap.contract_id}")
    if not source_path.is_file():
        raise FileNotFoundError(f"SNAPSHOT_DATA_MISSING:{snap.contract_id}:{source_path}")
    if snap.data_snapshot_sha256:
        actual = _sha256_file(source_path)
        if actual != snap.data_snapshot_sha256:
            raise ValueError(
                f"SNAPSHOT_SHA256_MISMATCH:{snap.contract_id}:expected={snap.data_snapshot_sha256},got={actual}"
            )

    if spec.split == "train" and snap.val_start:
        base_dir = work_dir or Path(tempfile.mkdtemp(prefix="ql-fenced-"))
        staged_path = _fence_train_parquet(
            source_path, snap.val_start, base_dir / f"fenced_{snap.contract_id}"
        )
    else:
        staged_path = source_path

    if snap.contract_id not in {s.dataset_id for s in slices}:
        slices.append(DatasetSliceSpec(dataset_id=snap.contract_id, source_path=staged_path))
    meta = {
        "contract_id": str(snap.contract_id),
        "selection_group_id": str(snap.selection_group_id or f"{snap.asset_class}:{snap.frequency}"),
        "dataset_sha256": str(snap.data_snapshot_sha256 or _sha256_file(source_path)),
    }
    return slices, meta


def _resolve_job_slices(
    spec: JobSpec, repo_root: Path, *, work_dir: Path | None = None
) -> list[DatasetSliceSpec]:
    """Resolve explicit dataset_slices plus any ``market`` or ``contract`` MarketSnapshot."""
    slices, _ = _resolve_job_context(spec, repo_root, work_dir=work_dir)
    return slices


def _code_and_command_sha256(repo_root: Path, code_paths: list[str], command: list[str]) -> str:
    """Deterministic SHA-256 over ALL staged code files AND exact CLI command arguments.

    Binding both code bytes and command arguments ensures two runs of the same script
    with different CLI flags (e.g. ``--seed 1`` vs ``--seed 2``) never collide.
    """
    entries: list[list[str]] = []
    for raw in sorted(code_paths):
        src = (repo_root / raw).resolve()
        _assert_safe_path(src, role="code")
        if src.is_file():
            entries.append([Path(raw).as_posix(), _sha256_file(src)])
        elif src.is_dir():
            for item in sorted(src.rglob("*")):
                if any(part in EXCLUDED_CODE_PARTS for part in item.parts):
                    continue
                if item.is_file():
                    _assert_safe_path(item, role="code")
                    rel = (Path(raw) / item.relative_to(src)).as_posix()
                    entries.append([rel, _sha256_file(item)])
    payload = {"code": entries, "command": list(command)}
    return hashlib.sha256(
        json.dumps(payload, sort_keys=True, separators=(",", ":")).encode("utf-8")
    ).hexdigest()


def _effective_rank_from_matrix(matrix_raw: Any) -> float | None:
    """Compute correlation-adjusted effective trials via native ``ml4t-diagnostic``."""
    import numpy as np
    from ml4t.diagnostic.evaluation.stats import deflated_sharpe_ratio

    mat = np.asarray(matrix_raw, dtype=float)
    if mat.ndim != 2 or mat.shape[0] < 5 or mat.shape[1] < 1 or not np.isfinite(mat).all():
        return None
    valid_cols = np.std(mat, axis=0, ddof=1) > 1e-12
    n_valid = int(np.sum(valid_cols))
    if n_valid == 0:
        return None
    if n_valid == 1:
        return 1.0
    valid_mat = mat[:, valid_cols]
    res = deflated_sharpe_ratio(
        valid_mat,
        periods_per_year=252,
        correlation_method="effective_rank",
    )
    return float(res.n_trials_effective)


def _write_receipt_exclusive(path: Path, payload_bytes: bytes) -> None:
    """Write an immutable per-sweep receipt via ``O_EXCL``; never overwrite differing bytes."""
    flags = os.O_WRONLY | os.O_CREAT | os.O_EXCL
    try:
        fd = os.open(path, flags, 0o644)
    except FileExistsError as exc:
        if path.read_bytes() == payload_bytes:
            return
        raise FileExistsError(
            f"Tier-1 receipt {path} already exists with different bytes; receipts are append-only"
        ) from exc
    try:
        with os.fdopen(fd, "wb") as handle:
            handle.write(payload_bytes)
            handle.flush()
            os.fsync(handle.fileno())
    except BaseException:
        path.unlink(missing_ok=True)
        raise


def _emit_tier1_sweep_receipt(
    *,
    spec: JobSpec,
    backend: str,
    out_dir: Path,
    slice_digests: dict[str, str],
    exit_code: int,
    repo_root: Path,
    snapshot_meta: dict[str, str],
) -> dict[str, Any]:
    """Emit append-only Tier-1 sweep receipt files and optionally persist under mutation_lease."""
    n_cells = int(spec.n_cells)
    k_eff = spec.k_eff_tier1

    metrics_file = out_dir / SWEEP_METRICS_FILENAME
    if metrics_file.is_file():
        try:
            sweep_doc = json.loads(metrics_file.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            sweep_doc = {}
        if isinstance(sweep_doc, dict):
            if sweep_doc.get("n_cells") is not None:
                n_cells = max(n_cells, int(sweep_doc["n_cells"]))
            if "returns_matrix" in sweep_doc:
                eff = _effective_rank_from_matrix(sweep_doc["returns_matrix"])
                if eff is not None:
                    k_eff = eff
            elif sweep_doc.get("k_eff_tier1") is not None:
                k_eff = float(sweep_doc["k_eff_tier1"])

    if k_eff is None:
        k_eff = min(float(n_cells), max(1.0, math.sqrt(float(n_cells))))
    k_eff = min(float(n_cells), max(0.0, float(k_eff)))

    raw_cid = snapshot_meta.get("contract_id") or (
        next(iter(sorted(slice_digests))) if slice_digests else "TIER1_UNBOUND"
    )
    contract_id = re.sub(r"[^A-Za-z0-9_-]+", "_", str(raw_cid)).strip("_") or "TIER1_UNBOUND"
    selection_group_id = snapshot_meta.get("selection_group_id") or f"TIER1:{contract_id}"
    dataset_sha256 = snapshot_meta.get("dataset_sha256") or hashlib.sha256(
        json.dumps(slice_digests, sort_keys=True, separators=(",", ":")).encode("utf-8")
    ).hexdigest()
    code_sha256 = _code_and_command_sha256(repo_root, spec.code_paths, spec.command)

    sweep_id = "SWP-" + hashlib.sha256(
        json.dumps(
            [
                spec.job_id,
                selection_group_id,
                contract_id,
                n_cells,
                round(k_eff, 8),
                code_sha256,
                dataset_sha256,
            ],
            sort_keys=True,
            separators=(",", ":"),
        ).encode("utf-8")
    ).hexdigest()[:24]

    receipt_path = out_dir / f"tier1_sweep_receipt_{sweep_id}.json"
    receipt: dict[str, Any] = {
        "schema_version": 1,
        "sweep_id": sweep_id,
        "job_id": spec.job_id,
        "backend": backend,
        "split": spec.split,
        "selection_group_id": selection_group_id,
        "contract_id": contract_id,
        "n_cells": n_cells,
        "k_eff_tier1": round(k_eff, 6),
        "code_sha256": code_sha256,
        "dataset_sha256": dataset_sha256,
        "slice_digests": dict(slice_digests),
        "exit_code": int(exit_code),
        "receipt_path": str(receipt_path),
    }

    payload_bytes = (json.dumps(receipt, indent=2, sort_keys=True) + "\n").encode("utf-8")
    _write_receipt_exclusive(receipt_path, payload_bytes)
    with (out_dir / TIER1_RECEIPT_LOG).open("a", encoding="utf-8") as log_handle:
        log_handle.write(
            json.dumps({**receipt, "recorded_at": time.time()}, sort_keys=True) + "\n"
        )
        log_handle.flush()
        os.fsync(log_handle.fileno())

    db_target = spec.registry_db or os.environ.get("WARDEN_TIER1_RECORD_DB", "").strip()
    if db_target:
        src_dir = str((repo_root / "src").resolve())
        if src_dir not in sys.path:
            sys.path.insert(0, src_dir)
        from warden.lease import mutation_lease
        from warden.registry import ResearchRegistry
        from warden_ops.runtime_boundary import require_mutation_context

        db_path = Path(db_target)
        with mutation_lease(db_path):
            require_mutation_context(repo_root, db_path)
            reg = ResearchRegistry(db_path)
            reg.record_tier1_sweep(
                selection_group_id=selection_group_id,
                contract_id=contract_id,
                n_cells=n_cells,
                k_eff_tier1=k_eff,
                code_sha256=code_sha256,
                dataset_sha256=dataset_sha256,
                sweep_id=sweep_id,
            )
        receipt["recorded_in_registry"] = str(db_path.resolve())

    return receipt


@dataclasses.dataclass
class RunTelemetry:
    backend: str
    t_startup_s: float
    t_env_s: float
    t_data_s: float
    t_compute_s: float
    t_return_s: float
    t_total_s: float
    hardware: dict[str, Any] = dataclasses.field(default_factory=dict)


@dataclasses.dataclass
class RunResult:
    job_id: str
    backend: str
    exit_code: int
    output_dir: str
    telemetry: RunTelemetry
    slice_digests: dict[str, str]
    tier1_sweep_receipt: dict[str, Any] | None = None

    def to_dict(self) -> dict[str, Any]:
        return dataclasses.asdict(self)


def _stage_slices_locally(
    specs: list[DatasetSliceSpec], slices_root: Path
) -> tuple[dict[str, dict[str, Any]], dict[str, str]]:
    """Stage dataset slices into slices_root/<dataset_id>/ and verify digests."""
    manifests: dict[str, dict[str, Any]] = {}
    digests: dict[str, str] = {}
    for spec in specs:
        manifest = build_slice_manifest(spec)
        src_root = spec.source_path.resolve()
        dst_root = slices_root / spec.dataset_id
        dst_root.mkdir(parents=True, exist_ok=True)
        for entry in manifest["files"]:
            rel = entry["rel_path"]
            src_file = src_root if src_root.is_file() else src_root / rel
            dst_file = dst_root / rel
            dst_file.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(src_file, dst_file)
        (dst_root / MANIFEST_FILENAME).write_text(json.dumps(manifest, indent=2), encoding="utf-8")
        verify_slice_manifest(dst_root, manifest)
        manifests[spec.dataset_id] = manifest
        digests[spec.dataset_id] = manifest["slice_sha256"]
    return manifests, digests


def _safe_extract_tar(tar_path: Path, dest: Path) -> None:
    dest_resolved = dest.resolve()
    with tarfile.open(tar_path, "r:gz") as tf:
        for member in tf.getmembers():
            target = (dest_resolved / member.name).resolve()
            if target != dest_resolved and not str(target).startswith(str(dest_resolved) + os.sep):
                raise ValueError(f"UNSAFE_TAR_MEMBER:{member.name}")
        tf.extractall(dest_resolved)


class LocalRunner:
    """Execute a JobSpec locally with staged and digest-verified dataset slices."""

    def __init__(self, repo_root: Path | None = None) -> None:
        self.repo_root = (repo_root or Path.cwd()).resolve()

    def run(self, spec: JobSpec) -> RunResult:
        t0 = time.monotonic()
        out_dir = Path(spec.output_dir).resolve()
        out_dir.mkdir(parents=True, exist_ok=True)

        with tempfile.TemporaryDirectory(prefix=f"ql-local-{_sanitize_name(spec.job_id)}-") as tmp:
            resolved_slices, snap_meta = _resolve_job_context(spec, self.repo_root, work_dir=Path(tmp))
            slices_root = Path(tmp) / "slices"
            slices_root.mkdir(parents=True, exist_ok=True)
            t_data0 = time.monotonic()
            _, slice_digests = _stage_slices_locally(resolved_slices, slices_root)
            t_data_s = time.monotonic() - t_data0

            env = os.environ.copy()
            env["QUANT_SLICE_DIR"] = str(slices_root)
            env["QUANT_OUTPUT_DIR"] = str(out_dir)

            t_comp0 = time.monotonic()
            proc = subprocess.run(
                spec.command,
                cwd=str(self.repo_root),
                env=env,
                stdin=subprocess.DEVNULL,
                capture_output=True,
                text=True,
                timeout=spec.timeout_s,
                check=False,
            )
            t_compute_s = time.monotonic() - t_comp0

        (out_dir / "run.log").write_text(
            (proc.stdout or "") + ("\n" + proc.stderr if proc.stderr else ""),
            encoding="utf-8",
        )
        receipt = _emit_tier1_sweep_receipt(
            spec=spec,
            backend="local",
            out_dir=out_dir,
            slice_digests=slice_digests,
            exit_code=proc.returncode,
            repo_root=self.repo_root,
            snapshot_meta=snap_meta,
        )
        t_total_s = time.monotonic() - t0
        return RunResult(
            job_id=spec.job_id,
            backend="local",
            exit_code=proc.returncode,
            output_dir=str(out_dir),
            telemetry=RunTelemetry(
                backend="local",
                t_startup_s=0.0,
                t_env_s=0.0,
                t_data_s=round(t_data_s, 4),
                t_compute_s=round(t_compute_s, 4),
                t_return_s=0.0,
                t_total_s=round(t_total_s, 4),
                hardware={"cpus": os.cpu_count()},
            ),
            slice_digests=slice_digests,
            tier1_sweep_receipt=receipt,
        )


def _build_remote_wrapper_script(
    *,
    job_id: str,
    command: list[str],
    pip_packages: list[str],
    pool_mode: bool,
    manifests: dict[str, dict[str, Any]],
) -> str:
    """Return a self-contained Python script executed on the Colab kernel."""
    return f"""
import hashlib, importlib, json, os, shutil, subprocess, sys, tarfile, time
from pathlib import Path

JOB_ID = {job_id!r}
COMMAND = {command!r}
PIP_PACKAGES = {pip_packages!r}
POOL_MODE = {pool_mode!r}
MANIFESTS = {manifests!r}

job_root = Path("/content/jobs") / JOB_ID
code_root = job_root / "code"
out_root = job_root / "out"
cache_root = Path("/content/cache_slices")
slices_root = cache_root if POOL_MODE else (job_root / "slices")
for d in (job_root, code_root, out_root, slices_root):
    d.mkdir(parents=True, exist_ok=True)

bundle_tar = Path(f"/content/job_{{JOB_ID}}.tar.gz")
if bundle_tar.exists():
    with tarfile.open(bundle_tar, "r:gz") as tf:
        tf.extractall(job_root)

staged_slices = job_root / "slices"
if POOL_MODE and staged_slices.exists():
    for ds_dir in staged_slices.iterdir():
        if ds_dir.is_dir():
            dest = cache_root / ds_dir.name
            if dest.exists():
                shutil.rmtree(dest)
            shutil.copytree(ds_dir, dest)

def _sha256(p):
    h = hashlib.sha256()
    with p.open("rb") as f:
        for chunk in iter(lambda: f.read(1048576), b""):
            h.update(chunk)
    return h.hexdigest()

for ds_id, mf in MANIFESTS.items():
    ds_root = slices_root / ds_id
    actual = []
    for entry in mf["files"]:
        target = ds_root / entry["rel_path"]
        if not target.is_file():
            raise SystemExit(f"SLICE_DIGEST_MISMATCH:{{ds_id}}:missing:{{entry['rel_path']}}")
        dig = _sha256(target)
        sz = target.stat().st_size
        if dig != entry["sha256"] or sz != entry["size_bytes"]:
            raise SystemExit(f"SLICE_DIGEST_MISMATCH:{{ds_id}}:corrupted:{{entry['rel_path']}}")
        actual.append({{"rel_path": entry["rel_path"], "sha256": dig, "size_bytes": sz}})
    root_sha = hashlib.sha256(json.dumps(actual, sort_keys=True, separators=(",", ":")).encode()).hexdigest()
    if root_sha != mf["slice_sha256"]:
        raise SystemExit(f"SLICE_DIGEST_MISMATCH:{{ds_id}}:root")

t_env0 = time.monotonic()
missing_pkgs = []
for pkg in PIP_PACKAGES:
    mod_name = pkg.split("==")[0].split(">=")[0].replace("-", "_")
    try:
        importlib.import_module(mod_name)
    except ImportError:
        missing_pkgs.append(pkg)
if missing_pkgs:
    subprocess.run(["uv", "pip", "install", "--system", *missing_pkgs], check=True)
t_env_s = time.monotonic() - t_env0

env = os.environ.copy()
env["QUANT_SLICE_DIR"] = str(slices_root)
env["QUANT_OUTPUT_DIR"] = str(out_root)
cwd = str(code_root) if any(code_root.iterdir()) else str(job_root)

t_comp0 = time.monotonic()
proc = subprocess.run(COMMAND, cwd=cwd, env=env, capture_output=True, text=True)
t_compute_s = time.monotonic() - t_comp0

(out_root / "run.log").write_text((proc.stdout or "") + ("\\n" + proc.stderr if proc.stderr else ""), encoding="utf-8")
mem_kb = 0
with open("/proc/meminfo", "r", encoding="utf-8") as mf_f:
    for line in mf_f:
        if line.startswith("MemTotal:"):
            mem_kb = int(line.split()[1])
            break
status = {{
    "exit_code": proc.returncode,
    "t_env_s": round(t_env_s, 4),
    "t_compute_s": round(t_compute_s, 4),
    "hardware": {{"cpus": os.cpu_count(), "mem_gib": round(mem_kb / 1024 / 1024, 2)}},
}}
(out_root / "_runner_status.json").write_text(json.dumps(status), encoding="utf-8")

out_tar = Path(f"/content/out_{{JOB_ID}}.tar.gz")
with tarfile.open(out_tar, "w:gz") as tf:
    tf.add(out_root, arcname=".")
if bundle_tar.exists():
    bundle_tar.unlink()
print("COLAB_RUNNER_STATUS:" + json.dumps(status))
""".lstrip()


class ColabRunner:
    """Execute a JobSpec on an ephemeral or pooled Google Colab VM via `colab --auth=adc`."""

    def __init__(self, repo_root: Path | None = None, colab_bin: str = DEFAULT_COLAB_BIN) -> None:
        self.repo_root = (repo_root or Path.cwd()).resolve()
        self.colab_bin = colab_bin

    def _run_cli(
        self, cfg_path: Path, args: list[str], *, timeout_s: int = 120, check: bool = True
    ) -> subprocess.CompletedProcess[str]:
        cmd = [self.colab_bin, "--config", str(cfg_path), "--auth=adc", *args]
        return subprocess.run(
            cmd,
            stdin=subprocess.DEVNULL,
            capture_output=True,
            text=True,
            timeout=timeout_s,
            check=check,
        )

    def _session_exists(self, cfg_path: Path, session: str) -> bool:
        proc = self._run_cli(cfg_path, ["sessions"], timeout_s=30, check=False)
        if proc.returncode != 0:
            return False
        return session in proc.stdout

    def _remote_cached_digests(self, cfg_path: Path, session: str, job_id: str) -> dict[str, str]:
        probe = (
            "import json\nfrom pathlib import Path\n"
            "res = {}\n"
            "root = Path('/content/cache_slices')\n"
            "if root.exists():\n"
            "  for d in root.iterdir():\n"
            "    mf = d / 'slice_manifest.json'\n"
            "    if mf.is_file():\n"
            "      res[d.name] = json.loads(mf.read_text())['slice_sha256']\n"
            "print('CACHED_SLICES:' + json.dumps(res))\n"
        )
        with tempfile.NamedTemporaryFile("w", suffix=".py", delete=False, encoding="utf-8") as f:
            f.write(probe)
            probe_path = Path(f.name)
        try:
            proc = self._run_cli(
                cfg_path, ["exec", "-s", session, "--timeout", "30", "-f", str(probe_path)], timeout_s=45, check=False
            )
        finally:
            probe_path.unlink(missing_ok=True)
        for line in (proc.stdout or "").splitlines():
            if line.startswith("CACHED_SLICES:"):
                return json.loads(line.split(":", 1)[1])
        return {}

    def stop_session(self, session: str, cfg_path: Path | None = None) -> None:
        resolved_cfg = cfg_path or (self.repo_root / ".workspace" / "colab_pools" / f"{_sanitize_name(session)}.json")
        self._run_cli(resolved_cfg, ["stop", "-s", session], timeout_s=60, check=False)

    def _build_bundle(
        self,
        spec: JobSpec,
        slices_to_pack: list[DatasetSliceSpec],
        bundle_path: Path,
    ) -> tuple[dict[str, dict[str, Any]], dict[str, str]]:
        all_manifests: dict[str, dict[str, Any]] = {}
        digests: dict[str, str] = {}
        for s in spec.dataset_slices:
            mf = build_slice_manifest(s)
            all_manifests[s.dataset_id] = mf
            digests[s.dataset_id] = mf["slice_sha256"]

        pack_ids = {s.dataset_id for s in slices_to_pack}
        with tarfile.open(bundle_path, "w:gz") as tf:
            for raw_code in spec.code_paths:
                src = (self.repo_root / raw_code).resolve()
                _assert_safe_path(src, role="code")
                if not src.exists():
                    raise FileNotFoundError(f"CODE_PATH_MISSING:{src}")
                rel_base = Path(raw_code)
                if src.is_file():
                    tf.add(src, arcname=str(Path("code") / rel_base))
                else:
                    for item in sorted(src.rglob("*")):
                        if any(part in EXCLUDED_CODE_PARTS for part in item.parts):
                            continue
                        if item.is_file():
                            _assert_safe_path(item, role="code")
                            tf.add(item, arcname=str(Path("code") / rel_base / item.relative_to(src)))

            for s in spec.dataset_slices:
                if s.dataset_id not in pack_ids:
                    continue
                mf = all_manifests[s.dataset_id]
                src_root = s.source_path.resolve()
                for entry in mf["files"]:
                    rel = entry["rel_path"]
                    src_file = src_root if src_root.is_file() else src_root / rel
                    tf.add(src_file, arcname=f"slices/{s.dataset_id}/{rel}")
                with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False, encoding="utf-8") as mf_tmp:
                    mf_tmp.write(json.dumps(mf, indent=2))
                    mf_tmp_path = Path(mf_tmp.name)
                try:
                    tf.add(mf_tmp_path, arcname=f"slices/{s.dataset_id}/{MANIFEST_FILENAME}")
                finally:
                    mf_tmp_path.unlink(missing_ok=True)
        return all_manifests, digests

    def run(self, spec: JobSpec) -> RunResult:
        t0 = time.monotonic()
        out_dir = Path(spec.output_dir).resolve()
        out_dir.mkdir(parents=True, exist_ok=True)
        safe_job = _sanitize_name(spec.job_id)

        with tempfile.TemporaryDirectory(prefix=f"ql-colab-{safe_job}-") as tmp_str:
            tmp = Path(tmp_str)
            resolved_slices, snap_meta = _resolve_job_context(spec, self.repo_root, work_dir=tmp)
            effective_spec = dataclasses.replace(spec, dataset_slices=resolved_slices)
            if spec.session_pool:
                pool_dir = self.repo_root / ".workspace" / "colab_pools"
                pool_dir.mkdir(parents=True, exist_ok=True)
                cfg_path = pool_dir / f"{_sanitize_name(spec.session_pool)}.json"
                session = f"ql-pool-{_sanitize_name(spec.session_pool)}"
            else:
                cfg_path = tmp / "sessions.json"
                session = f"ql-{safe_job}-{uuid.uuid4().hex[:6]}"

            t_start0 = time.monotonic()
            reused = bool(spec.session_pool and self._session_exists(cfg_path, session))
            if not reused:
                new_args = ["new", "-s", session]
                if spec.gpu:
                    new_args.extend(["--gpu", spec.gpu])
                if spec.high_mem:
                    new_args.append("--high-mem")
                self._run_cli(cfg_path, new_args, timeout_s=180)
            t_startup_s = time.monotonic() - t_start0

            try:
                t_data0 = time.monotonic()
                cached = self._remote_cached_digests(cfg_path, session, spec.job_id) if reused else {}
                slices_to_pack: list[DatasetSliceSpec] = []
                for s in effective_spec.dataset_slices:
                    mf = build_slice_manifest(s)
                    if cached.get(s.dataset_id) != mf["slice_sha256"]:
                        slices_to_pack.append(s)

                bundle_path = tmp / f"job_{safe_job}.tar.gz"
                all_manifests, slice_digests = self._build_bundle(effective_spec, slices_to_pack, bundle_path)
                remote_bundle = f"/content/job_{safe_job}.tar.gz"
                self._run_cli(cfg_path, ["upload", "-s", session, str(bundle_path), remote_bundle], timeout_s=180)
                t_data_s = time.monotonic() - t_data0

                wrapper_path = tmp / f"exec_{safe_job}.py"
                wrapper_path.write_text(
                    _build_remote_wrapper_script(
                        job_id=safe_job,
                        command=spec.command,
                        pip_packages=spec.pip_packages,
                        pool_mode=bool(spec.session_pool),
                        manifests=all_manifests,
                    ),
                    encoding="utf-8",
                )
                exec_proc = self._run_cli(
                    cfg_path,
                    ["exec", "-s", session, "--timeout", str(max(30, spec.timeout_s)), "-f", str(wrapper_path)],
                    timeout_s=spec.timeout_s + 60,
                )

                t_ret0 = time.monotonic()
                out_tar = tmp / f"out_{safe_job}.tar.gz"
                self._run_cli(
                    cfg_path,
                    ["download", "-s", session, f"/content/out_{safe_job}.tar.gz", str(out_tar)],
                    timeout_s=180,
                )
                _safe_extract_tar(out_tar, out_dir)
                t_return_s = time.monotonic() - t_ret0

                if spec.session_pool:
                    clean_py = tmp / "clean.py"
                    clean_py.write_text(
                        f"import shutil\nfrom pathlib import Path\n"
                        f"shutil.rmtree('/content/jobs/{safe_job}', ignore_errors=True)\n"
                        f"Path('/content/out_{safe_job}.tar.gz').unlink(missing_ok=True)\n",
                        encoding="utf-8",
                    )
                    self._run_cli(cfg_path, ["exec", "-s", session, "-f", str(clean_py)], timeout_s=30, check=False)
            finally:
                if not spec.session_pool:
                    self._run_cli(cfg_path, ["stop", "-s", session], timeout_s=60, check=False)

        status_file = out_dir / "_runner_status.json"
        if status_file.is_file():
            status = json.loads(status_file.read_text(encoding="utf-8"))
        else:
            status = {"exit_code": exec_proc.returncode, "t_env_s": 0.0, "t_compute_s": 0.0, "hardware": {}}

        receipt = _emit_tier1_sweep_receipt(
            spec=spec,
            backend="colab",
            out_dir=out_dir,
            slice_digests=slice_digests,
            exit_code=int(status["exit_code"]),
            repo_root=self.repo_root,
            snapshot_meta=snap_meta,
        )
        t_total_s = time.monotonic() - t0
        return RunResult(
            job_id=spec.job_id,
            backend="colab",
            exit_code=int(status["exit_code"]),
            output_dir=str(out_dir),
            telemetry=RunTelemetry(
                backend="colab",
                t_startup_s=round(t_startup_s, 4),
                t_env_s=float(status.get("t_env_s", 0.0)),
                t_data_s=round(t_data_s, 4),
                t_compute_s=float(status.get("t_compute_s", 0.0)),
                t_return_s=round(t_return_s, 4),
                t_total_s=round(t_total_s, 4),
                hardware=dict(status.get("hardware", {})),
            ),
            slice_digests=slice_digests,
            tier1_sweep_receipt=receipt,
        )


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Stateless ComputeRunner CLI")
    sub = parser.add_subparsers(dest="action", required=True)

    run_p = sub.add_parser("run", help="Execute a JobSpec JSON file")
    run_p.add_argument("--backend", choices=("local", "colab"), default=DEFAULT_BACKEND)
    run_p.add_argument("--spec", type=Path, required=True)
    run_p.add_argument(
        "--record-db",
        type=Path,
        default=None,
        help="Optional Warden registry.db path to persist tier1_sweep_receipt under mutation_lease.",
    )

    stop_p = sub.add_parser("stop", help="Stop a pooled Colab session")
    stop_p.add_argument("--session", required=True)
    stop_p.add_argument("--config", type=Path, default=None)

    args = parser.parse_args(argv)
    if args.action == "stop":
        ColabRunner().stop_session(args.session, cfg_path=args.config)
        print(json.dumps({"stopped": args.session}))
        return 0

    spec = JobSpec.from_json(args.spec)
    if args.record_db is not None and not spec.registry_db:
        spec = dataclasses.replace(spec, registry_db=str(args.record_db))
    runner: LocalRunner | ColabRunner = LocalRunner() if args.backend == "local" else ColabRunner()
    result = runner.run(spec)
    print(json.dumps(result.to_dict(), indent=2))
    return 0 if result.exit_code == 0 else result.exit_code


if __name__ == "__main__":
    raise SystemExit(main())
