"""Unit tests for v2 UTC-daily gates (PR-1 pure-math foundation)."""

from __future__ import annotations

import math

import numpy as np
import pytest

from warden.gates_v2 import (
    STAGE3_MAX_PBO,
    TRACK_A_DSR_FLOOR,
    TRACK_B_DSR_FLOOR,
    aggregate_to_utc_daily,
    compute_cost_coverage_ratio,
    compute_daily_psr,
    compute_lo_acf_mult,
    compute_min_trl_days,
    compute_top5_gp_share,
    compute_v2_dsr,
    compute_winsor_sharpe,
    evaluate_stage1_carry_v2,
    evaluate_stage1_meta_v2,
    evaluate_stage1_ml_v2,
    evaluate_stage1_rules_v2,
    evaluate_stage3_verdict_v2,
)


def _disaggregate_daily_to_bars(daily_ret: np.ndarray, bars_per_day: int) -> np.ndarray:
    """Split each daily return into ``bars_per_day`` equal compounded sub-bar returns."""
    if bars_per_day == 1:
        return daily_ret.copy()
    per_bar = np.expm1(np.log1p(daily_ret) / float(bars_per_day))
    return np.repeat(per_bar, bars_per_day)


def _make_timestamps_ns(n_days: int, bars_per_day: int) -> np.ndarray:
    """Strictly increasing UTC nanosecond timestamps spanning ``n_days`` calendar days."""
    ns_per_day = 86_400 * 1_000_000_000
    step = ns_per_day // bars_per_day
    base = 1_704_067_200 * 1_000_000_000  # 2024-01-01T00:00:00Z
    stamps = []
    for d in range(n_days):
        day_start = base + d * ns_per_day
        for b in range(bars_per_day):
            stamps.append(day_start + b * step)
    return np.asarray(stamps, dtype=np.int64)


def _psr_scalar(result: object) -> float:
    for attr in ("probability", "psr", "value"):
        if hasattr(result, attr):
            return float(getattr(result, attr))
    assert isinstance(result, (int, float, np.floating))
    return float(result)


def _clean_daily_returns(sr_ann: float, n_days: int = 504, seed: int = 1111) -> np.ndarray:
    """Deterministic clean daily return vector with exact target annualized Sharpe."""
    rng = np.random.default_rng(seed)
    z = rng.normal(0.0, 1.0, size=n_days)
    mid = n_days // 2
    for sl in (slice(0, mid), slice(mid, n_days)):
        part = z[sl]
        z[sl] = (part - np.mean(part)) / np.std(part, ddof=1)
    s_day = sr_ann / math.sqrt(252.0)
    return (s_day + z) * 0.008


# ---------------------------------------------------------------------------
# 1. Parity with installed ml4t-diagnostic 0.2.1 primitives
# ---------------------------------------------------------------------------


def test_compute_daily_psr_matches_ml4t_probabilistic_sharpe_ratio() -> None:
    from ml4t.diagnostic.evaluation.stats import (
        deflated_sharpe_ratio,
        probabilistic_sharpe_ratio,
    )
    from scipy import stats

    rng = np.random.default_rng(101)
    daily = rng.normal(0.0007, 0.01, size=504)

    res = compute_daily_psr(daily, benchmark_sharpe_ann=0.0, periods_per_year=252, max_acf_lags=0)
    s_day = float(np.mean(daily)) / float(np.std(daily, ddof=1))
    sk = float(stats.skew(daily, bias=False))
    ku = float(stats.kurtosis(daily, fisher=False, bias=False))

    expected_psr = probabilistic_sharpe_ratio(
        observed_sharpe=s_day,
        benchmark_sharpe=0.0,
        n_samples=len(daily),
        skewness=sk,
        kurtosis=ku,
        return_components=False,
    )
    expected_val = _psr_scalar(expected_psr)
    assert res["psr"] == pytest.approx(expected_val, abs=1e-9)
    assert res["psr_unadjusted"] == pytest.approx(expected_val, abs=1e-9)

    dsr_single = deflated_sharpe_ratio(daily, frequency="daily", autocorrelation=0.0)
    assert abs(res["psr"] - float(dsr_single.probability)) < 0.03


