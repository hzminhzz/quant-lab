# Quant-Lab Colab Compute Route (Colab-First Primary Tier-1 Execution)

`scripts/compute_runner.py` provides the stateless, content-addressed Tier-1 compute plane for Quant-Lab. Under the Colab-first architecture, **paid Google Colab** (`--backend colab`, `high_mem=True`) is the default execution plane for eligible expensive Tier-1 workloads, while the **VPS** remains the control plane, canonical data authority (`ml4t-data`), Warden admission/ledger authority, and lightweight preparation/verification/fallback backend.

## Architecture Boundary

- **Tier 1 — Elastic Compute Plane (Primary: Paid Colab):** Large causal feature builds, ML4T model fitting, parameter sweeps, exploratory backtests, and robustness/sensitivity grids via `scripts/compute_runner.py` (`colab --auth=adc`). Outputs are non-authoritative artifacts verified by `output_manifest.json`.
- **Tier 2 — Authoritative Control & Settlement (VPS-Only: Warden):** Experiment admission, trial debt, causal verification, `registry.db` mutation, official scoring, and sealed holdout evaluation remain strictly on the VPS via `quant-lab-appliance` / `warden`.
- **No Google Drive / No Remote Credentials:** Never run interactive `colab drivemount` or upload `.rclone.conf`, API keys, `registry.db`, or sealed holdout paths.

## Workload Routing Matrix

| Workload Class | Default Route | Hardware Profile | Session Mode | Concurrency Cap | Fallback Policy |
|---|---|---|---|---|---|
| Data prep, slice fencing, manifest hashing, unit/smoke tests (`<10s`, `<50 MB`) | **VPS Local** | VPS | Local subprocess | Host resource policy | N/A |
| Warden admission, `registry.db` writes, Tier-2 scoring, sealed holdout | **VPS Warden-Only** | VPS Appliance | `quant-lab-appliance` | Single writer lease | **None** (never on Colab) |
| Single heavy causal feature build, ML4T training, exploratory backtest | **Colab CPU High-RAM** | `8 vCPU / 50.99 GiB` | Ephemeral or pooled | Max `3` concurrent sessions | `JobSpec.fallback_to_local: true` (`fallback_reason` recorded) |
| Multi-job parameter sweep, sensitivity/robustness grid (shared slice) | **Colab CPU High-RAM Pool** | `8 vCPU / 50.99 GiB` | `session_pool` + `batch` | Max `3` pools / `1` job per pool lock | `JobSpec.fallback_to_local: true` (`fallback_reason` recorded) |
| Deep learning / PyTorch / GPU-accelerated training | **Colab GPU** | `T4` (`15 GiB` VRAM) + `high_mem` | Hardware-keyed `session_pool` | Max `1–2` GPU sessions | Colab CPU High-RAM or VPS local |

## Security, Fencing & Integrity Invariants

1. **Strict Train Fencing (`split="train"`):** All timestamped slices—including explicit `dataset_slices`—require a `market`/`contract` selector or explicit `train_cutoff_utc` and are filtered strictly `< cutoff` before bundling. Duplicate `dataset_id`s are refused fail-closed (`DUPLICATE_DATASET_ID`). Remote `split="exploratory"` requires explicit `allow_exploratory_remote=True`.
2. **Holdout & Private Isolation:** `DatasetSliceSpec` and `_assert_safe_path` fail closed (`FORBIDDEN_SLICE_PATH`) on any path containing `holdout` or `private`.
3. **Safe Archive Extraction:** `_safe_extract_tar` and the remote wrapper reject symlinks, hardlinks, device nodes, and path-traversal members (`UNSAFE_TAR_MEMBER_TYPE`, `UNSAFE_TAR_MEMBER`).
4. **Pre-Execution Provenance & Idempotency:** `code_sha256`, `slice_digests`, and `job_key` are frozen *before* VM allocation. Identical replays with verified `output_manifest.json` return cached results (`reused_cached_result=True`, `0` CUs burned). Concurrent same-key runs serialize on `fcntl.flock`.
5. **Guaranteed Allocation & Verified Teardown:** `colab new` runs inside `try/finally`. Ephemeral teardown calls `colab stop` and verifies absence via `colab sessions` (`VERIFIED` vs `UNCERTAIN`).
6. **Hardware-Keyed Pools, Chunking & Detached Polling:** Pools are named `ql-pool-<pool>-<hw_profile>`, locked via `fcntl.flock`, bounded by `pool_ttl_s` (default `14400s`) and `pool_idle_ttl_s` (default `900s`), and cache slices by digest under `/content/cache_slices/<dataset_id>/<slice_sha256>/`. Bundles `>16 MiB` upload in `16 MiB` SHA-256-verified chunks; jobs run detached and poll incrementally.

## CLI & Warden Seam Usage

```bash
# Single Colab job (default --backend colab, high_mem=True)
python3 scripts/compute_runner.py run --spec job.json

# Multi-job batch sharing a hardware-keyed pool (auto-stops pools on exit)
python3 scripts/compute_runner.py batch --spec batch.json

# Explicit VPS fallback
python3 scripts/compute_runner.py run --backend local --spec job.json

# Stop a pooled session and verify teardown
python3 scripts/compute_runner.py stop --session ql-pool-my-pool-cpu-hm

# Read-only native Warden research-context inspection (installed appliance)
/home/quant/dev/quant-lab-appliance/warden control --request '{"schema_version":1,"operation":"inspect","view":"research-context","hypothesis_id":"HYP-EXAMPLE","limit":10}' --json
```

## Representative Paid-Colab Acceptance Pilot

```bash
# Safe local dry-run (synthetic train-only data, mocked transport, 0 CUs)
uv run --frozen python scripts/pilot_colab_acceptance.py --mode local-dry-run --output-dir /tmp/ql-pilot-dryrun

# Live paid-Colab pilot (requires explicit owner authorization)
uv run --frozen python scripts/pilot_colab_acceptance.py --mode live-pilot --authorize-paid-colab --output-dir /tmp/ql-pilot-live
```

## Rollback

Revert `scripts/compute_runner.py`, `scripts/pilot_colab_acceptance.py`, `src/warden_ops/control*.py`, `src/warden_ops/readonly.py`, `tests/test_compute_runner.py`, and `docs/COLAB-COMPUTE-ROUTE.md`. Never delete existing `tier1_sweep_receipts`, never relax train fences or tar checks, and never rewind `registry.db`.
