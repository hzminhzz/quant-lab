"""Tests for scripts/compute_runner.py (Phase 1 acceptance suite)."""

from __future__ import annotations

import hashlib
import json
import subprocess
import sys
from datetime import UTC, datetime
from pathlib import Path
from unittest import mock

import polars as pl
import pytest
import yaml

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "scripts"))
import compute_runner as cr


def test_local_runner_end_to_end(tmp_path: Path) -> None:
    data_dir = tmp_path / "data"
    data_dir.mkdir()
    parquet_stub = data_dir / "part_001.parquet"
    parquet_stub.write_bytes(b"PAR1stub-data-001")

    script = tmp_path / "job.py"
    script.write_text(
        "import json, os\n"
        "from pathlib import Path\n"
        "sdir = Path(os.environ['QUANT_SLICE_DIR']) / 'ds1'\n"
        "odir = Path(os.environ['QUANT_OUTPUT_DIR'])\n"
        "size = (sdir / 'part_001.parquet').stat().st_size\n"
        "(odir / 'summary.json').write_text(json.dumps({'size': size}))\n",
        encoding="utf-8",
    )

    out_dir = tmp_path / "out"
    spec = cr.JobSpec(
        job_id="local-e2e",
        command=[sys.executable, str(script)],
        code_paths=[],
        dataset_slices=[cr.DatasetSliceSpec(dataset_id="ds1", source_path=data_dir)],
        output_dir=str(out_dir),
    )

    result = cr.LocalRunner(repo_root=tmp_path).run(spec)
    assert result.exit_code == 0
    assert json.loads((out_dir / "summary.json").read_text()) == {"size": len(b"PAR1stub-data-001")}
    assert result.telemetry.backend == "local"
    assert result.telemetry.t_total_s >= 0.0
    assert "ds1" in result.slice_digests


def test_corrupted_partition_rejected(tmp_path: Path) -> None:
    data_dir = tmp_path / "data"
    data_dir.mkdir()
    part = data_dir / "part.parquet"
    part.write_bytes(b"valid-bytes")

    spec = cr.DatasetSliceSpec(dataset_id="ds_corrupt", source_path=data_dir)
    manifest = cr.build_slice_manifest(spec)

    part.write_bytes(b"tampered-bytes")
    with pytest.raises(ValueError, match="SLICE_DIGEST_MISMATCH"):
        cr.verify_slice_manifest(data_dir, manifest)


def test_holdout_and_private_paths_rejected(tmp_path: Path) -> None:
    holdout_dir = tmp_path / "data" / "holdout" / "indices"
    holdout_dir.mkdir(parents=True)
    private_dir = tmp_path / "private_wallet_data"
    private_dir.mkdir(parents=True)

    with pytest.raises(ValueError, match="FORBIDDEN_SLICE_PATH"):
        cr.DatasetSliceSpec(dataset_id="bad_holdout", source_path=holdout_dir)

    with pytest.raises(ValueError, match="FORBIDDEN_SLICE_PATH"):
        cr.DatasetSliceSpec(dataset_id="bad_private", source_path=private_dir)


def test_colab_runner_guarantees_teardown_on_error(tmp_path: Path) -> None:
    data_dir = tmp_path / "data"
    data_dir.mkdir()
    (data_dir / "part.parquet").write_bytes(b"ok")

    spec = cr.JobSpec(
        job_id="fail-mid-job",
        command=["python3", "-c", "print(1)"],
        code_paths=[],
        dataset_slices=[cr.DatasetSliceSpec(dataset_id="ds1", source_path=data_dir)],
        output_dir=str(tmp_path / "out"),
    )

    calls: list[list[str]] = []

    def fake_run(cmd, **kwargs):
        calls.append(list(cmd))
        if "upload" in cmd:
            raise subprocess.CalledProcessError(1, cmd, stderr="simulated upload failure")
        return subprocess.CompletedProcess(cmd, 0, stdout="", stderr="")

    with (
        mock.patch.object(cr.subprocess, "run", side_effect=fake_run),
        pytest.raises(subprocess.CalledProcessError),
    ):
        cr.ColabRunner(repo_root=tmp_path).run(spec)

    assert any("new" in c and "--auth=adc" in c for c in calls)
    assert any("stop" in c and "--auth=adc" in c for c in calls)


def test_colab_runner_forwards_gpu_and_high_mem(tmp_path: Path) -> None:
    data_dir = tmp_path / "data"
    data_dir.mkdir()
    (data_dir / "part.parquet").write_bytes(b"ok")

    spec = cr.JobSpec.from_dict(
        {
            "job_id": "highmem-flags",
            "command": ["python3", "-c", "print(1)"],
            "code_paths": [],
            "dataset_slices": [{"dataset_id": "ds1", "source_path": str(data_dir)}],
            "output_dir": str(tmp_path / "out"),
            "gpu": "T4",
            "high_mem": True,
        }
    )
    assert spec.high_mem is True

    calls: list[list[str]] = []

    def fake_run(cmd, **kwargs):
        calls.append(list(cmd))
        if "upload" in cmd:
            raise subprocess.CalledProcessError(1, cmd, stderr="stop after new")
        return subprocess.CompletedProcess(cmd, 0, stdout="", stderr="")

    with (
        mock.patch.object(cr.subprocess, "run", side_effect=fake_run),
        pytest.raises(subprocess.CalledProcessError),
    ):
        cr.ColabRunner(repo_root=tmp_path).run(spec)

    new_calls = [c for c in calls if "new" in c]
    assert len(new_calls) == 1
    assert "--gpu" in new_calls[0]
    assert "T4" in new_calls[0]
    assert "--high-mem" in new_calls[0]
    assert any("stop" in c for c in calls)


