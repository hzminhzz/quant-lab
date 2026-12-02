"""Family-specific Stage 1 falsification gates, Stage 0 screen, and audit helpers (v2)."""

from __future__ import annotations

import math
from collections.abc import Sequence
from typing import TYPE_CHECKING, Any, Literal

import numpy as np

from warden.contracts import EvaluationContract, HypothesisSpec, Stage1Report
from warden.gates_v2 import (
    GATE_VERSION_V2,
    HOLDOUT_MAX_DD_CAP,
    PORTFOLIO_MAX_ABS_CORR,
    PORTFOLIO_MAX_RISK_CONTRIBUTION,
    PORTFOLIO_MIN_EFFECTIVE_N_RISK,
    PORTFOLIO_MIN_OVERLAP_DAYS,
    PORTFOLIO_MIN_POSITIVE_SLEEVE_FRAC,
    PORTFOLIO_MIN_SLEEVES,
    SLEEVE_SR2_FLOOR,
    SLEEVE_SR2_RATIO,
    STAGE1_CCR_FLOOR,
    STAGE1_PSR_FLOOR,
    STAGE1_TOP5_GP_CAP,
    STAGE3_MAX_PBO,
    STAGE3_TOP5_GP_CAP,
    STAGE3_WINSOR_RETENTION,
    TRACK_A_DSR_FLOOR,
    TRACK_B_DSR_FLOOR,
    aggregate_to_utc_daily,
    compute_cost_coverage_ratio,
    compute_daily_psr,
    compute_lo_acf_mult,
    compute_min_trl_days,
    compute_portfolio_risk_parity,
    compute_top5_gp_share,
    compute_v2_dsr,
    compute_winsor_sharpe,
    evaluate_portfolio_holdout_v2,
    evaluate_stage1_carry_v2,
    evaluate_stage1_meta_v2,
    evaluate_stage1_ml_v2,
    evaluate_stage1_rules_v2,
    evaluate_stage3_verdict_v2,
)
from warden.registry import PER_HYPOTHESIS_CAP, HypothesisBudgetExhaustedError

if TYPE_CHECKING:
    import polars as pl

__all__ = [
    "AUDIT_DSR_FLOOR",
    "CADENCE_MATERIAL_DIVERGENCE_RATIO",
    "CADENCE_POSITION_TOLERANCE",
    "CARRY_ADF_ALPHA",
    "DSR_FLOOR",
    "GATE_VERSION_V2",
    "HOLDOUT_MAX_DD_CAP",
    "HOLDOUT_RATIO_FLOOR",
    "HOLDOUT_SR_FLOOR",
    "IC_T_FLOOR",
    "META_MAX_SHARPE_LOSS",
    "META_RISK_REDUCTION_FLOOR",
    "META_TURNOVER_REDUCTION_FLOOR",
    "MIN_DAILY_AGGREGATION_DAYS",
    "MIN_SR",
    "NEIGHBOR_FRAC_POSITIVE_FLOOR",
    "NEIGHBOR_MAX_SR_FLOOR",
    "NEIGHBOR_STABILITY_RATIO",
    "PORTFOLIO_MAX_ABS_CORR",
    "PORTFOLIO_MAX_RISK_CONTRIBUTION",
    "PORTFOLIO_MIN_EFFECTIVE_N_RISK",
    "PORTFOLIO_MIN_OVERLAP_DAYS",
    "PORTFOLIO_MIN_POSITIVE_SLEEVE_FRAC",
    "PORTFOLIO_MIN_SLEEVES",
    "REVISE_SR_FLOOR",
    "SLEEVE_SR2_FLOOR",
    "SLEEVE_SR2_RATIO",
    "SR2_FLOOR",
    "SRD_FLOOR",
    "STAGE1_CCR_FLOOR",
    "STAGE1_PSR_FLOOR",
    "STAGE1_TOP5_GP_CAP",
    "STAGE3_MAX_PBO",
    "STAGE3_TOP5_GP_CAP",
    "STAGE3_WINSOR_RETENTION",
    "TRACK_A_DSR_FLOOR",
    "TRACK_B_DSR_FLOOR",
    "GateFalsificationError",
    "aggregate_to_utc_daily",
    "annualised_sharpe",
    "apply_causal_meta_overlay",
    "compute_cost_coverage_ratio",
    "compute_cross_sectional_ic_for_screen",
    "compute_daily_psr",
    "compute_lo_acf_mult",
    "compute_min_trl_days",
    "compute_portfolio_risk_parity",
    "compute_top5_gp_share",
    "compute_v2_dsr",
    "compute_winsor_sharpe",
    "daily_periods_per_year",
    "empirical_holding_volatility",
    "evaluate_cadence_alignment",
    "evaluate_fold_isolation_evidence",
    "evaluate_neighbor_stability",
    "evaluate_portfolio_holdout_v2",
    "evaluate_stage0_feasibility",
    "evaluate_stage1_carry_rv",
    "evaluate_stage1_cross_sectional_ml",
    "evaluate_stage1_meta_overlay",
    "evaluate_stage1_rules_ts",
    "evaluate_stage3_verdict_v2",
    "measure_trading_cadence",
    "per_bar_sharpe",
    "resolve_evaluation_returns",
]


class GateFalsificationError(ValueError):
    pass