def test_compute_min_trl_days_matches_psr_confidence_crossing() -> None:
    from ml4t.diagnostic.evaluation.stats import probabilistic_sharpe_ratio

    s_day = 1.20 / math.sqrt(252.0)
    min_trl = compute_min_trl_days(
        s_day,
        benchmark_sharpe_per_day=0.0,
        confidence_level=0.90,
        skewness=0.0,
        kurtosis=3.0,
        acf_mult=1.0,
    )
    assert 250.0 < min_trl < 330.0  # ~1.15 years for SR=1.2 at 90% confidence

    p_at_trl = probabilistic_sharpe_ratio(
        observed_sharpe=s_day,
        benchmark_sharpe=0.0,
        n_samples=math.ceil(min_trl),
        skewness=0.0,
        kurtosis=3.0,
        return_components=False,
    )
    assert _psr_scalar(p_at_trl) >= 0.899

    assert math.isinf(compute_min_trl_days(0.0, benchmark_sharpe_per_day=0.0))
    assert math.isinf(compute_min_trl_days(-0.05, benchmark_sharpe_per_day=0.0))


def test_compute_v2_dsr_resists_negative_bug_poisoning() -> None:
    rng = np.random.default_rng(7)
    n_days = 504
    cand = _clean_daily_returns(1.60, n_days=n_days, seed=7)
    peers = [rng.normal(0.0, 0.01, size=n_days) for _ in range(8)]

    clean = compute_v2_dsr(cand, peers, periods_per_year=252, max_acf_lags=0)

    # Inject a catastrophic -8.17 Sharpe fee-burning bug into historical peers
    bug_peer = rng.normal(-0.0052, 0.01, size=n_days)
    poisoned = compute_v2_dsr(cand, [*peers, bug_peer], periods_per_year=252, max_acf_lags=0)

    assert poisoned["expected_max_sr_ann"] < clean["expected_max_sr_ann"] + 0.50
    assert poisoned["dsr"] > 0.50
    assert poisoned["k_eff_gate"] >= clean["k_eff_gate"]


# ---------------------------------------------------------------------------
# 2. Lo (2002) autocorrelation penalty
# ---------------------------------------------------------------------------


def test_lo_acf_penalty_inflates_se_for_positive_ar1_and_floors_negative() -> None:
    rng = np.random.default_rng(202)
    n = 600
    eps = rng.normal(0.0, 0.01, size=n)

    pos_ar = np.zeros(n)
    for i in range(1, n):
        pos_ar[i] = 0.55 * pos_ar[i - 1] + eps[i]
    pos_ar += 0.0020

    mult_pos = compute_lo_acf_mult(pos_ar, max_lags=5)
    assert mult_pos > 1.5

    psr_pos = compute_daily_psr(pos_ar, periods_per_year=252, max_acf_lags=5)
    assert psr_pos["acf_mult"] == pytest.approx(mult_pos)
    assert psr_pos["psr"] < psr_pos["psr_unadjusted"]
    assert psr_pos["min_trl_days"] > compute_min_trl_days(
        psr_pos["per_day_sharpe"],
        skewness=psr_pos["skewness"],
        kurtosis=psr_pos["kurtosis"],
        acf_mult=1.0,
    )

    neg_ar = np.zeros(n)
    for i in range(1, n):
        neg_ar[i] = -0.45 * neg_ar[i - 1] + eps[i]
    assert compute_lo_acf_mult(neg_ar, max_lags=5) >= 1.0
    assert compute_lo_acf_mult(neg_ar, max_lags=1) == pytest.approx(1.0)


# ---------------------------------------------------------------------------
# 3. Cadence invariance (1d, 4h, 1h, 1m) & market-neutral L/S detection
# ---------------------------------------------------------------------------


