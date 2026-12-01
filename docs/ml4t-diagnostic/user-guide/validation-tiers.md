<!-- vendored from https://ml4trading.io/docs/diagnostic/user-guide/validation-tiers/ on 2026-12-01; upstream page text, navigation stripped -->
# ml4t-diagnostic — user-guide/validation-tiers

source: https://ml4trading.io/docs/diagnostic/user-guide/validation-tiers/

Validation Stages
Apply diagnostics at four points in a research and production process. Each
stage answers a different question and produces inputs for the next stage.
Feature stage
Test whether each candidate feature has suitable time-series and distribution
properties. Measure predictive value separately with information coefficient
analysis. Run feature selection inside each training fold to prevent leakage.
Relevant APIs:

FeatureDiagnostics
compute_ic_hac_stats
FeatureSelector

Start with feature diagnostics and
feature selection.
Signal and model stage
Measure cross-sectional IC, quantile spreads, monotonicity, and turnover on
out-of-sample predictions. Use purged validation when forward labels overlap.
Relevant APIs:

analyze_signal
WalkForwardCV
CombinatorialCV

Start with the quickstart and
cross-validation guide.
Backtest stage
Correct performance claims for the number and dependence of tested variants.
Inspect trade distributions and recurring losses. Preserve the complete trial
set so Deflated Sharpe Ratio and PBO receive the intended inputs.
Relevant APIs:

deflated_sharpe_ratio
compute_pbo
benjamini_hochberg_fdr
TradeAnalysis

Start with statistical tests and
trade analysis.
Portfolio stage
Monitor realized performance, drawdowns, tail risk, and factor exposure. Keep
the research correction inputs, data window, benchmark, and configuration with
each report.
Relevant APIs:

PortfolioAnalysis
FactorAnalysis
generate_backtest_tearsheet

Start with backtest tearsheets. The executable
workflow connects signal, cross-validation, strategy, and
portfolio checks.
