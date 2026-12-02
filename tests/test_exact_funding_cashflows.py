from datetime import UTC, datetime, timedelta

import polars as pl
import pytest

from warden_evidence.dataset_builder.containment import AdapterError
from warden_evidence.dataset_builder.crypto_perp import (
    closed_minute_basis, discovery_funding_notional, exact_funding_cashflows,
)


def _events():
    return pl.DataFrame({
        "asset": ["BTCUSDT", "BTCUSDT"],
        "timestamp": [datetime(2021, 6, 1, tzinfo=UTC), datetime(2021, 6, 1, 4, tzinfo=UTC)],
        "funding_rate": [0.001, -0.002], "mark_price": [30000.0, 35000.0],
        "funding_interval_hours": [8, 4],
    })


def test_closed_basis_available_only_after_close_and_requires_exact_grid():
    start = datetime(2021, 6, 1, tzinfo=UTC)
    index = pl.DataFrame({"asset": ["BTCUSDT", "BTCUSDT"],
                         "timestamp": [start, start + timedelta(minutes=1)],
                         "close": [100.0, 200.0]})
    mark = index.with_columns(pl.Series("close", [101.0, 198.0]))
    result = closed_minute_basis(mark, index)
    assert result["basis"].to_list() == pytest.approx([0.01, -0.01])
    assert result["available_not_before"].to_list() == [start + timedelta(minutes=1), start + timedelta(minutes=2)]
    with pytest.raises(AdapterError, match="grids differ"):
        closed_minute_basis(mark, index.head(1))
    with pytest.raises(AdapterError, match="grid, identity or values invalid"):
        closed_minute_basis(mark, index.with_columns(pl.col("timestamp") + timedelta(microseconds=1)))
    with pytest.raises(AdapterError, match="grid, identity or values invalid"):
        closed_minute_basis(mark, pl.concat([index, index.head(1)]))
    with pytest.raises(AdapterError, match="grid, identity or values invalid"):
        closed_minute_basis(mark, index.with_columns(pl.lit(float("inf")).alias("close")))


def test_exact_settlement_uses_mark_and_preserves_non_eight_hour_event():
    events = _events()
    output = exact_funding_cashflows(events, events.select("asset", "timestamp"))
    assert output["amount_per_unit"].to_list() == [30.0, -70.0]
    assert output.height == 2
    assert "rate" not in output.columns


def test_missing_mark_duplicate_and_off_grid_are_refused():
    events = _events()
    bars = events.select("asset", "timestamp")
    with pytest.raises(AdapterError, match="missing/invalid"):
        exact_funding_cashflows(events.with_columns(pl.lit(None, dtype=pl.Float64).alias("mark_price")), bars)
    with pytest.raises(AdapterError, match="duplicate"):
        exact_funding_cashflows(pl.concat([events, events.head(1)]), bars)
    with pytest.raises(AdapterError, match="align"):
        exact_funding_cashflows(events.with_columns(pl.col("timestamp") + timedelta(milliseconds=10)), bars)
    with pytest.raises(AdapterError, match="align"):
        exact_funding_cashflows(events.with_columns(pl.col("timestamp") + timedelta(microseconds=1)),
                               bars.with_columns(pl.col("timestamp").cast(pl.Datetime("ms", "UTC"))))


def test_discovery_funding_preserves_observed_marks_and_uses_only_prior_closed_hour():
    events = _events().with_columns(pl.Series("mark_price", [30000.0, None]))
    start = events["timestamp"][0]
    bars = pl.DataFrame({
        "asset": ["BTCUSDT"] * 3 + ["OTHER"],
        "timestamp": [start + timedelta(hours=h) for h in (2, 3, 4, 2)],
        "close": [32000.0, 90000.0, 99000.0, 1.0],
    })
    result = discovery_funding_notional(events, bars)
    assert result["mark_price"].to_list() == [30000.0, None]
    assert result["notional_source"].to_list() == ["observed_settlement_mark", "modeled_prior_hourly_close"]
    assert result["amount_per_unit"].to_list() == pytest.approx([30.0, -64.0])
    assert result["proxy_close_at"][1] == start + timedelta(hours=3)
    # Funding is received by shorts when positive; the sign reverses for longs.
    assert (-result["amount_per_unit"] * 2).to_list() == pytest.approx([-60.0, 128.0])
    assert (-result["amount_per_unit"] * -2).to_list() == pytest.approx([60.0, -128.0])
    assert result["interval_mismatch"].to_list() == [None, False]
    # Millisecond jitter does not make a just-closed hour usable or imply a gap.
    jittered = events.with_columns(pl.col("timestamp") + timedelta(milliseconds=10))
    jittered_result = discovery_funding_notional(jittered, bars)
    assert jittered_result["amount_per_unit"].to_list() == pytest.approx([30.0, -64.0])
    assert jittered_result["interval_mismatch"].to_list() == [None, False]
    strict_grid = events.select("asset", "timestamp")
    with pytest.raises(AdapterError, match="missing/invalid"):
        exact_funding_cashflows(events, strict_grid)


def test_discovery_funding_refuses_invalid_events_and_retains_unpriced_or_gapped_events():
    events = _events().with_columns(pl.lit(None, dtype=pl.Float64).alias("mark_price"),
                                    pl.lit(2).alias("funding_interval_hours"))
    bars = events.select("asset", "timestamp").with_columns(pl.lit(30000.0).alias("close"))
    result = discovery_funding_notional(events, bars)
    assert result["notional_source"].to_list() == ["unpriced", "unpriced"]
    assert result["amount_per_unit"].null_count() == 2
    assert result["interval_mismatch"].to_list() == [None, True]
    with pytest.raises(AdapterError, match="duplicate"):
        discovery_funding_notional(pl.concat([events, events.head(1)]), bars)
    with pytest.raises(AdapterError, match="invalid observed"):
        discovery_funding_notional(events.with_columns(pl.lit(float("nan")).alias("funding_rate")), bars)
    with pytest.raises(AdapterError, match="invalid hourly"):
        discovery_funding_notional(events, bars.with_columns(pl.col("timestamp") + timedelta(minutes=1)))
