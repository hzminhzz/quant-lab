#!/usr/bin/env python3
"""Behavioural preflight: does the candidate actually trade on the clock it will be scored on?

The metadata preflight (`preflight_trial.py`) deliberately never executes candidate code, so it can be
run where a strategy is untrusted.  That property is worth keeping, and it also means the metadata arm
cannot answer the only question that sank two candidates in a row: *does this module place an order on
the bar grid the contract actually ships?*.  This is the second arm, and it says out loud that it
executes.

Two checks, both module-agnostic, both able to fail:

``synthetic_clock``
    A 24-hour minute grid over synthetic sessions whose last session is built to break out.  A module
    that keys its session on the local calendar day instead of the exchange session folds the overnight
    bars into its counters, never completes a session, and never enters — measured red on the candidate
    that did exactly that.

``real_train``
    Minute bars from the pinned exploratory dataset, truncated strictly before ``val_start`` and to the
    tail of the warmup window.  Financing, costs and the engine seam are the contract's own.  A module
    whose declared size does not leave funding headroom raises here rather than at scoring time — the
    synthetic arm cannot see that defect (a synthetic gap is filled by the executor sizing against cash
    at fill time; only real bars reproduce it).

Neither check reads a return.  It counts fills and positions, and it never looks at the validation or
holdout window.

The report is the admission gate's input: `run_stage1_screen` refuses a `causal_rules` candidate whose
spec has no sibling `<spec>.behaviour.json`, and refuses one whose recorded module digest differs from
the module it is about to screen. Write the receipt beside the spec (drop the trailing sentinel line) —
for a spec under `experiments/active/` that means committing it with the spec.

Proven red, not assumed: on this repository's own history the synthetic arm returns zero positions for
``dca9d9f`` (entry weight 1.0 and a calendar-day session) and for ``e6492bf`` (the sizing fix, still
calendar-day), and 329 held bars with one entry for ``4306974`` (the session fix).  A behavioural check
that has never been red on a known-bad commit is a green light, not a gate — when the assertions are
changed, re-run those three first.

It is still invoked by hand, which is how the metadata preflight gets skipped.  Making it a precondition
of ``build_candidate`` is a change to a protected file and is recorded, with the exact seam, in
``.workspace/plans/behaviour-preflight-enforcement.md``.

Usage::

    python scripts/preflight_behaviour.py experiments/active/hyp_2026_134.yaml --json

Run it from the checkout that holds the strategy you are about to release, and point ``--db`` at the
live registry when that checkout is a worktree (runtime state is not tracked in git)::

    python scripts/preflight_behaviour.py <spec> --db /home/quant/dev/quant-lab/registry/registry.db

Exit codes: 0 pass, 3 fail (including "cannot resolve", which is a failure, not a crash).
"""

from __future__ import annotations

import argparse
import hashlib
import itertools
import json
import sys
from datetime import UTC, date, datetime, timedelta
from pathlib import Path
from typing import Any
from zoneinfo import ZoneInfo

import polars as pl

NEW_YORK = ZoneInfo("America/New_York")

SENTINEL_OK = "PREFLIGHT_BEHAVIOUR_OK"
SENTINEL_FAILED = "PREFLIGHT_BEHAVIOUR_FAILED"
DEFAULT_DB = Path("registry/registry.db")

#: Weekday sessions synthesized, the last of which is the breakout.  Fourteen complete sessions are
#: needed to fill the history and an exchange holiday can silently remove one, so this carries margin.
#: Count weekdays, never calendar days: seventeen calendar days can be twelve sessions.
SYNTHETIC_SESSIONS = 20
#: Real bars pulled from the tail of the training window.  Roughly six weeks of a 24-hour feed: long
#: enough for a 14-session history, short enough that the check stays interactive.
DEFAULT_REAL_BARS = 60_000
SESSION_OPEN_MINUTE = 9 * 60 + 30
SESSION_LAST_MINUTE = 15 * 60 + 59


