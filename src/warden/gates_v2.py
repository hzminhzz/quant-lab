"""v2 cadence- and sparsity-invariant statistical gates on UTC-daily net returns.

PR-1 pure-math foundation: zero runner/registry mutations. All portfolio inference runs on
UTC-daily compounded net returns so 1m, 5m, 1h, 4h, and 1d strategies are evaluated on one
invariant clock using native ``ml4t-diagnostic`` primitives.
"""

from __future__ import annotations

import inspect
import math
import warnings
from collections.abc import Mapping, Sequence
from typing import Any

import numpy as np
from scipy import stats

from warden.contracts import PROMOTED, PROXY_HOLDOUT_PASS, REJECTED_ON_HOLDOUT, Stage1Report

GATE_VERSION_V2 = "gates_v2"

# Stage 1 thresholds (calibrated via scripts/calibrate_gates_mc.py)
STAGE1_PSR_FLOOR = 0.80
STAGE1_CCR_FLOOR = 1.50
STAGE1_TOP5_GP_CAP = 0.55
STAGE1_ML_IC_T_FLOOR = 2.0
STAGE1_ML_MIN_IC_ABSOLUTE = 0.008
STAGE1_ML_IC_BREADTH_NUMERATOR = 0.04
STAGE1_ML_FOLD_FRAC = 0.75
STAGE1_ML_IC_IR_FLOOR = 0.30
STAGE1_ML_MONO_RHO = 0.60
STAGE1_CARRY_ALPHA = 0.05
STAGE1_CARRY_T_FLOOR = 1.0
STAGE1_CARRY_MAX_EXCURSION_Z = 5.0
META_TURNOVER_REDUCTION_FLOOR = 0.20
META_RISK_REDUCTION_FLOOR = 0.10
META_MAX_SHARPE_LOSS = 0.05

# Stage 3 Two-Tier Graduation thresholds (Track A Standalone vs. Track B Orthogonal Sleeve)
# Monte Carlo calibrated on 2y windows at K_eff=5:
# - Track A (DSR >= 0.80, SR >= 1.0): Alpha_1.5 ~53% power, Costed Noise ~1.1% FPR
# - Track B (DSR >= 0.70, SR >= 0.65): Alpha_1.5 ~65% power, Costed Noise ~2.4% FPR
MIN_STAGE3_YEARS = 1.5
STANDALONE_MIN_SR: dict[str, float] = {
    "cross_sectional_ml": 1.20,
    "rules_ts": 1.00,
    "carry_rv": 1.00,
    "meta_overlay": 1.00,
}
TRACK_A_DSR_FLOOR = 0.80
TRACK_A_SR2_FLOOR = 0.50
SLEEVE_MIN_SR = 0.65
TRACK_B_DSR_FLOOR = 0.70
SLEEVE_SR2_FLOOR = 0.25
SLEEVE_SR2_RATIO = 0.45
SLEEVE_MAX_ABS_CORR = 0.30
SLEEVE_MARGINAL_BUFFER = 0.15
STAGE3_CCR_FLOOR = 2.00
STAGE3_TOP5_GP_CAP = 0.50
STAGE3_WINSOR_RETENTION = 0.50
STAGE3_MAX_DD_PCT = 25.0
STAGE3_HALF_SPLIT_FLOOR = -0.25
STAGE3_NEIGHBOR_MEDIAN_RATIO = 0.70
STAGE3_NEIGHBOR_POS_FRAC = 0.75
STAGE3_MIN_ACTIVE_DAYS = 30
STAGE3_MAX_PBO = 0.50
SR_CLIP_BOUNDS_ANN = (-3.0, 4.0)
EULER_GAMMA = 0.5772156649015329

# Holdout & Track B Frozen Multi-Sleeve Portfolio Batch Qualification thresholds (PR-4)
HOLDOUT_MAX_DD_CAP = 20.0
PORTFOLIO_MIN_SLEEVES = 3
PORTFOLIO_MAX_ABS_CORR = SLEEVE_MAX_ABS_CORR
PORTFOLIO_MIN_POSITIVE_SLEEVE_FRAC = 0.75
PORTFOLIO_MIN_OVERLAP_DAYS = 20
PORTFOLIO_MAX_RISK_CONTRIBUTION = 0.55
PORTFOLIO_MIN_EFFECTIVE_N_RISK = 2.0


def _extract_numeric(obj: Any, attr_names: tuple[str, ...]) -> float | None:
    """Safely extract a finite scalar float from a float, dict, tuple, or result object."""
    if isinstance(obj, (int, float, np.number)) and not isinstance(obj, bool):
        val = float(obj)
        return val if math.isfinite(val) else None
    if isinstance(obj, dict):
        for name in attr_names:
            if name in obj:
                res = _extract_numeric(obj[name], attr_names)
                if res is not None:
                    return res
        return None
    if isinstance(obj, tuple) and obj:
        return _extract_numeric(obj[0], attr_names)
    for name in attr_names:
        if hasattr(obj, name):
            res = _extract_numeric(getattr(obj, name), attr_names)
            if res is not None:
                return res
    return None


def _extract_stationarity_test(result: Any, name: str) -> Any:
    """Locate an individual stationarity test result across ml4t-diagnostic return shapes."""
    direct = getattr(result, f"{name}_result", None)
    if direct is not None:
        return direct
    alt = getattr(result, name, None)
    if alt is not None:
        return alt
    mapping = getattr(result, "results", None)
    if isinstance(mapping, dict):
        return mapping.get(name)
    return None


def _bar_active_mask(
    n_bars: int,
    returns: np.ndarray,
    positions: Sequence[float] | np.ndarray | None,
) -> np.ndarray:
    """Bar-level gross activity mask (works for both directional and market-neutral L/S)."""
    if positions is None:
        return np.abs(returns) > 1e-10
    pos = np.asarray(positions, dtype=float)
    if pos.shape[0] != n_bars:
        raise ValueError(f"positions length {pos.shape[0]} != returns length {n_bars}")
    if pos.ndim == 2:
        return np.any(np.abs(pos) > 1e-6, axis=1)
    if pos.ndim == 1:
        return np.abs(pos) > 1e-6
    raise ValueError(f"positions must be 1D or 2D, got ndim={pos.ndim}")


def aggregate_to_utc_daily(
    returns: Sequence[float] | np.ndarray,
    *,
    timestamps_ns: Sequence[int] | np.ndarray | None = None,
    positions: Sequence[float] | np.ndarray | None = None,
    bars_per_day: int | None = None,
) -> tuple[np.ndarray, np.ndarray]:
    """Compound bar returns onto UTC calendar days and compute active-day mask.

    Uses ``warden_evidence.selection_alignment.compound_by_utc_day`` when ``timestamps_ns``
    is supplied; otherwise folds fixed ``bars_per_day`` chunks (or treats input as daily
    when both are omitted).
    """
    ret = np.asarray(returns, dtype=float)
    if ret.ndim != 1:
        raise ValueError("returns must be a 1D vector")
    if len(ret) == 0:
        return np.empty(0, dtype=float), np.empty(0, dtype=bool)
    if not np.isfinite(ret).all():
        raise ValueError("returns must contain only finite values")

    bar_active = _bar_active_mask(len(ret), ret, positions)

    if timestamps_ns is not None:
        from warden_evidence.selection_alignment import compound_by_utc_day, utc_days

        stamps = np.asarray(timestamps_ns, dtype=np.int64)
        if stamps.ndim != 1 or len(stamps) != len(ret):
            raise ValueError("timestamps_ns must be 1D with the same length as returns")
        _, daily = compound_by_utc_day(stamps, ret)
        _, inv = np.unique(utc_days(stamps), return_inverse=True)
        active_counts = np.bincount(inv, weights=bar_active.astype(float), minlength=len(daily))
        return daily, active_counts > 0.0

    bpd = 1 if bars_per_day is None else int(bars_per_day)
    if bpd < 1:
        raise ValueError(f"bars_per_day must be >= 1, got {bpd}")
    if bpd == 1:
        return ret.copy(), bar_active

    n_days = len(ret) // bpd
    if n_days == 0:
        return np.empty(0, dtype=float), np.empty(0, dtype=bool)
    usable = n_days * bpd
    gross_factor = 1.0 + ret[:usable]
    if np.any(gross_factor <= 0.0):
        raise ValueError("a return of -100% or worse cannot be compounded")
    daily = np.expm1(np.sum(np.log(gross_factor).reshape(n_days, bpd), axis=1))
    active_days = np.any(bar_active[:usable].reshape(n_days, bpd), axis=1)
    return daily, active_days