@pytest.mark.parametrize("bars_per_day", [1, 6, 24, 390])
def test_stage1_rules_v2_is_cadence_invariant(bars_per_day: int) -> None:
    rng = np.random.default_rng(303)
    n_days = 504
    daily_net = rng.normal(0.0012, 0.008, size=n_days)
    daily_gross = daily_net + 0.0002

    net_bars = _disaggregate_daily_to_bars(daily_net, bars_per_day)
    gross_bars = _disaggregate_daily_to_bars(daily_gross, bars_per_day)
    pos_bars = np.ones(len(net_bars), dtype=float)

    rep_bpd = evaluate_stage1_rules_v2(
        net_bars,
        gross_bars,
        positions=pos_bars,
        bars_per_day=bars_per_day,
        periods_per_year=252,
    )
    rep_ts = evaluate_stage1_rules_v2(
        net_bars,
        gross_bars,
        positions=pos_bars,
        timestamps_ns=_make_timestamps_ns(n_days, bars_per_day),
        periods_per_year=252,
    )
    ref = evaluate_stage1_rules_v2(
        daily_net, daily_gross, positions=np.ones(n_days), bars_per_day=1, periods_per_year=252
    )

    assert rep_bpd.passed is True
    assert rep_ts.passed is True
    assert rep_bpd.metrics["ann_sharpe_daily"] == pytest.approx(
        ref.metrics["ann_sharpe_daily"], rel=1e-6
    )
    assert rep_bpd.metrics["psr_daily"] == pytest.approx(ref.metrics["psr_daily"], abs=1e-6)
    assert rep_bpd.metrics["winsor_sharpe_2p5"] == pytest.approx(
        ref.metrics["winsor_sharpe_2p5"], rel=1e-6
    )
    assert rep_bpd.metrics["top5_gp_share"] == pytest.approx(
        ref.metrics["top5_gp_share"], abs=1e-6
    )
    assert rep_ts.metrics["psr_daily"] == pytest.approx(rep_bpd.metrics["psr_daily"], abs=1e-6)


def test_dollar_neutral_topk_positions_detected_as_active() -> None:
    rng = np.random.default_rng(404)
    n_days, bpd = 365, 6
    n_bars = n_days * bpd
    # Exactly dollar-neutral on every bar: pos.sum(axis=1) == 0.0 everywhere
    pos_2d = np.column_stack(
        [
            np.full(n_bars, 0.25),
            np.full(n_bars, 0.25),
            np.full(n_bars, -0.25),
            np.full(n_bars, -0.25),
        ]
    )
    assert np.allclose(pos_2d.sum(axis=1), 0.0)
    daily_net = rng.normal(0.0015, 0.008, size=n_days)
    net_bars = _disaggregate_daily_to_bars(daily_net, bpd)
    gross_bars = net_bars + 0.00003

    daily, active = aggregate_to_utc_daily(net_bars, positions=pos_2d, bars_per_day=bpd)
    assert len(daily) == n_days
    assert int(np.sum(active)) == n_days

    rep = evaluate_stage1_rules_v2(
        net_bars, gross_bars, positions=pos_2d, bars_per_day=bpd, periods_per_year=365
    )
    assert rep.passed is True
    assert rep.metrics["n_active_days"] == float(n_days)


# ---------------------------------------------------------------------------
# 4. Sparsity (TiM = 15%), Winsorization & Adversarial 3%-Spike Lottery
# ---------------------------------------------------------------------------


def test_compute_winsor_sharpe_preserves_gaussian_and_exposes_2pct_lottery() -> None:
    clean = _clean_daily_returns(1.30, n_days=504, seed=42)
    win_clean = compute_winsor_sharpe(clean, periods_per_year=252)
    assert win_clean is not None
    assert 0.90 <= win_clean <= 1.70

    # 2% giant positive spikes with negative drift on 98% of days -> winsorized SR turns negative
    rng = np.random.default_rng(43)
    n_days = 504
    spikes = np.zeros(n_days, dtype=bool)
    spikes[rng.choice(n_days, size=10, replace=False)] = True  # ~1.98% < 2.5%
    lottery_2pct = np.where(spikes, 0.08, rng.normal(-0.0012, 0.002, size=n_days))
    win_lot = compute_winsor_sharpe(lottery_2pct, periods_per_year=252)
    assert win_lot is not None
    assert win_lot < 0.0


