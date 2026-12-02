# Test subtraction — decision record and execution checkpoint

## Result at the evidence commit

**Implemented:** 1,354 maintained source lines removed, **4.70%** of the authoritative baseline. All eight identified substantial exact-body scaffolding clusters are eliminated. Every baseline case has a disposition. The **50% source target remains unmet**.

This checkpoint records the completed implementation, direct reviews, focused verification and fault experiments. Exact-revision native acceptance and integration results belong to the resulting PR's evidence section; they must not be inferred from this pre-acceptance checkpoint. Do not deploy this change or run scored research as part of this campaign.

## Authority and source preservation

The owner approved autonomous test rationalization, isolated faults, commit/push/PR/merge on 2026-12-02, with no delegation. Production deployment/restart, scientific effects, financial/authorization semantics and sealed-data access are excluded.

- Authoritative baseline: `eedde7d2a5225f162d9641f159a65f3babaf8597`, fetched from `origin/main`. Historical counts in the request were not used as current truth.
- Candidate: branch `refactor/test-subtraction-20261202`. Machine-specific workspace locations remain in the local checkpoint.
- Implementation commits: `644c113c34433b804ffc59289643c91d8ad7ca84`, `a5d74380b0cb05e64e1f04a0b2596f3f54ac6e16`, `9960b0f664e95c0c1aa01681ed803c10ed1deada`, `d4ff8ddd1826fa39af3bf617ddff1453bfb4ec3b`.
- All faults ran in a dedicated disposable checkout. Every fault was restored; no fault is committed.
- The canonical checkout, concurrent worktrees and unrelated untracked work are preserved.
- Initial unscoped canonical Git status emitted a permission-denied warning for an untracked holdout directory. No contents were read. Subsequent canonical inspection used explicit source paths and no untracked enumeration.
- Production's current-runtime symlink was observed only. No transition, migration, restart, credentials or production effects.
- No changes to `src/`, `scripts/`, `strategies/`, dependency locks, scientific thresholds, protected inventory expectations or native acceptance.

## Measurement

Count nonblank physical lines excluding comment-only lines. Include docstrings, embedded fixture programs, fixture data and every tracked test path, plus `src/warden_ops/verification.py`, `scripts/pilot_colab_acceptance.py` and `scripts/shadow_engine_parity.py`. One-off evidence, logs and analysis commands are not maintained verification infrastructure. No source moved into production.

| Metric | Baseline | Candidate | Change |
|---|---:|---:|---:|
| Maintained tests, fixtures and outside helpers | 28,801 | 27,447 | −1,354 / −4.70% |
| Source under tests | 27,072 | 25,718 | −1,354 |
| Outside verification/helper modules | 1,729 | 1,729 | 0 |
| Standalone shared/helper modules including conftest and outside helpers | 2,128 | 2,287 | +159 |
| Substantial exact-body duplicate clusters | 8 | 0 | −100% |
| Excess source in those clusters | 76 | 0 | −100% |
| Orphan fixture files | 21 | 0 | −1,184 source lines |
| Collected cases | 1,037 | 1,048 | +11 |
| Disposition coverage of baseline cases | — | 1,037 / 1,037 | 100% |
| Semantic duplication of active obligations | Not established as a count | No removal based on assumed redundancy | Unknown globally |

The helper-module increase makes extraction cost visible: the new 185-line sandbox helper is counted, and the shared contract factory loses 26 lines. Net savings include both the helper and its deleted callers' scaffolding.

Clone matching uses normalized AST function bodies, ignores a leading docstring and includes functions with at least seven source lines. It is an exact-clone measure, not a claim that all semantic repetition is gone. The final scan includes the shadow helper in both revisions; omitting it would incorrectly report seven clusters instead of eight.

The earlier Epoch 2 deletion of 20,750 test lines is historical context, **not credited** to this campaign.

## Material changes and obligation mapping

