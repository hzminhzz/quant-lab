"""Focused tests for the R03 noise-area rules: session gating, entries, prefix invariance."""

from __future__ import annotations

from collections import deque
from collections.abc import Iterator
from datetime import UTC, date, datetime, timedelta
from pathlib import Path
from types import SimpleNamespace

import polars as pl
import pytest

from warden.strategy_loader import load_module_from_path

r03 = load_module_from_path(Path("strategies/candidates/r03_es_noise_area.py"))


class _RecordingExecutor:
    """Stand-in for the Engine executor: records the submitted target weights."""

    def __init__(self) -> None:
        self.targets: list[tuple[datetime, float]] = []

    def execute(self, target_weights, data, broker, *, timestamp=None, **_kwargs):
        _ = data, broker
        assert timestamp is not None
        self.targets.append((timestamp, target_weights["ES"]))
        return []


class _StubBroker:
    def get_account_value(self) -> float:
        return 1_000_000.0


#: Overnight quotes sit far away from the cash-session prices, so a module that forgets to gate on
#: the session takes a visibly wrong session open and VWAP instead of an indistinguishable one. If
#: this price were equal to the 09:30 open, the regression test below could not fail.
_OVERNIGHT_PRICE = 50.0


def _day_bars(day: date) -> Iterator[tuple[datetime, int | None]]:
    """The provider's continuous 24h grid: 1440 stamps, with the session index when in cash hours.

    The contract ships this shape, not a session-only feed, so the tests must too: a session-only
    fixture let a calendar-day bug pass unnoticed while the module was a no-op on real bars.
    """
    start = datetime(day.year, day.month, day.day, 0, 0, tzinfo=r03.NEW_YORK)
    for minute in range(24 * 60):
        stamp = start.astimezone(UTC) + timedelta(minutes=minute)
        index = minute - r03.SESSION_OPEN_MINUTE
        in_session = 0 <= index < r03.FULL_SESSION_MINUTES
        yield stamp, (index if in_session else None)


def _feed(strategy, days, price_path, *, stop_index: int | None = None) -> datetime | None:
    broker = _StubBroker()
    last = None
    for day in days:
        for stamp, index in _day_bars(day):
            if index is None:
                px = _OVERNIGHT_PRICE
            else:
                if stop_index is not None and day == days[-1] and index >= stop_index:
                    return last
                px = price_path(day, index)
            strategy.on_data(
                stamp,
                {
                    "ES": {
                        "open": px,
                        "high": px * 1.0005,
                        "low": px * 0.9995,
                        "close": px,
                        "volume": 100.0,
                    }
                },
                {},
                broker,
            )
            last = stamp
    return last


class _AllFullSessions(dict):
    """A schedule stub: every date is a full 390-minute session."""

    def get(self, key, default=None):  # noqa: D102 - dict protocol
        return 390


#: The genuine schedule builder, captured before any fixture patches the module seam.
_REAL_SESSION_MINUTES = r03._session_minutes


@pytest.fixture(autouse=True)
def _fixed_schedule(monkeypatch: pytest.MonkeyPatch) -> None:
    """These synthetic sessions are full-length; the real calendar is exercised separately."""
    monkeypatch.setattr(r03, "_session_minutes", lambda: _AllFullSessions())


def test_schedule_marks_early_close_sessions_as_untradeable(monkeypatch: pytest.MonkeyPatch) -> None:
    """The XNYS calendar, not the data, decides which sessions may trade."""
    monkeypatch.setattr(r03, "_SCHEDULE", None)
    monkeypatch.setattr(r03, "_session_minutes", _REAL_SESSION_MINUTES)
    schedule = r03._session_minutes()
    assert schedule[date(2024, 7, 3)] == 210  # early close before Independence Day
    assert schedule[date(2024, 6, 3)] == 390
    assert schedule[date(2024, 11, 29)] == 210  # day after Thanksgiving