def test_sparse_tim_15pct_alpha_passes_while_3_day_fluke_fails() -> None:
    rng = np.random.default_rng(505)
    n_days = 504
    active = np.zeros(n_days, dtype=bool)
    active[np.arange(0, n_days, 7)[:76]] = True  # ~15.1% TiM (76 active days over 2y)

    daily_net = np.zeros(n_days, dtype=float)
    daily_net[active] = rng.normal(0.0055, 0.012, size=int(np.sum(active)))
    daily_gross = daily_net.copy()
    daily_gross[active] += 0.0005

    rep = evaluate_stage1_rules_v2(
        daily_net,
        daily_gross,
        positions=active.astype(float),
        bars_per_day=1,
        periods_per_year=252,
    )
    assert rep.passed is True
    assert rep.metrics["winsor_sharpe_2p5"] is not None
    assert isinstance(rep.metrics["winsor_sharpe_2p5"], (int, float))
    assert rep.metrics["winsor_sharpe_2p5"] > 0.5
    assert isinstance(rep.metrics["top5_gp_share"], (int, float))
    assert rep.metrics["top5_gp_share"] < 0.45

    fluke_net = np.zeros(n_days, dtype=float)
    fluke_net[[10, 100, 300]] = 0.03
    fluke_pos = (fluke_net > 0).astype(float)
    rep_fluke = evaluate_stage1_rules_v2(
        fluke_net, fluke_net + 0.0001 * fluke_pos, positions=fluke_pos, bars_per_day=1
    )
    assert rep_fluke.passed is False


def test_adversarial_3pct_lottery_is_rejected_at_stage1_and_stage3() -> None:
    rng = np.random.default_rng(606)
    n_days = 504
    # 97% of active days have negative drift; 3% (15 days) have massive +11.5-sigma spikes
    sigma0 = 0.005
    n_spikes = round(0.03 * n_days)
    spike_mask = np.zeros(n_days, dtype=bool)
    spike_mask[rng.choice(n_days, size=n_spikes, replace=False)] = True
    daily_net = np.where(
        spike_mask,
        12.5 * sigma0,
        rng.normal(-0.20 * sigma0, 0.40 * sigma0, size=n_days),
    )
    daily_gross = daily_net + 0.0001

    headline_sr = float(np.mean(daily_net) / np.std(daily_net, ddof=1) * math.sqrt(252))
    assert headline_sr > 0.90

    top5_gp = compute_top5_gp_share(daily_net)
    assert top5_gp > 0.70

    rep_s1 = evaluate_stage1_rules_v2(
        daily_net, daily_gross, positions=np.ones(n_days), bars_per_day=1, periods_per_year=252
    )
    assert rep_s1.passed is False

    verdict_s3 = evaluate_stage3_verdict_v2(
        strategy_family="rules_ts",
        daily_net_returns=daily_net,
        cost_coverage_ratio=4.0,
        dsr_prob=0.95,
        sr_2x_daily=1.0,
        sr_delay1_daily=0.8,
        periods_per_year=252,
        parameter_free=True,
        stage1_passed=True,
    )
    assert verdict_s3["verdict"] == "REVISE"
    assert "outlier_sensitivity" in verdict_s3["failed_gates"]


def test_single_day_miracle_rejected_by_ex_best_day_net() -> None:
    n_days = 252
    r = np.full(n_days, -0.0002)
    r[50] = 0.12
    rep = evaluate_stage1_rules_v2(r, r + 0.00001, positions=np.ones(n_days), bars_per_day=1)
    assert rep.passed is False
    assert isinstance(rep.metrics["ex_best_day_net"], (int, float))
    assert rep.metrics["ex_best_day_net"] < 0.0


def test_cost_coverage_ratio_and_sub_cost_rejection() -> None:
    # Mimics HYP-2026-134: positive gross edge (1.68 bps) < round-trip cost (4.0 bps) -> CCR=0.42
    gross = np.full(252, 0.000168)
    net = gross - 0.000400
    assert compute_cost_coverage_ratio(gross, net) == pytest.approx(0.42, rel=1e-6)
    assert compute_cost_coverage_ratio(np.zeros(20), np.zeros(20)) == 0.0
    assert math.isinf(compute_cost_coverage_ratio(np.full(20, 0.001), np.full(20, 0.001)))

    rng = np.random.default_rng(707)
    z2 = rng.normal(0.0, 1.0, size=252)
    g2 = 0.0010 + (z2 - float(np.mean(z2))) * 0.005
    n2 = g2 - 0.0008  # CCR ~ 1.25 < 1.50
    rep = evaluate_stage1_rules_v2(n2, g2, positions=np.ones(252), bars_per_day=1)
    assert rep.passed is False
    assert isinstance(rep.metrics["cost_coverage_ratio"], (int, float))
    assert rep.metrics["cost_coverage_ratio"] < 1.50