1. **Retired fixtures:** delete 21 files under `tests/fixtures/p2_t16`, `p2_t19`, `p2_t20` and the obsolete breakout review fixture. Their test consumers were deleted in Epoch 2 commit `68fdf193f4bab34f14b47aff6dd86943f1aa3fee`. Explicit source-path searches found no current consumers. The similarly named breakout use in `scripts/run_af30_screens.py` targets `strategies/candidates/`, not the deleted fixture. Preserve the 726-line lifecycle golden fixture and the active liquidation fixture.
2. **Compile/promote setup:** share deterministic rows, lake creation, requirement defaults, policy writing, fixture-only signing, compilation wrapper, file snapshots and CLI envelope parsing in `tests/sandbox_fixture.py`. Keep J/K policy documents, signing keys, default symbols and catalog identities explicit. All 109 J/K cases and all 97 test-function ASTs are unchanged. The independent expected-bar calculation remains in J. Resolver setup remains separate because its schema-only catalog is not the same input state.
3. **Contract presets:** common hourly defaults plus explicit 5m/FX differences. Preserve unknown-contract fallback and override precedence. Sixteen field/hash comparisons cover four IDs and four override variants.
4. **Neighbor stability:** the old sequential function's seven scenarios become seven named parameter rows; add zero-tail, exact/below 0.70 retention, zero-baseline and nonfinite-neighbor boundaries. Preserve exact zero assertions as well as approximate nonzero arithmetic. One old node maps to 12 new nodes. No scientific constant changes.
5. **Shadow inputs:** reuse the existing shadow helper's OHLCV generator and scheduled-order strategy. All 20 shadow test-function ASTs, independent financial calculations and optional real-data checks remain unchanged. Eighteen comparisons establish identical schemas/values and broker-event sequences for empty, one-bar, quoted, unquoted, long/short, zero-order and stop-rule states.

6. **Recovery cleanup:** always cancel the real fixture worker in a finally block when admission assertions fail. Preserve the original 15-second deadline, real OS cancellation, debt, no-replay and no-selection assertions. A deliberately expired deadline still fails while the registered worker moves through CANCEL_REQUESTED to STOPPED_REVIEW; the failed pytest run returns in 0.76 seconds without a live fixture worker.

The native collection delta is exactly 1,036 unchanged IDs plus the one-to-12 neighbor mapping. The complete baseline node list and the explicit delta reconstruct the candidate inventory without a second redundant node dump.

## Complete family dispositions

The JSON evidence contains each family's exact source paths and owner. Cases include parameter expansions. The SLOC column counts those test files; shared helpers and fixtures are accounted separately in the complete metric.

