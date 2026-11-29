# Thesis Terminal Reconciliation (HYP-2026-125 … 134)

Generated 2026-11-29 from live `warden spec-status --json` readbacks against canonical `registry.db` snapshot (`HYP-2026-001..005` untouched).

## Summary Counts

| Category | Count | Theses |
| :--- | :---: | :--- |
| `advanced` | 0 | — |
| `terminal` | 9 | `HYP-2026-125, 126, 128, 129, 130, 131, 132, 133, 134` |
| `review-required` | 0 | — |
| `refused` | 0 | — |

> **Corrections from source inspection:**
> - `HYP-2026-132` (`FX_MAJORS_1D_V3`) and `HYP-2026-133` (`INDICES_1D_V2`) share `obs_atlas_zscore_mr_1d.py` across **two distinct contracts and two distinct FINALIZED `screen_receipts`**, so both are recorded independently.
> - `HYP-2026-125`, `128`, `130` are `cross_sectional_ml` (`not_applicable` for `warden.behaviour_gate` — recorded explicitly as an unguarded protocol gap, never as a behavioural pass).
> - `HYP-2026-128` has 2 Stage-3 trials (`RUN-XSRR-001: REVISE, RUN-XSRR-002: REVISE`, `audit_verdict: REJECTED`).

## Ledger Readback Table

| Hypothesis | Spec | Module | Contract | State | Verdict / Outcome | Ledger Row IDs (`screen_key` / `attempt_id` / `run_id`) | Behaviour Gate Note |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| `HYP-2026-125` | `experiments/active/hyp_2026_125.yaml` | `strategies/candidates/xs_weekly_momentum_1h.py` | `CRYPTO_PERPS_TOP100_1H_V1` | `STAGE1_REJECT` | `REJECT` | `screen:1103f746f14d…` / `ATT-4f76826966dd595b-001` | not_applicable (causal_model protocol; unguarded gap recorded) |
| `HYP-2026-126` | `experiments/active/hyp_2026_126_screen.yaml` | `strategies/candidates/s183_composite.py` | `MULTI_ASSET_1D_V1` | `STAGE1_REJECT` | `REJECT` | `screen:9ec74f2c4da3…` / `ATT-d107ad4f9fcac118-001` | pre-behaviour-gate legacy screen (slot already FINALIZED) |
| `HYP-2026-128` | `experiments/active/hyp_2026_128.yaml` | `strategies/candidates/cs_residual_reversal_1h.py` | `CRYPTO_PERPS_TOP100_1H_V1` | `STAGE3_FINAL` | `REVISE (audit: REJECTED)` | `screen:e0531bae3f9f…` / `ATT-8c8fd4bbd6d93b7d-001` / `RUN-XSRR-001` | not_applicable (causal_model protocol; unguarded gap recorded) |
| `HYP-2026-128` | `experiments/active/hyp_2026_128_t2.yaml` | `strategies/candidates/cs_residual_reversal_1h.py` | `CRYPTO_PERPS_TOP100_1H_V1` | `STAGE3_FINAL` | `REVISE (audit: REJECTED)` | `screen:e7bba3e17223…` / `RUN-XSRR-002` | not_applicable (causal_model protocol; unguarded gap recorded) |
| `HYP-2026-129` | `experiments/active/hyp_2026_129_fx5d_reversal.yaml` | `strategies/candidates/fx_5day_shock_reversal.py` | `FX_MAJORS_1D_V2` | `STAGE1_REJECT` | `REJECT` | `screen:8e1be523659b…` / `ATT-db5b970faed3da6c-001` | pre-behaviour-gate legacy screen (slot already FINALIZED) |
| `HYP-2026-130` | `experiments/active/hyp_2026_130_ridge.yaml` | `strategies/candidates/causal_xs_momentum_carry_4h.py` | `CRYPTO_PERPS_4H_V1` | `STAGE1_REJECT` | `REJECT` | `screen:cc1b40d6a785…` / `ATT-438286364a242964-001` | not_applicable (causal_model protocol; unguarded gap recorded) |
| `HYP-2026-131` | `experiments/active/hyp_2026_131.yaml` | `strategies/candidates/obs_fx_cs_reversal_1h.py` | `FX_MAJORS_1D_V3` | `STAGE1_REJECT` | `REJECT` | `screen:5bed1d54e11e…` / `ATT-700f6206f11eb8d9-001` | pre-behaviour-gate legacy screen (slot already FINALIZED) |
| `HYP-2026-132` | `experiments/active/hyp_2026_132.yaml` | `strategies/candidates/obs_atlas_zscore_mr_1d.py` | `FX_MAJORS_1D_V3` | `STAGE1_REJECT` | `REJECT` | `screen:7f63433cd5f3…` / `ATT-f42e051e71c1df83-001` | pre-behaviour-gate legacy screen (slot already FINALIZED) |
| `HYP-2026-133` | `experiments/active/hyp_2026_133.yaml` | `strategies/candidates/obs_atlas_zscore_mr_1d.py` | `INDICES_1D_V2` | `STAGE1_REJECT` | `REJECT` | `screen:ba77ab10e9c9…` / `ATT-362a7bddaa3ef3ee-001` | pre-behaviour-gate legacy screen (slot already FINALIZED) |
| `HYP-2026-134` | `experiments/active/hyp_2026_134.yaml` | `strategies/candidates/r03_es_noise_area.py` | `SANDBOX_INDICES_1M_7381EF383C` | `STAGE1_REJECT` | `REJECT` | `screen:493ad937a4e9…` / `ATT-74e5a3c40666390c-001` | pre-behaviour-gate legacy screen (slot already FINALIZED) |

