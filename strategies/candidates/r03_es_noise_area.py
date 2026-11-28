"""R03 — ES intraday noise-area baseline (rules_ts, price-only CFD proxy).

Owner-approved adaptation of the R03 term sheet: a causal, price-based reading of the
noise-area mechanism.  The agent making the market's inventory does not have to be
identified for the rule to be testable; what is tested is whether a move beyond the
clock-conditioned normal range, confirmed against the session's volume-weighted typical
price, tends to persist into the next executable bar.

Frozen rule set (no tunable numbers; the approved intent names every constant):

* one instrument, provider minute bars, XNYS full-length cash session 09:30–16:00
  America/New_York, no overnight position;
* at each completed 30-minute checkpoint 10:00–15:30, ``sigma`` is the mean absolute
  ``close / session_open - 1`` of that same checkpoint over the preceding 14 complete
  sessions, evaluated only from history available at the decision;
* bands are ``max(open, prev_close) * (1 + sigma)`` and
  ``min(open, prev_close) * (1 - sigma)``;
* the first checkpoint close strictly outside a band *and* beyond the session VWAP proxy
  enters once at the largest gross the contract can fund; the next checkpoint with the close
  back inside the breached band or on the adverse side of VWAP exits; any bar at or after the
  15:58 decision flattens;
* Warden owns the execution delay: a decision submitted on this bar fills on the next
  eligible open, never at the decision close.

Early-close and incomplete sessions are excluded *before* they trade: the XNYS schedule is
known ex ante, so a shortened session never trades and never enters the noise history.
"""

from __future__ import annotations

from collections import deque
from datetime import date, time
from typing import Any
from zoneinfo import ZoneInfo

import exchange_calendars
from ml4t.backtest import Strategy
from ml4t.backtest.execution.rebalancer import RebalanceConfig, TargetWeightExecutor

from warden.contracts import EvaluationContract
from warden.params_model import ParamsModel

NEW_YORK = ZoneInfo("America/New_York")

SESSION_OPEN_MINUTE = 9 * 60 + 30  # 09:30
SESSION_LAST_MINUTE = 15 * 60 + 59  # the 15:59 bar is the last of the cash session
FULL_SESSION_MINUTES = 390
WARMUP_SESSIONS = 14
FLATTEN_DECISION_MINUTE = 15 * 60 + 58  # decision taken on the completed 15:58 bar

#: A cash account cannot buy 1.0x notional and pay commission plus slippage out of the same equity:
#: a 1.0 target is rejected outright, and `1/(1+2c)` = 0.9996 funds the round trip with *exactly*
#: zero margin, so rounding or any marked move against the position still rejects the order. Both
#: were observed on real bars. 0.95 is therefore a funding headroom constant, fixed before any
#: outcome; `fundable_gross` below is the cost-only ceiling it sits under. It is not a gap hedge —
#: the executor sizes against cash at fill time, so a price gap alone does not cause the rejection.
ENTRY_GROSS = 0.95


def fundable_gross(total_one_way_cost_decimal: float) -> float:
    """Largest gross weight a `allow_leverage=False` cash account can fill at all."""
    cost = float(total_one_way_cost_decimal)
    if not 0.0 <= cost < 0.5:
        raise ValueError(f"implausible one-way cost {cost!r} for a fundable gross")
    return 1.0 / (1.0 + 2.0 * cost)


def entry_gross(total_one_way_cost_decimal: float) -> float:
    """The declared position size, capped by what the contract can fund."""
    return min(ENTRY_GROSS, fundable_gross(total_one_way_cost_decimal))


#: Completed 30-minute checkpoints, 10:00 through 15:30 inclusive.
CHECKPOINT_ENDS: tuple[time, ...] = tuple(
    time(hour, minute) for hour in range(10, 16) for minute in (0, 30)
)

#: The decision bar of a checkpoint is the minute that *ends* it, because bars are
#: left-labelled: the 09:59 bar is the completed first half hour of the session.
DECISION_MINUTE_TO_CHECKPOINT: dict[int, int] = {
    (end.hour * 60 + end.minute) - 1: index for index, end in enumerate(CHECKPOINT_ENDS)
}

