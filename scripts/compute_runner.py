#!/usr/bin/env python3
"""Stateless compute runner, content-addressed dataset slice staging, and Colab-first execution."""

from __future__ import annotations

import argparse
import dataclasses
import fcntl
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
from collections.abc import Generator
from contextlib import contextmanager
from datetime import UTC, datetime
from pathlib import Path, PurePosixPath
from typing import Any, NotRequired, TypedDict

DEFAULT_COLAB_BIN = os.environ.get("COLAB_BIN", "/home/quant/.local/bin/colab")
DEFAULT_BACKEND = "colab"
DEFAULT_HIGH_MEM = True
DEFAULT_UPLOAD_CHUNK_MB = 16
DEFAULT_POOL_TTL_S = 14400
DEFAULT_POOL_IDLE_TTL_S = 900
FORBIDDEN_PATH_PARTS = frozenset({"holdout", "private"})
EXCLUDED_CODE_PARTS = frozenset({".git", ".venv", "__pycache__", ".pytest_cache", ".ruff_cache"})
TEMPORAL_COLUMN_NAMES = frozenset(
    {
        "timestamp",
        "available_at",
        "published_at",
        "release_time",
        "as_of",
        "event_time",
        "date",
        "datetime",
    }
)
MANIFEST_FILENAME = "slice_manifest.json"
OUTPUT_MANIFEST_FILENAME = "output_manifest.json"
TIER1_RECEIPT_LOG = "tier1_sweep_receipts.jsonl"
SWEEP_METRICS_FILENAME = "sweep_metrics.json"
VALID_SPLITS = frozenset({"train", "exploratory"})


class _RunnerStatus(TypedDict):
    exit_code: int
    t_env_s: NotRequired[float]
    t_compute_s: NotRequired[float]
    hardware: NotRequired[dict[str, object]]


def _is_runner_meta_rel(rel: str) -> bool:
    name = PurePosixPath(rel).name
    if name in {OUTPUT_MANIFEST_FILENAME, TIER1_RECEIPT_LOG}:
        return True
    return (
        name.startswith(("job_receipt_", "tier1_sweep_receipt_", ".lock-", "_job_state_"))
        and (name.endswith(".json") or name.startswith(".lock-"))
    )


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


def _canonical_json(obj: Any) -> str:
    return json.dumps(obj, sort_keys=True, separators=(",", ":"))


def _sanitize_name(name: str) -> str:
    cleaned = re.sub(r"[^a-zA-Z0-9_-]+", "-", name).strip("-")
    return cleaned[:40] or "job"


def _source_commit_identity(repo_root: Path) -> str:
    try:
        head = subprocess.run(
            ["git", "rev-parse", "HEAD"],
            cwd=repo_root,
            capture_output=True,
            text=True,
            timeout=2,
            check=False,
        )
        if head.returncode != 0:
            return "nogit"
        status = subprocess.run(
            ["git", "status", "--porcelain=v1", "--untracked-files=no"],
            cwd=repo_root,
            capture_output=True,
            text=True,
            timeout=2,
            check=False,
        )
        if status.returncode == 0 and status.stdout.strip():
            return f"{head.stdout.strip()}:dirty"
        return head.stdout.strip()
    except (OSError, subprocess.TimeoutExpired):
        return "nogit"


@contextmanager
def _file_lock(lock_path: Path) -> Generator[None, None, None]:
    lock_path.parent.mkdir(parents=True, exist_ok=True)
    with lock_path.open("a+", encoding="utf-8") as handle:
        fcntl.flock(handle.fileno(), fcntl.LOCK_EX)
        try:
            yield
        finally:
            fcntl.flock(handle.fileno(), fcntl.LOCK_UN)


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
    slice_sha256 = hashlib.sha256(_canonical_json(entries).encode("utf-8")).hexdigest()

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

    actual_sha = hashlib.sha256(_canonical_json(actual_entries).encode("utf-8")).hexdigest()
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
    train_cutoff_utc: str | None = None
    allow_exploratory_remote: bool = False
    force_rerun: bool = False
    fallback_to_local: bool = False
    pool_ttl_s: int = DEFAULT_POOL_TTL_S
    pool_idle_ttl_s: int = DEFAULT_POOL_IDLE_TTL_S
    upload_chunk_mb: int = DEFAULT_UPLOAD_CHUNK_MB
    detached: bool = True
    hypothesis_id: str | None = None
    intent_sha256: str | None = None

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
        if self.upload_chunk_mb < 1:
            raise ValueError(f"INVALID_UPLOAD_CHUNK_MB:{self.upload_chunk_mb}")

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
            train_cutoff_utc=data.get("train_cutoff_utc"),
            allow_exploratory_remote=bool(data.get("allow_exploratory_remote", False)),
            force_rerun=bool(data.get("force_rerun", False)),
            fallback_to_local=bool(data.get("fallback_to_local", False)),
            pool_ttl_s=int(data.get("pool_ttl_s", DEFAULT_POOL_TTL_S)),
            pool_idle_ttl_s=int(data.get("pool_idle_ttl_s", DEFAULT_POOL_IDLE_TTL_S)),
            upload_chunk_mb=int(data.get("upload_chunk_mb", DEFAULT_UPLOAD_CHUNK_MB)),
            detached=bool(data.get("detached", True)),
            hypothesis_id=str(data["hypothesis_id"]) if data.get("hypothesis_id") is not None else None,
            intent_sha256=str(data["intent_sha256"]) if data.get("intent_sha256") is not None else None,
        )

    @classmethod
    def from_json(cls, path: Path) -> JobSpec:
        return cls.from_dict(json.loads(path.read_text(encoding="utf-8")))


def hw_profile(spec: JobSpec) -> str:
    """Canonical hardware profile tag for Colab pool isolation and job keying."""
    if spec.gpu:
        return f"gpu-{_sanitize_name(spec.gpu).lower()}"
    return "cpu-hm" if spec.high_mem else "cpu-std"


def _detect_time_columns_for_file(pq_path: Path) -> list[str]:
    import polars as pl

    schema = pl.scan_parquet(pq_path).collect_schema()
    cols: list[str] = []
    for name, dtype in schema.items():
        if name.lower() in TEMPORAL_COLUMN_NAMES or isinstance(dtype, (pl.Datetime, pl.Date)):
            cols.append(name)
    return cols


def _detect_time_columns(source_path: Path, glob_pattern: str = "*.parquet") -> list[str]:
    resolved = source_path.resolve()
    found: list[str] = []
    seen: set[str] = set()
    candidates: list[Path] = []
    if resolved.is_file():
        if resolved.suffix.lower() == ".parquet":
            candidates = [resolved]
    elif resolved.is_dir():
        candidates = [
            p for p in sorted(resolved.rglob(glob_pattern)) if p.is_file() and p.suffix.lower() == ".parquet"
        ]
    for pq in candidates:
        for col in _detect_time_columns_for_file(pq):
            if col not in seen:
                seen.add(col)
                found.append(col)
    return found


def _fence_train_parquet(
    source_path: Path,
    val_start_iso: str,
    dest_dir: Path,
    *,
    time_cols: list[str] | None = None,
) -> Path:
    """Filter a verified exploratory Parquet strictly below ``val_start`` across all temporal columns."""
    import polars as pl

    cutoff = datetime.fromisoformat(val_start_iso)
    cutoff_utc = cutoff.astimezone(UTC) if cutoff.tzinfo is not None else cutoff.replace(tzinfo=UTC)
    lf = pl.scan_parquet(source_path)
    schema = lf.collect_schema()
    cols = time_cols if time_cols is not None else _detect_time_columns_for_file(source_path)
    if not cols:
        raise ValueError(f"NO_TEMPORAL_COLUMN:{source_path}")

    expr = pl.lit(True)
    for col in cols:
        if col not in schema:
            continue
        dtype = schema[col]
        if isinstance(dtype, pl.Date) and not isinstance(dtype, pl.Datetime):
            expr = expr & (pl.col(col) < cutoff_utc.date())
        elif isinstance(dtype, pl.Datetime):
            lit_val = cutoff_utc.replace(tzinfo=None) if getattr(dtype, "time_zone", None) is None else cutoff_utc
            expr = expr & (pl.col(col) < lit_val)
        elif dtype == pl.String or dtype == pl.Utf8:
            expr = expr & (pl.col(col).str.to_datetime(strict=False, time_zone="UTC") < cutoff_utc)
        else:
            raise ValueError(f"UNSUPPORTED_TEMPORAL_DTYPE:{source_path}:{col}:{dtype}")

    filtered = lf.filter(expr).collect()
    if filtered.height == 0:
        raise ValueError(f"EMPTY_TRAIN_SLICE:{source_path}:val_start={val_start_iso}")
    dest_dir.mkdir(parents=True, exist_ok=True)
    out_path = dest_dir / source_path.name
    filtered.write_parquet(out_path)
    return out_path


