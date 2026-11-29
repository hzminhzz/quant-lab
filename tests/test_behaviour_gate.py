"""A rules candidate cannot spend the one-shot screen without evidence that it trades.

The gate sits inside `run_stage1_screen`, ahead of `reserve_screen`, so no caller — CLI, scheduler, or
advance — can reach the point of no return without passing it. These tests pin each refusal and the one
honest gap: a model-protocol candidate is recorded as `not_applicable` rather than silently passed.
"""

from __future__ import annotations

import hashlib
import json
from pathlib import Path

import pytest

from warden.behaviour_gate import receipt_path_for, require_behaviour_receipt
from warden.runner import ExperimentRunner

MODULE_REL = "strategies/candidates/example_rules.py"
MODULE_BODY = "def configure_strategy(contract, params):\n    return None\n"
CHECKS = ["real_train", "synthetic_clock"]


@pytest.fixture()
def repo(tmp_path: Path) -> Path:
    root = tmp_path / "repo"
    module = root / MODULE_REL
    module.parent.mkdir(parents=True)
    module.write_text(MODULE_BODY)
    return root


def _spec(root: Path) -> Path:
    spec = root / "experiments" / "active" / "hyp_example.yaml"
    spec.parent.mkdir(parents=True)
    spec.write_text("hypothesis_id: HYP-EXAMPLE\n")
    return spec


def _report(root: Path, *, ok: bool = True, checks: list[str] | None = None) -> dict:
    names = checks if checks is not None else CHECKS
    return {
        "kind": "BEHAVIOURAL",
        "contract_id": "SANDBOX_INDICES_1M_7381EF383C",
        "strategy_module": MODULE_REL,
        "strategy_source_sha256": hashlib.sha256((root / MODULE_REL).read_bytes()).hexdigest(),
        "checks": {name: {"ok": ok} for name in names},
        "ok": ok,
    }


def _write(spec: Path, report: dict) -> Path:
    path = receipt_path_for(spec)
    path.write_text(json.dumps(report))
    return path


def test_a_rules_candidate_without_a_receipt_is_refused_and_told_what_to_run(repo: Path) -> None:
    spec = _spec(repo)
    with pytest.raises(ValueError, match="no behavioural preflight receipt"):
        require_behaviour_receipt(
            spec_path=spec, module_path=repo / MODULE_REL, protocol="causal_rules", family="rules_ts"
        )
    with pytest.raises(ValueError, match="preflight_behaviour.py"):
        require_behaviour_receipt(
            spec_path=spec, module_path=repo / MODULE_REL, protocol="causal_rules", family="rules_ts"
        )


def test_a_receipt_for_other_module_bytes_is_refused(repo: Path) -> None:
    spec = _spec(repo)
    report = _report(repo)
    report["strategy_source_sha256"] = "0" * 64
    _write(spec, report)
    with pytest.raises(ValueError, match="different module bytes"):
        require_behaviour_receipt(
            spec_path=spec, module_path=repo / MODULE_REL, protocol="causal_rules", family="rules_ts"
        )


def test_a_failed_or_partial_receipt_is_refused(repo: Path) -> None:
    spec = _spec(repo)
    _write(spec, _report(repo, ok=False))
    with pytest.raises(ValueError, match="did not pass"):
        require_behaviour_receipt(
            spec_path=spec, module_path=repo / MODULE_REL, protocol="causal_rules", family="rules_ts"
        )
    _write(spec, _report(repo, checks=["synthetic_clock"]))
    with pytest.raises(ValueError, match="missing required checks"):
        require_behaviour_receipt(
            spec_path=spec, module_path=repo / MODULE_REL, protocol="causal_rules", family="rules_ts"
        )


def test_a_matching_receipt_verifies(repo: Path) -> None:
    spec = _spec(repo)
    _write(spec, _report(repo))
    gate = require_behaviour_receipt(
        spec_path=spec, module_path=repo / MODULE_REL, protocol="causal_rules", family="rules_ts"
    )
    assert gate["status"] == "verified"
    assert gate["checks"] == CHECKS


def test_a_model_candidate_is_recorded_as_not_applicable_rather_than_passed(repo: Path) -> None:
    # The rules fixture cannot exercise a pipeline/estimator protocol. That is a named gap in the
    # evidence, not a silent pass, and it must not pretend to have checked anything.
    spec = _spec(repo)
    gate = require_behaviour_receipt(
        spec_path=spec, module_path=repo / MODULE_REL, protocol="causal_model",
        family="cross_sectional_ml",
    )
    assert gate["status"] == "not_applicable"
    assert gate["protocol"] == "causal_model"


def test_only_a_caller_can_waive_the_gate(repo: Path) -> None:
    # The suite flips the class default once in tests/conftest.py, so assert the wiring rather than the
    # default: an explicit True must win, and False must be honoured, whatever the class default is.
    assert ExperimentRunner(repo_root=repo, require_behaviour_evidence=True).require_behaviour_evidence is True
    assert ExperimentRunner(repo_root=repo, require_behaviour_evidence=False).require_behaviour_evidence is False


def test_code_closure_and_params_mismatch_are_refused_and_slice_sha_propagates(repo: Path) -> None:
    from warden.behaviour_gate import params_digest

    spec = _spec(repo)
    params = {"threshold": 1.5}
    code_sha = "a" * 64
    slice_sha = "b" * 64
    report = {
        **_report(repo),
        "strategy_code_sha256": code_sha,
        "params_sha256": params_digest(params),
        "slice_sha256": slice_sha,
    }
    _write(spec, report)

    gate = require_behaviour_receipt(
        spec_path=spec,
        module_path=repo / MODULE_REL,
        protocol="causal_rules",
        family="rules_ts",
        code_sha=code_sha,
        params=params,
    )
    assert gate["code_sha256"] == code_sha
    assert gate["params_sha256"] == params_digest(params)
    assert gate["slice_sha256"] == slice_sha

    with pytest.raises(ValueError, match="code_closure mismatch"):
        require_behaviour_receipt(
            spec_path=spec,
            module_path=repo / MODULE_REL,
            protocol="causal_rules",
            family="rules_ts",
            code_sha="c" * 64,
            params=params,
        )

    with pytest.raises(ValueError, match="params mismatch"):
        require_behaviour_receipt(
            spec_path=spec,
            module_path=repo / MODULE_REL,
            protocol="causal_rules",
            family="rules_ts",
            code_sha=code_sha,
            params={"threshold": 2.0},
        )
