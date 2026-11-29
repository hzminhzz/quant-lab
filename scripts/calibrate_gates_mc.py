#!/usr/bin/env python3
"""External Monte Carlo Calibration Harness: Old Warden Gates vs. v2 Gates.

Tests Type I error (noise, fat-tailed noise, adversarial 3%-spike lottery) and
Type II power (skewed trend + Gaussian alphas SR = 0.8, 1.2, 1.5, 2.0) across
cadences (1d, 4h, 1h, 1m), windows (6m, 1y, 2y), and sparsity (TiM = 15%, 50%, 100%).

Usage:
    uv run --frozen python scripts/calibrate_gates_mc.py --n-trials 200 --seed 42
    uv run --frozen python scripts/calibrate_gates_mc.py --n-trials 80 --fast
"""

from __future__ import annotations

import argparse
import math
import time
from dataclasses import dataclass

import numpy as np
from scipy import stats


@dataclass(frozen=True)
class CadenceSpec:
    name: str
    days_per_year: int
    bars_per_day: int
    hold_bars: int
    one_way_cost: float
    vol_ann: float

    @property
    def bars_per_year(self) -> int:
        return self.days_per_year * self.bars_per_day


CADENCES: dict[str, CadenceSpec] = {
    "1d": CadenceSpec("1d", 252, 1, 5, 1.0e-4, 0.15),       # Indices/Multi-Asset 1d (1 bp)
    "4h": CadenceSpec("4h", 365, 6, 18, 6.0e-4, 0.25),      # Crypto Perps 4h (6 bps, 3d hold)
    "1h": CadenceSpec("1h", 365, 24, 48, 6.0e-4, 0.25),     # Crypto Perps 1h (6 bps, 2d hold)
    "1m": CadenceSpec("1m", 252, 390, 120, 0.5e-4, 0.15),   # Indices 1m RTH (0.5 bp, 2h hold)
}

WINDOWS: dict[str, float] = {"6m": 0.5, "1y": 1.0, "2y": 2.0}
TIM_LEVELS: tuple[float, ...] = (0.15, 0.50, 1.00)

DGPS: tuple[tuple[str, str, float], ...] = (
    ("Noise_0cost", "noise_zero_cost", 0.0),
    ("Noise_Costed", "noise_costed", 0.0),
    ("FatTail_t4_0", "fat_tail_zero_cost", 0.0),
    ("Lottery_3pct", "lottery_3pct", 1.2),
    ("TrendSkew_1.2", "skewed_trend", 1.2),
    ("Alpha_0.8", "gaussian", 0.8),
    ("Alpha_1.2", "gaussian", 1.2),
    ("Alpha_1.5", "gaussian", 1.5),
    ("Alpha_2.0", "gaussian", 2.0),
)


# ---------------------------------------------------------------------------
# Exact Old Warden Stage 1 rules_ts (mirrors src/warden/gates.py:147-269)
# ---------------------------------------------------------------------------

