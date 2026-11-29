"""Causal FX cross-sectional 1-bar reversal strategy extracted from Obsidian vault.

Source:
  raw/clippings/FX Alpha Deep Dive What Works Across Daily 30 Minute and 5 Minute.md:32-58
"""

from __future__ import annotations

import math
from collections import deque
from typing import Any

from ml4t.backtest import Strategy
from ml4t.backtest.execution.rebalancer import RebalanceConfig, TargetWeightExecutor
from pydantic import Field

from warden.contracts import EvaluationContract
from warden.params_model import ParamsModel

portfolio_coupled = True


class FxCsReversalParams(ParamsModel):
    """Parameters for cross-sectional FX reversal."""

    top_k: int = Field(default=2, ge=1, le=10)
    lookback_bars: int = Field(default=1, ge=1, le=24)
    max_gross_leverage: float = Field(default=0.80, gt=0.0, le=2.0)


params_model = FxCsReversalParams


def validate_params(params: dict[str, Any]) -> FxCsReversalParams:
    declared = {k: v for k, v in params.items() if k in FxCsReversalParams.model_fields}
    return FxCsReversalParams.model_validate(declared)


def required_symbols(params: dict[str, Any]) -> list[str] | None:
    syms = params.get("target_symbols")
    return [str(s) for s in syms] if syms else None


class CausalFxCsReversalStrategy(Strategy):
    """Equal-weight long biggest losers / short biggest winners cross-sectional FX reversal."""

    def __init__(self, *, top_k: int = 2, lookback_bars: int = 1, max_gross_leverage: float = 1.0) -> None:
        self._top_k = int(top_k)
        self._lookback_bars = int(lookback_bars)
        self._max_gross_leverage = float(max_gross_leverage)
        self._history: dict[str, deque[float]] = {}
        self._executor = TargetWeightExecutor(
            RebalanceConfig(
                allow_short=True,
                allow_fractional=True,
                max_single_weight=0.5,
                max_gross_leverage=self._max_gross_leverage,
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
        returns: list[tuple[float, str]] = []
        for asset, bar in sorted(data.items()):
            px = float(bar["close"])
            if not math.isfinite(px) or px <= 0.0:
                continue
            hist = self._history.get(asset)
            if hist is None:
                hist = deque(maxlen=self._lookback_bars + 1)
                self._history[asset] = hist
            hist.append(px)
            if len(hist) == self._lookback_bars + 1 and hist[0] > 0.0:
                returns.append(((px - hist[0]) / hist[0], asset))

        held = {a: p.quantity for a, p in broker.get_positions().items() if p.quantity != 0}
        if len(returns) < 2:
            return

        returns.sort(key=lambda item: (item[0], item[1]))
        k = min(self._top_k, len(returns) // 2)
        if k < 1:
            return

        leg_weight = min(0.5, (0.5 * self._max_gross_leverage) / k)
        targets: dict[str, float] = {asset: 0.0 for asset in data}
        for _, asset in returns[:k]:
            targets[asset] = leg_weight
        for _, asset in returns[-k:]:
            targets[asset] = -leg_weight

        if targets or held:
            self._executor.execute(targets, data, broker, timestamp=timestamp)


def configure_strategy(contract: EvaluationContract, params: dict[str, Any]) -> Strategy:
    """Instantiate CausalFxCsReversalStrategy for Engine simulation."""
    _ = contract
    tuned = validate_params(params)
    return CausalFxCsReversalStrategy(
        top_k=tuned.top_k,
        lookback_bars=tuned.lookback_bars,
        max_gross_leverage=tuned.max_gross_leverage,
    )
