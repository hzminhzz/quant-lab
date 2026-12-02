"""Prefix-invariance leakage prover, fold isolation, and feature cache."""

from __future__ import annotations

from bisect import bisect_left
from collections.abc import Sequence
from datetime import date, datetime, timedelta
from decimal import Decimal
from itertools import pairwise
from typing import Any, Protocol

import numpy as np
import polars as pl

from warden.contracts import FREQUENCY_BAR_DURATION, EvaluationContract, canonical_json


class LookaheadLeakageError(ValueError): pass
class CrossAssetLeakageError(ValueError): pass


class FeaturePipelineProtocol(Protocol):
    def compute(self, bars_df: pl.DataFrame, contract: EvaluationContract, /) -> pl.DataFrame:
        ...


class WalkForwardModelProtocol(Protocol):
    def fit_predict_fold(self, train_df: pl.DataFrame, val_features_df: pl.DataFrame, feature_cols: Sequence[str], label_col: str, seed: int = 42) -> pl.DataFrame:
        ...


def purged_walk_forward_splits(n_timestamps: int, n_folds: int, min_train_timestamps: int, label_horizon: int, embargo: int, execution_delay: int = 0) -> list[tuple[np.ndarray, np.ndarray]]:
    """Purged/embargoed folds over the *complete* information span of a forward label.

    A training label observed at t is only realised at t + execution_delay + label_horizon,
    so the span purged here is label_horizon + execution_delay. Passing them separately makes
    the earlier off-by-delay behaviour impossible to reintroduce silently.
    """
    span = label_horizon + execution_delay
    test_size = (n_timestamps - min_train_timestamps) // n_folds
    if test_size <= 0:
        raise ValueError("Insufficient timestamps for requested folds.")
    splits = []
    for fold in range(n_folds):
        t_start = min_train_timestamps + fold * test_size
        t_end = t_start + test_size if fold < n_folds - 1 else n_timestamps
        train_end = max(0, t_start - span - embargo)
        train_idx, test_idx = np.arange(0, train_end, dtype=np.int64), np.arange(t_start, t_end, dtype=np.int64)
        if len(train_idx) > 0 and train_idx[-1] + span + embargo > test_idx[0]:
            raise LookaheadLeakageError("Purged train set overlaps test set label horizon")
        splits.append((train_idx, test_idx))
    return splits


def compute_open_forward_label(open_mat: np.ndarray, delay: int, horizon: int) -> np.ndarray:
    """Causal open-to-open forward cross-sectionally demeaned returns matching runner execution.

    Label at t enters at Open[t+delay] and exits at Open[t+delay+horizon]: no close-to-open
    gap before the fill, and no second lag on top of the evaluator's execution delay.
    """
    n_bars, n_assets = open_mat.shape
    forward_label = np.zeros((n_bars, n_assets), dtype=float)
    max_t = n_bars - delay - horizon
    for t in range(max_t):
        entry_open = open_mat[t + delay]
        exit_open = open_mat[t + delay + horizon]
        fwd = np.divide(exit_open - entry_open, entry_open, out=np.zeros_like(entry_open), where=entry_open > 0)
        forward_label[t] = fwd - np.mean(fwd)
    return forward_label

