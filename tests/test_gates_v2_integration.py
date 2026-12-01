"""PR-2 end-to-end integration tests for v2 gates wired into Warden."""

from __future__ import annotations

import hashlib
import json
from datetime import UTC, datetime, timedelta
from pathlib import Path

import numpy as np
import polars as pl
import pytest
import yaml

from warden.cli import main as cli_main
from warden.contracts import EvaluationContract, HypothesisSpec
from warden.diagnostics import compute_trade_metrics
from warden.gates import (
    GATE_VERSION_V2,
    TRACK_A_DSR_FLOOR,
    TRACK_B_DSR_FLOOR,
    evaluate_cadence_alignment,
    evaluate_stage3_verdict_v2,
)
from warden.registry import ResearchRegistry
from warden.runner import ExperimentRunner
from warden_ops.integrity import generate_manifest


def _sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _init_v2_repo(
    tmp_path: Path,
    *,
    name: str,
    panel: pl.DataFrame,
    frequency: str,
    bars_per_year: int,
    asset_class: str = "crypto_perps",
    val_start: datetime,
    val_end: datetime,
    label_horizon_bars: int = 2,
    taker_fee_bps: float = 4.0,
    slippage_bps: float = 2.0,
) -> tuple[Path, EvaluationContract, ResearchRegistry]:
    repo = tmp_path / name
    for rel in (
        "src/warden",
        "contracts/datasets",
        "strategies/candidates",
        "experiments/active",
        "cache/features",
    ):
        (repo / rel).mkdir(parents=True, exist_ok=True)
    (repo / "AGENTS.md").write_text("# pr2\n", encoding="utf-8")
    (repo / "pyproject.toml").write_text("[project]\nname='pr2'\n", encoding="utf-8")
    (repo / "uv.lock").write_text("version=1\n", encoding="utf-8")

    data_rel = f"data/exploratory/{name}.parquet"
    data_path = repo / data_rel
    data_path.parent.mkdir(parents=True, exist_ok=True)
    panel = panel.filter(pl.col("timestamp") < val_end).sort("timestamp", "asset")
    panel.write_parquet(data_path)
    sha = _sha(data_path)

    train_start = panel["timestamp"].min()
    assert isinstance(train_start, datetime)
    cid = f"PR2_{name.upper()}_V1"
    contract = EvaluationContract(
        contract_id=cid,
        asset_class=asset_class,
        frequency=frequency,
        bars_per_year=bars_per_year,
        exploratory_data_path=data_rel,
        holdout_data_path=f"data/holdout/{name}.parquet",
        train_start=train_start,
        val_start=val_start,
        val_end=val_end,
        holdout_start=val_end,
        holdout_end=val_end + timedelta(days=30),
        n_folds=4,
        label_horizon_bars=label_horizon_bars,
        embargo_bars=1,
        execution_delay_bars=1,
        taker_fee_bps=taker_fee_bps,
        slippage_bps=slippage_bps,
        data_snapshot_sha256=sha,
        data_provenance="verified_market",
    )
    (repo / "contracts" / f"{cid.lower()}.yaml").write_text(
        yaml.safe_dump(contract.__dict__), encoding="utf-8"
    )
    (repo / "contracts" / "datasets" / f"{cid}.json").write_text(
        json.dumps(
            {
                "contract_id": cid,
                "path": data_rel,
                "sha256": sha,
                "provenance": "verified_market",
                "source": "pr2_integration_fixture",
            }
        ),
        encoding="utf-8",
    )
    reg = ResearchRegistry(repo / "registry" / "registry.db")
    reg.register_contract(contract)
    generate_manifest(repo)
    return repo, contract, reg


