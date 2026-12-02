# Agent control: implemented source and operational boundaries

This guide describes the AC source and maintenance lifecycle. The
[appliance acceptance and cutover report](AGENT-CONTROL-APPLIANCE-ACCEPTANCE-20261127.md)
records the actual installed runtime, canonical migration, preservation and live recovery.
The approved architecture, contracts and acceptance matrix remain in AGENT-CONTROL-PLAN.md. Engineering tests use isolated synthetic fixtures.
The original scientific ledger and its existing Warden/ML4T owners remain authoritative.

## One typed application

The native CLI and reviewed stdio MCP tool `warden_control` call the same
`warden_ops.control.Control`. Requests require schema_version 1, reject extra
fields, and have a 128 KiB wire limit. The CLI prints one typed JSON result.
A typed request refusal exits 2; the existing CLI exits and run sentinels remain
unchanged. MCP also retains its pre-existing requirement that executed specs and
strategy modules be committed and unchanged under the allowlisted paths.

| Operation | Meaning and effects |
|---|---|
| observe | Read-only checkout, runtime, ledger, authority and continuation facts; default summary at most 12 KiB |
| inspect / capabilities | Request/result schemas, effect ownership, availability and permission requirements |
| inspect / findings | Derived ledger/index/lesson findings, source revisions, scope, conflicts and omissions |
| prepare | Freeze the exact plan and relevant metadata/code revisions; no reservation, strategy import or data scoring |
| act | Revalidate and call existing Warden screen/backtest admission; preserve the original request-to-receipt link |
| receipt | Read original recorded disposition; artifact eligibility remains unknown unless the existing owner rechecks it |
| reconcile | Explicit interrupted-review disposition under the existing writer lease; no refund or repeat scoring |
| enqueue | Persist a bounded objective and exact action plan; science is admitted only on dispatch |
| job-status | Read durable progress, resource reservations, fence, costs and stop disposition |
| cancel-job | Cancel an undispatched job or request a running owner to stop; free resources only after actual exit |
| recover-job | Reconcile an abandoned supervisor using its durable lease and process-session identity; retain capacity if exit is unverified |

`ok` describes completion of the requested interface operation. A completed
screen can have `recorded_verdict=REJECT`. It is not eligible to advance because
transport succeeded. `current_eligibility=UNKNOWN` is intentional for a stored
passing verdict: subsequent approval, artifact and domain checks still apply.

Agent/operator examples:

```bash
uv run --frozen warden control --json
uv run --frozen warden control --request '{"schema_version":1,"operation":"inspect","view":"capabilities"}' --json
uv run --frozen warden control --request '{"schema_version":1,"operation":"inspect","view":"findings","hypothesis_id":"HYP-EXAMPLE","limit":5}' --json
```

After prepare, persist and submit that exact returned plan with a durable request
ID. Do not reconstruct it after losing a reply. An identical submission returns
the existing receipt; a changed payload under the same ID is refused. A missing
or old ledger is observed explicitly. New control mutations require an already
migrated schema 10 ledger and never authorize that migration implicitly.

Without the installed launcher (`/home/quant/dev/quant-lab-appliance/warden`) or an explicit
runtime observer, runtime identity remains unavailable. The launcher supplies its actual
appliance observer and retains the caller's checkout identity separately. Scientific authority
checkout identity separately. Scientific authority remains unverified unless its existing
owner establishes it. Handoff publishes context without migrating the ledger, hashing
trial artifacts or presenting an unevaluated eligibility result as a pass.

## Bounded objectives and recovery

`python -m warden_ops.job_runner --root <checkout> --registry <ledger> --job <id>`
supervises a previously enqueued exact action. It is an entry point for the trusted
Warden owner. It is not a replacement scientific runner and it is not a claim
that arbitrary strategy imports in that owner are sandboxed.