def _fence_train_slice(
    spec_slice: DatasetSliceSpec, cutoff_iso: str, dest_dir: Path
) -> DatasetSliceSpec:
    """Fence an explicit Parquet file or directory slice strictly below ``cutoff_iso``."""
    if spec_slice.generation_digest is not None:
        build_slice_manifest(spec_slice)
    resolved = spec_slice.source_path.resolve()
    if resolved.is_file():
        out_path = _fence_train_parquet(resolved, cutoff_iso, dest_dir)
        return DatasetSliceSpec(
            dataset_id=spec_slice.dataset_id,
            source_path=out_path,
            glob_pattern=spec_slice.glob_pattern,
            max_files=spec_slice.max_files,
        )
    matched = sorted(p for p in resolved.rglob(spec_slice.glob_pattern) if p.is_file())
    if spec_slice.max_files is not None:
        matched = matched[: spec_slice.max_files]
    if not matched:
        raise ValueError(f"EMPTY_SLICE:{resolved}:{spec_slice.glob_pattern}")
    dest_dir.mkdir(parents=True, exist_ok=True)
    for p in matched:
        rel = p.relative_to(resolved)
        _fence_train_parquet(p, cutoff_iso, (dest_dir / rel).parent)
    return DatasetSliceSpec(
        dataset_id=spec_slice.dataset_id,
        source_path=dest_dir,
        glob_pattern=spec_slice.glob_pattern,
        max_files=spec_slice.max_files,
    )


def _resolve_job_context(
    spec: JobSpec,
    repo_root: Path,
    *,
    work_dir: Path | None = None,
    backend: str = "local",
) -> tuple[list[DatasetSliceSpec], dict[str, str]]:
    """Resolve and strictly train-fence all dataset slices + MarketSnapshot metadata."""
    seen_ids: set[str] = set()
    for s in spec.dataset_slices:
        if s.dataset_id in seen_ids:
            raise ValueError(f"DUPLICATE_DATASET_ID:{s.dataset_id}")
        seen_ids.add(s.dataset_id)

    selector = (spec.market or spec.contract or "").strip()
    snap = None
    meta: dict[str, str] = {}

    if selector:
        try:
            from warden.snapshot import resolve_market_snapshot
        except ModuleNotFoundError:
            src_dir = str((repo_root / "src").resolve())
            if src_dir not in sys.path:
                sys.path.insert(0, src_dir)
            from warden.snapshot import resolve_market_snapshot

        snap = resolve_market_snapshot(selector, repo_root=repo_root)
        if snap.contract_id in seen_ids:
            raise ValueError(f"DUPLICATE_DATASET_ID:{snap.contract_id}")

    cutoff = (snap.val_start if snap is not None else None) or spec.train_cutoff_utc
    cutoff_source = "contract_snapshot" if snap is not None else (
        "explicit_train_cutoff_utc" if spec.train_cutoff_utc else ""
    )

    if backend == "colab":
        if spec.split == "exploratory" and not spec.allow_exploratory_remote:
            raise ValueError(
                "REMOTE_EXPLORATORY_FORBIDDEN: split='exploratory' requires allow_exploratory_remote=True"
            )
        if spec.split == "train" and not cutoff:
            raise ValueError(
                "UNFENCED_REMOTE_SLICE: Colab train jobs require market/contract selector or train_cutoff_utc"
            )

    base_dir = work_dir or Path(tempfile.mkdtemp(prefix="ql-fenced-"))
    resolved_slices: list[DatasetSliceSpec] = []

    for s in spec.dataset_slices:
        if spec.split == "train":
            time_cols = _detect_time_columns(s.source_path, s.glob_pattern)
            if time_cols:
                if not cutoff:
                    raise ValueError(
                        f"UNFENCED_TRAIN_SLICE:{s.dataset_id}: temporal columns {time_cols} require selector or train_cutoff_utc"
                    )
                resolved_slices.append(
                    _fence_train_slice(s, cutoff, base_dir / f"fenced_{_sanitize_name(s.dataset_id)}")
                )
                continue
            if backend == "colab":
                raise ValueError(
                    f"UNFENCED_REMOTE_SLICE:{s.dataset_id}:no_temporal_column_for_train_fence"
                )
        resolved_slices.append(s)

    if snap is not None:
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
            staged_path = _fence_train_parquet(
                source_path, snap.val_start, base_dir / f"fenced_{snap.contract_id}"
            )
        else:
            staged_path = source_path

        resolved_slices.append(DatasetSliceSpec(dataset_id=snap.contract_id, source_path=staged_path))
        meta = {
            "contract_id": str(snap.contract_id),
            "selection_group_id": str(
                snap.selection_group_id or f"{snap.asset_class}:{snap.frequency}"
            ),
            "dataset_sha256": str(snap.data_snapshot_sha256 or _sha256_file(source_path)),
            "cutoff_utc": str(cutoff or ""),
            "cutoff_source": cutoff_source,
        }
    elif cutoff:
        meta = {"cutoff_utc": str(cutoff), "cutoff_source": cutoff_source}

    return resolved_slices, meta


def _resolve_job_slices(
    spec: JobSpec, repo_root: Path, *, work_dir: Path | None = None, backend: str = "local"
) -> list[DatasetSliceSpec]:
    """Resolve explicit dataset_slices plus any ``market`` or ``contract`` MarketSnapshot."""
    slices, _ = _resolve_job_context(spec, repo_root, work_dir=work_dir, backend=backend)
    return slices


def _build_code_manifest(
    repo_root: Path, code_paths: list[str], command: list[str]
) -> tuple[dict[str, Any], str]:
    """Compute pre-execution code file manifest and deterministic SHA-256 over code + command."""
    entries: list[dict[str, Any]] = []
    hash_pairs: list[list[str]] = []
    for raw in sorted(code_paths):
        src = (repo_root / raw).resolve()
        _assert_safe_path(src, role="code")
        if src.is_file():
            dig = _sha256_file(src)
            rel = Path(raw).as_posix()
            entries.append({"rel_path": rel, "sha256": dig, "size_bytes": src.stat().st_size})
            hash_pairs.append([rel, dig])
        elif src.is_dir():
            for item in sorted(src.rglob("*")):
                if any(part in EXCLUDED_CODE_PARTS for part in item.parts):
                    continue
                if item.is_file():
                    _assert_safe_path(item, role="code")
                    dig = _sha256_file(item)
                    rel = (Path(raw) / item.relative_to(src)).as_posix()
                    entries.append({"rel_path": rel, "sha256": dig, "size_bytes": item.stat().st_size})
                    hash_pairs.append([rel, dig])
    payload = {"code": hash_pairs, "command": list(command)}
    code_sha256 = hashlib.sha256(_canonical_json(payload).encode("utf-8")).hexdigest()
    return {"files": entries, "command": list(command), "code_sha256": code_sha256}, code_sha256


def _code_and_command_sha256(repo_root: Path, code_paths: list[str], command: list[str]) -> str:
    """Deterministic SHA-256 over ALL staged code files AND exact CLI command arguments."""
    _, code_sha256 = _build_code_manifest(repo_root, code_paths, command)
    return code_sha256


def _compute_job_key(
    *,
    spec: JobSpec,
    backend: str,
    code_sha256: str,
    slice_digests: dict[str, str],
    snapshot_meta: dict[str, str],
    source_commit: str,
) -> str:
    """Deterministic content-addressed execution key computed prior to VM allocation."""
    payload = {
        "job_id": spec.job_id,
        "hypothesis_id": spec.hypothesis_id or "",
        "intent_sha256": spec.intent_sha256 or "",
        "backend": backend,
        "hw_profile": hw_profile(spec) if backend == "colab" else "local",
        "contract_id": snapshot_meta.get("contract_id", ""),
        "split": spec.split,
        "cutoff_utc": snapshot_meta.get("cutoff_utc", spec.train_cutoff_utc or ""),
        "cutoff_source": snapshot_meta.get("cutoff_source", ""),
        "slice_digests": slice_digests,
        "code_sha256": code_sha256,
        "source_commit": source_commit,
        "command": list(spec.command),
        "pip_packages": list(spec.pip_packages),
        "n_cells": spec.n_cells,
        "k_eff_tier1": spec.k_eff_tier1,
    }
    return hashlib.sha256(_canonical_json(payload).encode("utf-8")).hexdigest()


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
    if res.n_trials_effective is None:
        raise ValueError("DSR result is missing the effective trial count")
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


