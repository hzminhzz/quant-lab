"""Non-gating research diagnostics: native TradeAnalysis metrics and timing skill.

These report economic conventions explicitly and never change a promotion
threshold. The bar-level ``profit_factor`` reported by the runner is unchanged.
"""

from __future__ import annotations

import math
from typing import Any

import numpy as np
from ml4t.diagnostic.evaluation.trade_analysis import TradeAnalysis, TradeRecord

from warden.gates import annualised_sharpe

TRADE_CONVENTIONS = (
    "closed_trade_profit_factor: native ml4t.diagnostic TradeAnalysis over closed BacktestResult "
    "trades when available; fallback uses maximal contiguous runs of same-sign non-zero exposure "
    "(gross-active runs for dollar-neutral multi-asset books); sign flips and flat gaps start a "
    "new trade; partial scale-ins/scale-outs stay inside their trade; fees are charged on the bar "
    "they occur (turnover based) and net returns are summed per trade; ratio = sum(positive trade "
    "returns) / |sum(negative trade returns)|"
)
TIMING_CAVEAT = (
    "Exposure-aware circular-shift null: shifting preserves the declared position exposure "
    "(time-in-market and magnitudes) but assumes the return process is roughly stationary over "
    "the window. Under regimes/trends the empirical tail fraction is not an exact "
    "distribution-free p-value; read it as a labelled diagnostic, never as a gate."
)


def extract_closed_trade_records(
    backtest_result: Any, *, min_timestamp: Any | None = None
) -> list[TradeRecord]:
    """Convert closed ``BacktestResult.to_trade_records()`` dicts into validated ``TradeRecord``s."""
    raw_records = backtest_result.to_trade_records()
    records: list[TradeRecord] = []
    for rec in raw_records:
        if rec.get("status", "closed") != "closed":
            continue
        if (
            min_timestamp is not None
            and rec.get("timestamp") is not None
            and rec["timestamp"] < min_timestamp
        ):
            continue
        norm = dict(rec)
        qty = norm.get("quantity")
        if qty is not None and float(qty) < 0.0:
            norm["quantity"] = abs(float(qty))
            if not norm.get("direction"):
                norm["direction"] = "short"
        records.append(TradeRecord(**norm))
    records.sort(key=lambda r: (str(r.timestamp), str(r.symbol), float(r.pnl)))
    return records


def _fallback_episode_stats(pos: np.ndarray, net: np.ndarray) -> tuple[float, float, int]:
    """Gross-activity aware episode fallback when ``BacktestResult`` is absent."""
    if pos.ndim == 2 and pos.shape[1] > 1:
        active = np.any(np.abs(pos) > 1e-6, axis=1)
        net_exp = pos.sum(axis=1)
        if np.any(active) and float(np.mean(np.abs(net_exp[active]))) > 1e-6:
            sign = np.sign(net_exp)
            prev_active = np.concatenate(([False], active[:-1]))
            prev_sign = np.concatenate(([0.0], sign[:-1]))
            starts = active & (~prev_active | (sign != prev_sign))
        else:
            prev_active = np.concatenate(([False], active[:-1]))
            starts = active & ~prev_active
    else:
        exposure = pos[:, 0] if pos.ndim == 2 else pos
        active = np.abs(exposure) > 1e-9
        sign = np.sign(exposure)
        prev_active = np.concatenate(([False], active[:-1]))
        prev_sign = np.concatenate(([0.0], sign[:-1]))
        starts = active & (~prev_active | (sign != prev_sign))

    episodes = (
        np.bincount(
            np.cumsum(starts)[active] - 1,
            weights=net[active],
            minlength=int(starts.sum()),
        )
        if active.any()
        else np.zeros(0)
    )
    if not len(episodes):
        return 0.0, 0.0, 0
    gains = float(episodes[episodes > 0].sum())
    losses = abs(float(episodes[episodes < 0].sum())) + 1e-12
    return gains / losses, float(np.mean(episodes > 0)), len(episodes)