# ---------------------------------------------------------------------------
# 5. ML, Carry/RV, and Meta-Overlay v2 Stage 1 Gates
# ---------------------------------------------------------------------------


def test_cost_coverage_ratio_funding_earner_is_not_falsely_zero() -> None:
    """A delta-neutral carry book earns more funding than it pays in costs.

    gross-net is then negative, so the friction denominator is non-positive. Coverage is
    decided by realised profitability: a profitable book covers its costs (inf), a losing
    one does not (0.0). Keying on gross returned 0.0 for the winning book and killed it.
    """
    net = np.array([0.07])    # +10% funding, -2% price, 1% fees
    gross = np.array([-0.02])  # net + fees - funding
    assert math.isinf(compute_cost_coverage_ratio(gross, net))
    # Same negative friction, but the book loses money: still refused.
    assert compute_cost_coverage_ratio(np.array([-0.02]), np.array([-0.005])) == 0.0
    # Zero-friction break-even is unchanged.
    assert compute_cost_coverage_ratio(np.zeros(4), np.zeros(4)) == 0.0


def test_stage1_ml_v2_breadth_aware_and_catches_high_turnover_cost_failure() -> None:
    rng = np.random.default_rng(808)
    # High-breadth (N=100) moderate IC (~0.012 > 0.008 floor), stable across 4 folds -> PASS
    ic_broad = rng.normal(0.012, 0.025, size=240)
    rep_broad = evaluate_stage1_ml_v2(
        ic_broad,
        median_cross_section_n=100,
        quantile_returns=[-0.003, -0.001, 0.0, 0.0015, 0.0035],
        estimated_turnover_cost_per_rebalance=0.0020,  # 0.0065 / 0.0020 = 3.25x >= 1.50x
    )
    assert rep_broad.passed is True
    assert rep_broad.metrics["min_mean_ic_required"] == pytest.approx(0.008)

    # HYP-2026-128 pattern: high IC (0.055), monotone, but est_ccr = 1.40x < 1.50x -> REJECT
    ic_high = rng.normal(0.055, 0.03, size=240)
    rep_cost_fail = evaluate_stage1_ml_v2(
        ic_high,
        median_cross_section_n=100,
        quantile_returns=[-0.004, -0.002, 0.0, 0.002, 0.0044],  # spread = 0.0084
        estimated_turnover_cost_per_rebalance=0.0060,  # 0.0084 / 0.0060 = 1.40x < 1.50x
    )
    assert rep_cost_fail.passed is False
    assert rep_cost_fail.metrics["estimated_cost_coverage"] == pytest.approx(1.40, rel=1e-6)

    # Fold sign flip fails even with positive pooled IC
    rep_flip = evaluate_stage1_ml_v2(
        ic_high,
        fold_ics=[0.09, 0.08, -0.02, -0.01],
        median_cross_section_n=100,
    )
    assert rep_flip.passed is False


def test_stage1_carry_v2_enforces_dual_adf_kpss_stationarity() -> None:
    rng = np.random.default_rng(909)
    n = 300
    spread_stat = np.zeros(n)
    for i in range(1, n):
        spread_stat[i] = 0.4 * spread_stat[i - 1] + rng.normal(0.0, 1.0)
    carry_pos = rng.normal(0.0004, 0.0002, size=n)

    rep_ok = evaluate_stage1_carry_v2(carry_pos, spread_stat)
    assert rep_ok.passed is True
    assert rep_ok.metrics["dual_stationary"] == 1.0

    # Trending spread (KPSS rejects) -> REJECT even with positive carry
    spread_trend = spread_stat + np.linspace(0.0, 15.0, n)
    rep_trend = evaluate_stage1_carry_v2(carry_pos, spread_trend)
    assert rep_trend.passed is False

    # Negative net carry (HYP-CR4H-01 pattern) -> REJECT
    rep_neg = evaluate_stage1_carry_v2(-carry_pos, spread_stat)
    assert rep_neg.passed is False


