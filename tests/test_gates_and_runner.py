"""Tests for Ticket TKT-07: Family-specific gates, runner, CLI, and worktree integrity."""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

import numpy as np
import pytest
from ml4t.diagnostic.metrics import compute_ic_hac_stats

from warden.contract_source import load_active_contract, load_recorded_contract
from warden.gates import (
    evaluate_stage1_cross_sectional_ml,
    evaluate_stage1_rules_ts,
)
from warden.registry import ResearchRegistry
from warden.runner import (
    ExperimentRunner,
    LinearBaselineRequiredError,
    simulate_positions,
)


def test_hac_tstat_and_family_gates() -> None:
    # 1. HAC t-stat calculation
    rng = np.random.default_rng(42)
    sig = np.full(50, 0.05) + rng.normal(0, 0.01, 50)
    t_val = float(compute_ic_hac_stats(sig, maxlags=5, kernel="bartlett")["t_stat"])
    assert t_val > 5.0

    # 2. cross_sectional_ml gate
    passed_ml = evaluate_stage1_cross_sectional_ml(sig, min_mean_ic=0.015, min_hac_tstat=2.0)
    assert passed_ml.passed is True
    assert passed_ml.strategy_family == "cross_sectional_ml"

    failed_ml = evaluate_stage1_cross_sectional_ml(rng.normal(0, 0.01, 50), min_mean_ic=0.02)
    assert failed_ml.passed is False

    # 3. rules_ts gate: uses conditional edge and profit factor, NOT cross-sectional IC
    net_ret = np.array([0.01, -0.005, 0.015, 0.02, -0.004] * 20)
    gross_ret = net_ret + 0.0006
    passed_rules = evaluate_stage1_rules_ts(
        net_returns=net_ret, gross_returns=gross_ret, one_way_cost=0.0006, min_profit_factor=1.15
    )
    assert passed_rules.passed is True
    assert passed_rules.strategy_family == "rules_ts"
    assert "profit_factor" in passed_rules.metrics

    # 4. rules_ts holding duration normalization regression test:
    # 24-bar swing trades with per-bar gross return of 3.0 bps and one-way fee of 6.0 bps (9.0 bps hurdle).
    # Normalized trade edge (24 * 3.0 = 72 bps) must properly clear the 9.0 bps hurdle.
    n_swing = 240
    swing_pos = np.zeros((n_swing, 1))
    for tr in range(5):
        swing_pos[tr * 48 : tr * 48 + 24] = 1.0
    swing_gross = np.zeros(n_swing)
    swing_gross[swing_pos.ravel() == 1.0] = 0.0003
    swing_net = swing_gross.copy()
    for tr in range(5):
        swing_net[tr * 48] -= 0.0006
        swing_net[tr * 48 + 23] -= 0.0006
    swing_rep = evaluate_stage1_rules_ts(
        net_returns=swing_net, gross_returns=swing_gross, one_way_cost=0.0006, positions=swing_pos, min_profit_factor=1.15
    )
    assert swing_rep.passed is True
    assert isinstance(swing_rep.metrics["avg_holding_bars"], (int, float))
    assert swing_rep.metrics["avg_holding_bars"] >= 20.0
    assert isinstance(swing_rep.metrics["trade_edge"], (int, float))
    assert swing_rep.metrics["trade_edge"] > 1.5 * 0.0006


