"""Declarative Signal -> Allocation base classes on top of ml4t.backtest DataFeed.

Lets strategy authors express alpha as a pure Polars / ml4t.engineer signal expression
(via ``score_expr``, ``signal_expr``, or ``compute_signals``) while Warden owns
``DataFeed(prices_df, signals_df)``, ``TargetWeightExecutor``, cash-headroom capping,
and ``CausalRulesStrategy`` protocol proofs.
"""

from __future__ import annotations

import math
from collections.abc import Callable
from typing import Any

import polars as pl
from ml4t.backtest import Strategy
from ml4t.backtest.execution.rebalancer import RebalanceConfig, TargetWeightExecutor

from warden.contracts import EvaluationContract

__all__ = [
    "EventSignalStrategy",
    "SignalStrategyBase",
    "TopKSignalStrategy",
    "safe_gross_cap",
]


def safe_gross_cap(contract: EvaluationContract, requested: float = 0.95) -> float:
    """Clamp requested gross exposure inside the contract's cash-fundable ceiling."""
    req = float(requested)
    if not math.isfinite(req) or req <= 0.0:
        raise ValueError(f"requested gross cap must be finite positive, got {requested!r}")
    if contract.governance.allow_leverage:
        return min(req, float(contract.governance.max_gross_leverage))
    ceiling = 1.0 / (1.0 + 2.0 * contract.total_one_way_cost_decimal())
    return min(req, max(0.05, ceiling - 1e-3))


class _SignalRuntime(Strategy):
    compute_signals: Callable[[pl.DataFrame], pl.DataFrame]


class SignalStrategyBase:
    """Base adapter satisfying ``CausalRulesStrategy`` with DataFeed ``signals_df``."""

    def required_symbols(self, params: dict[str, Any]) -> list[str] | None:
        syms = params.get("target_symbols")
        return [str(s) for s in syms] if syms else None

    def signal_expr(self, params: dict[str, Any]) -> pl.Expr:
        """Override in subclasses to return a Polars ``signal`` expression."""
        score_fn = getattr(self, "score_expr", None)
        if callable(score_fn):
            return score_fn(params)
        raise NotImplementedError("Override signal_expr(), score_expr(), or compute_signals()")

    def compute_signals(self, df: pl.DataFrame, params: dict[str, Any]) -> pl.DataFrame:
        """Compute ``(timestamp, asset, signal)`` from a causal panel slice."""
        expr = self.signal_expr(params).cast(pl.Float64).alias("signal")
        return (
            df.sort("asset", "timestamp")
            .with_columns(expr)
            .select(["timestamp", "asset", "signal"])
            .sort("timestamp", "asset")
        )

    def _build_runtime(self, contract: EvaluationContract, params: dict[str, Any]) -> _SignalRuntime:
        raise NotImplementedError

    def configure_strategy(self, contract: EvaluationContract, params: dict[str, Any]) -> Strategy:
        runtime = self._build_runtime(contract, params)
        frozen_params = dict(params)
        outer = self
        runtime.compute_signals = lambda feed_df: outer.compute_signals(feed_df, frozen_params)
        return runtime


class _TopKRuntime(_SignalRuntime):
    def __init__(self, *, top_k: int, cadence_bars: int, max_gross: float) -> None:
        self._top_k = int(top_k)
        self._cadence = int(cadence_bars)
        self._max_gross = float(max_gross)
        self._bars_since_rebal: int | None = None
        self._executor = TargetWeightExecutor(
            RebalanceConfig(
                allow_short=True,
                allow_fractional=True,
                max_gross_leverage=self._max_gross,
            )
        )

    def on_data(
        self,
        timestamp: Any,
        data: dict[str, dict[str, Any]],
        context: dict[str, Any],
        broker: Any,
    ) -> None:
        _ = context
        scores: list[tuple[str, float]] = []
        for asset, bar in sorted(data.items()):
            sig = (bar.get("signals") or {}).get("signal")
            if sig is not None:
                val = float(sig)
                if math.isfinite(val):
                    scores.append((asset, val))

        if len(scores) < 2 * self._top_k:
            return

        if self._bars_since_rebal is not None and self._bars_since_rebal < self._cadence:
            self._bars_since_rebal += 1
            return

        by_long = sorted(scores, key=lambda kv: (-kv[1], kv[0]))
        by_short = sorted(scores, key=lambda kv: (kv[1], kv[0]))
        longs = {a for a, _ in by_long[: self._top_k]}
        shorts = {a for a, _ in by_short[: self._top_k]}
        leg_weight = self._max_gross / (2.0 * self._top_k)

        targets: dict[str, float] = {
            asset: (leg_weight if asset in longs else (-leg_weight if asset in shorts else 0.0))
            for asset in data
        }
        self._executor.execute(targets, data, broker, timestamp=timestamp)
        self._bars_since_rebal = 1