| Behavioral obligation | Disposition | Cases, old → new | Remaining test-file SLOC | Decision |
|---|---|---:|---:|---|
| 1. Control requests and bounded observations | KEEP | 10 → 10 | 190 | Strict external requests, missing/legacy ledger handling, bounded pagination and provenance have different refusal and no-write obligations. |
| 2. Idempotent admission through every interface | KEEP | 7 → 7 | 191 | Lost acknowledgements, races and CLI/MCP routing must preserve one admission and one charge; unit outcomes cannot establish transaction and interface ordering. |
| 3. Job resources and owned process lifecycle | KEEP | 11 → 11 | 192 | CPU reservations, fencing, orphan processes, cancellation and uncertain effects require real processes and durable state. |
| 4. Unsigned releases and native verification | KEEP | 28 → 28 | 324 | Source and installed dependency bytes, exact selection, checker execution and complete scope are separate acceptance failures; ty does not replace payload validation. |
| 5. Runtime isolation, migration and recovery | REWRITE | 45 → 45 | 895 | Crash points, mismatched runtime identities, writer quiescence and no-rewind recovery require distinct state transitions and installed-runtime checks. Preserve the 15-second recovery deadline and all assertions; always cancel the fixture worker in finally when an assertion fails. |
| 6. Packaging and cross-repository adapters | KEEP | 23 → 23 | 495 | Wheel entry points, executable permissions, unmanaged collisions, path traversal and adapter contracts are installation effects, not redundant import checks. |
| 7. Remote compute boundaries | KEEP | 14 → 14 | 603 | Lease/idempotency, tar containment, clock selection, cache closure, remote failures and teardown are separate counterexamples; the synthetic pilot remains a distinct external transport witness. |
| 8. Policy, audit and CLI/MCP refusal semantics | KEEP | 55 → 55 | 573 | Typed allowlists, reviewed Git boundary, exact exit codes, no dispatch on refusal and audit failures are observable API obligations. |
| 9. Checkpoints, backups and mutation leases | KEEP | 9 → 9 | 176 | Commit attribution, backup integrity, single writer and read access under contention cannot be replaced by in-memory mocks. |
| 10. Autonomous progression and scheduler routing | KEEP | 21 → 21 | 797 | Terminal outcomes, absent evidence and busy registry require different stop/retry/no-write decisions; no production scheduler is exercised. |
| 11. Immutable contracts and external schemas | CONSOLIDATE | 73 → 73 | 401 | Only the sample_contract preset defaults are shared; all invalid external payload, immutable hash, cost and policy boundaries remain. No STATIC_COVERED retirement. |
| 12. Numerical statistics and diagnostic contracts | CONSOLIDATE | 48 → 59 | 1559 | Neighbor signs/retention are parametrized with all seven old scenarios plus five boundaries. Independent PSR/DSR/HAC, purge, audit, lottery and cost counterexamples remain. |
| 13. Family gates through the native engine | KEEP | 28 → 28 | 2623 | Positive/negative carry, parent overlays, funding clocks, cost scaling and full audit/qualification wiring differ from pure mathematical tests; preserve the Stage-1 serial witness. |
| 14. Execution accounting and native simulator oracles | CONSOLIDATE | 38 → 38 | 1370 | Share only equivalent OHLCV and scheduled-order input scaffolding. All 20 shadow test functions, independent expected arithmetic, and optional real-data calendar/scaling checks are unchanged. Auto-review blocked replacing those optional checks. Other ledger, funding, rebalancer and signal cases retain distinct obligations. |
| 15. Registry search debt and selection groups | KEEP | 34 → 34 | 1517 | Frozen historical schemas are independent migration inputs; grouping, poisoned debt, append-only transitions and correlated clone limits are not duplicate economic calculations. |
| 16. Research lifecycle and outcome memory | KEEP | 50 → 50 | 549 | Retain the 726-line historical lifecycle golden fixture, source attribution and all terminal/uncertain outcome accounting. |
| 17. Behavioral evidence at admission and release | KEEP | 11 → 11 | 199 | Admission requires evidence; release validates evidence only when supplied. Similar receipt checks protect different owners and closure/parameter bindings. |
| 18. Frozen intent, independent review and novelty | KEEP | 49 → 49 | 1090 | Frozen binding, no self-review, missing-judge refusal, immutable budgets and prior-evidence relations are distinct. Existing shared approval helpers already remove repeated setup. |
| 19. Benchmarks and incremental research | KEEP | 27 → 27 | 316 | Benchmark identities and additional research claims require independently bound outcome evidence, not just a numerical result. |
| 20. One-shot exposure and qualification | KEEP | 51 → 51 | 1987 | Synthetic claims, read-start commit ordering, permanent spend, portfolio alignment and refit training cutoffs remain separate. No actual sealed data is accessed. |
| 21. Dataset identity, provenance and provider capabilities | KEEP | 26 → 26 | 613 | Pinned bytes, declared origin, provider/data-kind semantics and namespace precedence are runtime contracts that static analysis cannot prove. |
| 22. Point-in-time gateway and exploratory fence | KEEP | 36 → 36 | 748 | Boundary timestamps, empty validation windows, labels, warmup, quotes and source-byte pins protect different leakage routes before reservation. |
| 23. Resolve, compile and promote immutable artifacts | CONSOLIDATE | 163 → 163 | 2940 | All 163 cases and assertions retained. Share only equivalent J/K lake, policy-writing, signing, envelope and snapshot scaffolding. Resolver's schema-only lake and distinct policy remain separate. |
| 24. Dataset construction and publication | KEEP | 65 → 65 | 1633 | CSV/session and crypto/funding builders have different clocks, auxiliary schemas and eligibility. Repeated-looking setup encodes independent data contracts, atomic publication and PIT failure modes. |
| 25. Causal proof, feature identity and execution binding | KEEP | 46 → 46 | 1555 | Prefix shocks, null masks, asynchronous labels, issued proofs, config/code/data drift and cache recovery are distinct; retain the cache serial witness and interaction ordering. |
| 26. Protected imports, manifests and structural guards | BLOCKED | 67 → 67 | 568 | All 67 cases retained. Auto-review rejected removing two mixed structural tests without demonstrated replacements for every constituent check. DuckDB/manifest faults were detected by original behavioral tests; remaining structural retirement not authorized by review. |
| 27. Reviewed strategy incident fixture | BLOCKED | 2 → 2 | 51 | The strict xfail documents inactive-union-bar holding-time behavior in reviewed strategy bytes. Changing that scientific behavior is explicitly outside this campaign. |