# Single gate vocabulary: runner, cli audit, and qualify compare against these, never literals.
# PER_HYPOTHESIS_CAP is a governance fact owned by the registry (imported above), not redefined here.
MIN_SR = {"cross_sectional_ml": 1.2, "rules_ts": 1.0, "carry_rv": 1.0, "meta_overlay": 1.0}
SR2_FLOOR, SRD_FLOOR, DSR_FLOOR, IC_T_FLOOR = 0.50, 0.0, TRACK_A_DSR_FLOOR, 2.0
AUDIT_DSR_FLOOR = TRACK_A_DSR_FLOOR
NEIGHBOR_STABILITY_RATIO, NEIGHBOR_MAX_SR_FLOOR = 0.70, 0.0
NEIGHBOR_FRAC_POSITIVE_FLOOR = 0.75
HOLDOUT_SR_FLOOR, HOLDOUT_RATIO_FLOOR, REVISE_SR_FLOOR = 0.80, 0.50, 1.0
CARRY_ADF_ALPHA = 0.05
META_TURNOVER_REDUCTION_FLOOR = 0.20
META_RISK_REDUCTION_FLOOR = 0.10
META_MAX_SHARPE_LOSS = 0.05
# Every real market contract spans >= 126 calendar days; sub-month synthetic fixtures (< 20 UTC
# days) keep bar-unit evaluation so short unit tests do not collapse to 2-4 daily samples.
MIN_DAILY_AGGREGATION_DAYS = 20
# Audit Check 1 materiality: for causal_model, decision (rebalance) cadence must sit within this
# factor of contract.label_horizon_bars; for all families, completed holding epochs must sit within
# the same factor of expected_holding_bars. Open terminal epochs are right-censored and reported.
CADENCE_MATERIAL_DIVERGENCE_RATIO = 4.0
CADENCE_POSITION_TOLERANCE = 1e-12


def daily_periods_per_year(asset_class: str | None) -> int:
    """Canonical UTC-daily annualisation: 365 for 24/7 crypto perpetuals, 252 elsewhere."""
    return 365 if str(asset_class or "").strip().lower() == "crypto_perps" else 252


def resolve_evaluation_returns(
    net_returns: Sequence[float] | np.ndarray,
    *,
    timestamps_ns: Sequence[int] | np.ndarray | None = None,
    positions: Sequence[Any] | np.ndarray | None = None,
    bars_per_year: int = 252,
    asset_class: str | None = None,
) -> tuple[np.ndarray, np.ndarray, int, str]:
    """Return ``(eval_returns, active_mask, periods_per_year, basis)``.

    Uses UTC-daily compounded returns whenever ``timestamps_ns`` covers at least
    :data:`MIN_DAILY_AGGREGATION_DAYS` calendar days (all real contracts). Short
    sub-month fixtures and timestamp-less unit calls fall back to bar units so they
    remain statistically testable without fabricating calendar dates.
    """
    net_arr = np.asarray(net_returns, dtype=float)
    pos_arr = np.asarray(positions, dtype=float) if positions is not None else None
    if timestamps_ns is not None and len(net_arr) > 0:
        daily_ret, daily_active = aggregate_to_utc_daily(
            net_arr, timestamps_ns=timestamps_ns, positions=pos_arr
        )
        if len(daily_ret) >= MIN_DAILY_AGGREGATION_DAYS:
            return daily_ret, daily_active, daily_periods_per_year(asset_class), "utc_day"
    if pos_arr is not None:
        if pos_arr.ndim == 2:
            active_bars = np.any(np.abs(pos_arr) > 1e-6, axis=1)
        else:
            active_bars = np.abs(pos_arr) > 1e-6
    else:
        active_bars = np.abs(net_arr) > 1e-10
    return net_arr, active_bars, max(1, int(bars_per_year)), "bar_short_window"


def evaluate_stage0_feasibility(
    contract: EvaluationContract,
    hypothesis: HypothesisSpec,
    holding_volatility: float,
    trials_used: int,
) -> bool:
    if trials_used >= PER_HYPOTHESIS_CAP:
        raise HypothesisBudgetExhaustedError(
            f"Hypothesis {hypothesis.hypothesis_id} budget exhausted "
            f"({trials_used}/{PER_HYPOTHESIS_CAP})"
        )
    hurdle = contract.total_one_way_cost_decimal() * 2.0 * contract.min_expected_move_to_cost_ratio
    if holding_volatility < hurdle:
        raise GateFalsificationError(
            f"Holding volatility ({holding_volatility:.6f}) < hurdle ({hurdle:.6f})"
        )
    return True


