# Astral-native migration execution checkpoint

## Authorized scope

Direct implementation, development dependencies, engineering tests, commits, PRs and verified integration are authorized. No delegation, adoption benchmark, production activation/restart, live order, scored research, scientific ledger mutation, or sealed-data access. Preserve canonical unpublished commits and concurrent worktrees. Fetch and reconcile the target immediately before every merge.

## Integrated repositories

| Repository | Candidate | PR | Merge | Verification |
|---|---|---|---|---|
| prop-production | af2c71c8d0b21c51de045cbb0541115b0b950e01 | hzminhzz/prop-production#52 | f143ac8ffc477903c0df32c43b4d836ba97947c2 | Native all gate; 428 tests on each Python 3.13/3.14; pinned companions. Strict mypy retained for verified ty annotation/call gaps. |
| copytrade-pm | c9e0f6fa63a7c8c843b2963e4300bd1e4e2bcde0 | hzminhzz/copytrade-pm#384 | 67fb73ab0ae1786693205596c7ccbcd0ca20b84b | Native all gate: core 626, market 705, adversarial 103 passed; exact-SHA receipt; 180 checked files. |
| trading-ops | 5fd98db6f26ec236275a83d2c2ca6cfbd906924f | hzminhzz/trading-ops#10 | 101ef002751c144095578a2342db8881ef042368 | Native research verification: 174 passed; 45 checked files. |
| ml4t-data-project | 5f82186bf1124250232fbf6e5b70b13379b59233 | hzminhzz/ml4t-data-project#49 | 18b6d7c6c507d0b28cc6ba1459cbd594cbf914c0 | Native offline gate: Python 3.12/3.13 each 585 passed, 2 skipped, 20 live deselected; 169 checked files. |

All four merge trees matched their verified candidate trees after fetching. None was deployed by this migration.

## Remaining work

- Quant-Lab: workspace `ws_c963c9ecbb`, isolated checkout `/home/quant/.devspace/worktrees/quant-lab-eng-1818081b`, branch `chore/astral-native-ty-20261202`, baseline `20590773c5609beac4c681cab74cd96cef83f1ae`. Native fast preflight passes pinned ty across all 217 owned files, fatal Ruff, protected inventory/AST and collection of 1,020 tests. Focused verification passes 70 tests, including 17 checker/coverage regressions. Full immutable candidate acceptance and integration remain pending. The ignored one-shot engineering helper at `artifacts/astral-ty/verify_candidate.py` invokes the native appliance over a fresh synthetic canonical fixture; it never activates a release or binds production state.
- Trading-Connector: workspace `ws_1a96790165`, isolated checkout `/home/quant/.devspace/worktrees/trading-connector-9bb75aac`, same branch name, baseline `ce546540b6426cb7b20d924e22e1ff93e4ccb684`. Development ty dependency locked/installed; remediation, native gate, documentation and acceptance remain pending. Inspect provider PLAN files before provider edits. Preserve Python 3.11 base and Python >=3.12 ML4T extras.
- Fresh fetches during Quant-Lab remediation still matched both baselines. Existing research PRs and all unrelated worktrees remain untouched.

## Quant-Lab verification route

Use only `src`, `scripts`, `tests`, and `strategies` for discovery/type checking. All tracked Python files currently belong to those roots. Preserve the native protected-manifest and AST checks. Refresh only the unsigned manifest through `uv run --frozen warden generate-manifest --maintenance`.

Run `uv run --frozen python -m warden_ops.verification --fast` and focused pytest. Commit a clean candidate, then run the full native appliance verification against an isolated synthetic canonical fixture and a separate immutable development environment. Do not bind the production appliance or real canonical ledger. Existing full-suite/witness requirements remain intact; no new performance benchmark.

Before merging: fetch current main, reconcile ordinary conflicts, rerun applicable checks, inspect the exact diff and clean status, push, create PR, and merge with the expected candidate SHA.

## Current implementation notes

- ty 1.0.0 is pinned in uv; no production dependency versions changed.
- ty checks unannotated bodies but does not require annotations or infer unannotated returns by default. Generic Pydantic BaseModel construction remains a runtime-validation boundary.
- Three narrow diagnostic suppressions retain deliberate frozen-model or forbidden-policy negative tests. No source exclusions or blanket suppressions.
- Real fixes include optional timestamp/statistic guards, generator and callback protocols, request discriminants, typed response shapes, policy-preserving dataclass copies, and read-only CLI dispatch.
- Full behavioral evidence is still pending; passing static checks is not scientific qualification.