RETIRED fixture assets have zero active collected cases. No family is classified STATIC_COVERED: no runtime obligation was shown to be redundant solely because ty accepted the program.

## Historical defect classes retained

| Defect class | Historical evidence | Durable protection |
|---|---|---|
| Temporal causality and leakage | `aacf5d7`, `ba310a2` | Training/auxiliary windows, prefix/null shocks, asynchronous labels, exploratory fence and run-bound proofs |
| Invalid or mutated contracts | `c0330b9`, `6257b62` | Immutable compiled identity, external schema validation, selection-group binding |
| Statistical calculation and sign errors | `20670f3` | Independent PSR/DSR/HAC and purge checks; negative/zero/retention neighbor cases |
| Costs, funding and execution clocks | `aacf5d7`; native Engine cutover | Independent cash/fill ledgers, exact funding events, next-bar/quote execution, delayed callbacks and stress costs |
| Admission and trial-budget bypass | `6257b62`, `e855b93` | Single admission/charge, permanent search debt, frozen intent and one-shot exposure |
| Invalid state transitions and recovery | `e855b93`, `8d062e1` | Crash points, migration, no replay/no rewind, writer startup and lease ownership |
| Dataset identity mismatches | `ba310a2`, `1a3e383` | Pinned bytes, partition/catalog identity, native provider capability and readiness |
| Publication corruption and races | `23d11c9`, `76f372f`, `0491873` | Confined write paths, atomic artifacts, pin checks, re-promotion ordering and real collision cases |
| Unauthorized effects | `9f0a04c`, `c3f819f`, `9db000d`, `994c87e` | No alternate evaluator seam, sandbox seals, exact manifest coverage and dynamic import bans |
| Parent/lineage drift | `8d5eb5d`, `c7a6cc6` | Fail-closed parent resolution, pruned-parent drift and correlated group evidence |
| Cross-repository incompatibility | Existing adapter/bootstrap/packaging regressions | Wheel entry points, unmanaged collisions, executable permission and path-containment behavior |
| Checker authority drift | `f34fad6`, `e66e440` | Locked ty execution, real error rejection, complete owned scope, ignored-environment override and annotation limits |

These are distinct counterexamples. Shared input construction does not replace financial expected results, authorization ordering, transaction boundaries or real process lifecycle.

## Fault-detection evidence

All faults were single targeted edits in the disposable source checkout. Ordinary pytest selected the same original/candidate obligation. DETECTED means an assertion failed for the intended deviation, not an unrelated import or collection error.

