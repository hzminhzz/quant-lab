# Autonomous blocker recovery — quant-lab

Adapted from [copytrade-pm PR #17](https://github.com/hzminhzz/copytrade-pm/pull/17), merge `d3e0ce916c2f0b64ad36593f55b261607ec0cbdd`. This is an **execution/continuation protocol**, not an override of Warden, frozen contracts, or statistical thresholds.

## Discovery first

Default to the **cheapest valid falsification**, not complete datasets. The
research objective is an evidence-backed decision about the mechanism. Data
acquisition is a dependency, not an independent completion metric.

| Current decision | Sufficient evidence | Upgrade only when |
| --- | --- | --- |
| Stage 0 / discovery | Existing committed OHLCV or a truthful proxy; native fenced training checks; minimum justified universe, cadence, history and warmup | Missing information prevents the mechanism from being tested at all |
| Stage 1 / screen | Eligible, separately frozen proxy contract; causal signal, realistic delayed execution, positive modeled costs, fixed validation and attempt accounting | A recorded screen warrants advancing the same candidate |
| Robustness | Existing Warden gates, cost/latency stress, negative controls, independent OOS evidence | A surviving result depends materially on higher-fidelity economics or source semantics |
| Execution qualification | Venue-specific prices, funding/financing, clocks, liquidity and applicable prop-firm constraints | Separate qualification and capital decisions |

Apply this sequence at intake and on every data refusal:

1. Name the next research decision and the specific observable essential to it.
   Resolve existing committed sources first. Reuse native aggregation, joins and
   loaders; prefer an adequate historical window over lifetime coverage.
2. If the exact requirement is unavailable, choose the smallest scientifically
   defensible alternative **before observing scores**. Preserve the original
   thesis and refusal. Freeze a separately labeled proxy or reduced-scope
   variant under the existing lineage, intent and selection-budget rules.
   A proxy that changes the mechanism is a different research question, not
   evidence for the original thesis.
3. Run the eligible native Warden path once its actual admission prerequisites
   are satisfied. A training-only compilation is technical evidence, not a
   screen. Preserve normal scoring, cost, causality, conformance and holdout
   gates. If no eligible path exists, prepare the precise missing decision
   and continue another eligible hypothesis.
4. Before acquiring or repairing new data, record in the existing plan or
   recovery receipt: the blocked decision, indispensable observable, cheaper
   alternatives rejected and why, minimum symbols/cadence/date span, estimated
   cost/bytes, and a stop condition. Use the existing producer writer and
   retained partitions. A direct, explicitly scoped data-maintenance objective
   is a separate legitimate reason for acquisition; do not infer it from a
   strategy request. One bounded recovery pass per unchanged blocker is the
   default. Further work requires new evidence of necessity, a surviving
   candidate, or explicit owner scope. Otherwise defer the dependency, retain
   its refusal, and move on. No new approval workflow or ledger is needed.
5. Close the campaign by recording each hypothesis's actual research outcome
   or precise outstanding prerequisite. Full catalog readiness, download
   percentage, test count and lifetime coverage are not substitutes for
   research results. Do not restart a deferred acquisition simply because
   another agent or session encounters the same gap.

Practical defaults: OHLCV and native resampling before historical ticks; a
qualified historical subset before a whole-store rebuild; known funding rates
and explicitly modeled causal notionals for eligible proxy economics before
exact settlement marks; prior-publication volatility inputs before unavailable
same-time observations. Keep omitted symbols, modeled costs and changed clocks
visible in the separately frozen variant. Flat zero-volume observations may
be valid quotes; diagnose their actual source semantics, use existing approved
rules, and retain non-executable liquidity caveats. Revised macro/COT values
cannot be treated as original vintages. True PIT membership, causal availability,
structural validity, immutable source identity, honest uncertainty, existing
statistical thresholds and protected holdout isolation are non-negotiable.
Nothing here changes signed venue policy, scientific admission or producer
publication authority. Prefer deferring an uneconomic thesis over extending
infrastructure just to make every thesis runnable.

## RECOVER — execute to objective completion

On `BLOCKED`, source/API failure, missing bid/ask, failed test, insufficient coverage, tool outage, `JUDGE_UNAVAILABLE`, invalid hypothesis, or Warden rejection:

1. **Keep the requested objective.** Record the failing stage, exact error, original hypothesis/contract ID, dataset path and SHA, decision cutoff, evidence location, and current Git/other-session changes. Protect immutable trial and raw-data records.
2. **Inspect effects, then diagnose narrowly.** Read the existing spec/attempt receipt before any retry. A timeout or lost response may follow a committed admission. Reproduce an engineering failure with an isolated fixture or a proven pre-admission check; never rerun scored work to diagnose it. Distinguish implementation fault, data/contract mismatch, external authority/outage and scientific falsification. Check actual catalog/quality evidence before declaring data unavailable.
3. **Compare remedies.** Apply discovery first above: inspect native accepted inputs, an eligible proxy (see [DATA-PROXY.md](DATA-PROXY.md)), and an unaffected symbol/window/candidate. Use exact CME data ([SYNCSTER-CME-RESEARCH.md](SYNCSTER-CME-RESEARCH.md)) or source repair only when needed for the current decision. Choose the smallest reversible remedy or defer. Respect provider quotas, frozen scopes and the acquisition stop condition.
4. **Implement and verify.** Repair the bounded authorized dependency, or prepare the narrower prospective study. A changed data basis needs a separately versioned contract and governed intent/revision; economically related work retains its existing lineage and selection debt. Preserve frozen bytes and record drift instead of replacing a failed hash. Test the original engineering failure and required causality/cost/provenance behavior in isolation.
5. **Resume the original campaign.** Call the real Warden CLI with the approved contract. Record the screen/attempt and move to the next eligible dependency. If one window/contract cannot be supported, label *that result* blocked and continue other eligible work. A hypothesis genuinely falsified at Stage 1 remains rejected; move to a **distinct thesis**, preserving selection counts and budgets.
6. **Close against the objective.** Report implemented changes, actual tests, trial/evidence IDs, the research-stage result, what remains unqualified, and the precise action only a principal/external provider can take. A chat session does not continue in the background without a verified automation.

Bound technical retries before admission. After a possibly admitted effect, inspect/reconcile its receipt; no new request, source or identifier may evade the original charge. Change a diagnosis when repeated checks add no information. A source/scope change still needs its applicable frozen policy and intent. Repair authorized reversible issues autonomously and resume the objective.

## Blocker routing

| Observation | Required recovery, then resume | Legitimate narrow status |
| --- | --- | --- |
| `QUOTE_SIDE` missing bid/ask, but vetted OHLCV exists | Preserve quote contract; use a separately versioned `NEXT_BAR` CFD proxy contract with explicit costs for Stage 0/1 and proxy-only Stage 3 stress | Original quote-lineage `BLOCKED_EXECUTION_DATA`; proxy `PROXY_SCREEN` / `PROXY_STRESS_ONLY` |
| Exchange futures signal history needed | Test whether the mechanism needs exchange-specific observations. Use the cheapest eligible locally pinned source: vetted Dukascopy CFD for proxy-compatible Stage 0/1 and proxy-only Stage 3; SHA-pinned Syncster CME ES/NQ 15m when actual futures semantics matter. Verify the required session and roll integrity | `CME_SOURCE_PINNED` / `PROXY_SCREEN`, **not** blanket `BLOCKED_DATA` |
| Missing most-recent data **outside** the fixed historical screen | Run on the approved historical study window; never require bars after its `val_end`; preserve protected holdout | `FUTURE_TAIL_NOT_NEEDED` |
| Corrupt candles, missing bars inside validation, ambiguous timestamp or stale catalog | Verify existing eligible generation/window first; bounded upstream repair only if indispensable, otherwise isolate the affected instrument and prepare a separately frozen study | `BLOCKED_SOURCE` for affected dataset |
| No factual bid/ask or target-venue fill economics | Model spread/fee/slippage under a proxy contract, run sensitivity; withhold executable fill and capacity claims | `PROXY_ECONOMICS_ONLY` |
| Missing perpetual funding, roll/contract continuity, financing or PIT source features required by the thesis | Distinguish essential signal inputs from execution economics. Use truthful approved proxies/model assumptions only for a separate eligible research question; acquire essential observations within the justified scope or defer. Never replace unknown economics with zeros | `BLOCKED_REQUIRED_FEATURE` |
| Vendor quota/network timeout or judge unavailable | Bounded backoff; use authorized local catalog/cache and continue offline independent work; record `JUDGE_UNAVAILABLE` if applicable | `EXTERNAL_BLOCKED` only for the dependent operation |
| Broken tests, import/package error, wrong source location | Inspect actual repo and dependencies; fix, test, resume | `ENGINEERING_BLOCKED` only if no safe remedy exists |
| Genuine Stage 1 rejection, DSR failure or robustness failure | Record falsification/attempt; proceed with next distinct approved hypothesis without relaxing thresholds or resetting counters | `FALSIFIED` for the tested hypothesis |
| Protected effect needs additional authority | Complete a reviewable packet with exact subjects, evidence, consequences and missing authority; continue independent eligible work; the principal decides through an authenticated available channel | `AUTHORIZATION_REQUIRED` for the precise effect |

**Fail closed on the affected claim, not on the entire research program.**

## Data-recovery authority

- The principal's **2026-11-01** standing approval covers **Dukascopy CFD OHLCV as a research proxy through proxy-only robustness** for suitable index/FX strategies, not exchange futures/venue fills, and not changing an existing frozen Warden contract. It is not approval for live orders, protected holdout reads, silent data substitutions, weaker thresholds, arbitrary vendor charges, or deployment.
- Warden `src/warden/provenance.py` validates exact dataset path/digest/manifest and does **not** permit cross-contract fallback. A source change therefore needs a **new versioned contract, dataset manifest and provenance pin** approved under the existing contract-governance procedure. Existing history remains immutable. The agent should prepare and verify this work rather than repeatedly asking whether CFD data may be used.
- Historical CFD may be actual `verified_market` data for its own feed; that label is **not** a claim that futures/target-broker economics were observed. Require `resolve_dataset(...).eligible_market` to be true and inspect the reason **before** a market-data-backed screen; the current resolver may return ineligible metadata without raising. Keep proxy-only and `TARGET_VENUE_UNVERIFIED` explicit in summaries. These labels are report annotations, not persisted Warden verdicts.
- `NEXT_BAR` uses observed next-bar **open** prices; a signal at bar `t` cannot fill at a price from `t` before it was known. Protect `available_at`/decision-clock ordering and the Warden execution delay. Do not synthesize bid/ask or backdate publication times.
- Native Warden statistics, cost floors, RG-03/04 candidate/lineage limits and raw operation accounting, inherited selection debt, 1.5x/2x cost stress, +1-bar latency, six-check audit and one-shot holdout rules remain binding. The same frozen screen/full candidate shares one slot; a fixed stress is not a free selectable revision. Research passes and live-trading authorization remain different claims.

## Source of truth and closeout

Current code, the `ml4t-data` catalog and live stored quality evidence, SHA-pinned datasets and registry are authoritative for present facts. Repository docs govern process; OptMem is recall, not proof. An unavailable independent judge permits reversible work, never invented review or self-approval of a protected action.

**Durable failed-strategy memory (2026-11-02):** Before choosing, registering or screening another candidate, run `uv run --frozen python -m warden_ops.research_outcome_memory --inventory`, consult `docs/RESEARCH-OUTCOME-MEMORY-20261102.md`, and check the separate `docs/research-outcomes/branch-result-index-v1.json` for PR #40–42 outcomes not yet in the primary SQLite. Warden's advance path consults outcome memory before scientific progression, refusing known identical failures, duplicate identities and unresolved prior blockers. A repository wrapper does not prove that a host schedule is installed or active. No dataset refresh, hypothesis alias or branch change silently turns REJECT/REVISE into a new opportunity or resets trial/selection debt. A distinct, independently justified study needs prospective governed scope/cutoffs; related work retains its lineage and debt. A Stage 1 PASS is not a Stage 3 qualification.

Resume from the current receipt state using [WORKFLOW.md](WORKFLOW.md). Verify integrity and prospective prerequisites before a new action; retrieve existing results instead of repeating them. NEW approved work may enter the funnel, an identical STAGE1_PASS may advance once, and REJECT/terminal/uncertain work follows its recorded disposition or reconciliation path. A proxy result remains proxy evidence. Preserve the objective until its completion condition is met or only specific external/principal blockers remain. The [target control contracts](AGENT-CONTROL-CONTRACTS.md) formalize this loop; they are not yet executable capabilities.