def compute_trade_metrics(
    positions,
    net_returns,
    asset_returns=None,
    bars_per_year: int = 8760,
    one_way_cost: float = 0.0,
    *,
    backtest_result: Any | None = None,
    min_timestamp: Any | None = None,
) -> dict:
    """Bar-level PF (unchanged), native TradeAnalysis closed-trade PF, and benchmark metrics."""
    pos = np.asarray(positions, dtype=float)
    net = np.asarray(net_returns, dtype=float)
    if pos.shape[0] != net.shape[0]:
        raise ValueError("positions and returns must cover the same bars")
    if pos.ndim == 2:
        active = np.any(np.abs(pos) > 1e-9, axis=1)
    else:
        active = np.abs(pos) > 1e-9

    if backtest_result is not None:
        closed_recs = extract_closed_trade_records(backtest_result, min_timestamp=min_timestamp)
        if closed_recs:
            stats = TradeAnalysis(closed_recs).compute_statistics()
            raw_pf = stats.profit_factor
            gross_profit = stats.gross_profit
            if raw_pf is not None and math.isfinite(float(raw_pf)):
                closed_pf = float(raw_pf)
            elif gross_profit is not None and gross_profit > 0.0:
                closed_pf = float(gross_profit) / 1e-12
            else:
                closed_pf = 0.0
            closed_hit = float(stats.win_rate)
            closed_count = int(stats.n_trades)
        else:
            closed_pf, closed_hit, closed_count = 0.0, 0.0, 0
        source = "ml4t_trade_analysis"
    else:
        closed_pf, closed_hit, closed_count = _fallback_episode_stats(pos, net)
        source = "position_episodes_fallback"

    bar_gains = float(net[net > 0].sum())
    bar_losses = abs(float(net[net < 0].sum())) + 1e-12
    active_net = net[active]
    sr = annualised_sharpe(active_net, bars_per_year) if len(active_net) > 1 else 0.0
    metrics: dict[str, Any] = {
        "bar_profit_factor": bar_gains / bar_losses,
        "closed_trade_profit_factor": closed_pf,
        "closed_trade_hit_rate": closed_hit,
        "closed_trade_count": closed_count,
        "trade_metrics_source": source,
        "active_sharpe": sr,
        "active_bar_share": float(np.mean(active)),
        "one_way_cost_decimal": float(one_way_cost),
        "trade_conventions": TRADE_CONVENTIONS,
    }
    if asset_returns is not None:
        arr = np.asarray(asset_returns, dtype=float)
        if arr.ndim == 2 and pos.ndim == 2 and arr.shape[1] == pos.shape[1]:
            active_cols = np.any(np.abs(pos) > 1e-9, axis=0)
            if np.any(active_cols):
                arr = arr[:, active_cols]
        bench = arr.mean(axis=1) if arr.ndim > 1 else arr
        diff = net - bench
        metrics.update(
            {
                "benchmark_net_sharpe": annualised_sharpe(bench, bars_per_year),
                "information_ratio": annualised_sharpe(diff, bars_per_year),
                "relative_return_annualized": float(np.mean(diff) * bars_per_year),
                "benchmark_conventions": (
                    "equal-weight buy-and-hold at 1/N, no costs; strategy net returns include fees"
                ),
            }
        )
    return metrics


def compute_shift_skill_pvalue(
    positions, returns, label_horizon: int, k: int = 200, seed: int = 42
) -> dict:
    """Deterministic exposure-preserving circular-shift timing diagnostic (no gate)."""
    pos, rets = np.asarray(positions, dtype=float), np.asarray(returns, dtype=float)
    if pos.shape != rets.shape:
        raise ValueError("positions and returns must have the same shape")
    n_bars = pos.shape[0]
    low, high = int(label_horizon) * 3, int(n_bars - label_horizon * 3)
    if low < 1 or high - low < 2:
        raise ValueError("insufficient bars for exposure-preserving shifts")
    observed = float(np.mean(np.sum(pos * rets, axis=1)))
    rng = np.random.default_rng(seed)
    shifts = rng.integers(low, high, size=k)
    null = np.array(
        [float(np.mean(np.sum(np.roll(pos, int(s), axis=0) * rets, axis=1))) for s in shifts]
    )
    return {
        "observed_statistic": observed,
        "p_value": float((1 + int(np.sum(null >= observed))) / (k + 1)),
        "null_mean": float(np.mean(null)),
        "null_std": float(np.std(null, ddof=1)),
        "null_q05": float(np.quantile(null, 0.05)),
        "null_q95": float(np.quantile(null, 0.95)),
        "k": int(k),
        "seed": int(seed),
        "valid_shift_range": [low, high],
        "time_in_market": float(np.mean(np.abs(pos).sum(axis=1) > 1e-12)),
        "exposure_preserved": True,
        "gate_applied": False,
        "caveat": TIMING_CAVEAT,
    }