_CALENDAR = exchange_calendars.get_calendar("XNYS")
_SCHEDULE: dict[date, int] | None = None


def _session_minutes() -> dict[date, int]:
    """Scheduled cash-session length in minutes for every XNYS session, known ex ante."""
    global _SCHEDULE
    if _SCHEDULE is None:
        frame = _CALENDAR.schedule.loc["2012-01-01":"2030-12-31"]
        lengths = ((frame["close"] - frame["open"]).dt.total_seconds() // 60).astype(int)
        _SCHEDULE = dict(zip(frame.index.date, lengths, strict=True))
    return _SCHEDULE


class R03NoiseAreaParams(ParamsModel):
    """Declaration with no numeric field: every rule constant is frozen by the intent."""


params_model = R03NoiseAreaParams


def validate_params(params: dict[str, Any]) -> R03NoiseAreaParams:
    declared = {k: v for k, v in params.items() if k in R03NoiseAreaParams.model_fields}
    return R03NoiseAreaParams.model_validate(declared)


def required_symbols(params: dict[str, Any]) -> list[str] | None:
    """The contract declares the basket; this strategy does not narrow it."""
    _ = params
    return None


class NoiseAreaStrategy(Strategy):
    """Causal noise-band breakout with a volume-weighted typical-price confirmation."""

    def __init__(self, gross: float = ENTRY_GROSS) -> None:
        if not 0.0 < gross <= 1.0:
            raise ValueError("gross must be in (0, 1]")
        self._gross = float(gross)
        self._executor = TargetWeightExecutor(
            RebalanceConfig(
                allow_short=True,
                allow_fractional=True,
                max_single_weight=1.0,
                max_gross_leverage=1.0,
            )
        )
        self._symbol: str | None = None
        self._history: deque[dict[int, float]] = deque(maxlen=WARMUP_SESSIONS)
        self._day: date | None = None
        self._trading = False
        self._bars = 0
        self._first_minute = -1
        self._last_minute = -1
        self._open = 0.0
        self._last_close = 0.0
        self._prev_close: float | None = None
        self._cum_pv = 0.0
        self._cum_v = 0.0
        self._checkpoint_closes: dict[int, float] = {}
        self._target = 0.0
        self._entered = False

    # -- session lifecycle ---------------------------------------------------
    def _begin_session(self, day: date) -> None:
        """Open the cash session for `day`; the caller has already finished the previous one."""
        self._day = day
        self._bars = 0
        self._first_minute = -1
        self._last_minute = -1
        self._open = 0.0
        self._last_close = 0.0
        self._cum_pv = 0.0
        self._cum_v = 0.0
        self._checkpoint_closes = {}
        self._target = 0.0
        self._entered = False
        # A shortened session is excluded before it trades: no entry, no history sample,
        # and therefore no half-session pulled into the noise estimate.
        self._trading = _session_minutes().get(day) == FULL_SESSION_MINUTES

    def _finish_session(self) -> None:
        """Enrol the session just traded. Idempotent: runs at most once per session."""
        if not self._trading or self._bars == 0:
            return
        self._trading = False
        complete = (
            self._bars == FULL_SESSION_MINUTES
            and self._first_minute == SESSION_OPEN_MINUTE
            and self._last_minute == SESSION_LAST_MINUTE
            and self._open > 0.0
        )
        if not complete:
            return
        open_price = self._open
        self._history.append(
            {
                index: abs(close / open_price - 1.0)
                for index, close in self._checkpoint_closes.items()
            }
        )
        self._prev_close = self._last_close

    # -- orders --------------------------------------------------------------
    def _submit(
        self, target: float, data: dict[str, dict[str, Any]], broker: Any, timestamp: Any,
        *, force: bool = False,
    ) -> None:
        if (target == self._target and not force) or self._symbol is None:
            return
        self._target = target
        self._executor.execute({self._symbol: target}, data, broker, timestamp=timestamp)

    def _sigma(self, index: int) -> float | None:
        """Mean absolute checkpoint move over the preceding complete sessions."""
        if len(self._history) < WARMUP_SESSIONS:
            return None
        samples = [session[index] for session in self._history if index in session]
        if len(samples) < WARMUP_SESSIONS:
            return None
        return sum(samples) / len(samples)

    def _decide(self, index: int, close: float, data, broker, timestamp) -> None:
        sigma = self._sigma(index)
        prev_close = self._prev_close
        if sigma is None or prev_close is None or self._open <= 0.0 or self._cum_v <= 0.0:
            return
        vwap = self._cum_pv / self._cum_v
        upper = max(self._open, prev_close) * (1.0 + sigma)
        lower = min(self._open, prev_close) * (1.0 - sigma)
        if self._target == 0.0:
            if self._entered:
                return
            if close > upper and close > vwap:
                self._entered = True
                self._submit(self._gross, data, broker, timestamp)
            elif close < lower and close < vwap:
                self._entered = True
                self._submit(-self._gross, data, broker, timestamp)
        elif self._target > 0.0:
            if close <= upper or close < vwap:
                self._submit(0.0, data, broker, timestamp)
        else:
            if close >= lower or close > vwap:
                self._submit(0.0, data, broker, timestamp)

    # -- engine callbacks ----------------------------------------------------
    def on_start(self, broker: Any) -> None:
        _ = broker

    def on_data(self, timestamp, data, context, broker) -> None:
        _ = context
        if self._symbol is None:
            if not data:
                return
            self._symbol = sorted(data)[0]
        bar = data.get(self._symbol)
        if bar is None:
            return
        local = timestamp.astimezone(NEW_YORK)
        day = local.date()
        minute = local.hour * 60 + local.minute
        # The contract ships the provider's continuous 24h grid, so the calendar date is *not*
        # the session: overnight and post-close bars must not be counted, accumulated into the
        # VWAP proxy, or treated as the session open. Only 09:30..15:59 (America/New_York) is.
        if not SESSION_OPEN_MINUTE <= minute <= SESSION_LAST_MINUTE:
            self._finish_session()
            return
        if day != self._day:
            if self._trading:
                self._finish_session()
            self._begin_session(day)
        if not self._trading:
            return
        close = float(bar["close"])
        if self._bars == 0:
            self._open = float(bar["open"])
            self._first_minute = minute
            # A flatten whose fill was missed would otherwise be invisible for the rest of the
            # day: start every session from a genuinely flat book rather than assuming one.
            positions = getattr(broker, "get_positions", None)
            if callable(positions):
                held = positions() or {}
                if isinstance(held, dict) and any(
                    abs(float(getattr(position, "quantity", 0.0))) > 0.0
                    for position in held.values()
                ):
                    self._submit(0.0, data, broker, timestamp, force=True)
        self._bars += 1
        self._last_minute = minute
        self._last_close = close
        volume = float(bar.get("volume") or 0.0)
        self._cum_pv += ((float(bar["high"]) + float(bar["low"]) + close) / 3.0) * volume
        self._cum_v += volume

        index = DECISION_MINUTE_TO_CHECKPOINT.get(minute)
        if index is not None:
            self._checkpoint_closes[index] = close
            self._decide(index, close, data, broker, timestamp)
        if minute >= FLATTEN_DECISION_MINUTE and self._target != 0.0:
            self._submit(0.0, data, broker, timestamp)


def configure_strategy(contract: EvaluationContract, params: dict[str, Any]) -> Strategy:
    """Instantiate the frozen noise-area rules for Engine execution."""
    validate_params(params)
    gross = entry_gross(contract.total_one_way_cost_decimal())
    governance = contract.governance
    if governance.allow_leverage or gross > float(governance.max_gross_leverage) + 1e-12:
        # No leverage in this hypothesis, and the contract's own cap is the ceiling: a
        # fundable size above it would be a leverage request arriving through the back door.
        raise ValueError("contract does not admit a fundable unlevered size")
    return NoiseAreaStrategy(gross=gross)
