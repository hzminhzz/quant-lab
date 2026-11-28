"""Focused tests for the R03 noise-area rules: session gating, entries, prefix invariance."""

from __future__ import annotations

from collections import deque
from collections.abc import Iterator
from datetime import UTC, date, datetime, timedelta
from pathlib import Path
from types import SimpleNamespace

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


def _session_bars(day: date) -> Iterator[datetime]:
    """The 390 left-labelled UTC stamps of one XNYS cash session."""
    start = datetime(day.year, day.month, day.day, 9, 30, tzinfo=r03.NEW_YORK)
    for minute in range(r03.FULL_SESSION_MINUTES):
        yield start.astimezone(UTC) + timedelta(minutes=minute)


def _feed(strategy, days, price_path, *, stop_index: int | None = None) -> datetime | None:
    broker = _StubBroker()
    last = None
    for day in days:
        for index, stamp in enumerate(_session_bars(day)):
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
    assert [target for _, target in targets] == [1.0, 0.0]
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
    assert [target for _, target in strategy._executor.targets] == [-1.0]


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
    # Thirteen complete sessions precede the breakout: the fourteen-session warmup is not met.
    assert len(strategy._history) == 13
    assert strategy._executor.targets == []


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
    assert 0.999 < strategy._gross < 1.0
    assert abs(strategy._gross * (1.0 + 2.0 * 0.0002) - 1.0) < 1e-12
    assert r03.params_model.model_fields == {}


def test_configure_refuses_a_contract_that_would_need_leverage() -> None:
    """The strategy never asks for leverage: a tighter cap or a leveraged contract is refused."""
    with pytest.raises(ValueError, match="fundable unlevered size"):
        r03.configure_strategy(_Contract(max_gross_leverage=0.5), {})  # type: ignore[arg-type]
    with pytest.raises(ValueError, match="fundable unlevered size"):
        r03.configure_strategy(_Contract(allow_leverage=True), {})  # type: ignore[arg-type]