def test_stage1_meta_v2_daily_cvar95_and_sharpe_preservation() -> None:
    rng = np.random.default_rng(1010)
    parent = rng.normal(0.0005, 0.012, size=504)
    child = parent * 0.75  # cuts CVaR_95 and MaxDD ~25% while preserving Sharpe
    rep_ok = evaluate_stage1_meta_v2(parent, child, 60.0, 42.0, periods_per_year=252, n_boot=400)
    assert rep_ok.passed is True
    assert rep_ok.metrics["cvar_95_reduction"] == pytest.approx(0.25, abs=1e-6)

    child_bad = parent - 0.0010
    rep_bad = evaluate_stage1_meta_v2(
        parent, child_bad, 60.0, 10.0, periods_per_year=252, n_boot=400
    )
    assert rep_bad.passed is False


# ---------------------------------------------------------------------------
# 6. Stage 3 Two-Tier Graduation (Track A Standalone vs. Track B Sleeve)
# ---------------------------------------------------------------------------


def test_stage3_track_a_standalone_vs_track_b_orthogonal_sleeve() -> None:
    # Track A: SR=1.30, DSR=0.84 (>=0.80), SR2x=0.75, 2y -> STANDALONE_CANDIDATE
    # Neighbors have min=0.85 (<0.7*1.30) but median=1.10 (>=0.7*1.30) and min>0 -> PASS
    r_a = _clean_daily_returns(1.30, n_days=504)
    res_a = evaluate_stage3_verdict_v2(
        strategy_family="rules_ts",
        daily_net_returns=r_a,
        cost_coverage_ratio=3.2,
        dsr_prob=TRACK_A_DSR_FLOOR + 0.04,
        sr_2x_daily=0.75,
        sr_delay1_daily=0.60,
        neighbor_sharpes=[1.25, 1.15, 1.05, 0.85],
    )
    assert res_a["verdict"] == "STANDALONE_CANDIDATE"
    assert res_a["track"] == "TRACK_A_STANDALONE"
    assert res_a["failed_gates"] == []

    # Track B: SR=0.80 (<1.0), DSR=0.74 (>=0.70, <0.80), corr=0.18 (<=0.30) -> SLEEVE CANDIDATE
    r_b = _clean_daily_returns(0.80, n_days=504)
    res_b = evaluate_stage3_verdict_v2(
        strategy_family="rules_ts",
        daily_net_returns=r_b,
        cost_coverage_ratio=2.8,
        dsr_prob=TRACK_B_DSR_FLOOR + 0.04,
        sr_2x_daily=0.50,
        sr_delay1_daily=0.40,
        neighbor_sharpes=[0.78, 0.72, 0.65],
        max_abs_corr_to_book=0.18,
        book_sharpe_daily=1.20,  # 0.18 * 1.20 + 0.15 = 0.366 < 0.80 -> clears marginal hurdle
    )
    assert res_b["verdict"] == "PORTFOLIO_SLEEVE_CANDIDATE"
    assert res_b["track"] == "TRACK_B_SLEEVE"

    # High correlation (>0.30) blocks Track B graduation -> REVISE
    res_corr = evaluate_stage3_verdict_v2(
        strategy_family="rules_ts",
        daily_net_returns=r_b,
        cost_coverage_ratio=2.8,
        dsr_prob=0.74,
        sr_2x_daily=0.50,
        sr_delay1_daily=0.40,
        neighbor_sharpes=[0.78, 0.72, 0.65],
        max_abs_corr_to_book=0.45,
        book_sharpe_daily=1.20,
    )
    assert res_corr["verdict"] == "REVISE"
    assert "sleeve_correlation" in res_corr["track_b_failed"]

    # Missing correlation fails closed on Track B
    res_no_corr = evaluate_stage3_verdict_v2(
        strategy_family="rules_ts",
        daily_net_returns=r_b,
        cost_coverage_ratio=2.8,
        dsr_prob=0.74,
        sr_2x_daily=0.50,
        sr_delay1_daily=0.40,
        neighbor_sharpes=[0.78, 0.72, 0.65],
        max_abs_corr_to_book=None,
    )
    assert res_no_corr["verdict"] == "REVISE"
    assert "sleeve_correlation_missing" in res_no_corr["track_b_failed"]