## Human-Only Hypothesis Closure Commands

`warden close-hypothesis` requires `--principal` and `--human-confirm`. Run against the canonical checkout when ready to mark these `ACTIVE` rows closed in `registry.db`:

```bash
uv run --frozen warden close-hypothesis HYP-2026-125 --status REJECTED --reason "Stage 1 REJECT finalized (ATT-4f76826966dd595b-001)" --principal <YOUR_NAME> --human-confirm "<CONFIRM_TOKEN>" --json
uv run --frozen warden close-hypothesis HYP-2026-126 --status REJECTED --reason "Stage 1 REJECT finalized (ATT-d107ad4f9fcac118-001)" --principal <YOUR_NAME> --human-confirm "<CONFIRM_TOKEN>" --json
uv run --frozen warden close-hypothesis HYP-2026-128 --status REJECTED --reason "Stage 3 REVISE / audit REJECTED (RUN-XSRR-001)" --principal <YOUR_NAME> --human-confirm "<CONFIRM_TOKEN>" --json
uv run --frozen warden close-hypothesis HYP-2026-129 --status REJECTED --reason "Stage 1 REJECT finalized (ATT-db5b970faed3da6c-001)" --principal <YOUR_NAME> --human-confirm "<CONFIRM_TOKEN>" --json
uv run --frozen warden close-hypothesis HYP-2026-130 --status REJECTED --reason "Stage 1 REJECT finalized (ATT-438286364a242964-001)" --principal <YOUR_NAME> --human-confirm "<CONFIRM_TOKEN>" --json
uv run --frozen warden close-hypothesis HYP-2026-131 --status REJECTED --reason "Stage 1 REJECT finalized (ATT-700f6206f11eb8d9-001)" --principal <YOUR_NAME> --human-confirm "<CONFIRM_TOKEN>" --json
uv run --frozen warden close-hypothesis HYP-2026-132 --status REJECTED --reason "Stage 1 REJECT finalized (ATT-f42e051e71c1df83-001)" --principal <YOUR_NAME> --human-confirm "<CONFIRM_TOKEN>" --json
uv run --frozen warden close-hypothesis HYP-2026-133 --status REJECTED --reason "Stage 1 REJECT finalized (ATT-362a7bddaa3ef3ee-001)" --principal <YOUR_NAME> --human-confirm "<CONFIRM_TOKEN>" --json
uv run --frozen warden close-hypothesis HYP-2026-134 --status REJECTED --reason "Stage 1 REJECT finalized (ATT-74e5a3c40666390c-001)" --principal <YOUR_NAME> --human-confirm "<CONFIRM_TOKEN>" --json
```