def test_primary_route_defaults_to_colab_high_mem(tmp_path: Path) -> None:
    data_dir = tmp_path / "data"
    data_dir.mkdir()
    (data_dir / "part.parquet").write_bytes(b"ok")

    spec_default = cr.JobSpec.from_dict(
        {
            "job_id": "default-highmem",
            "command": ["python3", "-c", "print(1)"],
            "code_paths": [],
            "dataset_slices": [{"dataset_id": "ds1", "source_path": str(data_dir)}],
            "output_dir": str(tmp_path / "out"),
        }
    )
    assert spec_default.high_mem is True

    spec_std = cr.JobSpec.from_dict(
        {
            "job_id": "opt-out-highmem",
            "command": ["python3", "-c", "print(1)"],
            "code_paths": [],
            "dataset_slices": [{"dataset_id": "ds1", "source_path": str(data_dir)}],
            "output_dir": str(tmp_path / "out"),
            "high_mem": False,
        }
    )
    assert spec_std.high_mem is False

    calls: list[list[str]] = []

    def fake_run(cmd, **kwargs):
        calls.append(list(cmd))
        if "upload" in cmd:
            raise subprocess.CalledProcessError(1, cmd, stderr="stop after new")
        return subprocess.CompletedProcess(cmd, 0, stdout="", stderr="")

    with (
        mock.patch.object(cr.subprocess, "run", side_effect=fake_run),
        pytest.raises(subprocess.CalledProcessError),
    ):
        cr.ColabRunner(repo_root=tmp_path).run(spec_std)

    new_calls = [c for c in calls if "new" in c]
    assert len(new_calls) == 1
    assert "--high-mem" not in new_calls[0]


def test_cli_defaults_to_colab_backend(tmp_path: Path) -> None:
    spec_path = tmp_path / "job.json"
    spec_path.write_text(
        json.dumps(
            {
                "job_id": "cli-default",
                "command": ["python3", "-c", "print(1)"],
                "code_paths": [],
                "dataset_slices": [],
                "output_dir": str(tmp_path / "out"),
            }
        ),
        encoding="utf-8",
    )
    fake_result = cr.RunResult(
        job_id="cli-default",
        backend="colab",
        exit_code=0,
        output_dir=str(tmp_path / "out"),
        telemetry=cr.RunTelemetry(
            backend="colab",
            t_startup_s=0.1,
            t_env_s=0.0,
            t_data_s=0.1,
            t_compute_s=0.1,
            t_return_s=0.1,
            t_total_s=0.4,
            hardware={"cpus": 8, "mem_gib": 50.99},
        ),
        slice_digests={},
    )
    with mock.patch.object(cr.ColabRunner, "run", return_value=fake_result) as mock_run:
        rc = cr.main(["run", "--spec", str(spec_path)])
    assert rc == 0
    assert mock_run.called
    assert mock_run.call_args.args[0].high_mem is True


def _write_snapshot_repo(tmp_path: Path, parquet_bytes: bytes | None = None) -> str:
    data_dir = tmp_path / "data" / "exploratory"
    data_dir.mkdir(parents=True, exist_ok=True)
    parquet_path = data_dir / "crypto_perps_4h.parquet"
    if parquet_bytes is None:
        df = pl.DataFrame(
            {
                "timestamp": [
                    datetime(2024, 6, 1, 0, 0, tzinfo=UTC),
                    datetime(2024, 12, 31, 20, 0, tzinfo=UTC),
                    datetime(2025, 1, 1, 0, 0, tzinfo=UTC),
                    datetime(2025, 2, 1, 0, 0, tzinfo=UTC),
                ],
                "asset": ["BTCUSDT", "BTCUSDT", "BTCUSDT", "BTCUSDT"],
                "close": [60000.0, 90000.0, 91000.0, 95000.0],
            }
        )
        df.write_parquet(parquet_path)
    else:
        parquet_path.write_bytes(parquet_bytes)
    sha = hashlib.sha256(parquet_path.read_bytes()).hexdigest()

    contracts_dir = tmp_path / "contracts"
    contracts_dir.mkdir(parents=True, exist_ok=True)
    contract_doc = {
        "contract_id": "CRYPTO_PERPS_4H_V1",
        "asset_class": "crypto_perps",
        "frequency": "4h",
        "bars_per_year": 2190,
        "exploratory_data_path": "data/exploratory/crypto_perps_4h.parquet",
        "holdout_data_path": "data/holdout/crypto_perps_4h.parquet",
        "train_start": "2024-01-01T00:00:00Z",
        "val_start": "2025-01-01T00:00:00Z",
        "val_end": "2025-07-01T00:00:00Z",
        "holdout_start": "2025-07-01T00:00:00Z",
        "holdout_end": "2026-10-25T00:00:00Z",
        "n_folds": 4,
        "label_horizon_bars": 2,
        "embargo_bars": 1,
        "execution_delay_bars": 1,
        "execution_mode": "NEXT_BAR",
        "taker_fee_bps": 4.0,
        "slippage_bps": 2.0,
        "funding_bps_per_8h": 1.0,
        "min_expected_move_to_cost_ratio": 2.5,
        "data_snapshot_sha256": sha,
        "data_provenance": "verified_market",
    }
    (contracts_dir / "crypto_perps_4h_v1.yaml").write_text(
        yaml.safe_dump(contract_doc, sort_keys=False),
        encoding="utf-8",
    )
    return sha