def test_simulate_positions_delay_and_signed_funding() -> None:
    from tests.conftest import sample_contract

    contract = sample_contract("CRYPTO_PERPS_1H_V1")
    n_bars, n_assets = 10, 2
    positions = np.ones((n_bars, n_assets))
    returns = np.full((n_bars, n_assets), 0.01)
    funding = np.full((n_bars, n_assets), 0.001)  # 10 bps positive funding

    # Baseline simulation: position must be shifted by contract.execution_delay_bars (1)
    sim = simulate_positions(positions, returns, funding, contract, slice(0, n_bars))
    # Bar 0 should have position 0.0 due to delay
    assert np.allclose(sim["positions"][0], 0.0)
    # Long positions (+pos) pay positive funding -> net < gross
    assert sim["net_returns"][5] < sim["gross_returns"][5]

    # Short positions (-pos) receive positive funding -> funding cashflow is positive
    sim_short = simulate_positions(-positions, returns, funding, contract, slice(0, n_bars))
    # Gross is negative because returns are positive and pos is short
    # Net return should receive funding cashflow (+pos * fund subtracted means -(-pos)*fund = +gain)
    assert sim_short["net_returns"][5] > sim_short["gross_returns"][5]


def test_linear_baseline_required_gate(pre_rg05_policy, tmp_path: Path) -> None:
    import yaml
    from tests.conftest import sample_contract

    reg = ResearchRegistry(tmp_path / "reg.db")
    contract = sample_contract("CRYPTO_PERPS_5M_V1")
    (tmp_path / "contracts").mkdir(parents=True, exist_ok=True)
    (tmp_path / "contracts" / "crypto_perps_5m_v1.yaml").write_text(
        yaml.safe_dump(contract.to_dict(), sort_keys=False), encoding="utf-8"
    )
    strat = tmp_path / "strategies" / "candidates" / "cs_lgbm_1h.py"
    strat.parent.mkdir(parents=True, exist_ok=True)
    strat.write_text(
        "class _Pipe:\n"
        "    def compute(self, bars_df, contract):\n"
        "        return bars_df\n\n"
        "pipeline = _Pipe()\n\n"
        "def build_estimator(contract, params):\n"
        "    return None\n",
        encoding="utf-8",
    )
    runner = ExperimentRunner(registry=reg, repo_root=tmp_path, allow_legacy_replay=True)

    reg.register_contract(contract)

    from warden.contracts import HypothesisSpec
    hyp = HypothesisSpec(
        hypothesis_id="HYP-ML-TEST",
        contract_id=contract.contract_id,
        title="Cross-sectional funding reversal test",
        strategy_family="cross_sectional_ml",
        economic_mechanism="Testing linear-first gate before tree models",
        counterparty_or_friction="Testing friction requiring linear baseline first",
        expected_holding_bars=4,
        falsification_criteria="Reject if no linear baseline",
    )
    reg.register_hypothesis(hyp)

    # Attempting to run a LightGBM spec before any Ridge baseline
    spec_yaml = tmp_path / "lgbm_spec.yaml"
    spec_yaml.write_text(f"""
contract_id: {contract.contract_id}
hypothesis_id: {hyp.hypothesis_id}
strategy_name: CS_LGBM_Model
strategy_family: cross_sectional_ml
model_type: lightgbm
strategy_module: strategies/candidates/cs_lgbm_1h.py
parameters:
  num_leaves: 15
""")

    with pytest.raises(LinearBaselineRequiredError, match="Linear baseline required"):
        runner.run_spec(spec_yaml)


def test_worktree_tampering_aborts_with_exit_code_2(cli_repo: Path) -> None:
    cmd = [sys.executable, "-m", "warden.cli", "check-worktree", "--json"]
    clean = subprocess.run(cmd, cwd=cli_repo, capture_output=True, text=True, check=False)
    assert clean.returncode == 0, clean.stdout + clean.stderr

    contract_file = cli_repo / "contracts/fixture.yaml"
    contract_file.write_text(contract_file.read_text() + "\n# TAMPERED\n")

    proc = subprocess.run(cmd, cwd=cli_repo, capture_output=True, text=True, check=False)
    assert proc.returncode == 2


def test_ast_boundary_gate_passes_after_loc_budget_retirement() -> None:
    """AST import boundary enforcement passes on a clean repo worktree."""
    from warden_ops.integrity import check_ast_boundaries

    assert check_ast_boundaries(Path(".")) == []