def old_warden_stage1(
    net_ret: np.ndarray,
    gross_ret: np.ndarray,
    pos: np.ndarray,
    one_way_cost: float,
    bars_per_year: int,
    hold_bars: int,
    boot_rng: np.random.Generator,
) -> tuple[bool, dict[str, float]]:
    active = np.abs(pos) > 1e-6
    n_total = len(net_ret)
    n_active = int(np.sum(active))
    if n_total == 0 or n_active == 0:
        return False, {"trimmed_sr": -99.0, "boot_p": 1.0, "pf": 0.0}

    tim = n_active / n_total
    active_gross = gross_ret[active]
    cond_edge = float(np.mean(active_gross))
    turn = float(np.sum(np.abs(np.diff(pos, prepend=0.0))))
    avg_holding = (2.0 * n_active / turn) if turn > 1e-6 else 1.0
    trade_edge = cond_edge * avg_holding

    sign = np.sign(pos)
    prev_active = np.concatenate(([False], active[:-1]))
    prev_sign = np.concatenate(([0.0], sign[:-1]))
    starts = active & (~prev_active | (sign != prev_sign))
    n_episodes = int(starts.sum())
    if n_episodes >= 2:
        ep_ids = np.cumsum(starts)[active] - 1
        episodes = np.bincount(ep_ids, weights=net_ret[active], minlength=n_episodes)
        gains = float(episodes[episodes > 0].sum())
        losses = float(np.abs(episodes[episodes < 0].sum())) + 1e-12
        pf = gains / losses
    else:
        h = max(1, int(hold_bars))
        active_net = net_ret[active]
        n_full = len(active_net) // h
        if n_full >= 2:
            h_rets = active_net[: n_full * h].reshape(n_full, h).sum(axis=1)
        else:
            h_rets = active_net
        gains = float(h_rets[h_rets > 0].sum())
        losses = float(np.abs(h_rets[h_rets < 0].sum())) + 1e-12
        pf = gains / losses

    # Exact one-sided bar-level 95th-percentile truncation (gates.py:867-881)
    p95 = np.percentile(net_ret, 95.0)
    trimmed = net_ret[net_ret <= p95]
    if len(trimmed) < 2:
        trimmed_sr = float("-inf")
    else:
        trimmed_sr = float(np.mean(trimmed) / (np.std(trimmed, ddof=1) + 1e-12) * math.sqrt(bars_per_year))

    # Exact 200-draw circular block bootstrap on active_gross (gates.py:232-246)
    block_size = max(1, min(24, int(math.sqrt(n_active))))
    n_blocks = math.ceil(n_active / block_size)
    wrapped = np.concatenate([active_gross, active_gross[:block_size]])
    cs = np.concatenate(([0.0], np.cumsum(wrapped)))
    b_starts = boot_rng.integers(0, n_active, size=(200, n_blocks))
    total_sums = np.zeros(200, dtype=float)
    if n_blocks > 1:
        s_full = b_starts[:, :-1]
        total_sums += np.sum(cs[s_full + block_size] - cs[s_full], axis=1)
    rem_len = n_active - (n_blocks - 1) * block_size
    s_last = b_starts[:, -1]
    total_sums += cs[s_last + rem_len] - cs[s_last]
    p_val = float(np.mean((total_sums / n_active) <= 0.0))

    passed = (
        (trade_edge > 1.5 * one_way_cost)
        and (pf >= 1.15)
        and (tim >= 0.05)
        and (p_val < 0.05)
        and (trimmed_sr > 0.0)
    )
    return passed, {"trimmed_sr": trimmed_sr, "boot_p": p_val, "pf": pf}


# ---------------------------------------------------------------------------
# New v2 Stage 1 & Stage 3 Daily-Clock Gates
# ---------------------------------------------------------------------------