The canonical schema adds append-only job identity/events and one immutable host
resource policy. The default reservation ceiling is 4 CPUs, 8 GiB RAM and 16 GiB
logical I/O. Jobs reserve distinct available CPUs. The process supervisor applies
CPU affinity, per-process address-space/CPU/file-size limits, wall time, sampled
tree RSS/I/O limits, and cancellation checks. Thread-pool environment limits are
explicit, and CPU affinity is applied before the child command can fork.
Cancellation, expiry and missing heartbeats retain resource reservations until
actual exit is verified. A job's supervisor and gated worker share a durable-inode
lease; the worker cannot start before its boot/PID/start-tick/session identity is
committed. Parent death kills the worker leader; surviving session members retain
capacity. Use `recover-job` with the original `job_id` after an interrupted owner.
It refuses while the lease is held, retains uncertain sessions, and appends a
STOPPED_REVIEW event only after proving exit or that dispatch was never released.
It never signals an ambiguous/reused PID, refunds science, or reruns a request.
Legacy claims without ownership evidence remain held for explicit review.

Resource receipts state what was measured. Per-process wait4 cost is combined with
descendant samples; process-tree CPU and logical I/O are lower bounds. Sampled RSS
sums count shared pages per process. This is not an aggregate hostile-process
cgroup quota. The existing synchronous act path retains existing Warden limits;
use the queued supervisor when a declared resource envelope is required.

`sandbox_worker` is a separate stateless Linux compartment for explicitly staged
portable programs. Bubblewrap mounts only system runtime files, read-only staged
inputs and one writable output directory, with private PIDs/network and a cleared
environment. It mounts no canonical ledger, host home or keys. Tests demonstrate
those restrictions with disposable inputs and fixture secrets. This optional compartment
is retained for suitable workloads; independent host ownership is not a software maintenance
prerequisite under the appliance ADR. No background service is installed.

## Findings and scientific safeguards

The finding view derives from the existing ledger, branch-result index and lessons.
It does not create a memory database. It preserves conflicting outcomes, original
provenance, unknown time/cutoff, scope limitations, related evidence and revalidation
conditions. Narrative lessons remain unverified claims unless their exact evidence
is reviewed. No finding changes policy or grants research authority.

Cursors bind to the current source revision. A changed source requires a fresh page.
Display truncation has explicit counts and continuations. Every scientific admission
still performs the full conservative RG-07 checks, including off-branch negative
history. The view does not replace alias, lineage, selection debt, PIT, exact-byte,
benchmark, risk, cost or one-shot exposure controls.

## Maintenance lifecycle and scientific authority

The [appliance ADR](adr/2026-11-27-trusted-research-appliance.md) explicitly supersedes
independent release authentication. The original A23 requirement did not pass. Scientific
approvals, independent conformance, sealed data and trading remain separate.

`warden_ops.release.build_candidate` retains the exact unsigned inventory, locked dependencies,
source provenance and schema range. `warden_ops.appliance` owns local installation, verification,
quiescence, additive migration, activation, actual runtime observation and halt/recovery.
The retired `DecisionGate` and `ReleaseAuthority` fixture protocols are preserved in Git history.
They are not a second supported release path.

### Routine agent workflow

1. Work in an isolated development checkout. Preserve the canonical ledger and concurrent work.
   Run behavior tests, review the actual diff, then use `uv run --frozen warden generate-manifest --maintenance`.
   This refreshes unsigned checksums only; it refuses existing signature/approval metadata.
   Run `uv run --frozen python -m warden_ops.verification --fast` before expensive checks.
   It checks installed imports and lock versions, isolated fixture setup, fatal Ruff rules,
   pinned ty 1.0.0 over every owned Python file, protected inventory/AST and complete test
   collection. A missing, empty or narrowed ty run fails; the receipt records its version,
   file count and scope digest. See [Python types](PYTHON-TYPES.md). It is not a release receipt.
