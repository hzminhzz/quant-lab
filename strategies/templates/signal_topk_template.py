"""Reference template (~25 lines): cross-sectional funding carry via TopKSignalStrategy."""

from __future__ import annotations

from typing import Any

import polars as pl
from pydantic import Field

from warden.params_model import ParamsModel
from warden.signal_strategy import TopKSignalStrategy


class FundingCarrySignalParams(ParamsModel):
    lookback_bars: int = Field(default=42, ge=1)
    rebalance_cadence_bars: int = Field(default=18, ge=1)
    top_k: int = Field(default=2, ge=1)


params_model = FundingCarrySignalParams


class FundingCarrySignal(TopKSignalStrategy):
    """Long lowest-funding peers, short highest-funding peers on fixed cadence."""

    def score_expr(self, params: dict[str, Any]) -> pl.Expr:
        lb = int(params.get("lookback_bars", 42))
        return -pl.col("funding_rate").rolling_mean(lb).over("asset")


strategy = FundingCarrySignal()