def compute_lo_acf_mult(returns: Sequence[float] | np.ndarray, max_lags: int = 5) -> float:
    """Lo (2002) positive-only Bartlett autocorrelation multiplier for Sharpe variance.

    Positive serial correlation inflates variance (``mult > 1.0``). Negative autocorrelations
    are floored at zero so mean-reverting noise can never artificially shrink standard errors.
    """
    r = np.asarray(returns, dtype=float)
    r = r[np.isfinite(r)]
    n = len(r)
    lags = min(max(0, int(max_lags)), n // 10)
    if lags < 1:
        return 1.0
    xc = r - float(np.mean(r))
    denom = float(np.dot(xc, xc))
    if denom <= 1e-24:
        return 1.0
    mult = 1.0
    for k in range(1, lags + 1):
        rho = float(np.dot(xc[k:], xc[:-k])) / denom
        if rho > 0.0:
            mult += 2.0 * (1.0 - k / (lags + 1.0)) * rho
    return float(mult)


def compute_min_trl_days(
    observed_sharpe_per_day: float,
    *,
    benchmark_sharpe_per_day: float = 0.0,
    confidence_level: float = 0.90,
    skewness: float = 0.0,
    kurtosis: float = 3.0,
    acf_mult: float = 1.0,
) -> float:
    """Minimum Track Record Length in days via native ``ml4t-diagnostic`` + Lo ACF scaling."""
    s = float(observed_sharpe_per_day)
    s_star = float(benchmark_sharpe_per_day)
    conf = float(confidence_level)
    if not (0.0 < conf < 1.0):
        raise ValueError(f"confidence_level must lie in (0, 1), got {conf}")
    if not (math.isfinite(s) and math.isfinite(s_star)) or s <= s_star:
        return math.inf

    sk = float(skewness) if math.isfinite(skewness) else 0.0
    ku = float(kurtosis) if math.isfinite(kurtosis) else 3.0
    acf = max(1.0, float(acf_mult)) if math.isfinite(acf_mult) else 1.0
    var_factor = max(1.0 - sk * s + ((ku - 1.0) / 4.0) * (s * s), 1e-8)
    z_alpha = float(stats.norm.ppf(conf))
    closed_form_iid = 1.0 + var_factor * ((z_alpha / (s - s_star)) ** 2)

    base_trl: float | None = None
    try:
        from ml4t.diagnostic.evaluation.stats import compute_min_trl

        params = inspect.signature(compute_min_trl).parameters
        kwargs: dict[str, Any] = {}
        if "observed_sharpe" in params:
            kwargs["observed_sharpe"] = s
        elif "sharpe" in params:
            kwargs["sharpe"] = s
        if "benchmark_sharpe" in params:
            kwargs["benchmark_sharpe"] = s_star
        elif "target_sharpe" in params:
            kwargs["target_sharpe"] = s_star
        if "confidence_level" in params:
            kwargs["confidence_level"] = conf
        elif "alpha" in params:
            kwargs["alpha"] = 1.0 - conf
        if "skewness" in params:
            kwargs["skewness"] = sk
        if "kurtosis" in params:
            kwargs["kurtosis"] = ku
        elif "excess_kurtosis" in params:
            kwargs["excess_kurtosis"] = ku - 3.0
        if "periods_per_year" in params:
            kwargs["periods_per_year"] = 1
        if kwargs and ("observed_sharpe" in kwargs or "sharpe" in kwargs):
            raw = compute_min_trl(**kwargs)
            val = _extract_numeric(
                raw, ("min_trl", "min_track_record_length", "n_samples", "days")
            )
            # Guard against unit mismatch (years vs. per-period observations)
            if (
                val is not None
                and val >= 1.0
                and 0.5 * closed_form_iid <= val <= 2.0 * closed_form_iid
            ):
                base_trl = val
    except (ImportError, TypeError, ValueError):
        base_trl = None

    iid_trl = closed_form_iid if base_trl is None else base_trl
    return float(1.0 + acf * max(iid_trl - 1.0, 0.0))


def compute_daily_psr(
    daily_returns: Sequence[float] | np.ndarray,
    *,
    benchmark_sharpe_ann: float = 0.0,
    periods_per_year: int = 252,
    max_acf_lags: int = 5,
    min_trl_confidence: float = 0.90,
) -> dict[str, float]:
    """Compute non-normal, Lo-ACF-adjusted Probabilistic Sharpe Ratio on UTC-daily returns."""
    from ml4t.diagnostic.evaluation.stats import probabilistic_sharpe_ratio

    r = np.asarray(daily_returns, dtype=float)
    r = r[np.isfinite(r)]
    n = len(r)
    bpy = int(periods_per_year)
    if bpy < 1:
        raise ValueError(f"periods_per_year must be >= 1, got {bpy}")
    empty = {
        "n_days": float(n),
        "per_day_sharpe": 0.0,
        "ann_sharpe": 0.0,
        "skewness": 0.0,
        "kurtosis": 3.0,
        "acf_mult": 1.0,
        "se_per_day": math.inf,
        "psr_unadjusted": 0.0,
        "psr": 0.0,
        "min_trl_days": math.inf,
        "min_trl_years": math.inf,
    }
    if n < 10:
        return empty
    sd = float(np.std(r, ddof=1))
    if not math.isfinite(sd) or sd <= 1e-12:
        return empty

    s_day = float(np.mean(r)) / sd
    s_star_day = float(benchmark_sharpe_ann) / math.sqrt(bpy)
    skew = float(stats.skew(r, bias=False))
    kurt = float(stats.kurtosis(r, fisher=False, bias=False))
    if not math.isfinite(skew):
        skew = 0.0
    if not math.isfinite(kurt):
        kurt = 3.0

    acf_mult = compute_lo_acf_mult(r, max_lags=max_acf_lags) if max_acf_lags > 0 else 1.0
    var_factor = max(1.0 - skew * s_day + ((kurt - 1.0) / 4.0) * (s_day * s_day), 1e-8)
    se_acf = math.sqrt((acf_mult * var_factor) / (n - 1))

    raw_psr_obj = probabilistic_sharpe_ratio(
        observed_sharpe=s_day,
        benchmark_sharpe=s_star_day,
        n_samples=n,
        skewness=skew,
        kurtosis=kurt,
        return_components=False,
    )
    psr_unadj = _extract_numeric(raw_psr_obj, ("probability", "psr", "value"))
    if psr_unadj is None:
        se_iid = math.sqrt(var_factor / (n - 1))
        psr_unadj = float(stats.norm.cdf((s_day - s_star_day) / se_iid))

    if acf_mult <= 1.0 + 1e-12:
        psr = psr_unadj
    elif 1e-12 < psr_unadj < 1.0 - 1e-12:
        z_raw = float(stats.norm.ppf(psr_unadj))
        psr = float(stats.norm.cdf(z_raw / math.sqrt(acf_mult)))
    else:
        psr = float(stats.norm.cdf((s_day - s_star_day) / se_acf))

    min_trl_days = compute_min_trl_days(
        s_day,
        benchmark_sharpe_per_day=s_star_day,
        confidence_level=min_trl_confidence,
        skewness=skew,
        kurtosis=kurt,
        acf_mult=acf_mult,
    )
    return {
        "n_days": float(n),
        "per_day_sharpe": s_day,
        "ann_sharpe": s_day * math.sqrt(bpy),
        "skewness": skew,
        "kurtosis": kurt,
        "acf_mult": acf_mult,
        "se_per_day": se_acf,
        "psr_unadjusted": psr_unadj,
        "psr": psr,
        "min_trl_days": min_trl_days,
        "min_trl_years": (min_trl_days / bpy) if math.isfinite(min_trl_days) else math.inf,
    }


def compute_winsor_sharpe(
    daily_returns: Sequence[float] | np.ndarray,
    *,
    active_mask: Sequence[bool] | np.ndarray | None = None,
    periods_per_year: int = 252,
    lower_pct: float = 2.5,
    upper_pct: float = 97.5,
) -> float | None:
    """Two-sided symmetric winsorized daily Sharpe computed over active days.

    Clipping active-day tails symmetrically preserves zero asymptotic bias on Gaussian and
    fat-tailed distributions at every cadence and sparsity level while exposing lottery tails.
    """
    r = np.asarray(daily_returns, dtype=float)
    if r.ndim != 1 or len(r) < 2 or periods_per_year < 1 or not np.isfinite(r).all():
        return None
    if not (0.0 < lower_pct < upper_pct < 100.0):
        raise ValueError("percentiles must satisfy 0 < lower_pct < upper_pct < 100")

    mask = np.abs(r) > 1e-10 if active_mask is None else np.asarray(active_mask, dtype=bool)
    if mask.shape != r.shape:
        raise ValueError("active_mask must have the same shape as daily_returns")
    if int(np.sum(mask)) < 2:
        return None

    act = r[mask]
    q_lo, q_hi = np.percentile(act, [lower_pct, upper_pct])
    winsor = r.copy()
    winsor[mask] = np.clip(act, q_lo, q_hi)
    sd = float(np.std(winsor, ddof=1))
    if not math.isfinite(sd) or sd <= 1e-12:
        return None
    sr = float(np.mean(winsor)) / sd * math.sqrt(int(periods_per_year))
    return sr if math.isfinite(sr) else None


def compute_top5_gp_share(
    daily_returns: Sequence[float] | np.ndarray,
    *,
    active_mask: Sequence[bool] | np.ndarray | None = None,
    top_fraction: float = 0.05,
) -> float:
    """Share of gross positive active-day profit contributed by the top 5% of active days.

    Scale-, cadence-, and Sharpe-invariant: ~0.26 for Gaussian, ~0.38 for exponential trend,
    and 0.75-0.95 for 1-5% lottery spikes. Returns 1.0 (fail-closed) when gross profit <= 0.
    """
    r = np.asarray(daily_returns, dtype=float)
    if r.ndim != 1 or len(r) == 0 or not np.isfinite(r).all():
        return 1.0
    if not (0.0 < top_fraction <= 1.0):
        raise ValueError("top_fraction must lie in (0, 1]")
    mask = np.abs(r) > 1e-10 if active_mask is None else np.asarray(active_mask, dtype=bool)
    if mask.shape != r.shape or not np.any(mask):
        return 1.0
    act = r[mask]
    gross_profit = float(np.sum(act[act > 0.0]))
    if gross_profit <= 1e-12:
        return 1.0
    k = max(1, math.ceil(float(top_fraction) * len(act)))
    top_vals = np.partition(act, -k)[-k:]
    return float(np.sum(np.maximum(top_vals, 0.0)) / gross_profit)


def compute_cost_coverage_ratio(
    gross_returns: Sequence[float] | np.ndarray,
    net_returns: Sequence[float] | np.ndarray,
) -> float:
    """Ratio of cumulative gross return to total friction (fees + slippage + impact + funding).

    When friction is non-positive (a carry strategy that earns more funding than it pays in
    costs), the ratio is undefined. Coverage is then decided by whether the strategy is
    still profitable: net > 0 means friction was covered (``inf``), otherwise it was not.
    Testing gross here would fail a profitable funding-earner whose price leg is negative.
    """
    g = np.asarray(gross_returns, dtype=float)
    n = np.asarray(net_returns, dtype=float)
    if g.ndim != 1 or n.ndim != 1 or len(g) != len(n) or len(g) == 0:
        raise ValueError("gross_returns and net_returns must be aligned non-empty 1D vectors")
    if not (np.isfinite(g).all() and np.isfinite(n).all()):
        raise ValueError("gross_returns and net_returns must be finite")
    total_gross = float(np.sum(g))
    total_net = float(np.sum(n))
    total_friction = float(np.sum(g - n))
    if total_friction <= 1e-12:
        return math.inf if total_net > 1e-12 else 0.0
    return total_gross / total_friction


def compute_v2_dsr(
    candidate_daily_returns: Sequence[float] | np.ndarray,
    historical_daily_streams: Sequence[Sequence[float] | np.ndarray] = (),
    *,
    periods_per_year: int = 252,
    prior_max_keff: float = 1.0,
    unvectorized_attempts: int = 0,
    tier1_k_eff: float = 0.0,
    max_acf_lags: int = 5,
    unvectorized_penalty: float = 0.50,
    corr_duplicate: float = 0.9995,
) -> dict[str, float]:
    """Deflated Sharpe Ratio on UTC-daily returns with robust clipped MAD ``sr_std``.

    Ratchets ONLY ``prior_max_keff`` (never ``max_noise``) and clips extreme negative trials
    before computing cross-trial Sharpe spread so a single buggy strategy cannot poison a
    selection group permanently. Uses ``ml4t.diagnostic.evaluation.stats.deflated_sharpe_ratio``
    for effective-rank calculation on multi-stream matrices.
    """
    from ml4t.diagnostic.evaluation.stats import deflated_sharpe_ratio

    cand = np.asarray(candidate_daily_returns, dtype=float)
    if cand.ndim != 1 or not np.isfinite(cand).all():
        raise ValueError("candidate_daily_returns must be a finite 1D vector")
    n = len(cand)
    bpy = int(periods_per_year)
    streams = [np.asarray(v, dtype=float) for v in historical_daily_streams]
    if any(v.ndim != 1 or len(v) != n or not np.isfinite(v).all() for v in streams):
        raise ValueError("all historical daily streams must align in length with candidate")
    all_streams = [*streams, cand]

    if n < 10 or float(np.std(cand, ddof=1)) <= 1e-12:
        k_floor = max(1.0, float(prior_max_keff))
        return {
            "dsr": 0.0,
            "k_eff_dedup": 1.0,
            "k_eff_gate": k_floor,
            "sr_std_daily": 0.0,
            "expected_max_sr_ann": 0.0,
            "acf_mult": 1.0,
        }

    # Deduplicate near-identical streams (|corr| >= corr_duplicate)
    mat = np.column_stack(all_streams)
    keep: list[int] = []
    for j in range(mat.shape[1]):
        col = mat[:, j]
        if float(np.std(col, ddof=1)) <= 1e-12:
            continue
        if any(abs(float(np.corrcoef(col, mat[:, idx])[0, 1])) >= corr_duplicate for idx in keep):
            continue
        keep.append(j)
    dedup_mat = mat[:, keep] if keep else cand[:, None]

    if dedup_mat.shape[1] > 1:
        dsr_res = deflated_sharpe_ratio(
            dedup_mat,
            periods_per_year=bpy,
            correlation_method="effective_rank",
        )
        if dsr_res.n_trials_effective is None:
            raise ValueError("effective-rank DSR did not report the effective trial count")
        k_dedup = float(dsr_res.n_trials_effective)
    else:
        k_dedup = 1.0

    k_effective = (
        k_dedup
        + float(unvectorized_penalty) * max(0, int(unvectorized_attempts))
        + max(0.0, float(tier1_k_eff))
    )
    k_gate = max(k_effective, max(1.0, float(prior_max_keff)))

    acf_mult = compute_lo_acf_mult(cand, max_lags=max_acf_lags)
    n_eff = max(2.0, (n - 1.0) / acf_mult)
    null_se_day = 1.0 / math.sqrt(n_eff)

    # Robust clipped MAD dispersion across distinct streams so -8.0 bugs cannot blow up noise
    lo_clip, hi_clip = SR_CLIP_BOUNDS_ANN
    ann_sharpes = []
    for j in range(dedup_mat.shape[1]):
        col = dedup_mat[:, j]
        sd = float(np.std(col, ddof=1))
        if sd > 1e-12:
            sr_ann = float(np.mean(col)) / sd * math.sqrt(bpy)
            ann_sharpes.append(min(max(sr_ann, lo_clip), hi_clip))
    if len(ann_sharpes) >= 3:
        arr_sr = np.asarray(ann_sharpes, dtype=float)
        mad_ann = 1.4826 * float(np.median(np.abs(arr_sr - float(np.median(arr_sr)))))
        sr_std_day = max(mad_ann / math.sqrt(bpy), null_se_day)
    elif len(ann_sharpes) == 2:
        sr_std_day = max(float(np.std(ann_sharpes, ddof=1)) / math.sqrt(bpy), null_se_day)
    else:
        sr_std_day = null_se_day

    if k_gate > 1.001:
        kk = max(k_gate, 1.05)
        # The EVT expected-maximum quantiles only turn positive above k ~= 1.284. Between
        # 1.001 and that point the expression goes negative and would hand out a DSR bonus
        # for adding search debt, so the benchmark is floored at zero.
        e_max_day = max(
            0.0,
            sr_std_day
            * (
                (1.0 - EULER_GAMMA) * float(stats.norm.ppf(1.0 - 1.0 / kk))
                + EULER_GAMMA * float(stats.norm.ppf(1.0 - 1.0 / (kk * math.e)))
            ),
        )
    else:
        e_max_day = 0.0
    e_max_ann = e_max_day * math.sqrt(bpy)

    psr_info = compute_daily_psr(
        cand,
        benchmark_sharpe_ann=e_max_ann,
        periods_per_year=bpy,
        max_acf_lags=max_acf_lags,
    )
    return {
        "dsr": psr_info["psr"],
        "k_eff_dedup": k_dedup,
        "k_eff_gate": k_gate,
        "sr_std_daily": sr_std_day,
        "expected_max_sr_ann": e_max_ann,
        "acf_mult": acf_mult,
    }


def evaluate_stage1_rules_v2(
    net_returns: Sequence[float] | np.ndarray,
    gross_returns: Sequence[float] | np.ndarray,
    *,
    positions: Sequence[float] | np.ndarray | None = None,
    timestamps_ns: Sequence[int] | np.ndarray | None = None,
    bars_per_day: int | None = None,
    periods_per_year: int = 252,
    closed_trade_pnls: Sequence[float] | np.ndarray | None = None,
    min_psr: float = STAGE1_PSR_FLOOR,
    min_cost_coverage: float = STAGE1_CCR_FLOOR,
    max_top5_gp_share: float = STAGE1_TOP5_GP_CAP,
    max_acf_lags: int = 5,
) -> Stage1Report:
    """v2 cadence- and sparsity-invariant Stage 1 screen for ``rules_ts``."""
    net_arr = np.asarray(net_returns, dtype=float)
    gross_arr = np.asarray(gross_returns, dtype=float)
    if len(net_arr) == 0 or len(net_arr) != len(gross_arr):
        return Stage1Report("rules_ts", False, {"gate_version": GATE_VERSION_V2}, "Empty returns")

    daily_net, active_days = aggregate_to_utc_daily(
        net_arr,
        timestamps_ns=timestamps_ns,
        positions=positions,
        bars_per_day=bars_per_day,
    )
    n_days = len(daily_net)
    n_active_days = int(np.sum(active_days))
    if n_days < 10 or n_active_days == 0:
        return Stage1Report(
            "rules_ts",
            False,
            {"n_days": float(n_days), "n_active_days": float(n_active_days)},
            "Insufficient daily observations or zero active days",
        )

    n_trades = 0
    ex_best_trade_ok = True
    ex_best_trade_net: float | None = None
    if closed_trade_pnls is not None:
        tr = np.asarray(closed_trade_pnls, dtype=float)
        tr = tr[np.isfinite(tr)]
        n_trades = len(tr)
        if n_trades >= 20:
            ex_best_trade_net = float(np.sum(tr) - np.max(tr))
            ex_best_trade_ok = ex_best_trade_net > 0.0

    min_active_req = min(20, max(12, int(0.10 * n_days)))
    activity_ok = (n_active_days >= min_active_req) or (n_trades >= 20 and n_active_days >= 10)

    ccr = compute_cost_coverage_ratio(gross_arr, net_arr)
    psr_info = compute_daily_psr(
        daily_net,
        benchmark_sharpe_ann=0.0,
        periods_per_year=periods_per_year,
        max_acf_lags=max_acf_lags,
    )
    winsor_sr = compute_winsor_sharpe(
        daily_net, active_mask=active_days, periods_per_year=periods_per_year
    )
    top5_gp = compute_top5_gp_share(daily_net, active_mask=active_days)
    ex_best_day_net = float(np.sum(daily_net) - np.max(daily_net))

    val_years = n_days / float(periods_per_year)
    passed = (
        activity_ok
        and (ccr >= float(min_cost_coverage))
        and (psr_info["psr"] >= float(min_psr))
        and (winsor_sr is not None and winsor_sr > 0.0)
        and (top5_gp <= float(max_top5_gp_share))
        and (ex_best_day_net > 0.0)
        and ex_best_trade_ok
    )

    metrics: dict[str, Any] = {
        "gate_version": GATE_VERSION_V2,
        "n_days": float(n_days),
        "n_active_days": float(n_active_days),
        "min_active_days_required": float(min_active_req),
        "n_closed_trades": float(n_trades),
        "val_years": val_years,
        "window_underpowered": float(val_years < MIN_STAGE3_YEARS),
        "cost_coverage_ratio": ccr if math.isfinite(ccr) else None,
        "ann_sharpe_daily": psr_info["ann_sharpe"],
        "psr_daily": psr_info["psr"],
        "psr_unadjusted": psr_info["psr_unadjusted"],
        "acf_mult": psr_info["acf_mult"],
        "min_trl_years_90": (
            psr_info["min_trl_years"] if math.isfinite(psr_info["min_trl_years"]) else None
        ),
        "winsor_sharpe_2p5": winsor_sr,
        "top5_gp_share": top5_gp,
        "ex_best_day_net": ex_best_day_net,
        "ex_best_trade_net": ex_best_trade_net,
    }
    ccr_str = f"{ccr:.2f}x" if math.isfinite(ccr) else "inf"
    win_str = f"{winsor_sr:.2f}" if winsor_sr is not None else "N/A"
    notes = (
        f"SR_d={psr_info['ann_sharpe']:.2f}, PSR={psr_info['psr']:.3f}, CCR={ccr_str}, "
        f"WinSR={win_str}, Top5GP={top5_gp:.2%}, ActDays={n_active_days}/{n_days}"
    )
    return Stage1Report("rules_ts", bool(passed), metrics, notes)


def evaluate_stage1_ml_v2(
    ic_series: Sequence[float] | np.ndarray,
    *,
    fold_ics: Sequence[float] | np.ndarray | None = None,
    quantile_returns: Sequence[float] | np.ndarray | None = None,
    estimated_turnover_cost_per_rebalance: float | None = None,
    median_cross_section_n: int = 20,
    label_horizon: int | None = None,
    max_lags: int = 5,
    min_hac_tstat: float = STAGE1_ML_IC_T_FLOOR,
    min_positive_fold_frac: float = STAGE1_ML_FOLD_FRAC,
    min_ic_ir: float = STAGE1_ML_IC_IR_FLOOR,
    min_quantile_mono_rho: float = STAGE1_ML_MONO_RHO,
    min_cost_coverage: float = STAGE1_CCR_FLOOR,
) -> Stage1Report:
    """v2 Stage 1 screen for ``cross_sectional_ml`` (breadth-aware IC + stability + costs)."""
    from ml4t.diagnostic.metrics import compute_ic_hac_stats

    arr = np.asarray(ic_series, dtype=float)
    arr = arr[np.isfinite(arr)]
    if len(arr) < 10 or float(np.std(arr)) < 1e-6:
        return Stage1Report(
            "cross_sectional_ml",
            False,
            {"gate_version": GATE_VERSION_V2, "mean_ic": float(np.mean(arr)) if len(arr) else 0.0},
            "Insufficient or degenerate IC series",
        )

    if label_horizon is not None:
        eff_horizon: int | None = min(max(1, int(label_horizon)), max(1, len(arr) - 1))
        eff_maxlags: int | None = None
    else:
        eff_horizon = None
        eff_maxlags = min(int(max_lags), max(1, len(arr) // 2 - 1))

    hac = compute_ic_hac_stats(
        arr,
        maxlags=eff_maxlags,
        label_horizon=eff_horizon,
        kernel="bartlett",
        allow_naive_fallback=True,
    )
    raw_mean = float(hac["mean_ic"])
    mean_ic = raw_mean if math.isfinite(raw_mean) else float(np.mean(arr))
    raw_t = float(hac["t_stat"])
    t_stat = raw_t if math.isfinite(raw_t) else 0.0
    raw_p = float(hac["p_value"])
    p_value = raw_p if math.isfinite(raw_p) else 1.0

    # Breadth-aware IC floor (Fundamental Law scaling)
    n_eff_cs = max(2, int(median_cross_section_n))
    min_mean_ic = max(
        STAGE1_ML_MIN_IC_ABSOLUTE,
        STAGE1_ML_IC_BREADTH_NUMERATOR / math.sqrt(n_eff_cs),
    )

    # Fold / chronological block sign stability and fold IC_IR
    if fold_ics is not None:
        f_arr = np.asarray(fold_ics, dtype=float)
        f_arr = f_arr[np.isfinite(f_arr)]
    else:
        n_chunks = min(4, max(2, len(arr) // 5))
        f_arr = np.asarray([float(np.mean(chunk)) for chunk in np.array_split(arr, n_chunks)])
    pos_fold_frac = float(np.mean(f_arr > 0.0)) if len(f_arr) else 0.0
    f_std = float(np.std(f_arr, ddof=1)) if len(f_arr) >= 2 else 0.0
    if len(f_arr) >= 2 and f_std > 1e-12:
        fold_ic_ir = float(np.mean(f_arr)) / f_std
    else:
        fold_ic_ir = math.inf if (len(f_arr) > 0 and float(np.mean(f_arr)) > 0.0) else 0.0

    mono_ok = True
    q_spread: float | None = None
    mono_rho: float | None = None
    est_ccr: float | None = None
    cost_ok = True
    if quantile_returns is not None:
        q_arr = np.asarray(quantile_returns, dtype=float)
        if q_arr.ndim != 1 or len(q_arr) < 3 or not np.isfinite(q_arr).all():
            mono_ok = False
        else:
            q_spread = float(q_arr[-1] - q_arr[0])
            rho_val = float(stats.spearmanr(np.arange(len(q_arr)), q_arr).statistic)
            mono_rho = rho_val if math.isfinite(rho_val) else 0.0
            mono_ok = (q_spread > 0.0) and (mono_rho >= float(min_quantile_mono_rho))
            if estimated_turnover_cost_per_rebalance is not None:
                cost_val = float(estimated_turnover_cost_per_rebalance)
                if cost_val > 1e-12:
                    est_ccr = q_spread / cost_val
                    cost_ok = est_ccr >= float(min_cost_coverage)

    passed = (
        (mean_ic >= min_mean_ic)
        and (t_stat >= float(min_hac_tstat))
        and (pos_fold_frac >= float(min_positive_fold_frac))
        and (fold_ic_ir >= float(min_ic_ir))
        and mono_ok
        and cost_ok
    )
    metrics: dict[str, Any] = {
        "gate_version": GATE_VERSION_V2,
        "mean_ic": mean_ic,
        "min_mean_ic_required": min_mean_ic,
        "ic_hac_tstat": t_stat,
        "ic_hac_p_value": p_value,
        "effective_lags": int(hac["effective_lags"]),
        "positive_fold_frac": pos_fold_frac,
        "fold_ic_ir": fold_ic_ir if math.isfinite(fold_ic_ir) else None,
        "quantile_spread": q_spread,
        "quantile_mono_rho": mono_rho,
        "estimated_cost_coverage": est_ccr,
    }
    notes = (
        f"IC={mean_ic:.4f} (min={min_mean_ic:.4f}), HAC_t={t_stat:.2f}, "
        f"PosFolds={pos_fold_frac:.0%}, FoldIR={fold_ic_ir:.2f}"
    )
    if est_ccr is not None:
        notes += f", EstCCR={est_ccr:.2f}x"
    return Stage1Report("cross_sectional_ml", bool(passed), metrics, notes)


def evaluate_stage1_carry_v2(
    net_carry_series: Sequence[float] | np.ndarray,
    spread_series: Sequence[float] | np.ndarray,
    *,
    alpha: float = STAGE1_CARRY_ALPHA,
    min_carry_hac_t: float = STAGE1_CARRY_T_FLOOR,
    max_p99_excursion_z: float = STAGE1_CARRY_MAX_EXCURSION_Z,
    min_obs: int = 20,
) -> Stage1Report:
    """v2 Stage 1 screen for ``carry_rv`` enforcing ADF + KPSS dual stationarity consensus."""
    from ml4t.diagnostic.evaluation.stationarity import analyze_stationarity
    from ml4t.diagnostic.metrics import compute_ic_hac_stats

    net_arr = np.asarray(net_carry_series, dtype=float)
    spread_arr = np.asarray(spread_series, dtype=float)
    if net_arr.ndim != 1 or spread_arr.ndim != 1 or len(net_arr) != len(spread_arr):
        raise ValueError("net_carry_series and spread_series must be aligned 1D vectors")

    valid = np.isfinite(net_arr) & np.isfinite(spread_arr)
    net_arr, spread_arr = net_arr[valid], spread_arr[valid]
    n_obs = len(spread_arr)
    if n_obs < min_obs or float(np.std(spread_arr, ddof=1)) < 1e-12:
        return Stage1Report(
            "carry_rv",
            False,
            {"gate_version": GATE_VERSION_V2, "n_obs": float(n_obs)},
            f"Insufficient or degenerate carry/spread series (n_obs={n_obs})",
        )

    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        st = analyze_stationarity(spread_arr, alpha=float(alpha), include_tests=["adf", "kpss"])

    adf_res = _extract_stationarity_test(st, "adf")
    kpss_res = _extract_stationarity_test(st, "kpss")
    raw_adf_p = _extract_numeric(adf_res, ("p_value", "pvalue"))
    adf_p = raw_adf_p if raw_adf_p is not None else 1.0
    raw_adf_stat = _extract_numeric(adf_res, ("test_statistic", "statistic"))
    adf_stat = raw_adf_stat if raw_adf_stat is not None else 0.0
    kpss_p = _extract_numeric(kpss_res, ("p_value", "pvalue"))
    consensus = str(getattr(st, "consensus", "unknown"))

    mean_net_carry = float(np.mean(net_arr))
    if float(np.std(net_arr, ddof=1)) < 1e-12:
        carry_t = math.inf if mean_net_carry > 0.0 else 0.0
    else:
        hac = compute_ic_hac_stats(
            net_arr,
            maxlags=min(5, max(1, n_obs // 4)),
            kernel="bartlett",
            allow_naive_fallback=True,
        )
        raw_t = float(hac["t_stat"])
        carry_t = raw_t if math.isfinite(raw_t) else 0.0

    spread_std = float(np.std(spread_arr, ddof=1))
    abs_z = np.abs((spread_arr - float(np.mean(spread_arr))) / max(spread_std, 1e-12))
    p99_z = float(np.percentile(abs_z, 99.0))
    max_z = float(np.max(abs_z))

    dual_stationary = (adf_p < float(alpha)) and (kpss_p is not None and kpss_p > float(alpha))
    passed = (
        (mean_net_carry > 0.0)
        and (carry_t >= float(min_carry_hac_t))
        and dual_stationary
        and (p99_z <= float(max_p99_excursion_z))
    )
    metrics: dict[str, Any] = {
        "gate_version": GATE_VERSION_V2,
        "n_obs": float(n_obs),
        "mean_net_carry": mean_net_carry,
        "carry_hac_tstat": carry_t if math.isfinite(carry_t) else None,
        "adf_p_value": adf_p,
        "adf_statistic": adf_stat,
        "kpss_p_value": kpss_p,
        "stationarity_consensus": consensus,
        "dual_stationary": float(dual_stationary),
        "p99_abs_excursion_z": p99_z,
        "max_abs_excursion_z": max_z,
    }
    kpss_str = f"{kpss_p:.4g}" if kpss_p is not None else "N/A"
    notes = (
        f"MeanCarry={mean_net_carry * 1e4:.2f}bps (t={carry_t:.2f}), "
        f"ADF_p={adf_p:.4g}, KPSS_p={kpss_str} ({consensus}), p99Z={p99_z:.2f}"
    )
    return Stage1Report("carry_rv", bool(passed), metrics, notes)


def _cvar_95_and_max_dd(returns: np.ndarray) -> tuple[float, float]:
    """Expected Shortfall at 5% tail (positive magnitude) and max drawdown (%)."""
    k_tail = max(1, math.floor(0.05 * len(returns)))
    worst = np.partition(returns, k_tail - 1)[:k_tail]
    cvar_95 = float(abs(np.mean(worst)))
    eq = np.cumprod(1.0 + returns)
    peak = np.maximum.accumulate(eq)
    max_dd = float(np.max((peak - eq) / np.maximum(peak, 1e-12))) * 100.0
    return cvar_95, max_dd


def _paired_daily_risk_pvalues(
    parent: np.ndarray,
    child: np.ndarray,
    *,
    n_boot: int = 2000,
    block_length: int = 5,
    seed: int = 731,
) -> tuple[float, float]:
    """Vectorized paired circular-block bootstrap p-values for daily CVaR_95 and MaxDD."""
    n = len(parent)
    block = max(2, min(int(block_length), n))
    n_blocks = math.ceil(n / block)
    rng = np.random.Generator(np.random.PCG64(int(seed)))
    offsets = np.arange(block)
    k_tail = max(1, math.floor(0.05 * n))

    cvar_worse = 0
    dd_worse = 0
    remaining = int(n_boot)
    chunk = 250
    while remaining > 0:
        b = min(chunk, remaining)
        starts = rng.integers(0, n, size=(b, n_blocks))
        idx = ((starts[:, :, None] + offsets[None, None, :]) % n).reshape(b, -1)[:, :n]
        p_mat = parent[idx]
        c_mat = child[idx]

        p_cvar = np.abs(np.mean(np.partition(p_mat, k_tail - 1, axis=1)[:, :k_tail], axis=1))
        c_cvar = np.abs(np.mean(np.partition(c_mat, k_tail - 1, axis=1)[:, :k_tail], axis=1))

        p_eq = np.cumprod(1.0 + p_mat, axis=1)
        p_pk = np.maximum.accumulate(p_eq, axis=1)
        p_dd = np.max((p_pk - p_eq) / np.maximum(p_pk, 1e-12), axis=1)

        c_eq = np.cumprod(1.0 + c_mat, axis=1)
        c_pk = np.maximum.accumulate(c_eq, axis=1)
        c_dd = np.max((c_pk - c_eq) / np.maximum(c_pk, 1e-12), axis=1)

        cvar_worse += int(np.sum(c_cvar >= p_cvar))
        dd_worse += int(np.sum(c_dd >= p_dd))
        remaining -= b

    return (1 + cvar_worse) / (int(n_boot) + 1), (1 + dd_worse) / (int(n_boot) + 1)


def evaluate_stage1_meta_v2(
    parent_daily_returns: Sequence[float] | np.ndarray,
    child_daily_returns: Sequence[float] | np.ndarray,
    parent_annualized_turnover: float,
    child_annualized_turnover: float,
    *,
    periods_per_year: int = 252,
    min_turnover_reduction: float = META_TURNOVER_REDUCTION_FLOOR,
    min_risk_reduction: float = META_RISK_REDUCTION_FLOOR,
    max_sharpe_loss: float = META_MAX_SHARPE_LOSS,
    n_boot: int = 2000,
    block_length: int = 5,
    seed: int = 731,
    parent_run_id: str = "",
    parent_data_sha256: str = "",
    child_data_sha256: str = "",
) -> Stage1Report:
    """v2 Stage 1 screen for ``meta_overlay`` on UTC-daily returns with CVaR_95 + 2k boot."""
    from ml4t.diagnostic.evaluation.portfolio_analysis import PortfolioAnalysis

    p_arr = np.asarray(parent_daily_returns, dtype=float)
    c_arr = np.asarray(child_daily_returns, dtype=float)
    finite_ok = bool(np.isfinite(p_arr).all() and np.isfinite(c_arr).all())
    if p_arr.ndim != 1 or c_arr.ndim != 1 or not finite_ok:
        raise ValueError("Parent and child daily return streams must be finite 1D vectors")
    if parent_data_sha256 and child_data_sha256 and parent_data_sha256 != child_data_sha256:
        raise ValueError("Parent and child datasets are not aligned")
    if len(p_arr) != len(c_arr):
        raise ValueError(f"Parent and child lengths differ ({len(p_arr)} != {len(c_arr)})")
    if len(p_arr) < 20:
        return Stage1Report(
            "meta_overlay",
            False,
            {"gate_version": GATE_VERSION_V2, "n_days": float(len(p_arr))},
            f"Insufficient daily observations ({len(p_arr)}) for meta_overlay evaluation",
        )

    bpy = int(periods_per_year)
    p_stats = PortfolioAnalysis(returns=p_arr, periods_per_year=bpy).compute_summary_stats()
    c_stats = PortfolioAnalysis(returns=c_arr, periods_per_year=bpy).compute_summary_stats()
    p_sr = _extract_numeric(p_stats.to_dict(), ("sharpe_ratio", "sharpe"))
    c_sr = _extract_numeric(c_stats.to_dict(), ("sharpe_ratio", "sharpe"))
    if p_sr is None:
        p_sr = float(np.mean(p_arr) / (np.std(p_arr, ddof=1) + 1e-12) * math.sqrt(bpy))
    if c_sr is None:
        c_sr = float(np.mean(c_arr) / (np.std(c_arr, ddof=1) + 1e-12) * math.sqrt(bpy))
    sharpe_delta = c_sr - p_sr

    p_turn, c_turn = float(parent_annualized_turnover), float(child_annualized_turnover)
    turn_red = ((p_turn - c_turn) / p_turn) if p_turn > 1e-12 else 0.0

    p_cvar, p_dd = _cvar_95_and_max_dd(p_arr)
    c_cvar, c_dd = _cvar_95_and_max_dd(c_arr)
    cvar_red = ((p_cvar - c_cvar) / p_cvar) if p_cvar > 1e-12 else 0.0
    dd_red = ((p_dd - c_dd) / p_dd) if p_dd > 1e-12 else 0.0
    cvar_p, dd_p = _paired_daily_risk_pvalues(
        p_arr, c_arr, n_boot=n_boot, block_length=block_length, seed=seed
    )

    sharpe_preserved = (p_sr - c_sr) <= float(max_sharpe_loss)
    turnover_ok = turn_red >= float(min_turnover_reduction)
    cvar_ok = (cvar_red >= float(min_risk_reduction)) and (cvar_p < 0.05)
    dd_ok = (dd_red >= float(min_risk_reduction)) and (dd_p < 0.05)
    passed = bool(sharpe_preserved and (turnover_ok or cvar_ok or dd_ok))

    metrics: dict[str, Any] = {
        "gate_version": GATE_VERSION_V2,
        "n_days": float(len(p_arr)),
        "parent_run_id": parent_run_id,
        "parent_net_sharpe_daily": p_sr,
        "child_net_sharpe_daily": c_sr,
        "sharpe_delta": sharpe_delta,
        "turnover_reduction": turn_red,
        "parent_cvar_95": p_cvar,
        "child_cvar_95": c_cvar,
        "cvar_95_reduction": cvar_red,
        "cvar_95_p_value": cvar_p,
        "parent_max_drawdown_pct": p_dd,
        "child_max_drawdown_pct": c_dd,
        "max_dd_reduction": dd_red,
        "max_dd_p_value": dd_p,
    }
    notes = (
        f"TurnRed={turn_red * 100:.1f}%, CVaR95Red={cvar_red * 100:.1f}% (p={cvar_p:.3f}), "
        f"MaxDDRed={dd_red * 100:.1f}% (p={dd_p:.3f}), SRDelta={sharpe_delta:+.3f}"
    )
    return Stage1Report("meta_overlay", passed, metrics, notes)


def evaluate_stage3_verdict_v2(
    *,
    strategy_family: str,
    daily_net_returns: Sequence[float] | np.ndarray,
    cost_coverage_ratio: float,
    dsr_prob: float,
    sr_2x_daily: float,
    sr_delay1_daily: float,
    periods_per_year: int = 252,
    active_day_mask: Sequence[bool] | np.ndarray | None = None,
    neighbor_sharpes: Sequence[float] = (),
    parameter_free: bool = False,
    closed_trade_pnls: Sequence[float] | np.ndarray | None = None,
    max_abs_corr_to_book: float | None = None,
    book_sharpe_daily: float | None = None,
    pbo: float | None = None,
    stage1_passed: bool = True,
    market_eligible: bool = True,
    retrospective_replication_only: bool = False,
    parent_metrics: dict[str, float] | None = None,
) -> dict[str, Any]:
    """Two-Tier Stage 3 graduation: Track A (Standalone) vs. Track B (Orthogonal Sleeve)."""
    r = np.asarray(daily_net_returns, dtype=float)
    if r.ndim != 1 or len(r) < 20 or not np.isfinite(r).all():
        raise ValueError("daily_net_returns must be a finite 1D vector of >= 20 days")

    bpy = int(periods_per_year)
    n_days = len(r)
    val_years = n_days / float(bpy)
    mask = np.abs(r) > 1e-10 if active_day_mask is None else np.asarray(active_day_mask, dtype=bool)
    n_active_days = int(np.sum(mask))

    sd = float(np.std(r, ddof=1))
    net_sr = (float(np.mean(r)) / sd * math.sqrt(bpy)) if sd > 1e-12 else 0.0
    _, max_dd_pct = _cvar_95_and_max_dd(r)

    winsor_sr = compute_winsor_sharpe(r, active_mask=mask, periods_per_year=bpy)
    top5_gp = compute_top5_gp_share(r, active_mask=mask)
    ex_best_day_net = float(np.sum(r) - np.max(r))

    n_trades = 0
    ex_best_trade_ok = True
    if closed_trade_pnls is not None:
        tr = np.asarray(closed_trade_pnls, dtype=float)
        tr = tr[np.isfinite(tr)]
        n_trades = len(tr)
        if n_trades >= 20:
            ex_best_trade_ok = float(np.sum(tr) - np.max(tr)) > 0.0

    # Half-split regime stability
    mid = n_days // 2
    h1, h2 = r[:mid], r[mid:]
    sd1, sd2 = float(np.std(h1, ddof=1)), float(np.std(h2, ddof=1))
    sr_h1 = (float(np.mean(h1)) / sd1 * math.sqrt(bpy)) if sd1 > 1e-12 else 0.0
    sr_h2 = (float(np.mean(h2)) / sd2 * math.sqrt(bpy)) if sd2 > 1e-12 else 0.0
    min_half_sr = min(sr_h1, sr_h2)

    # Parameter neighborhood stability (median retention + fraction positive + positive floor)
    n_vals = [float(x) for x in neighbor_sharpes if math.isfinite(float(x))]
    if parameter_free:
        neighbor_ok = True
        neighbor_median: float | None = None
        neighbor_pos_frac: float | None = None
    elif len(n_vals) >= 2:
        neighbor_median = float(np.median(n_vals))
        neighbor_pos_frac = float(np.mean([x > 0.0 for x in n_vals]))
        neighbor_ok = (
            (net_sr > 0.0)
            and (neighbor_median >= STAGE3_NEIGHBOR_MEDIAN_RATIO * net_sr)
            and (neighbor_pos_frac >= STAGE3_NEIGHBOR_POS_FRAC)
            and (min(n_vals) > 0.0)
        )
    else:
        neighbor_ok = False
        neighbor_median = float(np.median(n_vals)) if n_vals else None
        neighbor_pos_frac = float(np.mean([x > 0.0 for x in n_vals])) if n_vals else None

    # Shared structural invariants across all tracks
    shared_failed: list[str] = []
    if not stage1_passed:
        shared_failed.append("stage1")
    activity_ok = (n_active_days >= STAGE3_MIN_ACTIVE_DAYS) or (
        n_trades >= STAGE3_MIN_ACTIVE_DAYS and n_active_days >= 20
    )
    if not activity_ok:
        shared_failed.append("activity_floor")
    if not (sr_delay1_daily > 0.0):
        shared_failed.append("latency_plus1")
    if not neighbor_ok:
        shared_failed.append("neighbor_stability")
    outlier_ok = (
        (winsor_sr is not None)
        and (winsor_sr > 0.0)
        and (winsor_sr >= STAGE3_WINSOR_RETENTION * net_sr)
        and (top5_gp <= STAGE3_TOP5_GP_CAP)
        and (ex_best_day_net > 0.0)
        and ex_best_trade_ok
    )
    if not outlier_ok:
        shared_failed.append("outlier_sensitivity")
    if max_dd_pct > STAGE3_MAX_DD_PCT:
        shared_failed.append("max_drawdown")
    if min_half_sr <= STAGE3_HALF_SPLIT_FLOOR:
        shared_failed.append("regime_half_split")
    if pbo is not None and (not math.isfinite(pbo) or pbo >= STAGE3_MAX_PBO):
        shared_failed.append("cpcv_pbo")

    # Track A: Standalone Candidate
    min_sr_a = STANDALONE_MIN_SR.get(strategy_family, 1.00)
    track_a_failed = list(shared_failed)
    if net_sr < min_sr_a:
        track_a_failed.append("net_sharpe")
    if dsr_prob < TRACK_A_DSR_FLOOR:
        track_a_failed.append("dsr")
    if sr_2x_daily < TRACK_A_SR2_FLOOR:
        track_a_failed.append("cost_2x")
    if cost_coverage_ratio < STAGE3_CCR_FLOOR:
        track_a_failed.append("cost_coverage")

    # Track B: Orthogonal Portfolio Sleeve Candidate
    track_b_failed = list(shared_failed)
    if net_sr < SLEEVE_MIN_SR:
        track_b_failed.append("net_sharpe_sleeve")
    if dsr_prob < TRACK_B_DSR_FLOOR:
        track_b_failed.append("dsr_sleeve")
    min_sr2_b = max(SLEEVE_SR2_FLOOR, SLEEVE_SR2_RATIO * net_sr)
    if sr_2x_daily < min_sr2_b:
        track_b_failed.append("cost_2x_sleeve")
    if cost_coverage_ratio < STAGE3_CCR_FLOOR:
        track_b_failed.append("cost_coverage")
    if max_abs_corr_to_book is None or not math.isfinite(max_abs_corr_to_book):
        track_b_failed.append("sleeve_correlation_missing")
    elif max_abs_corr_to_book > SLEEVE_MAX_ABS_CORR:
        track_b_failed.append("sleeve_correlation")
    elif (
        book_sharpe_daily is not None
        and math.isfinite(book_sharpe_daily)
        and net_sr <= max_abs_corr_to_book * book_sharpe_daily + SLEEVE_MARGINAL_BUFFER
    ):
        track_b_failed.append("sleeve_marginal_contribution")

    # Relative meta_overlay graduation track
    overlay_failed: list[str] | None = None
    if strategy_family == "meta_overlay" and parent_metrics is not None:
        overlay_failed = [g for g in shared_failed if g != "latency_plus1"]
        p_sr = float(parent_metrics.get("net_sharpe_daily", 0.0))
        p_sr2 = float(parent_metrics.get("sr_2x_daily", 0.0))
        p_srd = float(parent_metrics.get("sr_delay1_daily", 0.0))
        p_dd = float(parent_metrics.get("max_drawdown_pct", 100.0))
        if net_sr < p_sr - META_MAX_SHARPE_LOSS:
            overlay_failed.append("overlay_sharpe_loss")
        if sr_2x_daily < p_sr2:
            overlay_failed.append("overlay_cost_2x")
        if sr_delay1_daily < p_srd - META_MAX_SHARPE_LOSS:
            overlay_failed.append("overlay_latency_plus1")
        if max_dd_pct > p_dd:
            overlay_failed.append("overlay_max_drawdown")

    window_adequate = val_years >= MIN_STAGE3_YEARS
    track: str | None = None
    if retrospective_replication_only:
        verdict = "RETROSPECTIVE_REPLICATION_ONLY"
        failed_gates = track_a_failed
    elif not market_eligible:
        verdict = "NON_PROMOTABLE"
        failed_gates = track_a_failed
    elif overlay_failed is not None and not overlay_failed:
        track = "OVERLAY"
        verdict = "OVERLAY_CANDIDATE" if window_adequate else "UNDERPOWERED_PASS"
        failed_gates = [] if window_adequate else ["window_underpowered"]
    elif not track_a_failed:
        track = "TRACK_A_STANDALONE"
        verdict = "STANDALONE_CANDIDATE" if window_adequate else "UNDERPOWERED_PASS"
        failed_gates = [] if window_adequate else ["window_underpowered"]
    elif not track_b_failed:
        track = "TRACK_B_SLEEVE"
        verdict = "PORTFOLIO_SLEEVE_CANDIDATE" if window_adequate else "UNDERPOWERED_PASS"
        failed_gates = [] if window_adequate else ["window_underpowered"]
    else:
        verdict = "REVISE"
        failed_gates = overlay_failed if overlay_failed is not None else track_a_failed

    return {
        "gate_version": GATE_VERSION_V2,
        "verdict": verdict,
        "track": track,
        "window_adequate": window_adequate,
        "val_years": val_years,
        "failed_gates": failed_gates,
        "track_a_failed": track_a_failed,
        "track_b_failed": track_b_failed,
        "metrics": {
            "net_sharpe_daily": net_sr,
            "dsr": float(dsr_prob),
            "sr_2x_daily": float(sr_2x_daily),
            "sr_delay1_daily": float(sr_delay1_daily),
            "cost_coverage_ratio": (
                float(cost_coverage_ratio) if math.isfinite(cost_coverage_ratio) else None
            ),
            "winsor_sharpe_2p5": winsor_sr,
            "top5_gp_share": top5_gp,
            "ex_best_day_net": ex_best_day_net,
            "max_drawdown_pct": max_dd_pct,
            "sr_half1": sr_h1,
            "sr_half2": sr_h2,
            "neighbor_median": neighbor_median,
            "neighbor_pos_frac": neighbor_pos_frac,
            "n_active_days": float(n_active_days),
            "n_closed_trades": float(n_trades),
            "max_abs_corr_to_book": max_abs_corr_to_book,
            "pbo": pbo,
        },
    }


def compute_portfolio_risk_parity(
    sleeve_daily_returns: Mapping[str, Sequence[float] | np.ndarray],
    *,
    periods_per_year: int = 252,
    weights: Mapping[str, float] | None = None,
    min_sleeves: int = PORTFOLIO_MIN_SLEEVES,
    max_abs_corr: float = PORTFOLIO_MAX_ABS_CORR,
    max_risk_contribution: float = PORTFOLIO_MAX_RISK_CONTRIBUTION,
    min_effective_n_risk: float = PORTFOLIO_MIN_EFFECTIVE_N_RISK,
    max_gross_weight: float = 1.0,
) -> dict[str, Any]:
    """Fit and validate exploratory inverse-volatility risk-parity portfolio weights.

    Strictly pre-holdout: computes pairwise daily correlations, verifies orthogonality
    (``|corr| <= max_abs_corr``), derives unit-gross inverse-vol weights (or validates
    caller-supplied weights), and checks risk-contribution balance and gross leverage.
    """
    run_ids = sorted(str(k) for k in sleeve_daily_returns)
    if len(run_ids) < int(min_sleeves):
        raise ValueError(
            f"Portfolio batch requires at least {int(min_sleeves)} distinct sleeves, "
            f"got {len(run_ids)}."
        )
    bpy = int(periods_per_year)
    if bpy < 1:
        raise ValueError(f"periods_per_year must be >= 1, got {bpy}")

    vectors: list[np.ndarray] = []
    expected_len: int | None = None
    vols: dict[str, float] = {}
    for rid in run_ids:
        arr = np.asarray(sleeve_daily_returns[rid], dtype=float)
        if arr.ndim != 1 or len(arr) < PORTFOLIO_MIN_OVERLAP_DAYS or not np.isfinite(arr).all():
            raise ValueError(
                f"Sleeve '{rid}' must provide >= {PORTFOLIO_MIN_OVERLAP_DAYS} finite daily returns."
            )
        if expected_len is None:
            expected_len = len(arr)
        elif len(arr) != expected_len:
            raise ValueError(
                f"Sleeve '{rid}' return length {len(arr)} disagrees with aligned length {expected_len}."
            )
        sd = float(np.std(arr, ddof=1))
        if not math.isfinite(sd) or sd <= 1e-12:
            raise ValueError(f"Sleeve '{rid}' has degenerate daily volatility ({sd}).")
        vols[rid] = sd
        vectors.append(arr)

    mat = np.column_stack(vectors)
    corr_mat = np.corrcoef(mat, rowvar=False)
    pairwise_corrs: dict[str, float] = {}
    max_abs_pairwise = 0.0
    for i in range(len(run_ids)):
        for j in range(i + 1, len(run_ids)):
            c_val = float(corr_mat[i, j])
            if not math.isfinite(c_val):
                raise ValueError(
                    f"Non-finite correlation between sleeves '{run_ids[i]}' and '{run_ids[j]}'."
                )
            pair_key = f"{run_ids[i]}__{run_ids[j]}"
            pairwise_corrs[pair_key] = c_val
            max_abs_pairwise = max(max_abs_pairwise, abs(c_val))
            if abs(c_val) > float(max_abs_corr) + 1e-12:
                raise ValueError(
                    f"Sleeves '{run_ids[i]}' and '{run_ids[j]}' exceed orthogonality limit: "
                    f"|corr|={abs(c_val):.3f} > {float(max_abs_corr):.2f}."
                )

    if weights is None:
        inv_vols = np.asarray([1.0 / vols[rid] for rid in run_ids], dtype=float)
        w_vec = inv_vols / float(np.sum(inv_vols))
        weighting_method = "exploratory_inverse_vol"
    else:
        if set(weights) != set(run_ids):
            raise ValueError("Custom weights keys must exactly match constituent run_ids.")
        w_vec = np.asarray([float(weights[rid]) for rid in run_ids], dtype=float)
        if not np.isfinite(w_vec).all() or np.any(w_vec <= 0.0):
            raise ValueError("Portfolio sleeve weights must be finite and strictly positive.")
        if abs(float(np.sum(w_vec)) - 1.0) > 1e-6:
            raise ValueError(
                f"Portfolio sleeve weights must sum to 1.0 (got {float(np.sum(w_vec)):.6f})."
            )
        weighting_method = "custom_validated"

    gross_weight_sum = float(np.sum(np.abs(w_vec)))
    if gross_weight_sum > float(max_gross_weight) + 1e-9:
        raise ValueError(
            f"Portfolio gross sleeve weight {gross_weight_sum:.4f} exceeds contract cap "
            f"{float(max_gross_weight):.4f}."
        )

    cov_mat = np.cov(mat, rowvar=False, ddof=1)
    port_var = float(w_vec @ cov_mat @ w_vec)
    if not math.isfinite(port_var) or port_var <= 1e-18:
        raise ValueError("Combined exploratory portfolio variance is degenerate.")
    rc_vec = (w_vec * (cov_mat @ w_vec)) / port_var
    if not np.isfinite(rc_vec).all():
        raise ValueError("Portfolio risk contributions must be finite.")
    # A negatively-correlated hedge sleeve legitimately carries a negative variance share.
    # Normalize the effective risk count over the positive contributions only, while still
    # applying the concentration cap to the signed contributions.
    pos_rc = np.maximum(rc_vec, 0.0)

    max_rc = float(np.max(rc_vec))
    effective_n_weights = float(1.0 / float(np.sum(w_vec * w_vec)))
    pos_rc_sq = float(np.sum(pos_rc * pos_rc))
    effective_n_risk = (1.0 / pos_rc_sq) if pos_rc_sq > 1e-18 else 0.0
    if max_rc > float(max_risk_contribution) + 1e-9:
        raise ValueError(
            f"Portfolio risk concentration {max_rc:.3f} exceeds max_risk_contribution "
            f"{float(max_risk_contribution):.2f}."
        )
    if effective_n_risk < float(min_effective_n_risk) - 1e-9:
        raise ValueError(
            f"Portfolio effective risk count {effective_n_risk:.2f} < minimum "
            f"{float(min_effective_n_risk):.2f}."
        )

    port_ret = mat @ w_vec
    port_sd = float(np.std(port_ret, ddof=1))
    val_port_sr = (float(np.mean(port_ret)) / port_sd * math.sqrt(bpy)) if port_sd > 1e-12 else 0.0
    _, val_port_max_dd = _cvar_95_and_max_dd(port_ret)

    return {
        "weighting_method": weighting_method,
        "weights": {rid: float(w_vec[i]) for i, rid in enumerate(run_ids)},
        "sleeve_vols_daily": {rid: float(vols[rid]) for rid in run_ids},
        "risk_contributions": {rid: float(rc_vec[i]) for i, rid in enumerate(run_ids)},
        "pairwise_correlations": pairwise_corrs,
        "max_abs_pairwise_corr": float(max_abs_pairwise),
        "gross_weight_sum": gross_weight_sum,
        "effective_n_weights": effective_n_weights,
        "effective_n_risk": effective_n_risk,
        "max_risk_contribution": max_rc,
        "val_shared_days": int(expected_len or 0),
        "periods_per_year": bpy,
        "val_portfolio_sharpe_daily": float(val_port_sr),
        "val_portfolio_max_dd_pct": float(val_port_max_dd),
    }


def evaluate_portfolio_holdout_v2(
    sleeve_holdout_daily_returns: Mapping[str, Sequence[float] | np.ndarray],
    frozen_weights: Mapping[str, float],
    val_portfolio_sharpe_daily: float,
    *,
    periods_per_year: int = 252,
    sr_floor: float = 0.80,
    ratio_floor: float = 0.50,
    max_dd_cap: float = HOLDOUT_MAX_DD_CAP,
    min_positive_sleeve_frac: float = PORTFOLIO_MIN_POSITIVE_SLEEVE_FRAC,
    promotion_capped: bool = False,
) -> dict[str, Any]:
    """Evaluate a frozen multi-sleeve RG-08 portfolio batch on aligned holdout UTC days.

    Applies pre-registered exploratory weights without re-fitting and enforces:
      - combined holdout daily net Sharpe > ``sr_floor`` (0.80)
      - ``val_to_holdout_ratio`` >= ``ratio_floor`` (0.50)
      - combined holdout MaxDD <= ``max_dd_cap`` (20.0%)
      - fraction of individually positive sleeves >= ``min_positive_sleeve_frac`` (0.75)
    """
    run_ids = sorted(str(k) for k in frozen_weights)
    if len(run_ids) < PORTFOLIO_MIN_SLEEVES:
        raise ValueError(
            f"Frozen portfolio requires at least {PORTFOLIO_MIN_SLEEVES} sleeves, got {len(run_ids)}."
        )
    if set(sleeve_holdout_daily_returns) != set(run_ids):
        raise ValueError("Holdout sleeve return keys do not match frozen portfolio weights.")
    val_sr = float(val_portfolio_sharpe_daily)
    if not math.isfinite(val_sr) or val_sr <= 0.0:
        raise ValueError(f"Validation portfolio Sharpe must be finite positive, got {val_sr}.")
    bpy = int(periods_per_year)
    if bpy < 1:
        raise ValueError(f"periods_per_year must be >= 1, got {bpy}")

    w_vec = np.asarray([float(frozen_weights[rid]) for rid in run_ids], dtype=float)
    if not np.isfinite(w_vec).all() or np.any(w_vec <= 0.0) or abs(float(np.sum(w_vec)) - 1.0) > 1e-6:
        raise ValueError("Frozen portfolio weights are invalid.")

    vectors: list[np.ndarray] = []
    expected_len: int | None = None
    sleeve_stats: dict[str, dict[str, Any]] = {}
    positive_count = 0
    for i, rid in enumerate(run_ids):
        arr = np.asarray(sleeve_holdout_daily_returns[rid], dtype=float)
        if arr.ndim != 1 or len(arr) < PORTFOLIO_MIN_OVERLAP_DAYS or not np.isfinite(arr).all():
            raise ValueError(
                f"Holdout sleeve '{rid}' must provide >= {PORTFOLIO_MIN_OVERLAP_DAYS} finite daily returns."
            )
        if expected_len is None:
            expected_len = len(arr)
        elif len(arr) != expected_len:
            raise ValueError(
                f"Holdout sleeve '{rid}' length {len(arr)} != aligned length {expected_len}."
            )
        sd = float(np.std(arr, ddof=1))
        sr_d = (float(np.mean(arr)) / sd * math.sqrt(bpy)) if sd > 1e-12 else 0.0
        _, dd_d = _cvar_95_and_max_dd(arr)
        is_pos = sr_d > 0.0
        if is_pos:
            positive_count += 1
        sleeve_stats[rid] = {
            "weight": float(w_vec[i]),
            "holdout_net_sharpe_daily": float(sr_d),
            "holdout_max_dd_pct": float(dd_d),
            "positive": bool(is_pos),
        }
        vectors.append(arr)

    mat = np.column_stack(vectors)
    port_daily = mat @ w_vec
    port_sd = float(np.std(port_daily, ddof=1))
    holdout_sr = (float(np.mean(port_daily)) / port_sd * math.sqrt(bpy)) if port_sd > 1e-12 else 0.0
    _, holdout_dd = _cvar_95_and_max_dd(port_daily)
    ratio = float(holdout_sr / max(val_sr, 1e-6))
    positive_frac = float(positive_count / len(run_ids))

    checks = {
        "holdout_sharpe": bool(holdout_sr > float(sr_floor)),
        "val_to_holdout_ratio": bool(ratio >= float(ratio_floor)),
        "holdout_max_dd": bool(holdout_dd <= float(max_dd_cap)),
        "positive_sleeve_frac": bool(positive_frac >= float(min_positive_sleeve_frac) - 1e-12),
    }
    failed_checks = [name for name, ok in checks.items() if not ok]
    numeric_pass = not failed_checks
    promoted = bool(numeric_pass and not promotion_capped)
    if not numeric_pass:
        verdict = REJECTED_ON_HOLDOUT
    elif promotion_capped:
        verdict = PROXY_HOLDOUT_PASS
    else:
        verdict = PROMOTED

    return {
        "portfolio_daily_returns": port_daily,
        "holdout_shared_days": int(expected_len or 0),
        "holdout_net_sharpe_daily": float(holdout_sr),
        "holdout_max_dd_pct": float(holdout_dd),
        "val_to_holdout_ratio": ratio,
        "positive_sleeve_count": int(positive_count),
        "positive_sleeve_frac": positive_frac,
        "checks": checks,
        "failed_checks": failed_checks,
        "numeric_pass": numeric_pass,
        "promotion_capped": bool(promotion_capped),
        "promoted": promoted,
        "verdict": verdict,
        "sleeve_stats": sleeve_stats,
    }