def _synthetic_panel(contract: Any, sessions: int = SYNTHETIC_SESSIONS) -> tuple[pl.DataFrame, list]:
    """A 24-hour minute grid; flat 100 except the last session's breakout, and overnight prices apart."""
    days: list[date] = []
    cursor = date(2024, 1, 2)
    while len(days) < sessions:
        if cursor.weekday() < 5:  # the exchange calendar still removes holidays by itself
            days.append(cursor)
        cursor += timedelta(days=1)
    rows: list[dict[str, Any]] = []
    for offset, day in enumerate(days):
        breakout = offset == len(days) - 1
        # The provider ships 1,440 bars per *local* date, so the grid must be built in the
        # exchange's zone. Stamping 24h UTC days instead puts 09:30 New York near UTC 14:30 and
        # every session boundary lands in the wrong place.
        midnight = datetime(day.year, day.month, day.day, tzinfo=NEW_YORK)
        for minute in range(24 * 60):
            stamp = midnight + timedelta(minutes=minute)
            in_session = SESSION_OPEN_MINUTE <= minute <= SESSION_LAST_MINUTE
            if not in_session:
                price = 50.0  # deliberately far from the session, so a midnight open is visible
            elif breakout and minute >= 10 * 60 + 29:
                price = 103.0
            else:
                price = 100.0
            rows.append(
                {
                    "timestamp": stamp,
                    "asset": "ES",
                    "open": price,
                    "high": price * 1.0005,
                    "low": price * 0.9995,
                    "close": price,
                    "volume": 100.0,
                }
            )
    frame = pl.DataFrame(rows).with_columns(pl.col("timestamp").cast(pl.Datetime("us", "UTC")))
    frame = frame.sort("timestamp")
    return frame, frame["timestamp"].to_list()


def _positions_by_bar(engine_output: Any) -> list[float]:
    held = engine_output.positions
    return [float(held[i][0]) for i in range(held.shape[0])]


def _trade_report(held: list[float], stamps: list[Any]) -> dict[str, Any]:
    active = [i for i, weight in enumerate(held) if abs(weight) > 1e-9]
    first = stamps[active[0]] if active else None
    runs = 1 + sum(1 for previous, current in itertools.pairwise(active) if current != previous + 1)
    return {
        "bars": len(held),
        "bars_holding": len(active),
        "entries": runs if active else 0,
        "first_position_at": first.isoformat() if first is not None else None,
        "max_gross": max((abs(weight) for weight in held), default=0.0),
    }


def _run(contract: Any, module: Any, params: dict, frame: pl.DataFrame, stamps: list[Any]) -> Any:
    from warden.engine_sim import run_engine_strategy

    strategy = module.configure_strategy(contract, params)
    return run_engine_strategy(
        frame,
        strategy,
        stamps,
        ["ES"],
        contract,
        slice(0, len(stamps)),
        cost_multiplier=1.0,
        delay_offset=0,
        allow_leverage=False,
        allow_short_selling=True,
        max_gross_leverage=1.0,
    )


def check_synthetic_clock(contract: Any, module: Any, params: dict) -> dict[str, Any]:
    """A breakout day on the shipped 24-hour shape must produce at least one position."""
    frame, stamps = _synthetic_panel(contract)
    held = _positions_by_bar(_run(contract, module, params, frame, stamps))
    report = _trade_report(held, stamps)
    # Flat inside the session: the last held bar must not be the last bar of the panel, which would
    # mean the position survived the close.
    last_held = max((i for i, weight in enumerate(held) if abs(weight) > 1e-9), default=None)
    report["flat_after_session"] = last_held is not None and last_held < len(held) - 1
    report["ok"] = report["bars_holding"] > 0 and report["flat_after_session"]
    report["detail"] = (
        "no position on a breakout day built to trade — session accounting, warmup or the entry gate "
        "is wrong on a 24-hour grid"
        if report["bars_holding"] == 0
        else ("position still open at the end of the panel" if not report["flat_after_session"] else "")
    )
    return report


def check_real_train(contract: Any, module: Any, params: dict, max_bars: int) -> dict[str, Any]:
    """Real bars from the training window only: the module must trade, and must not be refused."""
    from warden.market_data import ROLE_EXPLORATORY, MarketDataGateway
    from warden.provenance import resolve_dataset

    root = Path.cwd()
    dataset = resolve_dataset(contract, root)
    market = MarketDataGateway(root).load(
        contract, ROLE_EXPLORATORY, None, resolution=dataset
    )
    frame = market.panel
    if "timestamp" not in frame.columns:
        raise ValueError("pinned panel has no timestamp column")
    val_start = contract.val_start
    if isinstance(val_start, str):
        val_start = datetime.fromisoformat(val_start.replace("Z", "+00:00"))  # noqa: FURB162
    if val_start.tzinfo is None:
        val_start = val_start.replace(tzinfo=UTC)  # the contract pin may be naive wall time
    # Strictly before the validation window; the holdout is never reachable from here.
    train = frame.filter(pl.col("timestamp") < pl.lit(val_start))
    if train.height == 0:
        raise ValueError("no training bars before val_start; the dataset pin looks wrong")
    stamps = sorted(train["timestamp"].unique().to_list())[-max_bars:]
    if not stamps:
        raise ValueError("training window produced no timestamps")
    tail = train.filter(pl.col("timestamp") >= pl.lit(stamps[0]))
    held = _positions_by_bar(_run(contract, module, params, tail, stamps))
    report = _trade_report(held, stamps)
    report["window"] = [stamps[0].isoformat(), stamps[-1].isoformat()]
    report["ok"] = report["bars_holding"] > 0
    report["detail"] = (
        "no position over the training tail: the module cannot trade the real bars it will be scored on"
        if report["bars_holding"] == 0
        else ""
    )
    return report