def test_decision_minutes_are_the_completed_checkpoints() -> None:
    assert len(r03.CHECKPOINT_ENDS) == 12
    assert sorted(r03.DECISION_MINUTE_TO_CHECKPOINT) == [599, 629, 659, 689, 719, 749,
                                                        779, 809, 839, 869, 899, 929]


def test_short_session_never_enters_or_joins_history(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(r03, "_session_minutes", _REAL_SESSION_MINUTES)
    strategy = r03.NoiseAreaStrategy()
    strategy._executor = _RecordingExecutor()
    strategy._begin_session(date(2024, 7, 3))  # a 210-minute session
    assert strategy._trading is False
    _feed(strategy, [date(2024, 7, 3)], lambda day, index: 5000.0 + index)
    assert strategy._executor.targets == []
    assert len(strategy._history) == 0


def test_a_continuous_day_counts_only_the_cash_session() -> None:
    """Regression: the panel is a 24h grid, so the calendar date is not the session.

    Counting the whole local date left `_bars` at ~1335 and the open at the midnight price, the
    completeness predicate never held, the 14-session sigma history stayed empty and the strategy
    silently never traded on the shipped data.
    """
    strategy = r03.NoiseAreaStrategy()
    strategy._executor = _RecordingExecutor()
    day = date(2024, 1, 3)

    def path(_day: date, index: int) -> float:
        return 100.0 + index * 0.01

    _feed(strategy, [day], path)
    assert strategy._bars == r03.FULL_SESSION_MINUTES
    assert strategy._first_minute == r03.SESSION_OPEN_MINUTE
    assert strategy._last_minute == r03.SESSION_LAST_MINUTE
    # The session open is the 09:30 bar's open, never the first quote of the local date (50.0).
    assert strategy._open == pytest.approx(100.0)
    # The VWAP proxy accumulates the 390 cash-session bars only, not the 1,440 of the local date.
    assert strategy._cum_v == pytest.approx(100.0 * r03.FULL_SESSION_MINUTES)
    assert strategy._cum_pv / strategy._cum_v > 101.0  # overnight quotes could only drag it down
    assert strategy._trading is False  # finished on leaving the session
    assert len(strategy._history) == 1  # a complete session is enrolled exactly once


def test_breakout_beyond_band_and_vwap_enters_once_and_flattens() -> None:
    days = [date(2024, 1, 2) + timedelta(days=offset) for offset in range(16)]
    breakout_day = days[-1]

    def path(day: date, index: int) -> float:
        if day == breakout_day and index >= 90:  # jump at 11:00, held to the close
            return 103.0
        return 100.0

    strategy = r03.NoiseAreaStrategy()
    strategy._executor = _RecordingExecutor()
    _feed(strategy, days, path)
    targets = strategy._executor.targets
    assert [target for _, target in targets] == [r03.ENTRY_GROSS, 0.0]
    entered = targets[0][0].astimezone(r03.NEW_YORK)
    assert (entered.hour, entered.minute) == (11, 29)  # first completed checkpoint after it
    flattened = targets[-1][0].astimezone(r03.NEW_YORK)
    assert (flattened.hour, flattened.minute) == (15, 58)


def test_prefix_invariance_of_the_rule_state() -> None:
    """Truncating the feed must not retroactively change any earlier decision."""
    days = [date(2024, 2, 1) + timedelta(days=offset) for offset in range(16)]
    breakout_day = days[-1]

    def path(day: date, index: int) -> float:
        if day == breakout_day and index >= 60:
            return 104.0
        return 100.0

    full = r03.NoiseAreaStrategy()
    full._executor = _RecordingExecutor()
    _feed(full, days, path)

    truncated = r03.NoiseAreaStrategy()
    truncated._executor = _RecordingExecutor()
    last_stamp = _feed(truncated, days, path, stop_index=200)
    assert last_stamp is not None
    assert truncated._executor.targets == [
        (stamp, target) for stamp, target in full._executor.targets if stamp <= last_stamp
    ]
    assert truncated._executor.targets  # the prefix really did contain the entry


def test_short_requires_vwap_confirmation() -> None:
    """A sell-off below the lower band is not a short when the session VWAP is still above it."""
    strategy = r03.NoiseAreaStrategy()
    strategy._executor = _RecordingExecutor()
    strategy._symbol = "ES"
    strategy._open = 100.0
    strategy._prev_close = 100.0
    strategy._history = deque([{index: 0.01 for index in range(12)}] * 14, maxlen=14)

    # VWAP 95 sits *below* the close: the session is selling off from strength, so the
    # break is not confirmed and no short is taken.
    strategy._cum_pv, strategy._cum_v = 95.0 * 1000.0, 1000.0
    strategy._decide(3, 98.0, {"ES": {"close": 98.0}}, _StubBroker(), datetime(2024, 3, 1, tzinfo=UTC))
    assert strategy._executor.targets == []

    strategy._cum_pv = 103.0 * 1000.0  # VWAP now above the close: break is confirmed
    strategy._decide(3, 98.0, {"ES": {"close": 98.0}}, _StubBroker(), datetime(2024, 3, 1, tzinfo=UTC))
    assert [target for _, target in strategy._executor.targets] == [-r03.ENTRY_GROSS]


def test_incomplete_history_blocks_the_first_entry() -> None:
    days = [date(2024, 4, 1) + timedelta(days=offset) for offset in range(14)]
    breakout_day = days[-1]

    def path(day: date, index: int) -> float:
        if day == breakout_day and index >= 60:
            return 104.0
        return 100.0

    strategy = r03.NoiseAreaStrategy()
    strategy._executor = _RecordingExecutor()
    _feed(strategy, days, path)
    # Only thirteen complete sessions precede the breakout decision, so sigma is None there and no
    # entry is taken. The breakout day then completes and is enrolled, giving fourteen samples.
    assert len(strategy._history) == r03.WARMUP_SESSIONS
    assert strategy._executor.targets == []


# --- Engine integration: the seam a recording executor cannot see -----------------------------


def _engine_contract(val_start: datetime):
    from datetime import timedelta as _td

    from warden.contracts import EvaluationContract

    return EvaluationContract(
        contract_id="SANDBOX_INDICES_1M_7381EF383C",
        asset_class="indices",
        frequency="1m",
        bars_per_year=375_429,
        exploratory_data_path="data/exploratory/sandbox/r03_test.parquet",
        holdout_data_path="data/exploratory/sandbox/r03_test_holdout.parquet",
        train_start=val_start - _td(days=30),
        val_start=val_start,
        val_end=val_start + _td(days=60),
        holdout_start=val_start + _td(days=60),
        holdout_end=val_start + _td(days=90),
        n_folds=4,
        label_horizon_bars=1,
        embargo_bars=1,
        execution_delay_bars=1,
        taker_fee_bps=0.5,
        slippage_bps=1.5,
        execution_mode="NEXT_BAR",
    )


#: Session-bar index of the 10:29 checkpoint decision (minute 629 -> index 59), and the fill bar
#: after it (the 10:30 open). The jump must land on the decision bar, not on the fill bar.
DECISION_INDEX, FILL_INDEX = 59, 60


def _engine_panel(days, breakout_day, *, gap_open: float | None) -> tuple[pl.DataFrame, list]:
    """A 24h minute grid over `days`; flat 100 except a breakout and an optional adverse gap."""
    rows = []
    for day in days:
        for stamp, index in _day_bars(day):
            px = _OVERNIGHT_PRICE if index is None else 100.0
            if index is not None and day == breakout_day:
                if index >= DECISION_INDEX:
                    px = 103.0
                if gap_open is not None and index == FILL_INDEX:
                    px = gap_open
            rows.append(
                {
                    "timestamp": stamp,
                    "asset": "ES",
                    "open": px,
                    "high": px * 1.0005,
                    "low": px * 0.9995,
                    "close": px,
                    "volume": 100.0,
                }
            )
    frame = pl.DataFrame(rows).with_columns(pl.col("timestamp").cast(pl.Datetime("us", "UTC")))
    return frame.sort("timestamp"), frame["timestamp"].sort().to_list()


def test_engine_fill_lands_on_the_next_open_on_a_24h_grid() -> None:
    """The seam a recording executor cannot see, on the shape the contract actually ships.

    Pins that the order submitted on a completed checkpoint bar fills at the *next* bar's open, that
    realised gross stays inside the cap, and that the book is flat inside the session. It does NOT
    reproduce the funding abort: measured at gross 1.0 with gaps up to +288%, the executor self-sizes
    against cash at fill time and never rejects, so a synthetic gap cannot stand in for that failure.
    """
    from warden.engine_sim import run_engine_strategy

    days = [date(2024, 1, 8) + timedelta(days=offset) for offset in range(16)]
    breakout_day = days[-1]
    frame, stamps = _engine_panel(days, breakout_day, gap_open=106.0)
    contract = _engine_contract(datetime(breakout_day.year, breakout_day.month, breakout_day.day,
                                         tzinfo=UTC))
    strategy = r03.configure_strategy(contract, {})
    out = run_engine_strategy(
        frame, strategy, stamps, ["ES"], contract, slice(0, len(stamps)),
        cost_multiplier=1.0, delay_offset=0, allow_leverage=False,
        allow_short_selling=True, max_gross_leverage=1.0,
    )
    held = out.positions
    active = [i for i in range(held.shape[0]) if abs(float(held[i][0])) > 1e-9]
    assert active, "the gap must not stop the entry from filling"
    day_start = next(i for i, s in enumerate(stamps)
                     if s.astimezone(r03.NEW_YORK).date() == breakout_day)
    # Panel offset within the day = session open minute + session index.
    assert active[0] == day_start + r03.SESSION_OPEN_MINUTE + FILL_INDEX
    entry = stamps[active[0]].astimezone(r03.NEW_YORK)
    assert (entry.hour, entry.minute) == (10, 30)
    assert max(abs(float(held[i][0])) for i in range(held.shape[0])) <= 1.0
    last = stamps[active[-1]].astimezone(r03.NEW_YORK)
    assert (last.hour, last.minute) <= (15, 59)  # flat inside the session, never overnight


class _Contract:
    """The two contract facts the rules are allowed to read."""

    def __init__(self, *, allow_leverage: bool = False, max_gross_leverage: float = 1.0,
                 cost: float = 0.0002) -> None:
        self._cost = cost
        self.governance = SimpleNamespace(
            allow_leverage=allow_leverage, max_gross_leverage=max_gross_leverage
        )

    def total_one_way_cost_decimal(self) -> float:
        return self._cost


def test_configure_derives_a_fundable_gross_from_the_contract() -> None:
    """A cash account cannot buy 1.0x and still pay commission: the size must fund the costs."""
    strategy = r03.configure_strategy(_Contract(), {})  # type: ignore[arg-type]
    assert isinstance(strategy, r03.NoiseAreaStrategy)
    assert strategy._gross == r03.ENTRY_GROSS == 0.95
    assert strategy._gross <= r03.fundable_gross(0.0002)
    assert r03.params_model.model_fields == {}


def test_configure_refuses_a_contract_that_would_need_leverage() -> None:
    """The strategy never asks for leverage: a tighter cap or a leveraged contract is refused."""
    with pytest.raises(ValueError, match="fundable unlevered size"):
        r03.configure_strategy(_Contract(max_gross_leverage=0.5), {})  # type: ignore[arg-type]
    with pytest.raises(ValueError, match="fundable unlevered size"):
        r03.configure_strategy(_Contract(allow_leverage=True), {})  # type: ignore[arg-type]