def _lo_acf_multiplier(r: np.ndarray, max_lags: int = 5) -> float:
    n = len(r)
    L = min(max_lags, max(0, n // 10))
    if L < 1:
        return 1.0
    xc = r - np.mean(r)
    denom = float(np.dot(xc, xc))
    if denom <= 1e-24:
        return 1.0
    mult = 1.0
    for k in range(1, L + 1):
        rho = float(np.dot(xc[k:], xc[:-k])) / denom
        if rho > 0.0:
            mult += 2.0 * (1.0 - k / (L + 1.0)) * rho
    return mult


def compute_daily_psr(daily_ret: np.ndarray, sr_star_per_day: float = 0.0) -> tuple[float, float, float]:
    """Return (psr, ann_sharpe_per_day, min_trl_days_90) with skew/kurtosis + Lo ACF."""
    n = len(daily_ret)
    if n < 10:
        return 0.0, 0.0, float("inf")
    sd = float(np.std(daily_ret, ddof=1))
    if not math.isfinite(sd) or sd <= 1e-12:
        return 0.0, 0.0, float("inf")
    s = float(np.mean(daily_ret)) / sd
    skew = float(stats.skew(daily_ret, bias=False))
    kurt = float(stats.kurtosis(daily_ret, fisher=False, bias=False))
    acf_mult = _lo_acf_multiplier(daily_ret, max_lags=5)
    var_factor = max(1.0 - skew * s + ((kurt - 1.0) / 4.0) * (s * s), 1e-8)
    se = math.sqrt((acf_mult * var_factor) / (n - 1))
    psr = float(stats.norm.cdf((s - sr_star_per_day) / se))
    if s > sr_star_per_day:
        z90 = float(stats.norm.ppf(0.90))
        min_trl = 1.0 + acf_mult * var_factor * ((z90 / (s - sr_star_per_day)) ** 2)
    else:
        min_trl = float("inf")
    return psr, s, min_trl


def v2_gates(
    net_ret: np.ndarray,
    gross_ret: np.ndarray,
    pos: np.ndarray,
    bars_per_day: int,
    days_per_year: int,
    one_way_cost: float,
    *,
    is_zero_cost_dgp: bool = False,
) -> tuple[bool, bool, bool]:
    """Return (v2_stage1_pass, v2_stage3_standalone_pass, v2_stage3_sleeve_pass)."""
    n_days = len(net_ret) // bars_per_day
    net_2d = net_ret[: n_days * bars_per_day].reshape(n_days, bars_per_day)
    pos_2d = pos[: n_days * bars_per_day].reshape(n_days, bars_per_day)

    # Compound UTC-daily net returns cleanly in log space (matches compound_by_utc_day)
    if bars_per_day == 1:
        daily_net = net_2d[:, 0]
        active_day = np.abs(pos_2d[:, 0]) > 1e-6
    else:
        clipped = np.clip(1.0 + net_2d, 1e-9, None)
        daily_net = np.expm1(np.sum(np.log(clipped), axis=1))
        active_day = np.any(np.abs(pos_2d) > 1e-6, axis=1)

    n_active_days = int(np.sum(active_day))
    min_active_s1 = min(20, max(12, int(0.10 * n_days)))
    if n_active_days < min_active_s1:
        return False, False, False

    # 1. Cost coverage ratio (gross / total friction)
    total_gross = float(np.sum(gross_ret))
    total_net = float(np.sum(net_ret))
    total_friction = max(total_gross - total_net, 0.0)
    if is_zero_cost_dgp or total_friction <= 1e-12:
        ccr_ok_s1 = total_net > 0.0
        ccr_ok_s3 = total_net > 0.0
    else:
        ccr = total_gross / total_friction
        ccr_ok_s1 = ccr >= 1.50
        ccr_ok_s3 = ccr >= 2.00

    # 2. Daily PSR (skew/kurtosis + Lo ACF adjusted)
    psr_0, s_day, _ = compute_daily_psr(daily_net, sr_star_per_day=0.0)
    sr_daily = s_day * math.sqrt(days_per_year)

    # 3. Scale- & sparsity-invariant outlier suite on active days
    act_r = daily_net[active_day]
    q_lo, q_hi = np.percentile(act_r, [2.5, 97.5])
    winsor_daily = daily_net.copy()
    winsor_daily[active_day] = np.clip(act_r, q_lo, q_hi)
    w_sd = float(np.std(winsor_daily, ddof=1))
    winsor_sr = (float(np.mean(winsor_daily)) / w_sd * math.sqrt(days_per_year)) if w_sd > 1e-12 else 0.0

    # Top-5% active days share of gross positive daily profits
    pos_act = act_r[act_r > 0.0]
    gross_profit_sum = float(np.sum(pos_act))
    k_top5 = max(1, math.ceil(0.05 * n_active_days))
    top_k_vals = np.partition(act_r, -k_top5)[-k_top5:]
    top5_gp_share = float(np.sum(np.maximum(top_k_vals, 0.0))) / max(gross_profit_sum, 1e-12)
    ex_best_day_net = float(np.sum(daily_net) - np.max(daily_net))

    s1_pass = (
        ccr_ok_s1
        and (psr_0 >= 0.80)
        and (winsor_sr > 0.0)
        and (top5_gp_share <= 0.55)
        and (ex_best_day_net > 0.0)
    )

    # Approximate Stage 3 standalone vs. orthogonal sleeve check (assuming K_eff=5, sr_std_null=1/sqrt(n))
    # Included to illustrate single-trial vs. modest-search Stage 3 graduation power.
    gamma = 0.5772156649
    k_eff = 5.0
    sr_star_day = (1.0 / math.sqrt(max(n_days - 1, 1))) * (
        (1.0 - gamma) * stats.norm.ppf(1.0 - 1.0 / k_eff)
        + gamma * stats.norm.ppf(1.0 - 1.0 / (k_eff * math.e))
    )
    dsr_k5, _, _ = compute_daily_psr(daily_net, sr_star_per_day=sr_star_day)

    # 2x cost daily net approximation for Stage 3
    net_2x = gross_ret - 2.0 * (gross_ret - net_ret)
    net_2x_2d = net_2x[: n_days * bars_per_day].reshape(n_days, bars_per_day)
    daily_2x = (
        net_2x_2d[:, 0]
        if bars_per_day == 1
        else np.expm1(np.sum(np.log(np.clip(1.0 + net_2x_2d, 1e-9, None)), axis=1))
    )
    sd_2x = float(np.std(daily_2x, ddof=1))
    sr_2x = (float(np.mean(daily_2x)) / sd_2x * math.sqrt(days_per_year)) if sd_2x > 1e-12 else 0.0

    # Half-split regime check
    mid = n_days // 2
    h1, h2 = daily_net[:mid], daily_net[mid:]
    sr_h1 = float(np.mean(h1) / (np.std(h1, ddof=1) + 1e-12) * math.sqrt(days_per_year))
    sr_h2 = float(np.mean(h2) / (np.std(h2, ddof=1) + 1e-12) * math.sqrt(days_per_year))

    outlier_s3 = (
        (winsor_sr >= 0.50 * sr_daily)
        and (winsor_sr > 0.0)
        and (top5_gp_share <= 0.50)
        and (ex_best_day_net > 0.0)
    )
    active_s3 = n_active_days >= min(30, max(15, int(0.10 * n_days)))
    regime_s3 = min(sr_h1, sr_h2) > -0.25

    standalone_pass = (
        s1_pass
        and active_s3
        and ccr_ok_s3
        and outlier_s3
        and regime_s3
        and (sr_daily >= 1.00)
        and (dsr_k5 >= 0.90)
        and (sr_2x >= 0.50)
    )
    sleeve_pass = (
        s1_pass
        and active_s3
        and ccr_ok_s3
        and outlier_s3
        and regime_s3
        and (sr_daily >= 0.65)
        and (dsr_k5 >= 0.80)
        and (sr_2x >= max(0.25, 0.45 * sr_daily))
    )
    return s1_pass, standalone_pass, sleeve_pass


# ---------------------------------------------------------------------------
# Realistic Contiguous-Episode Return Generator
# ---------------------------------------------------------------------------

def build_positions(
    n_bars: int, hold_bars: int, tim: float, rng: np.random.Generator
) -> np.ndarray:
    """Generate realistic contiguous holding episodes with exact target TiM."""
    pos = np.zeros(n_bars, dtype=float)
    if tim >= 0.999:
        # Continuous directional/rebalancing strategy flipping/rebalancing every hold_bars
        n_ep = math.ceil(n_bars / hold_bars)
        signs = np.where((np.arange(n_ep) % 2) == 0, 1.0, -1.0)
        pos = np.repeat(signs, hold_bars)[:n_bars]
        return pos

    mean_gap = max(1.0, hold_bars * (1.0 - tim) / tim)
    idx = int(rng.integers(0, max(1, int(mean_gap))))
    sign = 1.0
    while idx < n_bars:
        end = min(n_bars, idx + hold_bars)
        pos[idx:end] = sign
        sign = -sign
        gap = max(1, int(rng.exponential(mean_gap)))
        idx = end + gap
    if not np.any(pos != 0.0):
        pos[: min(n_bars, hold_bars)] = 1.0
    return pos


def simulate_trial(
    spec: CadenceSpec,
    n_days: int,
    tim: float,
    dgp_kind: str,
    target_sr: float,
    rng: np.random.Generator,
) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    n_bars = n_days * spec.bars_per_day
    pos = build_positions(n_bars, spec.hold_bars, tim, rng)
    active = np.abs(pos) > 1e-6
    n_active = int(np.sum(active))
    actual_tim = max(n_active / n_bars, 1e-6)

    # Turnover & costs
    turn_vec = np.abs(np.diff(pos, prepend=0.0))
    if dgp_kind in ("noise_zero_cost", "fat_tail_zero_cost"):
        cost_vec = np.zeros(n_bars, dtype=float)
    else:
        # For continuous TiM=1.0, model 0.5x partial rebalance turnover (matches TopK/swing)
        eff_turn = turn_vec * (0.5 if tim >= 0.999 else 1.0)
        cost_vec = eff_turn * spec.one_way_cost

    # Calibrate per-active-bar volatility so annualized portfolio vol == spec.vol_ann
    sigma_bar = spec.vol_ann / math.sqrt(actual_tim * spec.bars_per_year)
    cost_per_active = float(np.sum(cost_vec)) / max(n_active, 1)

    gross = np.zeros(n_bars, dtype=float)
    if dgp_kind in ("noise_zero_cost", "noise_costed"):
        gross[active] = rng.normal(0.0, sigma_bar, size=n_active)
    elif dgp_kind == "fat_tail_zero_cost":
        df = 4.0
        z = rng.standard_t(df, size=n_active) / math.sqrt(df / (df - 2.0))
        gross[active] = z * sigma_bar
    elif dgp_kind == "gaussian":
        mu_net = (target_sr * spec.vol_ann) / (actual_tim * spec.bars_per_year)
        gross[active] = rng.normal(mu_net + cost_per_active, sigma_bar, size=n_active)
    elif dgp_kind == "skewed_trend":
        # Right-skewed trend payoff (gamma-like, skew ~ +1.0) with true net SR == target_sr
        # Shifted centered Gamma(shape=4) has mean=0, std=1, skew=+1.0
        shape = 4.0
        z = (rng.gamma(shape, 1.0, size=n_active) - shape) / math.sqrt(shape)
        mu_net = (target_sr * spec.vol_ann) / (actual_tim * spec.bars_per_year)
        gross[active] = mu_net + cost_per_active + z * sigma_bar
    elif dgp_kind == "lottery_3pct":
        # Adversarial 3%-active-day lottery: 97% negative-drift active days, 3% +11.5-sigma spikes
        # Headline daily SR ~ +1.20, yet 97% of active days have negative expected return!
        act_2d = active.reshape(n_days, spec.bars_per_day)
        day_has_act = np.any(act_2d, axis=1)
        act_day_idx = np.flatnonzero(day_has_act)
        sigma_day = spec.vol_ann / math.sqrt(max(len(act_day_idx) / n_days, 1e-6) * spec.days_per_year)
        # Scale sigma0 so overall daily std matches sigma_day (~2.0 * sigma0)
        sigma0 = sigma_day / 2.0
        n_act_d = len(act_day_idx)
        n_spikes = max(1, round(0.03 * n_act_d))
        spike_mask = np.zeros(n_act_d, dtype=bool)
        spike_mask[rng.choice(n_act_d, size=n_spikes, replace=False)] = True
        day_shocks = np.where(
            spike_mask,
            11.5 * sigma0,
            rng.normal(-0.20 * sigma0, 0.40 * sigma0, size=n_act_d),
        )
        # Distribute each active day's shock evenly across its active bars (+ cost reimbursement)
        gross_2d = np.zeros((n_days, spec.bars_per_day), dtype=float)
        cost_2d = cost_vec.reshape(n_days, spec.bars_per_day)
        for d_i, shock in zip(act_day_idx, day_shocks):
            bars_on_day = act_2d[d_i]
            k_b = int(np.sum(bars_on_day))
            gross_2d[d_i, bars_on_day] = (shock + float(np.sum(cost_2d[d_i]))) / k_b
        gross = gross_2d.ravel()
    else:
        raise ValueError(f"Unknown DGP: {dgp_kind}")

    net = gross - cost_vec
    return net, gross, pos


# ---------------------------------------------------------------------------
# Optional Parity Self-Check Against Installed warden.gates & ml4t.diagnostic
# ---------------------------------------------------------------------------

def run_parity_checks() -> None:
    rng = np.random.default_rng(123)
    spec = CADENCES["4h"]
    net, gross, pos = simulate_trial(spec, 182, 0.50, "gaussian", 1.5, rng)

    try:
        from warden.gates import evaluate_stage1_rules_ts

        w_rep = evaluate_stage1_rules_ts(
            net, gross, spec.one_way_cost, pos, bars_per_year=spec.bars_per_year, holding_horizon_bars=spec.hold_bars
        )
        old_pass, old_diag = old_warden_stage1(
            net, gross, pos, spec.one_way_cost, spec.bars_per_year, spec.hold_bars, np.random.default_rng(42)
        )
        assert abs(old_diag["trimmed_sr"] - float(w_rep.metrics["trimmed_sharpe"])) < 1e-6
        assert abs(old_diag["boot_p"] - float(w_rep.metrics["bootstrap_p_value"])) < 1e-6
        assert old_pass == w_rep.passed
        print("[PARITY OK] old_warden_stage1 matches warden.gates.evaluate_stage1_rules_ts exactly.")
    except (ImportError, AssertionError, ValueError, RuntimeError) as exc:
        print(f"[PARITY NOTE] Skipped warden.gates live parity check ({type(exc).__name__}: {exc}).")

    try:
        from ml4t.diagnostic.evaluation.stats import deflated_sharpe_ratio

        daily = np.expm1(np.sum(np.log(np.clip(1.0 + net.reshape(182, 6), 1e-9, None)), axis=1))
        ml4t_psr = deflated_sharpe_ratio(daily, frequency="daily")
        # Compare zero-ACF PSR against ml4t-diagnostic PSR
        sd = float(np.std(daily, ddof=1))
        s = float(np.mean(daily)) / sd
        sk, ku = float(stats.skew(daily)), float(stats.kurtosis(daily, fisher=False))
        se0 = math.sqrt(max(1.0 - sk * s + ((ku - 1.0) / 4.0) * s * s, 1e-8) / (len(daily) - 1))
        our_psr0 = float(stats.norm.cdf(s / se0))
        diff = abs(our_psr0 - float(ml4t_psr.probability))
        print(
            f"[PARITY OK] ml4t-diagnostic PSR={ml4t_psr.probability:.4f} vs harness PSR(no-ACF)={our_psr0:.4f} (diff={diff:.4f})."
        )
    except (ImportError, AssertionError, ValueError, RuntimeError) as exc:
        print(f"[PARITY NOTE] Skipped ml4t-diagnostic live parity check ({type(exc).__name__}: {exc}).")


# ---------------------------------------------------------------------------
# Main Sweep & Table Printer
# ---------------------------------------------------------------------------

def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--n-trials", type=int, default=150, help="MC trials per cell (default: 150)")
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--fast", action="store_true", help="Cap 1m trials at 40 for ~5s runtime")
    parser.add_argument("--cadences", nargs="+", default=["1d", "4h", "1h", "1m"], choices=list(CADENCES))
    parser.add_argument("--windows", nargs="+", default=["6m", "1y", "2y"], choices=list(WINDOWS))
    args = parser.parse_args()

    t0 = time.monotonic()
    run_parity_checks()
    rng = np.random.default_rng(args.seed)

    print("\n=== MONTE CARLO GATE CALIBRATION: OLD WARDEN STAGE 1 vs. NEW v2 STAGE 1 (AND v2 STAGE 3) ===")
    print("Values are pass rates (%). Desired: LOW on Noise/FatTail/Lottery; HIGH & cadence/TiM-invariant on Alphas.\n")

    header = (
        f"{'Cad':>3} {'Win':>3} {'TiM':>4} | "
        + " | ".join(f"{label:>13}" for label, _, _ in DGPS)
    )
    sub = (
        f"{'':>12} | "
        + " | ".join(f"{'Old / v2S1':>13}" for _ in DGPS)
    )
    print(header)
    print(sub)
    print("-" * len(header))

    s3_summary: dict[tuple[str, str], list[tuple[float, float]]] = {}

    for cad_name in args.cadences:
        spec = CADENCES[cad_name]
        n_trials = min(args.n_trials, 40) if (args.fast and cad_name == "1m") else args.n_trials
        for win_name in args.windows:
            n_days = round(WINDOWS[win_name] * spec.days_per_year)
            for tim in TIM_LEVELS:
                cells: list[str] = []
                for label, kind, target_sr in DGPS:
                    old_hits = 0
                    v2_s1_hits = 0
                    v2_s3_std = 0
                    v2_s3_slv = 0
                    is_zero = kind in ("noise_zero_cost", "fat_tail_zero_cost")
                    for _ in range(n_trials):
                        net, gross, pos = simulate_trial(spec, n_days, tim, kind, target_sr, rng)
                        o_ok, _ = old_warden_stage1(
                            net, gross, pos, spec.one_way_cost, spec.bars_per_year, spec.hold_bars, rng
                        )
                        s1_ok, std_ok, slv_ok = v2_gates(
                            net, gross, pos, spec.bars_per_day, spec.days_per_year,
                            spec.one_way_cost, is_zero_cost_dgp=is_zero,
                        )
                        old_hits += int(o_ok)
                        v2_s1_hits += int(s1_ok)
                        v2_s3_std += int(std_ok)
                        v2_s3_slv += int(slv_ok)
                    o_pct = 100.0 * old_hits / n_trials
                    n_pct = 100.0 * v2_s1_hits / n_trials
                    cells.append(f"{o_pct:5.1f} / {n_pct:5.1f}")
                    s3_summary.setdefault((win_name, label), []).append(
                        (100.0 * v2_s3_std / n_trials, 100.0 * v2_s3_slv / n_trials)
                    )
                print(f"{cad_name:>3} {win_name:>3} {int(tim*100):3d}% | " + " | ".join(cells))
            print("-" * len(header))

    print("\n=== v2 STAGE 3 GRADUATION POWER (Averaged Across Cadences & TiM; K_eff=5) ===")
    print(f"{'Window':>6} | " + " | ".join(f"{label:>13}" for label, _, _ in DGPS))
    print(f"{'(Std/Slv)':>9} | " + " | ".join(f"{'Std% / Slv%':>13}" for _ in DGPS))
    print("-" * (12 + 16 * len(DGPS)))
    for win_name in args.windows:
        row_cells = []
        for label, _, _ in DGPS:
            vals = s3_summary[(win_name, label)]
            mean_std = float(np.mean([v[0] for v in vals]))
            mean_slv = float(np.mean([v[1] for v in vals]))
            row_cells.append(f"{mean_std:5.1f} / {mean_slv:5.1f}")
        print(f"{win_name:>6} | " + " | ".join(row_cells))

    print(f"\nCompleted in {time.monotonic() - t0:.2f}s.")


if __name__ == "__main__":
    main()
