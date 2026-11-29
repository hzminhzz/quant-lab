# Quant-Lab Colab Compute Route (Primary Tier-1 Execution)

`scripts/compute_runner.py` provides the stateless, location-independent Tier-1 compute interface for Quant-Lab (`--backend colab` with `high_mem=True` by default, `--backend local` as the explicit VPS fallback).

## Architecture Boundary

- **Tier 1 — Disposable Compute (Primary: Colab `--high-mem`):** Parameter sweeps, feature screening, candidate pruning, and heavy ML/NumPy/PyTorch workloads. Executed via `scripts/compute_runner.py` (`colab --auth=adc`). Outputs are non-authoritative artifacts used to rank candidates.
- **Tier 2 — Authoritative Settlement (VPS-Only: Warden):** Experiment admission, trial debt, causal verification, `registry.db` mutation, and sealed holdout evaluation remain strictly on the VPS via `quant-lab-appliance` / `warden`. Surviving Tier-1 candidates are settled locally through canonical Warden.

## Runtime Profile & Verified Benchmarks

| Route | Hardware | Typical Provisioning | Observed Benchmark (`cot_weekly`, 600-iter ridge) |
| :--- | :--- | :--- | :--- |
| Primary (`--backend colab`, `high_mem=True`) | `8 vCPU`, `50.99 GiB` RAM, `225.7 GiB` SSD | `~4–11s` | `12.87s` total (`1.88s` inner) |
| GPU (`--backend colab`, `gpu="T4"`, `high_mem=True`) | `8 vCPU`, `50.99 GiB` RAM, `Tesla T4` (`15 GiB` VRAM) | `~18s` | `0.35s` CUDA kernel (`29.42s` cold total) |
| Fallback (`--backend local`) | `8 vCPU`, `23 GiB` RAM (VPS) | `0s` | `59.48s` total (`58.85s` inner) |

*Note: `--gpu L4` dropped the session (`Connection was lost`) and `--gpu A100 --high-mem` returned `503 Service Unavailable` during qualification probes.*

## Security & Integrity Invariants

1. **Holdout & Private Isolation:** `DatasetSliceSpec` fails closed (`FORBIDDEN_SLICE_PATH`) if any path contains `holdout` or `private`.
2. **No Drive Mounts / No `rclone.conf`:** Never runs interactive `colab drivemount` or uploads personal Google Drive credentials to ephemeral Colab VMs.
3. **Fail-Closed Content Verification:** Every dataset slice is hashed locally (`slice_manifest.json`) and re-verified on `/content` SSD before execution (`SLICE_DIGEST_MISMATCH` aborts before running user code).
4. **Guaranteed Teardown:** Ephemeral sessions (`session_pool=None`) always run `colab --auth=adc stop` in `finally` to prevent leaked billable runtimes.

## JobSpec Usage (Snapshot-Resolved Slices)

Specify either `"market": "<asset_class>/<frequency>"` (e.g., `"crypto_perps/4h"`) or `"contract": "<CONTRACT_ID>"` (e.g., `"CRYPTO_PERPS_1H_V2"`) with `"dataset_slices": []` instead of hand-coding raw Parquet file paths. `scripts/compute_runner.py` resolves the exploratory slice via `warden.snapshot.resolve_market_snapshot`, rejects holdout/private paths (`FORBIDDEN_SLICE_PATH`), verifies `data_snapshot_sha256` fail-closed (`SNAPSHOT_SHA256_MISMATCH`), and defaults to `"split": "train"` (`timestamp < val_start`) so Tier-1 sweeps never leak onto Tier-2's `val_start..val_end` window (pass `"split": "exploratory"` only when full exploratory bars are explicitly needed).

```json
{
  "job_id": "crypto-perps-4h-screen",
  "market": "crypto_perps/4h",
  "dataset_slices": [],
  "code_paths": ["scripts/screen_candidate.py"],
  "command": ["python3", "scripts/screen_candidate.py"],
  "output_dir": ".workspace/compute_out/crypto-perps-4h-screen"
}
```

*(Swap `"market": "crypto_perps/4h"` for `"contract": "CRYPTO_PERPS_1H_V2"` when pinning an explicit contract ID; specifying both raises `JOBSPEC_CONFLICT`.)*

## CLI Usage

```bash
# Primary route (Colab --high-mem by default)
python3 scripts/compute_runner.py run --spec job.json

# Explicit VPS fallback
python3 scripts/compute_runner.py run --backend local --spec job.json

# Stop a pooled session
python3 scripts/compute_runner.py stop --session ql-pool-my-pool
```