def preflight(
    spec_path: Path,
    db_path: Path = DEFAULT_DB,
    real_bars: int = DEFAULT_REAL_BARS,
    slice_sha256: str | None = None,
) -> dict[str, Any]:
    from warden.behaviour_gate import params_digest
    from warden.codeid import code_closure
    from warden.registry import normalise_module
    from warden.runner import ExperimentRunner
    from warden.schemas import load_experiment_spec
    from warden.strategy_loader import load_module_from_path
    from warden_ops.readonly import ReadOnlyResearchRegistry

    root = Path.cwd()
    spec = load_experiment_spec(spec_path)
    if not spec.hypothesis_id:
        raise ValueError("Experiment spec must declare hypothesis_id")
    if not Path(db_path).is_file():
        # Runtime state is not tracked in git, so a worktree run finds no default registry. Say so,
        # because the bare "does not exist" costs a diagnostic round trip every time it happens.
        raise ValueError(
            f"Registry does not exist at {Path(db_path).resolve()}; preflight cannot create it. "
            "From a worktree pass --db <canonical checkout>/registry/registry.db"
        )
    ledger = ReadOnlyResearchRegistry(db_path)
    hyp = ledger.read_hypothesis(spec.hypothesis_id)
    if hyp is None:
        raise ValueError(f"Hypothesis '{spec.hypothesis_id}' not found")
    contract = ExperimentRunner(registry=ledger, repo_root=root).resolve_active_contract(
        spec.contract_id
    )
    module_path = (root / normalise_module(spec.strategy_module)).resolve()
    if not module_path.is_relative_to(root / "strategies"):
        raise ValueError("strategy_module must resolve to a Python source under strategies/")
    rel_module = str(module_path.relative_to(root))
    module = load_module_from_path(module_path)
    params = dict(spec.parameters or {})

    report: dict[str, Any] = {
        "kind": "BEHAVIOURAL",
        "contract_id": contract.contract_id,
        "hypothesis_id": spec.hypothesis_id,
        "strategy_module": rel_module,
        # Bind to the module bytes, full code closure, and spec parameters.
        "strategy_source_sha256": hashlib.sha256(module_path.read_bytes()).hexdigest(),
        "strategy_code_sha256": code_closure(root, rel_module)[0],
        "params_sha256": params_digest(params),
        "checks": {},
    }
    if slice_sha256:
        report["slice_sha256"] = slice_sha256
    report["checks"]["synthetic_clock"] = check_synthetic_clock(contract, module, params)
    report["checks"]["real_train"] = check_real_train(contract, module, params, real_bars)
    report["ok"] = all(check["ok"] for check in report["checks"].values())
    return report


def main(argv: list[str] | None = None) -> int:
    from warden.behaviour_gate import receipt_path_for

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("spec", type=Path)
    parser.add_argument("--db", type=Path, default=DEFAULT_DB)
    parser.add_argument("--bars", type=int, default=DEFAULT_REAL_BARS)
    parser.add_argument("--slice-sha256", default=None, help="Optional DatasetSlice SHA-256 digest")
    parser.add_argument("--write-receipt", action="store_true", help="Write pure JSON to <spec>.behaviour.json")
    parser.add_argument("--output", type=Path, default=None, help="Write pure JSON report to path")
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args(argv)
    try:
        report = preflight(args.spec, args.db, args.bars, slice_sha256=args.slice_sha256)
    except Exception as exc:  # noqa: BLE001 - a preflight that cannot resolve has failed, not crashed
        payload = {"ok": False, "error": f"{type(exc).__name__}: {exc}"}
        print(json.dumps(payload) if args.json else f"FAILED: {payload['error']}")
        print(SENTINEL_FAILED)
        return 3
    if args.write_receipt or args.output is not None:
        dest = args.output if args.output is not None else receipt_path_for(args.spec)
        dest.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    if args.json:
        print(json.dumps(report, indent=2))
    else:
        for name, check in report["checks"].items():
            print(f"{'PASS' if check['ok'] else 'FAIL'}  {name}: {json.dumps(check)}")
    print(SENTINEL_OK if report["ok"] else SENTINEL_FAILED)
    return 0 if report["ok"] else 3


if __name__ == "__main__":
    sys.exit(main())
