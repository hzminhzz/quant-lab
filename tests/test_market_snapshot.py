"""Tests for warden.snapshot MarketSnapshot facade and `warden data catalog` CLI."""

from __future__ import annotations

import hashlib
import hmac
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
from warden_ops.integrity import MANIFEST_FILE, generate_manifest
from warden_ops.venue_policy import load_venue_policy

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
    assert snap_perps.capability == "TIER2_ADMITTED"
    assert snap_perps.tier1_ready is True
    assert snap_perps.tier2_ready is True
    assert snap_perps.selection_group_id == "LEGACY_CRYPTO_PERPS_1H"
    assert snap_perps.instrument_semantics == "perpetual"
    assert snap_perps.blocking_reasons == ()

    snap_perps_1h = resolve_market_snapshot("crypto_perps/1h", ROOT)
    assert snap_perps_1h.contract_id == "CRYPTO_PERPS_1H_V2"
    assert snap_perps_1h.capability == "TIER2_ADMITTED"
    assert snap_perps_1h.tier2_ready is True
    assert snap_perps_1h.selection_group_id == "LEGACY_CRYPTO_PERPS_1H"
    assert snap_perps_1h.price_basis == "ohlcv_funding"
    assert snap_perps_1h.instrument_semantics == "perpetual"
    assert len(snap_perps_1h.assets) == 8
    assert snap_perps_1h.blocking_reasons == ()

    snap_fx = resolve_market_snapshot("fx/1d", ROOT)
    assert snap_fx.contract_id == "FX_MAJORS_1D_V2"
    assert snap_fx.selection_group_id == "LEGACY_FX_MAJORS_1D"
    assert snap_fx.price_basis == "ohlcv"
    assert snap_fx.instrument_semantics == "spot_fx"
    assert snap_fx.capability == "TIER2_ADMITTED"

    snap_idx = resolve_market_snapshot("indices/1h", ROOT)
    assert snap_idx.contract_id == "INDICES_1H_V2"

    with pytest.raises(AmbiguousMarketSnapshotError) as exc_info:
        resolve_market_snapshot("indices/15m", ROOT)
    msg = str(exc_info.value)
    assert "CME_ES_15M_SYNCSTER_V1" in msg
    assert "CME_NQ_15M_SYNCSTER_V1" in msg

    snap_es = resolve_market_snapshot("CME_ES_15M_SYNCSTER_V1", ROOT)
    assert snap_es.contract_id == "CME_ES_15M_SYNCSTER_V1"
    assert snap_es.capability == "TIER1_ONLY"
    assert snap_es.tier2_ready is False
    assert "manifest_missing_price_basis_or_coverage" in snap_es.blocking_reasons

    with pytest.raises((ContractLifecycleBlocked, ArchivedContractRefused)):
        resolve_market_snapshot("CRYPTO_PERPS_1H_V1", ROOT)

    with pytest.raises(MarketSnapshotNotFoundError):
        resolve_market_snapshot("unknown/99h", ROOT)


def test_unmapped_venue_policy_marks_tier1_only(tmp_path: Path, monkeypatch) -> None:
    policy_rel = "contracts/policy/venue_policy.yaml"
    policy_doc = """\
version: 1
train_start: '2021-01-01T00:00:00Z'
val_start: '2022-01-01T00:00:00Z'
val_end: '2023-01-01T00:00:00Z'
holdout_start: '2023-01-01T00:00:00Z'
holdout_end: '2024-01-01T00:00:00Z'
asset_classes:
  fx:
    taker_fee_bps: 0.2
    slippage_bps: 0.5
    funding_bps_per_8h: 0.0
    allow_leverage: false
    max_gross_leverage: 1.0
    selection_groups:
      daily: TEST_FX_DAILY
"""
    fixture_key = b"fixture-only-venue-policy"
    monkeypatch.setenv("WARDEN_HUMAN_SIGNING_KEY", fixture_key.decode())

    policy_path = tmp_path / policy_rel
    policy_path.parent.mkdir(parents=True, exist_ok=True)
    policy_path.write_text(policy_doc, encoding="utf-8")
    manifest = f"{hashlib.sha256(policy_doc.encode('utf-8')).hexdigest()}  {policy_rel}\n".encode()
    (tmp_path / MANIFEST_FILE).write_bytes(manifest)
    (tmp_path / f"{MANIFEST_FILE}.sig").write_text(
        hmac.digest(fixture_key, manifest, "sha256").hex() + "\n", encoding="ascii"
    )

    contract_path = tmp_path / "contracts" / "crypto_perps_4h_v1.yaml"
    contract_path.write_text(
        (ROOT / "contracts" / "crypto_perps_4h_v1.yaml").read_text(encoding="utf-8"),
        encoding="utf-8",
    )

    snap = resolve_market_snapshot("crypto_perps/4h", tmp_path)
    assert snap.capability == "TIER1_ONLY"
    assert snap.tier1_ready is True
    assert snap.tier2_ready is False
    assert snap.selection_group_id == ""
    assert len(snap.blocking_reasons) == 1
    assert "crypto_perps" in snap.blocking_reasons[0]
    assert "intraday" in snap.blocking_reasons[0]