def test_stage3_underpowered_6m_window_and_guardrail_failures() -> None:
    # Clean 6-month (126d) Track A strategy is capped at UNDERPOWERED_PASS
    r_6m = _clean_daily_returns(1.40, n_days=126)
    res_6m = evaluate_stage3_verdict_v2(
        strategy_family="rules_ts",
        daily_net_returns=r_6m,
        cost_coverage_ratio=3.5,
        dsr_prob=0.88,
        sr_2x_daily=0.90,
        sr_delay1_daily=0.70,
        parameter_free=True,
    )
    assert res_6m["verdict"] == "UNDERPOWERED_PASS"
    assert res_6m["window_adequate"] is False
    assert "window_underpowered" in res_6m["failed_gates"]

    # High CPCV PBO (>= 0.50) blocks ML graduation
    r_2y = _clean_daily_returns(1.50, n_days=504)
    res_pbo = evaluate_stage3_verdict_v2(
        strategy_family="cross_sectional_ml",
        daily_net_returns=r_2y,
        cost_coverage_ratio=3.5,
        dsr_prob=0.92,
        sr_2x_daily=0.90,
        sr_delay1_daily=0.70,
        parameter_free=True,
        pbo=STAGE3_MAX_PBO + 0.05,
    )
    assert res_pbo["verdict"] == "REVISE"
    assert "cpcv_pbo" in res_pbo["failed_gates"]

    # Neighbor cliff (negative min) blocks graduation even if median is high
    res_cliff = evaluate_stage3_verdict_v2(
        strategy_family="rules_ts",
        daily_net_returns=r_2y,
        cost_coverage_ratio=3.5,
        dsr_prob=0.92,
        sr_2x_daily=0.90,
        sr_delay1_daily=0.70,
        neighbor_sharpes=[1.45, 1.40, 1.35, -0.15],
    )
    assert res_cliff["verdict"] == "REVISE"
    assert "neighbor_stability" in res_cliff["failed_gates"]

    # Meta-overlay relative graduation succeeds at SR=0.98 when parent SR=1.01
    r_ov = _clean_daily_returns(0.98, n_days=504)
    res_ov = evaluate_stage3_verdict_v2(
        strategy_family="meta_overlay",
        daily_net_returns=r_ov,
        cost_coverage_ratio=3.0,
        dsr_prob=0.75,
        sr_2x_daily=0.75,
        sr_delay1_daily=0.55,
        parameter_free=True,
        parent_metrics={
            "net_sharpe_daily": 1.01,
            "sr_2x_daily": 0.65,
            "sr_delay1_daily": 0.50,
            "max_drawdown_pct": 20.0,
        },
    )
    assert res_ov["verdict"] == "OVERLAY_CANDIDATE"
    assert res_ov["track"] == "OVERLAY"

    # Non-market-eligible overrides statistical pass
    res_non_mkt = evaluate_stage3_verdict_v2(
        strategy_family="rules_ts",
        daily_net_returns=r_2y,
        cost_coverage_ratio=3.5,
        dsr_prob=0.92,
        sr_2x_daily=0.90,
        sr_delay1_daily=0.70,
        parameter_free=True,
        market_eligible=False,
    )
    assert res_non_mkt["verdict"] == "NON_PROMOTABLE"


def test_v2_dsr_expected_max_sharpe_floored_at_zero_for_small_search_debt() -> None:
    """EVT quantiles go negative between k=1.001 and k~=1.284.

    A negative benchmark would *raise* DSR for adding search debt (k=1.05 scored 0.709 vs
    0.527 at k=1.00), inverting the deflation. The benchmark is floored at zero, so DSR is
    monotone non-increasing as search debt grows.
    """
    rng = np.random.default_rng(7)
    cand = rng.normal(0.0004, 0.010, 400)
    peer = cand.copy()  # near-identical stream dedups to k_eff == 1, so k_gate == prior

    previous_dsr: float | None = None
    for k in (1.0, 1.05, 1.10, 1.20, 1.284, 1.30, 2.0, 5.0):
        rep = compute_v2_dsr(cand, [peer], periods_per_year=252, prior_max_keff=k)
        assert rep["expected_max_sr_ann"] >= 0.0
        if previous_dsr is not None:
            assert rep["dsr"] <= previous_dsr + 1e-12
        previous_dsr = rep["dsr"]
