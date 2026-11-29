"""Tests for warden.signal_strategy (TopKSignalStrategy & EventSignalStrategy)."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import polars as pl
import pytest

from warden.contracts import EvaluationContract
from warden.engine_sim import run_engine_strategy
from warden.leakage import (
    LookaheadLeakageError,
    verify_rules_strategy_asset_independence,
    verify_rules_strategy_prefix_invariance,
)
from warden.protocols import detect_strategy_protocol
from warden.signal_strategy import EventSignalStrategy, TopKSignalStrategy
from warden.strategy_loader import load_module_from_path

ROOT = Path(__file__).resolve().parents[1]


def _make_contract() -> EvaluationContract:
    return EvaluationContract(
        contract_id="CRYPTO_PERPS_4H_SYNTH",
        asset_class="crypto_perps",
        frequency="4h",
        bars_per_year=2190,
        exploratory_data_path="data/exploratory/synth.parquet",
        holdout_data_path="data/holdout/synth.parquet",
        train_start=datetime(2024, 1, 1, tzinfo=UTC),
        val_start=datetime(2024, 1, 10, tzinfo=UTC),
        val_end=datetime(2024, 1, 20, tzinfo=UTC),
        holdout_start=datetime(2024, 1, 20, tzinfo=UTC),
        holdout_end=datetime(2024, 1, 30, tzinfo=UTC),
        n_folds=2,
        label_horizon_bars=2,
        embargo_bars=1,
        execution_delay_bars=1,
        execution_mode="NEXT_BAR",
        taker_fee_bps=4.0,
        slippage_bps=2.0,
        funding_bps_per_8h=1.0,
    )


def _make_panel(n_bars: int = 120) -> tuple[pl.DataFrame, list[datetime], list[str], slice]:
    rng = np.random.default_rng(7)
    assets = ["ADAUSDT", "AVAXUSDT", "BNBUSDT", "BTCUSDT", "ETHUSDT", "SOLUSDT"]
    t0 = datetime(2024, 1, 1, tzinfo=UTC)
    ts = [t0 + timedelta(hours=4 * i) for i in range(n_bars)]

    rows: list[dict[str, object]] = []
    for j, asset in enumerate(assets):
        price = 100.0 + 10.0 * j
        for i, stamp in enumerate(ts):
            drift = 0.002 * rng.standard_normal()
            open_ = price
            close = open_ * (1.0 + drift)
            high = max(open_, close) * 1.005
            low = min(open_, close) * 0.995
            vol = 1000.0 * (5.0 if (i % 15 == 10 and j == 0) else 1.0)
            if i % 15 == 10 and j == 0:
                low = open_ * 0.96
                close = low + 0.01 * (high - low)
            funding = 0.0005 * (j - 2.5) + 0.0001 * np.sin(i / 5.0)
            rows.append(
                {
                    "timestamp": stamp,
                    "asset": asset,
                    "open": float(open_),
                    "high": float(high),
                    "low": float(low),
                    "close": float(close),
                    "volume": float(vol),
                    "funding_rate": float(funding),
                }
            )
            price = close

    panel = pl.DataFrame(rows).sort("timestamp", "asset")
    return panel, ts, assets, slice(60, n_bars)


@pytest.mark.parametrize(
    ("rel_path", "params"),
    [
        (
            "strategies/templates/signal_topk_template.py",
            {"lookback_bars": 6, "rebalance_cadence_bars": 4, "top_k": 2},
        ),
        (
            "strategies/templates/signal_event_template.py",
            {"clv_threshold": 0.80, "volume_ratio_threshold": 2.0, "volume_window_bars": 10, "hold_bars": 3, "weight": 0.20},
        ),
    ],
)
def test_signal_templates_pass_protocol_causality_and_engine(rel_path: str, params: dict) -> None:
    mod = load_module_from_path(ROOT / rel_path)
    assert detect_strategy_protocol(mod) == "causal_rules"

    contract = _make_contract()
    panel, ts, assets, val_slice = _make_panel(120)

    proof = verify_rules_strategy_prefix_invariance(mod, panel, contract, params)
    assert proof.checkpoints
    verify_rules_strategy_asset_independence(mod, panel, contract, params)

    strat = mod.strategy.configure_strategy(contract, params)
    out = run_engine_strategy(
        panel,
        strat,
        ts,
        assets,
        contract,
        val_slice,
        allow_leverage=False,
    )
    assert np.any(np.abs(out.positions) > 0.0)
    assert np.all(np.isfinite(out.net_returns))
    assert len(out.backtest_result.rejected_orders) == 0


def test_signal_strategy_rejects_future_lookahead() -> None:
    class LeakyTopK(TopKSignalStrategy):
        def score_expr(self, params: dict) -> pl.Expr:
            _ = params
            return pl.col("close").shift(-2).over("asset")

    leaky_mod = SimpleNamespace(strategy=LeakyTopK(), cross_sectional=True)
    contract = _make_contract()
    panel, _, _, _ = _make_panel(100)

    with pytest.raises(LookaheadLeakageError):
        verify_rules_strategy_prefix_invariance(
            leaky_mod, panel, contract, {"top_k": 2, "rebalance_cadence_bars": 1}
        )


def test_event_signal_strategy_rejects_future_lookahead() -> None:
    class LeakyEvent(EventSignalStrategy):
        def signal_expr(self, params: dict) -> pl.Expr:
            _ = params
            return (
                pl.when(pl.col("close").shift(-2).over("asset") > pl.col("close"))
                .then(1.0)
                .otherwise(-1.0)
            )

    leaky_mod = SimpleNamespace(strategy=LeakyEvent(), portfolio_coupled=True)
    contract = _make_contract()
    panel, _, _, _ = _make_panel(100)

    with pytest.raises(LookaheadLeakageError):
        verify_rules_strategy_prefix_invariance(
            leaky_mod, panel, contract, {"hold_bars": 3, "weight": 0.05}
        )
