# Venue policy (#112)

The single runtime input is `contracts/policy/venue_policy.yaml`; the exact path is
protected by the Warden worktree manifest and is not in the active-contract glob.
This change does not install a production policy. The example below is **unsigned,
synthetic, and not approved for research**. There are no built-in defaults.

```yaml
version: 1
train_start: '2021-01-01T00:00:00Z'
val_start: '2022-01-01T00:00:00Z'
val_end: '2023-01-01T00:00:00Z'
holdout_start: '2023-01-01T00:00:00Z'
holdout_end: '2024-01-01T00:00:00Z'
asset_classes:
  fx:
    taker_fee_bps: 0.6
    slippage_bps: 0.7
    funding_bps_per_8h: 0.0
    allow_leverage: false
    max_gross_leverage: 0.9
    selection_groups:
      intraday: EXAMPLE_FX_INTRADAY
      daily: EXAMPLE_FX_DAILY
```

`load_venue_policy(repo_root)` in `warden_ops.venue_policy` verifies the exact policy bytes before parsing. Existing HMAC manifests retain their original verification path. Under the 2026-11-28 owner-approved trusted-appliance amendment, an unsigned exploratory policy may instead carry `contracts/policy/venue_policy.approval.json`, a manifest-covered local decision receipt with `schema_version: 1`, `effect: exploratory_venue_policy`, the exact `policy_sha256`, `principal` and nonblank `decision_reference`. A maintenance rehash does not extend the receipt to changed policy bytes. This is trusted local attribution, not independent authentication. Missing policy, unsigned or
unverifiable manifest, absent manifest entry, a changed digest, and invalid
schema each raise `VenuePolicyError`. Interactive approval metadata alone is
not a signature. Loading does not replace `warden check-worktree`, which checks
the full protected tree and import restrictions.

For new-contract admission and compilation, call `policy.rules_for(asset_class,
frequency)` to obtain frozen cost floors, leverage settings and
`selection_group_id`, or call `policy.selection_group_id(asset_class, frequency)`
for debt grouping alone. `1m`, `5m`, `15m`, `30m`, `1h` and `4h` share the `intraday`
bucket; `1d` uses `daily`. Unsupported frequencies and missing mappings are refused.
The `VenuePolicy` instance exposes the five boundaries as UTC datetimes and
`sha256` as the exact policy document digest. Train, validation, and holdout fences
must satisfy `train_start < val_start < val_end <= holdout_start < holdout_end`.
Costs must be finite; taker fee and slippage must be positive, funding may be zero.
The gross cap must be finite and positive and cannot exceed 1 without explicit
leverage authorization. Unknown and duplicate keys are refused.

An optional asset-class `flat_zero_volume_generations` mapping names an exact
committed dataset key and its 64-hex generation identity. It permits the native
exploratory compiler to retain provider-observed zero-volume candles only when
all selected sources match that mapping and all zero-volume candles are flat
(OHLC equal). A different generation, missing mapping, or non-flat zero-volume
observation fails closed; the existing default remains strict. This uses the
existing DatasetSpec zero-volume flag, records the observations in the quality
report and never drops or invents volume. It does not change extreme-return,
MAD, coverage, structural validation, or scientific admission gates. It does
not establish that a zero-volume quote is executable liquidity. The policy
owner must approve the exact new mapping before use.

The extreme-return and MAD *tolerances* are a separate, non-policy table: they
live in `src/warden/compile.py` keyed by `(asset_class, frequency)`, are written
into the dataset manifest's `quality_gate_report`, and only ever **retain** an
observation a generic threshold would have refused — an equity index prints a
multi-percent minute through a halt and keeps about one percent of its bars past
eight robust sigma. They cannot admit a non-flat zero-volume bar, an unexplained
row, or a bar beyond the domain bound; see `docs/DATA-REQUIREMENT.md`.

## Trusted-appliance exploratory adoption

The principal approves the exact policy bytes in chat; record the actual decision and digest in the protected receipt, then install and verify the exact committed source through the existing appliance lifecycle. No key, new service or ledger is needed. The ordinary compiler remains fenced, the native sandbox contract remains proxy-only, and prior selection debt is mapped additively before registration. Unmapped domains remain refused for new contracts. The initial policy deliberately covers only indices/intraday; its time boundaries are not a new holdout authorization.

For prospective intent and independent conformance, use the existing CLI with `--preview` to obtain the canonical subject digest, then `--owner-approval <receipt.json>` in place of the interactive flag. The receipt has schema_version 1, effect (approve-research-intent or record-conformance), subject_sha256, principal, and decision_reference. It is checked against the resolved subject in the existing registry transaction and retained inside the immutable intent/review document. Record only actual owner decisions and actual independent review; a preview or receipt cannot manufacture a PASS. Interactive legacy commands remain supported. This is a narrow amendment; exposure manifests, sealed reads, promotion, qualification and trading are not authorized by either receipt.

## Legacy operator HMAC adoption

1. Review the actual per-asset-class cost floors, leverage bounds and global UTC
   fences against approved research standards. Choose the stable debt group for
   each admitted asset-class/cadence pair, and reconcile existing group IDs and
   inherited debt before activation. Do not change historical contract digests,
   trial rows, or artifacts to fit a new policy. Do not use the sample values.
2. Install the reviewed document at the exact runtime path. An operator must use
   the existing HMAC manifest signing procedure from the trusted checkout. The
   manifest must cover both the adopted YAML and the changed protected source.
   Keep the checkout, approval artifacts, and their parent directories under the
   existing operator-controlled filesystem protections so agents cannot replace them.
3. Verify the whole worktree and load the policy in an operator-controlled runtime.
   The existing HMAC uses `WARDEN_HUMAN_SIGNING_KEY` for both verification and
   signing. **Do not expose it to an agent or any process running agent-authored
   code.** Keyless agent-side use needs a separately approved verification path
   (such as an operator-isolated verifier or a public-key trust cutover); without
   that path, keyless callers fail closed. Do not treat fixture tests or an unsigned
   checksum as production approval.
