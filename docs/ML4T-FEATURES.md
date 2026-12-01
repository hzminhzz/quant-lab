# ML4T feature toolbox for strategy modules

`ml4t-engineer` is a pinned dependency (`pyproject.toml`), currently at 0.2.2. It carries a
**136-feature registry**: Polars expressions with Numba kernels, 60 of them validated
against TA-Lib at 1e-6. A strategy module that hand-rolls RSI, ATR, or a rolling band
writes a worse version of an already-verified feature and adds a causality surface
Warden has not reviewed.

Registry shape, read from `FeatureCatalog().stats()` in this environment:

| category | count | | category | count |
|---|---|---|---|---|
| momentum | 36 | | statistics | 15 |
| volatility | 18 | | ml | 14 |
| trend | 15 | | risk | 7 |
| microstructure | 15 | | price_transform | 5 |
| volume | 4 | | regime | 4 |
| math | 3 | | | |

## Call shape

```python
from ml4t.engineer import compute_features

feats = compute_features(
    bars_df,
    [
        "rsi",
        {"name": "sma", "params": {"period": 20}, "output": "sma_20"},
        {"name": "bollinger_bands", "params": {"period": 20, "nbdevup": 2.5, "nbdevdn": 2.5}},
    ],
    calendar=None,
)
```

Verified against a 200-bar single-asset panel: output is the input frame plus the new
columns, each feature computed independently per asset.

- **`calendar=None` is not optional here.** Periods must count *observations* on the
  compiled panel; a calendar realigns or drops irregular timestamps and shifts every
  lookback. The contract owns the bar grid — do not re-derive it inside the feature call.
- **The panel must still carry `open/high/low/close/volume`.** `compute_features` validates
  the OHLCV schema before it validates the feature's own inputs: a close-only frame raises
  `DataSchemaError: Missing required OHLCV columns` even for `["rsi"]`.
- **Asset columns are auto-detected** (`asset_id`, `symbol`, `ticker`); a single-asset frame
  without one works.
- **One configuration per name needs `output`.** Asking for `sma` twice without distinct
  output names, an unknown parameter, or an output that overwrites an input column raises
  `ValueError` before any computation runs.
- `LazyFrame` in returns `LazyFrame` out; features compute in dependency order.

## Discovery before writing an expression

```python
from ml4t.engineer import FeatureCatalog

cat = FeatureCatalog()
cat.describe("rsi")            # category, description, formula, input_type, ta_lib_compatible
cat.by_input_type("close")     # 72 names at 0.2.2 (116 at 0.2.1); also 'returns', 'quote', 'HLC', 'OHLCV', ...
cat.search("kyle")             # [('kyle_lambda', 1.3)]
```

`describe()` before implementing is the rule: it states the input type and whether the
indicator is TA-Lib-compatible, which is the difference between reusing a verified
implementation and guessing at one.

Deeper, task-shaped guidance is vendored in the repo already:
`.agents/skills/ml4t-compute-features/SKILL.md`, `ml4t-feature-families`,
`ml4t-lookahead-bias`, `ml4t-feature-validation`.

The upstream user guide is mirrored in [`ml4t-engineer/`](ml4t-engineer/README.md) — feature
registry, discovery, labeling, preprocessing, dataset builder, fractional differencing,
alternative bars, and the Pipeline migration notes.

## Where features enter a warden module

| protocol | seam | who owns the frame |
|---|---|---|
| `CausalModelStrategy` | `pipeline.compute(bars_df, contract)` | Warden (fold-local scaling, IC, labels) |
| `CausalRulesStrategy` / `TopKSignalStrategy` | `score_expr(params) -> pl.Expr` | Warden Engine, via `DataFeed` signals |

Templates: `strategies/templates/signal_topk_template.py`, `signal_event_template.py`.

`warden_evidence.feature_cache` already binds `ml4t.engineer.__version__` into the feature
identity, so a feature-cache hit means *this* library version produced those bytes. A
version bump therefore invalidates the cache — treat a dependency bump as a data event
that needs revalidation, not as a code refactor.

## What the registry will not give you

Write these yourself, on the panel, inside the module:

- cross-sectional arithmetic — `rank()`, top-K selection, long/short legs
  (`pl.col(score).rank().over("timestamp")`), not a 136-registry feature;
- venue transforms — funding windows, contract multipliers, quote-volume ranking;
- labels — `ml4t.engineer.labeling` (`meta_labels`, `compute_bet_size`) is already wired
  into `src/warden/gates.py`, so do not duplicate label logic in a module;
- costs, gates, and admission thresholds — Warden's, not the library's.

## Before spending a stage

Two checks on the frame `compute()` returns:

- **No label-shaped column names** — `label`, `target`, `forward`, `fut_` anywhere in the
  name raise `ValueError` from `protocols.py`; Warden drops such columns from validation
  frames before a fold fits.
- **Warmup nulls are fine, infinities are not.** A 20-bar Bollinger band leaves nulls in
  their first bars and every consumer (`leakage.py`, gate IC) calls `drop_nulls()`. A
  `±inf` survives that and reaches the estimator; guard divides and `log`s at the source.

The *input panel* is stricter than the features: contract validation requires non-null,
finite, positive OHLCV for every row before a strategy sees it — so build features on a
panel the contract already accepted, not on a hand-filtered copy.