def evaluate_stage1_cross_sectional_ml(
    ic_series: Sequence[float] | np.ndarray,
    min_mean_ic: float | None = None,
    min_hac_tstat: float = IC_T_FLOOR,
    max_lags: int = 5,
    label_horizon: int | None = None,
    *,
    fold_ics: Sequence[float] | None = None,
    quantile_returns: Sequence[float] | None = None,
    estimated_turnover_cost_per_rebalance: float | None = None,
    median_cross_section_n: int = 20,
) -> Stage1Report:
    """Gate cross-sectional ML signals via ``gates_v2.evaluate_stage1_ml_v2``."""
    arr = np.asarray(ic_series, dtype=float)
    arr = arr[np.isfinite(arr)]
    if len(arr) < 10:
        return Stage1Report(
            "cross_sectional_ml",
            False,
            {"mean_ic": 0.0, "ic_hac_tstat": 0.0, "gate_version": GATE_VERSION_V2},
            "Insufficient IC series",
        )
    if float(np.std(arr)) < 1e-6:
        return Stage1Report(
            "cross_sectional_ml",
            False,
            {
                "mean_ic": float(np.mean(arr)),
                "ic_hac_tstat": 0.0,
                "gate_version": GATE_VERSION_V2,
            },
            "Near-zero IC variance",
        )

    v2 = evaluate_stage1_ml_v2(
        arr,
        fold_ics=fold_ics,
        quantile_returns=quantile_returns,
        estimated_turnover_cost_per_rebalance=estimated_turnover_cost_per_rebalance,
        median_cross_section_n=median_cross_section_n,
        label_horizon=label_horizon,
        max_lags=max_lags,
    )
    metrics = dict(v2.metrics)
    metrics.setdefault("gate_version", GATE_VERSION_V2)

    if "ic_hac_p_value" not in metrics or "effective_lags" not in metrics:
        from ml4t.diagnostic.metrics import compute_ic_hac_stats

        if label_horizon is not None:
            eff_horizon = min(max(1, int(label_horizon)), max(1, len(arr) - 1))
            eff_maxlags = None
        else:
            eff_horizon = None
            eff_maxlags = min(max_lags, max(1, len(arr) // 2 - 1))
        hac = compute_ic_hac_stats(
            arr,
            maxlags=eff_maxlags,
            label_horizon=eff_horizon,
            kernel="bartlett",
            allow_naive_fallback=True,
        )
        raw_p = float(hac["p_value"])
        metrics.setdefault("ic_hac_p_value", raw_p if math.isfinite(raw_p) else 1.0)
        metrics.setdefault("effective_lags", int(hac["effective_lags"]))

    mean_ic = float(metrics.get("mean_ic") or 0.0)
    t_stat = float(metrics.get("ic_hac_tstat") or 0.0)
    passed = bool(v2.passed)
    if min_mean_ic is not None:
        passed = passed and (mean_ic >= float(min_mean_ic))
    if min_hac_tstat != IC_T_FLOOR:
        passed = passed and (t_stat >= float(min_hac_tstat))
    return Stage1Report("cross_sectional_ml", passed, metrics, v2.notes)


def compute_cross_sectional_ic_for_screen(
    predictions: pl.DataFrame,
    forward_returns: pl.DataFrame,
    *,
    pred_col: str = "prediction",
    ret_col: str = "forward_return",
    date_col: str = "timestamp",
    entity_col: str = "asset",
    min_obs: int = 5,
) -> np.ndarray:
    """Compute per-timestamp cross-sectional Spearman IC array for Stage 1 screening."""
    import polars as pl
    from ml4t.diagnostic.metrics import cross_sectional_ic_series

    ic_df = cross_sectional_ic_series(
        predictions,
        forward_returns,
        pred_col=pred_col,
        ret_col=ret_col,
        date_col=date_col,
        entity_col=entity_col,
        min_obs=min_obs,
    )
    arr = ic_df.get_column("ic").cast(pl.Float64).drop_nulls().to_numpy()
    return arr[np.isfinite(arr)]


def _descriptive_episode_pf(
    net_arr: np.ndarray,
    pos_arr: np.ndarray | None,
    active: np.ndarray,
    avg_holding: float,
    holding_horizon_bars: int | None,
) -> tuple[float, str]:
    """Descriptive closed-trade / holding-horizon profit factor (never a hard gate in v2)."""
    episodes = np.empty(0, dtype=float)
    if pos_arr is not None:
        if pos_arr.ndim == 2 and pos_arr.shape[1] > 1:
            net_exp = pos_arr.sum(axis=1)
            gross_active = np.any(np.abs(pos_arr) > 1e-6, axis=1)
            # Dollar-neutral books have net_exp ~ 0 while gross_active is True; segment on
            # gross-active runs rather than collapsing episodes to zero.
            if np.any(gross_active) and float(np.mean(np.abs(net_exp[gross_active]))) > 1e-6:
                sign = np.sign(net_exp)
                prev_act = np.concatenate(([False], gross_active[:-1]))
                prev_sign = np.concatenate(([0.0], sign[:-1]))
                starts = gross_active & (~prev_act | (sign != prev_sign))
            else:
                prev_act = np.concatenate(([False], gross_active[:-1]))
                starts = gross_active & ~prev_act
            n_episodes = int(starts.sum())
            if n_episodes >= 2:
                ep_ids = np.cumsum(starts)[gross_active] - 1
                episodes = np.bincount(ep_ids, weights=net_arr[gross_active], minlength=n_episodes)
        else:
            exposure = pos_arr[:, 0] if pos_arr.ndim == 2 else pos_arr
            exp_active = np.abs(exposure) > 1e-6
            if np.any(exp_active):
                sign = np.sign(exposure)
                prev_active = np.concatenate(([False], exp_active[:-1]))
                prev_sign = np.concatenate(([0.0], sign[:-1]))
                starts = exp_active & (~prev_active | (sign != prev_sign))
                n_episodes = int(starts.sum())
                if n_episodes >= 2:
                    ep_ids = np.cumsum(starts)[exp_active] - 1
                    episodes = np.bincount(ep_ids, weights=net_arr[exp_active], minlength=n_episodes)

    if len(episodes) >= 2:
        gains = float(episodes[episodes > 0].sum())
        losses = float(np.abs(episodes[episodes < 0].sum())) + 1e-12
        return gains / losses, "closed_trade"

    if holding_horizon_bars is not None:
        h = max(1, int(holding_horizon_bars))
    elif pos_arr is not None:
        h = max(1, round(avg_holding))
    else:
        h = 1
    active_net = net_arr[active]
    n_full = len(active_net) // h
    if n_full >= 2:
        horizon_rets = active_net[: n_full * h].reshape(n_full, h).sum(axis=1)
        rem = len(active_net) - n_full * h
        if rem > 0:
            horizon_rets = np.append(horizon_rets, float(active_net[n_full * h :].sum()))
    else:
        horizon_rets = active_net
    gains = float(horizon_rets[horizon_rets > 0].sum())
    losses = float(np.abs(horizon_rets[horizon_rets < 0].sum())) + 1e-12
    return gains / losses, "holding_horizon"


def evaluate_stage1_rules_ts(
    net_returns: Sequence[float] | np.ndarray,
    gross_returns: Sequence[float] | np.ndarray,
    one_way_cost: float,
    positions: Sequence[Any] | np.ndarray | None = None,
    min_profit_factor: float = 1.15,
    min_time_in_market: float = 0.05,
    edge_cost_multiplier: float = 1.5,
    bars_per_year: int = 8760,
    holding_horizon_bars: int | None = None,
    *,
    timestamps_ns: Sequence[int] | np.ndarray | None = None,
    asset_class: str | None = None,
    closed_trade_pnls: Sequence[float] | None = None,
) -> Stage1Report:
    """Gate time-series rules via ``gates_v2.evaluate_stage1_rules_v2``.

    ``min_profit_factor`` and ``min_time_in_market`` are retained for call-site
    compatibility; v2 gates on UTC-daily PSR, friction coverage ratio, active-day
    count, and the scale/sparsity-invariant outlier suite (winsorized Sharpe,
    top-5% gross-profit share, leave-best-day-out net return).
    """
    _ = (min_profit_factor, min_time_in_market)
    net_arr = np.asarray(net_returns, dtype=float)
    gross_arr = np.asarray(gross_returns, dtype=float)
    pos_arr = np.asarray(positions, dtype=float) if positions is not None else None
    if pos_arr is not None:
        active = (
            np.any(np.abs(pos_arr) > 1e-6, axis=1)
            if pos_arr.ndim == 2
            else np.abs(pos_arr) > 1e-6
        )
    else:
        active = np.abs(gross_arr) > 1e-10
    n_total, n_active = len(net_arr), int(np.sum(active))
    if n_total == 0 or n_active == 0:
        return Stage1Report("rules_ts", False, {"gate_version": GATE_VERSION_V2}, "Zero active bars")

    time_in_market = n_active / n_total
    active_gross = gross_arr[active]
    cond_edge = float(np.mean(active_gross))
    bar_gains = float(np.sum(net_arr[net_arr > 0]))
    bar_losses = float(np.abs(np.sum(net_arr[net_arr < 0]))) + 1e-12
    bar_profit_factor = bar_gains / bar_losses
    if pos_arr is not None:
        turn = float(np.sum(np.abs(np.diff(pos_arr, axis=0, prepend=0.0))))
        gross_exposure_sum = float(np.sum(np.abs(pos_arr)))
        avg_holding = (2.0 * gross_exposure_sum / turn) if turn > 1e-6 else 1.0
        trade_edge = (2.0 * float(np.sum(active_gross)) / turn) if turn > 1e-6 else cond_edge
    else:
        avg_holding = 1.0
        trade_edge = cond_edge

    profit_factor, pf_basis = _descriptive_episode_pf(
        net_arr, pos_arr, active, avg_holding, holding_horizon_bars
    )
    eval_net, eval_active, eval_ppy, eval_basis = resolve_evaluation_returns(
        net_arr,
        timestamps_ns=timestamps_ns,
        positions=pos_arr,
        bars_per_year=bars_per_year,
        asset_class=asset_class,
    )
    use_daily = eval_basis == "utc_day"
    v2_report = evaluate_stage1_rules_v2(
        net_arr,
        gross_arr,
        positions=pos_arr,
        timestamps_ns=timestamps_ns if use_daily else None,
        bars_per_day=None if use_daily else 1,
        periods_per_year=eval_ppy,
        closed_trade_pnls=closed_trade_pnls,
        min_psr=STAGE1_PSR_FLOOR,
        min_cost_coverage=max(STAGE1_CCR_FLOOR, float(edge_cost_multiplier)),
        max_top5_gp_share=STAGE1_TOP5_GP_CAP,
    )
    winsor_sr = compute_winsor_sharpe(eval_net, active_mask=eval_active, periods_per_year=eval_ppy)
    top5_gp = compute_top5_gp_share(eval_net, active_mask=eval_active)
    ex_best = float(np.sum(eval_net) - np.max(eval_net)) if len(eval_net) >= 2 else 0.0
    ccr = compute_cost_coverage_ratio(gross_arr, net_arr)

    metrics: dict[str, Any] = {
        "gate_version": GATE_VERSION_V2,
        "eval_basis": eval_basis,
        "conditional_edge": cond_edge,
        "profit_factor": profit_factor,
        "bar_profit_factor": bar_profit_factor,
        "pf_basis": pf_basis,
        "time_in_market": time_in_market,
        "avg_holding_bars": avg_holding,
        "trade_edge": trade_edge,
        "one_way_cost": float(one_way_cost),
        "cost_coverage_ratio": ccr,
        "winsor_sharpe_2p5": winsor_sr,
        "top5_gp_share": top5_gp,
        "ex_best_day_net": ex_best,
        **v2_report.metrics,
    }
    return Stage1Report("rules_ts", bool(v2_report.passed), metrics, v2_report.notes)


def evaluate_stage1_carry_rv(
    net_carry_series: Sequence[float] | np.ndarray,
    spread_series: Sequence[float] | np.ndarray,
    *,
    max_adf_p_value: float = CARRY_ADF_ALPHA,
    min_carry_hac_t: float = 1.0,
    max_p99_excursion_z: float = 5.0,
    min_obs: int = 20,
) -> Stage1Report:
    """Gate carry/RV mechanisms via ``gates_v2.evaluate_stage1_carry_v2`` (ADF + KPSS consensus)."""
    net_arr = np.asarray(net_carry_series, dtype=float)
    spread_arr = np.asarray(spread_series, dtype=float)
    if net_arr.ndim != 1 or spread_arr.ndim != 1:
        raise ValueError("net_carry_series and spread_series must be 1D vectors")
    if len(net_arr) != len(spread_arr):
        raise ValueError(
            f"Carry and spread lengths must match ({len(net_arr)} != {len(spread_arr)})"
        )
    valid_mask = np.isfinite(net_arr) & np.isfinite(spread_arr)
    net_clean = net_arr[valid_mask]
    spread_clean = spread_arr[valid_mask]
    n_obs = len(spread_clean)
    if n_obs < min_obs or float(np.std(spread_clean)) < 1e-12:
        return Stage1Report(
            "carry_rv",
            False,
            {
                "n_obs": float(n_obs),
                "mean_net_carry": float(np.mean(net_clean)) if n_obs else 0.0,
                "gate_version": GATE_VERSION_V2,
            },
            f"Insufficient or degenerate carry/spread series (n_obs={n_obs})",
        )

    # A deterministic strictly positive constant carry stream has infinite t-stat (sigma == 0).
    eff_min_t = (
        0.0
        if (float(np.std(net_clean)) < 1e-12 and float(np.mean(net_clean)) > 0.0)
        else float(min_carry_hac_t)
    )
    v2 = evaluate_stage1_carry_v2(
        net_clean,
        spread_clean,
        alpha=float(max_adf_p_value),
        min_carry_hac_t=eff_min_t,
        max_p99_excursion_z=float(max_p99_excursion_z),
        min_obs=min_obs,
    )
    spread_mean = float(np.mean(spread_clean))
    spread_std = float(np.std(spread_clean, ddof=1))
    abs_z = np.abs((spread_clean - spread_mean) / max(spread_std, 1e-12))
    running_max = np.maximum.accumulate(spread_clean)

    metrics: dict[str, Any] = {
        "gate_version": GATE_VERSION_V2,
        "n_obs": float(n_obs),
        "mean_net_carry": float(np.mean(net_clean)),
        "total_net_carry": float(np.sum(net_clean)),
        "max_abs_excursion_z": float(np.max(abs_z)),
        "p99_abs_excursion_z": float(np.percentile(abs_z, 99.0)),
        "max_spread_drawdown": float(np.max(running_max - spread_clean)),
        **v2.metrics,
    }
    return Stage1Report("carry_rv", bool(v2.passed), metrics, v2.notes)


def measure_trading_cadence(
    positions: Sequence[Sequence[float]] | np.ndarray,
    *,
    tolerance: float = CADENCE_POSITION_TOLERANCE,
) -> dict[str, float]:
    """Measure rebalance and holding cadence from an *executed* position tape."""
    mat = np.asarray(positions, dtype=float)
    if mat.ndim != 2:
        raise ValueError("positions must be a 2D (bars x assets) tape")
    n_bars = int(mat.shape[0])
    if n_bars == 0:
        return {
            "n_bars": 0.0,
            "rebalance_events": 0.0,
            "rebalance_cadence_bars": 0.0,
            "holding_cadence_bars": 0.0,
            "holding_completed_cadence_bars": 0.0,
            "holding_completed_epochs": 0.0,
            "holding_censored_epochs": 0.0,
            "assets_held": 0.0,
        }
    previous = np.vstack([np.zeros((1, mat.shape[1]), dtype=float), mat[:-1]])
    changed = np.abs(mat - previous) > tolerance
    rebalance_events = int(np.count_nonzero(changed.any(axis=1)))
    holding_lengths: list[float] = []
    completed_lengths: list[float] = []
    completed_assets = 0
    completed_epochs = 0
    censored_epochs = 0
    for column in range(mat.shape[1]):
        series = mat[:, column]
        held = np.abs(series) > tolerance
        held_bars = int(np.count_nonzero(held))
        if held_bars == 0:
            continue
        sign = np.sign(series)
        opens = np.zeros(n_bars, dtype=bool)
        opens[0] = bool(held[0])
        sign_flips = sign[1:] != sign[:-1]
        opens[1:] = held[1:] & (~held[:-1] | sign_flips)
        starts = np.flatnonzero(opens)
        epochs = int(max(1, len(starts)))
        holding_lengths.append(held_bars / float(epochs))
        ends = np.flatnonzero(held[:-1] & (~held[1:] | sign_flips)) + 1
        censored_epochs += int(held[-1])
        completed_epochs += len(ends)
        if len(ends):
            completed_assets += 1
            completed_lengths.append(float(np.mean(ends - starts[: len(ends)])))
    return {
        "n_bars": float(n_bars),
        "rebalance_events": float(rebalance_events),
        "rebalance_cadence_bars": float(n_bars / max(1, rebalance_events)),
        "holding_cadence_bars": float(np.mean(holding_lengths)) if holding_lengths else 0.0,
        "holding_completed_cadence_bars": (
            float(np.mean(completed_lengths)) if completed_lengths else 0.0
        ),
        "holding_completed_epochs": float(completed_epochs),
        "holding_censored_epochs": float(censored_epochs),
        "holding_completed_assets": float(completed_assets),
        "assets_held": float(len(holding_lengths)),
    }


def evaluate_cadence_alignment(
    evidence: dict[str, Any] | None,
    *,
    label_horizon_bars: int,
    expected_holding_bars: int | None = None,
    execution_protocol: str | None = None,
    strategy_family: str | None = None,
    divergence_ratio: float = CADENCE_MATERIAL_DIVERGENCE_RATIO,
) -> dict[str, Any]:
    """Audit Check 1: verify trading cadence against declared horizon.

    For supervised ``causal_model`` strategies (or direct unit calls without a
    non-model protocol/family), BOTH decision cadence (against ``label_horizon_bars``)
    and completed holding cadence (against ``expected_holding_bars``) are judged.
    For label-free ``causal_rules`` / ``rules_ts`` / ``carry_rv`` strategies, only
    completed holding cadence against ``expected_holding_bars`` is judged so
    multi-bar rules and ``TopKSignalStrategy`` templates are not failed against an
    unrelated ML label horizon.
    """
    horizon = int(label_horizon_bars or 0)
    non_model = (execution_protocol == "causal_rules") or (
        execution_protocol != "causal_model" and strategy_family in {"rules_ts", "carry_rv"}
    )
    check_decision = not non_model
    result: dict[str, Any] = {
        "passed": False,
        "label_horizon_bars": float(horizon),
        "evidence": "absent",
        "material_divergence": None,
        "decision_divergence": None,
        "decision_check_applicable": bool(check_decision),
        "holding_divergence": None,
        "holding_cadence_basis": "unavailable",
        "declared_alignment": None,
    }
    if horizon < 1:
        result["reason"] = "contract label_horizon_bars must be >= 1"
        return result
    if not isinstance(evidence, dict) or not evidence:
        if execution_protocol:
            result["reason"] = (
                f"no cadence evidence recorded although the trial records "
                f"execution_protocol={execution_protocol}; trading cadence cannot be audited"
            )
            return result
        result["passed"] = True
        result["reason"] = "no cadence evidence recorded for this trial"
        return result

    rebalance = float(evidence.get("rebalance_cadence_bars") or 0.0)
    holding = float(evidence.get("holding_cadence_bars") or 0.0)
    completed_holding = float(evidence.get("holding_completed_cadence_bars") or 0.0)
    if "holding_completed_epochs" in evidence:
        completed_epochs = int(evidence.get("holding_completed_epochs") or 0)
    else:
        completed_epochs = -1
    declared_holding_horizon = evidence.get("expected_holding_bars")
    if expected_holding_bars is None and isinstance(declared_holding_horizon, (int, float)):
        expected_holding_bars = int(declared_holding_horizon)
    holding_horizon = int(expected_holding_bars or horizon)
    result.update(
        evidence="recorded",
        observed_rebalance_cadence_bars=rebalance,
        observed_holding_cadence_bars=holding,
        observed_holding_completed_cadence_bars=completed_holding,
        holding_completed_epochs=float(max(0, completed_epochs)),
        holding_horizon_bars=float(holding_horizon),
    )
    if rebalance <= 0.0 or holding <= 0.0:
        result["reason"] = "recorded cadence is degenerate (no rebalance or no holding)"
        return result

    upper = float(horizon) * float(divergence_ratio)
    lower = float(horizon) / float(divergence_ratio)
    decision_diverges = ((rebalance > upper) or (rebalance < lower)) if check_decision else False
    result["decision_divergence"] = bool(decision_diverges)
    if completed_epochs > 0:
        result["holding_cadence_basis"] = "completed_epochs"
    elif completed_epochs == 0:
        result["holding_cadence_basis"] = "right_censored"
    else:
        result["holding_cadence_basis"] = "all_epochs"
        completed_holding = holding
        result["observed_holding_completed_cadence_bars"] = completed_holding
    if result["holding_cadence_basis"] == "right_censored":
        result["holding_divergence"] = None
    else:
        holding_upper = float(holding_horizon) * float(divergence_ratio)
        holding_lower = float(holding_horizon) / float(divergence_ratio)
        holding_diverges = (completed_holding > holding_upper) or (
            completed_holding < holding_lower
        )
        result["holding_divergence"] = bool(holding_diverges)
    result["holding_beyond_label_horizon"] = bool(holding > upper)

    declared = evidence.get("declared_alignment")
    declared_reason = ""
    declared_cadence: float | None = None
    declared_holding: float | None = None
    if isinstance(declared, dict):
        declared_reason = str(declared.get("reason") or "").strip()
        raw_cadence = declared.get("declared_cadence_bars")
        raw_holding = declared.get("declared_holding_bars")
        if isinstance(raw_cadence, (int, float)) and not isinstance(raw_cadence, bool):
            declared_cadence = float(raw_cadence)
        if isinstance(raw_holding, (int, float)) and not isinstance(raw_holding, bool):
            declared_holding = float(raw_holding)
        result["declared_alignment"] = {
            "reason": declared_reason,
            "declared_cadence_bars": declared_cadence,
            "declared_holding_bars": declared_holding,
        }
    has_reason = bool(declared_reason)

    def _agrees(declared_value: float, measured: float) -> bool:
        declared_upper = declared_value * float(divergence_ratio)
        declared_lower = declared_value / float(divergence_ratio)
        return declared_lower <= measured <= declared_upper

    decision_waived = (
        has_reason
        and declared_cadence is not None
        and _agrees(declared_cadence, rebalance)
    )
    holding_waived = (
        has_reason
        and declared_holding is not None
        and _agrees(declared_holding, completed_holding)
    )
    result["declared_alignment_valid"] = {
        "decision": bool(decision_waived) if decision_diverges else None,
        "holding": bool(holding_waived) if result["holding_divergence"] else None,
    }
    result["material_divergence"] = bool(decision_diverges or result["holding_divergence"])

    if not decision_diverges and not result["holding_divergence"]:
        result["passed"] = True
        if non_model:
            if result["holding_cadence_basis"] == "right_censored":
                result["reason"] = (
                    f"non-model strategy holding is right-censored (no completed epoch) against "
                    f"declared holding horizon {holding_horizon}; label_horizon_bars not applicable"
                )
            else:
                result["reason"] = (
                    f"non-model observed holding {completed_holding:.2f} bars agrees with "
                    f"declared holding horizon {holding_horizon} "
                    "(label_horizon_bars check applies only to causal_model)"
                )
        elif result["holding_cadence_basis"] == "right_censored":
            result["reason"] = (
                f"observed decision cadence {rebalance:.2f} bars agrees with label horizon "
                f"{horizon}; holding is right-censored (no completed epoch), so it is "
                f"reported and not judged"
            )
        else:
            result["reason"] = (
                f"observed decision cadence {rebalance:.2f} bars agrees with label horizon "
                f"{horizon} and observed holding {completed_holding:.2f} bars agrees with "
                f"declared holding horizon {holding_horizon}"
            )
        return result

    problems: list[str] = []
    blocking: list[str] = []
    if decision_diverges:
        problems.append(
            f"observed decision cadence {rebalance:.2f} bars diverges from label horizon "
            f"{horizon} (band {lower:.2f}-{upper:.2f})"
        )
        if not decision_waived:
            blocking.append("decision")
    if result["holding_divergence"]:
        problems.append(
            f"observed holding cadence {completed_holding:.2f} bars diverges from declared "
            f"holding horizon {holding_horizon} (band "
            f"{holding_horizon / float(divergence_ratio):.2f}-"
            f"{holding_horizon * float(divergence_ratio):.2f})"
        )
        if not holding_waived:
            blocking.append("holding")
    result["blocking_dimensions"] = blocking
    if not blocking:
        result["passed"] = True
        result["reason"] = "materially divergent cadence carries a declared alignment"
        return result
    suffix = (
        "without declared alignment"
        if not has_reason and declared_cadence is None and declared_holding is None
        else "without declared alignment: a declaration needs a reason and a cadence that "
        "agrees with the measured tape"
    )
    result["reason"] = "; ".join(problems) + " " + suffix
    return result


def evaluate_fold_isolation_evidence(
    *,
    family: str | None,
    protocol: str | None,
    evidence: dict[str, Any] | None,
    contract: EvaluationContract,
) -> dict[str, Any]:
    """Audit Check 4: require verified fold-isolated ML execution, not contract integers."""
    label_horizon = int(contract.label_horizon_bars)
    delay = int(contract.execution_delay_bars)
    embargo = int(contract.embargo_bars)
    required_gap = label_horizon + delay + embargo
    ml_trial = protocol == "causal_model" or family == "cross_sectional_ml"
    result: dict[str, Any] = {
        "passed": False,
        "basis": "fold_isolation_evidence" if ml_trial else "contract_integers",
        "ml_trial": bool(ml_trial),
        "required_gap_bars": float(required_gap),
    }
    if not ml_trial:
        result["passed"] = (contract.n_folds >= 2 and embargo >= 1) or family == "rules_ts"
        return result
    if not isinstance(evidence, dict) or not evidence:
        result["reason"] = "no fold-isolation execution evidence recorded for this ML trial"
        return result
    folds = int(evidence.get("folds") or 0)
    raw_gap = evidence.get("min_gap_bars")
    min_gap = (
        float(raw_gap)
        if isinstance(raw_gap, (int, float)) and not isinstance(raw_gap, bool)
        else -1.0
    )
    labels_stripped = evidence.get("labels_stripped") is True
    evidence_protocol = evidence.get("protocol")
    result.update(
        folds=float(folds),
        min_gap_bars=min_gap,
        labels_stripped=labels_stripped,
        evidence_protocol=evidence_protocol,
    )
    checks = {
        "protocol_is_causal_model": evidence_protocol == "causal_model",
        "folds_executed": folds >= int(contract.n_folds),
        "purge_embargo_applied": min_gap >= float(required_gap),
        "validation_labels_stripped": labels_stripped,
        "evaluator_verified": evidence.get("verified") is True,
    }
    result["checks"] = checks
    result["passed"] = all(checks.values())
    if not result["passed"]:
        result["reason"] = "fold-isolation evidence failed: " + ", ".join(
            name for name, ok in checks.items() if not ok
        )
    return result


def apply_causal_meta_overlay(
    primary_signal: Sequence[float] | np.ndarray,
    realized_returns: Sequence[float] | np.ndarray,
    meta_probability: Sequence[float] | np.ndarray,
    *,
    method: Literal["linear", "sigmoid", "discrete"] = "sigmoid",
    scale: float = 5.0,
    threshold: float = 0.5,
) -> dict[str, np.ndarray]:
    """Compute ml4t-engineer meta-labels, bet sizes, and sized overlay signals."""
    import polars as pl
    from ml4t.engineer.labeling import apply_meta_model, compute_bet_size, meta_labels

    sig = np.asarray(primary_signal, dtype=float)
    ret = np.asarray(realized_returns, dtype=float)
    prob = np.asarray(meta_probability, dtype=float)
    if (
        sig.ndim != 1
        or ret.ndim != 1
        or prob.ndim != 1
        or not (len(sig) == len(ret) == len(prob))
    ):
        raise ValueError(
            "primary_signal, realized_returns, and meta_probability must be aligned 1D arrays"
        )
    df = pl.DataFrame(
        {"primary_signal": sig, "realized_return": ret, "meta_probability": prob}
    )
    df = meta_labels(df, signal_col="primary_signal", return_col="realized_return", threshold=0.0)
    df = df.with_columns(
        compute_bet_size("meta_probability", method=method, scale=scale, threshold=threshold).alias(
            "bet_size"
        )
    )
    df = apply_meta_model(
        df,
        primary_signal_col="primary_signal",
        meta_probability_col="meta_probability",
        bet_size_method=method,
        scale=scale,
        threshold=threshold,
        output_col="sized_signal",
    )
    return {
        "meta_label": df["meta_label"].fill_null(0).to_numpy().astype(float),
        "bet_size": df["bet_size"].fill_null(0.0).to_numpy().astype(float),
        "sized_signal": df["sized_signal"].fill_null(0.0).to_numpy().astype(float),
    }


def evaluate_stage1_meta_overlay(
    parent_net_returns: Sequence[float] | np.ndarray,
    child_net_returns: Sequence[float] | np.ndarray,
    parent_annualized_turnover: float,
    child_annualized_turnover: float,
    bars_per_year: int,
    *,
    min_turnover_reduction: float = META_TURNOVER_REDUCTION_FLOOR,
    min_risk_reduction: float = META_RISK_REDUCTION_FLOOR,
    max_sharpe_loss: float = META_MAX_SHARPE_LOSS,
    parent_run_id: str = "",
    parent_data_sha256: str = "",
    child_data_sha256: str = "",
    timestamps_ns: Sequence[int] | np.ndarray | None = None,
    asset_class: str | None = None,
) -> Stage1Report:
    """Gate meta_overlay children via ``gates_v2.evaluate_stage1_meta_v2`` (CVaR_95 + 2k boot)."""
    p_arr = np.asarray(parent_net_returns, dtype=float)
    c_arr = np.asarray(child_net_returns, dtype=float)
    if (
        p_arr.ndim != 1
        or c_arr.ndim != 1
        or not (np.isfinite(p_arr).all() and np.isfinite(c_arr).all())
    ):
        raise ValueError("Parent and child return streams must be finite 1D vectors")
    if parent_data_sha256 and child_data_sha256 and parent_data_sha256 != child_data_sha256:
        raise ValueError(
            "Parent and child datasets are not aligned "
            f"({parent_data_sha256[:12]} != {child_data_sha256[:12]})"
        )
    if len(p_arr) != len(c_arr):
        raise ValueError(
            "Parent and child return streams are not temporally aligned "
            f"({len(p_arr)} != {len(c_arr)})"
        )

    p_eval, _, eval_ppy, eval_basis = resolve_evaluation_returns(
        p_arr,
        timestamps_ns=timestamps_ns,
        bars_per_year=bars_per_year,
        asset_class=asset_class,
    )
    c_eval, _, _, _ = resolve_evaluation_returns(
        c_arr,
        timestamps_ns=timestamps_ns,
        bars_per_year=bars_per_year,
        asset_class=asset_class,
    )
    v2 = evaluate_stage1_meta_v2(
        p_eval,
        c_eval,
        parent_annualized_turnover,
        child_annualized_turnover,
        periods_per_year=eval_ppy,
        min_turnover_reduction=min_turnover_reduction,
        min_risk_reduction=min_risk_reduction,
        max_sharpe_loss=max_sharpe_loss,
        parent_run_id=parent_run_id,
        parent_data_sha256=parent_data_sha256,
        child_data_sha256=child_data_sha256,
    )
    metrics: dict[str, Any] = {
        "gate_version": GATE_VERSION_V2,
        "eval_basis": eval_basis,
        **v2.metrics,
    }
    if "cvar_reduction_p_value" not in metrics:
        for alt in ("cvar_95_p_value", "cvar_95_reduction_p_value", "cvar_p_value"):
            if alt in metrics:
                metrics["cvar_reduction_p_value"] = metrics[alt]
                break
    return Stage1Report("meta_overlay", bool(v2.passed), metrics, v2.notes)


def per_bar_sharpe(returns) -> float:
    r = np.asarray(returns, dtype=float)
    return float(np.mean(r) / (np.std(r, ddof=1) + 1e-12))


def annualised_sharpe(returns, bars_per_year: int) -> float:
    return per_bar_sharpe(returns) * math.sqrt(bars_per_year)


def empirical_holding_volatility(panel_df: pl.DataFrame, expected_holding_bars: int) -> float:
    import polars as pl

    h = int(expected_holding_bars)
    if h < 1:
        raise ValueError("expected_holding_bars must be >= 1")
    cols = set(panel_df.columns)
    if panel_df.height == 0:
        return 0.0
    if "close" in cols:
        px = pl.col("close")
    elif "mid" in cols:
        px = pl.col("mid")
    elif {"bid", "ask"} <= cols:
        px = (pl.col("bid") + pl.col("ask")) / 2.0
    elif "open" in cols:
        px = pl.col("open")
    else:
        return 0.0
    sym_col = "asset" if "asset" in cols else "symbol"
    df = panel_df.select(
        pl.col("timestamp"), pl.col(sym_col), px.cast(pl.Float64).alias("_px")
    ).sort("timestamp", sym_col)
    stats_df = (
        df.with_columns(
            ret_h=pl.col("_px") / pl.col("_px").shift(h).over(sym_col) - 1.0,
            ret_1=pl.col("_px") / pl.col("_px").shift(1).over(sym_col) - 1.0,
        )
        .group_by(sym_col)
        .agg(n=pl.col("_px").count(), vol_h=pl.col("ret_h").std(), vol_1=pl.col("ret_1").std())
        .with_columns(
            vol=pl.when(pl.col("n") >= h + 2)
            .then(pl.col("vol_h"))
            .otherwise(pl.col("vol_1") * math.sqrt(h))
        )
    )
    med = stats_df.select(pl.col("vol").filter(pl.col("vol").is_finite()).median()).item()
    return float(med) if med is not None and math.isfinite(med) else 0.0


def evaluate_neighbor_stability(
    neighbor_sharpes: Sequence[float], baseline_net_sharpe: float
) -> dict[str, Any]:
    """v2 parameter neighbor stability: median retention >= 0.70, frac_positive >= 0.75, min > 0."""
    base = float(baseline_net_sharpe)
    if not neighbor_sharpes:
        return {
            "neighbor_tested": False,
            "passed": None,
            "stability": None,
            "min_sharpe": None,
            "max_sharpe": None,
            "median_sharpe": None,
            "frac_positive": None,
            "baseline_net_sharpe": base if math.isfinite(base) else None,
        }
    vals = [float(s) for s in neighbor_sharpes]
    if not math.isfinite(base) or not all(math.isfinite(v) for v in vals):
        return {
            "neighbor_tested": True,
            "passed": False,
            "stability": 0.0,
            "min_sharpe": None,
            "max_sharpe": None,
            "median_sharpe": None,
            "frac_positive": 0.0,
            "baseline_net_sharpe": base if math.isfinite(base) else None,
        }
    min_sr = min(vals)
    max_sr = max(vals)
    median_sr = float(np.median(vals))
    frac_positive = float(np.mean([v > NEIGHBOR_MAX_SR_FLOOR for v in vals]))
    positive_anchor = max_sr > NEIGHBOR_MAX_SR_FLOOR and base > NEIGHBOR_MAX_SR_FLOOR
    passed = (
        positive_anchor
        and (median_sr >= NEIGHBOR_STABILITY_RATIO * base)
        and (frac_positive >= NEIGHBOR_FRAC_POSITIVE_FLOOR)
        and (min_sr > NEIGHBOR_MAX_SR_FLOOR)
    )
    stability = float(median_sr / base) if positive_anchor else 0.0
    return {
        "neighbor_tested": True,
        "passed": bool(passed),
        "stability": stability,
        "min_sharpe": min_sr,
        "max_sharpe": max_sr,
        "median_sharpe": median_sr,
        "frac_positive": frac_positive,
        "baseline_net_sharpe": base,
    }