def _default_cut_indices(timestamps: Sequence[Any], contract: EvaluationContract) -> list[int]:
    """Contract-anchored cut points: mid-train and three points across validation.

    Anchoring on ``val_start``/``val_end`` rather than panel quartiles keeps the
    sample inside the window that actually contains predictions: on a long panel
    whose ``val_start`` sits past 75% of the timeline, quartile cuts would all be
    training rows and a validation-only leak would pass.
    """
    n = len(timestamps)
    v_start = bisect_left(timestamps, contract.val_start)
    v_stop = bisect_left(timestamps, contract.val_end)
    if v_stop <= v_start:
        # The contract window is absent from this panel: fall back to its second half.
        v_start, v_stop = n // 2, n
    train_start = bisect_left(timestamps, contract.train_start)
    train_start = min(max(train_start, 0), v_start)
    mid_train = train_start + (v_start - train_start) // 2
    span = v_stop - v_start
    cuts = {mid_train, v_start, v_start + span // 3, v_start + (2 * span) // 3}
    return sorted({c for c in cuts if 1 <= c < n})


def verify_prefix_invariance(pipeline: FeaturePipelineProtocol, bars_df: pl.DataFrame, contract: EvaluationContract, cut_idx: int | None = None) -> None:
    """Sampled leakage detection at contract-anchored cut points, tolerance 1e-10.

    Default cuts are mid-train, ``val_start`` and one-third/two-thirds of the way
    through validation. This is adversarial sampling, not a formal proof: a feature
    that only differs after the last cut point is not detected. Deterministic
    fixtures cover boundary, global-normalisation, future-ratio and null-mask
    classes; new classes need new tests.

    A pipeline whose *feature* is a strategy execution can carry a
    ``prefix_proof`` (see ``warden.evaluation.PrefixInvarianceProof``) issued by
    the kernel proof for the exact panel/contract/params/code closure.  That proof
    compares the same values at two cut points and their ``val_start`` checkpoints,
    on panels it executed itself, so it satisfies this gate without re-running the
    strategy for every sampled cut point.  Only a proof the evaluator issued and
    enrolled is accepted (``warden.evaluation.trusted_prefix_proof``): a
    ``prefix_proof`` attribute supplied by a strategy module — including a
    look-alike object with a permissive ``covers`` — is ignored and the full
    sampled check runs exactly as before.
    """
    from warden.evaluation import trusted_prefix_proof

    if trusted_prefix_proof(pipeline, bars_df, contract) is not None:
        return
    timestamps = sorted(bars_df["timestamp"].unique().to_list())
    if len(timestamps) < 20:
        raise ValueError("Insufficient distinct timestamps")
    cut_indices = [cut_idx] if cut_idx is not None else _default_cut_indices(timestamps, contract)

    for c_idx in cut_indices:
        t0 = timestamps[c_idx]
        feat_trunc = pipeline.compute(bars_df.filter(pl.col("timestamp") <= t0), contract).sort("timestamp", "asset")
        # Every non-key numeric column (OHLCV/quotes/volume/optional funding) is
        # shocked with a per-timestamp varying factor, so future ratios stay visible.
        feat_pert = pipeline.compute(_apply_future_shock(bars_df, t0), contract).sort("timestamp", "asset").filter(pl.col("timestamp") <= t0)
        feat_full_pref = pipeline.compute(bars_df, contract).sort("timestamp", "asset").filter(pl.col("timestamp") <= t0)

        col_union = set(feat_trunc.columns) | set(feat_pert.columns) | set(feat_full_pref.columns)
        for col in [c for c in sorted(col_union) if c not in _KEY_COLUMNS]:
            if col not in feat_trunc.columns or col not in feat_pert.columns or col not in feat_full_pref.columns:
                raise LookaheadLeakageError(f"Missing column '{col}' across prefix-invariance comparison frames")
            t_s, p_s, f_s = feat_trunc[col], feat_pert[col], feat_full_pref[col]
            null_diff = (t_s.is_null() != p_s.is_null()) | (t_s.is_null() != f_s.is_null())
            if null_diff.any():
                ts = feat_trunc.filter(null_diff)["timestamp"].min()
                raise LookaheadLeakageError(f"Lookahead leakage in null mask of column '{col}' at timestamp {ts}")
            v_t, v_p, v_f = t_s.drop_nulls().to_numpy(), p_s.drop_nulls().to_numpy(), f_s.drop_nulls().to_numpy()
            if len(v_t) != len(v_p) or len(v_t) != len(v_f):
                raise LookaheadLeakageError(
                    f"Lookahead leakage changed row count of column '{col}' "
                    f"({len(v_t)} vs {len(v_p)} vs {len(v_f)})"
                )
            close_tp = np.isclose(v_t, v_p, rtol=1e-10, atol=1e-10, equal_nan=True)
            close_tf = np.isclose(v_t, v_f, rtol=1e-10, atol=1e-10, equal_nan=True)
            if not (close_tp.all() and close_tf.all()):
                ts = feat_trunc.filter(~pl.col(col).is_null())["timestamp"][int(np.argmax(~close_tp))]
                raise LookaheadLeakageError(f"Lookahead leakage in values of column '{col}' at timestamp {ts}")

def verify_asset_independence(pipeline: FeaturePipelineProtocol, bars_df: pl.DataFrame, contract: EvaluationContract, target_asset: str | None = None) -> None:
    assets = bars_df["asset"].unique().to_list()
    if len(assets) < 2:
        return
    shock = assets[0] if target_asset is None else target_asset
    others = [a for a in assets if a != shock]
    f1 = pipeline.compute(bars_df, contract).filter(pl.col("asset").is_in(others)).sort("timestamp", "asset")
    f2 = pipeline.compute(bars_df.with_columns(pl.when(pl.col("asset") == shock).then(pl.col("close") * 2.0).otherwise(pl.col("close")).alias("close")), contract).filter(pl.col("asset").is_in(others)).sort("timestamp", "asset")
    for col in [c for c in f1.columns if c not in {"timestamp", "asset"}]:
        if not np.allclose(f1[col].drop_nulls().to_numpy(), f2[col].drop_nulls().to_numpy(), rtol=1e-10, atol=1e-10):
            raise CrossAssetLeakageError(f"Cross-asset leakage detected in column '{col}' when shocking '{shock}'")


def _resolve_bar_duration(
    train_df: pl.DataFrame,
    val_df: pl.DataFrame,
    contract: EvaluationContract | None,
    frequency: str | None,
    bar_duration: timedelta | None,
) -> tuple[timedelta, str]:
    if bar_duration is not None:
        if bar_duration <= timedelta(0):
            raise ValueError("bar_duration must be positive")
        return bar_duration, "explicit"
    if frequency is not None and contract is not None and frequency != contract.frequency:
        raise ValueError(
            f"frequency '{frequency}' conflicts with contract frequency '{contract.frequency}'"
        )
    freq = frequency if frequency is not None else (contract.frequency if contract is not None else None)
    if freq is not None:
        if freq not in FREQUENCY_BAR_DURATION:
            raise ValueError(f"Unsupported frequency '{freq}'")
        return FREQUENCY_BAR_DURATION[freq], freq
    train_ts = sorted(set(train_df["timestamp"].to_list()))
    val_ts = sorted(set(val_df["timestamp"].to_list()))
    deltas = [b - a for ts_list in (train_ts, val_ts) for a, b in pairwise(ts_list) if b > a]
    if not deltas:
        raise ValueError(
            "Cannot infer bar duration from single-timestamp splits without contract, frequency, or bar_duration"
        )
    return min(deltas), "inferred"


def _check_ordered_boundary(train_df: pl.DataFrame, val_df: pl.DataFrame, col: str, label: str):
    max_train = train_df[col].max()
    min_val = val_df[col].min()
    if max_train is None or min_val is None:
        raise LookaheadLeakageError(f"Null {label} values in '{col}'")
    if isinstance(max_train, (int, float, Decimal)) and isinstance(min_val, (int, float, Decimal)):
        overlap = max_train >= min_val
    elif isinstance(max_train, date) and isinstance(min_val, date):
        overlap = max_train >= min_val
    elif isinstance(max_train, str) and isinstance(min_val, str):
        overlap = max_train >= min_val
    elif isinstance(max_train, timedelta) and isinstance(min_val, timedelta):
        overlap = max_train >= min_val
    else:
        raise LookaheadLeakageError(f"Incompatible {label} boundary types in '{col}'")
    if overlap:
        raise LookaheadLeakageError(
            f"{label} overlap on '{col}': train max ({max_train}) >= val min ({min_val})"
        )
    return max_train, min_val


def verify_fold_isolation(
    model: WalkForwardModelProtocol,
    train_df: pl.DataFrame,
    val_df: pl.DataFrame,
    feature_cols: Sequence[str],
    label_col: str,
    label_horizon_bars: int | None = None,
    embargo_bars: int | None = None,
    seed: int = 42,
    contract: EvaluationContract | None = None,
    frequency: str | None = None,
    bar_duration: timedelta | None = None,
    panel_timestamps: Sequence | pl.Series | None = None,
    session_col: str | None = None,
) -> pl.DataFrame:
    if train_df.is_empty() or val_df.is_empty():
        raise LookaheadLeakageError("Train and validation DataFrames must be non-empty")
    horizon = (
        contract.label_horizon_bars
        if label_horizon_bars is None and contract is not None
        else (0 if label_horizon_bars is None else label_horizon_bars)
    )
    embargo = (
        contract.embargo_bars
        if embargo_bars is None and contract is not None
        else (0 if embargo_bars is None else embargo_bars)
    )
    if horizon < 0 or embargo < 0:
        raise ValueError("label_horizon_bars and embargo_bars must be non-negative")

    max_train_ts, min_val_ts = _check_ordered_boundary(train_df, val_df, "timestamp", "Timestamp")

    if session_col is not None:
        if session_col not in train_df.columns or session_col not in val_df.columns:
            raise ValueError(f"session_col '{session_col}' missing from train_df or val_df")
        _check_ordered_boundary(train_df, val_df, session_col, "Session")

    required_gap = horizon + embargo
    if required_gap > 0:
        if panel_timestamps is not None:
            ts_seq = panel_timestamps.to_list() if isinstance(panel_timestamps, pl.Series) else list(panel_timestamps)
            unique_ts = sorted(set(ts_seq))
            train_idx = bisect_left(unique_ts, max_train_ts)
            val_idx = bisect_left(unique_ts, min_val_ts)
            if (
                train_idx >= len(unique_ts)
                or unique_ts[train_idx] != max_train_ts
                or val_idx >= len(unique_ts)
                or unique_ts[val_idx] != min_val_ts
            ):
                raise ValueError(
                    f"Split boundaries ({max_train_ts}, {min_val_ts}) must exist in panel_timestamps"
                )
            bar_gap = val_idx - train_idx
            if bar_gap < required_gap:
                raise LookaheadLeakageError(
                    f"Fold purge/embargo violation: bar gap {bar_gap} < {required_gap} bars"
                )
        elif isinstance(max_train_ts, (int, float)) and not isinstance(max_train_ts, bool):
            if max_train_ts + required_gap > min_val_ts:
                raise LookaheadLeakageError(
                    f"Fold purge/embargo violation: max_train ({max_train_ts}) + {required_gap} > min_val ({min_val_ts})"
                )
        elif isinstance(max_train_ts, (datetime, date)):
            step, label = _resolve_bar_duration(train_df, val_df, contract, frequency, bar_duration)
            if (min_val_ts - max_train_ts) < step * required_gap:
                raise LookaheadLeakageError(
                    f"Fold purge/embargo violation ({label}): gap {min_val_ts - max_train_ts} < {step * required_gap} ({required_gap} bars)"
                )
        else:
            raise TypeError(f"Unsupported timestamp type: {type(max_train_ts).__name__}")

    drop_cols = [c for c in val_df.columns if c == label_col or any(k in c.lower() for k in ("label", "target", "forward", "fut_"))]
    val_feat = val_df.drop(drop_cols)
    preds = model.fit_predict_fold(train_df=train_df, val_features_df=val_feat, feature_cols=feature_cols, label_col=label_col, seed=seed)
    if not {"timestamp", "asset", "prediction_value"}.issubset(set(preds.columns)):
        raise ValueError("Model output missing prediction_value columns")
    return preds


_KEY_COLUMNS = frozenset({"timestamp", "asset", "symbol"})
_FLOAT_SHOCK_BASE = 1.5


def _apply_future_shock(bars_df: pl.DataFrame, cutoff_ts: Any) -> pl.DataFrame:
    """Perturb every non-key numeric column after ``cutoff_ts``.

    Covers OHLCV, quote columns (``bid``/``ask``/``quote_volume``) and any optional
    numeric column such as ``funding_rate``. Columns absent from the panel are
    skipped, so a panel without ``funding_rate`` verifies cleanly. Every float
    column shares one per-timestamp multiplier (integer columns share one additive
    delta) so bar-level invariants such as ``high >= low`` and ``bid <= ask`` hold;
    the multiplier varies by timestamp so future-delayed reads still change.
    """
    epoch = pl.col("timestamp").dt.epoch("s")
    future = pl.col("timestamp") > cutoff_ts
    float_factor = _FLOAT_SHOCK_BASE + (epoch % 97) * 0.005 + 0.10
    integer_delta = 1 + (epoch % 97)
    columns: list[pl.Expr] = []
    for name, dtype in bars_df.schema.items():
        if name in _KEY_COLUMNS or not dtype.is_numeric():
            continue
        if dtype.is_integer():
            columns.append(
                pl.when(future).then(pl.col(name) + integer_delta).otherwise(pl.col(name)).alias(name)
            )
        else:
            columns.append(
                pl.when(future)
                .then(pl.col(name) * float_factor)
                .otherwise(pl.col(name))
                .alias(name)
            )
    return bars_df.with_columns(columns)


def _assert_preds_close(
    left: pl.DataFrame, right: pl.DataFrame, message: str
) -> None:
    if left.height != right.height or not np.allclose(
        left["prediction_value"].to_numpy(),
        right["prediction_value"].to_numpy(),
        rtol=1e-9,
        atol=1e-9,
        equal_nan=True,
    ):
        raise LookaheadLeakageError(message)
    if (
        "target_weight" in left.columns
        and "target_weight" in right.columns
        and not np.allclose(
            left["target_weight"].to_numpy(),
            right["target_weight"].to_numpy(),
            rtol=1e-9,
            atol=1e-9,
            equal_nan=True,
        )
    ):
        raise LookaheadLeakageError(f"{message} (target_weight)")


def verify_model_prefix_invariance(
    mod: Any,
    bars_df: pl.DataFrame,
    contract: EvaluationContract,
    params: dict[str, Any] | None = None,
) -> None:
    """Prove prefix invariance on both pipeline features and CausalModelStrategy fold predictions."""
    import bisect

    from warden.protocols import (
        iter_causal_model_folds,
        prepare_causal_model_dataset,
        resolve_protocol_target,
        run_causal_model_strategy,
    )

    target = resolve_protocol_target(mod)
    norm_df = (
        bars_df.rename({"symbol": "asset"})
        if "symbol" in bars_df.columns and "asset" not in bars_df.columns
        else bars_df
    ).sort("timestamp", "asset")

    verify_prefix_invariance(target.pipeline, norm_df, contract)

    ts = sorted(norm_df["timestamp"].unique().to_list())
    assets = sorted(norm_df["asset"].unique().to_list())
    v_start = bisect.bisect_left(ts, contract.val_start)
    v_stop = bisect.bisect_left(ts, contract.val_end)
    if v_stop <= v_start + 4:
        v_start = max(16, len(ts) // 3)
        v_stop = len(ts)
    v_slice = slice(v_start, v_stop)

    full_out = run_causal_model_strategy(mod, norm_df, contract, ts, assets, v_slice, dict(params or {}))
    full_preds = full_out["predictions"].sort("timestamp", "asset")

    val_ts = ts[v_start:v_stop]
    cut_points = [val_ts[len(val_ts) // 3], val_ts[(2 * len(val_ts)) // 3]]
    for t0 in cut_points:
        pert_df = _apply_future_shock(norm_df, t0)
        pert_out = run_causal_model_strategy(mod, pert_df, contract, ts, assets, v_slice, dict(params or {}))
        pert_preds = pert_out["predictions"].sort("timestamp", "asset")

        f_pref = full_preds.filter(pl.col("timestamp") <= t0).sort("timestamp", "asset")
        p_pref = pert_preds.filter(pl.col("timestamp") <= t0).sort("timestamp", "asset")
        if f_pref.height != p_pref.height:
            raise LookaheadLeakageError(
                f"Model prediction row count changed at cutoff {t0} under future perturbation"
            )
        if f_pref.height > 0:
            _assert_preds_close(
                f_pref,
                p_pref,
                f"Lookahead leakage in model predictions before cutoff {t0}",
            )

    # Also test estimator invariance when future validation rows are truncated within a fold.
    # Every fold is exercised: a leak planted only in a later fold must not hide behind fold 0.
    _, model_df, _, feature_cols, valid_train_mask = prepare_causal_model_dataset(
        mod, norm_df, contract, ts
    )
    estimator = target.build_estimator(dict(params or {}))
    for fold_index, (train_df, val_feat) in enumerate(iter_causal_model_folds(
        model_df, feature_cols, valid_train_mask, ts, contract, v_start, v_stop
    )):
        fold_ts = sorted(val_feat["timestamp"].unique().to_list())
        if len(fold_ts) < 4:
            continue
        t_mid = fold_ts[len(fold_ts) // 2]
        p_full = estimator.fit_predict_fold(train_df, val_feat, feature_cols, "forward_label", seed=42).filter(pl.col("timestamp") <= t_mid).sort("timestamp", "asset")
        p_trunc = estimator.fit_predict_fold(train_df, val_feat.filter(pl.col("timestamp") <= t_mid), feature_cols, "forward_label", seed=42).sort("timestamp", "asset")
        _assert_preds_close(
            p_full,
            p_trunc,
            f"Model fit_predict_fold predictions at <= {t_mid} depend on future validation rows (fold {fold_index})",
        )


def _fills_signature(fills: Sequence[Any], cutoff_ts: Any) -> list[tuple[Any, str, str, float]]:
    return [
        (f.timestamp, str(f.asset), str(getattr(f.side, "value", f.side)), round(float(f.quantity), 8))
        for f in fills
        if f.timestamp <= cutoff_ts
    ]


def verify_rules_strategy_prefix_invariance(
    mod: Any,
    bars_df: pl.DataFrame,
    contract: EvaluationContract,
    params: dict[str, Any] | None = None,
    *,
    policy_cfg: dict[str, Any] | None = None,
    kernel: Any | None = None,
    code_sha256: str | None = None,
) -> Any:
    """Prove prefix invariance on a CausalRulesStrategy's Engine fills *and* tape.

    One ``EvaluationKernel`` session executes the full panel once; each cut point
    then executes exactly two derived panels (truncated, future-shocked).  The
    position tape those runs produce is the same object the feature cache stores,
    so the fill-level proof and the feature-level proof share every execution
    instead of re-running the strategy for each.  Checkpoints include
    ``val_start`` and the cut itself, both compared for truncation and for a
    shocked future.

    Returns a :class:`warden.evaluation.PrefixInvarianceProof` bound to this exact
    panel, contract, parameter block, execution policy and strategy code closure.
    The proof is enrolled in the evaluator's issuance ledger, which is the only
    way ``verify_prefix_invariance`` will ever reuse it.

    ``policy_cfg`` is accepted for call-site compatibility only: the execution
    policy is contract-owned (``extract_execution_policy`` ignores an experiment
    config or parameter block), so the kernel derives the one canonical policy.
    """
    import bisect
    import tempfile
    from dataclasses import replace as dc_replace
    from pathlib import Path

    from warden.evaluation import (
        EvaluationKernel,
        PrefixInvarianceProof,
        checkpoint_label,
        evidence_digest,
        normalise_panel,
        panel_digest,
        policy_payload,
        register_prefix_proof,
    )

    norm_df = normalise_panel(bars_df)
    ts = sorted(norm_df["timestamp"].unique().to_list())
    assets = sorted(norm_df["asset"].unique().to_list())
    if len(ts) < 20:
        raise ValueError("Insufficient distinct timestamps for prefix-invariance verification")

    v_start = bisect.bisect_left(ts, contract.val_start)
    v_stop = bisect.bisect_left(ts, contract.val_end)
    if v_stop <= v_start + 6:
        v_start = max(4, len(ts) // 4)
        v_stop = len(ts)

    kernel = kernel if kernel is not None else EvaluationKernel()
    policy = kernel.policy_for(contract)
    execution_params = dict(params or {})
    full_tape = kernel.run_rules(
        mod, norm_df, ts, assets, contract, slice(0, len(ts)), execution_params, policy=policy
    )

    span = v_stop - v_start
    cut_indices = sorted({v_start + max(4, span // 3), v_start + max(5, (2 * span) // 3)})
    checkpoints: list[str] = []
    evidence: list[tuple[str, str]] = []
    with tempfile.TemporaryDirectory() as tmp_dir:
        tmp_root = Path(tmp_dir)
        for idx, c_idx in enumerate(cut_indices):
            if c_idx >= v_stop:
                continue
            t0 = ts[c_idx]
            n_prefix = c_idx + 1
            trunc_df = norm_df.filter(pl.col("timestamp") <= t0)
            trunc_pq = tmp_root / f"trunc_{idx}.parquet"
            trunc_df.write_parquet(trunc_pq)
            trunc_contract = dc_replace(contract, exploratory_data_path=str(trunc_pq))
            trunc_tape = kernel.run_rules(
                mod,
                trunc_df,
                ts[:n_prefix],
                assets,
                trunc_contract,
                slice(0, n_prefix),
                execution_params,
                policy=policy,
            )

            pert_df = _apply_future_shock(norm_df, t0)
            pert_pq = tmp_root / f"pert_{idx}.parquet"
            pert_df.write_parquet(pert_pq)
            pert_contract = dc_replace(contract, exploratory_data_path=str(pert_pq))
            pert_tape = kernel.run_rules(
                mod,
                pert_df,
                ts,
                assets,
                pert_contract,
                slice(0, len(ts)),
                execution_params,
                policy=policy,
            )

            full_sigs = _fills_signature(full_tape.backtest_result.fills, t0)
            trunc_sigs = _fills_signature(trunc_tape.backtest_result.fills, t0)
            pert_sigs = _fills_signature(pert_tape.backtest_result.fills, t0)
            if full_sigs != trunc_sigs or full_sigs != pert_sigs:
                raise LookaheadLeakageError(
                    f"Lookahead leakage detected in CausalRulesStrategy fills at cutoff {t0}"
                )
            if not np.allclose(
                full_tape.positions[:n_prefix], trunc_tape.positions, rtol=1e-8, atol=1e-8
            ) or not np.allclose(
                full_tape.positions[:n_prefix], pert_tape.positions[:n_prefix], rtol=1e-8, atol=1e-8
            ):
                raise LookaheadLeakageError(
                    f"Lookahead leakage detected in CausalRulesStrategy positions at cutoff {t0}"
                )

            # Both checkpoints are free: they re-use the two runs above.
            for stamp_idx in sorted({min(v_start, c_idx), c_idx}):
                stamp = ts[stamp_idx]
                upto = stamp_idx + 1
                if not np.allclose(
                    full_tape.positions[:upto],
                    pert_tape.positions[:upto],
                    rtol=1e-8,
                    atol=1e-8,
                ):
                    raise LookaheadLeakageError(
                        "Lookahead leakage detected in CausalRulesStrategy tape "
                        f"before checkpoint {stamp}"
                    )
                label = checkpoint_label(stamp)
                if label in checkpoints:
                    continue
                checkpoints.append(label)
                evidence.append(
                    (
                        label,
                        evidence_digest(
                            full_tape.positions[:upto],
                            trunc_tape.positions[: min(upto, n_prefix)],
                            pert_tape.positions[:upto],
                        ),
                    )
                )

    return register_prefix_proof(PrefixInvarianceProof(
        protocol="causal_rules",
        panel_sha256=panel_digest(norm_df),
        contract_spec_hash=contract.spec_hash(),
        params_json=canonical_json(execution_params),
        policy_json=policy_payload(policy),
        checkpoints=tuple(checkpoints),
        evidence=tuple(evidence),
        engine_runs=int(getattr(kernel, "engine_runs", 0)),
        strategy_sha256=str(code_sha256 or ""),
    ))


def verify_rules_strategy_asset_independence(
    mod: Any,
    bars_df: pl.DataFrame,
    contract: EvaluationContract,
    params: dict[str, Any] | None = None,
    target_asset: str | None = None,
    *,
    policy_cfg: dict[str, Any] | None = None,
    kernel: Any | None = None,
) -> None:
    """Verify per-asset rules strategies do not leak signals/orders across assets."""
    import bisect

    from warden.evaluation import EvaluationKernel, normalise_panel
    from warden.protocols import resolve_protocol_target

    target = resolve_protocol_target(mod)
    if getattr(mod, "cross_sectional", False) or getattr(mod, "portfolio_coupled", False) or getattr(target, "cross_sectional", False) or getattr(target, "portfolio_coupled", False):
        return

    kernel = kernel if kernel is not None else EvaluationKernel()

    norm_df = normalise_panel(bars_df)
    if hasattr(mod, "per_asset_pipeline") and callable(getattr(mod.per_asset_pipeline, "compute", None)):
        verify_asset_independence(mod.per_asset_pipeline, norm_df, contract, target_asset=target_asset)

    assets = sorted(norm_df["asset"].unique().to_list())
    if len(assets) < 2:
        return
    shock_asset = assets[0] if target_asset is None else target_asset
    ts = sorted(norm_df["timestamp"].unique().to_list())
    v_start = bisect.bisect_left(ts, contract.val_start)
    v_stop = bisect.bisect_left(ts, contract.val_end)
    if v_stop <= v_start + 4:
        v_start = max(4, len(ts) // 4)
        v_stop = len(ts)

    policy = kernel.policy_for(contract)
    execution_params = dict(params or {})
    # Same panel/contract/params as the prefix proof: this is a memo hit, not a run.
    base_tape = kernel.run_rules(
        mod, norm_df, ts, assets, contract, slice(0, len(ts)), execution_params, policy=policy
    )
    shocked_df = norm_df.with_columns(
        [
            pl.when(pl.col("asset") == shock_asset).then(pl.col(c) * 2.0).otherwise(pl.col(c)).alias(c)
            for c in ("open", "high", "low", "close")
            if c in norm_df.columns
        ]
    )
    shock_tape = kernel.run_rules(
        mod, shocked_df, ts, assets, contract, slice(0, len(ts)), execution_params, policy=policy
    )

    for j, asset in enumerate(assets):
        if asset == shock_asset:
            continue
        if not np.allclose(
            base_tape.positions[v_start:v_stop, j],
            shock_tape.positions[v_start:v_stop, j],
            rtol=1e-4,
            atol=1e-4,
        ):
            raise CrossAssetLeakageError(
                f"Cross-asset leakage detected in '{asset}' when shocking '{shock_asset}'"
            )


from warden_evidence.feature_cache import compute_and_cache_features  # noqa: F401
