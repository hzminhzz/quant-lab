# Vendored `ml4t-models` user guide

All 19 pages of `https://ml4trading.io/docs/models/` from that section's own
`docs/models/sitemap.xml`, copied 2026-12-01 with navigation stripped and code blocks kept
verbatim. Installed here: `ml4t-models` 0.1.5 (`pyproject.toml`).

`ml4t-models` is a declared dependency but nothing in `src/` imports it yet; these pages are
the reference for the estimator families Warden's `cross_sectional_ml` family may adopt
(latent-factor models, portfolio learning, stochastic discount factor). Gates, not this
library, own what counts as a pass.

| Page | What it settles |
|---|---|
| [overview.md](overview.md) | Package scope and how it relates to Engineer/Diagnostic |
| [getting-started/installation.md](getting-started/installation.md) | Install and extras |
| [getting-started/quickstart.md](getting-started/quickstart.md) | First model fit end to end |
| [user-guide.md](user-guide.md) | Guide index |
| [user-guide/data-contracts.md](user-guide/data-contracts.md) | Input shapes and panel requirements |
| [user-guide/training-procedures.md](user-guide/training-procedures.md) | Fit/CV procedures |
| [user-guide/direct-asset-prediction.md](user-guide/direct-asset-prediction.md) | Predicting returns asset by asset |
| [user-guide/latent-factor-models.md](user-guide/latent-factor-models.md) | Latent-factor (PCA/IPCA-style) estimators |
| [user-guide/latent-factor-pipelines.md](user-guide/latent-factor-pipelines.md) | End-to-end latent-factor pipelines |
| [user-guide/portfolio-learning.md](user-guide/portfolio-learning.md) | Learning portfolio weights directly |
| [user-guide/stochastic-discount-factor.md](user-guide/stochastic-discount-factor.md) | SDF estimation |
| [user-guide/integration.md](user-guide/integration.md) | Using Models with Engineer and Diagnostic |
| [reference/model-families.md](reference/model-families.md) | Every family, its inputs and assumptions |
| [reference/architecture.md](reference/architecture.md) | Module layout |
| [reference/api-stability.md](reference/api-stability.md) | What is stable vs provisional |
| [reference/release-gates.md](reference/release-gates.md) | Library-side release criteria (not Warden's gates) |
| [reference/academic-references.md](reference/academic-references.md) | Papers behind each family |
| [book-guide.md](book-guide.md) | Book chapter map |
| [api.md](api.md) | Full API reference (~121 KB, 252 signatures) — grep it |

Refresh: re-crawl `https://ml4trading.io/docs/models/sitemap.xml` when the installed
`ml4t-models` version changes.
