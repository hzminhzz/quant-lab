#!/usr/bin/env python3
"""Representative Paid-Colab Acceptance Pilot (Workloads A & B).

Default mode (`--mode local-dry-run`) runs end-to-end using synthetic train-only
data and mocked Colab transport without spending Compute Units. Live execution
(`--mode live-pilot`) requires explicit `--authorize-paid-colab`.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import subprocess
import sys
import time
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any
from unittest import mock

import numpy as np
import polars as pl

SCRIPTS_DIR = Path(__file__).resolve().parent
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

import compute_runner as cr

WORKLOAD_SCRIPT = '''
import hashlib, json, os, sys
from pathlib import Path
import numpy as np
import polars as pl

lookback = int(sys.argv[1])
ridge_alpha = float(sys.argv[2])
slice_dir = Path(os.environ["QUANT_SLICE_DIR"])
out_dir = Path(os.environ["QUANT_OUTPUT_DIR"])
out_dir.mkdir(parents=True, exist_ok=True)

pq_files = sorted(slice_dir.rglob("*.parquet"))
if not pq_files:
    raise SystemExit("NO_PARQUET_FOUND")
df = pl.read_parquet(pq_files[0]).sort(["asset", "timestamp"])
df = df.with_columns([
    (pl.col("close").pct_change().over("asset")).alias("ret1"),
    (pl.col("close") / pl.col("close").rolling_mean(lookback).over("asset") - 1.0).alias("mom"),
    (pl.col("close").pct_change().rolling_std(lookback).over("asset")).alias("vol"),
]).drop_nulls()

X = np.column_stack([df["mom"].to_numpy(), df["vol"].to_numpy()])
y = df["ret1"].to_numpy()
xt_x = X.T @ X + ridge_alpha * np.eye(X.shape[1])
beta = np.linalg.solve(xt_x, X.T @ y)
pred = X @ beta
pnl = pred * y
sr = float(np.mean(pnl) / (np.std(pnl) + 1e-12) * np.sqrt(252 * 6))
summary = {
    "lookback": lookback,
    "ridge_alpha": ridge_alpha,
    "rows": int(df.height),
    "beta": [round(float(b), 8) for b in beta],
    "sharpe_proxy": round(sr, 6),
}
out_file = out_dir / "pilot_result.json"
out_file.write_text(json.dumps(summary, indent=2, sort_keys=True) + "\\n", encoding="utf-8")
print("PILOT_RESULT:" + json.dumps(summary, sort_keys=True))
'''.lstrip()


def _generate_synthetic_train_panel(dest: Path, *, n_assets: int = 8, n_bars: int = 1500) -> Path:
    rng = np.random.default_rng(42)
    t0 = datetime(2024, 1, 1, 0, 0, tzinfo=UTC)
    timestamps = [t0 + timedelta(hours=4 * i) for i in range(n_bars)]
    rows_ts, rows_asset, rows_close = [], [], []
    for a in range(n_assets):
        rets = rng.normal(0.0001, 0.015, size=n_bars)
        prices = 100.0 * np.exp(np.cumsum(rets))
        rows_ts.extend(timestamps)
        rows_asset.extend([f"ASSET_{a:02d}"] * n_bars)
        rows_close.extend(prices.tolist())
    df = pl.DataFrame({"timestamp": rows_ts, "asset": rows_asset, "close": rows_close})
    dest.parent.mkdir(parents=True, exist_ok=True)
    df.write_parquet(dest)
    return dest


class _MockColabTransport:
    """In-memory mocked Colab CLI simulating session pool, slice cache, and real local compute."""

    def __init__(self, work_root: Path) -> None:
        self.work_root = work_root
        self.active_sessions: set[str] = set()
        self.remote_fs = work_root / "remote_content"
        self.remote_fs.mkdir(parents=True, exist_ok=True)
        self.allocations = 0
        self.upload_calls = 0

    def __call__(
        self, cfg_path: Path, args: list[str], *, timeout_s: int = 120, check: bool = True
    ) -> subprocess.CompletedProcess[str]:
        cmd = args[0]
        if cmd == "sessions":
            out = "\n".join(f"{s}  running" for s in sorted(self.active_sessions))
            return subprocess.CompletedProcess(args, 0, stdout=out, stderr="")
        if cmd == "new":
            sess = args[args.index("-s") + 1]
            self.active_sessions.add(sess)
            self.allocations += 1
            return subprocess.CompletedProcess(args, 0, stdout=f"created {sess}", stderr="")
        if cmd == "stop":
            sess = args[args.index("-s") + 1]
            self.active_sessions.discard(sess)
            return subprocess.CompletedProcess(args, 0, stdout=f"stopped {sess}", stderr="")
        if cmd == "upload":
            self.upload_calls += 1
            local_p = Path(args[3])
            remote_p = args[4]
            dst = self.remote_fs / remote_p.lstrip("/")
            dst.parent.mkdir(parents=True, exist_ok=True)
            dst.write_bytes(local_p.read_bytes())
            return subprocess.CompletedProcess(args, 0, stdout="uploaded", stderr="")
        if cmd == "exec":
            script_p = Path(args[args.index("-f") + 1])
            txt = script_p.read_text(encoding="utf-8")
            # Redirect /content paths in mock exec to self.remote_fs
            patched = txt.replace('"/content', f'"{self.remote_fs}/content').replace("'/content", f"'{self.remote_fs}/content")
            if "POLL_DONE:" in patched:
                proc = subprocess.run([sys.executable, "-c", patched], capture_output=True, text=True, check=False)
                return proc
            proc = subprocess.run([sys.executable, "-c", patched], capture_output=True, text=True, check=False)
            # Wait briefly if detached child was launched
            if "COLAB_JOB_LAUNCHED:" in (proc.stdout or ""):
                time.sleep(0.1)
            return proc
        if cmd == "download":
            remote_p = args[3]
            local_p = Path(args[4])
            src = self.remote_fs / remote_p.lstrip("/")
            if not src.is_file():
                return subprocess.CompletedProcess(args, 1, stdout="", stderr=f"missing {src}")
            local_p.write_bytes(src.read_bytes())
            return subprocess.CompletedProcess(args, 0, stdout="downloaded", stderr="")
        return subprocess.CompletedProcess(args, 0, stdout="", stderr="")


def run_pilot(args: argparse.Namespace) -> dict[str, Any]:
    if args.mode == "live-pilot" and not args.authorize_paid_colab:
        raise SystemExit("REFUSED: --mode live-pilot requires explicit --authorize-paid-colab")

    out_root = Path(args.output_dir).resolve()
    out_root.mkdir(parents=True, exist_ok=True)
    repo_root = out_root / "pilot_workspace"
    repo_root.mkdir(parents=True, exist_ok=True)
    script_path = repo_root / "pilot_screen.py"
    script_path.write_text(WORKLOAD_SCRIPT, encoding="utf-8")

    if args.dataset_path:
        ds_path = Path(args.dataset_path).resolve()
    else:
        ds_path = _generate_synthetic_train_panel(repo_root / "data" / "train_panel.parquet")

    cutoff_iso = "2024-10-01T00:00:00Z"
    transport = _MockColabTransport(out_root / "mock_colab") if args.mode == "local-dry-run" else None

    report: dict[str, Any] = {
        "mode": args.mode,
        "dataset_path": str(ds_path),
        "cutoff_utc": cutoff_iso,
        "workload_a": {},
        "workload_b": {},
    }

    # --- Workload A: Single Compute-Intensive Job (Local Baseline vs Colab + Idempotent Replay) ---
    spec_a_local = cr.JobSpec(
        job_id="pilot-a-local",
        command=[sys.executable, "pilot_screen.py", "24", "0.01"],
        code_paths=["pilot_screen.py"],
        dataset_slices=[cr.DatasetSliceSpec(dataset_id="pilot_panel", source_path=ds_path)],
        output_dir=str(out_root / "workload_a_local"),
        split="train",
        train_cutoff_utc=cutoff_iso,
    )
    res_a_local = cr.LocalRunner(repo_root=repo_root).run(spec_a_local)

    colab_py = sys.executable if args.mode == "local-dry-run" else "python3"

    spec_a_colab = cr.JobSpec(
        job_id="pilot-a-colab",
        command=[colab_py, "pilot_screen.py", "24", "0.01"],
        code_paths=["pilot_screen.py"],
        dataset_slices=[cr.DatasetSliceSpec(dataset_id="pilot_panel", source_path=ds_path)],
        output_dir=str(out_root / "workload_a_colab"),
        split="train",
        train_cutoff_utc=cutoff_iso,
        gpu=args.gpu,
        high_mem=True,
        timeout_s=180,
        detached=True,
    )

    if transport is not None:
        with mock.patch.object(cr.ColabRunner, "_run_cli", transport):
            res_a_colab = cr.ColabRunner(repo_root=repo_root).run(spec_a_colab)
            res_a_replay = cr.ColabRunner(repo_root=repo_root).run(spec_a_colab)
    else:
        res_a_colab = cr.ColabRunner(repo_root=repo_root).run(spec_a_colab)
        res_a_replay = cr.ColabRunner(repo_root=repo_root).run(spec_a_colab)

    local_sha = hashlib.sha256((out_root / "workload_a_local" / "pilot_result.json").read_bytes()).hexdigest()
    colab_sha = hashlib.sha256((out_root / "workload_a_colab" / "pilot_result.json").read_bytes()).hexdigest()

    report["workload_a"] = {
        "local_exit_code": res_a_local.exit_code,
        "local_total_s": res_a_local.telemetry.t_total_s,
        "colab_exit_code": res_a_colab.exit_code,
        "colab_total_s": res_a_colab.telemetry.t_total_s,
        "colab_upload_bytes": res_a_colab.telemetry.upload_bytes,
        "colab_teardown_status": res_a_colab.teardown_status,
        "output_parity_sha256_match": local_sha == colab_sha,
        "idempotent_replay_reused_cache": res_a_replay.reused_cached_result,
    }

    # --- Workload B: 8-Job Shared-Dataset Batch on Hardware-Keyed Pool ---
    batch_specs = [
        cr.JobSpec(
            job_id=f"pilot-b-{i:02d}",
            command=[colab_py, "pilot_screen.py", str(12 + 6 * i), "0.01"],
            code_paths=["pilot_screen.py"],
            dataset_slices=[cr.DatasetSliceSpec(dataset_id="pilot_panel", source_path=ds_path)],
            output_dir=str(out_root / "workload_b" / f"job_{i:02d}"),
            split="train",
            train_cutoff_utc=cutoff_iso,
            session_pool="pilot-pool",
            high_mem=True,
            timeout_s=180,
            detached=True,
        )
        for i in range(8)
    ]

    if transport is not None:
        with mock.patch.object(cr.ColabRunner, "_run_cli", transport):
            batch_res = cr.run_batch(batch_specs, backend="colab", repo_root=repo_root, stop_pools=True)
            remaining_sessions = sorted(transport.active_sessions)
    else:
        batch_res = cr.run_batch(batch_specs, backend="colab", repo_root=repo_root, stop_pools=True)
        proc = subprocess.run([cr.DEFAULT_COLAB_BIN, "--auth=adc", "sessions"], capture_output=True, text=True, check=False)
        remaining_sessions = sorted(cr._parse_session_names(proc.stdout))

    cold_bytes = batch_res[0].telemetry.upload_bytes
    warm_bytes = [r.telemetry.upload_bytes for r in batch_res[1:]]
    naive_total = cold_bytes * len(batch_res)
    actual_total = sum(r.telemetry.upload_bytes for r in batch_res)
    transfer_reduction_pct = round((1.0 - actual_total / max(1, naive_total)) * 100.0, 2)

    report["workload_b"] = {
        "jobs": len(batch_res),
        "all_exit_zero": all(r.exit_code == 0 for r in batch_res),
        "cold_upload_bytes": cold_bytes,
        "warm_upload_bytes_avg": round(sum(warm_bytes) / max(1, len(warm_bytes)), 1),
        "naive_total_bytes": naive_total,
        "actual_total_bytes": actual_total,
        "transfer_reduction_pct": transfer_reduction_pct,
        "reused_session_count": sum(1 for r in batch_res if r.telemetry.reused_session),
        "remaining_active_sessions": remaining_sessions,
    }

    (out_root / "pilot_report.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    return report


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Representative Paid-Colab Acceptance Pilot")
    parser.add_argument("--mode", choices=("local-dry-run", "live-pilot"), default="local-dry-run")
    parser.add_argument("--authorize-paid-colab", action="store_true")
    parser.add_argument("--dataset-path", type=Path, default=None)
    parser.add_argument("--gpu", default=None)
    parser.add_argument("--output-dir", type=Path, default=Path("/tmp/ql-colab-pilot"))
    args = parser.parse_args(argv)
    report = run_pilot(args)
    wa = report["workload_a"]
    wb = report["workload_b"]
    passed = (
        wa.get("local_exit_code") == 0
        and wa.get("colab_exit_code") == 0
        and wa.get("output_parity_sha256_match") is True
        and wa.get("idempotent_replay_reused_cache") is True
        and wb.get("all_exit_zero") is True
        and float(wb.get("transfer_reduction_pct", 0.0)) >= 70.0
        and wb.get("remaining_active_sessions") == []
    )
    report["acceptance_passed"] = passed
    print(json.dumps(report, indent=2))
    return 0 if passed else 1


if __name__ == "__main__":
    raise SystemExit(main())
