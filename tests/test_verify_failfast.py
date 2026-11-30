"""Fail-fast verification tests for verify_spec and preflight_thesis.contract_card."""

from __future__ import annotations

from pathlib import Path

import pytest
import yaml

from warden.contracts import EvaluationContract
from warden.registry import HypothesisSpec
from warden.runner import ExperimentRunner
from warden.strategy_loader import load_module_from_path

REPO_ROOT = Path(__file__).resolve().parents[1]


def test_verify_spec_unregistered_hypothesis_fails_before_data_or_cache(
    tiny_repo, monkeypatch: pytest.MonkeyPatch
) -> None:
    from warden import leakage, market_data, strategy_loader

    case = tiny_repo()
    bad_spec = case.repo / "unregistered_spec.yaml"
    bad_spec.write_text(
        yaml.safe_dump(
            {
                "contract_id": case.contract.contract_id,
                "hypothesis_id": "HYP-UNREGISTERED",
                "strategy_name": "Tiny",
                "strategy_family": "rules_ts",
                "model_type": "rules",
                "strategy_module": "strategies/flat.py",
                "parameters": {},
            }
        ),
        encoding="utf-8",
    )

    def _forbid(*_args, **_kwargs):
        raise AssertionError("verify_spec must fail before loading modules, data, or prefix checks")

    monkeypatch.setattr(strategy_loader, "load_module_from_path", _forbid)
    monkeypatch.setattr(market_data.MarketDataGateway, "load", _forbid)
    monkeypatch.setattr(leakage, "verify_model_prefix_invariance", _forbid)
    monkeypatch.setattr(leakage, "verify_rules_strategy_prefix_invariance", _forbid)
    monkeypatch.setattr(leakage, "verify_prefix_invariance", _forbid)

    runner = ExperimentRunner(registry=case.registry, repo_root=case.repo)
    with pytest.raises(
        ValueError,
        match="Cannot bind causal proof to an unregistered/mismatched hypothesis 'HYP-UNREGISTERED'",
    ):
        runner.verify_spec(bad_spec)

    cache_dir = case.repo / "cache" / "features"
    assert not cache_dir.exists() or not any(cache_dir.iterdir())


def test_verify_spec_mismatched_hypothesis_contract_fails_before_data_or_cache(
    tiny_repo, monkeypatch: pytest.MonkeyPatch
) -> None:
    from warden import leakage, market_data, strategy_loader

    case = tiny_repo()
    other_contract = EvaluationContract(
        **{**case.contract.__dict__, "contract_id": "OTHER_V1"}
    )
    case.registry.register_contract(other_contract)
    case.registry.register_hypothesis(
        HypothesisSpec(
            "HYP-OTHER",
            "OTHER_V1",
            "Other",
            "rules_ts",
            "Mechanism explanation of twenty chars",
            "Friction explanation of twenty chars",
            8,
            "Reject net Sharpe below one",
        )
    )
    mismatched_spec = case.repo / "mismatched_spec.yaml"
    mismatched_spec.write_text(
        yaml.safe_dump(
            {
                "contract_id": case.contract.contract_id,
                "hypothesis_id": "HYP-OTHER",
                "strategy_name": "Tiny",
                "strategy_family": "rules_ts",
                "model_type": "rules",
                "strategy_module": "strategies/flat.py",
                "parameters": {},
            }
        ),
        encoding="utf-8",
    )

    def _forbid(*_args, **_kwargs):
        raise AssertionError("verify_spec must fail before loading modules, data, or prefix checks")

    monkeypatch.setattr(strategy_loader, "load_module_from_path", _forbid)
    monkeypatch.setattr(market_data.MarketDataGateway, "load", _forbid)
    monkeypatch.setattr(leakage, "verify_model_prefix_invariance", _forbid)
    monkeypatch.setattr(leakage, "verify_rules_strategy_prefix_invariance", _forbid)
    monkeypatch.setattr(leakage, "verify_prefix_invariance", _forbid)

    runner = ExperimentRunner(registry=case.registry, repo_root=case.repo)
    with pytest.raises(
        ValueError,
        match="Cannot bind causal proof to an unregistered/mismatched hypothesis 'HYP-OTHER'",
    ):
        runner.verify_spec(mismatched_spec)

    cache_dir = case.repo / "cache" / "features"
    assert not cache_dir.exists() or not any(cache_dir.iterdir())


def test_preflight_contract_card_surfaces_lifecycle_block_for_archived_contract(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    import json

    from tests.conftest import sample_contract
    from warden.registry import ResearchRegistry

    pf = load_module_from_path(REPO_ROOT / "scripts" / "preflight_thesis.py")
    c = sample_contract("CRYPTO_PERPS_TOP100_1H_V1")
    archive_dir = tmp_path / "contracts" / "archive"
    archive_dir.mkdir(parents=True, exist_ok=True)
    archived_yaml = archive_dir / "crypto_perps_top100_1h_v1.yaml"
    archived_yaml.write_text(
        f"contract_id: {c.contract_id}\nasset_class: {c.asset_class}\nfrequency: {c.frequency}\n",
        encoding="utf-8",
    )
    (archive_dir / "archive_map.json").write_text(
        json.dumps({
            "schema_version": 1,
            "contracts": [{
                "contract_id": c.contract_id,
                "status": "LEGACY_SURVIVORSHIP_BIASED",
                "original_path": "contracts/crypto_perps_top100_1h_v1.yaml",
                "archive_path": "contracts/archive/crypto_perps_top100_1h_v1.yaml",
                "dataset_original_path": "contracts/datasets/CRYPTO_PERPS_TOP100_1H_V1.json",
                "dataset_archive_path": "contracts/archive/datasets/CRYPTO_PERPS_TOP100_1H_V1.json",
                "spec_hash": c.spec_hash(),
                "sha256": __import__("hashlib").sha256(archived_yaml.read_bytes()).hexdigest(),
                "dataset_sha256": "0" * 64,
            }],
        }),
        encoding="utf-8",
    )
    reg = ResearchRegistry(tmp_path / "registry" / "registry.db")
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(pf, "ROOT", tmp_path)

    card = pf.contract_card("CRYPTO_PERPS_TOP100_1H_V1", reg.db_path)
    assert card["contract_id"] == "CRYPTO_PERPS_TOP100_1H_V1"
    assert card.get("lifecycle_blocked") is True
    assert "ContractLifecycleBlocked" in card["contract_error"]
    assert "FileNotFoundError" not in card["contract_error"]

    step = pf.next_step({"ok": True, "unsatisfied": []}, card, None)
    assert step["command"] == "STOP"
    assert "ContractLifecycleBlocked" in step["why"]


def test_preflight_contract_card_surfaces_snapshot_capability_fields_when_resolved(
    tiny_repo, monkeypatch: pytest.MonkeyPatch
) -> None:
    pf = load_module_from_path(REPO_ROOT / "scripts" / "preflight_thesis.py")
    case = tiny_repo()
    monkeypatch.chdir(case.repo)
    monkeypatch.setattr(pf, "ROOT", case.repo)

    card = pf.contract_card(case.contract.contract_id, case.registry.db_path)
    assert "contract_error" not in card
    assert card["contract_id"] == case.contract.contract_id
    for key in ("capability", "tier2_ready", "selection_group_id", "blocking_reasons"):
        assert key in card
    assert isinstance(card["blocking_reasons"], list)
