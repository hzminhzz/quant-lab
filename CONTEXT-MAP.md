# Quant-Lab context map

Start with [AGENTS.md](AGENTS.md) and the current task scope. Then choose the
relevant row below. Read deeper documents only when that branch needs them.
This index changes no permissions or scientific rules.

## Locate the task

| Task or uncertainty | Read next | Authoritative evidence to inspect |
|---|---|---|
| Begin or resume a research objective | [AGENT_RUNBOOK.md](AGENT_RUNBOOK.md), [WORKFLOW.md](docs/WORKFLOW.md) | Actual checkout/runtime identities and current Warden receipts; dated reports are context |
| Resolve terminology | [CONTEXT.md](CONTEXT.md) | Follow the named domain owner when implementation conflicts |
| Design the whole system or its interfaces | [ARCHITECTURE.md](docs/ARCHITECTURE.md) | Current source seams cited there; target capabilities are explicitly marked |
| Implement control actions, recovery or authority | [AGENT-CONTROL-CONTRACTS.md](docs/AGENT-CONTROL-CONTRACTS.md), [delivery plan](docs/AGENT-CONTROL-PLAN.md) | Public behavior and existing registry/approval owners; no duplicate scientific authority |
| Understand an architectural trade-off | [Trusted appliance ADR](docs/adr/2026-11-27-trusted-research-appliance.md) | Current maintenance delegation and scientific effect boundaries; earlier control/release ADR is history |
| Choose/compile data for a thesis | [DATA-REQUIREMENT.md](docs/DATA-REQUIREMENT.md), [VENUE-POLICY.md](docs/VENUE-POLICY.md), [ml4t-data guide](docs/ml4t-data/README.md) | Resolver/compiler and signed policy; declared universe, clock, provenance and bytes; provider and validation contracts from the pinned library |
| Admit, revise, compare or close research | [RESEARCH-GOVERNANCE.md](docs/RESEARCH-GOVERNANCE.md), [diagnostic methods](docs/ml4t-diagnostic/README.md) | Frozen intent/review, candidate/lineage debt, operation receipts and paired evidence; DSR/CPCV/HAC-IC method definitions behind the gate numbers |
| Write a strategy module's features | [ML4T-FEATURES.md](docs/ML4T-FEATURES.md) | The `ml4t-engineer` registry at this checkout's pinned version; protocol seams in `src/warden/protocols.py` and `signal_strategy.py` |
| Reason about fills, costs or funding | [ml4t-backtest guide](docs/ml4t-backtest/README.md) | Execution semantics in `src/warden/engine_sim.py` and `signal_strategy.py`; the gate's own numbers, not the library's defaults |
| Recover a failed or interrupted step | [BLOCKER-RECOVERY.md](docs/BLOCKER-RECOVERY.md), [EXIT-CODES.md](docs/EXIT-CODES.md) | Admission/effect status first; existing receipt before retry |
| Find previous failures or related studies | [Outcome-memory history](docs/RESEARCH-OUTCOME-MEMORY-20261102.md), current lessons and outcome index | Current registry plus unreconciled branch evidence; historical counts are dated |
| Prepare release or production migration | [Operations](docs/AGENT-CONTROL-OPERATIONS.md), [Trusted appliance ADR](docs/adr/2026-11-27-trusted-research-appliance.md) | Actual permissions, immutable release, compatible ledger, exact gate receipt and separate scientific decisions |
| Review pre-Epoch-2 history | Git tag `archive/pre-v2-20261130` | Pre-refactor strategies, experiments, and legacy v1 contracts are preserved read-only in that tag |

## Ownership map

| Domain | Owns | Consumes |
|---|---|---|
| Principal decisions | Objectives, scientific policy, protected authority | Reviewable effects and their evidence |
| Data resolution | Semantic requirements, pinned artifacts, policy-derived contracts | Actual lake metadata and immutable policy |
| Research governance | Intent, conformance, novelty, candidate/lineage allowance, selection debt and exposure | Data/code identities and prior evidence |
| Scientific evaluation | `ExperimentRunner` owns verify/screen/trial/audit and idempotent `advance_spec`; `EvaluationKernel` owns native execution | One prepared frozen subject, existing gates and ML4T |
| Evidence | `ResearchRegistry` owns admission, publication, lifecycle projection and frozen-request recovery | Original receipts; metadata-only reads never attest artifact integrity |
| Agent control | Situation, plans, action/receipt interface, continuation and resource coordination | Existing domain rules; never another scientific ledger |
| Trusted appliance | Verified immutable runtime, additive migration and recovery | Exact candidates, full verification, observed writer state; no scientific approval |

## Reading and truth rules

- Current permissions come from the applicable operating contract and explicit
  authorization; a target design is not an approval.
- Current facts come from actual source, state and evidence. Surface disagreement
  between policy, documentation and implementation instead of silently choosing
  the convenient version.
- Preserve immutable reports and original outcomes. Add a correction or new
  scoped finding rather than retroactively making old evidence look current.
- Use VERIFIED / INFERRED / HYPOTHESIS / UNKNOWN for claims, and keep engineering,
  scientific qualification, deployment and trading authority separate.
- Proposed control operations are unavailable until advertised and verified.
  Use the current runbook's supported interface in the meantime.

## Compiled context & Repomix views

- **1-read live inventory:** [.repomix/REPO_ATLAS.md](.repomix/REPO_ATLAS.md) — auto-generated table of active `contracts/*.yaml` × dataset manifests × attestations, SQLite `SCHEMA_VERSION` tables/triggers, CLI/policy authority matrix, and `src/warden*` module map. Refresh via `uv run --frozen python scripts/aistudio/build_atlas.py`.
- **Repomix Agent Skill (Hermes & Agy):** `quant-lab-codebase-ref` (`.agents/skills/quant-lab-codebase-ref/`, symlinked to `~/.hermes/skills/` and `~/.agents/skills/`). Refresh via `uv run --frozen python scripts/aistudio/pack.py --skill`.
- **Focused Repomix domain views:** `uv run --frozen python scripts/aistudio/pack.py --view <domain> -o /tmp/view.xml` (`core-map`, `gates`, `data`, `qualification`, `ledger`, `research`), or `--mode twin --targets ...` for an AST-closed executable twin.