def test_local_runner_resolves_market_and_contract_snapshots(tmp_path: Path) -> None:
    _write_snapshot_repo(tmp_path)
    script = tmp_path / "job.py"
    script.write_text(
        "import json, os\n"
        "from pathlib import Path\n"
        "import polars as pl\n"
        "p = Path(os.environ['QUANT_SLICE_DIR']) / 'CRYPTO_PERPS_4H_V1' / 'crypto_perps_4h.parquet'\n"
        "df = pl.read_parquet(p)\n"
        "odir = Path(os.environ['QUANT_OUTPUT_DIR'])\n"
        "(odir / 'out.json').write_text(json.dumps({'rows': df.height, 'max_ts': df['timestamp'].max().isoformat()}))\n",
        encoding="utf-8",
    )

    out_market = tmp_path / "out_market"
    spec_market = cr.JobSpec.from_dict(
        {
            "job_id": "snap-market",
            "command": [sys.executable, str(script)],
            "code_paths": [],
            "dataset_slices": [],
            "market": "crypto_perps/4h",
            "output_dir": str(out_market),
        }
    )
    assert spec_market.split == "train"
    res_market = cr.LocalRunner(repo_root=tmp_path).run(spec_market)
    assert res_market.exit_code == 0
    market_out = json.loads((out_market / "out.json").read_text())
    assert market_out["rows"] == 2
    assert market_out["max_ts"] == "2024-12-31T20:00:00+00:00"
    assert "CRYPTO_PERPS_4H_V1" in res_market.slice_digests

    out_contract = tmp_path / "out_contract"
    spec_contract = cr.JobSpec.from_dict(
        {
            "job_id": "snap-contract",
            "command": [sys.executable, str(script)],
            "code_paths": [],
            "dataset_slices": [],
            "contract": "CRYPTO_PERPS_4H_V1",
            "split": "exploratory",
            "output_dir": str(out_contract),
        }
    )
    res_contract = cr.LocalRunner(repo_root=tmp_path).run(spec_contract)
    assert res_contract.exit_code == 0
    contract_out = json.loads((out_contract / "out.json").read_text())
    assert contract_out["rows"] == 4
    assert contract_out["max_ts"] == "2025-02-01T00:00:00+00:00"

    with pytest.raises(ValueError, match="INVALID_SPLIT"):
        cr.JobSpec.from_dict(
            {
                "job_id": "snap-bad-split",
                "command": [sys.executable, "-c", "print(1)"],
                "code_paths": [],
                "dataset_slices": [],
                "market": "crypto_perps/4h",
                "split": "holdout",
                "output_dir": str(tmp_path / "out_bad_split"),
            }
        )


def test_local_runner_rejects_tampered_snapshot_and_conflicting_jobspec(tmp_path: Path) -> None:
    _write_snapshot_repo(tmp_path, b"PAR1valid-bytes")
    (tmp_path / "data" / "exploratory" / "crypto_perps_4h.parquet").write_bytes(b"PAR1tampered-bytes")

    spec = cr.JobSpec.from_dict(
        {
            "job_id": "snap-tampered",
            "command": [sys.executable, "-c", "print(1)"],
            "code_paths": [],
            "dataset_slices": [],
            "market": "crypto_perps/4h",
            "output_dir": str(tmp_path / "out"),
        }
    )
    with pytest.raises(ValueError, match="SNAPSHOT_SHA256_MISMATCH"):
        cr.LocalRunner(repo_root=tmp_path).run(spec)

    with pytest.raises(ValueError, match="JOBSPEC_CONFLICT"):
        cr.JobSpec.from_dict(
            {
                "job_id": "snap-conflict",
                "command": [sys.executable, "-c", "print(1)"],
                "code_paths": [],
                "dataset_slices": [],
                "market": "crypto_perps/4h",
                "contract": "CRYPTO_PERPS_4H_V1",
                "output_dir": str(tmp_path / "out_conflict"),
            }
        )
