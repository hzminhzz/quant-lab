"""Causal Z-score mean reversion strategy extracted from Obsidian vault.

Source:
  raw/clippings/Simple Alpha Atlas What Actually Works Across Markets Daily.md:32-37,53,56,78,80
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


class AtlasZScoreMrParams(ParamsModel):
    """Parameters for rolling Z-score mean reversion."""

    lookback_bars: int = Field(default=5, ge=2, le=252)
    z_cap: float = Field(default=2.0, gt=0.0, le=5.0)
    max_gross_leverage: float = Field(default=0.70, gt=0.0, le=2.0)


params_model = AtlasZScoreMrParams


def validate_params(params: dict[str, Any]) -> AtlasZScoreMrParams:
    declared = {k: v for k, v in params.items() if k in AtlasZScoreMrParams.model_fields}
    return AtlasZScoreMrParams.model_validate(declared)


def required_symbols(params: dict[str, Any]) -> list[str] | None:
    syms = params.get("target_symbols")
    return [str(s) for s in syms] if syms else None


class CausalAtlasZScoreMrStrategy(Strategy):
    """Fade rolling close Z-score extremes (buy oversold, sell overbought)."""

    def __init__(self, *, lookback_bars: int = 5, z_cap: float = 2.0, max_gross_leverage: float = 1.0) -> None:
        self._lookback_bars = int(lookback_bars)
        self._z_cap = float(z_cap)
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
        signals: dict[str, float] = {}
        for asset, bar in sorted(data.items()):
            px = float(bar["close"])
            if not math.isfinite(px) or px <= 0.0:
                continue
            hist = self._history.get(asset)
            if hist is None:
                hist = deque(maxlen=self._lookback_bars)
                self._history[asset] = hist
            hist.append(px)
            if len(hist) < self._lookback_bars:
                continue
            n = len(hist)
            mean = sum(hist) / n
            var = sum((x - mean) ** 2 for x in hist) / n
            std = math.sqrt(var)
            if std <= 1e-12:
                continue
            z = (px - mean) / std
            clipped = max(-self._z_cap, min(self._z_cap, -z))
            signals[asset] = clipped / self._z_cap

        held = {a: p.quantity for a, p in broker.get_positions().items() if p.quantity != 0}
        if not signals and not held:
            return

        equity = float(broker.get_account_value())
        per_asset_cap = min(0.35, self._max_gross_leverage / max(1, len(data)))
        targets: dict[str, float] = {}
        for asset in data:
            want = signals.get(asset, 0.0) * per_asset_cap
            pos = broker.get_position(asset)
            cur_px = float(data[asset]["close"])
            cur_wt = ((pos.quantity * cur_px) / equity) if (pos is not None and equity > 0.0) else 0.0
            if abs(want - cur_wt) > 0.02:
                targets[asset] = want
            elif abs(cur_wt) > 1e-6:
                targets[asset] = cur_wt
            else:
                targets[asset] = 0.0

        gross = sum(abs(w) for w in targets.values())
        if gross > self._max_gross_leverage and gross > 0.0:
            adj = self._max_gross_leverage / gross
            targets = {a: w * adj for a, w in targets.items()}

        if targets or held:
            self._executor.execute(targets, data, broker, timestamp=timestamp)


def configure_strategy(contract: EvaluationContract, params: dict[str, Any]) -> Strategy:
    """Instantiate CausalAtlasZScoreMrStrategy for Engine simulation."""
    _ = contract
    tuned = validate_params(params)
    return CausalAtlasZScoreMrStrategy(
        lookback_bars=tuned.lookback_bars,
        z_cap=tuned.z_cap,
        max_gross_leverage=tuned.max_gross_leverage,
    )
