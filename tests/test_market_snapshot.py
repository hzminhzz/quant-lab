"""Tests for warden.snapshot MarketSnapshot facade and `warden data catalog` CLI."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from warden.cli import main
from warden.contract_source import ArchivedContractRefused
from warden.lifecycle import ContractLifecycleBlocked
from warden.snapshot import (
    AmbiguousMarketSnapshotError,
    MarketSnapshotNotFoundError,
    list_market_snapshots,
    resolve_market_snapshot,
)

ROOT = Path(__file__).resolve().parents[1]


def test_list_market_snapshots_filters_and_excludes_holdout() -> None:
    default_snaps = list_market_snapshots(ROOT)
    assert default_snaps
    assert all(not s.is_auto_variant for s in default_snaps)
    for snap in default_snaps:
        payload = snap.to_dict()
        assert "holdout_data_path" not in payload
        assert snap.contract_id not in {"CRYPTO_PERPS_1H_V1", "FX_MAJORS_1H_V1", "INDICES_1H_V1"}

    with_auto = list_market_snapshots(ROOT, include_auto=True)
    assert len(with_auto) > len(default_snaps)
    assert any(s.is_auto_variant for s in with_auto)

    perps = list_market_snapshots(ROOT, asset_class="crypto_perps")
    assert perps
    assert all(s.asset_class == "crypto_perps" for s in perps)

    daily = list_market_snapshots(ROOT, asset_class="crypto_perps", frequency="1d")
    assert [s.contract_id for s in daily] == ["CRYPTO_PERPS_1D_V1"]


def test_resolve_market_snapshot_success_and_error_paths() -> None:
    snap_perps = resolve_market_snapshot("crypto_perps/4h", ROOT)
    assert snap_perps.contract_id == "CRYPTO_PERPS_4H_V1"
    assert snap_perps.exploratory_data_path == "data/exploratory/crypto_perps_4h.parquet"
    assert snap_perps.lifecycle_status == "OPEN"

    snap_fx = resolve_market_snapshot("fx/1d", ROOT)
    assert snap_fx.contract_id == "FX_MAJORS_1D_V2"

    snap_idx = resolve_market_snapshot("indices/1h", ROOT)
    assert snap_idx.contract_id == "INDICES_1H_V2"

    with pytest.raises(AmbiguousMarketSnapshotError) as exc_info:
        resolve_market_snapshot("indices/15m", ROOT)
    msg = str(exc_info.value)
    assert "CME_ES_15M_SYNCSTER_V1" in msg
    assert "CME_NQ_15M_SYNCSTER_V1" in msg

    snap_es = resolve_market_snapshot("CME_ES_15M_SYNCSTER_V1", ROOT)
    assert snap_es.contract_id == "CME_ES_15M_SYNCSTER_V1"

    with pytest.raises((ContractLifecycleBlocked, ArchivedContractRefused)):
        resolve_market_snapshot("CRYPTO_PERPS_1H_V1", ROOT)

    with pytest.raises(MarketSnapshotNotFoundError):
        resolve_market_snapshot("unknown/99h", ROOT)


def test_cli_data_catalog_json(monkeypatch, capsys) -> None:
    monkeypatch.chdir(ROOT)
    monkeypatch.setattr("warden.cli.audit_record", lambda *a, **k: None)

    rc = main(["data", "catalog", "--open", "--json"])
    assert rc == 0
    env = json.loads(capsys.readouterr().out)
    assert env["ok"] is True
    assert env["source"] == "warden.data-catalog"
    assert env["value"]["count"] >= 1
    assert any(item["contract_id"] == "CRYPTO_PERPS_4H_V1" for item in env["value"]["snapshots"])

    rc_res = main(["data", "catalog", "--resolve", "crypto_perps/4h", "--json"])
    assert rc_res == 0
    res_env = json.loads(capsys.readouterr().out)
    assert res_env["ok"] is True
    assert res_env["value"]["contract_id"] == "CRYPTO_PERPS_4H_V1"
    assert "holdout_data_path" not in res_env["value"]

    rc_amb = main(["data", "catalog", "--resolve", "indices/15m", "--json"])
    assert rc_amb == 2
    amb_out = capsys.readouterr()
    amb_env = json.loads(amb_out.out)
    assert amb_env["ok"] is False
    assert "CME_ES_15M_SYNCSTER_V1" in amb_env["value"]["error"]
    assert "CME_NQ_15M_SYNCSTER_V1" in amb_env["value"]["error"]