def test_committed_venue_policy_validates_multi_asset_domains(tmp_path: Path, monkeypatch) -> None:
    monkeypatch.delenv("WARDEN_HUMAN_SIGNING_KEY", raising=False)
    policy_dir = tmp_path / "contracts" / "policy"
    policy_dir.mkdir(parents=True, exist_ok=True)
    for name in ("venue_policy.yaml", "venue_policy.approval.json"):
        (policy_dir / name).write_bytes((ROOT / "contracts" / "policy" / name).read_bytes())
    generate_manifest(tmp_path)

    policy = load_venue_policy(tmp_path)
    assert policy.selection_group_id("indices", "1h") == "LEGACY_INDICES_1H"
    assert policy.selection_group_id("indices", "1d") == "INDICES_DAILY"
    assert policy.selection_group_id("crypto_perps", "4h") == "LEGACY_CRYPTO_PERPS_1H"
    assert policy.selection_group_id("crypto_perps", "1d") == "CRYPTO_PERPS_DAILY"
    assert policy.selection_group_id("fx", "1h") == "LEGACY_FX_MAJORS_1H"
    assert policy.selection_group_id("fx", "1d") == "LEGACY_FX_MAJORS_1D"
    assert policy.selection_group_id("commodities", "1m") == "COMMODITIES_INTRADAY"
    assert policy.selection_group_id("commodities", "1d") == "COMMODITIES_DAILY"
    assert policy.selection_group_id("multi_asset", "1h") == "MULTI_ASSET_INTRADAY"
    assert policy.selection_group_id("multi_asset", "1d") == "MULTI_ASSET_DAILY"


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


def test_cli_data_catalog_text_includes_capability_and_group(
    tmp_path: Path, monkeypatch, capsys
) -> None:
    monkeypatch.delenv("WARDEN_HUMAN_SIGNING_KEY", raising=False)
    policy_dir = tmp_path / "contracts" / "policy"
    policy_dir.mkdir(parents=True, exist_ok=True)
    for name in ("venue_policy.yaml", "venue_policy.approval.json"):
        (policy_dir / name).write_bytes((ROOT / "contracts" / "policy" / name).read_bytes())
    (tmp_path / "contracts" / "crypto_perps_4h_v1.yaml").write_text(
        (ROOT / "contracts" / "crypto_perps_4h_v1.yaml").read_text(encoding="utf-8"),
        encoding="utf-8",
    )
    generate_manifest(tmp_path)

    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr("warden.cli.audit_record", lambda *a, **k: None)

    assert main(["data", "catalog", "--open"]) == 0
    list_out = capsys.readouterr().out
    assert "TIER2_ADMITTED" in list_out
    assert "LEGACY_CRYPTO_PERPS_1H" in list_out

    assert main(["data", "catalog", "--resolve", "crypto_perps/4h"]) == 0
    res_out = capsys.readouterr().out
    assert "TIER2_ADMITTED" in res_out
    assert "group=LEGACY_CRYPTO_PERPS_1H" in res_out
