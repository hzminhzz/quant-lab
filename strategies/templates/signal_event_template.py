"""Reference template (~30 lines): bar-close exhaustion fade via EventSignalStrategy."""

from __future__ import annotations

from typing import Any

import polars as pl
from pydantic import Field

from warden.params_model import ParamsModel
from warden.signal_strategy import EventSignalStrategy


class ExhaustionFadeSignalParams(ParamsModel):
    clv_threshold: float = Field(default=0.85, gt=0.0, lt=1.0)
    volume_ratio_threshold: float = Field(default=2.0, gt=0.0)
    volume_window_bars: int = Field(default=60, ge=2)
    hold_bars: int = Field(default=4, ge=1)
    weight: float = Field(default=0.20, gt=0.0, le=1.0)


params_model = ExhaustionFadeSignalParams


class ExhaustionFadeSignal(EventSignalStrategy):
    """Fade high-volume bar extremes with a fixed holding period."""

    def signal_expr(self, params: dict[str, Any]) -> pl.Expr:
        clv_thr = float(params.get("clv_threshold", 0.85))
        vr_thr = float(params.get("volume_ratio_threshold", 2.0))
        win = int(params.get("volume_window_bars", 60))
        span = pl.col("high") - pl.col("low")
        clv = pl.when(span > 0).then((pl.col("close") - pl.col("open")) / span).otherwise(0.0)
        vratio = pl.col("volume") / pl.col("volume").rolling_median(win).over("asset")
        return (
            pl.when((vratio > vr_thr) & (clv > clv_thr))
            .then(-1.0)
            .when((vratio > vr_thr) & (clv < -clv_thr))
            .then(1.0)
            .otherwise(0.0)
        )


strategy = ExhaustionFadeSignal()
