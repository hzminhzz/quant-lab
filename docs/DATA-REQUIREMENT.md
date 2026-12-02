# Data requirements (`warden resolve-data`, `warden data compile`)

A *data requirement* is the declarative answer to "what data does this hypothesis need",
written before any strategy code runs. It never states what the data costs, when the
holdout starts, how much leverage is allowed or which search-debt group pays for the
attempt: those belong to the signed venue policy (`docs/VENUE-POLICY.md`), and a
requirement that tries to set one is refused.

```yaml
# requirement.yaml
asset_class: fx
symbols: [EURUSD]           # or `all_in_family: true` (never both)
frequency: 1h
min_start: '2021-01-01T00:00:00Z'
price_basis: ohlcv
execution_mode: NEXT_BAR
```

```sh
uv run warden resolve-data --requirement requirement.yaml --json
```

Choose the smallest prospectively justified requirement using the [discovery-first rule](BLOCKER-RECOVERY.md#discovery-first). A refusal is evidence about this requirement, not an instruction to rebuild the lake. A distinct proxy or reduced scope must be frozen and accounted for under the existing governance.

## What the resolver answers

| decision | meaning | exit |
|---|---|---|
| `reuse_signed` | an **active** signed contract already carries exactly these symbols at this cadence, price basis and execution mode, and its first bar precedes `min_start` | 0 |
| `compile_required` | no reusable contract, but the lake advertises every required symbol with enough history, so `warden data compile` can build one | 0 |
| `fail_closed` | the requirement cannot be served: a symbol the lake does not carry, history that starts too late, an unreadable lake, a policy domain with no selection group, a symbol outside the declared sub-family | 3 |

The report names the evidence the decision rests on — the lake root and per-symbol store,
the matched contract and its dataset digest, `missing_symbols`, `earliest_common_start`,
the resample block and every rejected candidate with its reason. Resolution is read-only:
no contract, dataset, Parquet or registry row is written, and no holdout byte is opened.

## Training-only native verification

Use `warden data compile --requirement requirement.yaml --training-only --json`
through the installed appliance to verify the real producer-to-compiler path without
exposing validation rows or publishing a research contract. The authenticated
`val_start` is the exclusive fence; whole partitions crossing it are never opened.
The same exact-generation digest checks, data builder and quality gate run in scratch.
The receipt binds source generations, policy, input Merkle root and output hash.
It is verification-only, not promotable, and does not grant scientific admission.

For explicit `research_purpose: discovery`, statistical extreme returns and MAD
outliers are retained as diagnostics. Structural validation, coverage, fences and
row accounting remain enforced. Discovery requests cannot publish sandbox contracts;
generic dataset builds and holdout validation cannot enable this diagnostic mode.
CFD and spot FX/metal discovery uses provider quote-volume units, never inferred
exchange trade volume. Diagnostic retention does not adjudicate suspicious data.

The separate `discovery_funding_notional` primitive preserves observed settlement
rates, timestamps and nullable marks. It models missing notional prices using the
latest hourly close strictly before a one-second pre-event cutoff, within one hour
of that cutoff. It keeps unpriced events null, records interval offsets and flags
absolute offsets above one second. The lag is a declared approximation, not
verified historical publication latency. The exact funding-event contract remains
strict; the modeled ledger is not yet an executable compiler output.

An explicit `source_frequency: 1h` can serve crypto-perpetual 1h, 4h, 12h and daily
requirements. Aggregated bars use the UTC left-closed grid, retain trade volume
sums, require complete sub-bar counts, and report source/output coverage.
The `commodities` policy can resolve producer-domain metals only for an explicit
`instrument_semantics: spot_metal_proxy` requirement; genuine futures remain distinct.

A proposed `multi_asset` basket may declare `components` with explicit asset class,
symbols, instrument semantics and optional compatible hourly source cadence. The
components must partition the exact requested basket. Resolution reports each
component's independent native resolution and signed selection group. With `research_purpose: discovery`, an OHLCV/NEXT_BAR basket can compile one
sparse training-only panel with source identity, modeled interval-end availability,
and per-component policy cost floors. No forward-filled or synthetic bars are
introduced. This is a compilation proof, not an executable composition: exact
session clocks, causal feature alignment and financing still require qualification.
Without explicit discovery purpose, mixed contracts remain refused.

## Superset reuse is opt-in

A candidate contract whose basket is a **superset** of the requirement is a wider universe
than the requirement declared. By default it is *not* reuse:

```json
{
  "decision": "compile_required",
  "reason": "superset_requires_opt_in",
  "symbols_to_drop": ["GBPUSD", "XAUUSD"],
  "rejected_candidates": [
    {"contract_id": "FX_WIDE_1H_V1",
     "reason": "superset_requires_opt_in: contract carries 3 symbols for a 1-symbol requirement; ...",
     "symbols_to_drop": ["GBPUSD", "XAUUSD"]}
  ]
}
```

Pass `--allow-superset` to `resolve-data` (or to `data compile`) to accept the smallest
such contract instead. The drop set stays in the report either way, so the caller can
narrow its panel to the symbols it actually declared — and an `fx` thesis can never be
handed a precious metal (XAUUSD/XAGUSD) without saying so. An exact match always wins over
a superset, with or without the flag.

## Exit codes

`resolve-data` and `data compile` share the vocabulary in `docs/EXIT-CODES.md`:
`0` success (including "nothing to compile"), `2` the request was refused or its input was
untrusted, `3` the requirement is not satisfiable, `1` the compile ran and its evidence was
refused (fence, write-once).

## Quality tolerances are per market domain, never per candidate

Three gate tolerances are data-quality settings — what a *broken feed* looks like — and are
declared per `(asset_class, frequency)` in `src/warden/compile.py`, not chosen by a caller:

| tolerance | default | recorded reason |
|---|---|---|
| `max_abs_bar_return` | 2% at 1m/5m, rising with the bar | a single target bar above this is corruption, not a market move |
| `mad_outlier_rate` | 0 (one MAD outlier refuses) | share of bars allowed beyond `mad_outlier_threshold` robust sigma |
| `allow_zero_volume` | false | a zero-volume bar must be declared, and only for an exact producer generation the owner policy names |

An equity-index minute domain raises the first two, because an index genuinely prints a
multi-percent minute through a halt or a reopening repricing and keeps ~1% of its bars beyond
eight robust sigma. Dropping those observations to satisfy a generic threshold would delete
the most informative bars and call the result data quality. The gates still refuse a
non-flat zero-volume bar, any other producer generation, an unexplained row, and a bar move
beyond the domain bound; every count and example is written into the dataset manifest's
`quality_gate_report`, so a reader sees exactly what was tolerated and why.