def _atomic_write_json(path: Path, data: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(
        "w", dir=path.parent, suffix=".tmp", delete=False, encoding="utf-8"
    ) as handle:
        tmp_path = Path(handle.name)
        try:
            handle.write(json.dumps(data, indent=2, sort_keys=True) + "\n")
            handle.flush()
            os.fsync(handle.fileno())
        except BaseException:
            tmp_path.unlink(missing_ok=True)
            raise
    os.replace(tmp_path, path)


def _write_output_manifest(out_dir: Path) -> dict[str, Any]:
    entries: list[dict[str, Any]] = []
    for p in sorted(out_dir.rglob("*")):
        if not p.is_file():
            continue
        rel = p.relative_to(out_dir).as_posix()
        if _is_runner_meta_rel(rel):
            continue
        entries.append({"rel_path": rel, "sha256": _sha256_file(p), "size_bytes": p.stat().st_size})
    out_sha = hashlib.sha256(_canonical_json(entries).encode("utf-8")).hexdigest()
    manifest = {"files": entries, "output_sha256": out_sha}
    _atomic_write_json(out_dir / OUTPUT_MANIFEST_FILENAME, manifest)
    return manifest


def _emit_tier1_sweep_receipt(
    *,
    spec: JobSpec,
    backend: str,
    out_dir: Path,
    slice_digests: dict[str, str],
    code_sha256: str,
    job_key: str,
    attempt_id: str,
    exit_code: int,
    repo_root: Path,
    snapshot_meta: dict[str, str],
    teardown_status: str = "N/A",
    fallback_reason: str | None = None,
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
    k_eff = round(min(float(n_cells), max(0.0, float(k_eff))), 6)

    raw_cid = snapshot_meta.get("contract_id") or (
        next(iter(sorted(slice_digests))) if slice_digests else "TIER1_UNBOUND"
    )
    contract_id = re.sub(r"[^A-Za-z0-9_-]+", "_", str(raw_cid)).strip("_") or "TIER1_UNBOUND"
    selection_group_id = snapshot_meta.get("selection_group_id") or f"TIER1:{contract_id}"
    dataset_sha256 = snapshot_meta.get("dataset_sha256") or hashlib.sha256(
        _canonical_json(slice_digests).encode("utf-8")
    ).hexdigest()

    sweep_id = "SWP-" + hashlib.sha256(
        _canonical_json(
            [
                spec.job_id,
                selection_group_id,
                contract_id,
                spec.split,
                n_cells,
                k_eff,
                code_sha256,
                dataset_sha256,
                slice_digests,
            ]
        ).encode("utf-8")
    ).hexdigest()[:24]

    receipt_path = out_dir / f"tier1_sweep_receipt_{sweep_id}.json"
    receipt: dict[str, Any] = {
        "schema_version": 2,
        "sweep_id": sweep_id,
        "job_id": spec.job_id,
        "job_key": job_key,
        "attempt_id": attempt_id,
        "hypothesis_id": spec.hypothesis_id,
        "intent_sha256": spec.intent_sha256,
        "backend": backend,
        "hw_profile": hw_profile(spec) if backend == "colab" else "local",
        "split": spec.split,
        "cutoff_source": snapshot_meta.get("cutoff_source", ""),
        "selection_group_id": selection_group_id,
        "contract_id": contract_id,
        "n_cells": n_cells,
        "k_eff_tier1": k_eff,
        "code_sha256": code_sha256,
        "dataset_sha256": dataset_sha256,
        "slice_digests": dict(slice_digests),
        "exit_code": int(exit_code),
        "teardown_status": teardown_status,
        "fallback_reason": fallback_reason,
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
    hw_profile: str = ""
    reused_session: bool = False
    upload_bytes: int = 0


@dataclasses.dataclass
class RunResult:
    job_id: str
    backend: str
    exit_code: int
    output_dir: str
    telemetry: RunTelemetry
    slice_digests: dict[str, str]
    tier1_sweep_receipt: dict[str, Any] | None = None
    job_key: str = ""
    attempt_id: str = ""
    reused_cached_result: bool = False
    teardown_status: str = "N/A"
    fallback_reason: str | None = None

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
    """Safely extract regular files and directories; reject symlinks, duplicates, and escapes."""
    dest_resolved = dest.resolve()
    seen: set[str] = set()
    with tarfile.open(tar_path, "r:gz") as tf:
        for member in tf.getmembers():
            if not (member.isreg() or member.isdir()):
                raise ValueError(f"UNSAFE_TAR_MEMBER_TYPE:{member.name}")
            posix = PurePosixPath(member.name)
            if posix.is_absolute() or ".." in posix.parts:
                raise ValueError(f"UNSAFE_TAR_MEMBER:{member.name}")
            norm = posix.as_posix()
            if norm != "." and norm in seen:
                raise ValueError(f"DUPLICATE_TAR_MEMBER:{member.name}")
            seen.add(norm)
            target = (dest_resolved / member.name).resolve()
            if target != dest_resolved and not str(target).startswith(str(dest_resolved) + os.sep):
                raise ValueError(f"UNSAFE_TAR_MEMBER:{member.name}")
        try:
            tf.extractall(dest_resolved, filter="data")
        except TypeError:
            tf.extractall(dest_resolved)


def _verify_output_manifest(
    root: Path, *, require_present: bool = True, allow_runner_meta: bool = False
) -> dict[str, Any] | None:
    mf_path = root / OUTPUT_MANIFEST_FILENAME
    if not mf_path.is_file():
        if require_present:
            raise ValueError(f"OUTPUT_MANIFEST_MISSING:{mf_path}")
        return None
    manifest = json.loads(mf_path.read_text(encoding="utf-8"))
    entries = manifest.get("files")
    if not isinstance(entries, list):
        raise TypeError("OUTPUT_DIGEST_MISMATCH:invalid_manifest")

    expected_rels: set[str] = set()
    actual_entries: list[dict[str, Any]] = []
    for entry in entries:
        rel = str(entry["rel_path"])
        if rel in expected_rels:
            raise ValueError(f"OUTPUT_DIGEST_MISMATCH:duplicate:{rel}")
        expected_rels.add(rel)
        target = (root / rel).resolve()
        if not str(target).startswith(str(root.resolve()) + os.sep):
            raise ValueError(f"OUTPUT_DIGEST_MISMATCH:path_escape:{rel}")
        if not target.is_file():
            raise ValueError(f"OUTPUT_DIGEST_MISMATCH:missing:{rel}")
        dig = _sha256_file(target)
        sz = target.stat().st_size
        if dig != entry["sha256"] or sz != entry["size_bytes"]:
            raise ValueError(f"OUTPUT_DIGEST_MISMATCH:corrupted:{rel}")
        actual_entries.append({"rel_path": rel, "sha256": dig, "size_bytes": sz})

    unlisted: list[str] = []
    for actual_p in sorted(root.rglob("*")):
        if not actual_p.is_file():
            continue
        rel = actual_p.relative_to(root).as_posix()
        if rel == OUTPUT_MANIFEST_FILENAME:
            continue
        if allow_runner_meta and _is_runner_meta_rel(rel):
            continue
        if rel not in expected_rels:
            unlisted.append(rel)
    if unlisted:
        raise ValueError(f"OUTPUT_DIGEST_MISMATCH:unlisted_files:{','.join(unlisted)}")

    actual_sha = hashlib.sha256(_canonical_json(actual_entries).encode("utf-8")).hexdigest()
    if actual_sha != manifest.get("output_sha256"):
        raise ValueError("OUTPUT_DIGEST_MISMATCH:root_digest")
    return manifest


def _try_load_cached_result(
    spec: JobSpec, out_dir: Path, job_key: str
) -> RunResult | None:
    if spec.force_rerun:
        return None
    receipt_path = out_dir / f"job_receipt_{job_key[:24]}.json"
    if not receipt_path.is_file():
        return None
    try:
        cached = json.loads(receipt_path.read_text(encoding="utf-8"))
        if cached.get("job_key") != job_key or int(cached.get("exit_code", -1)) != 0:
            raise ValueError("receipt_key_or_exit_mismatch")
        manifest = _verify_output_manifest(out_dir, require_present=True, allow_runner_meta=True)
        expected_out_sha = cached.get("output_sha256")
        if expected_out_sha and manifest and manifest.get("output_sha256") != expected_out_sha:
            raise ValueError("output_sha256_mismatch")
    except (OSError, ValueError, KeyError, TypeError) as exc:
        raise ValueError(f"CORRUPTED_CACHED_RESULT:{job_key}:{exc}") from exc

    return RunResult(
        job_id=spec.job_id,
        backend=str(cached.get("backend", "colab")),
        exit_code=0,
        output_dir=str(out_dir),
        telemetry=RunTelemetry(
            backend=str(cached.get("backend", "colab")),
            t_startup_s=0.0,
            t_env_s=0.0,
            t_data_s=0.0,
            t_compute_s=0.0,
            t_return_s=0.0,
            t_total_s=0.0,
            hardware=dict(cached.get("hardware", {})),
            hw_profile=str(cached.get("hw_profile", "")),
            reused_session=False,
            upload_bytes=0,
        ),
        slice_digests=dict(cached.get("slice_digests", {})),
        tier1_sweep_receipt=cached.get("tier1_sweep_receipt"),
        job_key=job_key,
        attempt_id=str(cached.get("attempt_id", "")),
        reused_cached_result=True,
        teardown_status="CACHED_REPLAY",
        fallback_reason=cached.get("fallback_reason"),
    )


def _record_job_receipt(out_dir: Path, result: RunResult, *, output_sha256: str = "") -> None:
    if not result.job_key:
        return
    receipt_path = out_dir / f"job_receipt_{result.job_key[:24]}.json"
    _atomic_write_json(
        receipt_path,
        {
            "schema_version": 2,
            "job_id": result.job_id,
            "job_key": result.job_key,
            "attempt_id": result.attempt_id,
            "hypothesis_id": (result.tier1_sweep_receipt or {}).get("hypothesis_id"),
            "intent_sha256": (result.tier1_sweep_receipt or {}).get("intent_sha256"),
            "backend": result.backend,
            "hw_profile": result.telemetry.hw_profile,
            "exit_code": result.exit_code,
            "hardware": result.telemetry.hardware,
            "slice_digests": result.slice_digests,
            "output_sha256": output_sha256,
            "tier1_sweep_receipt": result.tier1_sweep_receipt,
            "teardown_status": result.teardown_status,
            "fallback_reason": result.fallback_reason,
            "recorded_at": time.time(),
        },
    )


class LocalRunner:
    """Execute a JobSpec locally with staged and digest-verified dataset slices."""

    def __init__(self, repo_root: Path | None = None) -> None:
        self.repo_root = (repo_root or Path.cwd()).resolve()

    def run(self, spec: JobSpec, *, fallback_reason: str | None = None) -> RunResult:
        t0 = time.monotonic()
        out_dir = Path(spec.output_dir).resolve()
        out_dir.mkdir(parents=True, exist_ok=True)
        attempt_id = f"att-{uuid.uuid4().hex[:12]}"
        source_commit = _source_commit_identity(self.repo_root)

        with tempfile.TemporaryDirectory(prefix=f"ql-local-{_sanitize_name(spec.job_id)}-") as tmp:
            resolved_slices, snap_meta = _resolve_job_context(
                spec, self.repo_root, work_dir=Path(tmp), backend="local"
            )
            slices_root = Path(tmp) / "slices"
            slices_root.mkdir(parents=True, exist_ok=True)
            t_data0 = time.monotonic()
            _, slice_digests = _stage_slices_locally(resolved_slices, slices_root)
            t_data_s = time.monotonic() - t_data0

            _, code_sha256 = _build_code_manifest(self.repo_root, spec.code_paths, spec.command)
            job_key = _compute_job_key(
                spec=spec,
                backend="local",
                code_sha256=code_sha256,
                slice_digests=slice_digests,
                snapshot_meta=snap_meta,
                source_commit=source_commit,
            )

            with _file_lock(out_dir / f".lock-{job_key[:16]}"):
                cached = _try_load_cached_result(spec, out_dir, job_key)
                if cached is not None:
                    return cached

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
                out_mf = _write_output_manifest(out_dir)
                receipt = _emit_tier1_sweep_receipt(
                    spec=spec,
                    backend="local",
                    out_dir=out_dir,
                    slice_digests=slice_digests,
                    code_sha256=code_sha256,
                    job_key=job_key,
                    attempt_id=attempt_id,
                    exit_code=proc.returncode,
                    repo_root=self.repo_root,
                    snapshot_meta=snap_meta,
                    teardown_status="N/A",
                    fallback_reason=fallback_reason,
                )
                t_total_s = time.monotonic() - t0
                res = RunResult(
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
                        hw_profile="local",
                        reused_session=False,
                        upload_bytes=0,
                    ),
                    slice_digests=slice_digests,
                    tier1_sweep_receipt=receipt,
                    job_key=job_key,
                    attempt_id=attempt_id,
                    reused_cached_result=False,
                    teardown_status="N/A",
                    fallback_reason=fallback_reason,
                )
                _record_job_receipt(out_dir, res, output_sha256=out_mf["output_sha256"])
                return res


def _prepare_upload_parts(
    local_path: Path,
    remote_path: str,
    tmp_root: Path,
    chunk_bytes: int,
) -> tuple[list[tuple[Path, str]], list[tuple[str, list[str], str, int]]]:
    """Split large bundles into fixed-size upload parts with SHA-256 reassembly metadata."""
    if chunk_bytes <= 0:
        raise ValueError(f"CHUNK_BYTES_MUST_BE_POSITIVE:{chunk_bytes}")
    total_bytes = local_path.stat().st_size
    if total_bytes <= chunk_bytes:
        return [(local_path, remote_path)], []

    expected_sha256 = _sha256_file(local_path)
    chunks_dir = tmp_root / "chunks"
    chunks_dir.mkdir(parents=True, exist_ok=True)
    rel = remote_path.removeprefix("/content/").lstrip("/")
    prefix = re.sub(r"[^A-Za-z0-9._-]+", "_", rel).strip("_") or "upload"

    upload_pairs: list[tuple[Path, str]] = []
    part_remote_paths: list[str] = []
    with local_path.open("rb") as src:
        idx = 0
        remaining = total_bytes
        while remaining > 0:
            part_limit = min(chunk_bytes, remaining)
            part_name = f"{prefix}.part{idx:04d}"
            part_local = chunks_dir / part_name
            part_remote = f"/content/{part_name}"
            with part_local.open("wb") as dst:
                to_write = part_limit
                while to_write > 0:
                    buf = src.read(min(to_write, 1024 * 1024))
                    if not buf:
                        raise RuntimeError(f"UNEXPECTED_EOF:{local_path}")
                    dst.write(buf)
                    to_write -= len(buf)
            upload_pairs.append((part_local, part_remote))
            part_remote_paths.append(part_remote)
            remaining -= part_limit
            idx += 1

    return upload_pairs, [(remote_path, part_remote_paths, expected_sha256, total_bytes)]


def _build_remote_wrapper_script(
    *,
    job_id: str,
    command: list[str],
    pip_packages: list[str],
    pool_mode: bool,
    manifests: dict[str, dict[str, Any]],
    code_manifest: dict[str, Any] | None = None,
    reassembly_specs: list[tuple[str, list[str], str, int]] | None = None,
    detached: bool = False,
) -> str:
    """Return a self-contained Python script executed on the Colab kernel."""
    code_mf = code_manifest or {"files": [], "command": list(command), "code_sha256": ""}
    reasm = reassembly_specs or []
    return f"""
import hashlib, importlib, importlib.metadata, json, os, shutil, subprocess, sys, tarfile, time
from pathlib import Path, PurePosixPath

JOB_ID = {job_id!r}
COMMAND = {command!r}
PIP_PACKAGES = {pip_packages!r}
POOL_MODE = {pool_mode!r}
MANIFESTS = {manifests!r}
CODE_MANIFEST = {code_mf!r}
REASSEMBLY_SPECS = {reasm!r}
DETACHED = {detached!r}

job_root = Path("/content/jobs") / JOB_ID
code_root = job_root / "code"
out_root = job_root / "out"
cache_root = Path("/content/cache_slices")
slices_root = (job_root / "active_slices") if POOL_MODE else (job_root / "slices")
for d in (job_root, code_root, out_root, cache_root, slices_root):
    d.mkdir(parents=True, exist_ok=True)

def _sha256(p):
    h = hashlib.sha256()
    with p.open("rb") as f:
        for chunk in iter(lambda: f.read(1048576), b""):
            h.update(chunk)
    return h.hexdigest()

for remote_path, part_paths, expected_sha, expected_bytes in REASSEMBLY_SPECS:
    target = Path(remote_path)
    target.parent.mkdir(parents=True, exist_ok=True)
    written = 0
    with target.open("wb") as out_f:
        for pp in part_paths:
            p_obj = Path(pp)
            with p_obj.open("rb") as src_f:
                while True:
                    buf = src_f.read(1048576)
                    if not buf:
                        break
                    out_f.write(buf)
                    written += len(buf)
    if written != expected_bytes or _sha256(target) != expected_sha:
        target.unlink(missing_ok=True)
        raise SystemExit(f"CHUNK_REASSEMBLY_MISMATCH:{{remote_path}}")
    for pp in part_paths:
        Path(pp).unlink(missing_ok=True)

def _safe_extract(tar_p, dest_p):
    dest_res = dest_p.resolve()
    seen = set()
    with tarfile.open(tar_p, "r:gz") as tf:
        for m in tf.getmembers():
            if not (m.isreg() or m.isdir()):
                raise SystemExit(f"UNSAFE_TAR_MEMBER_TYPE:{{m.name}}")
            px = PurePosixPath(m.name)
            if px.is_absolute() or ".." in px.parts:
                raise SystemExit(f"UNSAFE_TAR_MEMBER:{{m.name}}")
            norm = px.as_posix()
            if norm != "." and norm in seen:
                raise SystemExit(f"DUPLICATE_TAR_MEMBER:{{m.name}}")
            seen.add(norm)
            tgt = (dest_res / m.name).resolve()
            if tgt != dest_res and not str(tgt).startswith(str(dest_res) + os.sep):
                raise SystemExit(f"UNSAFE_TAR_MEMBER:{{m.name}}")
        try:
            tf.extractall(dest_res, filter="data")
        except TypeError:
            tf.extractall(dest_res)

bundle_tar = Path(f"/content/job_{{JOB_ID}}.tar.gz")
if bundle_tar.exists():
    _safe_extract(bundle_tar, job_root)

for entry in CODE_MANIFEST.get("files", []):
    c_tgt = (code_root / entry["rel_path"]).resolve()
    if not c_tgt.is_file() or _sha256(c_tgt) != entry["sha256"]:
        raise SystemExit(f"CODE_DIGEST_MISMATCH:{{entry['rel_path']}}")

staged_slices = job_root / "slices"
if POOL_MODE:
    if staged_slices.exists():
        for ds_dir in staged_slices.iterdir():
            if ds_dir.is_dir() and ds_dir.name in MANIFESTS:
                sha = MANIFESTS[ds_dir.name]["slice_sha256"]
                dest = cache_root / ds_dir.name / sha
                if dest.exists():
                    shutil.rmtree(dest)
                dest.parent.mkdir(parents=True, exist_ok=True)
                shutil.copytree(ds_dir, dest)
    for ds_id, mf in MANIFESTS.items():
        cached_dir = cache_root / ds_id / mf["slice_sha256"]
        link_dir = slices_root / ds_id
        if link_dir.exists() or link_dir.is_symlink():
            if link_dir.is_symlink():
                link_dir.unlink()
            else:
                shutil.rmtree(link_dir)
        link_dir.mkdir(parents=True, exist_ok=True)
        for src_p in cached_dir.rglob("*"):
            if src_p.is_file():
                dst_p = link_dir / src_p.relative_to(cached_dir)
                dst_p.parent.mkdir(parents=True, exist_ok=True)
                try:
                    os.link(src_p, dst_p)
                except OSError:
                    shutil.copy2(src_p, dst_p)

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
    if "==" in pkg:
        dist_name, req_ver = pkg.split("==", 1)
        try:
            if importlib.metadata.version(dist_name.strip()) != req_ver.strip():
                missing_pkgs.append(pkg)
        except importlib.metadata.PackageNotFoundError:
            missing_pkgs.append(pkg)
    else:
        dist_name = pkg.split(">=")[0].split("<=")[0].split("~=")[0].strip()
        try:
            importlib.metadata.version(dist_name)
        except importlib.metadata.PackageNotFoundError:
            try:
                importlib.import_module(dist_name.replace("-", "_"))
            except ImportError:
                missing_pkgs.append(pkg)
if missing_pkgs:
    subprocess.run(["uv", "pip", "install", "--system", *missing_pkgs], check=True)
t_env_s = time.monotonic() - t_env0

env = os.environ.copy()
env["QUANT_SLICE_DIR"] = str(slices_root)
env["QUANT_OUTPUT_DIR"] = str(out_root)
cwd = str(code_root) if any(code_root.iterdir()) else str(job_root)

def _probe_hw():
    mem_kb = 0
    with open("/proc/meminfo", "r", encoding="utf-8") as mf_f:
        for line in mf_f:
            if line.startswith("MemTotal:"):
                mem_kb = int(line.split()[1])
                break
    hw = {{"cpus": os.cpu_count(), "mem_gib": round(mem_kb / 1024 / 1024, 2)}}
    try:
        g = subprocess.run(["nvidia-smi", "--query-gpu=name,memory.total", "--format=csv,noheader"], capture_output=True, text=True, timeout=5)
        if g.returncode == 0 and g.stdout.strip():
            hw["gpu"] = g.stdout.strip()
    except Exception:
        pass
    return hw

def _finalize_outputs(rc, t_comp_s):
    status = {{
        "exit_code": int(rc),
        "t_env_s": round(t_env_s, 4),
        "t_compute_s": round(t_comp_s, 4),
        "hardware": _probe_hw(),
    }}
    (out_root / "_runner_status.json").write_text(json.dumps(status), encoding="utf-8")
    out_entries = []
    for p in sorted(out_root.rglob("*")):
        if p.is_file() and p.name not in ("output_manifest.json", "run.rc"):
            rel = p.relative_to(out_root).as_posix()
            out_entries.append({{"rel_path": rel, "sha256": _sha256(p), "size_bytes": p.stat().st_size}})
    out_sha = hashlib.sha256(json.dumps(out_entries, sort_keys=True, separators=(",", ":")).encode()).hexdigest()
    (out_root / "output_manifest.json").write_text(
        json.dumps({{"files": out_entries, "output_sha256": out_sha}}, indent=2), encoding="utf-8"
    )
    out_tar = Path(f"/content/out_{{JOB_ID}}.tar.gz")
    with tarfile.open(out_tar, "w:gz") as tf:
        tf.add(out_root, arcname=".")
    if bundle_tar.exists():
        bundle_tar.unlink()
    (out_root / "run.rc").write_text(str(int(rc)), encoding="utf-8")
    print("COLAB_RUNNER_STATUS:" + json.dumps(status))

if DETACHED:
    launched_flag = job_root / "_launched.flag"
    if launched_flag.is_file():
        print("COLAB_JOB_LAUNCHED:already_running")
    else:
        runner_py = job_root / "_detached_run.py"
        runner_py.write_text(
            "import hashlib, json, os, subprocess, tarfile, time\\n"
            "from pathlib import Path\\n"
            f"COMMAND = {{COMMAND!r}}\\n"
            f"cwd = {{cwd!r}}\\n"
            f"out_root = Path({{str(out_root)!r}})\\n"
            f"bundle_tar = Path({{str(bundle_tar)!r}})\\n"
            f"out_tar = Path('/content/out_' + {{JOB_ID!r}} + '.tar.gz')\\n"
            f"t_env_s = {{t_env_s!r}}\\n"
            "def _sha256(p):\\n"
            "    h = hashlib.sha256()\\n"
            "    with p.open('rb') as f:\\n"
            "        for c in iter(lambda: f.read(1048576), b''): h.update(c)\\n"
            "    return h.hexdigest()\\n"
            "env = os.environ.copy()\\n"
            f"env['QUANT_SLICE_DIR'] = {{str(slices_root)!r}}\\n"
            f"env['QUANT_OUTPUT_DIR'] = {{str(out_root)!r}}\\n"
            "t0 = time.monotonic()\\n"
            "rc = 127\\n"
            "with (out_root / 'run.log').open('w', encoding='utf-8') as lf:\\n"
            "    try:\\n"
            "        proc = subprocess.run(COMMAND, cwd=cwd, env=env, stdout=lf, stderr=subprocess.STDOUT)\\n"
            "        rc = proc.returncode\\n"
            "    except Exception as exc:\\n"
            "        lf.write(f'SPAWN_ERROR:{{type(exc).__name__}}:{{exc}}' + chr(10))\\n"
            "        rc = 127\\n"
            "t_comp = time.monotonic() - t0\\n"
            "mem_kb = 0\\n"
            "with open('/proc/meminfo', 'r', encoding='utf-8') as mf_f:\\n"
            "    for line in mf_f:\\n"
            "        if line.startswith('MemTotal:'): mem_kb = int(line.split()[1]); break\\n"
            "hw = {{'cpus': os.cpu_count(), 'mem_gib': round(mem_kb/1024/1024, 2)}}\\n"
            "try:\\n"
            "    g = subprocess.run(['nvidia-smi', '--query-gpu=name,memory.total', '--format=csv,noheader'], capture_output=True, text=True, timeout=5)\\n"
            "    if g.returncode == 0 and g.stdout.strip(): hw['gpu'] = g.stdout.strip()\\n"
            "except Exception: pass\\n"
            "status = {{'exit_code': rc, 't_env_s': round(t_env_s, 4), 't_compute_s': round(t_comp, 4), 'hardware': hw}}\\n"
            "(out_root / '_runner_status.json').write_text(json.dumps(status), encoding='utf-8')\\n"
            "out_entries = []\\n"
            "for p in sorted(out_root.rglob('*')):\\n"
            "    if p.is_file() and p.name not in ('output_manifest.json', 'run.rc'):\\n"
            "        out_entries.append({{'rel_path': p.relative_to(out_root).as_posix(), 'sha256': _sha256(p), 'size_bytes': p.stat().st_size}})\\n"
            "out_sha = hashlib.sha256(json.dumps(out_entries, sort_keys=True, separators=(',', ':')).encode()).hexdigest()\\n"
            "(out_root / 'output_manifest.json').write_text(json.dumps({{'files': out_entries, 'output_sha256': out_sha}}, indent=2), encoding='utf-8')\\n"
            "with tarfile.open(out_tar, 'w:gz') as tf: tf.add(out_root, arcname='.')\\n"
            "if bundle_tar.exists(): bundle_tar.unlink()\\n"
            "(out_root / 'run.rc').write_text(str(rc), encoding='utf-8')\\n",
            encoding="utf-8",
        )
        launched_flag.write_text("1", encoding="utf-8")
        proc = subprocess.Popen(
            [sys.executable, str(runner_py)],
            cwd=cwd,
            stdin=subprocess.DEVNULL,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            start_new_session=True,
        )
        print(f"COLAB_JOB_LAUNCHED:{{proc.pid}}")
else:
    t_comp0 = time.monotonic()
    proc = subprocess.run(COMMAND, cwd=cwd, env=env, capture_output=True, text=True)
    t_compute_s = time.monotonic() - t_comp0
    (out_root / "run.log").write_text((proc.stdout or "") + ("\\n" + proc.stderr if proc.stderr else ""), encoding="utf-8")
    _finalize_outputs(proc.returncode, t_compute_s)
""".lstrip()


def _parse_session_names(stdout: str) -> set[str]:
    names: set[str] = set()
    for line in (stdout or "").splitlines():
        stripped = line.strip()
        if not stripped or stripped.startswith("[colab]") or stripped.startswith("─"):
            continue
        first_tok = stripped.split()[0].strip("[]")
        if first_tok and first_tok != "?":
            names.add(first_tok)
    return names


class ColabRunner:
    """Execute a JobSpec on an ephemeral or pooled Google Colab VM via `colab --auth=adc`."""

    def __init__(
        self,
        repo_root: Path | None = None,
        colab_bin: str = DEFAULT_COLAB_BIN,
        coord_dir: Path | None = None,
    ) -> None:
        self.repo_root = (repo_root or Path.cwd()).resolve()
        self.colab_bin = colab_bin
        env_coord = os.environ.get("QUANT_LAB_COORD_DIR", "").strip()
        if coord_dir is not None:
            self.coord_dir = Path(coord_dir).resolve()
        elif env_coord:
            self.coord_dir = Path(env_coord).resolve()
        else:
            self.coord_dir = self.repo_root / ".workspace" / "colab_pools"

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

    def _run_cli_with_retry(
        self,
        cfg_path: Path,
        args: list[str],
        *,
        timeout_s: int = 180,
        max_attempts: int = 3,
        backoff_s: float = 2.0,
    ) -> subprocess.CompletedProcess[str]:
        """Retry idempotent file transfers (upload/download) on transient CLI/HTTP errors."""
        for attempt in range(1, max_attempts + 1):
            try:
                return self._run_cli(cfg_path, args, timeout_s=timeout_s, check=True)
            except (subprocess.CalledProcessError, subprocess.TimeoutExpired):
                if attempt >= max_attempts:
                    raise
                time.sleep(backoff_s * attempt)
        raise AssertionError("unreachable")

    def _check_session_presence(self, cfg_path: Path, session: str) -> bool | None:
        """Return True if present, False if rc==0 and absent, None if readback failed."""
        try:
            proc = self._run_cli(cfg_path, ["sessions"], timeout_s=30, check=False)
        except (subprocess.TimeoutExpired, OSError):
            return None
        if proc.returncode != 0:
            return None
        return session in _parse_session_names(proc.stdout or "")

    def _session_exists(self, cfg_path: Path, session: str) -> bool:
        return self._check_session_presence(cfg_path, session) is True

    def _remote_cached_digests(
        self, cfg_path: Path, session: str, job_id: str
    ) -> dict[str, dict[str, str]]:
        probe = (
            "import json\nfrom pathlib import Path\n"
            "res = {}\n"
            "root = Path('/content/cache_slices')\n"
            "if root.exists():\n"
            "  for ds_dir in root.iterdir():\n"
            "    if ds_dir.is_dir():\n"
            "      for sha_dir in ds_dir.iterdir():\n"
            "        mf = sha_dir / 'slice_manifest.json'\n"
            "        if mf.is_file():\n"
            "          res.setdefault(ds_dir.name, {})[json.loads(mf.read_text())['slice_sha256']] = str(sha_dir)\n"
            "print('CACHED_SLICES:' + json.dumps(res))\n"
        )
        with tempfile.NamedTemporaryFile("w", suffix=".py", delete=False, encoding="utf-8") as f:
            f.write(probe)
            probe_path = Path(f.name)
        try:
            proc = self._run_cli(
                cfg_path,
                ["exec", "-s", session, "--timeout", "30", "-f", str(probe_path)],
                timeout_s=45,
                check=False,
            )
        finally:
            probe_path.unlink(missing_ok=True)
        for line in (proc.stdout or "").splitlines():
            if line.startswith("CACHED_SLICES:"):
                return json.loads(line.split(":", 1)[1])
        return {}

    def _poll_remote_job(
        self,
        cfg_path: Path,
        session: str,
        remote_run_id: str,
        *,
        timeout_s: int,
        poll_interval_s: float = 5.0,
        max_retries: int = 3,
    ) -> int:
        deadline = time.monotonic() + max(10, timeout_s)
        consecutive_failures = 0
        poll_py_content = (
            "from pathlib import Path\n"
            f"rc_p = Path('/content/jobs/{remote_run_id}/out/run.rc')\n"
            f"tar_p = Path('/content/out_{remote_run_id}.tar.gz')\n"
            "if rc_p.is_file() and tar_p.is_file():\n"
            "    print('POLL_DONE:' + rc_p.read_text().strip())\n"
            "else:\n"
            "    print('POLL_RUNNING')\n"
        )
        while True:
            if time.monotonic() >= deadline:
                raise TimeoutError(f"REMOTE_JOB_TIMED_OUT:{remote_run_id}")
            with tempfile.NamedTemporaryFile("w", suffix=".py", delete=False, encoding="utf-8") as pf:
                pf.write(poll_py_content)
                poll_path = Path(pf.name)
            try:
                proc = self._run_cli(
                    cfg_path,
                    ["exec", "-s", session, "--timeout", "30", "-f", str(poll_path)],
                    timeout_s=45,
                    check=False,
                )
            except subprocess.TimeoutExpired:
                proc = None
            finally:
                poll_path.unlink(missing_ok=True)

            if proc is not None and proc.returncode == 0:
                out = proc.stdout or ""
                for line in out.splitlines():
                    if line.startswith("POLL_DONE:"):
                        return int(line.split(":", 1)[1].strip())
                if "POLL_RUNNING" in out:
                    consecutive_failures = 0
                    time.sleep(min(poll_interval_s, max(0.05, deadline - time.monotonic())))
                    continue

            consecutive_failures += 1
            if consecutive_failures > max_retries:
                raise RuntimeError(f"REMOTE_POLL_FAILED:{remote_run_id}:retries={consecutive_failures}")
            time.sleep(min(poll_interval_s, max(0.05, deadline - time.monotonic())))

    def _stop_and_verify(self, cfg_path: Path, session: str) -> str:
        try:
            stop_proc = self._run_cli(cfg_path, ["stop", "-s", session], timeout_s=60, check=False)
        except (subprocess.TimeoutExpired, OSError):
            return "UNCERTAIN"
        if stop_proc.returncode != 0:
            return "UNCERTAIN"
        presence = self._check_session_presence(cfg_path, session)
        return "VERIFIED" if presence is False else "UNCERTAIN"

    def stop_session(self, session: str, cfg_path: Path | None = None) -> str:
        resolved_cfg = cfg_path or (self.coord_dir / f"{_sanitize_name(session)}.json")
        lock_path = resolved_cfg.with_suffix(".lock")
        with _file_lock(lock_path):
            status = self._stop_and_verify(resolved_cfg, session)
            meta_path = resolved_cfg.with_suffix(".meta.json")
            if status == "VERIFIED":
                meta_path.unlink(missing_ok=True)
            return status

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
                with tempfile.NamedTemporaryFile(
                    "w", suffix=".json", delete=False, encoding="utf-8"
                ) as mf_tmp:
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
        attempt_id = f"att-{uuid.uuid4().hex[:12]}"
        remote_run_id = f"{safe_job}_{attempt_id}"
        hw_prof = hw_profile(spec)
        source_commit = _source_commit_identity(self.repo_root)

        with tempfile.TemporaryDirectory(prefix=f"ql-colab-{safe_job}-") as tmp_str:
            tmp = Path(tmp_str)
            resolved_slices, snap_meta = _resolve_job_context(
                spec, self.repo_root, work_dir=tmp, backend="colab"
            )
            effective_spec = dataclasses.replace(spec, dataset_slices=resolved_slices)
            code_manifest, code_sha256 = _build_code_manifest(
                self.repo_root, spec.code_paths, spec.command
            )
            pre_digests = {
                s.dataset_id: build_slice_manifest(s)["slice_sha256"]
                for s in effective_spec.dataset_slices
            }
            job_key = _compute_job_key(
                spec=spec,
                backend="colab",
                code_sha256=code_sha256,
                slice_digests=pre_digests,
                snapshot_meta=snap_meta,
                source_commit=source_commit,
            )

            with _file_lock(out_dir / f".lock-{job_key[:16]}"):
                cached_res = _try_load_cached_result(spec, out_dir, job_key)
                if cached_res is not None:
                    return cached_res

                state_path = out_dir / f"_job_state_{job_key[:16]}.json"
                if not spec.force_rerun and state_path.is_file():
                    prev_state = json.loads(state_path.read_text(encoding="utf-8"))
                    if prev_state.get("status") == "INTERRUPTED":
                        raise ValueError(
                            f"INTERRUPTED_JOB_REQUIRES_RECONCILIATION:{job_key}:{prev_state.get('attempt_id')}"
                        )

                if spec.session_pool:
                    self.coord_dir.mkdir(parents=True, exist_ok=True)
                    pool_slug = _sanitize_name(spec.session_pool)
                    session = f"ql-pool-{pool_slug}-{hw_prof}"
                    cfg_path = self.coord_dir / f"{session}.json"
                    meta_path = self.coord_dir / f"{session}.meta.json"
                    pool_lock_path = self.coord_dir / f"{session}.lock"
                else:
                    cfg_path = tmp / "sessions.json"
                    session = f"ql-{safe_job}-{uuid.uuid4().hex[:6]}"
                    meta_path = None
                    pool_lock_path = tmp / "ephemeral.lock"

                teardown_status = "N/A"
                upload_bytes = 0
                reused = False
                remote_started = False

                try:
                    with _file_lock(pool_lock_path):
                        t_start0 = time.monotonic()
                        if spec.session_pool and self._session_exists(cfg_path, session):
                            now = time.time()
                            expired = False
                            if meta_path and meta_path.is_file():
                                pmeta = json.loads(meta_path.read_text(encoding="utf-8"))
                                if (now - float(pmeta.get("created_at", now))) > spec.pool_ttl_s:
                                    expired = True
                                if (now - float(pmeta.get("last_used_at", now))) > spec.pool_idle_ttl_s:
                                    expired = True
                                if pmeta.get("hw_profile") != hw_prof:
                                    expired = True
                            if expired:
                                evict_status = self._stop_and_verify(cfg_path, session)
                                if evict_status != "VERIFIED":
                                    raise RuntimeError(f"COLAB_POOL_EVICTION_UNCERTAIN:{session}")
                            else:
                                reused = True

                        try:
                            if not reused:
                                new_args = ["new", "-s", session]
                                if spec.gpu:
                                    new_args.extend(["--gpu", spec.gpu])
                                if spec.high_mem:
                                    new_args.append("--high-mem")
                                self._run_cli(cfg_path, new_args, timeout_s=180)
                                if meta_path is not None:
                                    _atomic_write_json(
                                        meta_path,
                                        {
                                            "session": session,
                                            "hw_profile": hw_prof,
                                            "created_at": time.time(),
                                            "last_used_at": time.time(),
                                        },
                                    )
                            t_startup_s = time.monotonic() - t_start0
                        except (subprocess.CalledProcessError, subprocess.TimeoutExpired, FileNotFoundError) as exc:
                            if spec.fallback_to_local and not remote_started:
                                if isinstance(exc, FileNotFoundError):
                                    return LocalRunner(self.repo_root).run(
                                        spec, fallback_reason=f"colab_alloc_failed:{type(exc).__name__}"
                                    )
                                clean_stop = self._stop_and_verify(cfg_path, session)
                                if clean_stop == "VERIFIED":
                                    return LocalRunner(self.repo_root).run(
                                        spec, fallback_reason=f"colab_alloc_failed:{type(exc).__name__}"
                                    )
                            raise

                        t_data0 = time.monotonic()
                        cached_slices = (
                            self._remote_cached_digests(cfg_path, session, spec.job_id)
                            if reused
                            else {}
                        )
                        slices_to_pack: list[DatasetSliceSpec] = []
                        for s in effective_spec.dataset_slices:
                            dig = pre_digests[s.dataset_id]
                            if dig not in cached_slices.get(s.dataset_id, {}):
                                slices_to_pack.append(s)

                        bundle_path = tmp / f"job_{remote_run_id}.tar.gz"
                        all_manifests, slice_digests = self._build_bundle(
                            effective_spec, slices_to_pack, bundle_path
                        )
                        remote_bundle = f"/content/job_{remote_run_id}.tar.gz"
                        upload_pairs, reassembly_specs = _prepare_upload_parts(
                            bundle_path,
                            remote_bundle,
                            tmp,
                            spec.upload_chunk_mb * 1024 * 1024,
                        )
                        for local_p, remote_p in upload_pairs:
                            upload_bytes += local_p.stat().st_size
                            self._run_cli_with_retry(
                                cfg_path,
                                ["upload", "-s", session, str(local_p), remote_p],
                                timeout_s=180,
                            )
                        t_data_s = time.monotonic() - t_data0

                        wrapper_path = tmp / f"exec_{remote_run_id}.py"
                        wrapper_path.write_text(
                            _build_remote_wrapper_script(
                                job_id=remote_run_id,
                                command=spec.command,
                                pip_packages=spec.pip_packages,
                                pool_mode=bool(spec.session_pool),
                                manifests=all_manifests,
                                code_manifest=code_manifest,
                                reassembly_specs=reassembly_specs,
                                detached=spec.detached,
                            ),
                            encoding="utf-8",
                        )
                        remote_started = True
                        if spec.detached:
                            exec_proc = self._run_cli_with_retry(
                                cfg_path,
                                ["exec", "-s", session, "--timeout", "45", "-f", str(wrapper_path)],
                                timeout_s=60,
                                max_attempts=2,
                                backoff_s=2.0,
                            )
                            self._poll_remote_job(
                                cfg_path,
                                session,
                                remote_run_id,
                                timeout_s=spec.timeout_s,
                            )
                        else:
                            exec_proc = self._run_cli(
                                cfg_path,
                                [
                                    "exec",
                                    "-s",
                                    session,
                                    "--timeout",
                                    str(max(30, spec.timeout_s)),
                                    "-f",
                                    str(wrapper_path),
                                ],
                                timeout_s=spec.timeout_s + 60,
                            )

                        t_ret0 = time.monotonic()
                        out_tar = tmp / f"out_{remote_run_id}.tar.gz"
                        self._run_cli_with_retry(
                            cfg_path,
                            ["download", "-s", session, f"/content/out_{remote_run_id}.tar.gz", str(out_tar)],
                            timeout_s=180,
                        )
                        staging_dir = out_dir / f".staging-{attempt_id}"
                        staging_dir.mkdir(parents=True, exist_ok=True)
                        try:
                            _safe_extract_tar(out_tar, staging_dir)
                            out_mf = _verify_output_manifest(
                                staging_dir, require_present=True, allow_runner_meta=False
                            )
                            assert out_mf is not None
                            for old_p in list(out_dir.rglob("*")):
                                if old_p.is_file():
                                    rel = old_p.relative_to(out_dir).as_posix()
                                    if not _is_runner_meta_rel(rel) and not rel.startswith(f".staging-{attempt_id}/"):
                                        old_p.unlink()
                            for item in staging_dir.rglob("*"):
                                if item.is_file():
                                    rel_p = item.relative_to(staging_dir)
                                    dest_file = out_dir / rel_p
                                    dest_file.parent.mkdir(parents=True, exist_ok=True)
                                    os.replace(item, dest_file)
                        finally:
                            shutil.rmtree(staging_dir, ignore_errors=True)
                        t_return_s = time.monotonic() - t_ret0

                        if spec.session_pool:
                            if meta_path and meta_path.is_file():
                                pmeta = json.loads(meta_path.read_text(encoding="utf-8"))
                                pmeta["last_used_at"] = time.time()
                                _atomic_write_json(meta_path, pmeta)
                            clean_py = tmp / "clean.py"
                            clean_py.write_text(
                                f"import shutil\nfrom pathlib import Path\n"
                                f"shutil.rmtree('/content/jobs/{remote_run_id}', ignore_errors=True)\n"
                                f"Path('/content/out_{remote_run_id}.tar.gz').unlink(missing_ok=True)\n",
                                encoding="utf-8",
                            )
                            self._run_cli(
                                cfg_path, ["exec", "-s", session, "-f", str(clean_py)], timeout_s=30, check=False
                            )
                            teardown_status = "POOLED_RETAINED"
                except BaseException as exc:
                    if not spec.session_pool:
                        teardown_status = self._stop_and_verify(cfg_path, session)
                    _atomic_write_json(
                        state_path,
                        {
                            "job_id": spec.job_id,
                            "job_key": job_key,
                            "attempt_id": attempt_id,
                            "session": session,
                            "remote_started": remote_started,
                            "teardown_status": teardown_status,
                            "status": "INTERRUPTED",
                            "error": f"{type(exc).__name__}:{exc}",
                            "updated_at": time.time(),
                        },
                    )
                    raise
                finally:
                    if not spec.session_pool and teardown_status == "N/A":
                        teardown_status = self._stop_and_verify(cfg_path, session)
                        if teardown_status == "UNCERTAIN" and sys.exc_info()[0] is None:
                            raise RuntimeError(f"COLAB_TEARDOWN_UNCERTAIN:{session}")

                if state_path.is_file():
                    state_path.unlink(missing_ok=True)

                status_file = out_dir / "_runner_status.json"
                if status_file.is_file():
                    status = json.loads(status_file.read_text(encoding="utf-8"))
                else:
                    status: _RunnerStatus = {
                        "exit_code": exec_proc.returncode,
                        "t_env_s": 0.0,
                        "t_compute_s": 0.0,
                        "hardware": {},
                    }

                receipt = _emit_tier1_sweep_receipt(
                    spec=spec,
                    backend="colab",
                    out_dir=out_dir,
                    slice_digests=slice_digests,
                    code_sha256=code_sha256,
                    job_key=job_key,
                    attempt_id=attempt_id,
                    exit_code=int(status["exit_code"]),
                    repo_root=self.repo_root,
                    snapshot_meta=snap_meta,
                    teardown_status=teardown_status,
                )
                t_total_s = time.monotonic() - t0
                res = RunResult(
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
                        hw_profile=hw_prof,
                        reused_session=reused,
                        upload_bytes=upload_bytes,
                    ),
                    slice_digests=slice_digests,
                    tier1_sweep_receipt=receipt,
                    job_key=job_key,
                    attempt_id=attempt_id,
                    reused_cached_result=False,
                    teardown_status=teardown_status,
                )
                _record_job_receipt(out_dir, res, output_sha256=out_mf["output_sha256"])
                return res


def run_batch(
    specs: list[JobSpec],
    *,
    backend: str = DEFAULT_BACKEND,
    repo_root: Path | None = None,
    stop_pools: bool = True,
) -> list[RunResult]:
    """Execute a list of JobSpecs and optionally tear down any pooled sessions afterward."""
    root = (repo_root or Path.cwd()).resolve()
    runner: LocalRunner | ColabRunner = (
        LocalRunner(repo_root=root) if backend == "local" else ColabRunner(repo_root=root)
    )
    results: list[RunResult] = []
    pools_used: set[str] = set()
    try:
        for sp in specs:
            if backend == "colab" and sp.session_pool:
                pools_used.add(f"ql-pool-{_sanitize_name(sp.session_pool)}-{hw_profile(sp)}")
            results.append(runner.run(sp))
    finally:
        if stop_pools and isinstance(runner, ColabRunner):
            uncertain_pools: list[str] = []
            for sess in sorted(pools_used):
                if runner.stop_session(sess) != "VERIFIED":
                    uncertain_pools.append(sess)
            if uncertain_pools and sys.exc_info()[0] is None:
                raise RuntimeError(f"COLAB_BATCH_TEARDOWN_UNCERTAIN:{','.join(uncertain_pools)}")
    return results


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

    batch_p = sub.add_parser("batch", help="Execute a JSON list of JobSpecs sharing pools")
    batch_p.add_argument("--backend", choices=("local", "colab"), default=DEFAULT_BACKEND)
    batch_p.add_argument("--spec", type=Path, required=True)
    batch_p.add_argument("--keep-pools", action="store_true")

    stop_p = sub.add_parser("stop", help="Stop a pooled Colab session")
    stop_p.add_argument("--session", required=True)
    stop_p.add_argument("--config", type=Path, default=None)

    args = parser.parse_args(argv)
    if args.action == "stop":
        status = ColabRunner().stop_session(args.session, cfg_path=args.config)
        print(json.dumps({"stopped": args.session, "teardown_status": status}))
        return 0 if status == "VERIFIED" else 1

    if args.action == "batch":
        raw_list = json.loads(args.spec.read_text(encoding="utf-8"))
        specs = [JobSpec.from_dict(item) for item in raw_list]
        res_list = run_batch(specs, backend=args.backend, stop_pools=not args.keep_pools)
        print(json.dumps([r.to_dict() for r in res_list], indent=2))
        return 0 if all(r.exit_code == 0 for r in res_list) else 1

    spec = JobSpec.from_json(args.spec)
    if args.record_db is not None and not spec.registry_db:
        spec = dataclasses.replace(spec, registry_db=str(args.record_db))
    runner: LocalRunner | ColabRunner = (
        LocalRunner() if args.backend == "local" else ColabRunner()
    )
    result = runner.run(spec)
    print(json.dumps(result.to_dict(), indent=2))
    return 0 if result.exit_code == 0 else result.exit_code


if __name__ == "__main__":
    raise SystemExit(main())
