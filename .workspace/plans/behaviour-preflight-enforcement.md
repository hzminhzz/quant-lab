# Making the behavioural preflight unskippable

Status: **in force.** Release `d2856baf121e4ed112e9be039c0383cd1a784b2b6ea14c4ff90b1b9fc44272b9`
(commit `c2f79ed`) is ACTIVE, `verification_id 1ea3ea837303e377c61adb2bf895f8528eaf5adb47312363c096ff3c881bf8f3`,
1520 tests / 0 failures / witness 2/2, ledger preserved across all 37 tables at schema 10.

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

## The change

Enforce at the seam where a candidate is created, not in the test suite:

- `src/warden_ops/release.py::build_candidate` refuses when the candidate's module has no recorded
  behavioural pass for its exact source digest. The receipt is the script's JSON report, keyed by the
  module's sha256 and the contract id, appended to the release manifest.
- `src/warden_ops/appliance.py` carries it through install/verify like the suite result.
- Failure mode is fail-closed: a missing receipt is a refusal, never a warning.

Protected: `src/warden_ops/` is inside the manifest, so this needs a release, a fresh signed manifest and
a rollback test. Treat it exactly like any other trust-root change — one ticket, not a drive-by.

## Acceptance test for that change

1. With no receipt: `build_candidate` refuses, naming the missing behavioural pass.
2. With a receipt whose module digest differs from the candidate's: refuses.
3. With a matching receipt: builds.
4. Re-run the three historical fixtures — `dca9d9f` and `e6492bf` must produce a red receipt, `4306974` a
   green one — and confirm the build refuses for the first two.

## What landed

- `build_candidate` takes `behaviour_receipt` and refuses without it, naming the command that produces
  one. `_validate_behaviour_receipt` binds the receipt to the module's **recomputed** digest, so a
  receipt for an earlier revision of the same path is refused — the ordinary way this gate would be
  bypassed by accident.
- The receipt is embedded in the candidate manifest as a `behaviour` block and is therefore part of
  `release_id`: the release identity changes when the evidence changes. `verify_candidate` re-validates
  the block, and still accepts older candidates that have none.
- `allow_unverified_behaviour=True` is the only bypass, and it records `status: unverified_override` in
  the manifest for the life of the release. Bootstrap and the mechanism tests use it explicitly.
- `tests/test_behaviour_receipt_gate.py` covers the four acceptance cases. The three historical
  fixtures are unchanged: `dca9d9f` and `e6492bf` produce red receipts, `4306974` a green one.

## Release ordering — this change cannot be bootstrapped by itself

`verify_candidate` is the only strict validator of the candidate manifest, and the **installed** appliance
carries its own copy at `quant-lab-appliance/current/src/warden_ops/release.py`, which still demands an
exact key set. A candidate built by the *new* builder always carries a `behaviour` block, so the *old*
verifier refuses it with `unsupported candidate contract` — a message that says nothing about the cause.

Consequence: the first release containing this change must be built with the **appliance's** own
`build_candidate` (old, key-set-strict), against the new source tree. Only after that release is ACTIVE
does the new builder exist on the path the recipe tells you to use. Building the upgrade with the new
builder produces a candidate the current appliance cannot install.

`appliance.py` itself does not compare key sets — it reads `source`, `dependency_lock_sha256` and the
ledger range — so nothing else in the appliance needs to change with this.

## Proved against the running appliance

Four builds through the ACTIVE runtime (`current/src`), not the worktree:

| Case | Result |
|---|---|
| no receipt | REFUSED — `candidate build requires a behavioural preflight receipt (uv run … preflight_behaviour.py …)` |
| receipt with a stale digest | REFUSED — `behavioural receipt is for different module bytes (000000000000 != bf8a6339eade)` |
| `allow_unverified_behaviour=True` | BUILT — manifest records `behaviour=unverified_override` |
| live receipt for the current module | BUILT — manifest records `behaviour=verified` |

The receipt used was produced by `preflight_behaviour.py` on the shipped R03 module and reports
`synthetic_clock` 329 held bars / 1 entry and `real_train` 20 entries over 2,753 held bars on
2022-10..12 bars.