def _register_and_spec(
    repo: Path,
    reg: ResearchRegistry,
    contract: EvaluationContract,
    *,
    hyp_id: str,
    family: str,
    strat_module: str,
    expected_holding_bars: int,
    model_type: str = "rules",
    parameters: dict | None = None,
    param_grid: list[dict] | None = None,
    run_id: str | None = None,
) -> Path:
    reg.register_hypothesis(
        HypothesisSpec(
            hypothesis_id=hyp_id,
            contract_id=contract.contract_id,
            title=f"PR2 {hyp_id}",
            strategy_family=family,
            economic_mechanism="Deterministic PR2 integration economic mechanism test",
            counterparty_or_friction="Deterministic PR2 integration friction cost test",
            expected_holding_bars=expected_holding_bars,
            falsification_criteria="Reject if v2 gates fail",
        )
    )
    doc: dict = {
        "contract_id": contract.contract_id,
        "hypothesis_id": hyp_id,
        "strategy_name": f"Strat_{hyp_id}",
        "strategy_family": family,
        "model_type": model_type,
        "strategy_module": strat_module,
        "parameters": parameters or {},
    }
    if param_grid is not None:
        doc["param_grid"] = param_grid
    if run_id is not None:
        doc["run_id"] = run_id
    spec_path = repo / "experiments" / "active" / f"{hyp_id.lower()}.yaml"
    spec_path.write_text(yaml.safe_dump(doc), encoding="utf-8")
    return spec_path


