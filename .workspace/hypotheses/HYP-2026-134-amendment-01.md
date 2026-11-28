# HYP-2026-134 — amendment 01, recorded before any scored evaluation

The research intent approved on 2026-11-29 (`4ec20863d92a0663574def988636aebf3a631ee75667ed8d9c80ff2011f28ed0`)
is immutable by design: `research_intent.approve` refuses any material plan change for an already-approved
hypothesis and directs the owner to register a related hypothesis instead. Two implementation details of that
frozen plan turned out to be wrong in a way the plan could not contain, and both were found **before any
screen, trial or admission existed** (the ledger holds 0 screen receipts, 0 trials, 0 admissions). Nothing here
was chosen after observing a return, a Sharpe, or a P&L. This note records what changed, why, and what did not.

## 1. Session bookkeeping was over the local calendar day (defect; fixed)

The approved plan says the strategy trades the cash session. The module instead keyed its session on
`timestamp.astimezone(America/New_York).date()`. On the contract's continuous 24h grid that made `_bars` count
every bar of the date (~1335, never 390), took `_open` from the local-midnight quote, accumulated overnight
volume into the VWAP proxy, and never satisfied the completeness predicate — so the 14-session noise history
stayed empty and the strategy never placed an order at all.

Independent conformance (reviewer `delegate-independent-review-r03`, review id
`ed7c237da591bf0fb5a482688cbcbe85758e8b5ae95b8268346338af79376566`) found it and refused the candidate on
2026-11-29 after reproducing 0 fills over 84,688 real bars.

Fix: the session opens on the first bar in 09:30..15:59 New York time and is finished exactly once, when a bar
outside that window arrives. Verified on the shipped sorted panel: `_bars` = 390, `_first_minute` = 570,
`_last_minute` = 959, `_open` = 5127.749 on 2024-03-04 (the true 09:30 open; the midnight quote was 5132.47),
and history grows by exactly one complete session per day. The regression test now feeds the same 1,440-bar
shape the contract ships, so it fails on the old code.

This is a correction toward the plan, not a change to it: no rule, threshold, checkpoint, window or verdict
criterion moved.

## 2. Entry size: the plan's arithmetic was insufficient (documented deviation)

The plan states the entry is "at the fundable gross 1/(1+2c) = 0.9998", reasoning that a cash account cannot
buy 1.0x notional and still pay the round trip out of the same equity. The reasoning is right and the number is
wrong: the entry fills at the **next** bar's open, so the size must also survive the gap between the decision (this reason is corrected below)
close and that open. At 0.9998 a real gap rejects the order and `allow_leverage=False` turns that into
`LeveragePolicyError` — the run aborts rather than scoring (observed on 2022 bars at the first attempt).

The module now enters at `ENTRY_GROSS = 0.95`, capped by `fundable_gross(c) = 1/(1+2c)` as the hard ceiling, and
`configure_strategy` refuses any contract that would need leverage or whose gross cap sits below the size.
5% headroom is about nineteen times the measured one-minute holding volatility (26 bps) and roughly a hundred
times the round-trip cost.

What this does and does not affect: it scales the position, so any return, Sharpe or profit factor is reported
at 0.95 gross instead of 1.0 — a uniform ~5% reduction that cannot change the sign of an edge or any gate
verdict. It changes no rule, no threshold, no checkpoint, no exit, no fold, no cost assumption and no test.
It was fixed before any outcome was computed, and the mechanism under test is untouched.

## 3. Leftover-position guard (added, no rule change)

The reviewer noted that a flatten whose fill was missed would be invisible for the rest of the day. At the first
bar of each session the module now asks the broker for open positions and, if any remain, submits a forced flat
before evaluating.

## What the record should show a later reader

- The approved intent is unchanged and remains the authority for the mechanism; the two items above are an
  implementation correction and a sizing illustration corrected for next-bar gap risk.
- The refused candidate remains in the ledger with its review. It was not deleted, overwritten, or replaced by
  a passing review of the same bytes.
- No parameter search occurred, no gate was lowered, and no holdout was read.

## Correction to section 2 (recorded 2026-11-29, after the run)

Section 2 says the size "must also survive the gap between the decision close and that open". That reason is
**wrong** and the measurement is unambiguous: on a 24h synthetic grid at `gross = 1.0`, gaps of +3%, +16%, +94%
and +288% to the fill bar all fill cleanly, because the executor sizes the order against cash at fill time
rather than against notional at the decision price. A price gap alone never causes the rejection.

What is true, and what actually happened on real bars: a `1.0` target is rejected outright (notional plus
transaction costs exceed equity), and `1/(1+2c)` = 0.9996 funds the round trip with exactly zero margin, so
costs, rounding or any marked move against the position rejects the order. `0.95` is therefore a **cost and
margin headroom** constant, not a gap hedge. The constant itself is unchanged and still correct; only the
stated reason is corrected here, in the module comment, and in the hypothesis sizing row.

The candidate that was scored (`493ad937…`, commit `4306974`) carried the incorrect comment. Editing the
comment afterwards means HEAD no longer reproduces the scored bytes; the ledger's recorded
`strategy_code_sha256` and the named commit keep that auditable, and no executable logic changed.