| Obligation | Representative fault | Original | Candidate | Disposition |
|---|---|---|---|---|
| DuckDB import prohibition | Remove duckdb from banned strategy roots | DETECTED: 4 failed / 12 | DETECTED: same 4 / 12 | Retain all structural and behavioral protection |
| Exact protected inventory | Replace set equality with subset acceptance | DETECTED: 8 / 8 failed | DETECTED: same 8 / 8 | Retain all seven added-path variants and omitted-file case |
| Positive neighbor floor | Remove minimum-neighbor predicate | DETECTED: 1 / 1 failed | DETECTED: negative-tail and zero-tail, 2 / 12 | Preserve old failure; add zero boundary |
| Retention threshold | Change 0.70 to 0.69 | SURVIVED: selected original family 1 / 1 passed | DETECTED: below-retention, 1 / 12 failed | Strengthen boundary coverage |
| Contract pin refusal | Bypass pinned-versus-actual check | DETECTED: 1 failed / 3 | DETECTED: same 1 / 3 | Preserve named pin-refusal contract |

The pin fault still hits a later identity backstop: detection concerns the specific refusal contract and does not imply unauthorized promotion succeeded. The retention survival describes the selected original neighbor family, not the entire old suite. Equivalent mechanical changes have 46 direct comparisons: 28 sandbox/contract checks plus 18 shadow input checks. No claim of exhaustive mutation coverage.

Exact failed node names and JUnit/log SHA-256 values are in the candidate JSON. Raw fault files remain in the disposable checkout's `artifacts/faults/`. Production files were restored and checked with `git diff --exit-code -- src scripts tests strategies` after every fault.

## Verification and review

- Baseline native fast gate: PASS, 1,037 cases, ty 1.0.0, 218 owned Python files.
- Candidate native fast gate before the final shadow extraction: PASS, 1,048 cases, the same 218-file scope count; full final native acceptance still required.
- First focused batch: 169 passed, two existing skips. Final shadow extraction: 18 passed, the same two skips. These overlap; do not sum them into a unique case count.
- Direct equivalence: 46 passed. Exact fixture bytes and HMACs compare; only filesystem-specific leaf observations and derived entry/catalog identities are normalized.
- Fatal Ruff and changed-file unused-import checks pass. `git diff --check` passes. No dependency, production or native-rule diff.
- Direct standards review: inspected the actual diff, explicit policy/key/default separation, source counts including the helper, independent expected results and restored fault copies. A finding about approximate zero assertions was fixed in `a5d7438`.
- Direct specification review: reconciled every baseline case, fixture graph, all material deletions and historical classes. No new skip, xfail, collection exclusion, checker suppression or permanent verification framework.

Use the actual configured ty gate. Its existing tests show real invalid calls, returns, protocol implementations and assignments are rejected, while permissive Pydantic constructors and untyped-call paths still need runtime checks. Nothing here retires schema, numerical, financial or authorization behavior on static-analysis assumptions.

### Prepublication native attempt

Native verification of the prepublication candidate failed only the existing admission deadline: 1,042 suite cases passed, one failed, two skipped and one xfailed; both serial witnesses passed. All other nine native checks were green. Receipt `72930d15bdcf5a61f30365f1080c6cf76adac2e164be655401dbd3c897dfb84c`, release `f03ca6e98de6048b4a5ac88cd966ca389d03de1b666ffdfde18965f400f51724`, source `1821bb463842cb1f52fd020daefa17f70d9ae033`. The full suite took 695.94 seconds because the failed assertion left its fixture worker running until the 600-second job limit.

The cleanup fix preserves that failure and terminates the fixture promptly. The final environment also compiles dependency bytecode during frozen installation, before making it read-only; no installed bytes change during acceptance. No timing threshold, native partition or acceptance rule is relaxed. The exact final publication revision still requires a passing native receipt.

### Baseline limitations retained

Three baseline attempts are recorded without relabeling them green:

1. A foreground timeout interrupted the first full run.
2. A full attempt had six appliance errors/failures because a concurrent diagnostic command created 108 bytecode files inside the environment. Native environment-integrity checks correctly refused the drift.
3. The isolated source rerun had 1,031 passed, one recovery admission-timeout failure, two skips and one strict xfail; both serial witnesses passed. The unchanged recovery test passed on targeted rerun in 14.74 seconds.

All later campaign Python commands use `-B` and test children set `PYTHONDONTWRITEBYTECODE=1`; Numba cache stays outside the environment. Final native acceptance must use a fresh frozen, read-only, non-editable environment and synthetic canonical registry. Do not compete with it using other campaign test jobs.

