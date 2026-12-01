# Vendored `ml4t-diagnostic` user guide

All 25 pages of `https://ml4trading.io/docs/diagnostic/`, listed in that site's own
`docs/diagnostic/sitemap.xml`, copied on 2026-12-01 with navigation stripped and code blocks
kept verbatim. Installed here: `ml4t-diagnostic` 0.2.1 (`pyproject.toml`).

These are the methods behind Warden's gates: deflated Sharpe, HAC-adjusted IC, CPCV,
validation stages, and the diagnostic objects the Step/Stage diagnostics embed. Read them
when attributing a `REVISE`, choosing a fold scheme, or explaining a gate number — the
governing *policy* is still `../WORKFLOW.md` and `../RESEARCH-GOVERNANCE.md`.

| Page | What it settles |
|---|---|
| [overview.md](overview.md) | Package overview and where each diagnostic applies |
| [getting-started/installation.md](getting-started/installation.md) | Install and extra requirements |
| [getting-started/quickstart.md](getting-started/quickstart.md) | First signal analysis end to end |
| [user-guide/validation-tiers.md](user-guide/validation-tiers.md) | Feature → signal → model → portfolio stages and the API for each |
| [user-guide/workflows.md](user-guide/workflows.md) | Composed diagnostic workflows |
| [user-guide/feature-diagnostics.md](user-guide/feature-diagnostics.md) | Per-feature time-series and distribution checks |
| [user-guide/feature-selection.md](user-guide/feature-selection.md) | In-fold selection without leakage |
| [user-guide/cross-validation.md](user-guide/cross-validation.md) | Leakage-aware CV: purging and embargo |
| [user-guide/cv-configuration.md](user-guide/cv-configuration.md) | Configuring the splitters |
| [user-guide/statistical-tests.md](user-guide/statistical-tests.md) | Multiple-testing corrections |
| [user-guide/trade-analysis.md](user-guide/trade-analysis.md) | Trade-level diagnostics |
| [user-guide/backtest-tearsheets.md](user-guide/backtest-tearsheets.md) | HTML backtest reports |
| [user-guide/migration.md](user-guide/migration.md) | Porting Alphalens / Pyfolio analyses (85 code blocks) |
| [user-guide/empyrical-migration.md](user-guide/empyrical-migration.md) | Metric-by-metric Empyrical replacements |
| [methods/deflated-sharpe-ratio.md](methods/deflated-sharpe-ratio.md) | DSR — the multiple-testing hurdle a family's rank imposes |
| [methods/hac-ic.md](methods/hac-ic.md) | HAC-adjusted IC standard errors |
| [methods/cpcv.md](methods/cpcv.md) | Combinatorial purged CV (`CombinatorialCV`) |
| [methods/calibration.md](methods/calibration.md) | Probability calibration of model outputs |
| [methods.md](methods.md) | Method index |
| [reference/architecture.md](reference/architecture.md) | Module layout and data flow |
| [reference/references.md](reference/references.md) | Academic references behind each method |
| [DASHBOARD.md](DASHBOARD.md) | Trade-SHAP dashboard |
| [book-guide.md](book-guide.md), [book-guide/case-studies.md](book-guide/case-studies.md) | Book chapter map and case studies |
| [api.md](api.md) | Full API reference (~717k chars, 545 signatures) — grep this, do not read it whole |

Refresh: re-run the sitemap and rewrite these files when the installed `ml4t-diagnostic`
version changes.

## Import paths verified against the installed 0.2.1

The pages sometimes show a shorter import than the package actually exposes. These were
checked by importing them in this checkout's environment:

| Name | Works as |
|---|---|
| `CombinatorialCV`, `WalkForwardCV` | `from ml4t.diagnostic.splitters import ...` |
| `FeatureSelector`, `SelectionReport` | `from ml4t.diagnostic.selection.systematic import ...` |
| `analyze_signal` | `from ml4t.diagnostic.signal.core import ...` |
| `FeatureDiagnostics` | `from ml4t.diagnostic.evaluation.feature_diagnostics import ...` |
| `compute_ic_hac_stats` | `from ml4t.diagnostic.metrics.ic_inference import ...` |
| `Evaluator` | `from ml4t.diagnostic.evaluation.framework import ...` |

`ml4t.diagnostic.evaluation` does not re-export `analyze_signal`, `FeatureDiagnostics`, or
`FeatureSelector` at package root in 0.2.1.

