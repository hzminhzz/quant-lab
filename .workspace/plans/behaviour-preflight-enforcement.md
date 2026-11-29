# Making the behavioural preflight load-bearing

Status: **enforced at admission** (`ExperimentRunner.run_stage1_screen`), pending this release. The
release-seam version (release `d2856baf`) is superseded: it made every infrastructure release depend on an
unrelated strategy's evidence, while leaving admission ungated.

## The gap

`scripts/preflight_behaviour.py` proves a candidate can trade before it is released, and it is proven red
on `dca9d9f` and `e6492bf`. It is still **hand-invoked**, and this repository's record says hand-invoked
gates get skipped: four preflight scripts already exist, all documented in prose, and none of them ran on
the two candidates that needed them.

A gate that can be omitted is a convention. The retro measured the cost of that convention at 976 s of
obsolete release-plus-verify work in a single run.

## Why a blanket suite sweep is the wrong fix

Measured 2026-11-29: 64 specs sit in `experiments/active/`, and 55 of them have no same-stem test under
`tests/experiments/`. A suite test demanding one would fail the appliance verify for candidates that are
already scored, and it would be wrong on the merits — the synthetic arm assumes a single-asset cash-session
instrument, so it would false-red every 24/7 crypto candidate and every cross-sectional one.

## The change, as enforced now

`src/warden/behaviour_gate.py::require_behaviour_receipt` is called by
`ExperimentRunner.run_stage1_screen` **immediately before `reserve_screen`** — the point of no return for
the one-shot slot — so no caller can reach it: CLI, `advance --pending`, or the scheduler.

- `causal_rules` candidates need a sibling `<spec>.behaviour.json` whose recorded module digest equals
  the module being screened. Missing, stale, failed or single-arm receipts are refused by name.
- `causal_model` candidates are recorded `not_applicable` against their protocol. The SKILL.md fixture
  cannot exercise a `pipeline`/`build_estimator` strategy, so the gate names that gap instead of
  pretending. Closing it needs a model arm: a multi-asset panel through `run_engine_simulation`.
- `ExperimentRunner.DEFAULT_REQUIRE_BEHAVIOUR_EVIDENCE` is `True`; `tests/conftest.py` flips it once for
  the synthetic suite, and the gate's own tests re-enable it.

`build_candidate` no longer requires a receipt. A release is the codebase, not a strategy candidate;
requiring evidence there made an infrastructure release depend on an unrelated module and still left
admission ungated. It now records `not_required` (or `verified`, if one is supplied).

## Still open

1. **Model arm.** Until it exists, cross-sectional and ML candidates pass admission with a recorded
   `not_applicable`. That is the one class the gate does not cover.
2. **Receipt placement.** `experiments/active/` specs are tracked, so their receipts must be committed
   beside them; a `.workspace/hypotheses/` spec keeps its receipt untracked, which is how R03 works.