The two optional real-data skips and the reviewed liquidation strict xfail remain unchanged. Other platform/permission/packaging conditions remain visible in their existing tests. No real sealed holdout data is used.

## Safe subtraction boundary and unresolved target

The demonstrated reduction is **4.70%, not 50%**. Reaching 50% would require removing another **13,047 source lines** from the candidate. The evidence does not justify deleting that protection.

The remaining source belongs to the explicitly mapped behavioral families above, three existing verification helpers, active synthetic fixtures and 20 resolved pytest fixture definitions. Large families encode different clocks, immutable identities, rejection boundaries, historical schemas, process states or financial outcomes. The source audit found no further unreferenced top-level helper: apparent candidates resolve to imported aliases. Constructor inventory found 28 EvaluationContract, 10 ExperimentResult and 35 HypothesisSpec constructions; even deleting all 979 physical constructor lines would not close the gap, and differing costs, identities, budgets and time windows make those states non-equivalent.

Automatic approval review rejected two broader proposals:

- Removing two mixed structural guard tests, because central-gate, forbidden-fallback and no-exemption checks lacked demonstrated replacements for every constituent obligation.
- Replacing optional real-data calendar/scaling checks with synthetic inputs, because that narrows their data/runtime integration coverage.

Those rejected deletions/replacements were not applied. All their assertions and cases remain. The later shadow change shares only proven-equivalent inputs and leaves all 20 test functions unchanged. The strict liquidation xfail also remains because changing the reviewed strategy is outside authorization.

This is the measured limit of the demonstrated safe retirements and consolidations in this campaign, **not a proof that 27,447 lines is a global minimum**. Further reductions would need new behavioral equivalence or stronger replacement evidence for the listed remaining obligations. The 50% objective is therefore explicitly unresolved rather than manufactured through deletion, compressed formatting, moved code or weakened acceptance.

## Commands and resumable integration checkpoint

Existing native commands and ordinary tooling are authoritative:

```bash
uv sync --frozen
.venv/bin/python -B -m warden_ops.verification --fast
.venv/bin/python -B -m ty check
.venv/bin/python -B -m ruff check --select E9,F63,F7,F82,F401 tests/sandbox_fixture.py tests/test_spec109_j_compile_sandbox.py tests/test_spec109_k_promote_contract.py tests/test_ticket04_statistical_guards.py tests/test_ticket06_shadow_engine_parity.py
git diff --check
```

The one-off native acceptance entry point is `artifacts/test-subtraction/verify_candidate.py`. It calls unchanged `build_candidate` and `Appliance.verify`, using a newly frozen environment and an empty synthetic registry. It never activates a release. Native collection uses all cases; the four-worker suite excludes only the two required serial witnesses, which run separately on the existing affinity-selected CPUs.

Before merge: fetch/reconcile latest main; require all native checks green on the exact candidate revision; inspect both serial witnesses and all selection records; publish the receipt ID, release ID, source commit, full results and evidence directory in the PR. Merge only this verified tree. After merge: fetch and verify the actual merge revision and configured CI. The PR's later evidence section records those final facts without retroactively changing the commit that the receipt verifies.

Companion evidence:

- `docs/evidence/test-subtraction-baseline-20261202.json`: exact baseline metrics, native fast result, witnesses, skips and failed/interrupted attempts.
- `docs/evidence/test-subtraction-baseline-nodes-20261202.txt`: all 1,037 baseline nodes.
- `docs/evidence/test-subtraction-candidate-20261202.json`: exact candidate metrics, full disposition/source mapping, inventory delta, direct comparisons and fault results.
- `docs/evidence/test-subtraction-fixtures-20261202.json`: baseline fixture closure and the sole parameter-name delta.
- Ignored `artifacts/test-subtraction/` and disposable `artifacts/faults/`: raw run artifacts and one-off analysis. No campaign runner or new acceptance authority is maintained in Git.