def test_topk_signal_strategy_passes_audit_check1_despite_short_label_horizon(
    pre_rg05_policy, tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    """TopKSignalStrategy (cadence=18) on 4h contract (label_horizon_bars=2) passes Check 1."""
    n_bars = 420  # 70 UTC days at 4h (>= 20 UTC days -> pure utc_day v2 evaluation)
    t0 = datetime(2025, 1, 1, tzinfo=UTC)
    rng = np.random.default_rng(101)
    assets = [f"COIN{i}" for i in range(6)]
    rows = []
    for idx, asset in enumerate(assets):
        # Negative funding coins drift up; positive funding coins drift down
        funding = -0.0004 if idx < 3 else 0.0004
        drift = 0.0018 if idx < 3 else -0.0018
        px = 100.0 + 10.0 * idx
        for t in range(n_bars):
            ret = drift + float(rng.normal(0.0, 0.004))
            nxt = max(1.0, px * (1.0 + ret))
            rows.append(
                {
                    "timestamp": t0 + timedelta(hours=4 * t),
                    "asset": asset,
                    "open": px,
                    "high": max(px, nxt) * 1.002,
                    "low": min(px, nxt) * 0.998,
                    "close": nxt,
                    "volume": 50_000.0,
                    "funding_rate": funding,
                }
            )
            px = nxt
    panel = pl.DataFrame(rows).with_columns(pl.col("timestamp").cast(pl.Datetime("us", "UTC")))
    repo, contract, reg = _init_v2_repo(
        tmp_path,
        name="topk_check1",
        panel=panel,
        frequency="4h",
        bars_per_year=2190,
        val_start=t0 + timedelta(hours=4 * 90),
        val_end=t0 + timedelta(hours=4 * n_bars),
        label_horizon_bars=2,
        taker_fee_bps=2.0,
        slippage_bps=1.0,
    )
    strat_rel = "strategies/candidates/topk_carry_4h.py"
    (repo / strat_rel).write_text(
        """from __future__ import annotations
from typing import Any
import polars as pl
from pydantic import Field
from warden.params_model import ParamsModel
from warden.signal_strategy import TopKSignalStrategy

class Params(ParamsModel):
    lookback_bars: int = Field(default=12, ge=1)
    rebalance_cadence_bars: int = Field(default=18, ge=1)
    top_k: int = Field(default=2, ge=1)

params_model = Params

class FundingCarry(TopKSignalStrategy):
    def score_expr(self, params: dict[str, Any]) -> pl.Expr:
        lb = int(params.get("lookback_bars", 12))
        return -pl.col("funding_rate").rolling_mean(lb).over("asset")

strategy = FundingCarry()
""",
        encoding="utf-8",
    )
    generate_manifest(repo)
    spec = _register_and_spec(
        repo,
        reg,
        contract,
        hyp_id="HYP-PR2-TOPK",
        family="rules_ts",
        strat_module=strat_rel,
        expected_holding_bars=18,
        parameters={"lookback_bars": 12, "rebalance_cadence_bars": 18, "top_k": 2},
        param_grid=[{"lookback_bars": 10}, {"lookback_bars": 14}],
        run_id="RUN-PR2-TOPK",
    )
    monkeypatch.chdir(repo)
    monkeypatch.setattr("warden.cli.check_worktree", lambda *a, **k: True)
    capsys.readouterr()

    assert cli_main(["verify", str(spec), "--json"]) == 0
    capsys.readouterr()
    assert cli_main(["screen", str(spec), "--json"]) == 0
    screen_out = json.loads(capsys.readouterr().out)
    assert screen_out["passed"] is True
    assert screen_out["metrics"]["eval_basis"] == "utc_day"

    assert cli_main(["backtest", str(spec), "--json"]) == 0
    capsys.readouterr()
    rc_audit = cli_main(["audit-check", "--run-id", "RUN-PR2-TOPK", "--json"])
    audit = json.loads(capsys.readouterr().out)
    assert rc_audit == 0
    assert audit["checks"]["1_target_rebalance_alignment"]["passed"] is True
    assert audit["checks"]["1_target_rebalance_alignment"]["decision_check_applicable"] is False
    assert audit["checks"]["2_outlier_sensitivity"]["passed"] is True

    # Direct dollar-neutral diagnostics check (pos.sum(axis=1) == 0 must not collapse active share)
    neutral_pos = np.tile(np.array([0.5, -0.5]), (100, 1))
    neutral_net = np.full(100, 0.001)
    tm = compute_trade_metrics(neutral_pos, neutral_net)
    assert tm["active_bar_share"] == pytest.approx(1.0)
    assert tm["closed_trade_count"] >= 1


def test_sparse_4h_event_strategy_passes_stage1_and_audit_check2(
    pre_rg05_policy, tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    """Sparse 4h EventSignalStrategy (TiM ~20%) passes Stage 1 & Audit Check 2 on UTC daily v2."""
    n_bars = 480  # 80 UTC days at 4h (val = 60 UTC days)
    t0 = datetime(2025, 1, 1, tzinfo=UTC)
    rng = np.random.default_rng(202)
    rows = []
    px = 100.0
    # Every 20 bars, a high-volume dip triggers a 4-bar rebound (TiM = 4/20 = 20%)
    for t in range(n_bars):
        phase = t % 20
        if phase == 0:
            ret = -0.008
            vol = 50_000.0
        elif 1 <= phase <= 4:
            ret = 0.0065 + float(rng.normal(0.0, 0.002))
            vol = 10_000.0
        else:
            ret = float(rng.normal(0.0, 0.003))
            vol = 10_000.0
        nxt = max(1.0, px * (1.0 + ret))
        hi = max(px, nxt) * (1.001 if phase != 0 else 1.0002)
        lo = min(px, nxt) * (0.999 if phase != 0 else 0.9998)
        rows.append(
            {
                "timestamp": t0 + timedelta(hours=4 * t),
                "asset": "BTCUSDT",
                "open": px,
                "high": hi,
                "low": lo,
                "close": nxt,
                "volume": vol,
                "funding_rate": 0.0,
            }
        )
        px = nxt
    panel = pl.DataFrame(rows).with_columns(pl.col("timestamp").cast(pl.Datetime("us", "UTC")))
    repo, contract, reg = _init_v2_repo(
        tmp_path,
        name="sparse_event_4h",
        panel=panel,
        frequency="4h",
        bars_per_year=2190,
        val_start=t0 + timedelta(hours=4 * 120),
        val_end=t0 + timedelta(hours=4 * n_bars),
        label_horizon_bars=2,
        taker_fee_bps=2.0,
        slippage_bps=1.0,
    )
    strat_rel = "strategies/candidates/sparse_rebound_4h.py"
    (repo / strat_rel).write_text(
        """from __future__ import annotations
from typing import Any
import polars as pl
from pydantic import Field
from warden.params_model import ParamsModel
from warden.signal_strategy import EventSignalStrategy

class Params(ParamsModel):
    volume_ratio_threshold: float = Field(default=2.0, gt=0.0)
    volume_window_bars: int = Field(default=20, ge=2)
    hold_bars: int = Field(default=4, ge=1)
    weight: float = Field(default=0.40, gt=0.0, le=1.0)

params_model = Params

class SparseRebound(EventSignalStrategy):
    def signal_expr(self, params: dict[str, Any]) -> pl.Expr:
        vr_thr = float(params.get("volume_ratio_threshold", 2.0))
        win = int(params.get("volume_window_bars", 20))
        vratio = pl.col("volume") / pl.col("volume").rolling_median(win).over("asset")
        return pl.when((vratio > vr_thr) & (pl.col("close") < pl.col("open"))).then(1.0).otherwise(0.0)

strategy = SparseRebound()
""",
        encoding="utf-8",
    )
    generate_manifest(repo)
    spec = _register_and_spec(
        repo,
        reg,
        contract,
        hyp_id="HYP-PR2-SPARSE",
        family="rules_ts",
        strat_module=strat_rel,
        expected_holding_bars=4,
        parameters={
            "volume_ratio_threshold": 2.0,
            "volume_window_bars": 20,
            "hold_bars": 4,
            "weight": 0.40,
        },
        param_grid=[{"volume_ratio_threshold": 1.8}, {"volume_ratio_threshold": 2.2}],
        run_id="RUN-PR2-SPARSE",
    )
    monkeypatch.chdir(repo)
    monkeypatch.setattr("warden.cli.check_worktree", lambda *a, **k: True)
    capsys.readouterr()

    assert cli_main(["verify", str(spec), "--json"]) == 0
    capsys.readouterr()
    assert cli_main(["screen", str(spec), "--json"]) == 0
    screen_out = json.loads(capsys.readouterr().out)
    assert screen_out["passed"] is True
    assert screen_out["metrics"]["eval_basis"] == "utc_day"
    assert screen_out["metrics"]["time_in_market"] < 0.35
    assert screen_out["metrics"]["winsor_sharpe_2p5"] > 0.0
    assert screen_out["metrics"]["top5_gp_share"] <= 0.55

    assert cli_main(["backtest", str(spec), "--json"]) == 0
    bt_lines = [ln for ln in capsys.readouterr().out.splitlines() if ln.strip()]
    bt_out = json.loads(bt_lines[0])
    assert bt_out["verdict"] == "CANDIDATE_FOR_QUALIFICATION"
    diag = json.loads(bt_out["diagnostics_json"])
    assert diag["gate_version"] == GATE_VERSION_V2
    assert diag["failed_gates"] == []

    rc_audit = cli_main(["audit-check", "--run-id", "RUN-PR2-SPARSE", "--json"])
    audit = json.loads(capsys.readouterr().out)
    assert rc_audit == 0
    assert audit["verdict"] == "APPROVED"
    assert audit["checks"]["1_target_rebalance_alignment"]["passed"] is True
    assert audit["checks"]["2_outlier_sensitivity"]["passed"] is True


def test_high_turnover_ml_fails_stage1_cost_prescreen_like_hyp_2026_128(
    pre_rg05_policy, tmp_path: Path
) -> None:
    """High-IC, high-turnover ML whose Q5-Q1 spread < 1.5x turnover cost fails at Stage 1."""
    n_ts, n_assets = 80, 15
    t0 = datetime(2025, 1, 1, tzinfo=UTC)
    rng = np.random.default_rng(303)
    ts_list = [t0 + timedelta(hours=i) for i in range(n_ts)]
    rows = []
    for a in range(n_assets):
        px = 100.0 + a
        for t in range(n_ts):
            nxt = max(1.0, px * (1.0 + float(rng.normal(0.0, 0.005))))
            rows.append(
                {
                    "timestamp": ts_list[t],
                    "asset": f"TKN{a:02d}",
                    "open": px,
                    "high": max(px, nxt) * 1.002,
                    "low": min(px, nxt) * 0.998,
                    "close": nxt,
                    "volume": 10_000.0,
                    "funding_rate": 0.0,
                }
            )
            px = nxt
    panel = pl.DataFrame(rows).with_columns(pl.col("timestamp").cast(pl.Datetime("us", "UTC")))
    repo, contract, reg = _init_v2_repo(
        tmp_path,
        name="ml_cost_kill",
        panel=panel,
        frequency="1h",
        bars_per_year=8760,
        val_start=t0 + timedelta(hours=20),
        val_end=t0 + timedelta(hours=n_ts),
        label_horizon_bars=4,
        taker_fee_bps=4.0,
        slippage_bps=2.0,  # 6 bps one-way -> ~19 bps cost on 80% quintile turnover
    )
    strat_rel = "strategies/candidates/high_turn_ml.py"
    # Fresh random i.i.d. signal every bar (~80% turnover/bar -> ~19.2 bps cost) with strong IC
    # (mean_ic > 0.15, t >> 2.0) but tiny forward spread (~10 bps Q5-Q1 -> ~0.52x < 1.50x cost).
    (repo / strat_rel).write_text(
        """import numpy as np
import polars as pl

def generate_positions(panel_df, contract, **kwargs):
    rng = np.random.default_rng(99)
    base = panel_df.select("timestamp", "asset").sort("timestamp", "asset")
    n = base.height
    sig = rng.normal(0.0, 1.0, n)
    fwd = 0.00035 * sig + rng.normal(0.0, 0.0006, n)
    n_ts = panel_df["timestamp"].n_unique()
    n_assets = panel_df["asset"].n_unique()
    return {
        "positions": np.zeros((n_ts, n_assets), dtype=float),
        "predictions": base.with_columns(pl.Series("prediction", sig)),
        "forward_returns": base.with_columns(pl.Series("forward_return", fwd)),
    }
""",
        encoding="utf-8",
    )
    spec = _register_and_spec(
        repo,
        reg,
        contract,
        hyp_id="HYP-PR2-ML-COST",
        family="cross_sectional_ml",
        strat_module=strat_rel,
        expected_holding_bars=4,
        model_type="ridge",
    )
    runner = ExperimentRunner(registry=reg, repo_root=repo, allow_legacy_replay=True)
    report = runner.run_stage1_screen(spec)

    assert isinstance(report.metrics["mean_ic"], (int, float))
    assert report.metrics["mean_ic"] > 0.05
    assert isinstance(report.metrics["ic_hac_tstat"], (int, float))
    assert report.metrics["ic_hac_tstat"] > 2.0
    assert report.passed is False


def test_track_a_and_track_b_stage3_verdicts_and_audit_dsr_floors(
    pre_rg05_policy, tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    """End-to-end Track A (STANDALONE) vs Track B (PORTFOLIO_SLEEVE) verdicts and Check 6 floors."""
    rng = np.random.default_rng(404)
    n_days = 520  # > 2.0 years at 252 days/yr

    # Track A: standalone SR >= 1.0, DSR >= 0.80
    z_a = rng.standard_normal(n_days)
    z_a = (z_a - z_a.mean()) / z_a.std(ddof=1)
    r_a = (1.35 / np.sqrt(252)) * 0.01 + 0.01 * z_a
    res_a = evaluate_stage3_verdict_v2(
        strategy_family="rules_ts",
        daily_net_returns=r_a,
        cost_coverage_ratio=3.5,
        dsr_prob=TRACK_A_DSR_FLOOR + 0.05,
        sr_2x_daily=0.90,
        sr_delay1_daily=0.70,
        periods_per_year=252,
        neighbor_sharpes=[1.10, 1.25],
        parameter_free=False,
        max_abs_corr_to_book=0.60,
        book_sharpe_daily=1.0,
    )
    assert res_a["verdict"] == "STANDALONE_CANDIDATE"

    # Track B: orthogonal sleeve (SR ~ 0.85, DSR = 0.74 in [0.70, 0.80), max_abs_corr = 0.12 <= 0.30)
    z_b = rng.standard_normal(n_days)
    z_b = (z_b - z_b.mean()) / z_b.std(ddof=1)
    r_b = (0.85 / np.sqrt(252)) * 0.01 + 0.01 * z_b
    res_b = evaluate_stage3_verdict_v2(
        strategy_family="rules_ts",
        daily_net_returns=r_b,
        cost_coverage_ratio=2.8,
        dsr_prob=TRACK_B_DSR_FLOOR + 0.04,
        sr_2x_daily=0.55,
        sr_delay1_daily=0.40,
        periods_per_year=252,
        neighbor_sharpes=[0.70, 0.82],
        parameter_free=False,
        max_abs_corr_to_book=0.12,
        book_sharpe_daily=1.0,
    )
    assert res_b["verdict"] == "PORTFOLIO_SLEEVE_CANDIDATE"

    # Correlated moderate sleeve (max_abs_corr = 0.55 > 0.30) is refused from Track B
    res_b_corr = evaluate_stage3_verdict_v2(
        strategy_family="rules_ts",
        daily_net_returns=r_b,
        cost_coverage_ratio=2.8,
        dsr_prob=TRACK_B_DSR_FLOOR + 0.04,
        sr_2x_daily=0.55,
        sr_delay1_daily=0.40,
        periods_per_year=252,
        neighbor_sharpes=[0.70, 0.82],
        parameter_free=False,
        max_abs_corr_to_book=0.55,
        book_sharpe_daily=1.0,
    )
    assert res_b_corr["verdict"] == "REVISE"

    # End-to-end daily 2-year panel through run_spec + audit-check verifies STANDALONE_CANDIDATE
    t0 = datetime(2023, 1, 1, tzinfo=UTC)
    n_total = 620
    px = 100.0
    rows = []
    for i in range(n_total):
        ret = 0.0012 + float(rng.normal(0.0, 0.008))
        nxt = max(1.0, px * (1.0 + ret))
        rows.append(
            {
                "timestamp": t0 + timedelta(days=i),
                "asset": "ES",
                "open": px,
                "high": max(px, nxt) * 1.002,
                "low": min(px, nxt) * 0.998,
                "close": nxt,
                "volume": 100_000.0,
            }
        )
        px = nxt
    panel = pl.DataFrame(rows).with_columns(pl.col("timestamp").cast(pl.Datetime("us", "UTC")))
    repo, contract, reg = _init_v2_repo(
        tmp_path,
        name="track_a_daily",
        panel=panel,
        frequency="1d",
        bars_per_year=252,
        asset_class="indices",
        val_start=t0 + timedelta(days=60),
        val_end=t0 + timedelta(days=n_total),
        label_horizon_bars=1,
        taker_fee_bps=0.5,
        slippage_bps=0.5,
    )
    strat_rel = "strategies/candidates/steady_daily_trend.py"
    (repo / strat_rel).write_text(
        """from __future__ import annotations
from ml4t.backtest import Strategy
from ml4t.backtest.execution.rebalancer import RebalanceConfig, TargetWeightExecutor

def required_symbols(params):
    return None

class _Steady(Strategy):
    def __init__(self, weight=0.6):
        self._w = float(weight)
        self._exec = TargetWeightExecutor(
            RebalanceConfig(allow_short=True, allow_fractional=True, max_single_weight=0.9, max_gross_leverage=1.0)
        )
    def on_data(self, timestamp, data, context, broker):
        self._exec.execute({"ES": self._w}, data, broker, timestamp=timestamp)

def configure_strategy(contract, params):
    return _Steady(params.get("weight", 0.6))
""",
        encoding="utf-8",
    )
    generate_manifest(repo)
    spec = _register_and_spec(
        repo,
        reg,
        contract,
        hyp_id="HYP-PR2-TRACKA",
        family="rules_ts",
        strat_module=strat_rel,
        expected_holding_bars=60,
        parameters={"weight": 0.6},
        param_grid=[{"weight": 0.5}, {"weight": 0.7}],
        run_id="RUN-PR2-TRACKA",
    )
    monkeypatch.chdir(repo)
    monkeypatch.setattr("warden.cli.check_worktree", lambda *a, **k: True)
    capsys.readouterr()

    assert cli_main(["verify", str(spec), "--json"]) == 0
    capsys.readouterr()
    assert cli_main(["backtest", str(spec), "--json"]) == 0
    bt_out = json.loads(next(ln for ln in capsys.readouterr().out.splitlines() if ln.strip()))
    diag = json.loads(bt_out["diagnostics_json"])
    assert bt_out["verdict"] == "CANDIDATE_FOR_QUALIFICATION"
    assert diag["v2_verdict"] == "STANDALONE_CANDIDATE"
    assert diag["eval_clock_basis"] == "utc_day"
    assert diag["failed_gates"] == []

    rc_audit = cli_main(["audit-check", "--run-id", "RUN-PR2-TRACKA", "--json"])
    audit = json.loads(capsys.readouterr().out)
    assert rc_audit == 0
    assert audit["verdict"] == "APPROVED"
    assert audit["checks"]["6_selection_bias_accounting"]["dsr_floor"] == TRACK_A_DSR_FLOOR

    # Confirm non-model Check 1 skips decision_divergence even with label_horizon_bars=1
    chk1 = evaluate_cadence_alignment(
        {
            "rebalance_cadence_bars": 40.0,
            "holding_cadence_bars": 40.0,
            "holding_completed_cadence_bars": 40.0,
            "holding_completed_epochs": 5,
            "expected_holding_bars": 40,
        },
        label_horizon_bars=1,
        execution_protocol="causal_rules",
        strategy_family="rules_ts",
    )
    assert chk1["passed"] is True
    assert chk1["decision_check_applicable"] is False