2. Commit reviewed source. Build an immutable candidate with the existing builder; integrate
   only after the full candidate gate, then verify the exact integrated commit for activation.
   Prepare a separate environment for this release outside the mutable checkout. Use
   `UV_PROJECT_ENVIRONMENT=HOME/envs/RELEASE_ID uv sync --frozen --no-editable --link-mode copy --project CANDIDATE`,
   then the same command with `--check`. Install the project as well as its locked dependencies:
   subprocess regressions exercise the installed CLI without relying on `PYTHONPATH`.
   Preserve prior environments; each release's interpreter binding is immutable.
   Copy rather than hardlink package files so an in-place dependency edit cannot
   change another release or the shared package cache. The verification receipt
   binds the installed tree's actual file bytes, executable modes, import roots,
   interpreter bytes and package metadata, including unlisted files and bytecode.
   After the frozen environment check, remove write permission from its regular
   files and directories (do not follow interpreter symlinks). Never change a
   previously installed environment in place. Verification attempts, foreground
   commands and queued jobs use fresh private Numba cache directories outside
   the installed environment, rather than excluding executable caches from the
   fingerprint. Recompute this fingerprint at each health/admission check; do not substitute
   version metadata or a persistent stale proof. This adds measured I/O and does
   not establish integrity of every shared host OS library or base standard library.
3. Use `warden appliance install --home HOME --source CHECKOUT --candidate CANDIDATE
   --canonical CANONICAL_ROOT --python LOCKED_PYTHON --writer-unit UNIT ...`.
   Installation creates a separate sparse Git runtime and explicit canonical state bindings.
   It does not change the active runtime or migrate the live database.
4. Use `warden appliance verify --home HOME --release RELEASE_ID`. The fixed full-suite,
   protected-inventory and AST checks run in an isolated checkout of the exact commit with
   all test assets in a fresh worktree for each attempt. Release bytes and environment identity
   are reverified before/after; canonical state/data are not mounted. Synthetic test fixtures
   establish their own approval contexts and may create their own disposable ledgers.
   Runtime noninteractive guards remain enabled. A durable STARTED event precedes preflight.
   Each attempt retains its own logs, exact selected node inventories, XML, skip/xfail reasons,
   dependency identity and receipt. Inherited pytest selectors and autoloaded plugins are cleared.
   The fixed Stage 1 100-assets × 20,000-bars and cache-hit witnesses run serially on two
   available CPUs, away from the parallel suite. The strict <5 s, engine-free and <50 ms
   assertions are unchanged. Bootstrap tests invoke the installed console script in the locked
   environment, without implicit dependency synchronization. An interrupted or failed attempt
   cannot reuse older success. Re-run explicitly; an orphan STARTED event is reconciled as
   incomplete, not as a pass.
5. Use `warden appliance pause-writers --home HOME`. Timers are disabled and stopped so the
   pause survives restart; prior enablement and unit definitions are recorded. If systemd's
   disable operation removes an external unit link, the same byte-checked definition is linked
   back without enabling or starting it. An already running service must finish naturally. Inspect quiescence. No service is killed to manufacture a clean state.
6. Use `warden appliance transition --home HOME --release RELEASE_ID --request-id STABLE_ID`.
   Both writer locks must be free. The command takes a fresh WAL snapshot, rehearses and proves
   preservation/idempotence, persists intent, performs the canonical additive migration, switches
   the active pointer and probes the actual runtime. Same-ID retries return/reconcile its receipt;
   changed subjects refuse. The ledger is never restored from a backup.
7. The installed `HOME/warden` runs pinned code after source/schema/health checks. Its
   `control --request '{"schema_version":1,"operation":"observe"}'` reports the caller's
   checkout separately from actual runtime and canonical ledger identity. `HOME/warden appliance
   observe` probes runtime health; `... halt --reason REASON` stops new launcher admissions.

`warden appliance` also has a module entry point: `python -m warden_ops.appliance`. This permits
recovery using a known verified environment if the current runtime cannot start. To recover,
install/verify a schema-compatible forward repair and transition with a new stable request ID.
If compatibility/health cannot be established, retain the halt and current ledger. A completed
historical receipt does not reactivate a later deliberately halted runtime.

