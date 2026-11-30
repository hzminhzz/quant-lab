"""Registry tests for ``parent_validation_stream`` — the meta_overlay parent evidence.

An overlay child is compared against its parent's *daily* cost-stress and drawdown. Those
live in ``trials.diagnostics_json``; the bar-level columns are not comparable at intraday
cadences. Unreadable or degenerate diagnostics must make the stream unusable, so the
overlay is rejected rather than compared against substituted values (RG-07, RG-02).
"""

from __future__ import annotations

import json
import math
import sqlite3
from pathlib import Path

import pytest

from warden.registry import ResearchRegistry

PARENT = "HYP-PARENT"
CONTRACT = "TINY_V1"


def _registry(tmp_path: Path) -> ResearchRegistry:
    return ResearchRegistry(tmp_path / "registry.db")


def _insert_trial(
    db_path: Path,
    *,
    returns=(0.01, -0.005, 0.007, 0.002),
    diagnostics: str | None = None,
    stress_2x: float | None = 0.4,
    delay_plus1: float | None = 0.3,
) -> None:
    conn = sqlite3.connect(db_path)
    try:
        conn.execute(
            "INSERT INTO trials (run_id, hypothesis_id, contract_id, trial_number_in_hyp, "
            "stage_reached, verdict, returns_json, net_sharpe, max_drawdown_pct, "
            "stress_2x_cost_sharpe, delay_plus1_sharpe, diagnostics_json, created_at) "
            "VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)",
            (
                "RUN-PARENT-1", PARENT, CONTRACT, 1, "STAGE_3_STRESS", "REVISE",
                json.dumps(list(returns)), 0.5, 10.0,
                stress_2x, delay_plus1, diagnostics, 1.0,
            ),
        )
        conn.commit()
    finally:
        conn.close()


def _diagnostics(**metrics: object) -> str:
    return json.dumps({"v2_stage3": {"metrics": metrics}})


def test_daily_v2_metrics_are_surfaced_from_diagnostics(tmp_path: Path) -> None:
    db = tmp_path / "registry.db"
    reg = _registry(tmp_path)
    _insert_trial(
        db,
        diagnostics=_diagnostics(sr_2x_daily=0.31, sr_delay1_daily=0.28, max_drawdown_pct=12.5),
    )

    stream = reg.parent_validation_stream(PARENT, CONTRACT, simulation_epoch=None)

    assert stream is not None
    assert stream["sr_2x_daily"] == pytest.approx(0.31)
    assert stream["sr_delay1_daily"] == pytest.approx(0.28)
    assert stream["daily_max_drawdown_pct"] == pytest.approx(12.5)
    assert stream["stress_2x_cost_sharpe"] == pytest.approx(0.4)
    assert stream["delay_plus1_sharpe"] == pytest.approx(0.3)


def test_missing_diagnostics_keeps_the_bar_level_columns(tmp_path: Path) -> None:
    db = tmp_path / "registry.db"
    reg = _registry(tmp_path)
    _insert_trial(db, diagnostics=None)

    stream = reg.parent_validation_stream(PARENT, CONTRACT, simulation_epoch=None)

    assert stream is not None
    assert stream["sr_2x_daily"] is None
    assert stream["daily_max_drawdown_pct"] is None
    assert stream["stress_2x_cost_sharpe"] == pytest.approx(0.4)


def test_malformed_diagnostics_make_the_stream_unusable(tmp_path: Path) -> None:
    db = tmp_path / "registry.db"
    reg = _registry(tmp_path)
    _insert_trial(db, diagnostics="{not json")

    assert reg.parent_validation_stream(PARENT, CONTRACT, simulation_epoch=None) is None


def test_non_finite_parent_metric_makes_the_stream_unusable(tmp_path: Path) -> None:
    db = tmp_path / "registry.db"
    reg = _registry(tmp_path)
    # json.dumps emits a bare NaN, which json.loads returns as float('nan').
    _insert_trial(db, diagnostics=_diagnostics(sr_2x_daily=math.nan, max_drawdown_pct=9.0))

    assert reg.parent_validation_stream(PARENT, CONTRACT, simulation_epoch=None) is None


def test_no_usable_cost_stress_baseline_makes_the_stream_unusable(tmp_path: Path) -> None:
    """SQLite stores NaN as NULL, so a degenerate parent column arrives as NULL.

    With no v2 diagnostics either, there is no cost-stress baseline at all: the gate would
    otherwise default the parent to 0.0 and let any positive child pass.
    """
    db = tmp_path / "registry.db"
    reg = _registry(tmp_path)
    _insert_trial(db, diagnostics=None, stress_2x=math.nan, delay_plus1=math.nan)

    assert reg.parent_validation_stream(PARENT, CONTRACT, simulation_epoch=None) is None


def test_nan_bar_level_stress_never_reaches_the_comparison(tmp_path: Path) -> None:
    db = tmp_path / "registry.db"
    reg = _registry(tmp_path)
    _insert_trial(db, diagnostics=_diagnostics(sr_2x_daily=0.31, sr_delay1_daily=0.29), stress_2x=math.nan)

    stream = reg.parent_validation_stream(PARENT, CONTRACT, simulation_epoch=None)

    assert stream is not None
    assert stream["stress_2x_cost_sharpe"] is None
    assert stream["sr_2x_daily"] == pytest.approx(0.31)


def test_unknown_parent_returns_none(tmp_path: Path) -> None:
    reg = _registry(tmp_path)

    assert reg.parent_validation_stream("HYP-NOT-THERE", CONTRACT, simulation_epoch=None) is None
    assert reg.parent_validation_stream(None, CONTRACT, simulation_epoch=None) is None
