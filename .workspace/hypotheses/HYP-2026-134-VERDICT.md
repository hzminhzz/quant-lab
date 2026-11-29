# HYP-2026-134 — R03 Stage 1 verdict: REJECTED

**Verdict:** R03, the ES cash-session noise-area continuation, is rejected at Stage 1 on the frozen
validation window. Five of five rules-ts gates failed. No revision was pre-registered, so this is the
terminal scientific outcome for this intent; `warden spec-status` reports `STAGE1_REJECT` with
`retry_allowed: false`.

## Identities

| Item | Value |
|---|---|
| Hypothesis | `HYP-2026-134`, `rules_ts`, module `strategies/candidates/r03_es_noise_area.py` |
| Contract | `SANDBOX_INDICES_1M_7381EF383C`, spec_hash `a96693156bdf2e72` |
| Dataset | `sandbox_indices_1m_7381ef383c98_r1`, sha256 `64264789f978daa061a2aa8c4167e8b6df28dc5139a3e8e2b6c4843b39248ddc`, 2,534,866 bars, 2018-01-02..2025-06-30, provenance `unknown` (provider CFD proxy) |
| Contract policy | `c53df32377303b883897bbfc0e36d300e5ff208a797dbf4acb6b471f8ae36035`, group `LEGACY_INDICES_1H` |
| Research intent | `4ec20863d92a0663574def988636aebf3a631ee75667ed8d9c80ff2011f28ed0`, approved by `quant-lab-owner` |
| Candidate | `493ad937a4e9663f48eafb06d290af22c8d5e8dd832876eb96e9b86b6b75424a`, binding `b6ddc96c…4a01`, code `55a1fe54…1defe` |
| Conformance | `3527d0eb6c272ae694a009acc2e7dc2818011c092730b20a1f50a8aa684db93b`, independent reviewer `delegate-independent-review-r03`, verdict PASS |
| Screen receipt | `493ad937…5424a` FINALIZED, attempt `ATT-74e5a3c40666390c-001`, outcome **REJECT** |
| Returns tape | sha256 `a8cdc4a7852622cf7e684e6b6dcba4e948d84208cb164d0074833eb1687a5c82`, 853,890 validation timestamps, epoch `ml4t_backtest_engine_v1` |

## Stage 1 gates, as evaluated

| Gate | Requirement | Observed | Outcome |
|---|---|---|---|
| Trade edge | `> 1.5 x one_way_cost` = 3.0 bps | **1.68 bps** | fail |
| Profit factor | `>= 1.15` | **0.977** (closed trade; bar PF 0.984) | fail |
| Time in market | `>= 5.0%` | **4.883%** | fail |
| Block bootstrap | `p < 0.05` | **0.22** | fail |
| Trimmed Sharpe | `> 0.0` | **−64.11** | fail |

Supporting numbers: conditional edge **+1.479e-06 per bar** (+0.0148 bps), average holding **113.5
bars**, 410 entries and 410 exits over 691 sessions in the independent reviewer's reproduction.

## What the result means

The frozen mechanism does produce trades — 410 of them, at the twelve decision checkpoints, filled at
the next open, flat by the close — and their conditional return is positive per trade at **+1.68 bps**.
That is less than half the 4 bps round trip the contract charges, so the strategy loses money after
costs, and the block bootstrap cannot distinguish the conditional edge from zero (p = 0.22). A profit
factor of 0.98 says the same thing from the trade distribution: gains and losses are symmetric, with a
slight excess of losses.

The mechanism is therefore **not supported** on the ES cash-session proxy. This is a rejection of the
hypothesis as specified, not a claim that price never continues after a range break.

Two honest qualifications:

- **Time in market misses the 5% floor by 0.12 percentage points** (4.883%). This is the only gate that
  is close, and it is also the one I am least entitled to react to: raising entry frequency would mean
  loosening the band or dropping the VWAP confirmation *after* seeing the result, which is exactly the
  parameter shopping the intent forbids. The gate fails and stays failed.
- **`market_eligible: false`** is reported separately from the gate outcome: it follows from the
  dataset's `unknown` provenance (a provider CFD proxy), which was declared before registration and is
  not a scientific finding about the mechanism.

## Defects found and fixed before the slot was spent

1. Session bookkeeping keyed on the local calendar day instead of the cash session, which made the
   module a silent no-op on the 24h panel (0 fills over 84,688 real bars). Found by the first
   independent review, which refused the candidate; recorded as `ed7c237d…` and retained.
2. Entry size `1/(1+2c)` = 0.9998 funds the round trip but not the gap to the next-bar open, and a real
   gap aborts the run. Entry is now 0.95, capped by the fundable ceiling; see amendment 01.
3. A leftover-position guard now forces a flat book at the session open if the broker still holds a
   position, so a missed flatten cannot persist invisibly.

## Limitations that remain

- The price is a Dukascopy index CFD proxy, not an ES exchange fill; volume is provider quote volume
  used only as a VWAP weight. A proxy screen cannot establish venue-specific execution economics.
- The validation window is historically exposed exploratory evidence, not a fresh holdout.
- The approved intent text still states the 0.9998 entry size while the module enters at 0.95. The
  independent reviewer verified the deviation is gate-neutral (identical Stage 1 verdict, PF, edge,
  time-in-market and bootstrap at either size) and funding-necessary, but the principal should ratify
  the sizing line, because the registry refuses to amend an approved intent in place.
- The implementation's focused tests do not pin the checkpoint-exit branch, the no-re-entry guard, the
  VWAP accumulation window or the zero-weight guard; the reviewer closed that gap by re-implementing
  the rules independently (187/187 sessions matched, sigma identical at 2,508 decisions).
- Known exposure of the group: this attempt joins `LEGACY_INDICES_1H`, whose selection identities now
  stand at 53, and the DSR denominator at Stage 3 (never reached here) would have carried it.

## Retained evidence

Nothing was deleted or rewritten. The refused candidate and its review, the amended implementation,
the approved intent, the superseded sizing note, the Stage 1 tape and its digest, and the attempt row
are all in `registry/registry.db` and under `.workspace/hypotheses/`.

## Correction (2026-11-29)

Amendment 01 originally attributed the 0.95 entry size to next-open gap risk. Measured afterwards: at
`gross = 1.0` on a 24h grid, gaps of +3% to +288% to the fill bar all fill cleanly, because the executor sizes
against cash at fill time. The real cause is cost and margin headroom — `1.0` is rejected outright and
`1/(1+2c)` = 0.9996 leaves exactly zero margin. The constant stands; the stated reason in amendment 01 §2, the
module comment and the hypothesis sizing row has been corrected.
