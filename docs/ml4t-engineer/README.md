# Vendored `ml4t-engineer` user guide

Page text copied from `https://ml4trading.io/docs/engineer/user-guide/` on 2026-12-01,
navigation stripped, one file per page. The installed library here is `ml4t-engineer`
0.2.2 (`uv.lock`), which is the registry every count below describes.

Read `../ML4T-FEATURES.md` first: it is the warden-specific layer (call shape on a compiled
panel, protocol seams, feature-cache identity). These pages are the upstream reference
behind it.

| Page | What it settles |
|---|---|
| [features.md](features.md) | The 136-feature registry by category, `compute_features()` signatures, `feature_catalog.by_input_type`, custom parameters and `output` naming |
| [discovery.md](discovery.md) | `get_registry()` / `FeatureCatalog` programmatic metadata: list, filter, search, describe |
| [ml-readiness.md](ml-readiness.md) | The `normalized` metadata flag — which features can enter a model raw and which need a preprocessing step |
| [preprocessing.md](preprocessing.md) | sklearn-compatible Polars scalers; fit on train only |
| [dataset-builder.md](dataset-builder.md) | `MLDatasetBuilder`: split, train-only scaling, fold-level preprocessing |
| [labeling.md](labeling.md) | The 7 labeling methods (triple barrier, ATR barriers, meta-labels, bet sizing) |
| [fractional-differencing.md](fractional-differencing.md) | FFD and `find_optimal_d()` — stationarity without destroying memory |
| [bars.md](bars.md) | Alternative bar sampling (tick/volume/dollar) instead of time bars |
| [pipeline-migration.md](pipeline-migration.md) | Porting Zipline `Pipeline` factor/`top(3)` screens to native Polars expressions |
| [optional-input-migration.md](optional-input-migration.md) | Pyfolio-style market/loadings containers, sector and loading inputs |

Related domain skills, already vendored in this repo: `.agents/skills/ml4t-compute-features/`,
`ml4t-feature-families`, `ml4t-feature-selection`, `ml4t-feature-validation`,
`ml4t-lookahead-bias`, `ml4t-triple-barrier`, `ml4t-meta-labels`, `ml4t-build-bars`,
`ml4t-canonical-schema`.

Refresh: re-run the same pages and rewrite these files; a version bump of the installed
library is the trigger, because `warden_evidence/feature_cache.py` keys cached feature
artifacts on `ml4t.engineer.__version__`.