The runtime is an **on-demand CLI**, not a continuously running service. Health is a real pinned
process observation, including the release's verified dependency environment. The stable
launcher selects that release's interpreter before importing application code. Dependency drift
refuses admission; compatible recovery reuses the earlier release's preserved environment.
Halt prevents new launcher admissions; it does not erase or refund an
already admitted scientific operation. Existing canonical leases still guard such operations.
Legacy scientific scheduling remains paused until eligible under current research governance.
The supported operational entry point on this VPS is
`/home/quant/dev/quant-lab-appliance/warden`. Development `uv run warden` and
`python -m warden_ops.job_runner` must never point at canonical state. Current mutation
entry points refuse linked/checkout ledgers, incompatible existing schema, and mismatched
active runtime; leases recheck scientific admission. Isolated unlinked scratch ledgers
remain available to tests. A fixture containing copied source must explicitly set
`WARDEN_TEST_FIXTURE_ROOT` to its isolated root; this cannot exempt a Git checkout or linked
ledger. The verification gate clears inherited fixture markers and scientific signing keys.
This guard is not a sandbox: pre-maintenance code in the dirty
legacy checkout can still write the old ledger if explicitly invoked. Do not run that CLI,
legacy scheduler, or direct low-level registry API against live state. Do not retrofit or
reset the concurrent checkout. Existing data/approval gates are unchanged.

Use `HOME/warden appliance history` for the latest bounded lifecycle index (default 10,
maximum 20 events). Use `--after SEQUENCE --limit N` for ordered pagination and
`--full` only when complete raw receipts are required. The summary links each event
to its sequence and payload digest; the append-only operations journal retains all
details. In DevSpace, inspect compact JSON/selected fields rather than dumping complete
preservation manifests or test logs. A release predating the installed-environment byte identity requires its original
verification module or a freshly verified forward repair; do not reinterpret its
older receipt as satisfying the stronger gate.

The lifecycle journal is operational evidence. It confers no research-intent approval, independent
conformance, historical attestation, batch/read grant, contract promotion or trading authority.
The 2026-11-28 [exploratory owner-approval amendment](VENUE-POLICY.md) permits exact owner receipts for venue policy, intent and recording independent conformance. It does not change `read_signed_manifest_entry`, sealed access, promotion or qualification. The native compiler's sandbox contracts and manifests share the canonical state binding with exploratory Parquet; they are not release source. Local hashes and readonly modes make no malicious-host-agent isolation claim. Never use sudo to bypass a
remaining host boundary.

## Verification and rehearsal tools

`scripts/rehearse_state_machine_migration.py` and `scripts/registry_evidence_snapshot.py`
are compatibility adapters to `warden_ops.ledger_maintenance`, the shared read-only SQLite
online backup and preservation owner. It compares every pre-existing user table, column and row stream,
checks old indexes/triggers, verifies idempotence and integrity, and records every
new table and additive column. It only migrates a new independent scratch path.
An evidence snapshot is never permission to rewind newly accrued live history.

`python -m scripts.measure_agent_control --measure appliance --home HOME` records
five fresh installed-launcher requests each idle and with two bounded pinned CPU
competitors. It captures elapsed time, CPU, RSS, logical I/O, response bytes and
separate source-read tracing; report the host/cache limitations and never equate
logical reads with physical disk I/O. The earlier `--measure observe` mode measures
cold status/control outside the installed appliance.
`--measure bytes --path <explicit-unsealed-exploratory-parquet>` compares the existing
buffered verifier/parser with temporary streaming staging under a 512 MiB input
ceiling and bounded child memory. It performs no strategy scoring and refuses
sealed paths/symlinks. Staging is a measured experiment; the production gateway
and its exact-byte/fence behavior are unchanged.

Current evidence is in [the appliance record](evidence/ac-appliance-20261127.json) and
[acceptance/cutover report](AGENT-CONTROL-APPLIANCE-ACCEPTANCE-20261127.md), including every
A01–A25 disposition, exact deployed identity, omissions, migration and recovery.
The [original acceptance](AGENT-CONTROL-ACCEPTANCE-20261127.md) and
[original blocked decision](AGENT-CONTROL-CUTOVER-20261127.md) remain historical.
Source integration, maintenance authorization, production activation and scientific
qualification remain separate completion states.