class TopKSignalStrategy(SignalStrategyBase):
    """Cross-sectional top-K long / bottom-K short portfolio rebalanced on fixed cadence."""

    cross_sectional: bool = True

    def score_expr(self, params: dict[str, Any]) -> pl.Expr:
        raise NotImplementedError("Override score_expr() or compute_signals()")

    def _build_runtime(self, contract: EvaluationContract, params: dict[str, Any]) -> _TopKRuntime:
        top_k = int(params.get("top_k", 2))
        cadence = int(params.get("rebalance_cadence_bars", 1))
        if top_k < 1 or cadence < 1:
            raise ValueError(f"top_k and rebalance_cadence_bars must be >= 1, got {top_k}, {cadence}")
        max_gross = safe_gross_cap(contract, float(params.get("max_gross", 0.95)))
        return _TopKRuntime(top_k=top_k, cadence_bars=cadence, max_gross=max_gross)


class _EventRuntime(_SignalRuntime):
    def __init__(self, *, hold_bars: int, weight: float, max_gross: float) -> None:
        self._hold_bars = int(hold_bars)
        self._weight_size = float(weight)
        self._state: dict[str, int] = {}
        self._age: dict[str, int] = {}
        self._weight: dict[str, float] = {}
        self._executor = TargetWeightExecutor(
            RebalanceConfig(
                allow_short=True,
                allow_fractional=True,
                max_single_weight=self._weight_size,
                max_gross_leverage=float(max_gross),
            )
        )

    def on_data(
        self,
        timestamp: Any,
        data: dict[str, dict[str, Any]],
        context: dict[str, Any],
        broker: Any,
    ) -> None:
        _ = context
        changed = False
        for asset, bar in sorted(data.items()):
            sig_raw = (bar.get("signals") or {}).get("signal")
            sig = float(sig_raw) if sig_raw is not None and math.isfinite(float(sig_raw)) else 0.0
            state = self._state.get(asset, 0)
            age = self._age.get(asset, 0)
            cur_w = self._weight.get(asset, 0.0)

            if state == 0:
                if sig > 0.0:
                    new_state, new_age, new_w = 1, 0, self._weight_size
                elif sig < 0.0:
                    new_state, new_age, new_w = -1, 0, -self._weight_size
                else:
                    new_state, new_age, new_w = 0, 0, 0.0
            else:
                age += 1
                if age >= self._hold_bars:
                    new_state, new_age, new_w = 0, 0, 0.0
                else:
                    new_state, new_age, new_w = state, age, cur_w

            if new_w != cur_w:
                changed = True
            self._state[asset] = new_state
            self._age[asset] = new_age
            self._weight[asset] = new_w

        if not changed:
            return
        targets: dict[str, float] = {
            asset: float(self._weight.get(asset, 0.0)) for asset in data
        }
        self._executor.execute(targets, data, broker, timestamp=timestamp)


class EventSignalStrategy(SignalStrategyBase):
    """Per-asset event entry (-1/0/+1 signal) with fixed-bar holding period."""

    portfolio_coupled: bool = True

    def _build_runtime(self, contract: EvaluationContract, params: dict[str, Any]) -> _EventRuntime:
        hold_bars = int(params.get("hold_bars", 4))
        weight = float(params.get("weight", 0.20))
        if hold_bars < 1 or weight <= 0.0 or weight > 1.0:
            raise ValueError(f"invalid hold_bars={hold_bars} or weight={weight}")
        max_gross = safe_gross_cap(contract, float(params.get("max_gross", 0.95)))
        return _EventRuntime(hold_bars=hold_bars, weight=weight, max_gross=max_gross)
