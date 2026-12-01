<!-- vendored from https://ml4trading.io/docs/diagnostic/api/ on 2026-12-01; upstream page text, navigation stripped -->
# ml4t-diagnostic — api

source: https://ml4trading.io/docs/diagnostic/api/

API Reference
This reference is organized by import surface rather than by source tree alone.
Recommended Imports

Use case
Import surface

Stable application code
ml4t.diagnostic.api

Notebook and exploratory work
ml4t.diagnostic

Metrics and feature statistics
ml4t.diagnostic.metrics

Statistical primitives
ml4t.diagnostic.evaluation.stats

Splitters and fold persistence
ml4t.diagnostic.splitters

Signal analysis
ml4t.diagnostic.signal

Backtest bridges
ml4t.diagnostic.integration

Plotly figures and dashboards
ml4t.diagnostic.visualization

Stable API (ml4t.diagnostic.api)
Use this module when you want imports that are less sensitive to future re-export
cleanup at the package root.

Category
Objects

Validation workflows
ValidatedCrossValidation, ValidatedCrossValidationConfig, validated_cross_val_score, ValidationResult, ValidationFoldResult

Diagnostics
FeatureDiagnostics, FeatureDiagnosticsResult, TradeAnalysis, PortfolioAnalysis, BarrierAnalysis

Signal analysis
analyze_signal, SignalResult

Splitters
CombinatorialCV, WalkForwardCV

Metrics
quantile_profile, QuantileProfile, cross_sectional_ic_series, cross_sectional_ic, pooled_ic, compute_ic_hac_stats, compute_mdi_importance, compute_permutation_importance, compute_shap_importance, compute_h_statistic, compute_shap_interactions, analyze_ml_importance, analyze_interactions

Package-Level Convenience API (ml4t.diagnostic)
The package root re-exports the most common classes and configs for interactive use:

Category
Objects

Core workflows
ValidatedCrossValidation, FeatureSelector, analyze_signal, BarrierAnalysis

Metrics
quantile_profile, QuantileProfile

Result types
SignalResult, data-quality schemas

Configuration
DiagnosticConfig, StatisticalConfig, PortfolioConfig, TradeConfig, SignalConfig, EventConfig, BarrierConfig, ReportConfig, RuntimeConfig

Optional visuals
selected barrier-analysis plot functions when viz dependencies are installed

Configuration

            config

        ML4T Diagnostic Configuration System.
This module provides comprehensive Pydantic v2 configuration schemas for the
ML4T Diagnostic framework, covering:

Feature Evaluation: Diagnostics, cross-feature analysis, feature-outcome relationships
Portfolio Evaluation: Risk/return metrics, Bayesian comparison
Statistical Framework: PSR, MinTRL, DSR, FDR for multiple testing correction
Reporting: HTML, JSON, visualization settings

Examples:
    Quick start with defaults:
```python
>>> from ml4t.diagnostic.config import DiagnosticConfig
>>> config = DiagnosticConfig()
```

    Custom configuration:
```python
>>> config = DiagnosticConfig(
...     stationarity=StationaritySettings(significance_level=0.01),
...     ic=ICSettings(lag_structure=[0, 1, 5, 10]),
... )
```

    Load from YAML:
```python
>>> config = DiagnosticConfig.from_yaml("config.yaml")
```

    Use presets:
```python
>>> config = DiagnosticConfig.for_quick_analysis()
```

            DiagnosticConfig

              Bases: BaseConfig

        Consolidated configuration for feature analysis (single-level nesting).
Provides comprehensive feature diagnostics with direct access to all settings:
- config.stationarity.enabled (not config.module_a.stationarity.enabled)
Examples

config = DiagnosticConfig(
...     stationarity=StationaritySettings(significance_level=0.01),
...     ic=ICSettings(lag_structure=[0, 1, 5, 10, 21]),
... )
config.to_yaml("diagnostic_config.yaml")

            for_quick_analysis

      classmethod

```python
for_quick_analysis()
```

        Preset for quick exploratory analysis.

              Source code in src/ml4t/diagnostic/config/feature_config.py
```python
349
350
351
352
353
354
355
356
357
358
359
360
361
```
```python
@classmethod
def for_quick_analysis(cls) -> DiagnosticConfig:
    """Preset for quick exploratory analysis."""
    return cls(
        stationarity=StationaritySettings(pp_enabled=False),
        volatility=VolatilitySettings(detect_clustering=False),
        distribution=DistributionSettings(detect_outliers=False),
        correlation=CorrelationSettings(lag_correlations=False),
        pca=PCASettings(enabled=False),
        clustering=ClusteringSettings(enabled=False),
        ic=ICSettings(hac_adjustment=False, compute_decay=False),
        ml_diagnostics=MLDiagnosticsSettings(shap_analysis=False, drift_detection=False),
    )
```

            for_research

      classmethod

```python
for_research()
```

        Preset for academic research (comprehensive).

              Source code in src/ml4t/diagnostic/config/feature_config.py
```python
363
364
365
366
367
368
369
370
371
372
373
374
375
376
377
378
379
380
381
382
383
384
385
386
387
388
389
390
391
```
```python
@classmethod
def for_research(cls) -> DiagnosticConfig:
    """Preset for academic research (comprehensive)."""
    return cls(
        stationarity=StationaritySettings(pp_enabled=True),
        volatility=VolatilitySettings(window_sizes=[10, 21, 63]),
        distribution=DistributionSettings(
            detect_outliers=True,
            normality_tests=[
                NormalityTest.JARQUE_BERA,
                NormalityTest.SHAPIRO,
                NormalityTest.ANDERSON,
            ],
        ),
        correlation=CorrelationSettings(
            methods=[
                CorrelationMethod.PEARSON,
                CorrelationMethod.SPEARMAN,
                CorrelationMethod.KENDALL,
            ],
            lag_correlations=True,
        ),
        pca=PCASettings(enabled=True),
        clustering=ClusteringSettings(enabled=True),
        ic=ICSettings(lag_structure=[0, 1, 5, 10, 21], hac_adjustment=True, compute_decay=True),
        binary_classification=BinaryClassificationSettings(enabled=True),
        threshold_analysis=ThresholdAnalysisSettings(enabled=True),
        ml_diagnostics=MLDiagnosticsSettings(shap_analysis=True, drift_detection=True),
    )
```

            for_production

      classmethod

```python
for_production()
```

        Preset for production monitoring (fast, focused on drift).

              Source code in src/ml4t/diagnostic/config/feature_config.py
```python
393
394
395
396
397
398
399
400
401
402
403
404
405
406
407
408
```
```python
@classmethod
def for_production(cls) -> DiagnosticConfig:
    """Preset for production monitoring (fast, focused on drift)."""
    return cls(
        stationarity=StationaritySettings(pp_enabled=False),
        acf=ACFSettings(enabled=False),
        volatility=VolatilitySettings(enabled=False),
        distribution=DistributionSettings(test_normality=False, compute_moments=True),
        correlation=CorrelationSettings(lag_correlations=False),
        pca=PCASettings(enabled=False),
        clustering=ClusteringSettings(enabled=False),
        ic=ICSettings(compute_decay=False),
        ml_diagnostics=MLDiagnosticsSettings(
            feature_importance=True, drift_detection=True, drift_window=21
        ),
    )
```

            StatisticalConfig

              Bases: BaseConfig

        Consolidated configuration for statistical testing.
Orchestrates advanced Sharpe ratio analysis with multiple testing correction.
Examples

config = StatisticalConfig(
...     psr=PSRSettings(target_sharpe=1.0),
...     dsr=DSRSettings(n_trials=500),
... )
Or use presets
config = StatisticalConfig.for_research()

            for_quick_check

      classmethod

```python
for_quick_check()
```

        Preset for quick overfitting check (PSR + DSR only).

              Source code in src/ml4t/diagnostic/config/sharpe_config.py
```python
153
154
155
156
157
158
159
160
161
```
```python
@classmethod
def for_quick_check(cls) -> StatisticalConfig:
    """Preset for quick overfitting check (PSR + DSR only)."""
    return cls(
        psr=PSRSettings(compute_for_thresholds=None),
        mintrl=MinTRLSettings(enabled=False),
        dsr=DSRSettings(n_trials=100),
        fdr=FDRSettings(enabled=False),
    )
```

            for_research

      classmethod

```python
for_research()
```

        Preset for academic research (comprehensive analysis).

              Source code in src/ml4t/diagnostic/config/sharpe_config.py
```python
163
164
165
166
167
168
169
170
171
172
173
174
175
176
177
```
```python
@classmethod
def for_research(cls) -> StatisticalConfig:
    """Preset for academic research (comprehensive analysis)."""
    return cls(
        psr=PSRSettings(
            compute_for_thresholds=[0.0, 0.5, 1.0, 1.5, 2.0],
            confidence_level=0.99,
        ),
        mintrl=MinTRLSettings(compute_for_thresholds=[0.0, 0.5, 1.0]),
        dsr=DSRSettings(n_trials=500, prob_zero_sharpe=0.5),
        fdr=FDRSettings(
            method=FDRMethod.BENJAMINI_YEKUTIELI,
            alpha=0.05,
        ),
    )
```

            for_publication

      classmethod

```python
for_publication()
```

        Preset for academic publication (very conservative).

              Source code in src/ml4t/diagnostic/config/sharpe_config.py
```python
179
180
181
182
183
184
185
186
187
188
189
190
191
192
193
194
```
```python
@classmethod
def for_publication(cls) -> StatisticalConfig:
    """Preset for academic publication (very conservative)."""
    return cls(
        psr=PSRSettings(confidence_level=0.99, target_sharpe=0.5),
        mintrl=MinTRLSettings(confidence_level=0.99, target_sharpe=0.5),
        dsr=DSRSettings(
            n_trials=1000,
            prob_zero_sharpe=0.8,
            variance_inflation=1.5,
        ),
        fdr=FDRSettings(
            method=FDRMethod.BONFERRONI,
            alpha=0.01,
        ),
    )
```

            PortfolioConfig

              Bases: BaseConfig

        Consolidated configuration for portfolio evaluation.
Orchestrates portfolio performance analysis with metrics, Bayesian
comparison, time aggregation, and drawdown analysis.
Examples

config = PortfolioConfig(
...     metrics=MetricsSettings(risk_free_rate=0.02),
...     bayesian=BayesianSettings(enabled=True),
... )
config.to_yaml("portfolio_config.yaml")

            for_quick_analysis

      classmethod

```python
for_quick_analysis()
```

        Preset for quick exploratory analysis.

              Source code in src/ml4t/diagnostic/config/portfolio_config.py
```python
169
170
171
172
173
174
175
176
177
```
```python
@classmethod
def for_quick_analysis(cls) -> PortfolioConfig:
    """Preset for quick exploratory analysis."""
    return cls(
        metrics=MetricsSettings(metrics=[PortfolioMetric.SHARPE, PortfolioMetric.MAX_DRAWDOWN]),
        bayesian=BayesianSettings(enabled=False),
        aggregation=AggregationSettings(compute_rolling=False),
        drawdown=DrawdownSettings(compute_recovery_time=False),
    )
```

            for_research

      classmethod

```python
for_research()
```

        Preset for academic research.

              Source code in src/ml4t/diagnostic/config/portfolio_config.py
```python
179
180
181
182
183
184
185
186
187
188
189
190
191
192
193
194
195
196
197
198
199
200
201
```
```python
@classmethod
def for_research(cls) -> PortfolioConfig:
    """Preset for academic research."""
    return cls(
        metrics=MetricsSettings(
            metrics=[
                PortfolioMetric.SHARPE,
                PortfolioMetric.SORTINO,
                PortfolioMetric.CALMAR,
                PortfolioMetric.MAX_DRAWDOWN,
                PortfolioMetric.VAR,
                PortfolioMetric.CVAR,
                PortfolioMetric.OMEGA,
            ]
        ),
        bayesian=BayesianSettings(enabled=True, n_samples=50000),
        aggregation=AggregationSettings(
            frequencies=[TimeFrequency.DAILY, TimeFrequency.WEEKLY, TimeFrequency.MONTHLY],
            compute_rolling=True,
            rolling_windows=[21, 63, 126, 252],
        ),
        drawdown=DrawdownSettings(compute_underwater_curve=True, top_n_drawdowns=10),
    )
```

            for_production

      classmethod

```python
for_production()
```

        Preset for production monitoring.

              Source code in src/ml4t/diagnostic/config/portfolio_config.py
```python
203
204
205
206
207
208
209
210
211
212
213
214
215
```
```python
@classmethod
def for_production(cls) -> PortfolioConfig:
    """Preset for production monitoring."""
    return cls(
        metrics=MetricsSettings(
            metrics=[PortfolioMetric.SHARPE, PortfolioMetric.MAX_DRAWDOWN, PortfolioMetric.VAR]
        ),
        bayesian=BayesianSettings(enabled=False),
        aggregation=AggregationSettings(
            frequencies=[TimeFrequency.DAILY], compute_rolling=True, rolling_windows=[21, 63]
        ),
        drawdown=DrawdownSettings(compute_recovery_time=False),
    )
```

            TradeConfig

              Bases: BaseConfig

        Consolidated configuration for trade analysis.
Combines trade extraction, filtering, SHAP alignment, error pattern
clustering, and hypothesis generation into a single configuration.
Examples

config = TradeConfig(
...     extraction=ExtractionSettings(n_worst=50),
...     clustering=ClusteringSettings(min_cluster_size=10),
... )
config.to_yaml("trade_config.yaml")

            n_worst

      property

```python
n_worst
```

        Number of worst trades (shortcut).

            n_best

      property

```python
n_best
```

        Number of best trades (shortcut).

            warn_low_min_trades

      classmethod

```python
warn_low_min_trades(v)
```

        Warn if min_trades is very low.

              Source code in src/ml4t/diagnostic/config/trade_analysis_config.py
```python
252
253
254
255
256
257
258
259
260
261
262
263
```
```python
@field_validator("min_trades_for_clustering")
@classmethod
def warn_low_min_trades(cls, v: int) -> int:
    """Warn if min_trades is very low."""
    if v < 10:
        import warnings

        warnings.warn(
            f"min_trades_for_clustering={v} may not identify reliable patterns. Use >= 20.",
            stacklevel=2,
        )
    return v
```

            for_quick_diagnostics

      classmethod

```python
for_quick_diagnostics()
```

        Preset for quick diagnostics (minimal clustering).

              Source code in src/ml4t/diagnostic/config/trade_analysis_config.py
```python
265
266
267
268
269
270
271
272
273
274
275
```
```python
@classmethod
def for_quick_diagnostics(cls) -> TradeConfig:
    """Preset for quick diagnostics (minimal clustering)."""
    return cls(
        extraction=ExtractionSettings(n_worst=20, n_best=10),
        alignment=AlignmentSettings(top_n_features=10),
        clustering=ClusteringSettings(min_cluster_size=3, max_clusters=5),
        hypothesis=HypothesisSettings(template_library="minimal", max_per_cluster=3),
        min_trades_for_clustering=10,
        generate_visualizations=False,
    )
```

            for_deep_analysis

      classmethod

```python
for_deep_analysis()
```

        Preset for comprehensive analysis.

              Source code in src/ml4t/diagnostic/config/trade_analysis_config.py
```python
277
278
279
280
281
282
283
284
285
286
287
288
289
290
291
292
293
294
295
296
297
298
```
```python
@classmethod
def for_deep_analysis(cls) -> TradeConfig:
    """Preset for comprehensive analysis."""
    return cls(
        extraction=ExtractionSettings(n_worst=50, n_best=20, compute_statistics=True),
        alignment=AlignmentSettings(top_n_features=None, mode="average"),
        clustering=ClusteringSettings(
            method=ClusteringMethod.HIERARCHICAL,
            linkage=LinkageMethod.WARD,
            min_cluster_size=10,
            max_clusters=None,
            normalization="l2",
        ),
        hypothesis=HypothesisSettings(
            min_confidence=0.6,
            max_per_cluster=10,
            include_interactions=True,
            template_library="comprehensive",
        ),
        min_trades_for_clustering=30,
        generate_visualizations=True,
    )
```

            for_production

      classmethod

```python
for_production()
```

        Preset for production monitoring (efficient, focused).

              Source code in src/ml4t/diagnostic/config/trade_analysis_config.py
```python
300
301
302
303
304
305
306
307
308
309
310
311
```
```python
@classmethod
def for_production(cls) -> TradeConfig:
    """Preset for production monitoring (efficient, focused)."""
    return cls(
        extraction=ExtractionSettings(n_worst=20, n_best=5, group_by_symbol=True),
        alignment=AlignmentSettings(top_n_features=15),
        clustering=ClusteringSettings(min_cluster_size=5, max_clusters=8),
        hypothesis=HypothesisSettings(min_confidence=0.7, max_per_cluster=3),
        min_trades_for_clustering=15,
        generate_visualizations=False,
        cache_shap_vectors=True,
    )
```

            SignalConfig

              Bases: BaseConfig

        Consolidated configuration for signal analysis.
Combines analysis settings, RAS adjustment, visualization, and
multi-signal batch analysis into a single configuration class.
Examples

config = SignalConfig(
...     analysis=AnalysisSettings(quantiles=10, periods=(1, 5)),
...     visualization=VisualizationSettings(theme="dark"),
... )
config.to_yaml("signal_config.yaml")

            quantiles

      property

```python
quantiles
```

        Number of quantiles (shortcut).

            periods

      property

```python
periods
```

        Forward return periods (shortcut).

            filter_zscore

      property

```python
filter_zscore
```

        Outlier z-score threshold (shortcut).

            compute_turnover

      property

```python
compute_turnover
```

        Compute turnover metrics (shortcut).

            validate_quantile_labels_count

```python
validate_quantile_labels_count()
```

        Ensure quantile_labels matches quantiles count if provided.

              Source code in src/ml4t/diagnostic/config/signal_config.py
```python
177
178
179
180
181
182
183
184
185
186
```
```python
@model_validator(mode="after")
def validate_quantile_labels_count(self) -> SignalConfig:
    """Ensure quantile_labels matches quantiles count if provided."""
    if self.analysis.quantile_labels is not None:
        if len(self.analysis.quantile_labels) != self.analysis.quantiles:
            raise ValueError(
                f"quantile_labels length ({len(self.analysis.quantile_labels)}) "
                f"must match quantiles ({self.analysis.quantiles})"
            )
    return self
```

            EventConfig

              Bases: BaseConfig

        Configuration for event study analysis.
Configures the event study methodology including window parameters,
abnormal return model, and statistical test.
Attributes
window : WindowSettings
    Window configuration (estimation and event periods)
model : str
    Model for computing normal/expected returns
test : str
    Statistical test for significance
confidence_level : float
    Confidence level for intervals
min_estimation_obs : int
    Minimum observations in estimation window
Examples

config = EventConfig(
...     window=WindowSettings(estimation_start=-252, event_end=10),
...     model="market_model",
...     test="boehmer",
... )

            alpha

      property

```python
alpha
```

        Significance level (1 - confidence_level).

            BarrierConfig

              Bases: BaseConfig

        Consolidated configuration for barrier analysis.
Combines analysis settings, column mappings, and visualization options
into a single configuration class.
Examples

config = BarrierConfig(
...     analysis=AnalysisSettings(n_quantiles=5),
...     visualization=VisualizationSettings(theme="dark"),
... )
config.to_yaml("barrier_config.yaml")

            n_quantiles

      property

```python
n_quantiles
```

        Number of quantiles (shortcut).

            significance_level

      property

```python
significance_level
```

        Significance level (shortcut).

            decile_method

      property

```python
decile_method
```

        Decile method (shortcut).

            min_observations_per_quantile

      property

```python
min_observations_per_quantile
```

        Minimum observations per quantile (shortcut).

            filter_zscore

      property

```python
filter_zscore
```

        Z-score filter threshold (shortcut).

            drop_timeout

      property

```python
drop_timeout
```

        Drop timeout outcomes (shortcut).

            bootstrap_n_resamples

      property

```python
bootstrap_n_resamples
```

        Bootstrap resamples (shortcut).

            hit_rate_min_observations

      property

```python
hit_rate_min_observations
```

        Hit rate minimum observations (shortcut).

            profit_factor_epsilon

      property

```python
profit_factor_epsilon
```

        Profit factor epsilon (shortcut).

            signal_col

      property

```python
signal_col
```

        Signal column name (shortcut).

            date_col

      property

```python
date_col
```

        Date column name (shortcut).

            asset_col

      property

```python
asset_col
```

        Asset column name (shortcut).

            label_col

      property

```python
label_col
```

        Label column name (shortcut).

            label_return_col

      property

```python
label_return_col
```

        Label return column name (shortcut).

            label_bars_col

      property

```python
label_bars_col
```

        Label bars column name (shortcut).

            validate_column_uniqueness

```python
validate_column_uniqueness()
```

        Ensure column names don't conflict.

              Source code in src/ml4t/diagnostic/config/barrier_config.py
```python
194
195
196
197
198
199
200
```
```python
@model_validator(mode="after")
def validate_column_uniqueness(self) -> BarrierConfig:
    """Ensure column names don't conflict."""
    cols = [self.columns.signal_col, self.columns.date_col, self.columns.asset_col]
    if len(cols) != len(set(cols)):
        raise ValueError(f"Column names must be unique: {cols}")
    return self
```

            ReportConfig

              Bases: BaseConfig

        Top-level configuration for reporting (Module E).
Orchestrates report generation:
- Output formats (HTML, JSON, PDF)
- HTML settings (templates, themes, tables)
- Visualization (plots, colors, interactivity)
- JSON structure

Attributes:

          Name
          Type
          Description

            output_format

                  OutputFormatConfig

                Output format configuration

            html

                  HTMLConfig

                HTML report configuration

            visualization

                  VisualizationConfig

                Visualization configuration

            json

                  VisualizationConfig

                JSON output configuration

            lazy_rendering

                  bool

                Don't generate plots until accessed

            cache_plots

                  bool

                Cache generated plots

            parallel_plotting

                  bool

                Generate plots in parallel

            n_jobs

                  int

                Parallel jobs for plotting

Examples:
```python
>>> # Quick start with defaults
>>> config = ReportConfig()
>>> reporter = Reporter(config)
>>> reporter.generate(results, output_name="my_strategy")
```

```python
>>> # Load from YAML
>>> config = ReportConfig.from_yaml("report_config.yaml")
```

```python
>>> # Custom configuration
>>> config = ReportConfig(
...     output_format=OutputFormatConfig(
...         formats=[ReportFormat.HTML, ReportFormat.PDF]
...     ),
...     html=HTMLConfig(
...         template=ReportTemplate.SUMMARY,
...         theme=ReportTheme.PROFESSIONAL
...     ),
...     visualization=VisualizationConfig(
...         plot_dpi=300,
...         save_plots=True
...     )
... )
```

            for_quick_report

      classmethod

```python
for_quick_report()
```

        Preset for quick HTML-only report (minimal plots).

    Returns:

          Type
          Description

                  ReportConfig

                Config optimized for speed

              Source code in src/ml4t/diagnostic/config/report_config.py
```python
317
318
319
320
321
322
323
324
325
326
327
328
329
330
331
332
333
334
335
336
337
```
```python
@classmethod
def for_quick_report(cls) -> ReportConfig:
    """Preset for quick HTML-only report (minimal plots).

    Returns:
        Config optimized for speed
    """
    return cls(
        output_format=OutputFormatConfig(formats=[ReportFormat.HTML]),
        html=HTMLConfig(
            template=ReportTemplate.SUMMARY,
            interactive_plots=False,  # Faster static plots
        ),
        visualization=VisualizationConfig(
            correlation_heatmap=True,
            time_series_plots=False,
            distribution_plots=False,
            scatter_plots=False,
        ),
        lazy_rendering=True,
    )
```

            for_publication

      classmethod

```python
for_publication()
```

        Preset for publication-quality reports (high-res, all plots).

    Returns:

          Type
          Description

                  ReportConfig

                Config optimized for publication

              Source code in src/ml4t/diagnostic/config/report_config.py
```python
339
340
341
342
343
344
345
346
347
348
349
350
351
352
353
354
355
356
357
358
359
360
361
362
363
364
365
366
367
368
```
```python
@classmethod
def for_publication(cls) -> ReportConfig:
    """Preset for publication-quality reports (high-res, all plots).

    Returns:
        Config optimized for publication
    """
    return cls(
        output_format=OutputFormatConfig(
            formats=[ReportFormat.HTML, ReportFormat.PDF],
            compress=True,
        ),
        html=HTMLConfig(
            template=ReportTemplate.FULL,
            theme=ReportTheme.PROFESSIONAL,
            table_format=TableFormat.STYLED,
        ),
        visualization=VisualizationConfig(
            plot_dpi=300,
            plot_format="pdf",
            save_plots=True,
            correlation_heatmap=True,
            time_series_plots=True,
            distribution_plots=True,
            scatter_plots=True,
        ),
        json_config=JSONConfig(pretty_print=True, include_metadata=True),
        cache_plots=True,
        parallel_plotting=True,
    )
```

            for_programmatic_access

      classmethod

```python
for_programmatic_access()
```

        Preset for programmatic access (JSON only, no plots).

    Returns:

          Type
          Description

                  ReportConfig

                Config optimized for API/programmatic use

              Source code in src/ml4t/diagnostic/config/report_config.py
```python
370
371
372
373
374
375
376
377
378
379
380
381
382
383
384
385
386
387
388
389
390
391
```
```python
@classmethod
def for_programmatic_access(cls) -> ReportConfig:
    """Preset for programmatic access (JSON only, no plots).

    Returns:
        Config optimized for API/programmatic use
    """
    return cls(
        output_format=OutputFormatConfig(formats=[ReportFormat.JSON]),
        visualization=VisualizationConfig(
            correlation_heatmap=False,
            time_series_plots=False,
            distribution_plots=False,
            scatter_plots=False,
        ),
        json_config=JSONConfig(
            pretty_print=False,  # Compact for parsing
            include_raw_data=True,  # Include data for downstream processing
            export_dataframes=DataFrameExportFormat.SPLIT,  # Efficient format
        ),
        lazy_rendering=True,
    )
```

            RuntimeConfig

              Bases: BaseConfig

        Configuration for execution settings.
Centralizes computational resources, caching, and randomness across all
evaluation functions. Pass as a separate parameter to analysis functions.

Attributes:

          Name
          Type
          Description

            n_jobs

                  int

                Number of parallel jobs (-1 for all cores, 1 for serial)

            cache_enabled

                  bool

                Enable caching of expensive computations

            cache_dir

                  Path

                Directory for cache storage

            cache_ttl

                  int | None

                Cache time-to-live in seconds (None for no expiration)

            verbose

                  bool

                Enable verbose output

            random_state

                  int | None

                Random seed for reproducibility

Examples:
```python
>>> from ml4t.diagnostic.config import RuntimeConfig, DiagnosticConfig
>>> runtime = RuntimeConfig(n_jobs=4, verbose=True)
>>> result = analyze_features(df, config=DiagnosticConfig(), runtime=runtime)
```

            model_post_init

```python
model_post_init(__context)
```

        Create cache directory if it doesn't exist.

              Source code in src/ml4t/diagnostic/config/base.py
```python
302
303
304
305
```
```python
def model_post_init(self, __context: Any) -> None:
    """Create cache directory if it doesn't exist."""
    if self.cache_enabled:
        self.cache_dir.mkdir(parents=True, exist_ok=True)
```

            ValidatedCrossValidationConfig

              Bases: BaseConfig

        Configuration for ValidatedCrossValidation orchestration.

Signal Analysis

            signal

        Signal analysis for factor/alpha evaluation.
This module provides tools for analyzing the predictive power of signals
(factors) for future returns.
Main Entry Point
analyze_signal : Compute IC, quantile returns, spread, and turnover
    for a factor signal. This is the recommended way to use this module.
Example

from ml4t.diagnostic.signal import analyze_signal
result = analyze_signal(factor_df, prices_df)
print(result.summary())
result.to_json("results.json")

Building Blocks
For custom workflows, use the component functions:

prepare_data : Join factor with prices and compute forward returns
extract_signal_ic_series : Extract per-date IC values for one horizon
compute_quantile_returns : Compute returns by quantile
compute_turnover : Compute factor turnover rate
filter_outliers : Remove cross-sectional outliers
quantize_factor : Assign quantile labels

            PreparedSignalPanel

      dataclass

```python
PreparedSignalPanel(
    _payload,
    _audit,
    factor_col,
    date_col,
    asset_col,
    _outcome_payload=None,
)
```

        An owned prepared sample with independently accessible loss metadata.

            data

      property

```python
data
```

        Return a new frame without exposing the stored Arrow snapshot.

            metadata

      property

```python
metadata
```

        Return an independent copy of the preparation audit.

            excluded_data

      property

```python
excluded_data
```

        Return excluded keys with their first failing stage and reason.
The Arrow snapshot preserves timestamp precision and timezone. Its
base64 representation also survives the existing analysis JSON export.

            outcome_data

      property

```python
outcome_data
```

        Return an owned long source/end/availability snapshot, when supplied.

            from_prepared

      classmethod

```python
from_prepared(
    data,
    *,
    return_columns,
    factor_col="factor",
    date_col=None,
    asset_col=None,
    timestamp_col=None,
    entity_col=None,
    feed_spec=None,
    calendar=UNSET_CALENDAR,
)
```

        Own a complete supplied panel without cleaning or assigning buckets.
The existing strict prepared-input validator preserves positive sparse
bucket IDs and explicit outcome selectors. Nonfinite numeric values or
ambiguous keys fail rather than silently changing the analytical sample.
No price, endpoint, availability or exchange schedule is inferred.

              Source code in src/ml4t/diagnostic/signal/panel.py
```python
51
52
53
54
55
56
57
58
59
60
61
62
63
64
65
66
67
68
69
70
71
72
73
74
75
76
77
78
79
80
81
82
83
84
85
86
87
88
89
90
91
92
93
94
95
96
97
```
```python
@classmethod
def from_prepared(
    cls,
    data: pl.DataFrame | pd.DataFrame,
    *,
    return_columns: Sequence[str],
    factor_col: str = "factor",
    date_col: str | None = None,
    asset_col: str | None = None,
    timestamp_col: str | None = None,
    entity_col: str | None = None,
    feed_spec: FeedSpec | Mapping[str, Any] | None = None,
    calendar: str | CalendarUnset | None = UNSET_CALENDAR,
) -> PreparedSignalPanel:
    """Own a complete supplied panel without cleaning or assigning buckets.

    The existing strict prepared-input validator preserves positive sparse
    bucket IDs and explicit outcome selectors. Nonfinite numeric values or
    ambiguous keys fail rather than silently changing the analytical sample.
    No price, endpoint, availability or exchange schedule is inferred.
    """
    date_col, asset_col, contract = signal_input_contract(
        feed_spec=feed_spec,
        timestamp_col=timestamp_col,
        entity_col=entity_col,
        date_col=date_col,
        asset_col=asset_col,
        calendar=calendar,
    )
    if len({date_col, asset_col, factor_col, "quantile"}) != 4:
        raise ValueError("prepared keys, factor and quantile must have distinct names")
    frame, payload, metadata = prepared_snapshot(
        data, (), None, factor_col, date_col, asset_col, return_columns=return_columns
    )
    excluded = (
        frame.select(date_col, asset_col)
        .head(0)
        .with_columns(
            pl.lit(None, dtype=pl.String).alias("exclusion_stage"),
            pl.lit(None, dtype=pl.String).alias("exclusion_reason"),
        )
    )
    metadata.update(contract)
    metadata["excluded_data_ipc_base64"] = base64.b64encode(
        excluded.write_ipc(None).getvalue()
    ).decode("ascii")
    return cls(payload, json.dumps(metadata, allow_nan=False), factor_col, date_col, asset_col)
```

            analyze

```python
analyze(
    *,
    min_assets=10,
    ic_method="spearman",
    compute_turnover_flag=False,
    autocorrelation_lags=10,
)
```

        Analyze this exact supplied sample, selectors and bucket IDs.
These labels select supplied columns; they do not establish durations or
calendar conformance. Sparse bucket labels are retained without rebucketing.
Automatic persistence lags use only positive exact-day horizon labels.

              Source code in src/ml4t/diagnostic/signal/panel.py
```python
127
128
129
130
131
132
133
134
135
136
137
138
139
140
141
142
143
144
145
146
147
148
149
150
151
152
153
154
155
156
157
158
159
160
161
162
163
164
165
166
167
168
169
170
171
172
173
174
175
176
177
178
```
```python
def analyze(
    self,
    *,
    min_assets: int = 10,
    ic_method: str = "spearman",
    compute_turnover_flag: bool = False,
    autocorrelation_lags: int = 10,
) -> SignalResult:
    """Analyze this exact supplied sample, selectors and bucket IDs.

    These labels select supplied columns; they do not establish durations or
    calendar conformance. Sparse bucket labels are retained without rebucketing.
    Automatic persistence lags use only positive exact-day horizon labels.
    """
    from ml4t.diagnostic.signal.core import analyze_prepared_signal

    columns = self.metadata["return_columns"]
    data = self.data
    buckets = sorted(int(bucket) for bucket in data["quantile"].unique())
    legacy = (
        bool(buckets)
        and buckets == list(range(1, max(buckets) + 1))
        and all(re.fullmatch(r"[1-9]\d*D", column) for column in columns)
    )
    selection = (
        {"periods": tuple(int(column[:-1]) for column in columns), "quantiles": max(buckets)}
        if legacy
        else {"return_columns": columns}
    )
    result = analyze_prepared_signal(
        data,
        **selection,
        min_assets=min_assets,
        ic_method=ic_method,
        compute_turnover_flag=compute_turnover_flag,
        autocorrelation_lags=autocorrelation_lags,
        factor_col=self.factor_col,
        date_col=self.date_col,
        asset_col=self.asset_col,
        feed_spec=self.metadata.get("feed_spec"),
        calendar=self.metadata.get("calendar_argument", UNSET_CALENDAR),
    )
    return replace(
        result,
        _outcome_data=self._outcome_payload,
        preparation_metadata={
            **result.preparation_metadata,
            "calendar": self.metadata["calendar"],
            "calendar_source": self.metadata["calendar_source"],
            "cleaning": self.metadata,
        },
    )
```

            ic_by_date

```python
ic_by_date(
    *,
    method="spearman",
    group_adjust=False,
    by_group=False,
    min_obs=2,
    date_grid=None,
)
```

        Inspect ICs for this owned sample, with optional outcome/group adjustment.
Unlike analyze(), arbitrary supplied return selectors are supported;
they do not imply a calendar or duration. See compute_signal_ic for
counts, undefined statuses and explicit requested-grid behavior.

              Source code in src/ml4t/diagnostic/signal/panel.py
```python
180
181
182
183
184
185
186
187
188
189
190
191
192
193
194
195
196
197
198
199
200
201
202
203
204
205
206
207
208
```
```python
def ic_by_date(
    self,
    *,
    method: str = "spearman",
    group_adjust: bool = False,
    by_group: bool = False,
    min_obs: int = 2,
    date_grid: pl.DataFrame | pd.DataFrame | None = None,
) -> pl.DataFrame:
    """Inspect ICs for this owned sample, with optional outcome/group adjustment.

    Unlike analyze(), arbitrary supplied return selectors are supported;
    they do not imply a calendar or duration. See compute_signal_ic for
    counts, undefined statuses and explicit requested-grid behavior.
    """
    from ml4t.diagnostic.signal.signal_ic import compute_signal_ic

    return compute_signal_ic(
        self.data,
        return_columns=self.metadata["return_columns"],
        method=method,
        group_adjust=group_adjust,
        by_group=by_group,
        min_obs=min_obs,
        factor_col=self.factor_col,
        date_col=self.date_col,
        asset_col=self.asset_col,
        date_grid=date_grid,
    )
```

            event_returns

```python
event_returns(
    values,
    *,
    input_kind,
    before=5,
    after=15,
    demeaned=True,
    group_adjust=False,
    by_group=False,
    value_col="value",
)
```

        Retain the overall and optional group samples for an event-returns report.

              Source code in src/ml4t/diagnostic/signal/panel.py
```python
210
211
212
213
214
215
216
217
218
219
220
221
222
223
224
225
226
227
228
229
230
231
232
233
234
235
236
237
```
```python
def event_returns(
    self,
    values: pl.DataFrame | pd.DataFrame,
    *,
    input_kind: Literal["levels", "returns"],
    before: int = 5,
    after: int = 15,
    demeaned: bool = True,
    group_adjust: bool = False,
    by_group: bool = False,
    value_col: str = "value",
) -> EventReturnsResult:
    """Retain the overall and optional group samples for an event-returns report."""
    from ml4t.diagnostic.signal.events import analyze_event_returns

    return analyze_event_returns(
        self.data,
        values,
        input_kind=input_kind,
        before=before,
        after=after,
        demeaned=demeaned,
        group_adjust=group_adjust,
        by_group=by_group,
        date_col=self.date_col,
        asset_col=self.asset_col,
        value_col=value_col,
    )
```

            event_study

```python
event_study(
    values,
    *,
    input_kind,
    before=10,
    after=15,
    demeaned=True,
    group_adjust=False,
    by_group=False,
    mean_by_date=True,
    value_col="value",
)
```

        Align this owned event sample without substituting an abnormal-return model.

              Source code in src/ml4t/diagnostic/signal/panel.py
```python
239
240
241
242
243
244
245
246
247
248
249
250
251
252
253
254
255
256
257
258
259
260
261
262
263
264
265
266
267
268
```
```python
def event_study(
    self,
    values: pl.DataFrame | pd.DataFrame,
    *,
    input_kind: Literal["levels", "returns"],
    before: int = 10,
    after: int = 15,
    demeaned: bool = True,
    group_adjust: bool = False,
    by_group: bool = False,
    mean_by_date: bool = True,
    value_col: str = "value",
) -> AlignedEventResult:
    """Align this owned event sample without substituting an abnormal-return model."""
    from ml4t.diagnostic.signal.events import analyze_signal_events

    return analyze_signal_events(
        self.data,
        values,
        input_kind=input_kind,
        before=before,
        after=after,
        demeaned=demeaned,
        group_adjust=group_adjust,
        by_group=by_group,
        mean_by_date=mean_by_date,
        date_col=self.date_col,
        asset_col=self.asset_col,
        value_col=value_col,
    )
```

            factor_weights

```python
factor_weights(
    *, demeaned=True, group_adjust=False, equal_weight=False
)
```

        Inspect factor exposure with explicit zero-signal handling.
See compute_factor_weights for the single shared weight calculation.
This constructs no dated holdings, capital or expiration accounting.

              Source code in src/ml4t/diagnostic/signal/panel.py
```python
270
271
272
273
274
275
276
277
278
279
280
281
282
283
284
285
286
287
288
289
290
291
292
```
```python
def factor_weights(
    self,
    *,
    demeaned: bool = True,
    group_adjust: bool = False,
    equal_weight: bool = False,
) -> pl.DataFrame:
    """Inspect factor exposure with explicit zero-signal handling.

    See compute_factor_weights for the single shared weight calculation.
    This constructs no dated holdings, capital or expiration accounting.
    """
    from ml4t.diagnostic.signal.portfolio import compute_factor_weights

    return compute_factor_weights(
        self.data,
        demeaned=demeaned,
        group_adjust=group_adjust,
        equal_weight=equal_weight,
        factor_col=self.factor_col,
        date_col=self.date_col,
        asset_col=self.asset_col,
    )
```

            factor_returns

```python
factor_returns(
    *,
    demeaned=True,
    group_adjust=False,
    equal_weight=False,
    by_asset=False,
    date_grid=None,
)
```

        Inspect per-asset contributions or aggregate supplied-horizon returns.
Weights do not depend on horizon-specific future availability. See
compute_factor_returns for counts, missing tails and explicit output grids.

              Source code in src/ml4t/diagnostic/signal/panel.py
```python
294
295
296
297
298
299
300
301
302
303
304
305
306
307
308
309
310
311
312
313
314
315
316
317
318
319
320
321
```
```python
def factor_returns(
    self,
    *,
    demeaned: bool = True,
    group_adjust: bool = False,
    equal_weight: bool = False,
    by_asset: bool = False,
    date_grid: pl.DataFrame | pd.DataFrame | None = None,
) -> pl.DataFrame:
    """Inspect per-asset contributions or aggregate supplied-horizon returns.

    Weights do not depend on horizon-specific future availability. See
    compute_factor_returns for counts, missing tails and explicit output grids.
    """
    from ml4t.diagnostic.signal.portfolio import compute_factor_returns

    return compute_factor_returns(
        self.data,
        return_columns=self.metadata["return_columns"],
        demeaned=demeaned,
        group_adjust=group_adjust,
        equal_weight=equal_weight,
        by_asset=by_asset,
        date_grid=date_grid,
        factor_col=self.factor_col,
        date_col=self.date_col,
        asset_col=self.asset_col,
    )
```

            factor_alpha_beta

```python
factor_alpha_beta(
    *,
    annualization_factors,
    returns=None,
    demeaned=True,
    group_adjust=False,
    equal_weight=False,
)
```

        Regress this sample's dated factor returns against its equal-asset universe.
See compute_factor_alpha_beta for explicit compounded scales, provided
returns, finite joint samples, ownership and undefined-fit differences.

              Source code in src/ml4t/diagnostic/signal/panel.py
```python
323
324
325
326
327
328
329
330
331
332
333
334
335
336
337
338
339
340
341
342
343
344
345
346
347
348
349
350
```
```python
def factor_alpha_beta(
    self,
    *,
    annualization_factors: Mapping[str, float],
    returns: pl.DataFrame | pd.DataFrame | pd.Series | None = None,
    demeaned: bool = True,
    group_adjust: bool = False,
    equal_weight: bool = False,
) -> FactorAlphaBetaResult:
    """Regress this sample's dated factor returns against its equal-asset universe.

    See compute_factor_alpha_beta for explicit compounded scales, provided
    returns, finite joint samples, ownership and undefined-fit differences.
    """
    from ml4t.diagnostic.signal.factor_regression import compute_factor_alpha_beta

    return compute_factor_alpha_beta(
        self.data,
        return_columns=self.metadata["return_columns"],
        annualization_factors=annualization_factors,
        returns=returns,
        demeaned=demeaned,
        group_adjust=group_adjust,
        equal_weight=equal_weight,
        factor_col=self.factor_col,
        date_col=self.date_col,
        asset_col=self.asset_col,
    )
```

            factor_cumulative_returns

```python
factor_cumulative_returns(
    *,
    return_column,
    demeaned=True,
    group_adjust=False,
    equal_weight=False,
    quantiles=None,
    groups=None,
    date_grid=None,
)
```

        Compound one selected supplied horizon after bucket/group selection.
Reuse the existing factor weights/returns and NaN-aware compounding.
See compute_factor_cumulative_returns for explicit observation-order
mathematical wealth, missingness and holdings/calendar limitations.

              Source code in src/ml4t/diagnostic/signal/panel.py
```python
352
353
354
355
356
357
358
359
360
361
362
363
364
365
366
367
368
369
370
371
372
373
374
375
376
377
378
379
380
381
382
383
384
385
```
```python
def factor_cumulative_returns(
    self,
    *,
    return_column: str,
    demeaned: bool = True,
    group_adjust: bool = False,
    equal_weight: bool = False,
    quantiles: Sequence[int] | None = None,
    groups: Sequence[str] | None = None,
    date_grid: pl.DataFrame | pd.DataFrame | None = None,
) -> pl.DataFrame:
    """Compound one selected supplied horizon after bucket/group selection.

    Reuse the existing factor weights/returns and NaN-aware compounding.
    See compute_factor_cumulative_returns for explicit observation-order
    mathematical wealth, missingness and holdings/calendar limitations.
    """
    from ml4t.diagnostic.signal.portfolio import compute_factor_cumulative_returns

    if return_column not in self.metadata["return_columns"]:
        raise ValueError("return_column must select this panel's supplied return columns")
    return compute_factor_cumulative_returns(
        self.data,
        return_column=return_column,
        demeaned=demeaned,
        group_adjust=group_adjust,
        equal_weight=equal_weight,
        quantiles=quantiles,
        groups=groups,
        date_grid=date_grid,
        factor_col=self.factor_col,
        date_col=self.date_col,
        asset_col=self.asset_col,
    )
```

            positions

```python
positions(
    *,
    return_column,
    expiries=None,
    expiry_col="requested_exit_time",
    demeaned=True,
    group_adjust=False,
    equal_weight=False,
    quantiles=None,
    groups=None,
)
```

        Construct mathematical holdings from explicit selected outcome endpoints.
Requested endpoints are not actual executions. Wide supplied returns
without endpoint keys require an explicit expiries table. Calendar and
FeedSpec declarations are retained, never used to invent holding times.

              Source code in src/ml4t/diagnostic/signal/panel.py
```python
387
388
389
390
391
392
393
394
395
396
397
398
399
400
401
402
403
404
405
406
407
408
409
410
411
412
413
414
415
416
417
418
419
420
421
422
423
424
425
426
427
428
429
430
431
432
433
434
435
436
437
438
439
440
441
442
443
```
```python
def positions(
    self,
    *,
    return_column: str,
    expiries: pl.DataFrame | pd.DataFrame | None = None,
    expiry_col: str = "requested_exit_time",
    demeaned: bool = True,
    group_adjust: bool = False,
    equal_weight: bool = False,
    quantiles: Sequence[int] | None = None,
    groups: Sequence[str] | None = None,
) -> SyntheticPositionsResult:
    """Construct mathematical holdings from explicit selected outcome endpoints.

    Requested endpoints are not actual executions. Wide supplied returns
    without endpoint keys require an explicit expiries table. Calendar and
    FeedSpec declarations are retained, never used to invent holding times.
    """
    from ml4t.diagnostic.signal.positions import compute_factor_positions

    if return_column not in self.metadata["return_columns"]:
        raise ValueError("return_column must select this panel's supplied return columns")
    if expiries is None:
        expiries = self.outcome_data
        if expiries is None or expiry_col not in expiries.columns:
            raise ValueError("positions require explicit expiries or outcome expiry keys")
        expiries = expiries.filter(
            pl.col(self.metadata["outcomes"]["horizon_col"]) == return_column
        )
    contract = self.metadata
    result = compute_factor_positions(
        self.data,
        expiries=expiries,
        expiry_col=expiry_col,
        demeaned=demeaned,
        group_adjust=group_adjust,
        equal_weight=equal_weight,
        quantiles=quantiles,
        groups=groups,
        factor_col=self.factor_col,
        date_col=self.date_col,
        asset_col=self.asset_col,
        feed_spec=contract["feed_spec"],
        **(
            {"calendar": contract["calendar_argument"]}
            if "calendar_argument" in contract
            else {}
        ),
    )

    metadata = result.metadata
    names = ["timestamp_col", "entity_col", "feed_spec", "calendar", "calendar_source"]
    if "calendar_argument" in contract:
        names.append("calendar_argument")
    metadata["input_contract"] = {key: contract[key] for key in names}
    metadata["return_column"] = return_column
    return replace(result, _metadata=json.dumps(metadata, allow_nan=False))
```

            to_portfolio_inputs

```python
to_portfolio_inputs(
    *,
    return_column,
    expiries=None,
    expiry_col="requested_exit_time",
    demeaned=True,
    group_adjust=False,
    equal_weight=False,
    quantiles=None,
    groups=None,
    benchmark_column="1D",
    capital=None,
    position_method="end_of_day",
    first_return="from_initial_wealth",
)
```

        Compose synthetic holdings and daily supplied-outcome portfolio inputs.
Defaults retain end-of-day active holdings and the first wealth change
from initial wealth1. Legacy interchange is explicit: position_method
legacy_event_sum and first_return zero. No account execution is inferred.

              Source code in src/ml4t/diagnostic/signal/panel.py
```python
445
446
447
448
449
450
451
452
453
454
455
456
457
458
459
460
461
462
463
464
465
466
467
468
469
470
471
472
473
474
475
476
477
478
479
480
481
482
483
484
485
486
487
```
```python
def to_portfolio_inputs(
    self,
    *,
    return_column: str,
    expiries: pl.DataFrame | pd.DataFrame | None = None,
    expiry_col: str = "requested_exit_time",
    demeaned: bool = True,
    group_adjust: bool = False,
    equal_weight: bool = False,
    quantiles: Sequence[int] | None = None,
    groups: Sequence[str] | None = None,
    benchmark_column: str | None = "1D",
    capital: float | None = None,
    position_method: Literal["end_of_day", "legacy_event_sum"] = "end_of_day",
    first_return: Literal["from_initial_wealth", "zero"] = "from_initial_wealth",
) -> SyntheticPortfolioInputs:
    """Compose synthetic holdings and daily supplied-outcome portfolio inputs.

    Defaults retain end-of-day active holdings and the first wealth change
    from initial wealth1. Legacy interchange is explicit: position_method
    legacy_event_sum and first_return zero. No account execution is inferred.
    """
    from ml4t.diagnostic.signal.portfolio_inputs import build_factor_portfolio_inputs

    positions = self.positions(
        return_column=return_column,
        expiries=expiries,
        expiry_col=expiry_col,
        demeaned=demeaned,
        group_adjust=group_adjust,
        equal_weight=equal_weight,
        quantiles=quantiles,
        groups=groups,
    )
    return build_factor_portfolio_inputs(
        self.data,
        positions=positions,
        return_column=return_column,
        benchmark_column=benchmark_column,
        capital=capital,
        position_method=position_method,
        first_return=first_return,
    )
```

            rank_autocorrelation

```python
rank_autocorrelation(
    *, lags=(1,), min_obs=2, date_grid=None
)
```

        Inspect full-date average ranks before pairing assets on the lag clock.
Reuse compute_rank_autocorrelation on the owned cleaned common sample.
Existing analyze() paired-sample scalar autocorrelation is unchanged.

              Source code in src/ml4t/diagnostic/signal/panel.py
```python
489
490
491
492
493
494
495
496
497
498
499
500
501
502
503
504
505
506
507
508
509
510
511
```
```python
def rank_autocorrelation(
    self,
    *,
    lags: Sequence[int] = (1,),
    min_obs: int = 2,
    date_grid: pl.DataFrame | pd.DataFrame | None = None,
) -> pl.DataFrame:
    """Inspect full-date average ranks before pairing assets on the lag clock.

    Reuse compute_rank_autocorrelation on the owned cleaned common sample.
    Existing analyze() paired-sample scalar autocorrelation is unchanged.
    """
    from ml4t.diagnostic.signal.turnover import compute_rank_autocorrelation

    return compute_rank_autocorrelation(
        self.data,
        lags=lags,
        min_obs=min_obs,
        date_grid=date_grid,
        factor_col=self.factor_col,
        date_col=self.date_col,
        asset_col=self.asset_col,
    )
```

            quantile_turnover

```python
quantile_turnover(
    *, lags=(1,), quantiles=None, date_grid=None
)
```

        Inspect dated entrants/current-membership turnover on an explicit row clock.
Reuse compute_quantile_turnover and preserve the owned common sample.
Existing analyze() scalar larger-membership turnover is unchanged.

              Source code in src/ml4t/diagnostic/signal/panel.py
```python
513
514
515
516
517
518
519
520
521
522
523
524
525
526
527
528
529
530
531
532
533
534
```
```python
def quantile_turnover(
    self,
    *,
    lags: Sequence[int] = (1,),
    quantiles: Sequence[int] | None = None,
    date_grid: pl.DataFrame | pd.DataFrame | None = None,
) -> pl.DataFrame:
    """Inspect dated entrants/current-membership turnover on an explicit row clock.

    Reuse compute_quantile_turnover and preserve the owned common sample.
    Existing analyze() scalar larger-membership turnover is unchanged.
    """
    from ml4t.diagnostic.signal.turnover import compute_quantile_turnover

    return compute_quantile_turnover(
        self.data,
        lags=lags,
        quantiles=quantiles,
        date_grid=date_grid,
        date_col=self.date_col,
        asset_col=self.asset_col,
    )
```

            quantile_statistics

```python
quantile_statistics(
    *,
    by_date=False,
    by_group=False,
    demeaned=True,
    group_adjust=False,
)
```

        Inspect date/bucket sample statistics or equal-date aggregates.
See compute_quantile_statistics for explicit asset/date counts, sample
standard errors and group adjustment. The pooled analyze() defaults
and its spread inference remain unchanged.

              Source code in src/ml4t/diagnostic/signal/panel.py
```python
536
537
538
539
540
541
542
543
544
545
546
547
548
549
550
551
552
553
554
555
556
557
558
559
560
561
562
```
```python
def quantile_statistics(
    self,
    *,
    by_date: bool = False,
    by_group: bool = False,
    demeaned: bool = True,
    group_adjust: bool = False,
) -> pl.DataFrame:
    """Inspect date/bucket sample statistics or equal-date aggregates.

    See compute_quantile_statistics for explicit asset/date counts, sample
    standard errors and group adjustment. The pooled analyze() defaults
    and its spread inference remain unchanged.
    """
    from ml4t.diagnostic.signal.quantile import compute_quantile_statistics

    return compute_quantile_statistics(
        self.data,
        return_columns=self.metadata["return_columns"],
        by_date=by_date,
        by_group=by_group,
        demeaned=demeaned,
        group_adjust=group_adjust,
        factor_col=self.factor_col,
        date_col=self.date_col,
        asset_col=self.asset_col,
    )
```

            quantile_spread

```python
quantile_spread(
    *,
    upper_quantile,
    lower_quantile,
    by_date=False,
    by_group=False,
    demeaned=True,
    group_adjust=False,
    include_standard_error=True,
)
```

        Inspect arbitrary bucket mean differences and independent propagated errors.
Reuse quantile_statistics samples and compute_quantile_spread. Raw
differences represent +1 upper / -1 lower exposure, not unit-gross
portfolio returns or the existing pooled analyze() Student test.

              Source code in src/ml4t/diagnostic/signal/panel.py
```python
564
565
566
567
568
569
570
571
572
573
574
575
576
577
578
579
580
581
582
583
584
585
586
587
588
589
590
591
592
593
```
```python
def quantile_spread(
    self,
    *,
    upper_quantile: int,
    lower_quantile: int,
    by_date: bool = False,
    by_group: bool = False,
    demeaned: bool = True,
    group_adjust: bool = False,
    include_standard_error: bool = True,
) -> pl.DataFrame:
    """Inspect arbitrary bucket mean differences and independent propagated errors.

    Reuse quantile_statistics samples and compute_quantile_spread. Raw
    differences represent +1 upper / -1 lower exposure, not unit-gross
    portfolio returns or the existing pooled analyze() Student test.
    """
    from ml4t.diagnostic.signal.quantile import compute_quantile_spread

    return compute_quantile_spread(
        self.quantile_statistics(
            by_date=by_date,
            by_group=by_group,
            demeaned=demeaned,
            group_adjust=group_adjust,
        ),
        upper_quantile=upper_quantile,
        lower_quantile=lower_quantile,
        include_standard_error=include_standard_error,
    )
```

            demean_returns

```python
demean_returns(*, by_group=False)
```

        Inspect date- or date/group-demeaned outcomes without changing this panel.
Rows, keys, factors and buckets are retained. This uses the same paired
outcome adjustment as group-adjusted IC, not portfolio-weight construction.

              Source code in src/ml4t/diagnostic/signal/panel.py
```python
595
596
597
598
599
600
601
602
603
604
605
606
607
608
609
610
```
```python
def demean_returns(self, *, by_group: bool = False) -> pl.DataFrame:
    """Inspect date- or date/group-demeaned outcomes without changing this panel.

    Rows, keys, factors and buckets are retained. This uses the same paired
    outcome adjustment as group-adjusted IC, not portfolio-weight construction.
    """
    from ml4t.diagnostic.signal.returns import demean_signal_returns

    return demean_signal_returns(
        self.data,
        return_columns=self.metadata["return_columns"],
        by_group=by_group,
        factor_col=self.factor_col,
        date_col=self.date_col,
        asset_col=self.asset_col,
    )
```

            SignalResult

      dataclass

```python
SignalResult(
    ic,
    ic_std,
    ic_t_stat,
    ic_p_value,
    ic_ir=dict(),
    ic_positive_pct=dict(),
    ic_series=dict(),
    quantile_returns=dict(),
    spread=dict(),
    spread_t_stat=dict(),
    spread_p_value=dict(),
    monotonicity=dict(),
    ic_dates=dict(),
    quantile_returns_std=dict(),
    count_by_quantile=dict(),
    spread_std=dict(),
    turnover=None,
    autocorrelation=None,
    half_life=None,
    n_assets=0,
    n_dates=0,
    date_range=("", ""),
    periods=(),
    quantiles=5,
    horizon_labels=(),
    quantile_ids=(),
    preparation_metadata=dict(),
    _prepared_data=None,
    _dated_turnover=None,
    _dated_autocorrelation=None,
    _quantile_observations=None,
    _outcome_data=None,
)
```

        Immutable result from signal analysis.
All metrics are keyed by period (e.g., "1D", "5D", "21D").
Attributes
ic : dict[str, float]
    Mean IC by period.
ic_std : dict[str, float]
    IC standard deviation by period.
ic_t_stat : dict[str, float]
    T-statistic for IC != 0.
ic_p_value : dict[str, float]
    P-value for IC significance.
ic_ir : dict[str, float]
    Information Ratio (IC mean / IC std) by period.
ic_positive_pct : dict[str, float]
    Percentage of periods with positive IC.
ic_series : dict[str, list[float]]
    IC time series by period.
quantile_returns : dict[str, dict[int, float]]
    Mean returns by period and quantile.
spread : dict[str, float]
    Top minus bottom quantile spread.
spread_t_stat : dict[str, float]
    T-statistic for spread.
spread_p_value : dict[str, float]
    P-value for spread significance.
monotonicity : dict[str, float]
    Rank correlation of quantile returns (how monotonic).
turnover : dict[str, float] | None
    Mean turnover rate at each period's lag in observed factor dates.
autocorrelation : list[float] | None
    Factor autocorrelation at lags 1, 2, ...
half_life : float | None
    Estimated signal half-life in periods.
n_assets : int
    Number of unique assets.
n_dates : int
    Number of unique dates.
date_range : tuple[str, str]
    (first_date, last_date).
periods : tuple[int, ...]
    Forward return periods analyzed.
quantiles : int
    Number of quantiles used.

            period_keys

      property

```python
period_keys
```

        Exact analysis labels, with compatibility for older integer-day results.

            prepared_data

      property

```python
prepared_data
```

        Return an independent prepared snapshot, when this result owns one.

            outcome_data

      property

```python
outcome_data
```

        Return the owned supplied long outcomes and exact endpoint durations.

            dated_turnover

      property

```python
dated_turnover
```

        Return owned entrants/current observations, not native scalar means.

            dated_autocorrelation

      property

```python
dated_autocorrelation
```

        Return owned full-date-rank Pearson observations and actual counts.

            quantile_observations

      property

```python
quantile_observations
```

        Return actual dated bucket means/counts, not asset samples or simulations.

            to_turnover_result

```python
to_turnover_result()
```

        Convert actual dated observations without synthesizing data from means.
Native scalar summaries retain their separate definitions. Older results
without dated observations and analyses with persistence disabled return
None; neither missing dates/buckets nor reference ranks can be recovered
from their scalar summaries.

              Source code in src/ml4t/diagnostic/signal/result.py
```python
182
183
184
185
186
187
188
189
190
191
192
193
194
195
```
```python
def to_turnover_result(self) -> TurnoverAnalysisResult | None:
    """Convert actual dated observations without synthesizing data from means.

    Native scalar summaries retain their separate definitions. Older results
    without dated observations and analyses with persistence disabled return
    None; neither missing dates/buckets nor reference ranks can be recovered
    from their scalar summaries.
    """
    turnover, rank = self.dated_turnover, self.dated_autocorrelation
    if turnover is None or rank is None:
        return None
    from ml4t.diagnostic.results.signal_results.turnover import TurnoverAnalysisResult

    return TurnoverAnalysisResult.from_observations(turnover, rank)
```

            summary

```python
summary()
```

        Human-readable summary of results.

              Source code in src/ml4t/diagnostic/signal/result.py
```python
197
198
199
200
201
202
203
204
205
206
207
208
209
210
211
212
213
214
215
216
217
218
219
220
221
222
223
224
225
226
227
228
229
230
231
232
233
234
235
236
237
238
239
240
241
242
243
244
245
246
247
248
249
250
251
```
```python
def summary(self) -> str:
    """Human-readable summary of results."""
    lines = [
        f"Signal Analysis: {self.n_assets} assets, {self.n_dates} dates",
        f"Date range: {self.date_range[0]} to {self.date_range[1]}",
        f"Periods: {self.periods}, Quantiles: {self.quantiles}"
        if self.periods
        else f"Horizons: {self.period_keys}, Quantiles: {self.quantiles}",
        "",
        "IC Summary:",
    ]

    for period in self.period_keys:
        ic_val = self.ic.get(period, float("nan"))
        t = self.ic_t_stat.get(period, float("nan"))
        p = self.ic_p_value.get(period, float("nan"))
        ir = self.ic_ir.get(period, float("nan"))
        pos_pct = self.ic_positive_pct.get(period, float("nan"))
        sig = "*" if p < 0.05 else ""
        ic_display = format_finite(ic_val, "+.4f")
        t_display = format_finite(t, ".2f")
        p_display = format_finite(p, ".3f")
        ir_display = format_finite(ir, ".2f")
        pos_display = format_finite(pos_pct / 100, ".0%")
        lines.append(
            f"  {period}: IC={ic_display} (t={t_display}, p={p_display}){sig}, "
            f"IR={ir_display}, +%={pos_display}"
        )

    lines.append("\nSpread (Top - Bottom):")
    for period in self.period_keys:
        spread = self.spread.get(period, float("nan"))
        t = self.spread_t_stat.get(period, float("nan"))
        p = self.spread_p_value.get(period, float("nan"))
        sig = "*" if p < 0.05 else ""
        spread_display = format_finite(spread, "+.4f")
        t_display = format_finite(t, ".2f")
        p_display = format_finite(p, ".3f")
        lines.append(f"  {period}: {spread_display} (t={t_display}, p={p_display}){sig}")

    lines.append("\nMonotonicity:")
    for period in self.period_keys:
        mono = self.monotonicity.get(period, float("nan"))
        lines.append(f"  {period}: {format_finite(mono, '+.3f')}")

    if self.turnover:
        lines.append("\nTurnover:")
        for period in self.turnover:
            t = self.turnover.get(period, float("nan"))
            lines.append(f"  {period}: {format_finite(t, '.1%')}")

    if self.half_life is not None:
        lines.append(f"\nHalf-life: {format_finite(self.half_life, '.1f')} periods")

    return "\n".join(lines)
```

            to_ic_result

```python
to_ic_result(period=None)
```

        Convert to SignalICResult for visualization functions.
Parameters
period : int | str | None
    Specific period (e.g. 21 or "21D"). If None, includes all periods
    aligned to their common date intersection.
Returns
SignalICResult
    Pydantic model compatible with plot_ic_ts, plot_ic_histogram, etc.
    Its statistics describe the retained common-date observations, not
    the original per-horizon samples. Select one period to retain that
    horizon's complete finite IC sample. Empty intersections have
    unavailable summaries; singletons retain only defined point values.
Raises
ValueError
    If ic_dates is empty (result created without date capture).
Examples

result = analyze_signal(factor_df, prices_df)
plot_ic_ts(result.to_ic_result())
plot_ic_ts(result.to_ic_result(period=21))

              Source code in src/ml4t/diagnostic/signal/result.py
```python
257
258
259
260
261
262
263
264
265
266
267
268
269
270
271
272
273
274
275
276
277
278
279
280
281
282
283
284
285
286
287
288
289
290
291
292
293
294
295
296
297
298
299
300
301
302
303
304
305
306
307
308
309
310
311
312
313
314
315
316
317
318
319
320
321
322
323
324
325
326
327
328
329
330
331
332
333
334
335
336
337
```
```python
def to_ic_result(self, period: int | str | None = None) -> SignalICResult:
    """Convert to SignalICResult for visualization functions.

    Parameters
    ----------
    period : int | str | None
        Specific period (e.g. 21 or "21D"). If None, includes all periods
        aligned to their common date intersection.

    Returns
    -------
    SignalICResult
        Pydantic model compatible with plot_ic_ts, plot_ic_histogram, etc.
        Its statistics describe the retained common-date observations, not
        the original per-horizon samples. Select one period to retain that
        horizon's complete finite IC sample. Empty intersections have
        unavailable summaries; singletons retain only defined point values.

    Raises
    ------
    ValueError
        If ic_dates is empty (result created without date capture).

    Examples
    --------
    >>> result = analyze_signal(factor_df, prices_df)
    >>> plot_ic_ts(result.to_ic_result())
    >>> plot_ic_ts(result.to_ic_result(period=21))
    """
    from ml4t.diagnostic.results.signal_results.ic import SignalICResult
    from ml4t.diagnostic.signal.signal_ic import compute_ic_summary

    if not self.ic_dates:
        raise ValueError("ic_dates not available. Re-run analyze_signal() to capture dates.")

    period_keys: list[str]
    if period is not None:
        key = f"{period}D" if isinstance(period, int) else str(period)
        if key not in self.ic and key.isdecimal():
            key = f"{key}D"
        if key not in self.ic:
            raise ValueError(f"Period '{key}' not found. Available: {list(self.ic.keys())}")
        period_keys = [key]
    else:
        period_keys = list(self.period_keys)

    # Find common date intersection across requested periods
    date_sets = [set(self.ic_dates[k]) for k in period_keys if k in self.ic_dates]
    if not date_sets:
        common_dates: list[str] = []
    else:
        common = date_sets[0]
        for ds in date_sets[1:]:
            common = common & ds
        common_dates = sorted(common)

    # Build ic_by_date aligned to common dates
    ic_by_date: dict[str, list[float]] = {}
    for key in period_keys:
        if key not in self.ic_dates or key not in self.ic_series:
            ic_by_date[key] = []
            continue
        date_to_ic = dict(zip(self.ic_dates[key], self.ic_series[key], strict=False))
        ic_by_date[key] = [date_to_ic[d] for d in common_dates if d in date_to_ic]

    summaries = {key: compute_ic_summary(values) for key, values in ic_by_date.items()}
    return SignalICResult(
        ic_by_date=ic_by_date,
        dates=common_dates,
        ic_mean={key: summary["mean"] for key, summary in summaries.items()},
        ic_std={key: summary["std"] for key, summary in summaries.items()},
        ic_t_stat={key: summary["t_stat"] for key, summary in summaries.items()},
        ic_p_value={key: summary["p_value"] for key, summary in summaries.items()},
        ic_positive_pct={
            key: summary["pct_positive"] * 100 for key, summary in summaries.items()
        },
        ic_ir={
            key: summary["mean"] / summary["std"] if summary["std"] > 0 else float("nan")
            for key, summary in summaries.items()
        },
    )
```

            to_quantile_result

```python
to_quantile_result()
```

        Convert to QuantileAnalysisResult for visualization functions.
Returns
QuantileAnalysisResult
    Pydantic model compatible with plot_quantile_returns_bar, etc.
Examples

result = analyze_signal(factor_df, prices_df)
plot_quantile_returns_bar(result.to_quantile_result())

              Source code in src/ml4t/diagnostic/signal/result.py
```python
339
340
341
342
343
344
345
346
347
348
349
350
351
352
353
354
355
356
357
358
359
360
361
362
363
364
365
366
367
368
369
370
371
372
373
374
375
376
377
378
379
380
381
382
383
384
385
386
387
388
389
390
391
392
393
394
395
396
397
398
399
400
401
402
403
404
405
406
407
408
409
410
411
412
413
414
415
416
417
418
419
420
421
422
423
424
425
426
427
428
429
430
431
```
```python
def to_quantile_result(self) -> QuantileAnalysisResult:
    """Convert to QuantileAnalysisResult for visualization functions.

    Returns
    -------
    QuantileAnalysisResult
        Pydantic model compatible with plot_quantile_returns_bar, etc.

    Examples
    --------
    >>> result = analyze_signal(factor_df, prices_df)
    >>> plot_quantile_returns_bar(result.to_quantile_result())
    """
    from ml4t.diagnostic.results.signal_results.quantile import QuantileAnalysisResult

    period_keys = self.period_keys
    bucket_ids = self.quantile_ids or tuple(range(1, self.quantiles + 1))
    quantile_labels = [f"Q{i}" for i in bucket_ids]

    # Convert int quantile keys to string labels: {1: val} -> {"Q1": val}
    def _relabel(d: dict[int, float]) -> dict[str, float]:
        return {f"Q{k}": v for k, v in sorted(d.items())}

    mean_returns = {pk: _relabel(self.quantile_returns[pk]) for pk in period_keys}

    # std_returns: use captured data or mark unavailable values as NaN
    std_returns: dict[str, dict[str, float]] = {}
    for pk in period_keys:
        if pk in self.quantile_returns_std:
            std_returns[pk] = _relabel(self.quantile_returns_std[pk])
        else:
            std_returns[pk] = dict.fromkeys(quantile_labels, float("nan"))

    # count_by_quantile with string labels
    count_by_q: dict[str, int]
    count_by_q = {f"Q{k}": self.count_by_quantile.get(k, 0) for k in bucket_ids}

    # Spread metrics
    spread_mean = {pk: self.spread.get(pk, 0.0) for pk in period_keys}
    spread_std_d = {pk: self.spread_std.get(pk, 0.0) for pk in period_keys}
    spread_t = {pk: self.spread_t_stat.get(pk, 0.0) for pk in period_keys}
    spread_p = {pk: self.spread_p_value.get(pk, 1.0) for pk in period_keys}

    # Confidence intervals: spread ± 1.96 * spread_std
    z = 1.96
    spread_ci_lower: dict[str, float] = {}
    spread_ci_upper: dict[str, float] = {}
    for pk in period_keys:
        s = spread_mean[pk]
        se = spread_std_d[pk]
        if math.isfinite(se):
            spread_ci_lower[pk] = s - z * se
            spread_ci_upper[pk] = s + z * se
        else:
            spread_ci_lower[pk] = float("nan")
            spread_ci_upper[pk] = float("nan")

    # Monotonicity derivation
    is_monotonic: dict[str, bool] = {}
    monotonicity_direction: dict[str, str] = {}
    rank_correlation: dict[str, float] = {}
    for pk in period_keys:
        rho = self.monotonicity.get(pk, 0.0)
        rank_correlation[pk] = rho
        is_monotonic[pk] = abs(rho) > 0.8
        if rho > 0.8:
            monotonicity_direction[pk] = "increasing"
        elif rho < -0.8:
            monotonicity_direction[pk] = "decreasing"
        else:
            monotonicity_direction[pk] = "none"

    return QuantileAnalysisResult(
        n_quantiles=self.quantiles,
        quantile_labels=quantile_labels,
        quantile_ids=list(bucket_ids),
        periods=list(period_keys),
        mean_returns=mean_returns,
        std_returns=std_returns,
        count_by_quantile=count_by_q,
        spread_mean=spread_mean,
        spread_std=spread_std_d,
        spread_t_stat=spread_t,
        spread_p_value=spread_p,
        spread_ci_lower=spread_ci_lower,
        spread_ci_upper=spread_ci_upper,
        is_monotonic=is_monotonic,
        monotonicity_direction=monotonicity_direction,
        rank_correlation=rank_correlation,
        observations_ipc_base64=base64.b64encode(self._quantile_observations).decode("ascii")
        if self._quantile_observations is not None
        else None,
    )
```

            to_tear_sheet

```python
to_tear_sheet(signal_name='signal')
```

        Convert available analysis components for dashboard display.
Bundle IC, quantile summaries and actual dated persistence when retained.
This does not establish cumulative paths or complete legacy tear sheets.
Parameters
signal_name : str
    Name for the signal (used in dashboard title).
Returns
SignalTearSheet
    Pydantic model with available IC, quantile and persistence components.
Examples

result = analyze_signal(factor_df, prices_df)
tear_sheet = result.to_tear_sheet("momentum_21d")
tear_sheet.show()

              Source code in src/ml4t/diagnostic/signal/result.py
```python
433
434
435
436
437
438
439
440
441
442
443
444
445
446
447
448
449
450
451
452
453
454
455
456
457
458
459
460
461
462
463
464
465
466
467
468
```
```python
def to_tear_sheet(self, signal_name: str = "signal") -> SignalTearSheet:
    """Convert available analysis components for dashboard display.

    Bundle IC, quantile summaries and actual dated persistence when retained.
    This does not establish cumulative paths or complete legacy tear sheets.

    Parameters
    ----------
    signal_name : str
        Name for the signal (used in dashboard title).

    Returns
    -------
    SignalTearSheet
        Pydantic model with available IC, quantile and persistence components.

    Examples
    --------
    >>> result = analyze_signal(factor_df, prices_df)
    >>> tear_sheet = result.to_tear_sheet("momentum_21d")
    >>> tear_sheet.show()
    """
    from ml4t.diagnostic.results.signal_results.tearsheet import SignalTearSheet

    ic_result = self.to_ic_result() if self.ic_dates else None
    quantile_result = self.to_quantile_result()

    return SignalTearSheet(
        signal_name=signal_name,
        n_assets=self.n_assets,
        n_dates=self.n_dates,
        date_range=self.date_range,
        ic_analysis=ic_result,
        quantile_analysis=quantile_result,
        turnover_analysis=self.to_turnover_result(),
    )
```

            to_dict

```python
to_dict()
```

        Export to dictionary.

              Source code in src/ml4t/diagnostic/signal/result.py
```python
474
475
476
477
478
479
480
481
482
483
484
485
486
```
```python
def to_dict(self) -> dict[str, Any]:
    """Export to dictionary."""
    data = asdict(self)
    for private, public in _OWNED_FRAMES:
        payload = data.pop(private)
        if payload is not None:
            data[public] = {
                "format": "arrow-ipc-base64",
                "data": base64.b64encode(payload).decode("ascii"),
            }
    if not data["preparation_metadata"]:
        data.pop("preparation_metadata")
    return data
```

            to_json

```python
to_json(path=None, indent=2)
```

        Export to JSON string or file.
Parameters
path : str | None
    If provided, write to file. Otherwise return string.
indent : int
    JSON indentation level.
Returns
str
    JSON string.

              Source code in src/ml4t/diagnostic/signal/result.py
```python
488
489
490
491
492
493
494
495
496
497
498
499
500
501
502
503
504
505
506
507
508
509
510
511
512
513
514
515
516
517
518
519
520
521
522
523
524
525
526
```
```python
def to_json(self, path: str | None = None, indent: int = 2) -> str:
    """Export to JSON string or file.

    Parameters
    ----------
    path : str | None
        If provided, write to file. Otherwise return string.
    indent : int
        JSON indentation level.

    Returns
    -------
    str
        JSON string.
    """
    data = self.to_dict()

    def convert(obj: Any) -> Any:
        if isinstance(obj, float) and (obj != obj):  # NaN check
            return None
        if isinstance(obj, tuple):
            return list(obj)
        return obj

    def serialize(d: Any) -> Any:
        if isinstance(d, dict):
            return {str(k): serialize(v) for k, v in d.items()}
        if isinstance(d, list):
            return [serialize(v) for v in d]
        return convert(d)

    serialized = serialize(data)
    json_str = json.dumps(serialized, indent=indent)

    if path:
        with open(path, "w", encoding="utf-8") as f:
            f.write(json_str)

    return json_str
```

            from_json

      classmethod

```python
from_json(path)
```

        Load from JSON file.
Parameters
path : str
    Path to JSON file.
Returns
SignalResult
    Loaded result.

              Source code in src/ml4t/diagnostic/signal/result.py
```python
528
529
530
531
532
533
534
535
536
537
538
539
540
541
542
543
544
545
546
547
548
549
550
551
552
553
554
555
556
557
558
559
560
561
562
563
564
565
566
567
568
569
570
571
572
573
574
575
576
577
578
579
580
581
582
583
584
585
586
587
588
589
590
591
592
593
594
595
596
597
598
599
600
601
602
603
604
605
606
607
608
609
610
611
612
613
614
615
616
```
```python
@classmethod
def from_json(cls, path: str) -> SignalResult:
    """Load from JSON file.

    Parameters
    ----------
    path : str
        Path to JSON file.

    Returns
    -------
    SignalResult
        Loaded result.
    """
    with open(path, encoding="utf-8") as f:
        data = json.load(f)

    for private, public in _OWNED_FRAMES:
        if private in data:
            raise ValueError(f"private {public} data is not a supported JSON field")
        encoded = data.pop(public, None)
        if encoded is not None:
            if not isinstance(encoded, dict) or encoded.get("format") != "arrow-ipc-base64":
                raise ValueError(f"unsupported {public} format")
            import polars as pl

            try:
                payload = base64.b64decode(encoded["data"], validate=True)
                pl.read_ipc(BytesIO(payload))
            except (KeyError, ValueError, TypeError, OSError, pl.exceptions.PolarsError) as exc:
                raise ValueError(f"invalid {public} payload") from exc
            data[private] = payload
    if (data.get("_dated_turnover") is None) != (data.get("_dated_autocorrelation") is None):
        raise ValueError(
            "dated persistence requires both turnover and autocorrelation observations"
        )

    # Convert lists back to tuples for immutable fields
    if "date_range" in data:
        data["date_range"] = tuple(data["date_range"])
    if "periods" in data:
        data["periods"] = tuple(data["periods"])
    for name in ("horizon_labels", "quantile_ids"):
        if name in data:
            data[name] = tuple(data[name])

    def restore_numeric(value: Any) -> Any:
        if isinstance(value, dict):
            return {key: restore_numeric(item) for key, item in value.items()}
        if isinstance(value, list):
            return [restore_numeric(item) for item in value]
        return float("nan") if value is None else value

    for name in (
        "ic",
        "ic_std",
        "ic_t_stat",
        "ic_p_value",
        "ic_ir",
        "ic_positive_pct",
        "ic_series",
        "quantile_returns",
        "quantile_returns_std",
        "spread",
        "spread_t_stat",
        "spread_p_value",
        "spread_std",
        "monotonicity",
        "turnover",
        "autocorrelation",
    ):
        if name in data and data[name] is not None:
            data[name] = restore_numeric(data[name])

    # Convert quantile keys back to int
    if "quantile_returns" in data:
        data["quantile_returns"] = {
            period: {int(k): v for k, v in qr.items()}
            for period, qr in data["quantile_returns"].items()
        }
    if "quantile_returns_std" in data:
        data["quantile_returns_std"] = {
            period: {int(k): v for k, v in qr.items()}
            for period, qr in data["quantile_returns_std"].items()
        }
    if "count_by_quantile" in data:
        data["count_by_quantile"] = {int(k): v for k, v in data["count_by_quantile"].items()}

    return cls(**data)
```

            FactorAlphaBetaResult

      dataclass

```python
FactorAlphaBetaResult(
    _statistics, _observations, _metadata
)
```

        Owned regression statistics and dated samples, including undefined values.
statistics contains one row per supplied return selector. observations
retains the actual portfolio date grid, both returns, finite asset counts,
joint-sample mask, fitted values and residuals. Frames and metadata are fresh
copies. JSON uses Arrow IPC snapshots to preserve timestamp units/timezones
and nulls without nonstandard NaN/Infinity literals.

            statistics

      property

```python
statistics
```

        Return independent per-horizon regression statistics.

            observations

      property

```python
observations
```

        Return independent typed dates, samples and regression diagnostics.

            metadata

      property

```python
metadata
```

        Return independent workflow definitions and applied weight options.

            to_json

```python
to_json()
```

        Serialize owned results as strict JSON with typed Arrow tables.

              Source code in src/ml4t/diagnostic/signal/factor_regression.py
```python
56
57
58
59
60
61
62
63
64
65
66
```
```python
def to_json(self) -> str:
    """Serialize owned results as strict JSON with typed Arrow tables."""
    return json.dumps(
        {
            "format_version": 1,
            "statistics_ipc_base64": base64.b64encode(self._statistics).decode("ascii"),
            "observations_ipc_base64": base64.b64encode(self._observations).decode("ascii"),
            "metadata": self.metadata,
        },
        allow_nan=False,
    )
```

            from_json

      classmethod

```python
from_json(value)
```

        Restore this versioned result, rejecting unsupported formats.

              Source code in src/ml4t/diagnostic/signal/factor_regression.py
```python
68
69
70
71
72
73
74
75
76
77
78
```
```python
@classmethod
def from_json(cls, value: str) -> FactorAlphaBetaResult:
    """Restore this versioned result, rejecting unsupported formats."""
    parsed = json.loads(value)
    if parsed.get("format_version") != 1:
        raise ValueError("unsupported factor alpha/beta result format_version")
    statistics = base64.b64decode(parsed["statistics_ipc_base64"], validate=True)
    observations = base64.b64decode(parsed["observations_ipc_base64"], validate=True)
    pl.read_ipc(BytesIO(statistics))
    pl.read_ipc(BytesIO(observations))
    return cls(statistics, observations, json.dumps(parsed["metadata"], allow_nan=False))
```

            analyze_signal

```python
analyze_signal(
    factor,
    prices,
    *,
    periods=(1, 5, 21),
    quantiles=5,
    filter_zscore=3.0,
    quantile_method="quantile",
    ic_method="spearman",
    compute_turnover_flag=True,
    autocorrelation_lags=10,
    min_assets=10,
    factor_col="factor",
    date_col="date",
    asset_col="asset",
    price_col="price",
)
```

        Analyze a factor signal.
This is the main entry point for signal analysis. Computes IC, quantile
returns, spread, monotonicity, and optionally turnover/autocorrelation.
Parameters
factor : DataFrame
    Factor data with columns: date, asset, factor.
    Higher factor values should predict higher returns.
prices : DataFrame
    Price data with columns: date, asset, price.
periods : tuple[int, ...]
    Forward return periods in trading days (default: 1, 5, 21 days).
quantiles : int
    Number of quantiles for grouping assets (default: 5 quintiles).
filter_zscore : float | None
    Z-score threshold for outlier filtering. None disables.
quantile_method : str
    "qcut" uses interpolated equal-frequency edges on finite factors.
    "quantile" (default) and "uniform" retain their distinct legacy methods.
ic_method : str
    "spearman" (rank correlation) or "pearson" (linear correlation).
compute_turnover_flag : bool
    Whether to compute turnover and autocorrelation metrics.
autocorrelation_lags : int
    Number of lags for autocorrelation analysis.
min_assets : int
    Minimum assets per date for IC computation.
factor_col, date_col, asset_col, price_col : str
    Column names.
Returns
SignalResult
    Analysis results with IC, quantile returns, spread, monotonicity,
    and optionally turnover metrics.
Examples
Basic usage:

result = analyze_signal(factor_df, prices_df)
print(result.summary())
result.to_json("results.json")

With custom parameters:

result = analyze_signal(
...     factor_df, prices_df,
...     periods=(1, 5, 21, 63),
...     quantiles=10,
...     ic_method="pearson",
... )

              Source code in src/ml4t/diagnostic/signal/core.py
```python
111
112
113
114
115
116
117
118
119
120
121
122
123
124
125
126
127
128
129
130
131
132
133
134
135
136
137
138
139
140
141
142
143
144
145
146
147
148
149
150
151
152
153
154
155
156
157
158
159
160
161
162
163
164
165
166
167
168
169
170
171
172
173
174
175
176
177
178
179
180
181
182
183
184
185
186
187
188
189
190
191
192
193
194
195
196
197
198
199
200
201
202
203
204
205
206
207
208
209
210
211
212
213
214
215
216
217
218
```
```python
def analyze_signal(
    factor: pl.DataFrame | pd.DataFrame,
    prices: pl.DataFrame | pd.DataFrame,
    *,
    periods: tuple[int, ...] = (1, 5, 21),
    quantiles: int = 5,
    filter_zscore: float | None = 3.0,
    quantile_method: str = "quantile",
    ic_method: str = "spearman",
    compute_turnover_flag: bool = True,
    autocorrelation_lags: int = 10,
    min_assets: int = 10,
    factor_col: str = "factor",
    date_col: str = "date",
    asset_col: str = "asset",
    price_col: str = "price",
) -> SignalResult:
    """Analyze a factor signal.

    This is the main entry point for signal analysis. Computes IC, quantile
    returns, spread, monotonicity, and optionally turnover/autocorrelation.

    Parameters
    ----------
    factor : DataFrame
        Factor data with columns: date, asset, factor.
        Higher factor values should predict higher returns.
    prices : DataFrame
        Price data with columns: date, asset, price.
    periods : tuple[int, ...]
        Forward return periods in trading days (default: 1, 5, 21 days).
    quantiles : int
        Number of quantiles for grouping assets (default: 5 quintiles).
    filter_zscore : float | None
        Z-score threshold for outlier filtering. None disables.
    quantile_method : str
        "qcut" uses interpolated equal-frequency edges on finite factors.
        "quantile" (default) and "uniform" retain their distinct legacy methods.
    ic_method : str
        "spearman" (rank correlation) or "pearson" (linear correlation).
    compute_turnover_flag : bool
        Whether to compute turnover and autocorrelation metrics.
    autocorrelation_lags : int
        Number of lags for autocorrelation analysis.
    min_assets : int
        Minimum assets per date for IC computation.
    factor_col, date_col, asset_col, price_col : str
        Column names.

    Returns
    -------
    SignalResult
        Analysis results with IC, quantile returns, spread, monotonicity,
        and optionally turnover metrics.

    Examples
    --------
    Basic usage:

    >>> result = analyze_signal(factor_df, prices_df)
    >>> print(result.summary())
    >>> result.to_json("results.json")

    With custom parameters:

    >>> result = analyze_signal(
    ...     factor_df, prices_df,
    ...     periods=(1, 5, 21, 63),
    ...     quantiles=10,
    ...     ic_method="pearson",
    ... )
    """
    # Prepare data
    data = prepare_data(
        factor,
        prices,
        periods,
        quantiles,
        filter_zscore,
        quantile_method,
        factor_col,
        date_col,
        asset_col,
        price_col,
    )
    result = _analyze_data(
        data,
        periods,
        quantiles,
        ic_method,
        compute_turnover_flag,
        autocorrelation_lags,
        min_assets,
        factor_col,
        date_col,
        asset_col,
    )
    if quantile_method == QuantileMethod.QCUT:
        result = replace(
            result,
            preparation_metadata={
                "bucket_method": "pandas.qcut",
                "pandas_version": version("pandas"),
                "numpy_version": version("numpy"),
                "sample_policy": "existing price path; no complete-case cleaner or loss audit",
            },
        )
    return result
```

            analyze_prepared_signal

```python
analyze_prepared_signal(
    data,
    *,
    periods=None,
    return_columns=None,
    quantiles=None,
    ic_method="spearman",
    compute_turnover_flag=False,
    autocorrelation_lags=10,
    min_assets=10,
    factor_col="factor",
    date_col=None,
    asset_col=None,
    timestamp_col=None,
    entity_col=None,
    feed_spec=None,
    calendar=UNSET_CALENDAR,
)
```

        Analyze an owned prepared sample without prices or reassigned buckets.
Use either integer periods (default1,5,21) or exact return_columns
selectors, never both. The former accepts {period}D_fwd_return or legacy
{period}D aliases and defaults to five buckets. The latter preserves
arbitrary column names and, without quantiles, the actual positive integer
bucket IDs, including sparse labels. Neither route reassigns buckets.
Pandas MultiIndex tables and factor_quantile are supported. Conflicting
representations, duplicate keys, missing/nonfinite values and invalid buckets
raise before calculations; this route does not clean data.
Canonical timestamp_col/entity_col arguments override FeedSpec mappings;
date_col/asset_col remain aliases and conflicting explicit names raise.
Calendar resolution is explicit argument > declared feed metadata > NYSE;
explicit None disables calendars. The owned audit preserves declaration
presence, but supplied outcomes do not establish schedule conformance.
Supplied horizon labels are selectors, not computed durations. No calendar,
session grid or return endpoint is inferred or validated. Automatic turnover
uses only positive exact-day selectors as observed-factor-date lags; subday
and composite selectors are still analyzed. IC/quantile/spread
calculations retain their native definitions, including pooled quantile
statistics and two-sample spread inference, not all Alphalens conventions.
The result exposes an independent prepared_data snapshot and records its
sample metadata. JSON preserves that snapshot through an Arrow IPC payload.
This ingestion route does not implement grouped/neutral analytics or complete
legacy report workflows.

              Source code in src/ml4t/diagnostic/signal/core.py
```python
221
222
223
224
225
226
227
228
229
230
231
232
233
234
235
236
237
238
239
240
241
242
243
244
245
246
247
248
249
250
251
252
253
254
255
256
257
258
259
260
261
262
263
264
265
266
267
268
269
270
271
272
273
274
275
276
277
278
279
280
281
282
283
284
285
286
287
288
289
290
291
292
293
294
295
296
297
298
299
300
301
302
303
304
305
306
307
308
309
310
311
312
313
314
315
316
317
318
319
320
321
322
323
```
```python
def analyze_prepared_signal(
    data: pl.DataFrame | pd.DataFrame,
    *,
    periods: tuple[int, ...] | None = None,
    return_columns: Sequence[str] | None = None,
    quantiles: int | None = None,
    ic_method: str = "spearman",
    compute_turnover_flag: bool = False,
    autocorrelation_lags: int = 10,
    min_assets: int = 10,
    factor_col: str = "factor",
    date_col: str | None = None,
    asset_col: str | None = None,
    timestamp_col: str | None = None,
    entity_col: str | None = None,
    feed_spec: FeedSpec | Mapping[str, Any] | None = None,
    calendar: str | CalendarUnset | None = UNSET_CALENDAR,
) -> SignalResult:
    """Analyze an owned prepared sample without prices or reassigned buckets.

    Use either integer ``periods`` (default1,5,21) or exact ``return_columns``
    selectors, never both. The former accepts ``{period}D_fwd_return`` or legacy
    ``{period}D`` aliases and defaults to five buckets. The latter preserves
    arbitrary column names and, without quantiles, the actual positive integer
    bucket IDs, including sparse labels. Neither route reassigns buckets.
    Pandas MultiIndex tables and ``factor_quantile`` are supported. Conflicting
    representations, duplicate keys, missing/nonfinite values and invalid buckets
    raise before calculations; this route does not clean data.

    Canonical timestamp_col/entity_col arguments override FeedSpec mappings;
    date_col/asset_col remain aliases and conflicting explicit names raise.
    Calendar resolution is explicit argument > declared feed metadata > NYSE;
    explicit None disables calendars. The owned audit preserves declaration
    presence, but supplied outcomes do not establish schedule conformance.

    Supplied horizon labels are selectors, not computed durations. No calendar,
    session grid or return endpoint is inferred or validated. Automatic turnover
    uses only positive exact-day selectors as observed-factor-date lags; subday
    and composite selectors are still analyzed. IC/quantile/spread
    calculations retain their native definitions, including pooled quantile
    statistics and two-sample spread inference, not all Alphalens conventions.

    The result exposes an independent ``prepared_data`` snapshot and records its
    sample metadata. JSON preserves that snapshot through an Arrow IPC payload.
    This ingestion route does not implement grouped/neutral analytics or complete
    legacy report workflows.
    """
    date_col, asset_col, contract = signal_input_contract(
        feed_spec=feed_spec,
        timestamp_col=timestamp_col,
        entity_col=entity_col,
        date_col=date_col,
        asset_col=asset_col,
        calendar=calendar,
    )
    if periods is not None and return_columns is not None:
        raise ValueError("supply periods or return_columns, not both")
    periods = (
        tuple(
            positive_count(period, "periods")
            for period in ((1, 5, 21) if periods is None else periods)
        )
        if return_columns is None
        else ()
    )
    if quantiles is None and return_columns is None:
        quantiles = 5
    if quantiles is not None:
        quantiles = positive_count(quantiles, "quantiles")
    min_assets = positive_count(min_assets, "min_assets")
    if compute_turnover_flag:
        autocorrelation_lags = positive_count(autocorrelation_lags, "autocorrelation_lags")
    owned, payload, metadata = prepared_snapshot(
        data, periods, quantiles, factor_col, date_col, asset_col, return_columns=return_columns
    )
    metadata.update(contract)
    bucket_ids = (
        tuple(metadata["bucket_ids"]) if quantiles is None else tuple(range(1, quantiles + 1))
    )
    selected = tuple(metadata["return_columns"]) if return_columns is not None else None
    if selected is not None and all(re.fullmatch(r"[1-9]\d*D", column) for column in selected):
        periods = tuple(int(column[:-1]) for column in selected)
    metadata["automatic_turnover_lags"] = (
        [int(column[:-1]) for column in selected if re.fullmatch(r"[1-9]\d*D", column)]
        if selected is not None
        else list(periods)
    )
    metadata["turnover_lag_unit"] = "observed factor timestamps, not elapsed days"
    result = _analyze_data(
        owned,
        tuple(periods),
        len(bucket_ids),
        ic_method,
        compute_turnover_flag,
        autocorrelation_lags,
        min_assets,
        factor_col,
        date_col,
        asset_col,
        return_columns=selected,
        bucket_ids=bucket_ids,
    )
    return replace(result, _prepared_data=payload, preparation_metadata=metadata)
```

            prepare_signal_panel

```python
prepare_signal_panel(
    factor,
    forward_returns=None,
    *,
    quantiles=5,
    bins=None,
    zero_aware=False,
    return_columns=None,
    groups=None,
    group_labels=None,
    binning_by_group=False,
    max_loss=0.35,
    factor_col="factor",
    date_col=None,
    asset_col=None,
    timestamp_col=None,
    entity_col=None,
    feed_spec=None,
    calendar=UNSET_CALENDAR,
    horizon_col=None,
    return_col="forward_return",
    prices=None,
    horizons=None,
    price_basis=None,
    price_col=None,
    index_mode="common_grid",
    endpoint_method="cumulative",
    fill_method=None,
    return_filter_zscore=None,
    available_at_col=None,
)
```

        Prepare one owned outcome sample, then assign qcut/cut buckets.
Losses use the original factor count and disjoint factor, return, group and
bucketing stages. Nonfinite factors/returns and missing group observations
are excluded explicitly. Supplied outcomes are never recalculated or filled.
With prices=, an explicit research view feeds the same cleaner. A failed
bucket group is excluded only when max_loss>0; max_loss=0 exposes its error.
No calendar is inferred. Existing analyze_signal/prepare_data defaults remain.
Parameters
factor : DataFrame or pandas Series
    Numeric factor values with unique date/asset keys. Pandas MultiIndex
    names must match the supplied key names; flat frames are also accepted.
forward_returns : DataFrame, optional
    Precomputed numeric outcomes with the same key schema. No prices are
    needed. Missing/nonfinite requested outcomes are unavailable, not zeros.
quantiles : int or sequence, optional
    Positive qcut count or increasing probabilities in [0,1]. Use None for
    cut bins. Partial probability ranges exclude observations outside them.
bins : int or sequence, optional
    Positive equal-width count or increasing edges, mutually exclusive with
    quantiles. Unbounded endpoints use -inf/+inf strings in audit JSON.
zero_aware : bool
    Bucket negative and nonnegative factors separately using floor(count/2)
    buckets on each side. Requires an integer count of at least two.
return_columns : sequence of str, optional
    Columns defining the common sample; defaults to all non-key columns in
    forward_returns. Labels are selectors, not inferred calendar durations.
groups : mapping, DataFrame or pandas Series, optional
    Static asset-to-group mapping or dated date/asset group values. Missing
    static asset mappings raise; missing dated groups contribute group losses.
group_labels : mapping, optional
    Replace group codes before bucketing, as in Alphalens' groupby_labels.
binning_by_group : bool
    Assign buckets within date/group rather than date alone. This does not
    alone provide group-neutral inference or factor portfolios. Request
    factor_weights(group_adjust=True) explicitly for group-normalized exposure.
max_loss : float
    Maximum excluded fraction of original factor rows; equality passes.
    One permits an empty owned panel; analyze() still rejects empty samples.
    Zero exposes bucket errors and allows no exclusions.
factor_col, date_col, asset_col : str
    Explicit input column/index names, distinct from group, quantile and
    the exclusion audit's exclusion_stage/exclusion_reason columns.
timestamp_col, entity_col : str, optional
    Canonical key names, overriding feed metadata. Existing date_col/asset_col
    aliases remain supported; contradictory explicit names raise.
feed_spec : FeedSpec or mapping, optional
    Shared input column/time declarations retained in the owned audit.
calendar : str or None, optional
    Explicit selection overrides declared metadata, then NYSE. Explicit None
    disables calendars. This supplied-outcome route records the resolved
    declaration without inferring or validating return endpoints or schedules.
horizon_col : str, optional
    Explicit long-outcome horizon selector column. Pivot the selected named
    horizons once before common-sample cleaning; retain original source/end/
    availability fields in outcome_data. No Engineer installation is required.
return_col : str
    Numeric long-outcome value column, default forward_return. Declared log
    returns are rejected rather than silently treated as arithmetic returns.
prices : DataFrame, optional
    Alternative to forward_returns: keyed long quotes or pandas wide prices.
horizons : mapping of str to int, optional
    Named positive observation counts for prices. Defaults to1D:1,5D:5,21D:21;
    labels select outcomes and do not establish elapsed/calendar durations.
price_basis : str
    Required declared price basis when prices are supplied; no adjustment
    is inferred or performed. price_col defaults to the feed mapping.
index_mode : str
    common_grid uses the supplied union price clock; per_asset uses each
    asset's own rows. Neither infers scheduled bars or sessions.
endpoint_method : str
    cumulative uses entry-to-exit return; exit_bar uses the terminal single
    observation interval. Exact source/reference/exit keys are retained.
fill_method : None or "ffill"
    Optional analytical price view with original row/price-presence flags.
    The view does not create observed or executable bars.
return_filter_zscore : float, optional
    Nonnegative per-asset forward-return cutoff over factor analysis dates,
    before common cleaning. This descriptive research filter uses future data.
available_at_col : str, optional
    Actual price availability instants; otherwise outcome availability stays
    unknown. Imputed or sample-filtered outcomes retain unknown availability.
    Naive availability requires an explicit feed timezone.
Returns
PreparedSignalPanel
    Owned Float64 factor/outcome values, exact retained/excluded keys and
    loss provenance. excluded_data exposes each exclusion's stage/reason.
    Float32 input quantization cannot be recovered. Original input hashes
    precede Float64 conversion; caller objects are not modified.

              Source code in src/ml4t/diagnostic/signal/panel.py
```python
 639
 640
 641
 642
 643
 644
 645
 646
 647
 648
 649
 650
 651
 652
 653
 654
 655
 656
 657
 658
 659
 660
 661
 662
 663
 664
 665
 666
 667
 668
 669
 670
 671
 672
 673
 674
 675
 676
 677
 678
 679
 680
 681
 682
 683
 684
 685
 686
 687
 688
 689
 690
 691
 692
 693
 694
 695
 696
 697
 698
 699
 700
 701
 702
 703
 704
 705
 706
 707
 708
 709
 710
 711
 712
 713
 714
 715
 716
 717
 718
 719
 720
 721
 722
 723
 724
 725
 726
 727
 728
 729
 730
 731
 732
 733
 734
 735
 736
 737
 738
 739
 740
 741
 742
 743
 744
 745
 746
 747
 748
 749
 750
 751
 752
 753
 754
 755
 756
 757
 758
 759
 760
 761
 762
 763
 764
 765
 766
 767
 768
 769
 770
 771
 772
 773
 774
 775
 776
 777
 778
 779
 780
 781
 782
 783
 784
 785
 786
 787
 788
 789
 790
 791
 792
 793
 794
 795
 796
 797
 798
 799
 800
 801
 802
 803
 804
 805
 806
 807
 808
 809
 810
 811
 812
 813
 814
 815
 816
 817
 818
 819
 820
 821
 822
 823
 824
 825
 826
 827
 828
 829
 830
 831
 832
 833
 834
 835
 836
 837
 838
 839
 840
 841
 842
 843
 844
 845
 846
 847
 848
 849
 850
 851
 852
 853
 854
 855
 856
 857
 858
 859
 860
 861
 862
 863
 864
 865
 866
 867
 868
 869
 870
 871
 872
 873
 874
 875
 876
 877
 878
 879
 880
 881
 882
 883
 884
 885
 886
 887
 888
 889
 890
 891
 892
 893
 894
 895
 896
 897
 898
 899
 900
 901
 902
 903
 904
 905
 906
 907
 908
 909
 910
 911
 912
 913
 914
 915
 916
 917
 918
 919
 920
 921
 922
 923
 924
 925
 926
 927
 928
 929
 930
 931
 932
 933
 934
 935
 936
 937
 938
 939
 940
 941
 942
 943
 944
 945
 946
 947
 948
 949
 950
 951
 952
 953
 954
 955
 956
 957
 958
 959
 960
 961
 962
 963
 964
 965
 966
 967
 968
 969
 970
 971
 972
 973
 974
 975
 976
 977
 978
 979
 980
 981
 982
 983
 984
 985
 986
 987
 988
 989
 990
 991
 992
 993
 994
 995
 996
 997
 998
 999
1000
1001
1002
1003
1004
1005
1006
1007
1008
1009
1010
1011
1012
1013
1014
1015
1016
1017
1018
1019
1020
1021
1022
1023
1024
1025
1026
1027
1028
1029
1030
1031
1032
1033
1034
1035
1036
1037
1038
1039
1040
1041
1042
1043
1044
1045
1046
1047
1048
1049
1050
1051
1052
1053
1054
1055
1056
```
```python
def prepare_signal_panel(
    factor: pl.DataFrame | pd.DataFrame | pd.Series,
    forward_returns: pl.DataFrame | pd.DataFrame | None = None,
    *,
    quantiles: int | Sequence[float] | np.ndarray | None = 5,
    bins: int | Sequence[float] | np.ndarray | None = None,
    zero_aware: bool = False,
    return_columns: Sequence[str] | None = None,
    groups: Mapping | pl.DataFrame | pd.DataFrame | pd.Series | None = None,
    group_labels: Mapping | None = None,
    binning_by_group: bool = False,
    max_loss: float = 0.35,
    factor_col: str = "factor",
    date_col: str | None = None,
    asset_col: str | None = None,
    timestamp_col: str | None = None,
    entity_col: str | None = None,
    feed_spec: FeedSpec | Mapping[str, Any] | None = None,
    calendar: str | CalendarUnset | None = UNSET_CALENDAR,
    horizon_col: str | None = None,
    return_col: str = "forward_return",
    prices: pl.DataFrame | pd.DataFrame | None = None,
    horizons: Mapping[str, int] | None = None,
    price_basis: str | None = None,
    price_col: str | None = None,
    index_mode: Literal["common_grid", "per_asset"] = "common_grid",
    endpoint_method: Literal["cumulative", "exit_bar"] = "cumulative",
    fill_method: Literal["ffill"] | None = None,
    return_filter_zscore: float | None = None,
    available_at_col: str | None = None,
) -> PreparedSignalPanel:
    """Prepare one owned outcome sample, then assign qcut/cut buckets.

    Losses use the original factor count and disjoint factor, return, group and
    bucketing stages. Nonfinite factors/returns and missing group observations
    are excluded explicitly. Supplied outcomes are never recalculated or filled.
    With prices=, an explicit research view feeds the same cleaner. A failed
    bucket group is excluded only when max_loss>0; max_loss=0 exposes its error.
    No calendar is inferred. Existing analyze_signal/prepare_data defaults remain.

    Parameters
    ----------
    factor : DataFrame or pandas Series
        Numeric factor values with unique date/asset keys. Pandas MultiIndex
        names must match the supplied key names; flat frames are also accepted.
    forward_returns : DataFrame, optional
        Precomputed numeric outcomes with the same key schema. No prices are
        needed. Missing/nonfinite requested outcomes are unavailable, not zeros.
    quantiles : int or sequence, optional
        Positive qcut count or increasing probabilities in [0,1]. Use None for
        cut bins. Partial probability ranges exclude observations outside them.
    bins : int or sequence, optional
        Positive equal-width count or increasing edges, mutually exclusive with
        quantiles. Unbounded endpoints use -inf/+inf strings in audit JSON.
    zero_aware : bool
        Bucket negative and nonnegative factors separately using floor(count/2)
        buckets on each side. Requires an integer count of at least two.
    return_columns : sequence of str, optional
        Columns defining the common sample; defaults to all non-key columns in
        forward_returns. Labels are selectors, not inferred calendar durations.
    groups : mapping, DataFrame or pandas Series, optional
        Static asset-to-group mapping or dated date/asset group values. Missing
        static asset mappings raise; missing dated groups contribute group losses.
    group_labels : mapping, optional
        Replace group codes before bucketing, as in Alphalens' groupby_labels.
    binning_by_group : bool
        Assign buckets within date/group rather than date alone. This does not
        alone provide group-neutral inference or factor portfolios. Request
        factor_weights(group_adjust=True) explicitly for group-normalized exposure.
    max_loss : float
        Maximum excluded fraction of original factor rows; equality passes.
        One permits an empty owned panel; analyze() still rejects empty samples.
        Zero exposes bucket errors and allows no exclusions.
    factor_col, date_col, asset_col : str
        Explicit input column/index names, distinct from group, quantile and
        the exclusion audit's exclusion_stage/exclusion_reason columns.
    timestamp_col, entity_col : str, optional
        Canonical key names, overriding feed metadata. Existing date_col/asset_col
        aliases remain supported; contradictory explicit names raise.
    feed_spec : FeedSpec or mapping, optional
        Shared input column/time declarations retained in the owned audit.
    calendar : str or None, optional
        Explicit selection overrides declared metadata, then NYSE. Explicit None
        disables calendars. This supplied-outcome route records the resolved
        declaration without inferring or validating return endpoints or schedules.
    horizon_col : str, optional
        Explicit long-outcome horizon selector column. Pivot the selected named
        horizons once before common-sample cleaning; retain original source/end/
        availability fields in outcome_data. No Engineer installation is required.
    return_col : str
        Numeric long-outcome value column, default forward_return. Declared log
        returns are rejected rather than silently treated as arithmetic returns.
    prices : DataFrame, optional
        Alternative to forward_returns: keyed long quotes or pandas wide prices.
    horizons : mapping of str to int, optional
        Named positive observation counts for prices. Defaults to1D:1,5D:5,21D:21;
        labels select outcomes and do not establish elapsed/calendar durations.
    price_basis : str
        Required declared price basis when prices are supplied; no adjustment
        is inferred or performed. price_col defaults to the feed mapping.
    index_mode : str
        common_grid uses the supplied union price clock; per_asset uses each
        asset's own rows. Neither infers scheduled bars or sessions.
    endpoint_method : str
        cumulative uses entry-to-exit return; exit_bar uses the terminal single
        observation interval. Exact source/reference/exit keys are retained.
    fill_method : None or "ffill"
        Optional analytical price view with original row/price-presence flags.
        The view does not create observed or executable bars.
    return_filter_zscore : float, optional
        Nonnegative per-asset forward-return cutoff over factor analysis dates,
        before common cleaning. This descriptive research filter uses future data.
    available_at_col : str, optional
        Actual price availability instants; otherwise outcome availability stays
        unknown. Imputed or sample-filtered outcomes retain unknown availability.
        Naive availability requires an explicit feed timezone.

    Returns
    -------
    PreparedSignalPanel
        Owned Float64 factor/outcome values, exact retained/excluded keys and
        loss provenance. excluded_data exposes each exclusion's stage/reason.
        Float32 input quantization cannot be recovered. Original input hashes
        precede Float64 conversion; caller objects are not modified.
    """
    date_col, asset_col, contract = signal_input_contract(
        feed_spec=feed_spec,
        timestamp_col=timestamp_col,
        entity_col=entity_col,
        date_col=date_col,
        asset_col=asset_col,
        calendar=calendar,
    )
    specification, bucket_count = _bucket_parameters(quantiles, bins, zero_aware)
    quantiles, bins = (specification, None) if bins is None else (None, specification)
    if not isinstance(binning_by_group, bool | np.bool_):
        raise ValueError("binning_by_group must be boolean")
    if (
        isinstance(max_loss, bool)
        or not isinstance(max_loss, Real)
        or not np.isfinite(max_loss)
        or not 0 <= max_loss <= 1
    ):
        raise ValueError("max_loss must be a finite fraction in[0,1]")
    if (
        len(
            {
                date_col,
                asset_col,
                factor_col,
                "group",
                "quantile",
                "exclusion_stage",
                "exclusion_reason",
            }
        )
        != 7
    ):
        raise ValueError(
            "signal key/value names must be distinct from group, quantile and exclusion columns"
        )
    if (prices is None) == (forward_returns is None):
        raise ValueError("supply prices or forward_returns, not both or neither")
    factors = _frame(factor, date_col, asset_col, factor_col)
    price_metadata = None
    if prices is not None:
        from ml4t.diagnostic.signal._price_outcomes import price_outcomes

        if horizon_col is not None or return_col != "forward_return":
            raise ValueError("horizon_col/return_col describe supplied outcomes, not prices")
        factors, forward_returns, price_metadata = price_outcomes(
            factors,
            prices,
            horizons={"1D": 1, "5D": 5, "21D": 21} if horizons is None else horizons,
            price_basis=price_basis,
            date_col=date_col,
            asset_col=asset_col,
            price_col=price_col if price_col is not None else contract["feed_spec"]["price_col"],
            index_mode=index_mode,
            endpoint_method=endpoint_method,
            fill_method=fill_method,
            return_filter_zscore=return_filter_zscore,
            available_at_col=available_at_col,
            contract=contract,
        )
        horizon_col = "horizon"
    elif (
        horizons is not None
        or price_basis is not None
        or price_col is not None
        or fill_method is not None
        or return_filter_zscore is not None
        or available_at_col is not None
        or index_mode != "common_grid"
        or endpoint_method != "cumulative"
    ):
        raise ValueError("price preparation options require prices")
    assert forward_returns is not None
    returns = _frame(
        forward_returns,
        date_col,
        asset_col,
        extra_keys=(horizon_col,) if horizon_col is not None else (),
    )
    outcome_payload = None
    outcome_metadata = None
    if horizon_col is not None:
        from ml4t.diagnostic.signal._outcomes import normalize_outcomes

        returns, outcome_payload, outcome_metadata = normalize_outcomes(
            returns,
            horizon_col=horizon_col,
            return_col=return_col,
            return_columns=return_columns,
            date_col=date_col,
            asset_col=asset_col,
        )
        return_columns = outcome_metadata["return_columns"]
        if "calendar" in outcome_metadata and contract["calendar_source"] != "argument":
            if (
                contract["calendar_source"] == "feed_spec"
                and contract["calendar"] != outcome_metadata["calendar"]
            ):
                raise ValueError("outcome calendar and feed_spec calendar conflict")
            if contract["calendar_source"] == "default":
                contract["calendar"] = outcome_metadata["calendar"]
                contract["calendar_source"] = "outcome_table"
    keys = [date_col, asset_col]
    columns = (
        list(return_columns)
        if return_columns is not None
        else [column for column in returns.columns if column not in keys]
    )
    if not columns or len(set(columns)) != len(columns):
        raise ValueError("return_columns must be nonempty and unique")
    if set(columns).intersection(
        [*keys, factor_col, f"{factor_col}_quantile", "group", "quantile"]
    ):
        raise ValueError("return columns must be distinct from signal keys and values")
    for frame, names in [(factors, [factor_col]), (returns, columns)]:
        for column in names:
            if column not in frame.columns or not frame[column].dtype.is_numeric():
                raise TypeError(f"signal panel {column} must contain numeric values")
    if factors.is_empty():
        raise ValueError("factor must contain observations")
    input_factor_hash = sha256(
        factors.select(*keys, factor_col).write_ipc(None).getvalue()
    ).hexdigest()
    input_returns_hash = sha256(
        returns.select(*keys, *columns).write_ipc(None).getvalue()
    ).hexdigest()
    factors = factors.with_columns(pl.col(factor_col).cast(pl.Float64))
    returns = returns.with_columns(pl.col(column).cast(pl.Float64) for column in columns)
    input_rows = factors.height
    exclusions = []

    def exclude(frame: pl.DataFrame, stage: str, reason: str) -> None:
        exclusions.append(
            frame.select(*keys).with_columns(
                pl.lit(stage).alias("exclusion_stage"), pl.lit(reason).alias("exclusion_reason")
            )
        )

    exclude(
        factors.filter(~pl.col(factor_col).is_finite().fill_null(False)),
        "factor",
        "missing or nonfinite factor",
    )
    factors = factors.select(*keys, factor_col).filter(pl.col(factor_col).is_finite())
    losses = {"factor": input_rows - factors.height, "returns": 0, "groups": 0, "bucketing": 0}
    factors, returns = _align_datetime_key_resolution(
        factors, returns.select(*keys, *columns), date_col
    )
    data = factors.join(returns, on=keys, how="left")
    available_returns = pl.all_horizontal(
        pl.col(column).is_finite() for column in columns
    ).fill_null(False)
    exclude(data.filter(~available_returns), "returns", "missing or nonfinite requested outcome")
    complete = data.filter(available_returns)
    losses["returns"] = data.height - complete.height
    data = complete
    group_source_hash = None
    if groups is not None:
        if isinstance(groups, Mapping):
            missing = set(factors[asset_col].unique().to_list()).difference(groups)
            if missing:
                raise KeyError(f"assets missing from group mapping: {sorted(missing, key=str)}")
            group_frame = factors.select(asset_col).unique(maintain_order=True)
            codes = [groups[asset] for asset in group_frame[asset_col].to_list()]
            group_frame = group_frame.with_columns(pl.Series("group", codes))
            group_keys = [asset_col]
        else:
            group_frame = _frame(groups, date_col, asset_col, "group").select(*keys, "group")
            data, group_frame = _align_datetime_key_resolution(data, group_frame, date_col)
            group_keys = keys
        group_source_hash = sha256(group_frame.write_ipc(None).getvalue()).hexdigest()
        if group_labels is not None and not group_frame.is_empty():
            codes = set(group_frame["group"].drop_nulls().unique().to_list())
            if missing := codes.difference(group_labels):
                raise KeyError(f"groups missing from display labels: {sorted(missing, key=str)}")
            group_frame = group_frame.with_columns(
                pl.col("group").replace_strict(dict(group_labels))
            )
        data = data.join(group_frame, on=group_keys, how="left")
        valid_group = pl.col("group").is_not_null()
        if data["group"].dtype.is_numeric():
            valid_group = valid_group & pl.col("group").is_finite()
        exclude(data.filter(~valid_group.fill_null(False)), "groups", "missing or nonfinite group")
        complete = data.filter(valid_group)
        losses["groups"] = data.height - complete.height
        data = complete
    elif binning_by_group or group_labels is not None:
        raise ValueError("group binning/labels require groups")
    bucket_keys = [date_col, "group"] if binning_by_group else [date_col]
    parts, failures = [], []
    out_of_range_rows = 0
    for part in data.sort(keys).partition_by(bucket_keys, maintain_order=True):
        try:
            assigned = PolarsBackend.fast_quantile_assignment(
                part, factor_col, quantiles, bins=bins, zero_aware=zero_aware
            )
        except (ValueError, pl.exceptions.DuplicateError) as exc:
            if max_loss == 0:
                raise
            losses["bucketing"] += part.height
            exclude(part, "bucketing", str(exc))
            key_payload = part.select(keys).write_ipc(None).getvalue()
            failures.append(
                {
                    "rows": part.height,
                    "keys_sha256": sha256(key_payload).hexdigest(),
                    "reason": str(exc),
                }
            )
            continue
        label = f"{factor_col}_quantile"
        assigned = assigned.with_columns(
            pl.col(label).cast(pl.String).cast(pl.Int32).alias("quantile")
        ).drop(label)
        retained = assigned.filter(pl.col("quantile").is_not_null())
        exclude(
            assigned.filter(pl.col("quantile").is_null()),
            "bucketing",
            "outside requested bucket edges",
        )
        out_of_range_rows += assigned.height - retained.height
        losses["bucketing"] += assigned.height - retained.height
        parts.append(retained)
    data = (
        pl.concat(parts).sort(keys)
        if parts
        else data.head(0).with_columns(pl.Series("quantile", [], dtype=pl.Int32))
    )
    loss_fraction = (input_rows - data.height) / input_rows
    if loss_fraction > max_loss:
        raise MaxLossExceededError(
            f"max_loss {max_loss} exceeded by observed exclusion fraction {loss_fraction}; losses={losses}"
        )
    aligned_exclusions = []
    for excluded in exclusions:
        data, excluded = _align_datetime_key_resolution(data, excluded, date_col)
        aligned_exclusions.append(excluded)
    excluded_data = pl.concat(aligned_exclusions).sort(keys)
    payload = data.write_ipc(None).getvalue()
    metadata = {
        **contract,
        "input_rows": input_rows,
        "retained_rows": data.height,
        "loss_fraction": loss_fraction,
        "max_loss": float(max_loss),
        "loss_by_stage": losses,
        "excluded_data_ipc_base64": base64.b64encode(
            excluded_data.write_ipc(None).getvalue()
        ).decode("ascii"),
        "bucket_failures": failures,
        "return_columns": columns,
        "bucket_method": "pandas.cut" if bins is not None else "pandas.qcut",
        "bucket_count": bucket_count,
        "bucket_specification": specification
        if isinstance(specification, int)
        else [
            value if np.isfinite(value) else "-inf" if value < 0 else "+inf"
            for value in specification
        ],
        "infinite_edge_encoding": "-inf/+inf strings denote unbounded cut endpoints",
        "out_of_range_rows": out_of_range_rows,
        "zero_aware": bool(zero_aware),
        "binning_by_group": bool(binning_by_group),
        "frame_sha256": sha256(payload).hexdigest(),
        "input_factor_sha256": input_factor_hash,
        "input_returns_sha256": input_returns_hash,
        "computation_dtype": "Float64",
        "prepared_group_source_sha256": group_source_hash,
        "group_source": "none"
        if groups is None
        else "static"
        if isinstance(groups, Mapping)
        else "dated",
        "groups_labeled": group_labels is not None,
        "pandas_version": version("pandas"),
        "numpy_version": version("numpy"),
        "polars_version": version("polars"),
        "diagnostic_version": version("ml4t-diagnostic"),
        "sample_policy": "common finite factor/return/group sample before bucketing",
        "calendar_validation": "not performed; supplied labels do not establish endpoints or a schedule",
    }
    if outcome_metadata is not None:
        metadata["outcomes"] = outcome_metadata
    if price_metadata is not None:
        metadata["price_preparation"] = price_metadata
    return PreparedSignalPanel(
        payload,
        json.dumps(metadata, allow_nan=False),
        factor_col,
        date_col,
        asset_col,
        outcome_payload,
    )
```

            prepare_data

```python
prepare_data(
    factor,
    prices,
    periods=(1, 5, 21),
    quantiles=5,
    filter_zscore=3.0,
    quantile_method="quantile",
    factor_col="factor",
    date_col="date",
    asset_col="asset",
    price_col="price",
)
```

        Prepare factor data for analysis.
Joins factor with prices, computes forward returns, filters outliers,
and assigns quantiles.
Parameters
factor : DataFrame
    Factor data with columns: date, asset, factor.
prices : DataFrame
    Price data with columns: date, asset, price.
periods : tuple[int, ...]
    Forward return periods in trading days.
quantiles : int
    Number of quantiles.
filter_zscore : float | None
    Z-score threshold for outlier filtering. None disables.
quantile_method : str
    "qcut" uses interpolated equal-frequency edges on finite factors.
    "quantile" (default) retains legacy rank buckets; "uniform" retains
    legacy epsilon-adjusted equal-width buckets. Unknown methods raise.
factor_col, date_col, asset_col, price_col : str
    Column names.
Returns
pl.DataFrame
    Prepared data with: date, asset, factor, quantile, {period}D_fwd_return.

              Source code in src/ml4t/diagnostic/signal/core.py
```python
 51
 52
 53
 54
 55
 56
 57
 58
 59
 60
 61
 62
 63
 64
 65
 66
 67
 68
 69
 70
 71
 72
 73
 74
 75
 76
 77
 78
 79
 80
 81
 82
 83
 84
 85
 86
 87
 88
 89
 90
 91
 92
 93
 94
 95
 96
 97
 98
 99
100
101
102
103
104
105
106
107
108
```
```python
def prepare_data(
    factor: pl.DataFrame | pd.DataFrame,
    prices: pl.DataFrame | pd.DataFrame,
    periods: tuple[int, ...] = (1, 5, 21),
    quantiles: int = 5,
    filter_zscore: float | None = 3.0,
    quantile_method: str = "quantile",
    factor_col: str = "factor",
    date_col: str = "date",
    asset_col: str = "asset",
    price_col: str = "price",
) -> pl.DataFrame:
    """Prepare factor data for analysis.

    Joins factor with prices, computes forward returns, filters outliers,
    and assigns quantiles.

    Parameters
    ----------
    factor : DataFrame
        Factor data with columns: date, asset, factor.
    prices : DataFrame
        Price data with columns: date, asset, price.
    periods : tuple[int, ...]
        Forward return periods in trading days.
    quantiles : int
        Number of quantiles.
    filter_zscore : float | None
        Z-score threshold for outlier filtering. None disables.
    quantile_method : str
        "qcut" uses interpolated equal-frequency edges on finite factors.
        "quantile" (default) retains legacy rank buckets; "uniform" retains
        legacy epsilon-adjusted equal-width buckets. Unknown methods raise.
    factor_col, date_col, asset_col, price_col : str
        Column names.

    Returns
    -------
    pl.DataFrame
        Prepared data with: date, asset, factor, quantile, {period}D_fwd_return.
    """
    method = QuantileMethod(quantile_method)

    # Convert to Polars
    factor_pl = ensure_polars(factor)
    prices_pl = ensure_polars(prices)

    # Compute forward returns
    data = compute_forward_returns(factor_pl, prices_pl, periods, date_col, asset_col, price_col)

    # Filter outliers
    if filter_zscore is not None and filter_zscore > 0:
        data = filter_outliers(data, filter_zscore, factor_col, date_col)

    # Assign quantiles
    data = quantize_factor(data, quantiles, method, factor_col, date_col)

    return data
```

            extract_signal_ic_series

```python
extract_signal_ic_series(
    data,
    period,
    method="spearman",
    factor_col="factor",
    date_col="date",
    asset_col="asset",
    min_obs=10,
)
```

        Extract valid per-date IC values for a single signal horizon.
Parameters
data : pl.DataFrame
    Factor data with factor and forward return columns.
period : int or str
    Integer-day convenience or exact supplied return-column selector.
method : str, default "spearman"
    Correlation method ("spearman" or "pearson").
factor_col : str, default "factor"
    Factor column name.
date_col : str, default "date"
    Date column name.
asset_col : str, default "asset"
    Asset/entity column used for panel joins.
min_obs : int, default 10
    Minimum observations per date.
Returns
tuple[list[Any], list[float]]
    (dates, ic_values) for dates with valid IC.

              Source code in src/ml4t/diagnostic/signal/signal_ic.py
```python
198
199
200
201
202
203
204
205
206
207
208
209
210
211
212
213
214
215
216
217
218
219
220
221
222
223
224
225
226
227
228
229
230
231
232
233
234
235
236
237
238
239
240
241
242
243
244
245
246
247
248
249
250
251
```
```python
def extract_signal_ic_series(
    data: pl.DataFrame,
    period: int | str,
    method: str = "spearman",
    factor_col: str = "factor",
    date_col: str = "date",
    asset_col: str = "asset",
    min_obs: int = 10,
) -> tuple[list[Any], list[float]]:
    """Extract valid per-date IC values for a single signal horizon.

    Parameters
    ----------
    data : pl.DataFrame
        Factor data with factor and forward return columns.
    period : int or str
        Integer-day convenience or exact supplied return-column selector.
    method : str, default "spearman"
        Correlation method ("spearman" or "pearson").
    factor_col : str, default "factor"
        Factor column name.
    date_col : str, default "date"
        Date column name.
    asset_col : str, default "asset"
        Asset/entity column used for panel joins.
    min_obs : int, default 10
        Minimum observations per date.

    Returns
    -------
    tuple[list[Any], list[float]]
        (dates, ic_values) for dates with valid IC.
    """
    return_col = period if isinstance(period, str) else f"{period}D_fwd_return"

    ic_df = compute_signal_ic(
        data,
        return_columns=[return_col],
        factor_col=factor_col,
        date_col=date_col,
        asset_col=asset_col,
        method=method,
        min_obs=min_obs,
    )

    if ic_df.height == 0:
        return [], []

    ic_clean = ic_df.filter(
        (pl.col("n_obs") >= min_obs) & pl.col("ic").cast(pl.Float64).is_finite()
    )
    dates = precise_dates(ic_clean["date"])
    ic_values = ic_clean["ic"].cast(pl.Float64).to_list()
    return dates, ic_values
```

            compute_signal_ic

```python
compute_signal_ic(
    data,
    *,
    return_columns,
    method="spearman",
    group_adjust=False,
    by_group=False,
    min_obs=2,
    factor_col="factor",
    date_col="date",
    asset_col="asset",
    group_col="group",
    date_grid=None,
)
```

        Compute inspectable per-date ICs through the existing correlation kernel.
Return columns are supplied selectors, not inferred durations. Native
finite pairs are selected separately per column; owned common-sample panels
already have the same finite sample across their requested columns.
Group adjustment subtracts the paired date/group mean outcome, not the
factor. By-group output is independent of that adjustment and bucketing.
Parameters
data : DataFrame
    Unique date/asset rows with factor, outcomes and optional group values.
    Pandas legacy MultiIndex tables are accepted without modifying callers.
return_columns : sequence of str
    Nonempty distinct supplied outcomes, retained in the requested order.
method : str
    Spearman (average ranks) or Pearson correlation.
group_adjust, by_group : bool
    Demean outcomes within date/group and/or retain the group dimension.
    These do not construct a group-neutral portfolio.
min_obs : int
    Minimum finite paired observations; undefined ICs retain their counts.
factor_col, date_col, asset_col, group_col : str
    Explicit input names. Groups must be nonmissing when used.
date_grid : DataFrame, optional
    Explicit requested date_col values, or date_col/group_col pairs for
    by-group output. String and categorical group labels match by value.
    No calendar or grid is inferred. Missing requested pairs have null IC,
    zero observations and a no_pairs status, not a zero correlation.
Returns
polars.DataFrame
    Canonical date, optional group, return_column, ic, n_obs, status and
    method/adjustment/minimum metadata. Input column names cannot shadow
    those result fields. Unavailable ICs are null, never zero.

              Source code in src/ml4t/diagnostic/signal/signal_ic.py
```python
 26
 27
 28
 29
 30
 31
 32
 33
 34
 35
 36
 37
 38
 39
 40
 41
 42
 43
 44
 45
 46
 47
 48
 49
 50
 51
 52
 53
 54
 55
 56
 57
 58
 59
 60
 61
 62
 63
 64
 65
 66
 67
 68
 69
 70
 71
 72
 73
 74
 75
 76
 77
 78
 79
 80
 81
 82
 83
 84
 85
 86
 87
 88
 89
 90
 91
 92
 93
 94
 95
 96
 97
 98
 99
100
101
102
103
104
105
106
107
108
109
110
111
112
113
114
115
116
117
118
119
120
121
122
123
124
125
126
127
128
129
130
131
132
133
134
135
136
137
138
139
140
141
142
143
144
145
146
147
148
149
150
151
152
153
154
155
156
157
158
159
160
161
162
163
164
165
166
167
168
169
170
171
172
173
174
175
176
177
178
179
180
181
182
183
184
185
186
187
188
189
190
191
192
193
194
195
```
```python
def compute_signal_ic(
    data: pl.DataFrame | pd.DataFrame,
    *,
    return_columns: Sequence[str],
    method: str = "spearman",
    group_adjust: bool = False,
    by_group: bool = False,
    min_obs: int = 2,
    factor_col: str = "factor",
    date_col: str = "date",
    asset_col: str = "asset",
    group_col: str = "group",
    date_grid: pl.DataFrame | pd.DataFrame | None = None,
) -> pl.DataFrame:
    """Compute inspectable per-date ICs through the existing correlation kernel.

    Return columns are supplied selectors, not inferred durations. Native
    finite pairs are selected separately per column; owned common-sample panels
    already have the same finite sample across their requested columns.
    Group adjustment subtracts the paired date/group mean outcome, not the
    factor. By-group output is independent of that adjustment and bucketing.

    Parameters
    ----------
    data : DataFrame
        Unique date/asset rows with factor, outcomes and optional group values.
        Pandas legacy MultiIndex tables are accepted without modifying callers.
    return_columns : sequence of str
        Nonempty distinct supplied outcomes, retained in the requested order.
    method : str
        Spearman (average ranks) or Pearson correlation.
    group_adjust, by_group : bool
        Demean outcomes within date/group and/or retain the group dimension.
        These do not construct a group-neutral portfolio.
    min_obs : int
        Minimum finite paired observations; undefined ICs retain their counts.
    factor_col, date_col, asset_col, group_col : str
        Explicit input names. Groups must be nonmissing when used.
    date_grid : DataFrame, optional
        Explicit requested date_col values, or date_col/group_col pairs for
        by-group output. String and categorical group labels match by value.
        No calendar or grid is inferred. Missing requested pairs have null IC,
        zero observations and a no_pairs status, not a zero correlation.

    Returns
    -------
    polars.DataFrame
        Canonical date, optional group, return_column, ic, n_obs, status and
        method/adjustment/minimum metadata. Input column names cannot shadow
        those result fields. Unavailable ICs are null, never zero.
    """
    min_obs = positive_count(min_obs, "min_obs")
    if method not in ("spearman", "pearson"):
        raise ValueError(f"Unknown method: {method!r}. Use 'spearman' or 'pearson'.")
    for name, flag in [("group_adjust", group_adjust), ("by_group", by_group)]:
        if not isinstance(flag, bool | np.bool_):
            raise ValueError(f"{name} must be boolean")
    values, columns = _signal_inputs(
        data,
        return_columns,
        factor_col,
        date_col,
        asset_col,
        group_col if group_adjust or by_group else None,
    )
    grid_keys = [date_col, group_col] if by_group else [date_col]
    requested = _signal_frame(date_grid) if date_grid is not None else None
    if requested is not None:
        _validate_observation_keys(requested, grid_keys, "IC grid")
        requested = requested.select(
            pl.col(date_col).alias("date"),
            *([pl.col(group_col).alias("group")] if by_group else []),
        )
    outcome_names = [f"__return_{index}" for index in range(len(columns))]
    values = values.select(
        pl.col(date_col).alias("date"),
        pl.col(asset_col).alias("asset"),
        pl.col(factor_col).alias("factor"),
        *(pl.col(column).alias(name) for column, name in zip(columns, outcome_names, strict=True)),
        *([pl.col(group_col).alias("group")] if group_adjust or by_group else []),
    )
    date_col, asset_col, factor_col, group_col = "date", "asset", "factor", "group"
    keys = [date_col, asset_col]
    grid_keys = [date_col, group_col] if by_group else [date_col]
    if group_adjust:
        values = _paired_demean(values, outcome_names, factor_col, date_col, group_col)
    outputs = []
    partitions = values.partition_by(group_col, maintain_order=True) if by_group else [values]
    for column, label in zip(outcome_names, columns, strict=True):
        parts = []
        for part in partitions:
            observations = cross_sectional_ic_series(
                part.select(*keys, factor_col),
                part.select(*keys, column),
                pred_col=factor_col,
                ret_col=column,
                date_col=date_col,
                entity_col=asset_col,
                method=method,
                min_obs=min_obs,
            )
            finite = part.filter(pl.col(factor_col).is_finite() & pl.col(column).is_finite())
            distinct = finite.group_by(date_col).agg(
                pl.col(factor_col).n_unique().alias("__factor_unique"),
                pl.col(column).n_unique().alias("__outcome_unique"),
            )
            observations = observations.join(distinct, on=date_col, how="left")
            if by_group:
                observations = observations.join(part.select(group_col).head(1), how="cross")
            parts.append(observations)
        observed = (
            pl.concat(parts)
            if parts
            else pl.DataFrame(
                schema={
                    **{key: values.schema[key] for key in grid_keys},
                    "ic": pl.Float64,
                    "n_obs": pl.UInt32,
                    "__factor_unique": pl.UInt32,
                    "__outcome_unique": pl.UInt32,
                }
            )
        )
        if requested is not None:
            grid = requested
            for key in grid_keys:
                observed, grid = _align_datetime_key_resolution(observed, grid, key)
            if by_group:
                if observed.is_empty() and observed.schema[group_col] == pl.Null:
                    observed = observed.with_columns(pl.col(group_col).cast(grid.schema[group_col]))
                label_types = (pl.String, pl.Categorical, pl.Enum)
                if (
                    observed.schema[group_col].base_type() in label_types
                    and grid.schema[group_col].base_type() in label_types
                ):
                    observed = observed.with_columns(pl.col(group_col).cast(pl.String))
                    grid = grid.with_columns(pl.col(group_col).cast(pl.String))
            observed = grid.join(observed, on=grid_keys, how="left")
        observed = observed.with_columns(pl.col("n_obs").fill_null(0))
        observed = observed.with_columns(
            pl.when(pl.col("n_obs") == 0)
            .then(pl.lit("no_pairs"))
            .when(pl.col("n_obs") < max(min_obs, 2))
            .then(pl.lit("insufficient_pairs"))
            .when(pl.col("__factor_unique") < 2)
            .then(pl.lit("constant_factor"))
            .when(pl.col("__outcome_unique") < 2)
            .then(pl.lit("constant_outcome"))
            .when(pl.col("ic").is_finite())
            .then(pl.lit("defined"))
            .otherwise(pl.lit("undefined"))
            .alias("status"),
            pl.lit(label).alias("return_column"),
            pl.lit(method).alias("ic_method"),
            pl.lit("date_group_mean" if group_adjust else "none").alias("return_adjustment"),
            pl.lit(min_obs).alias("min_obs"),
        )
        outputs.append(
            observed.select(
                *grid_keys,
                "return_column",
                "ic",
                "n_obs",
                "status",
                "ic_method",
                "return_adjustment",
                "min_obs",
            ).sort(grid_keys)
        )
    return pl.concat(outputs)
```

            demean_signal_returns

```python
demean_signal_returns(
    data,
    *,
    return_columns,
    by_group=False,
    factor_col="factor",
    date_col="date",
    asset_col="asset",
    group_col="group",
)
```

        Subtract the paired date mean or date/group mean from supplied outcomes.
Finite factor/outcome pairs define each horizon's mean. Unavailable pairs
become NaN outcomes; rows, keys, factors, groups and buckets are retained.
Owned common-sample panels already contain finite values at every horizon.
No new returns, buckets, weights, durations or calendars are constructed.
Parameters
data : DataFrame
    Unique date/asset observations; Pandas MultiIndex input is also accepted.
    The caller is not modified. The returned frame preserves other columns.
return_columns : sequence of str
    Explicit supplied outcome columns, not inferred duration labels.
by_group : bool
    Use date/group means rather than date means. This is not group-neutral
    portfolio construction or a group-level statistical summary.
factor_col, date_col, asset_col, group_col : str
    Explicit input column/index names.
Returns
polars.DataFrame
    Independent data with adjusted outcome columns in the original row order.

              Source code in src/ml4t/diagnostic/signal/returns.py
```python
36
37
38
39
40
41
42
43
44
45
46
47
48
49
50
51
52
53
54
55
56
57
58
59
60
61
62
63
64
65
66
67
68
69
70
71
72
73
74
75
76
```
```python
def demean_signal_returns(
    data: pl.DataFrame | pd.DataFrame,
    *,
    return_columns: Sequence[str],
    by_group: bool = False,
    factor_col: str = "factor",
    date_col: str = "date",
    asset_col: str = "asset",
    group_col: str = "group",
) -> pl.DataFrame:
    """Subtract the paired date mean or date/group mean from supplied outcomes.

    Finite factor/outcome pairs define each horizon's mean. Unavailable pairs
    become NaN outcomes; rows, keys, factors, groups and buckets are retained.
    Owned common-sample panels already contain finite values at every horizon.
    No new returns, buckets, weights, durations or calendars are constructed.

    Parameters
    ----------
    data : DataFrame
        Unique date/asset observations; Pandas MultiIndex input is also accepted.
        The caller is not modified. The returned frame preserves other columns.
    return_columns : sequence of str
        Explicit supplied outcome columns, not inferred duration labels.
    by_group : bool
        Use date/group means rather than date means. This is not group-neutral
        portfolio construction or a group-level statistical summary.
    factor_col, date_col, asset_col, group_col : str
        Explicit input column/index names.

    Returns
    -------
    polars.DataFrame
        Independent data with adjusted outcome columns in the original row order.
    """
    if not isinstance(by_group, bool | np.bool_):
        raise ValueError("by_group must be boolean")
    values, columns = _signal_inputs(
        data, return_columns, factor_col, date_col, asset_col, group_col if by_group else None
    )
    return _paired_demean(values, columns, factor_col, date_col, group_col if by_group else None)
```

            compute_factor_weights

```python
compute_factor_weights(
    data,
    *,
    demeaned=True,
    group_adjust=False,
    equal_weight=False,
    factor_col="factor",
    date_col="date",
    asset_col="asset",
    group_col="group",
)
```

        Construct unit-gross factor weights, or zero weights for no signal.
Magnitude weights optionally subtract the factor mean. Equal-sign weights
optionally subtract the median, retain exact ties at zero and equalize
active positive/negative sides before gross normalization. Group adjustment
applies this rule within each date/group, then normalizes across the date.
Active groups receive equal gross exposure; inactive groups stay zero.
Inputs must have unique nonmissing date/asset keys and finite numeric factors.
Normalization rescales finite magnitudes and removes a common offset before
centering to avoid overflow and near-constant exposure cancellation.
This helper does not clean, filter by future outcomes or construct buckets.
Zero dispersion produces zero weights, not the undefined zero-normalization
result in released Alphalens 0.4.6. No positions, expirations, capital or
calendar accounting is inferred. Caller data and row order are preserved.
Parameters
data : DataFrame
    Factor observations. Pandas date/asset MultiIndex input is accepted.
demeaned, group_adjust, equal_weight : bool
    Mean/median centering, group-neutral normalization and equal-sign sizing.
    Group adjustment alone does not imply dollar neutrality.
factor_col, date_col, asset_col, group_col : str
    Explicit physical input names. Nonmissing groups are required when used.
Returns
polars.DataFrame
    Canonical date/asset/factor, optional group, weight and explicit weighting
    flags. zero_weight_policy records zero exposure for no signal. Gross
    exposure is one when any signal remains, otherwise zero.

              Source code in src/ml4t/diagnostic/signal/portfolio.py
```python
 70
 71
 72
 73
 74
 75
 76
 77
 78
 79
 80
 81
 82
 83
 84
 85
 86
 87
 88
 89
 90
 91
 92
 93
 94
 95
 96
 97
 98
 99
100
101
102
103
104
105
106
107
108
109
110
111
112
113
114
115
116
117
118
119
120
121
122
123
124
125
126
127
128
129
130
131
132
133
134
135
136
137
138
139
140
141
142
143
144
145
146
147
148
149
150
151
152
153
154
155
156
157
158
159
160
161
```
```python
def compute_factor_weights(
    data: pl.DataFrame | pd.DataFrame,
    *,
    demeaned: bool = True,
    group_adjust: bool = False,
    equal_weight: bool = False,
    factor_col: str = "factor",
    date_col: str = "date",
    asset_col: str = "asset",
    group_col: str = "group",
) -> pl.DataFrame:
    """Construct unit-gross factor weights, or zero weights for no signal.

    Magnitude weights optionally subtract the factor mean. Equal-sign weights
    optionally subtract the median, retain exact ties at zero and equalize
    active positive/negative sides before gross normalization. Group adjustment
    applies this rule within each date/group, then normalizes across the date.
    Active groups receive equal gross exposure; inactive groups stay zero.

    Inputs must have unique nonmissing date/asset keys and finite numeric factors.
    Normalization rescales finite magnitudes and removes a common offset before
    centering to avoid overflow and near-constant exposure cancellation.
    This helper does not clean, filter by future outcomes or construct buckets.
    Zero dispersion produces zero weights, not the undefined zero-normalization
    result in released Alphalens 0.4.6. No positions, expirations, capital or
    calendar accounting is inferred. Caller data and row order are preserved.

    Parameters
    ----------
    data : DataFrame
        Factor observations. Pandas date/asset MultiIndex input is accepted.
    demeaned, group_adjust, equal_weight : bool
        Mean/median centering, group-neutral normalization and equal-sign sizing.
        Group adjustment alone does not imply dollar neutrality.
    factor_col, date_col, asset_col, group_col : str
        Explicit physical input names. Nonmissing groups are required when used.

    Returns
    -------
    polars.DataFrame
        Canonical date/asset/factor, optional group, weight and explicit weighting
        flags. zero_weight_policy records zero exposure for no signal. Gross
        exposure is one when any signal remains, otherwise zero.
    """
    _weight_flags(demeaned=demeaned, group_adjust=group_adjust, equal_weight=equal_weight)
    values = _signal_frame(data)
    _validate_observation_keys(values, list(dict.fromkeys([date_col, asset_col])), "factor weights")
    if factor_col not in values.columns:
        raise pl.exceptions.ColumnNotFoundError(f"factor column {factor_col!r} was not found")
    if not values[factor_col].dtype.is_numeric():
        raise TypeError("factor weights require numeric factors")
    if not values[factor_col].cast(pl.Float64).is_finite().fill_null(False).all():
        raise ValueError("factor weights require finite factors; prepare the sample explicitly")
    if group_adjust:
        _validate_observation_keys(values, [group_col], "factor weight groups", unique=False)
    has_group = group_col in values.columns
    values = values.select(
        pl.col(date_col).alias("date"),
        pl.col(asset_col).alias("asset"),
        pl.col(factor_col).cast(pl.Float64).alias("factor"),
        *([pl.col(group_col).alias("group")] if has_group else []),
    ).with_row_index("__row_order")
    parts = []
    for part in values.partition_by(
        ["date", *(["group"] if group_adjust else [])], maintain_order=True
    ):
        weights = _weight_values(part["factor"].to_numpy(), demeaned, equal_weight)
        parts.append(part.with_columns(pl.Series("weight", weights)))
    result = (
        pl.concat(parts)
        if parts
        else values.with_columns(pl.lit(None, dtype=pl.Float64).alias("weight"))
    )
    if group_adjust:
        parts = [
            part.with_columns(
                pl.Series("weight", _weight_values(part["weight"].to_numpy(), False, False))
            )
            for part in result.partition_by("date", maintain_order=True)
        ]
        if parts:
            result = pl.concat(parts)
    return (
        result.sort("__row_order")
        .drop("__row_order")
        .with_columns(
            pl.lit(demeaned).alias("demeaned"),
            pl.lit(group_adjust).alias("group_adjust"),
            pl.lit(equal_weight).alias("equal_weight"),
            pl.lit("zero").alias("zero_weight_policy"),
        )
    )
```

            compute_factor_returns

```python
compute_factor_returns(
    data,
    *,
    return_columns,
    demeaned=True,
    group_adjust=False,
    equal_weight=False,
    by_asset=False,
    factor_col="factor",
    date_col="date",
    asset_col="asset",
    group_col="group",
    date_grid=None,
)
```

        Multiply shared factor weights by supplied outcomes without reallocating.
The weight universe depends only on factors and optional groups, never on
a horizon's future availability. Nonfinite outcomes produce null contributions.
Aggregate returns sum defined contributions with a minimum of one, retaining
actual paired asset counts. All-zero weights yield zero contributions when
outcomes are finite. These are forward-horizon arithmetic returns, not a
self-financing daily wealth path or an annualized statistic.
Parameters
data : DataFrame
    Unique date/asset factors, groups and numeric supplied outcomes.
return_columns : sequence of str
    Explicit supplied selectors in output order, not inferred durations.
demeaned, group_adjust, equal_weight : bool
    See compute_factor_weights. One shared weight calculation serves every
    horizon, including those with unavailable future tails.
by_asset : bool
    Retain per-asset contributions instead of date-level sums.
factor_col, date_col, asset_col, group_col : str
    Explicit physical input names.
date_grid : DataFrame, optional
    Requested date_col keys for aggregate output, including zero-count/null
    holes. No calendar is inferred. Not accepted with by_asset=True.
Returns
polars.DataFrame
    Canonical date, optional asset/group/weight, return_column, weighted_return,
    n_obs and weighting flags. Counts concern defined contributions, not
    the original factor universe. No missing-outcome weight renormalization.

              Source code in src/ml4t/diagnostic/signal/portfolio.py
```python
164
165
166
167
168
169
170
171
172
173
174
175
176
177
178
179
180
181
182
183
184
185
186
187
188
189
190
191
192
193
194
195
196
197
198
199
200
201
202
203
204
205
206
207
208
209
210
211
212
213
214
215
216
217
218
219
220
221
222
223
224
225
226
227
228
229
230
231
232
233
234
235
236
237
238
239
240
241
242
243
244
245
246
247
248
249
250
251
252
253
254
255
256
257
258
259
260
261
262
263
264
265
266
267
268
269
270
271
272
```
```python
def compute_factor_returns(
    data: pl.DataFrame | pd.DataFrame,
    *,
    return_columns: Sequence[str],
    demeaned: bool = True,
    group_adjust: bool = False,
    equal_weight: bool = False,
    by_asset: bool = False,
    factor_col: str = "factor",
    date_col: str = "date",
    asset_col: str = "asset",
    group_col: str = "group",
    date_grid: pl.DataFrame | pd.DataFrame | None = None,
) -> pl.DataFrame:
    """Multiply shared factor weights by supplied outcomes without reallocating.

    The weight universe depends only on factors and optional groups, never on
    a horizon's future availability. Nonfinite outcomes produce null contributions.
    Aggregate returns sum defined contributions with a minimum of one, retaining
    actual paired asset counts. All-zero weights yield zero contributions when
    outcomes are finite. These are forward-horizon arithmetic returns, not a
    self-financing daily wealth path or an annualized statistic.

    Parameters
    ----------
    data : DataFrame
        Unique date/asset factors, groups and numeric supplied outcomes.
    return_columns : sequence of str
        Explicit supplied selectors in output order, not inferred durations.
    demeaned, group_adjust, equal_weight : bool
        See compute_factor_weights. One shared weight calculation serves every
        horizon, including those with unavailable future tails.
    by_asset : bool
        Retain per-asset contributions instead of date-level sums.
    factor_col, date_col, asset_col, group_col : str
        Explicit physical input names.
    date_grid : DataFrame, optional
        Requested date_col keys for aggregate output, including zero-count/null
        holes. No calendar is inferred. Not accepted with by_asset=True.

    Returns
    -------
    polars.DataFrame
        Canonical date, optional asset/group/weight, return_column, weighted_return,
        n_obs and weighting flags. Counts concern defined contributions, not
        the original factor universe. No missing-outcome weight renormalization.
    """
    _weight_flags(
        demeaned=demeaned, group_adjust=group_adjust, equal_weight=equal_weight, by_asset=by_asset
    )
    if by_asset and date_grid is not None:
        raise ValueError("date_grid is supported only for aggregate factor returns")
    values, columns = _signal_inputs(
        data, return_columns, factor_col, date_col, asset_col, group_col if group_adjust else None
    )
    weights = compute_factor_weights(
        values,
        demeaned=demeaned,
        group_adjust=group_adjust,
        equal_weight=equal_weight,
        factor_col=factor_col,
        date_col=date_col,
        asset_col=asset_col,
        group_col=group_col,
    )
    has_group = "group" in weights.columns
    output = []
    for column in columns:
        contribution = pl.Series("outcome", values[column].cast(pl.Float64)) * weights["weight"]
        part = weights.select(
            "date", "asset", *(["group"] if has_group else []), "weight"
        ).with_columns(contribution.alias("weighted_return"))
        part = part.with_columns(
            pl.when(pl.col("weighted_return").is_finite())
            .then(pl.col("weighted_return"))
            .otherwise(None)
            .alias("weighted_return")
        )
        if by_asset:
            part = part.with_columns(
                pl.col("weighted_return").is_not_null().cast(pl.UInt32).alias("n_obs")
            )
        else:
            part = part.group_by("date").agg(
                pl.col("weighted_return").count().alias("n_obs"),
                pl.when(pl.col("weighted_return").count() > 0)
                .then(pl.col("weighted_return").sum())
                .otherwise(None)
                .alias("weighted_return"),
            )
            if date_grid is not None:
                grid = _signal_frame(date_grid)
                _validate_observation_keys(grid, [date_col], "factor return grid")
                grid = grid.select(pl.col(date_col).alias("date"))
                part, grid = _align_datetime_key_resolution(part, grid, "date")
                part = grid.join(part, on="date", how="left").with_columns(
                    pl.col("n_obs").fill_null(0)
                )
            part = part.sort("date")
        output.append(
            part.with_columns(
                pl.lit(column).alias("return_column"),
                pl.lit(demeaned).alias("demeaned"),
                pl.lit(group_adjust).alias("group_adjust"),
                pl.lit(equal_weight).alias("equal_weight"),
                pl.lit("zero").alias("zero_weight_policy"),
            )
        )
    return pl.concat(output)
```

            compute_factor_cumulative_returns

```python
compute_factor_cumulative_returns(
    data,
    *,
    return_column,
    demeaned=True,
    group_adjust=False,
    equal_weight=False,
    quantiles=None,
    groups=None,
    date_grid=None,
    factor_col="factor",
    date_col="date",
    asset_col="asset",
    group_col="group",
    quantile_col="quantile",
)
```

        Compound selected factor returns in observation order, starting at one.
Select buckets/groups before the existing shared weight calculation. Reuse
compute_factor_returns without outcome-dependent weight renormalization.
Nonfinite outcomes remain unavailable contributions; a date with no defined
return has null weighted_return, zero n_obs and a flat wealth step. This
matches the existing NaN-aware cumulative-product convention, not evidence
that an unobserved return was zero. Caller inputs remain unchanged.
return_column is an exact supplied selector, not a duration or calendar.
Overlapping forward horizons compound mathematically in observation order;
this is not self-financing daily holdings, expiration or capital accounting.
Wealth starts at one; zero signal retains zero exposure. No annualization
or calendar is inferred. Optional date_grid uses compute_factor_returns'
explicit output-grid contract, including null unscored dates.
Parameters
data : DataFrame
    Unique date/asset factors, supplied outcomes and optional group/bucket
    labels. Pandas date/asset MultiIndex inputs are accepted.
return_column : str
    One exact supplied outcome column to compound.
demeaned, group_adjust, equal_weight : bool
    Shared factor-weight options, applied after selection.
quantiles, groups : sequence, optional
    Keep rows matching both selections before normalization. Empty or
    unmatched selections produce an empty path unless date_grid is supplied.
date_grid : DataFrame, optional
    Explicit date_col keys for aggregate output. No schedule inferred.
factor_col, date_col, asset_col, group_col, quantile_col : str
    Physical input column names.
Returns
polars.DataFrame
    Actual factor returns/counts/options plus wealth and explicit
    representation, missing-return policy and observed compounding clock.

              Source code in src/ml4t/diagnostic/signal/portfolio.py
```python
275
276
277
278
279
280
281
282
283
284
285
286
287
288
289
290
291
292
293
294
295
296
297
298
299
300
301
302
303
304
305
306
307
308
309
310
311
312
313
314
315
316
317
318
319
320
321
322
323
324
325
326
327
328
329
330
331
332
333
334
335
336
337
338
339
340
341
342
343
344
345
346
347
348
349
350
351
352
353
```
```python
def compute_factor_cumulative_returns(
    data: pl.DataFrame | pd.DataFrame,
    *,
    return_column: str,
    demeaned: bool = True,
    group_adjust: bool = False,
    equal_weight: bool = False,
    quantiles: Sequence[int] | None = None,
    groups: Sequence[str] | None = None,
    date_grid: pl.DataFrame | pd.DataFrame | None = None,
    factor_col: str = "factor",
    date_col: str = "date",
    asset_col: str = "asset",
    group_col: str = "group",
    quantile_col: str = "quantile",
) -> pl.DataFrame:
    """Compound selected factor returns in observation order, starting at one.

    Select buckets/groups before the existing shared weight calculation. Reuse
    compute_factor_returns without outcome-dependent weight renormalization.
    Nonfinite outcomes remain unavailable contributions; a date with no defined
    return has null weighted_return, zero n_obs and a flat wealth step. This
    matches the existing NaN-aware cumulative-product convention, not evidence
    that an unobserved return was zero. Caller inputs remain unchanged.

    return_column is an exact supplied selector, not a duration or calendar.
    Overlapping forward horizons compound mathematically in observation order;
    this is not self-financing daily holdings, expiration or capital accounting.
    Wealth starts at one; zero signal retains zero exposure. No annualization
    or calendar is inferred. Optional date_grid uses compute_factor_returns'
    explicit output-grid contract, including null unscored dates.

    Parameters
    ----------
    data : DataFrame
        Unique date/asset factors, supplied outcomes and optional group/bucket
        labels. Pandas date/asset MultiIndex inputs are accepted.
    return_column : str
        One exact supplied outcome column to compound.
    demeaned, group_adjust, equal_weight : bool
        Shared factor-weight options, applied after selection.
    quantiles, groups : sequence, optional
        Keep rows matching both selections before normalization. Empty or
        unmatched selections produce an empty path unless date_grid is supplied.
    date_grid : DataFrame, optional
        Explicit date_col keys for aggregate output. No schedule inferred.
    factor_col, date_col, asset_col, group_col, quantile_col : str
        Physical input column names.

    Returns
    -------
    polars.DataFrame
        Actual factor returns/counts/options plus wealth and explicit
        representation, missing-return policy and observed compounding clock.
    """
    from ml4t.diagnostic.evaluation.portfolio_analysis.metrics import _safe_cumprod

    if not isinstance(return_column, str) or not return_column:
        raise ValueError("return_column must name one supplied return column")
    values = _select_factor_sample(_signal_frame(data), quantiles, groups, quantile_col, group_col)
    returns = compute_factor_returns(
        values,
        return_columns=[return_column],
        demeaned=demeaned,
        group_adjust=group_adjust,
        equal_weight=equal_weight,
        date_grid=date_grid,
        factor_col=factor_col,
        date_col=date_col,
        asset_col=asset_col,
        group_col=group_col,
    )
    wealth = _safe_cumprod(1 + returns["weighted_return"].to_numpy())
    return returns.with_columns(
        pl.Series("wealth", wealth),
        pl.lit("wealth").alias("representation"),
        pl.lit("observed" if date_grid is None else "explicit_grid").alias("compounding_clock"),
        pl.lit("flat_wealth").alias("missing_return_policy"),
    )
```

            compute_factor_alpha_beta

```python
compute_factor_alpha_beta(
    data,
    *,
    return_columns,
    annualization_factors,
    returns=None,
    demeaned=True,
    group_adjust=False,
    equal_weight=False,
    factor_col="factor",
    date_col="date",
    asset_col="asset",
    group_col="group",
)
```

        Regress dated factor returns on equal-asset same-universe returns.
Reuse compute_factor_returns for all weighting options. The benchmark is
the finite arithmetic asset mean of each supplied horizon in data, not
an external market index or group-neutral benchmark. Missing future outcomes
do not change weights. With returns supplied, use its unique date grid
and wide horizon columns (or one indexed Pandas Series), align by date and
ignore weighting options. Set factor_col=None when only supplied portfolio
returns and universe outcomes are available; no unused score is required.
Unmatched dates remain visible with zero benchmark
counts and null benchmark returns. Inputs are never mutated.
annualization_factors must explicitly name each selected return column
with a positive finite scale. Annual alpha is (1+intercept)**scale-1;
beta is dimensionless. For the legacy fixed252-day convention use252 for1D
and50.4 for5D, only when those durations are explicitly known. Column labels
alone establish neither duration nor calendar. Generic alpha_beta keeps
its existing linear annualization and defaults.
Regress only finite paired portfolio/benchmark dates using the existing OLS
kernel in unit-max-absolute coordinates, then restore coefficient units.
Rank/condition diagnostics describe that scaled design, as recorded in
fit_coordinate_policy. Finite mean overflow uses the shared stable sample
statistics without dropping dates. Fewer than two pairs or constant benchmark yields null coefficients
with a status. Unlike released Alphalens0.4.6, all-missing portfolio dates
stay null rather than zero, and a constant-zero benchmark does not invent
identified beta0. Zero signal uses the existing explicit zero-exposure policy.
Negative gross intercepts and overflowing compound alpha are unavailable,
with a separate annualization status; finite period alpha/beta are retained.
This computes no t-statistic, wealth path, holdings or report panels.

              Source code in src/ml4t/diagnostic/signal/factor_regression.py
```python
222
223
224
225
226
227
228
229
230
231
232
233
234
235
236
237
238
239
240
241
242
243
244
245
246
247
248
249
250
251
252
253
254
255
256
257
258
259
260
261
262
263
264
265
266
267
268
269
270
271
272
273
274
275
276
277
278
279
280
281
282
283
284
285
286
287
288
289
290
291
292
293
294
295
296
297
298
299
300
301
302
303
304
305
306
307
308
309
310
311
312
313
314
315
316
317
318
319
320
321
322
323
324
325
326
327
328
329
330
331
332
333
334
335
336
337
338
339
340
341
342
343
344
345
346
347
348
349
350
351
352
353
354
355
356
357
358
359
360
361
362
363
364
365
366
367
368
369
370
371
372
373
374
```
```python
def compute_factor_alpha_beta(
    data: pl.DataFrame | pd.DataFrame,
    *,
    return_columns: Sequence[str],
    annualization_factors: Mapping[str, float],
    returns: pl.DataFrame | pd.DataFrame | pd.Series | None = None,
    demeaned: bool = True,
    group_adjust: bool = False,
    equal_weight: bool = False,
    factor_col: str | None = "factor",
    date_col: str = "date",
    asset_col: str = "asset",
    group_col: str = "group",
) -> FactorAlphaBetaResult:
    """Regress dated factor returns on equal-asset same-universe returns.

    Reuse ``compute_factor_returns`` for all weighting options. The benchmark is
    the finite arithmetic asset mean of each supplied horizon in ``data``, not
    an external market index or group-neutral benchmark. Missing future outcomes
    do not change weights. With ``returns`` supplied, use its unique date grid
    and wide horizon columns (or one indexed Pandas Series), align by date and
    ignore weighting options. Set ``factor_col=None`` when only supplied portfolio
    returns and universe outcomes are available; no unused score is required.
    Unmatched dates remain visible with zero benchmark
    counts and null benchmark returns. Inputs are never mutated.

    ``annualization_factors`` must explicitly name each selected return column
    with a positive finite scale. Annual alpha is ``(1+intercept)**scale-1``;
    beta is dimensionless. For the legacy fixed252-day convention use252 for1D
    and50.4 for5D, only when those durations are explicitly known. Column labels
    alone establish neither duration nor calendar. Generic ``alpha_beta`` keeps
    its existing linear annualization and defaults.

    Regress only finite paired portfolio/benchmark dates using the existing OLS
    kernel in unit-max-absolute coordinates, then restore coefficient units.
    Rank/condition diagnostics describe that scaled design, as recorded in
    fit_coordinate_policy. Finite mean overflow uses the shared stable sample
    statistics without dropping dates. Fewer than two pairs or constant benchmark yields null coefficients
    with a status. Unlike released Alphalens0.4.6, all-missing portfolio dates
    stay null rather than zero, and a constant-zero benchmark does not invent
    identified beta0. Zero signal uses the existing explicit zero-exposure policy.
    Negative gross intercepts and overflowing compound alpha are unavailable,
    with a separate annualization status; finite period alpha/beta are retained.
    This computes no t-statistic, wealth path, holdings or report panels.
    """
    _weight_flags(demeaned=demeaned, group_adjust=group_adjust, equal_weight=equal_weight)
    if returns is None and factor_col is None:
        raise ValueError("factor_col is required when factor returns are not supplied")
    values, columns = _signal_inputs(
        data,
        return_columns,
        factor_col,
        date_col,
        asset_col,
        group_col if group_adjust and returns is None else None,
    )
    if not isinstance(annualization_factors, Mapping) or set(annualization_factors) != set(columns):
        raise ValueError("annualization_factors must name exactly the selected return columns")
    scales = {}
    for column in columns:
        value = annualization_factors[column]
        if isinstance(value, bool | np.bool_) or not isinstance(value, Real):
            raise ValueError("annualization_factors must contain positive finite numbers")
        try:
            scale = float(value)
        except (OverflowError, ValueError) as error:
            raise ValueError(
                "annualization_factors must contain positive finite numbers"
            ) from error
        if not np.isfinite(scale) or scale <= 0:
            raise ValueError("annualization_factors must contain positive finite Float64 numbers")
        scales[column] = scale
    if returns is None:
        portfolio = compute_factor_returns(
            values,
            return_columns=columns,
            demeaned=demeaned,
            group_adjust=group_adjust,
            equal_weight=equal_weight,
            factor_col=factor_col,
            date_col=date_col,
            asset_col=asset_col,
            group_col=group_col,
        ).rename({"weighted_return": "portfolio_return", "n_obs": "n_portfolio"})
    else:
        portfolio = _provided_returns(returns, columns, date_col)
    statistics, observations = [], []
    for column in columns:
        benchmark = _universe_means(values, column, date_col)
        if returns is None:
            part = portfolio.filter(pl.col("return_column") == column).select(
                "date", "portfolio_return", "n_portfolio"
            )
        else:
            part = portfolio.select(
                "date",
                pl.when(pl.col(column).cast(pl.Float64).is_finite())
                .then(pl.col(column).cast(pl.Float64))
                .otherwise(None)
                .alias("portfolio_return"),
            ).with_columns(
                pl.col("portfolio_return").is_not_null().cast(pl.UInt32).alias("n_portfolio")
            )
        part, benchmark = _align_datetime_key_resolution(part, benchmark, "date")
        if part.schema["date"] != benchmark.schema["date"]:
            raise ValueError(
                "provided factor returns and input dates require matching types/timezones"
            )
        part = (
            part.join(benchmark, on="date", how="left")
            .sort("date")
            .with_columns(pl.col("n_universe").fill_null(0), pl.lit(column).alias("return_column"))
        )
        row, sample = _fit(part, scales[column])
        row["return_column"] = column
        statistics.append(row)
        observations.append(sample)
    stats = pl.DataFrame(
        statistics,
        schema_overrides=dict.fromkeys(
            [
                "annualization_factor",
                "alpha_per_period",
                "annual_alpha",
                "beta",
                "design_condition_number",
            ],
            pl.Float64,
        ),
    )
    metadata = {
        "return_columns": columns,
        "annualization": "explicit_compounded_intercept",
        "benchmark": "equal_asset_mean_of_same_supplied_universe",
        "sample_policy": "finite_joint_dates_no_missing_outcome_weight_reallocation",
        "portfolio_source": "provided" if returns is not None else "factor_weights",
        "weight_options": None
        if returns is not None
        else {
            "demeaned": bool(demeaned),
            "group_adjust": bool(group_adjust),
            "equal_weight": bool(equal_weight),
        },
        "n_portfolio_units": "finite supplied dates"
        if returns is not None
        else "finite weighted asset contributions",
        "zero_weight_policy": "zero",
    }
    return FactorAlphaBetaResult(
        stats.write_ipc(None).getvalue(),
        pl.concat(observations).write_ipc(None).getvalue(),
        json.dumps(metadata, allow_nan=False),
    )
```

            compute_ic_summary

```python
compute_ic_summary(ic_series)
```

        Compute summary statistics for an IC series.
Parameters
ic_series : list[float]
    IC values over time.
Returns
dict[str, float]
    mean, std, t_stat, p_value, pct_positive

              Source code in src/ml4t/diagnostic/signal/signal_ic.py
```python
254
255
256
257
258
259
260
261
262
263
264
265
266
267
268
269
270
271
272
273
274
275
276
```
```python
def compute_ic_summary(
    ic_series: list[float],
) -> dict[str, float]:
    """Compute summary statistics for an IC series.

    Parameters
    ----------
    ic_series : list[float]
        IC values over time.

    Returns
    -------
    dict[str, float]
        mean, std, t_stat, p_value, pct_positive
    """
    summary = compute_ic_summary_stats(ic_series)
    return {
        "mean": float(summary["mean_ic"]),
        "std": float(summary["std_ic"]),
        "t_stat": float(summary["t_stat"]),
        "p_value": float(summary["p_value"]),
        "pct_positive": float(summary["pct_positive"]),
    }
```

            compute_quantile_returns

```python
compute_quantile_returns(
    data, period, n_quantiles, quantile_col="quantile"
)
```

        Compute mean forward returns by quantile.
Parameters
data : pl.DataFrame
    Data with quantile and forward return columns.
period : int
    Forward return period in days.
n_quantiles : int
    Number of quantiles.
quantile_col : str, default "quantile"
    Quantile column name.
Returns
dict[int, float]
    Mean return by quantile (1 = lowest factor).

              Source code in src/ml4t/diagnostic/signal/quantile.py
```python
453
454
455
456
457
458
459
460
461
462
463
464
465
466
467
468
469
470
471
472
473
474
475
476
477
478
479
```
```python
def compute_quantile_returns(
    data: pl.DataFrame,
    period: int,
    n_quantiles: int,
    quantile_col: str = "quantile",
) -> dict[int, float]:
    """Compute mean forward returns by quantile.

    Parameters
    ----------
    data : pl.DataFrame
        Data with quantile and forward return columns.
    period : int
        Forward return period in days.
    n_quantiles : int
        Number of quantiles.
    quantile_col : str, default "quantile"
        Quantile column name.

    Returns
    -------
    dict[int, float]
        Mean return by quantile (1 = lowest factor).
    """
    means, _ = _compute_quantile_return_statistics(data, period, n_quantiles, quantile_col)

    return means
```

            compute_quantile_statistics

```python
compute_quantile_statistics(
    data,
    *,
    return_columns,
    by_date=False,
    by_group=False,
    demeaned=True,
    group_adjust=False,
    factor_col="factor",
    date_col="date",
    asset_col="asset",
    quantile_col="quantile",
    group_col="group",
)
```

        Inspect date/bucket return statistics or equal-date mean statistics.
Buckets and outcomes are supplied, not constructed. With by_date=True,
finite factor/outcome pairs within each date/bucket define the mean,
sample standard deviation and standard error. Otherwise the same sample
reduction operates on defined daily means, giving dates equal weight.
n_obs counts assets or dates as identified by sample_unit, never pooled
asset-date rows. Singleton samples have a defined mean but null sample
dispersion/error. Empty observed samples retain zero counts and null means.
Across-date group summaries retain observed group/bucket label combinations
even when a combination has no defined dates. Horizon order follows the
explicit return_columns, not alphabetical labels.
With factor_col=None, already supplied buckets select the observations;
no score column is required or used to remove known outcomes. Each outcome
retains its own finite sample. The default still requires finite score pairs.
Group adjustment takes precedence over date demeaning. This uses the same
paired outcome transform as grouped IC. Factors, buckets and callers are
unchanged; group-relative buckets do not imply adjusted returns.
Parameters
data : DataFrame
    Unique date/asset rows. Pandas MultiIndex input is accepted.
return_columns : sequence of str
    Explicit supplied outcomes, not inferred duration labels.
by_date, by_group : bool
    Retain date and/or group dimensions. Defaults aggregate daily means.
demeaned, group_adjust : bool
    Subtract date or date/group paired return means. Defaults demean dates.
factor_col : str or None
    Score column used for finite-pair eligibility, or None for supplied buckets.
date_col, asset_col, quantile_col, group_col : str
    Explicit physical input names. Buckets must be positive integer labels;
    they need not be contiguous or present on every date.
Returns
polars.DataFrame
    Canonical optional date/group, quantile, return_column, mean, std,
    standard_error, n_obs, sample_unit and return_adjustment columns.
    Raw observations remain inspectable in the supplied/owned input;
    adjusted observations are exposed by demean_signal_returns.

              Source code in src/ml4t/diagnostic/signal/quantile.py
```python
137
138
139
140
141
142
143
144
145
146
147
148
149
150
151
152
153
154
155
156
157
158
159
160
161
162
163
164
165
166
167
168
169
170
171
172
173
174
175
176
177
178
179
180
181
182
183
184
185
186
187
188
189
190
191
192
193
194
195
196
197
198
199
200
201
202
203
204
205
206
207
208
209
210
211
212
213
214
215
216
217
218
219
220
221
222
223
224
225
226
227
228
229
230
231
232
233
234
235
236
237
238
239
240
241
242
243
244
245
246
247
248
249
250
251
252
253
254
255
256
257
258
259
260
261
262
263
264
265
266
267
268
269
270
271
272
273
274
275
276
277
278
279
280
281
282
283
284
285
286
287
288
289
290
291
292
293
294
295
296
297
298
299
```
```python
def compute_quantile_statistics(
    data: pl.DataFrame | pd.DataFrame,
    *,
    return_columns: Sequence[str],
    by_date: bool = False,
    by_group: bool = False,
    demeaned: bool = True,
    group_adjust: bool = False,
    factor_col: str | None = "factor",
    date_col: str = "date",
    asset_col: str = "asset",
    quantile_col: str = "quantile",
    group_col: str = "group",
) -> pl.DataFrame:
    """Inspect date/bucket return statistics or equal-date mean statistics.

    Buckets and outcomes are supplied, not constructed. With by_date=True,
    finite factor/outcome pairs within each date/bucket define the mean,
    sample standard deviation and standard error. Otherwise the same sample
    reduction operates on defined daily means, giving dates equal weight.
    n_obs counts assets or dates as identified by sample_unit, never pooled
    asset-date rows. Singleton samples have a defined mean but null sample
    dispersion/error. Empty observed samples retain zero counts and null means.
    Across-date group summaries retain observed group/bucket label combinations
    even when a combination has no defined dates. Horizon order follows the
    explicit return_columns, not alphabetical labels.

    With factor_col=None, already supplied buckets select the observations;
    no score column is required or used to remove known outcomes. Each outcome
    retains its own finite sample. The default still requires finite score pairs.

    Group adjustment takes precedence over date demeaning. This uses the same
    paired outcome transform as grouped IC. Factors, buckets and callers are
    unchanged; group-relative buckets do not imply adjusted returns.

    Parameters
    ----------
    data : DataFrame
        Unique date/asset rows. Pandas MultiIndex input is accepted.
    return_columns : sequence of str
        Explicit supplied outcomes, not inferred duration labels.
    by_date, by_group : bool
        Retain date and/or group dimensions. Defaults aggregate daily means.
    demeaned, group_adjust : bool
        Subtract date or date/group paired return means. Defaults demean dates.
    factor_col : str or None
        Score column used for finite-pair eligibility, or None for supplied buckets.
    date_col, asset_col, quantile_col, group_col : str
        Explicit physical input names. Buckets must be positive integer labels;
        they need not be contiguous or present on every date.

    Returns
    -------
    polars.DataFrame
        Canonical optional date/group, quantile, return_column, mean, std,
        standard_error, n_obs, sample_unit and return_adjustment columns.
        Raw observations remain inspectable in the supplied/owned input;
        adjusted observations are exposed by demean_signal_returns.
    """
    for name, value in [
        ("by_date", by_date),
        ("by_group", by_group),
        ("demeaned", demeaned),
        ("group_adjust", group_adjust),
    ]:
        if not isinstance(value, bool | np.bool_):
            raise ValueError(f"{name} must be boolean")
    if factor_col is None:
        data = _signal_frame(data)
        factor_col = "__quantile_eligibility"
        while factor_col in data.columns:
            factor_col += "_"
        data = data.with_columns(pl.lit(1.0).alias(factor_col))
    values, columns = _signal_inputs(
        data,
        return_columns,
        factor_col,
        date_col,
        asset_col,
        group_col if group_adjust or by_group else None,
    )
    _validate_observation_keys(values, [quantile_col], "signal buckets", unique=False)
    if not values[quantile_col].dtype.is_numeric():
        raise TypeError("signal buckets must contain numeric integer labels")
    buckets = values[quantile_col].cast(pl.Float64)
    if not (buckets.is_finite() & (buckets >= 1) & (buckets == buckets.floor())).all():
        raise ValueError("signal buckets must contain positive integer labels")
    if quantile_col in columns:
        raise ValueError("return columns must be distinct from the bucket column")
    outcomes = [f"__return_{index}" for index in range(len(columns))]
    values = values.select(
        pl.col(date_col).alias("date"),
        pl.col(asset_col).alias("asset"),
        pl.col(factor_col).alias("factor"),
        pl.col(quantile_col).alias("quantile"),
        *[pl.col(column).alias(alias) for column, alias in zip(columns, outcomes, strict=True)],
        *([pl.col(group_col).alias("group")] if group_adjust or by_group else []),
    )
    if group_adjust or demeaned:
        values = _paired_demean(
            values, outcomes, "factor", "date", "group" if group_adjust else None
        )
    keys = ["date", *(["group"] if by_group else []), "quantile"]
    parts = []
    for part in values.partition_by(keys, maintain_order=True):
        identity = part.select(keys).head(1)
        for column, label in zip(outcomes, columns, strict=True):
            returns = part.filter(pl.col("factor").is_finite() & pl.col(column).is_finite())[
                column
            ].to_numpy()
            parts.append(
                _quantile_stat_frame(
                    identity.with_columns(pl.lit(label).alias("return_column")), returns
                )
            )
    dimensions = {key: values.schema[key] for key in keys}
    schema = {
        **dimensions,
        "return_column": pl.String,
        "mean": pl.Float64,
        "std": pl.Float64,
        "standard_error": pl.Float64,
        "n_obs": pl.UInt32,
    }
    result = pl.concat(parts) if parts else pl.DataFrame(schema=schema)
    if not by_date:
        summary_keys = [key for key in keys if key != "date"] + ["return_column"]
        parts = []
        for part in result.partition_by(summary_keys, maintain_order=True):
            identity = part.select(summary_keys).head(1)
            parts.append(
                _quantile_stat_frame(
                    identity, part.filter(pl.col("mean").is_finite())["mean"].to_numpy()
                )
            )
        result = (
            pl.concat(parts)
            if parts
            else pl.DataFrame(schema={key: value for key, value in schema.items() if key != "date"})
        )
        if by_group:
            grid = (
                values.select("group")
                .unique()
                .join(values.select("quantile").unique(), how="cross")
            )
            grid = grid.join(pl.DataFrame({"return_column": columns}), how="cross")
            result = grid.join(result, on=summary_keys, how="left").with_columns(
                pl.col("n_obs").fill_null(0)
            )
    return (
        result.with_columns(
            pl.lit("asset" if by_date else "date").alias("sample_unit"),
            pl.lit(
                "date_group_mean" if group_adjust else "date_mean" if demeaned else "none"
            ).alias("return_adjustment"),
            pl.col("return_column")
            .replace_strict({column: index for index, column in enumerate(columns)})
            .alias("__horizon_order"),
        )
        .sort(["__horizon_order", *[key for key in keys if by_date or key != "date"]])
        .drop("__horizon_order")
    )
```

            compute_quantile_spread

```python
compute_quantile_spread(
    statistics,
    *,
    upper_quantile,
    lower_quantile,
    include_standard_error=True,
)
```

        Subtract arbitrary bucket means from canonical quantile statistics.
Consume compute_quantile_statistics output without re-estimating samples.
Retain optional date/group keys, each leg's mean/error/count, sample unit
and adjustment. Missing counterpart legs remain null. Standard error uses
hypot(upper_error, lower_error), the independent-error propagation used by
Alphalens, even when the same bucket is selected twice. This is not a
covariance-aware estimate or the existing pooled two-sample Student test.
The raw difference represents +1 upper / -1 lower exposure (gross two),
not a unit-gross portfolio return. Return-column labels retain their input
order and are not interpreted as durations. Empty statistics retain an
empty typed output; absent requested buckets in a nonempty input fail.
Neither caller-owned Pandas/Polars statistics nor prepared panels change.

              Source code in src/ml4t/diagnostic/signal/quantile.py
```python
317
318
319
320
321
322
323
324
325
326
327
328
329
330
331
332
333
334
335
336
337
338
339
340
341
342
343
344
345
346
347
348
349
350
351
352
353
354
355
356
357
358
359
360
361
362
363
364
365
366
367
368
369
370
371
372
373
374
375
376
377
378
379
380
381
382
383
384
385
386
387
388
389
390
391
392
393
394
395
396
397
398
399
400
401
402
403
404
405
406
407
408
409
410
411
412
413
```
```python
def compute_quantile_spread(
    statistics: pl.DataFrame | pd.DataFrame,
    *,
    upper_quantile: int,
    lower_quantile: int,
    include_standard_error: bool = True,
) -> pl.DataFrame:
    """Subtract arbitrary bucket means from canonical quantile statistics.

    Consume compute_quantile_statistics output without re-estimating samples.
    Retain optional date/group keys, each leg's mean/error/count, sample unit
    and adjustment. Missing counterpart legs remain null. Standard error uses
    hypot(upper_error, lower_error), the independent-error propagation used by
    Alphalens, even when the same bucket is selected twice. This is not a
    covariance-aware estimate or the existing pooled two-sample Student test.

    The raw difference represents +1 upper / -1 lower exposure (gross two),
    not a unit-gross portfolio return. Return-column labels retain their input
    order and are not interpreted as durations. Empty statistics retain an
    empty typed output; absent requested buckets in a nonempty input fail.
    Neither caller-owned Pandas/Polars statistics nor prepared panels change.
    """
    upper = positive_count(upper_quantile, "upper_quantile")
    lower = positive_count(lower_quantile, "lower_quantile")
    if not isinstance(include_standard_error, bool | np.bool_):
        raise ValueError("include_standard_error must be boolean")
    values = _signal_frame(statistics)
    dimensions = [name for name in ["date", "group"] if name in values.columns]
    keys = [*dimensions, "return_column", "sample_unit", "return_adjustment"]
    _validate_observation_keys(values, [*keys, "quantile"], "quantile statistics")
    for name in [
        "quantile",
        "mean",
        "n_obs",
        *(["standard_error"] if include_standard_error else []),
    ]:
        if name not in values.columns:
            raise ValueError(f"quantile statistics is missing {name}")
        if not (values[name].dtype.is_numeric() or values[name].dtype == pl.Null):
            raise TypeError(f"quantile statistics {name} must be numeric")
    buckets = values["quantile"].cast(pl.Float64)
    if not ((buckets >= 1) & (buckets == buckets.floor()) & buckets.is_finite()).all():
        raise ValueError("quantile statistics buckets must be positive integer labels")
    counts = values["n_obs"].cast(pl.Float64)
    if (
        counts.null_count()
        or not ((counts >= 0) & (counts == counts.floor()) & counts.is_finite()).all()
    ):
        raise ValueError("quantile statistics n_obs must be nonmissing nonnegative integer counts")
    expected_unit = "asset" if "date" in dimensions else "date"
    if not (values["sample_unit"] == expected_unit).all():
        raise ValueError("quantile statistics sample_unit must agree with date dimensions")
    if not values["return_adjustment"].is_in(["none", "date_mean", "date_group_mean"]).all():
        raise ValueError("quantile statistics return_adjustment is not supported")
    if values.height and not {upper, lower}.issubset(set(buckets.to_list())):
        raise ValueError("requested quantile bucket is absent from statistics")
    leg_columns = ["mean", "n_obs"]
    if "standard_error" in values.columns:
        leg_columns.append("standard_error")
    legs = [
        values.filter(pl.col("quantile") == bucket).select(
            *keys,
            *[pl.col(name).alias(f"{side}_{name}") for name in leg_columns],
            *(
                []
                if "standard_error" in leg_columns
                else [pl.lit(None, dtype=pl.Float64).alias(f"{side}_standard_error")]
            ),
        )
        for side, bucket in [("upper", upper), ("lower", lower)]
    ]
    result = legs[0].join(legs[1], on=keys, how="full", coalesce=True)
    spread, error = _quantile_mean_spread(
        result["upper_mean"].cast(pl.Float64).to_numpy(),
        result["lower_mean"].cast(pl.Float64).to_numpy(),
        result["upper_standard_error"].cast(pl.Float64).to_numpy()
        if include_standard_error
        else None,
        result["lower_standard_error"].cast(pl.Float64).to_numpy()
        if include_standard_error
        else None,
    )
    order = (
        values.select("return_column").unique(maintain_order=True).with_row_index("__horizon_order")
    )
    return (
        result.with_columns(
            pl.Series("spread", spread).fill_nan(None),
            pl.Series("standard_error", error).fill_nan(None),
            pl.lit(upper).alias("upper_quantile"),
            pl.lit(lower).alias("lower_quantile"),
            pl.lit("long_upper_short_lower_unit_each").alias("exposure_convention"),
        )
        .join(order, on="return_column", how="left")
        .sort(["__horizon_order", *dimensions])
        .drop("__horizon_order")
    )
```

            compute_quantile_turnover

```python
compute_quantile_turnover(
    data,
    *,
    lags=(1,),
    quantiles=None,
    date_grid=None,
    date_col="date",
    asset_col="asset",
    quantile_col="quantile",
)
```

        Inspect dated entrants/current-membership turnover for explicit row lags.
Reuse the native scalar helper's membership calculation, with Alphalens's
entrants/current-membership denominator. The scalar compute_turnover still
uses the larger membership and means over defined pairs within each bucket.
Default clocks are sorted observed dates. A supplied unique date grid must
cover every observed date and defines lag positions, including missing
observations. No holiday, calendar, duration or replacement date is inferred.
Requested lag/bucket order is preserved. Missing bucket labels are excluded
from membership but retain their observed dates/universe sizes. Empty buckets
and insufficient history have null rates/overlap/entrants, not zero turnover.
Inputs require unique nonmissing date/asset keys and numeric positive integer
bucket labels. Pandas MultiIndex tables and physical column selectors are
accepted. Labels need not be contiguous; explicitly requested absent buckets
remain unavailable. An owned cleaned-empty input retains a typed empty table,
or, with explicit bucket selection, unavailable observations on the supplied
grid. Caller inputs stay unchanged.
Returns canonical date, quantile, lag, turnover, per-leg membership/universe
counts, overlap/entrants, status, method and explicit clock/lag-unit metadata.

              Source code in src/ml4t/diagnostic/signal/turnover.py
```python
280
281
282
283
284
285
286
287
288
289
290
291
292
293
294
295
296
297
298
299
300
301
302
303
304
305
306
307
308
309
310
311
312
313
314
315
316
317
318
319
320
321
```
```python
def compute_quantile_turnover(
    data: pl.DataFrame | pd.DataFrame,
    *,
    lags: Sequence[int] = (1,),
    quantiles: Sequence[int] | None = None,
    date_grid: pl.DataFrame | pd.DataFrame | None = None,
    date_col: str = "date",
    asset_col: str = "asset",
    quantile_col: str = "quantile",
) -> pl.DataFrame:
    """Inspect dated entrants/current-membership turnover for explicit row lags.

    Reuse the native scalar helper's membership calculation, with Alphalens's
    entrants/current-membership denominator. The scalar compute_turnover still
    uses the larger membership and means over defined pairs within each bucket.

    Default clocks are sorted observed dates. A supplied unique date grid must
    cover every observed date and defines lag positions, including missing
    observations. No holiday, calendar, duration or replacement date is inferred.
    Requested lag/bucket order is preserved. Missing bucket labels are excluded
    from membership but retain their observed dates/universe sizes. Empty buckets
    and insufficient history have null rates/overlap/entrants, not zero turnover.

    Inputs require unique nonmissing date/asset keys and numeric positive integer
    bucket labels. Pandas MultiIndex tables and physical column selectors are
    accepted. Labels need not be contiguous; explicitly requested absent buckets
    remain unavailable. An owned cleaned-empty input retains a typed empty table,
    or, with explicit bucket selection, unavailable observations on the supplied
    grid. Caller inputs stay unchanged.

    Returns canonical date, quantile, lag, turnover, per-leg membership/universe
    counts, overlap/entrants, status, method and explicit clock/lag-unit metadata.
    """
    return _quantile_turnover(
        data,
        lags=_positive_selection(lags, "lags"),
        quantiles=quantiles,
        date_grid=date_grid,
        date_col=date_col,
        asset_col=asset_col,
        quantile_col=quantile_col,
    )
```

            compute_rank_autocorrelation

```python
compute_rank_autocorrelation(
    data,
    *,
    lags=(1,),
    min_obs=2,
    date_grid=None,
    date_col="date",
    asset_col="asset",
    factor_col="factor",
)
```

        Correlate full-date average factor ranks before intersecting assets.
Rank each date's nonmissing factors, then compute Pearson correlation on
common ranked assets. Null/NaN factors are unrankable; infinities retain
their ordered extreme ranks. Future return columns never select this sample.
Owned panels use their already-cleaned common sample. Raw inputs require
unique nonmissing date/asset keys and numeric factors and remain unchanged.
Positive lags count sorted observations, or positions in a supplied unique
grid covering all observed dates in the same timezone. Missing grid dates
are retained, not replaced. No session/calendar/duration is inferred.
Return date/lag, autocorrelation, paired count n_obs, rankable counts
n_current/n_previous, raw universe sizes, status and method/clock metadata.
Insufficient history, fewer than min_obs common assets or constant paired
ranks yield null, never zero. min_obs must be at least two. This differs
from compute_autocorrelation's paired-sample Spearman and scalar averaging;
that existing route and its default minimum of ten remain unchanged.

              Source code in src/ml4t/diagnostic/signal/turnover.py
```python
146
147
148
149
150
151
152
153
154
155
156
157
158
159
160
161
162
163
164
165
166
167
168
169
170
171
172
173
174
175
176
177
178
179
180
181
182
183
```
```python
def compute_rank_autocorrelation(
    data: pl.DataFrame | pd.DataFrame,
    *,
    lags: Sequence[int] = (1,),
    min_obs: int = 2,
    date_grid: pl.DataFrame | pd.DataFrame | None = None,
    date_col: str = "date",
    asset_col: str = "asset",
    factor_col: str = "factor",
) -> pl.DataFrame:
    """Correlate full-date average factor ranks before intersecting assets.

    Rank each date's nonmissing factors, then compute Pearson correlation on
    common ranked assets. Null/NaN factors are unrankable; infinities retain
    their ordered extreme ranks. Future return columns never select this sample.
    Owned panels use their already-cleaned common sample. Raw inputs require
    unique nonmissing date/asset keys and numeric factors and remain unchanged.

    Positive lags count sorted observations, or positions in a supplied unique
    grid covering all observed dates in the same timezone. Missing grid dates
    are retained, not replaced. No session/calendar/duration is inferred.

    Return date/lag, autocorrelation, paired count n_obs, rankable counts
    n_current/n_previous, raw universe sizes, status and method/clock metadata.
    Insufficient history, fewer than min_obs common assets or constant paired
    ranks yield null, never zero. min_obs must be at least two. This differs
    from compute_autocorrelation's paired-sample Spearman and scalar averaging;
    that existing route and its default minimum of ten remain unchanged.
    """
    return _rank_autocorrelation(
        data,
        lags=_positive_selection(lags, "lags"),
        min_obs=min_obs,
        date_grid=date_grid,
        date_col=date_col,
        asset_col=asset_col,
        factor_col=factor_col,
    )
```

            compute_spread

```python
compute_spread(
    data,
    period,
    n_quantiles,
    quantile_col="quantile",
    *,
    upper_quantile=None,
    lower_quantile=1,
)
```

        Compute long-short spread and statistics.
Parameters
data : pl.DataFrame
    Data with quantile and forward return columns.
period : int or str
    Integer-day convenience or exact supplied return-column selector.
n_quantiles : int
    Number of quantiles.
quantile_col : str, default "quantile"
    Quantile column name.
upper_quantile, lower_quantile : int, optional
    Actual bucket IDs for the two legs. Upper defaults to n_quantiles.
Returns
dict[str, float]
    spread, t_stat, p_value

              Source code in src/ml4t/diagnostic/signal/quantile.py
```python
482
483
484
485
486
487
488
489
490
491
492
493
494
495
496
497
498
499
500
501
502
503
504
505
506
507
508
509
510
511
512
513
514
515
516
517
518
519
520
521
522
523
524
525
526
527
528
529
530
531
532
533
534
535
536
537
538
539
540
541
542
543
544
545
546
547
548
549
```
```python
def compute_spread(
    data: pl.DataFrame,
    period: int | str,
    n_quantiles: int,
    quantile_col: str = "quantile",
    *,
    upper_quantile: int | None = None,
    lower_quantile: int = 1,
) -> dict[str, float]:
    """Compute long-short spread and statistics.

    Parameters
    ----------
    data : pl.DataFrame
        Data with quantile and forward return columns.
    period : int or str
        Integer-day convenience or exact supplied return-column selector.
    n_quantiles : int
        Number of quantiles.
    quantile_col : str, default "quantile"
        Quantile column name.
    upper_quantile, lower_quantile : int, optional
        Actual bucket IDs for the two legs. Upper defaults to n_quantiles.

    Returns
    -------
    dict[str, float]
        spread, t_stat, p_value
    """
    return_col = period if isinstance(period, str) else f"{period}D_fwd_return"
    upper_quantile = n_quantiles if upper_quantile is None else upper_quantile

    if n_quantiles < 2 or return_col not in data.columns:
        return {
            "spread": float("nan"),
            "t_stat": float("nan"),
            "p_value": float("nan"),
        }

    top_returns = data.filter(pl.col(quantile_col) == upper_quantile)[return_col].to_numpy()
    bottom_returns = data.filter(pl.col(quantile_col) == lower_quantile)[return_col].to_numpy()

    top_returns = top_returns[~np.isnan(top_returns)]
    bottom_returns = bottom_returns[~np.isnan(bottom_returns)]

    if len(top_returns) < 2 or len(bottom_returns) < 2:
        return {
            "spread": float("nan"),
            "t_stat": float("nan"),
            "p_value": float("nan"),
        }

    if np.isfinite(top_returns).all() and np.isfinite(bottom_returns).all():
        combined = np.concatenate([top_returns, bottom_returns])
        shifted, scale, _ = _finite_return_coordinates(combined)
        top = shifted[: len(top_returns)]
        bottom = shifted[len(top_returns) :]
        spread = float(np.mean(top) - np.mean(bottom)) * scale
        t_stat, p_value = ttest_ind(top, bottom)
    else:
        spread = float(np.mean(top_returns) - np.mean(bottom_returns))
        t_stat, p_value = ttest_ind(top_returns, bottom_returns)

    return {
        "spread": spread,
        "t_stat": float(t_stat),
        "p_value": float(p_value),
    }
```

            compute_turnover

```python
compute_turnover(
    data,
    n_quantiles,
    date_col="date",
    asset_col="asset",
    quantile_col="quantile",
    *,
    lag=1,
    bucket_ids=None,
)
```

        Compute mean turnover rate across quantiles.
Compare quantile membership at dates separated by lag observations.
Turnover is one minus the overlap divided by the larger membership count.
Parameters
data : pl.DataFrame
    Data with date, asset, and quantile columns.
n_quantiles : int
    Number of quantiles.
date_col, asset_col, quantile_col : str
    Column names.
lag : int, default 1
    Positive separation in sorted observed dates, not calendar days.
bucket_ids : sequence of int, optional
    Actual bucket labels, including sparse labels. Defaults to1..n_quantiles.
Returns
float
    Mean turnover rate (0-1), or NaN when no comparable date pairs exist.

              Source code in src/ml4t/diagnostic/signal/turnover.py
```python
412
413
414
415
416
417
418
419
420
421
422
423
424
425
426
427
428
429
430
431
432
433
434
435
436
437
438
439
440
441
442
443
444
445
446
447
448
449
450
451
452
453
454
455
456
457
458
459
460
461
462
463
464
465
466
467
468
```
```python
def compute_turnover(
    data: pl.DataFrame,
    n_quantiles: int,
    date_col: str = "date",
    asset_col: str = "asset",
    quantile_col: str = "quantile",
    *,
    lag: int = 1,
    bucket_ids: Sequence[int] | None = None,
) -> float:
    """Compute mean turnover rate across quantiles.

    Compare quantile membership at dates separated by ``lag`` observations.
    Turnover is one minus the overlap divided by the larger membership count.

    Parameters
    ----------
    data : pl.DataFrame
        Data with date, asset, and quantile columns.
    n_quantiles : int
        Number of quantiles.
    date_col, asset_col, quantile_col : str
        Column names.
    lag : int, default 1
        Positive separation in sorted observed dates, not calendar days.
    bucket_ids : sequence of int, optional
        Actual bucket labels, including sparse labels. Defaults to1..n_quantiles.

    Returns
    -------
    float
        Mean turnover rate (0-1), or NaN when no comparable date pairs exist.
    """
    if lag < 1:
        raise ValueError("lag must be positive")

    data = _persistence_time_keys(data, date_col)
    unique_dates = data.select(date_col).unique().sort(date_col).to_series().to_list()

    if len(unique_dates) <= lag:
        return float("nan")

    asset_sets = _membership_cache(data, date_col, asset_col, quantile_col)
    buckets = (
        _positive_selection(bucket_ids, "bucket_ids")
        if bucket_ids is not None
        else list(range(1, n_quantiles + 1))
    )
    by_bucket: dict[int, list[float]] = {bucket: [] for bucket in buckets}
    for entry in _turnover_entries(
        asset_sets, unique_dates, buckets, [lag], current_denominator=False
    ):
        if entry["status"] == "defined":
            by_bucket[entry["quantile"]].append(entry["turnover"])
    all_turnovers = [float(np.mean(values)) for values in by_bucket.values() if values]

    return float(np.nanmean(all_turnovers)) if all_turnovers else float("nan")
```

            estimate_half_life

```python
estimate_half_life(autocorrelations)
```

        Estimate half-life from autocorrelation decay.
Half-life is the lag where autocorrelation drops to 50% of lag-1 value.
Parameters
autocorrelations : list[float]
    Autocorrelation at lags 1, 2, 3, ...
Returns
float | None
    Half-life in periods, or None if undefined.

              Source code in src/ml4t/diagnostic/signal/turnover.py
```python
532
533
534
535
536
537
538
539
540
541
542
543
544
545
546
547
548
549
550
551
552
553
554
555
556
557
558
559
560
561
```
```python
def estimate_half_life(autocorrelations: list[float]) -> float | None:
    """Estimate half-life from autocorrelation decay.

    Half-life is the lag where autocorrelation drops to 50% of lag-1 value.

    Parameters
    ----------
    autocorrelations : list[float]
        Autocorrelation at lags 1, 2, 3, ...

    Returns
    -------
    float | None
        Half-life in periods, or None if undefined.
    """
    valid_ac = [ac for ac in autocorrelations if not np.isnan(ac)]

    if len(valid_ac) < 2 or valid_ac[0] <= 0:
        return None

    threshold = 0.5 * valid_ac[0]

    for i, ac in enumerate(valid_ac):
        if ac < threshold:
            if i > 0:
                # Linear interpolation
                return i + (valid_ac[i - 1] - threshold) / (valid_ac[i - 1] - ac)
            return float(i + 1)

    return None  # Never decayed below threshold
```

IC report sample selection
SignalResult.to_ic_result() retains the common finite IC dates across its
requested horizons. Its statistics describe that retained sample; original
per-horizon SignalResult.ic and related maps stay unchanged. Use
to_ic_result(period=1) to retain one horizon's full finite IC sample. Empty
intersections have unavailable statistics; a singleton has a defined mean but
no sample inference. The IC time-series plot displays CI unavailable rather
than a confidence band when variance is undefined. Required numeric summary fields round-trip JSON nulls as
NaN without changing optional HAC/RAS fields. See the
IC report how-to.
plot_monthly_ic_heatmap groups that component's selected observations by each
timestamp's supplied civil year/month, preserving dimensionless IC means and
missing cells. It labels observed months, keeps defined zero means visible and
marks an empty sample unavailable. It does not infer exchange sessions. See the
monthly IC how-to.

            plot_monthly_ic_heatmap

```python
plot_monthly_ic_heatmap(
    ic_result,
    period=None,
    colorscale="rdbu",
    theme=None,
    width=None,
    height=None,
)
```

        Plot monthly IC heatmap for seasonality analysis.
Means use the selected IC observations and each supplied timestamp's civil
year/month, not an inferred session calendar. Entirely unobserved month
columns are omitted; missing year/month cells remain unavailable. An empty
sample displays an unavailable notice rather than fabricated zero values.
Parameters
ic_result : SignalICResult
    IC analysis result from a signal analysis workflow.
period : str | None
    Period to plot. If None, uses first period.
colorscale : str, default "rdbu"
    Plotly colorscale name (rdbu for diverging red-blue)
theme : str | None
    Plot theme
width : int | None
    Figure width
height : int | None
    Figure height
Returns
go.Figure
    Interactive Plotly heatmap

              Source code in src/ml4t/diagnostic/visualization/signal/ic_plots.py
```python
600
601
602
603
604
605
606
607
608
609
610
611
612
613
614
615
616
617
618
619
620
621
622
623
624
625
626
627
628
629
630
631
632
633
634
635
636
637
638
639
640
641
642
643
644
645
646
647
648
649
650
651
652
653
654
655
656
657
658
659
660
661
662
663
664
665
666
667
668
669
670
671
672
673
674
675
676
677
678
679
680
681
682
683
684
685
686
687
688
689
690
691
692
693
694
695
696
697
698
699
700
701
702
703
704
705
706
707
708
709
710
711
712
713
714
715
716
717
718
719
720
721
722
723
724
725
726
727
728
729
730
731
732
733
734
735
736
737
738
739
740
741
742
743
744
745
746
747
748
749
750
751
752
753
754
755
756
757
758
759
760
761
762
763
764
```
```python
def plot_monthly_ic_heatmap(
    ic_result: SignalICResult,
    period: str | None = None,
    colorscale: str = "rdbu",
    theme: str | None = None,
    width: int | None = None,
    height: int | None = None,
) -> go.Figure:
    """Plot monthly IC heatmap for seasonality analysis.

    Means use the selected IC observations and each supplied timestamp's civil
    year/month, not an inferred session calendar. Entirely unobserved month
    columns are omitted; missing year/month cells remain unavailable. An empty
    sample displays an unavailable notice rather than fabricated zero values.

    Parameters
    ----------
    ic_result : SignalICResult
        IC analysis result from a signal analysis workflow.
    period : str | None
        Period to plot. If None, uses first period.
    colorscale : str, default "rdbu"
        Plotly colorscale name (rdbu for diverging red-blue)
    theme : str | None
        Plot theme
    width : int | None
        Figure width
    height : int | None
        Figure height

    Returns
    -------
    go.Figure
        Interactive Plotly heatmap
    """
    theme = validate_theme(theme)
    theme_config = get_theme_config(theme)

    # Get period data
    periods = list(ic_result.ic_by_date.keys())
    if period is None:
        period = periods[0]
    elif period not in periods:
        raise ValueError(f"Period '{period}' not found. Available: {periods}")

    ic_series = np.array(ic_result.ic_by_date[period])
    dates = ic_result.dates

    # Parse dates and create year-month structure
    parsed_dates = []
    for d in dates:
        if isinstance(d, str):
            try:
                parsed_dates.append(datetime.fromisoformat(d))
            except ValueError:
                try:
                    parsed_dates.append(datetime.strptime(d, "%Y-%m-%d"))
                except ValueError:
                    continue
        elif isinstance(d, datetime):
            parsed_dates.append(d)
        else:
            try:
                parsed_dates.append(datetime.fromisoformat(str(d)))
            except ValueError:
                continue

    if len(parsed_dates) != len(ic_series):
        raise ValueError("Date parsing failed - length mismatch")

    # Build year-month matrix
    import pandas as pd

    df = pd.DataFrame(
        {
            "year": [date.year for date in parsed_dates],
            "month": [date.month for date in parsed_dates],
            "ic": ic_series,
        }
    )

    # Pivot to get mean IC by year-month
    pivot = df.pivot_table(values="ic", index="year", columns="month", aggfunc="mean")
    pivot = pivot.sort_index(ascending=False)  # Most recent year at top

    # Month names
    month_names = [
        "Jan",
        "Feb",
        "Mar",
        "Apr",
        "May",
        "Jun",
        "Jul",
        "Aug",
        "Sep",
        "Oct",
        "Nov",
        "Dec",
    ]

    # Create figure
    fig = create_base_figure(
        title=f"Monthly IC Heatmap ({period})",
        xaxis_title="Month",
        yaxis_title="Year",
        width=width or theme_config["defaults"]["heatmap_height"],
        height=height or 400 + 30 * len(pivot),
        theme=theme,
    )
    if pivot.empty:
        fig.add_annotation(
            text="Monthly IC unavailable",
            x=0.5,
            y=0.5,
            xref="paper",
            yref="paper",
            showarrow=False,
        )
        fig.update_xaxes(visible=False)
        fig.update_yaxes(visible=False)
        return fig

    # Get colorscale
    try:
        colors = get_colorscale(colorscale)
    except ValueError:
        colors = "RdBu"

    # Symmetric color scale around zero
    ic_values = pivot.values.flatten()
    ic_clean = ic_values[~np.isnan(ic_values)]
    if len(ic_clean) > 0:
        max_abs = max(abs(ic_clean.min()), abs(ic_clean.max()))
        zmin, zmax = -max_abs, max_abs
    else:
        zmin, zmax = -0.1, 0.1

    # Heatmap
    fig.add_trace(
        go.Heatmap(
            z=pivot.values,
            x=[month_names[int(month) - 1] for month in pivot.columns],
            y=pivot.index.astype(str).tolist(),
            text=[
                [f"{value:.3f}" if np.isfinite(value) else "" for value in row]
                for row in pivot.values
            ],
            texttemplate="%{text}",
            textfont={"size": 14},
            colorscale=colors if isinstance(colors, str) else "RdBu",
            zmid=0,
            zmin=zmin,
            zmax=zmax,
            colorbar={"title": "Mean IC"},
            hovertemplate="Year: %{y}<br>Month: %{x}<br>IC: %{z:.4f}<extra></extra>",
        )
    )

    fig.update_layout(
        xaxis={"side": "bottom", "tickangle": 0},
        yaxis={"autorange": "reversed"},
    )

    return fig
```

Dated persistence result views
Persistence-enabled signal analyses retain independent dated observation tables
through SignalResult.to_turnover_result() and the tear-sheet bridge. The
structured result accepts paired dated observations separately from its legacy
summary-map representation. Views label observation lags explicitly; they do
not validate a calendar or infer uncertainty or half-life.

            TurnoverAnalysisResult

              Bases: BaseResult

        Results from turnover analysis.
Contains quantile turnover rates, signal autocorrelation,
and stability metrics.
Examples

result = turnover_result
print(result.summary())
df = result.get_dataframe("turnover")

            from_observations

      classmethod

```python
from_observations(turnover, autocorrelation)
```

        Retain actual dated results, without reconstructing or duplicating horizons.
Legacy summary maps remain empty. DataFrame views derive means only from
defined observations, labelled by observation lag, never by return horizon.
No half-life or sampling uncertainty is inferred from these series.

              Source code in src/ml4t/diagnostic/results/signal_results/turnover.py
```python
106
107
108
109
110
111
112
113
114
115
116
117
118
119
120
121
122
123
124
125
126
127
128
129
130
131
```
```python
@classmethod
def from_observations(
    cls, turnover: pl.DataFrame, autocorrelation: pl.DataFrame
) -> TurnoverAnalysisResult:
    """Retain actual dated results, without reconstructing or duplicating horizons.

    Legacy summary maps remain empty. DataFrame views derive means only from
    defined observations, labelled by observation lag, never by return horizon.
    No half-life or sampling uncertainty is inferred from these series.
    """
    return cls(
        quantile_turnover={},
        mean_turnover={},
        top_quantile_turnover={},
        bottom_quantile_turnover={},
        autocorrelation={},
        autocorrelation_lags=autocorrelation["lag"].unique(maintain_order=True).to_list(),
        mean_autocorrelation={},
        half_life={},
        dated_turnover_ipc_base64=base64.b64encode(turnover.write_ipc(None).getvalue()).decode(
            "ascii"
        ),
        dated_autocorrelation_ipc_base64=base64.b64encode(
            autocorrelation.write_ipc(None).getvalue()
        ).decode("ascii"),
    )
```

            get_dataframe

```python
get_dataframe(name=None)
```

        Get results as Polars DataFrame.
Parameters
name : str | None
    DataFrame to retrieve:
    - None or "turnover": Turnover by quantile
    - "autocorrelation": Autocorrelation by lag
    - "summary": Summary statistics
Returns
pl.DataFrame
    Requested DataFrame

              Source code in src/ml4t/diagnostic/results/signal_results/turnover.py
```python
216
217
218
219
220
221
222
223
224
225
226
227
228
229
230
231
232
233
234
235
236
237
238
239
240
241
242
243
244
245
246
247
248
249
250
251
252
253
254
255
256
257
258
259
260
261
262
263
264
265
266
267
268
269
270
271
272
273
274
275
276
277
278
279
280
281
282
283
284
285
286
287
288
289
290
291
292
293
294
295
296
297
298
299
300
301
302
303
304
305
306
307
308
309
310
311
312
313
314
315
316
317
318
319
320
321
322
323
324
325
326
327
328
329
330
331
332
```
```python
def get_dataframe(self, name: str | None = None) -> pl.DataFrame:
    """Get results as Polars DataFrame.

    Parameters
    ----------
    name : str | None
        DataFrame to retrieve:
        - None or "turnover": Turnover by quantile
        - "autocorrelation": Autocorrelation by lag
        - "summary": Summary statistics

    Returns
    -------
    pl.DataFrame
        Requested DataFrame
    """
    if self.dated_turnover_ipc_base64 is not None:
        turnover = self._observations(self.dated_turnover_ipc_base64)
        rank = self._observations(self.dated_autocorrelation_ipc_base64)
        if name == "dated_turnover":
            return turnover
        if name == "dated_autocorrelation":
            return rank
        if name is None or name == "turnover":
            return (
                turnover.group_by("lag", "quantile")
                .agg(pl.col("turnover").mean(), pl.col("turnover").count().alias("n_dates"))
                .sort("lag", "quantile")
            )
        if name == "autocorrelation":
            return (
                rank.group_by("lag")
                .agg(
                    pl.col("autocorrelation").mean(),
                    pl.col("autocorrelation").count().alias("n_dates"),
                )
                .sort("lag")
            )
        if name == "summary":
            buckets = self.get_dataframe("turnover")
            means = buckets.group_by("lag").agg(
                pl.col("turnover").mean().alias("mean_turnover"),
                pl.col("turnover")
                .filter(pl.col("quantile") == pl.col("quantile").max())
                .first()
                .alias("top_turnover"),
                pl.col("turnover")
                .filter(pl.col("quantile") == pl.col("quantile").min())
                .first()
                .alias("bottom_turnover"),
            )
            return (
                means.join(
                    self.get_dataframe("autocorrelation").rename(
                        {"autocorrelation": "mean_autocorrelation", "n_dates": "n_rank_dates"}
                    ),
                    on="lag",
                    how="full",
                    coalesce=True,
                )
                .sort("lag")
                .with_columns(
                    (pl.col("lag").cast(pl.String) + pl.lit("obs")).alias("period"),
                    pl.lit(None, dtype=pl.Float64).alias("half_life"),
                )
            )
        raise ValueError(
            f"Unknown DataFrame name: {name}. Available: {self.list_available_dataframes()}"
        )
    if name is None or name == "turnover":
        periods = list(self.quantile_turnover.keys())
        if not periods:
            return pl.DataFrame()

        quantiles = list(self.quantile_turnover[periods[0]].keys())
        rows = []
        for period in periods:
            for q in quantiles:
                rows.append(
                    {
                        "period": period,
                        "quantile": q,
                        "turnover": self.quantile_turnover[period][q],
                    }
                )
        return pl.DataFrame(rows)

    if name == "autocorrelation":
        periods = list(self.autocorrelation.keys())
        rows = []
        for period in periods:
            for i, lag in enumerate(self.autocorrelation_lags):
                rows.append(
                    {
                        "period": period,
                        "lag": lag,
                        "autocorrelation": self.autocorrelation[period][i],
                    }
                )
        return pl.DataFrame(rows)

    if name == "summary":
        periods = list(self.mean_turnover.keys())
        return pl.DataFrame(
            {
                "period": periods,
                "mean_turnover": [self.mean_turnover[p] for p in periods],
                "top_turnover": [self.top_quantile_turnover[p] for p in periods],
                "bottom_turnover": [self.bottom_quantile_turnover[p] for p in periods],
                "mean_autocorrelation": [self.mean_autocorrelation[p] for p in periods],
                "half_life": [self.half_life[p] for p in periods],
            }
        )

    raise ValueError(
        f"Unknown DataFrame name: {name}. Available: 'turnover', 'autocorrelation', 'summary'"
    )
```

            list_available_dataframes

```python
list_available_dataframes()
```

        List available DataFrame views.

              Source code in src/ml4t/diagnostic/results/signal_results/turnover.py
```python
334
335
336
337
338
339
```
```python
def list_available_dataframes(self) -> list[str]:
    """List available DataFrame views."""
    names = ["turnover", "autocorrelation", "summary"]
    if self.dated_turnover_ipc_base64 is not None:
        names.extend(["dated_turnover", "dated_autocorrelation"])
    return names
```

            summary

```python
summary()
```

        Get human-readable summary of turnover analysis results.

              Source code in src/ml4t/diagnostic/results/signal_results/turnover.py
```python
341
342
343
344
345
346
347
348
349
350
351
352
353
354
355
356
357
358
359
360
361
362
363
364
365
366
367
368
```
```python
def summary(self) -> str:
    """Get human-readable summary of turnover analysis results."""
    lines = ["=" * 60, "Turnover Analysis Summary", "=" * 60, ""]
    if self.dated_turnover_ipc_base64 is not None:
        lines.append(
            "Entrants/current membership; full-date average ranks / Pearson; observation lags."
        )
        lines.append(str(self.get_dataframe("summary")))
        return "\n".join(lines)

    for period in self.mean_turnover:
        lines.append(f"Period: {period}")
        lines.append("-" * 40)
        mean = format_finite(self.mean_turnover[period], ".2%")
        top = format_finite(self.top_quantile_turnover[period], ".2%")
        bottom = format_finite(self.bottom_quantile_turnover[period], ".2%")
        autocorrelation = format_finite(self.mean_autocorrelation[period], ".4f")
        lines.append(f"  Mean Turnover:        {mean:>8}")
        lines.append(f"  Top Quantile:         {top:>8}")
        lines.append(f"  Bottom Quantile:      {bottom:>8}")
        lines.append(f"  Mean Autocorrelation: {autocorrelation:>8}")

        if self.half_life[period] is not None:
            half_life = format_finite(self.half_life[period], ".1f")
            lines.append(f"  Signal Half-Life:     {half_life:>8} periods")
        lines.append("")

    return "\n".join(lines)
```

For a dated component, the existing membership and rank plot functions select
an observation lag and render actual dated estimates, gaps, counts and
statuses. The turnover heatmap reduces its recorded bucket/lag observations;
historical horizon-summary components retain their existing paths. See the
dated plotting how-to.

            plot_top_bottom_turnover

```python
plot_top_bottom_turnover(
    turnover_result,
    show_all_quantiles=False,
    theme=None,
    width=None,
    height=None,
    *,
    lag=None,
)
```

        Plot turnover rates for extreme (top/bottom) quantiles.
Parameters
turnover_result : TurnoverAnalysisResult
    Turnover analysis result from a signal analysis workflow.
show_all_quantiles : bool, default False
    Show all quantiles instead of just top and bottom
theme : str | None
    Plot theme (default, dark, print, presentation)
width : int | None
    Figure width in pixels
height : int | None
    Figure height in pixels
lag : int | None
    Observation lag for dated results; defaults to the first recorded lag.
    Dated inputs render actual time series, while legacy inputs retain bars.
Returns
go.Figure
    Interactive Plotly figure
Examples

turnover_result = analyzer.compute_turnover_analysis()
fig = plot_top_bottom_turnover(turnover_result)
fig.show()

              Source code in src/ml4t/diagnostic/visualization/signal/turnover_plots.py
```python
241
242
243
244
245
246
247
248
249
250
251
252
253
254
255
256
257
258
259
260
261
262
263
264
265
266
267
268
269
270
271
272
273
274
275
276
277
278
279
280
281
282
283
284
285
286
287
288
289
290
291
292
293
294
295
296
297
298
299
300
301
302
303
304
305
306
307
308
309
310
311
312
313
314
315
316
317
318
319
320
321
322
323
324
325
326
327
328
329
330
331
332
333
334
335
336
337
338
339
340
341
342
343
344
345
346
347
348
349
350
351
352
353
354
355
356
357
358
359
360
361
362
363
364
365
366
367
368
369
370
371
372
373
374
375
376
377
378
379
380
381
382
383
384
385
386
387
388
389
390
391
392
393
394
395
396
397
398
399
400
401
402
403
404
405
```
```python
def plot_top_bottom_turnover(
    turnover_result: TurnoverAnalysisResult,
    show_all_quantiles: bool = False,
    theme: str | None = None,
    width: int | None = None,
    height: int | None = None,
    *,
    lag: int | None = None,
) -> go.Figure:
    """Plot turnover rates for extreme (top/bottom) quantiles.

    Parameters
    ----------
    turnover_result : TurnoverAnalysisResult
        Turnover analysis result from a signal analysis workflow.
    show_all_quantiles : bool, default False
        Show all quantiles instead of just top and bottom
    theme : str | None
        Plot theme (default, dark, print, presentation)
    width : int | None
        Figure width in pixels
    height : int | None
        Figure height in pixels
    lag : int | None
        Observation lag for dated results; defaults to the first recorded lag.
        Dated inputs render actual time series, while legacy inputs retain bars.

    Returns
    -------
    go.Figure
        Interactive Plotly figure

    Examples
    --------
    >>> turnover_result = analyzer.compute_turnover_analysis()
    >>> fig = plot_top_bottom_turnover(turnover_result)
    >>> fig.show()
    """
    theme = validate_theme(theme)
    theme_config = get_theme_config(theme)
    if turnover_result.dated_turnover_ipc_base64 is not None:
        return _plot_dated_persistence(
            turnover_result,
            rank=False,
            lag=lag,
            show_all_quantiles=show_all_quantiles,
            show_significance=False,
            theme=theme,
            width=width,
            height=height,
        )
    if lag is not None:
        raise ValueError("lag selects dated observations, not legacy horizon summaries")

    # Get periods and quantiles
    periods = list(turnover_result.quantile_turnover.keys())

    # Create figure
    fig = create_base_figure(
        title="Quantile Turnover Rates",
        xaxis_title="Period",
        yaxis_title="Turnover Rate",
        width=width or theme_config["defaults"]["bar_height"],
        height=height or theme_config["defaults"]["bar_height"],
        theme=theme,
    )

    if show_all_quantiles:
        # Show all quantiles
        first_period = periods[0]
        quantile_labels = list(turnover_result.quantile_turnover[first_period].keys())

        # Use colorway for all quantiles
        n_quantiles = len(quantile_labels)
        colors = (theme_config["colorway"] * ((n_quantiles // len(theme_config["colorway"])) + 1))[
            :n_quantiles
        ]

        for i, q_label in enumerate(quantile_labels):
            turnover_values = [
                turnover_result.quantile_turnover[p].get(q_label, 0) for p in periods
            ]

            fig.add_trace(
                go.Bar(
                    x=periods,
                    y=turnover_values,
                    name=q_label,
                    marker_color=colors[i],
                    hovertemplate=f"{q_label}<br>Period: %{{x}}<br>Turnover: %{{y:.2%}}<extra></extra>",
                )
            )

        fig.update_layout(barmode="group")
    else:
        # Just top and bottom
        top_turnover = [turnover_result.top_quantile_turnover.get(p, 0) for p in periods]
        bottom_turnover = [turnover_result.bottom_quantile_turnover.get(p, 0) for p in periods]
        mean_turnover = [turnover_result.mean_turnover.get(p, 0) for p in periods]

        # Top quantile
        fig.add_trace(
            go.Bar(
                x=periods,
                y=top_turnover,
                name="Top Quantile",
                marker_color=theme_config["colorway"][2],  # Green
                hovertemplate="Top Quantile<br>Period: %{x}<br>Turnover: %{y:.2%}<extra></extra>",
            )
        )

        # Bottom quantile
        fig.add_trace(
            go.Bar(
                x=periods,
                y=bottom_turnover,
                name="Bottom Quantile",
                marker_color=theme_config["colorway"][1],  # Red
                hovertemplate="Bottom Quantile<br>Period: %{x}<br>Turnover: %{y:.2%}<extra></extra>",
            )
        )

        # Mean turnover line
        fig.add_trace(
            go.Scatter(
                x=periods,
                y=mean_turnover,
                mode="lines+markers",
                name="Mean Turnover",
                line={"color": theme_config["colorway"][0], "width": 2, "dash": "dash"},
                marker={"size": 8},
                hovertemplate="Mean<br>Period: %{x}<br>Turnover: %{y:.2%}<extra></extra>",
            )
        )

        fig.update_layout(barmode="group")

    # Format y-axis as percentage
    fig.update_yaxes(tickformat=".0%")

    # Half-life annotation
    half_lives = turnover_result.half_life
    if half_lives:
        hl_text = "<b>Signal Half-Life:</b><br>"
        for period, hl in half_lives.items():
            hl_display = format_finite(hl, ".1f") if hl is not None else "N/A"
            unit = " periods" if hl is not None and np.isfinite(hl) else ""
            hl_text += f"{period}: {hl_display}{unit}<br>"

        fig.add_annotation(
            text=hl_text,
            xref="paper",
            yref="paper",
            x=0.98,
            y=0.98,
            showarrow=False,
            bgcolor="rgba(255,255,255,0.8)" if theme != "dark" else "rgba(50,50,50,0.8)",
            bordercolor="gray",
            borderwidth=1,
            align="left",
            xanchor="right",
            yanchor="top",
        )

    return fig
```

            plot_autocorrelation

```python
plot_autocorrelation(
    turnover_result,
    period=None,
    max_lags=None,
    show_significance=True,
    theme=None,
    width=None,
    height=None,
    *,
    lag=None,
)
```

        Plot signal rank autocorrelation by lag.
Parameters
turnover_result : TurnoverAnalysisResult
    Turnover analysis result from a signal analysis workflow.
period : str | None
    Period to plot. If None, uses first period.
max_lags : int | None
    Maximum number of lags to show. If None, shows all available.
show_significance : bool, default True
    Show significance bands (±1.96/√n for 95% CI)
theme : str | None
    Plot theme
width : int | None
    Figure width
height : int | None
    Figure height
lag : int | None
    Observation lag for dated results; defaults to the first recorded lag.
    Dated inputs render full-date-rank time series, without inferred confidence
    bands. Their period and max_lags selectors do not apply.
Returns
go.Figure
    Interactive Plotly figure
Examples

turnover_result = analyzer.compute_turnover_analysis()
fig = plot_autocorrelation(turnover_result, period="5D")
fig.show()

              Source code in src/ml4t/diagnostic/visualization/signal/turnover_plots.py
```python
408
409
410
411
412
413
414
415
416
417
418
419
420
421
422
423
424
425
426
427
428
429
430
431
432
433
434
435
436
437
438
439
440
441
442
443
444
445
446
447
448
449
450
451
452
453
454
455
456
457
458
459
460
461
462
463
464
465
466
467
468
469
470
471
472
473
474
475
476
477
478
479
480
481
482
483
484
485
486
487
488
489
490
491
492
493
494
495
496
497
498
499
500
501
502
503
504
505
506
507
508
509
510
511
512
513
514
515
516
517
518
519
520
521
522
523
524
525
526
527
528
529
530
531
532
533
534
535
536
537
538
539
540
541
542
543
544
545
546
547
548
549
550
551
552
553
554
555
556
557
558
559
560
561
562
563
564
565
566
567
568
569
570
571
572
573
574
575
576
577
578
579
580
581
```
```python
def plot_autocorrelation(
    turnover_result: TurnoverAnalysisResult,
    period: str | None = None,
    max_lags: int | None = None,
    show_significance: bool = True,
    theme: str | None = None,
    width: int | None = None,
    height: int | None = None,
    *,
    lag: int | None = None,
) -> go.Figure:
    """Plot signal rank autocorrelation by lag.

    Parameters
    ----------
    turnover_result : TurnoverAnalysisResult
        Turnover analysis result from a signal analysis workflow.
    period : str | None
        Period to plot. If None, uses first period.
    max_lags : int | None
        Maximum number of lags to show. If None, shows all available.
    show_significance : bool, default True
        Show significance bands (±1.96/√n for 95% CI)
    theme : str | None
        Plot theme
    width : int | None
        Figure width
    height : int | None
        Figure height
    lag : int | None
        Observation lag for dated results; defaults to the first recorded lag.
        Dated inputs render full-date-rank time series, without inferred confidence
        bands. Their period and max_lags selectors do not apply.

    Returns
    -------
    go.Figure
        Interactive Plotly figure

    Examples
    --------
    >>> turnover_result = analyzer.compute_turnover_analysis()
    >>> fig = plot_autocorrelation(turnover_result, period="5D")
    >>> fig.show()
    """
    theme = validate_theme(theme)
    theme_config = get_theme_config(theme)
    if turnover_result.dated_turnover_ipc_base64 is not None:
        if period is not None:
            raise ValueError("period selects legacy horizons; use lag for dated observations")
        if max_lags is not None:
            raise ValueError(
                "max_lags selects legacy lag summaries; use lag for dated observations"
            )
        return _plot_dated_persistence(
            turnover_result,
            rank=True,
            lag=lag,
            show_all_quantiles=False,
            show_significance=show_significance,
            theme=theme,
            width=width,
            height=height,
        )
    if lag is not None:
        raise ValueError("lag selects dated observations, not legacy horizon summaries")

    # Get period data
    periods = list(turnover_result.autocorrelation.keys())
    if period is None:
        period = periods[0]
    elif period not in periods:
        raise ValueError(f"Period '{period}' not found. Available: {periods}")

    ac_values = turnover_result.autocorrelation[period]
    lags = turnover_result.autocorrelation_lags

    if max_lags is not None:
        lags = lags[:max_lags]
        ac_values = ac_values[:max_lags]

    # Create figure
    fig = create_base_figure(
        title=f"Signal Rank Autocorrelation ({period})",
        xaxis_title="Lag (Periods)",
        yaxis_title="Autocorrelation",
        width=width or theme_config["defaults"]["bar_height"],
        height=height or theme_config["defaults"]["bar_height"],
        theme=theme,
    )

    # Bar chart for autocorrelation
    colors = [
        theme_config["colorway"][0] if ac >= 0 else theme_config["colorway"][1] for ac in ac_values
    ]

    fig.add_trace(
        go.Bar(
            x=lags,
            y=ac_values,
            marker_color=colors,
            hovertemplate="Lag %{x}<br>AC: %{y:.4f}<extra></extra>",
            name="Autocorrelation",
        )
    )

    # Zero line
    fig.add_hline(y=0, line_dash="solid", line_color="gray", opacity=0.5)

    # Significance bands
    if show_significance:
        # Approximate CI: ±1.96/√n where n is number of observations
        # Using a reasonable default if we don't have exact n
        n_obs = 252  # Approximate trading days
        ci = 1.96 / np.sqrt(n_obs)

        fig.add_hline(
            y=ci,
            line_dash="dash",
            line_color="red",
            opacity=0.5,
            annotation_text="95% CI",
            annotation_position="right",
        )
        fig.add_hline(
            y=-ci,
            line_dash="dash",
            line_color="red",
            opacity=0.5,
        )

    # Half-life annotation
    half_life = turnover_result.half_life.get(period)
    mean_ac = turnover_result.mean_autocorrelation.get(period, 0)
    half_life_display = format_finite(half_life, ".1f") if half_life is not None else "N/A"
    half_life_unit = " periods" if half_life is not None and np.isfinite(half_life) else ""

    summary_text = (
        f"<b>Signal Persistence:</b><br>"
        f"Mean AC (Lag 1-5): {format_finite(mean_ac, '.4f')}<br>"
        f"Half-life: {half_life_display}{half_life_unit}"
    )

    fig.add_annotation(
        text=summary_text,
        xref="paper",
        yref="paper",
        x=0.98,
        y=0.98,
        showarrow=False,
        bgcolor="rgba(255,255,255,0.8)" if theme != "dark" else "rgba(50,50,50,0.8)",
        bordercolor="gray",
        borderwidth=1,
        align="left",
        xanchor="right",
        yanchor="top",
    )

    # Decay interpretation
    if len(ac_values) > 0:
        ac0 = ac_values[0]
        decay_rate = "fast" if ac0 < 0.5 else "moderate" if ac0 < 0.8 else "slow"

        fig.add_annotation(
            text=f"Signal decay: {decay_rate}",
            xref="paper",
            yref="paper",
            x=0.5,
            y=-0.15,
            showarrow=False,
            font={"size": 12},
        )

    return fig
```

            plot_turnover_heatmap

```python
plot_turnover_heatmap(
    turnover_result, theme=None, width=None, height=None
)
```

        Plot turnover rates as a heatmap (quantile × period).
Dated components use their existing mean-of-defined-dates reducer by bucket
and observation lag, with defined-date counts on hover and blank missing
cells. Legacy components retain their original horizon summary inputs.
Parameters
turnover_result : TurnoverAnalysisResult
    Turnover analysis result from a signal analysis workflow.
theme : str | None
    Plot theme
width : int | None
    Figure width
height : int | None
    Figure height
Returns
go.Figure
    Interactive Plotly heatmap

              Source code in src/ml4t/diagnostic/visualization/signal/turnover_plots.py
```python
584
585
586
587
588
589
590
591
592
593
594
595
596
597
598
599
600
601
602
603
604
605
606
607
608
609
610
611
612
613
614
615
616
617
618
619
620
621
622
623
624
625
626
627
628
629
630
631
632
633
634
635
636
637
638
639
640
641
642
643
644
645
646
647
648
649
650
651
652
653
654
655
656
657
658
659
660
661
662
663
```
```python
def plot_turnover_heatmap(
    turnover_result: TurnoverAnalysisResult,
    theme: str | None = None,
    width: int | None = None,
    height: int | None = None,
) -> go.Figure:
    """Plot turnover rates as a heatmap (quantile × period).

    Dated components use their existing mean-of-defined-dates reducer by bucket
    and observation lag, with defined-date counts on hover and blank missing
    cells. Legacy components retain their original horizon summary inputs.

    Parameters
    ----------
    turnover_result : TurnoverAnalysisResult
        Turnover analysis result from a signal analysis workflow.
    theme : str | None
        Plot theme
    width : int | None
        Figure width
    height : int | None
        Figure height

    Returns
    -------
    go.Figure
        Interactive Plotly heatmap
    """
    theme = validate_theme(theme)
    theme_config = get_theme_config(theme)
    if turnover_result.dated_turnover_ipc_base64 is not None:
        return _plot_dated_turnover_heatmap(turnover_result, theme, width, height)

    # Build matrix
    periods = list(turnover_result.quantile_turnover.keys())
    first_period = periods[0]
    quantile_labels = list(turnover_result.quantile_turnover[first_period].keys())

    z_rows = []
    for q_label in quantile_labels:
        row = [turnover_result.quantile_turnover[p].get(q_label, 0) for p in periods]
        z_rows.append(row)

    z_matrix = np.array(z_rows)

    # Create figure
    fig = create_base_figure(
        title="Turnover Rates by Quantile and Period",
        xaxis_title="Period",
        yaxis_title="Quantile",
        width=width or theme_config["defaults"]["heatmap_height"] - 200,
        height=height or 300 + 30 * len(quantile_labels),
        theme=theme,
    )

    fig.add_trace(
        go.Heatmap(
            z=z_matrix,
            x=periods,
            y=quantile_labels,
            colorscale="Oranges",
            colorbar={"title": "Turnover", "tickformat": ".0%"},
            hovertemplate="Quantile: %{y}<br>Period: %{x}<br>Turnover: %{z:.2%}<extra></extra>",
        )
    )

    # Add text annotations
    for i, q_label in enumerate(quantile_labels):
        for j, period in enumerate(periods):
            val = z_matrix[i, j]
            text_color = "white" if val > 0.5 else "black"
            fig.add_annotation(
                x=period,
                y=q_label,
                text=format_finite(val, ".1%"),
                showarrow=False,
                font={"size": 10, "color": text_color},
            )

    return fig
```

Empirical quantile report observations
Signal analyses retain actual dated bucket means in
SignalResult.quantile_observations. to_quantile_result() and the tear-sheet
bridge preserve an owned observation table through JSON. Historical summary-only
results cannot reconstruct that sample. Pooled bar summaries remain unchanged.
See the empirical quantile how-to
for adjustment, units, missing-data and report limits.
Use get_monotonicity(period) for an availability-aware decision and direction.
An undefined rank correlation yields (None, "unavailable"); the spread
DataFrame uses a nullable Boolean, and summaries/charts show N/A. Historical
raw boolean/direction maps keep their serialized shape. The existing native
minimum of three defined bucket means and finite decision threshold are
unchanged. See unavailable monotonicity.

            plot_quantile_returns_violin

```python
plot_quantile_returns_violin(
    quantile_result,
    factor_data=None,
    period=None,
    show_box=True,
    theme=None,
    width=None,
    height=None,
    *,
    observations=None,
    ylim_percentiles=None,
)
```

        Plot actual observed-date bucket means, or explicitly supplied return values.
No normal samples are inferred from summary means/deviations. A result with
no empirical observations requires explicit input or raises ValueError.
The default result/report path uses dated bucket means, not asset samples.
Plotly's KDE rendering is a presentation choice, not a numerical density
equivalence claim; callers retain figure bandwidth/style/embedding control.
Parameters
quantile_result : QuantileAnalysisResult
    Quantile analysis result from a signal analysis workflow.
factor_data : dict or DataFrame, optional
    Explicit supplied values with quantile and {period}_fwd_return columns.
    These values are not reduced to date/bucket means. Null/nonfinite values
    are omitted, and the sample unit remains supplied_value.
period : str | None
    Period to plot. If None, uses first period.
show_box : bool, default True
    Show box plot inside violin
theme : str | None
    Plot theme
width : int | None
    Figure width
height : int | None
    Figure height
observations : DataFrame, optional
    Canonical by-date compute_quantile_statistics output, with return_column
    matching the selected period. Shared adjustments/counts are retained.
    Select one group before plotting grouped statistics. Cannot be combined
    with factor_data. Otherwise use the result's owned observations.
ylim_percentiles : tuple[float, float], optional
    Ordered percentiles in [0,100] of defined selected-period observations.
    Sets visible y limits without discarding or modifying trace samples.
Returns
go.Figure
    Interactive Plotly figure

              Source code in src/ml4t/diagnostic/visualization/signal/quantile_plots.py
```python
230
231
232
233
234
235
236
237
238
239
240
241
242
243
244
245
246
247
248
249
250
251
252
253
254
255
256
257
258
259
260
261
262
263
264
265
266
267
268
269
270
271
272
273
274
275
276
277
278
279
280
281
282
283
284
285
286
287
288
289
290
291
292
293
294
295
296
297
298
299
300
301
302
303
304
305
306
307
308
309
310
311
312
313
314
315
316
317
318
319
320
321
322
323
324
325
326
327
328
329
330
331
332
333
334
335
336
337
338
339
340
341
342
343
344
345
346
347
348
349
350
351
352
353
354
355
356
357
358
359
360
361
362
363
364
365
366
367
368
369
370
371
372
373
374
375
376
377
378
379
380
381
382
383
384
385
386
387
388
389
390
391
392
393
394
395
396
397
398
399
400
401
402
403
404
405
406
407
408
409
410
411
412
413
414
415
416
417
418
419
420
421
422
```
```python
def plot_quantile_returns_violin(
    quantile_result: QuantileAnalysisResult,
    factor_data: dict | pl.DataFrame | pd.DataFrame | None = None,
    period: str | None = None,
    show_box: bool = True,
    theme: str | None = None,
    width: int | None = None,
    height: int | None = None,
    *,
    observations: pl.DataFrame | pd.DataFrame | None = None,
    ylim_percentiles: tuple[float, float] | None = None,
) -> go.Figure:
    """Plot actual observed-date bucket means, or explicitly supplied return values.

    No normal samples are inferred from summary means/deviations. A result with
    no empirical observations requires explicit input or raises ValueError.
    The default result/report path uses dated bucket means, not asset samples.
    Plotly's KDE rendering is a presentation choice, not a numerical density
    equivalence claim; callers retain figure bandwidth/style/embedding control.

    Parameters
    ----------
    quantile_result : QuantileAnalysisResult
        Quantile analysis result from a signal analysis workflow.
    factor_data : dict or DataFrame, optional
        Explicit supplied values with quantile and {period}_fwd_return columns.
        These values are not reduced to date/bucket means. Null/nonfinite values
        are omitted, and the sample unit remains supplied_value.
    period : str | None
        Period to plot. If None, uses first period.
    show_box : bool, default True
        Show box plot inside violin
    theme : str | None
        Plot theme
    width : int | None
        Figure width
    height : int | None
        Figure height
    observations : DataFrame, optional
        Canonical by-date compute_quantile_statistics output, with return_column
        matching the selected period. Shared adjustments/counts are retained.
        Select one group before plotting grouped statistics. Cannot be combined
        with factor_data. Otherwise use the result's owned observations.
    ylim_percentiles : tuple[float, float], optional
        Ordered percentiles in [0,100] of defined selected-period observations.
        Sets visible y limits without discarding or modifying trace samples.

    Returns
    -------
    go.Figure
        Interactive Plotly figure
    """
    theme = validate_theme(theme)
    theme_config = get_theme_config(theme)

    periods = quantile_result.periods
    if not periods:
        raise ValueError("No return periods are available for empirical plotting")
    if period is None:
        period = periods[0]
    elif period not in periods:
        raise ValueError(f"Period '{period}' not found. Available: {periods}")

    if factor_data is not None and observations is not None:
        raise ValueError("supply observations or factor_data, not both")
    from ml4t.diagnostic.signal._utils import _signal_frame
    from ml4t.diagnostic.signal.quantile import _quantile_observations

    empirical = factor_data is None
    adjustment = None
    if empirical:
        data = (
            _quantile_observations(observations)
            if observations is not None
            else quantile_result.get_dataframe("observations")
        )
        if "group" in data.columns and data["group"].n_unique() > 1:
            raise ValueError("select one group before plotting empirical quantile observations")
        if data.height and period not in data["return_column"].to_list():
            raise ValueError(f"empirical observations do not contain selected period {period!r}")
        data = data.filter(pl.col("return_column") == period)
        methods = data["return_adjustment"].unique().to_list()
        if len(methods) > 1:
            raise ValueError("selected observations mix return-adjustment methods")
        adjustment = methods[0] if methods else None
        value_column = "mean"
    else:
        data = _signal_frame(
            pl.DataFrame(factor_data) if isinstance(factor_data, dict) else factor_data
        )
        canonical = f"{period}_fwd_return"
        if period in data.columns and canonical in data.columns:
            raise ValueError(f"ambiguous supplied return columns: {period} and {canonical}")
        value_column = period if period in data.columns else canonical
        if not {"quantile", value_column}.issubset(data.columns):
            raise ValueError(f"supplied return values require quantile and {value_column} columns")
    if not data["quantile"].dtype.is_numeric():
        raise TypeError("supplied quantile labels must be numeric positive integers")
    buckets = data["quantile"]
    if (
        buckets.null_count()
        or not buckets.is_finite().all()
        or not ((buckets >= 1) & (buckets == buckets.floor())).all()
    ):
        raise ValueError("supplied quantile labels must be positive integers")
    bucket_ids = quantile_result.quantile_ids or list(range(1, quantile_result.n_quantiles + 1))
    if set(buckets.to_list()).difference(bucket_ids):
        raise ValueError("observed buckets are not represented by the result's quantile labels")
    if not (data[value_column].dtype.is_numeric() or data[value_column].dtype == pl.Null):
        raise TypeError("supplied return observations must be numeric")
    data = data.with_columns(pl.col(value_column).cast(pl.Float64)).filter(
        pl.col(value_column).is_finite()
    )
    limits = None
    if ylim_percentiles is not None:
        try:
            percentiles = tuple(ylim_percentiles)
        except TypeError as exc:
            raise ValueError(
                "ylim_percentiles must contain two ordered percentiles in [0,100]"
            ) from exc
        if (
            len(percentiles) != 2
            or any(isinstance(value, bool) or not isinstance(value, Real) for value in percentiles)
            or not 0 <= percentiles[0] <= percentiles[1] <= 100
        ):
            raise ValueError("ylim_percentiles must contain two ordered percentiles in [0,100]")
        if data.height:
            limits = np.percentile(data[value_column].to_numpy(), percentiles).tolist()

    n_quantiles = quantile_result.n_quantiles
    quantile_labels = quantile_result.quantile_labels
    colors = _get_quantile_colors(n_quantiles, theme_config)

    # Create figure
    fig = create_base_figure(
        title=f"{'Observed quantile means' if empirical else 'Supplied quantile returns'} ({period})",
        xaxis_title="Quantile",
        yaxis_title="Date/bucket mean return" if empirical else "Supplied return",
        width=width or theme_config["defaults"]["bar_height"] + 200,
        height=height or theme_config["defaults"]["bar_height"],
        theme=theme,
    )

    for i, q_label in enumerate(quantile_labels):
        sample = data.filter(pl.col("quantile") == bucket_ids[i])
        custom = None
        if empirical:
            sample = sample.sort("date")
            custom = list(
                zip(
                    sample["date"].to_pandas().astype(str).to_list(),
                    sample["n_obs"].to_list(),
                    strict=True,
                )
            )
        fig.add_trace(
            go.Violin(
                y=sample[value_column].to_numpy(),
                name=q_label,
                customdata=custom,
                hovertemplate="Date: %{customdata[0]}<br>Mean: %{y:.4%}<br>Assets: %{customdata[1]}<extra>%{fullData.name}</extra>"
                if empirical
                else None,
                box_visible=show_box,
                meanline_visible=True,
                spanmode="hard",
                fillcolor=colors[i],
                line_color=colors[i],
                opacity=0.6,
            )
        )
    if data.is_empty():
        fig.add_annotation(text="No defined empirical observations", showarrow=False)
    fig.update_layout(
        meta={
            "sample_unit": "date_bucket_mean" if empirical else "supplied_value",
            "return_unit": "decimal",
            "synthetic": False,
            "return_adjustment": adjustment,
        }
    )
    if limits is not None:
        fig.update_yaxes(range=limits)

    # Zero line
    fig.add_hline(y=0, line_dash="dash", line_color="gray", opacity=0.5)

    # Format y-axis
    fig.update_yaxes(tickformat=".2%")
    fig.update_layout(showlegend=False)

    return fig
```

plot_spread_timeseries consumes those dated means through the shared quantile
spread/error calculation. Its bands describe independent propagated standard
error, not confidence coverage; smoothing windows count observations. Historical
cumulative-only inputs cannot establish that empirical sample. See the
dated spread how-to.

            plot_spread_timeseries

```python
plot_spread_timeseries(
    quantile_result,
    period=None,
    rolling_window=21,
    show_confidence=True,
    theme=None,
    width=None,
    height=None,
    *,
    observations=None,
    upper_quantile=None,
    lower_quantile=None,
    bandwidth=1.0,
    exposure_scale=1.0,
)
```

        Plot actual dated bucket-mean differences and propagated sample errors.
Reuse compute_quantile_spread on retained or explicitly supplied canonical
by-date statistics. No returns are reconstructed from cumulative increments
or pooled summaries. Missing empirical data requires explicit observations.
Grouped statistics require one group selected before plotting.
The raw +1 upper / -1 lower mean difference has gross-two exposure, not a
unit-gross portfolio return. Optional bands are bandwidth times independent
propagated standard error, not inferred confidence coverage or rolling sample
deviation. Undefined errors remain unavailable. The existing pooled Student
statistics on quantile_result are not substituted for this dated sample.
Parameters
quantile_result : QuantileAnalysisResult
    Result with actual dated quantile observations.
period : str | None
    Period to plot. If None, uses first period.
rolling_window : int, default 21
    Number of observations for a complete-window moving mean, not sessions.
show_confidence : bool, default True
    Show propagated standard-error bands around the observed spread. The
    historical argument name does not establish a confidence level.
theme : str | None
    Plot theme
width : int | None
    Figure width
height : int | None
    Figure height
observations : DataFrame, optional
    Explicit canonical by-date compute_quantile_statistics output. Its
    return_column matches period, with shared adjustment and asset counts.
upper_quantile, lower_quantile : int, optional
    Positive bucket selectors. Upper defaults to the result's top bucket;
    the automatic top/bottom path requires at least two buckets.
bandwidth : float
    Finite nonnegative multiplier of actual propagated standard errors.
exposure_scale : float
    Explicit positive multiplier applied to both the difference and its SE.
    The native default remains raw gross-two exposure; 0.5 selects unit gross.
Returns
go.Figure
    Interactive Plotly figure

              Source code in src/ml4t/diagnostic/visualization/signal/quantile_plots.py
```python
575
576
577
578
579
580
581
582
583
584
585
586
587
588
589
590
591
592
593
594
595
596
597
598
599
600
601
602
603
604
605
606
607
608
609
610
611
612
613
614
615
616
617
618
619
620
621
622
623
624
625
626
627
628
629
630
631
632
633
634
635
636
637
638
639
640
641
642
643
644
645
646
647
648
649
650
651
652
653
654
655
656
657
658
659
660
661
662
663
664
665
666
667
668
669
670
671
672
673
674
675
676
677
678
679
680
681
682
683
684
685
686
687
688
689
690
691
692
693
694
695
696
697
698
699
700
701
702
703
704
705
706
707
708
709
710
711
712
713
714
715
716
717
718
719
720
721
722
723
724
725
726
727
728
729
730
731
732
733
734
735
736
737
738
739
740
741
742
743
744
745
746
747
748
749
750
751
752
753
754
755
756
757
758
759
760
761
762
763
764
765
766
767
768
769
770
771
772
773
774
775
776
777
778
779
780
781
782
783
784
785
786
787
788
789
790
791
792
793
794
795
796
797
798
799
800
801
802
803
804
805
806
807
808
809
810
811
812
813
814
815
816
817
818
819
```
```python
def plot_spread_timeseries(
    quantile_result: QuantileAnalysisResult,
    period: str | None = None,
    rolling_window: int = 21,
    show_confidence: bool = True,
    theme: str | None = None,
    width: int | None = None,
    height: int | None = None,
    *,
    observations: pl.DataFrame | pd.DataFrame | None = None,
    upper_quantile: int | None = None,
    lower_quantile: int | None = None,
    bandwidth: float = 1.0,
    exposure_scale: float = 1.0,
) -> go.Figure:
    """Plot actual dated bucket-mean differences and propagated sample errors.

    Reuse compute_quantile_spread on retained or explicitly supplied canonical
    by-date statistics. No returns are reconstructed from cumulative increments
    or pooled summaries. Missing empirical data requires explicit observations.
    Grouped statistics require one group selected before plotting.

    The raw +1 upper / -1 lower mean difference has gross-two exposure, not a
    unit-gross portfolio return. Optional bands are bandwidth times independent
    propagated standard error, not inferred confidence coverage or rolling sample
    deviation. Undefined errors remain unavailable. The existing pooled Student
    statistics on quantile_result are not substituted for this dated sample.

    Parameters
    ----------
    quantile_result : QuantileAnalysisResult
        Result with actual dated quantile observations.
    period : str | None
        Period to plot. If None, uses first period.
    rolling_window : int, default 21
        Number of observations for a complete-window moving mean, not sessions.
    show_confidence : bool, default True
        Show propagated standard-error bands around the observed spread. The
        historical argument name does not establish a confidence level.
    theme : str | None
        Plot theme
    width : int | None
        Figure width
    height : int | None
        Figure height
    observations : DataFrame, optional
        Explicit canonical by-date compute_quantile_statistics output. Its
        return_column matches period, with shared adjustment and asset counts.
    upper_quantile, lower_quantile : int, optional
        Positive bucket selectors. Upper defaults to the result's top bucket;
        the automatic top/bottom path requires at least two buckets.
    bandwidth : float
        Finite nonnegative multiplier of actual propagated standard errors.
    exposure_scale : float
        Explicit positive multiplier applied to both the difference and its SE.
        The native default remains raw gross-two exposure; 0.5 selects unit gross.

    Returns
    -------
    go.Figure
        Interactive Plotly figure
    """
    theme = validate_theme(theme)
    theme_config = get_theme_config(theme)

    import pandas as pd

    from ml4t.diagnostic.signal._prepared import positive_count
    from ml4t.diagnostic.signal.quantile import _quantile_observations, compute_quantile_spread

    window = positive_count(rolling_window, "rolling_window")
    if not isinstance(show_confidence, bool | np.bool_):
        raise ValueError("show_confidence must be boolean")
    if (
        isinstance(bandwidth, bool)
        or not isinstance(bandwidth, Real)
        or not np.isfinite(bandwidth)
        or bandwidth < 0
    ):
        raise ValueError("bandwidth must be a finite nonnegative real multiplier")
    if (
        isinstance(exposure_scale, bool)
        or not isinstance(exposure_scale, Real)
        or not np.isfinite(exposure_scale)
        or exposure_scale <= 0
    ):
        raise ValueError("exposure_scale must be a finite positive real multiplier")
    periods = quantile_result.periods
    if not periods:
        raise ValueError("No return periods are available for empirical spread plotting")
    if period is None:
        period = periods[0]
    elif period not in periods:
        raise ValueError(f"Period '{period}' not found. Available: {periods}")

    if upper_quantile is None and quantile_result.n_quantiles < 2:
        raise ValueError("automatic spread plotting requires at least two quantile buckets")
    values = (
        _quantile_observations(observations)
        if observations is not None
        else quantile_result.get_dataframe("observations")
    )
    if values.height and period not in values["return_column"].to_list():
        raise ValueError(f"empirical observations do not contain selected period {period!r}")
    values = values.filter(pl.col("return_column") == period)
    if "group" in values.columns and values["group"].n_unique() > 1:
        raise ValueError("select one group before plotting empirical spread observations")
    methods = values["return_adjustment"].unique().to_list()
    if len(methods) > 1:
        raise ValueError("selected observations mix return-adjustment methods")
    bucket_ids = quantile_result.quantile_ids or list(range(1, quantile_result.n_quantiles + 1))
    spread_data = compute_quantile_spread(
        values,
        upper_quantile=max(bucket_ids) if upper_quantile is None else upper_quantile,
        lower_quantile=min(bucket_ids) if lower_quantile is None else lower_quantile,
        include_standard_error=bool(show_confidence),
    ).sort("date")
    spread = spread_data["spread"].cast(pl.Float64).to_numpy() * exposure_scale
    errors = spread_data["standard_error"].cast(pl.Float64).to_numpy() * exposure_scale
    if spread_data["date"].dtype.is_temporal():
        timestamps = [pd.Timestamp(value) for value in spread_data["date"].to_pandas()]
        dates = [value.isoformat() for value in timestamps]
        categories = any(value.value % 1_000_000 for value in timestamps)
    else:
        dates = [str(value) for value in spread_data["date"]]
        categories = True
    customdata = list(
        zip(
            dates,
            spread_data["upper_n_obs"].to_list(),
            spread_data["lower_n_obs"].to_list(),
            strict=True,
        )
    )
    rolling_mean = pd.Series(spread).rolling(window, min_periods=window).mean().to_numpy()

    # Create figure
    fig = create_base_figure(
        title=f"Observed Quantile Spread ({period})",
        xaxis_title="Observed date order" if categories else "Date",
        yaxis_title="Upper - lower mean return",
        width=width or theme_config["defaults"]["line_height"] + 300,
        height=height or theme_config["defaults"]["line_height"],
        theme=theme,
    )

    fig.add_trace(
        go.Scatter(
            x=dates,
            y=spread,
            customdata=customdata,
            mode="lines+markers",
            name="Observed Spread",
            marker={
                "size": 4,
                "color": theme_config["colorway"][0],
                "opacity": 0.4,
            },
            hovertemplate="Date: %{customdata[0]}<br>Spread: %{y:.4%}<br>Upper assets: %{customdata[1]}<br>Lower assets: %{customdata[2]}<extra></extra>",
        )
    )

    # Rolling mean
    fig.add_trace(
        go.Scatter(
            x=dates,
            y=rolling_mean,
            mode="lines",
            name=f"{window}-Observation Rolling Mean",
            line={"color": theme_config["colorway"][1], "width": 2},
            hovertemplate="Date: %{x}<br>Rolling Mean: %{y:.4f}<extra></extra>",
        )
    )

    if show_confidence:
        upper = spread + bandwidth * errors
        lower = spread - bandwidth * errors

        fig.add_trace(
            go.Scatter(
                x=list(dates) + list(reversed(dates)),
                y=list(upper) + list(reversed(lower)),
                mode="lines",
                fill="toself",
                fillcolor="rgba(128, 128, 128, 0.2)",
                line={"width": 0},
                showlegend=True,
                name="Propagated SE band",
                hoverinfo="skip",
            )
        )

    # Zero line
    fig.add_hline(y=0, line_dash="dash", line_color="gray", opacity=0.5)

    summary_text = f"+{exposure_scale:g} upper / -{exposure_scale:g} lower (gross {2 * exposure_scale:g})<br>Defined observed pairs: {int(np.isfinite(spread).sum())}"
    if show_confidence:
        summary_text += f"<br>Band: {bandwidth:g} × independent propagated SE"
        if not np.isfinite(errors).all():
            summary_text += "<br>Some propagated errors unavailable"
    if not np.isfinite(spread).any():
        summary_text += "<br>No defined observed spread"

    fig.add_annotation(
        text=summary_text,
        xref="paper",
        yref="paper",
        x=0.02,
        y=0.98,
        showarrow=False,
        bgcolor="rgba(255,255,255,0.8)" if theme != "dark" else "rgba(50,50,50,0.8)",
        bordercolor="gray",
        borderwidth=1,
        align="left",
    )

    # Format y-axis
    fig.update_yaxes(tickformat=".2%")
    if categories:
        fig.update_xaxes(
            type="category",
            tickmode="array",
            tickvals=dates,
            ticktext=[str(index + 1) for index in range(len(dates))],
        )
    fig.update_layout(
        showlegend=True,
        legend={"orientation": "h", "x": 0, "y": -0.2},
        meta={
            "return_unit": "decimal",
            "sample_unit": "date_bucket_mean_difference",
            "exposure_convention": "long_upper_short_lower_unit_each"
            if exposure_scale == 1
            else "long_upper_short_lower_scaled",
            "exposure_scale": float(exposure_scale),
            "error_method": "independent_propagation" if show_confidence else "unavailable",
            "bandwidth": float(bandwidth),
            "rolling_window_observations": window,
            "return_adjustment": methods[0] if methods else None,
            "x_clock": "observation_order" if categories else "dated",
            "timestamp_keys": dates,
        },
    )

    return fig
```

            QuantileAnalysisResult

              Bases: BaseResult

        Results from quantile analysis.
Contains mean returns by quantile, spread analysis, and
monotonicity test results.
Examples

result = quantile_result
print(result.summary())
df = result.get_dataframe("mean_returns")

            get_monotonicity

```python
get_monotonicity(period)
```

        Get a known period's decision and direction, or explicit unavailability.
A nonfinite rank correlation is unavailable, not a negative decision.
The native facade leaves its score undefined below three defined bucket
means or with constant means. This accessor does not recalculate that
rule or the existing decision threshold. Finite supplied decisions and
directions remain unchanged.
Legacy raw boolean/direction maps retain their saved-model shape. Use
this accessor or the spread DataFrame for availability-aware values;
they return None/"unavailable" for an undefined score. Unknown periods
raise ValueError rather than masquerading as unavailable analysis.

              Source code in src/ml4t/diagnostic/results/signal_results/quantile.py
```python
395
396
397
398
399
400
401
402
403
404
405
406
407
408
409
410
411
412
413
414
```
```python
def get_monotonicity(self, period: int | str) -> tuple[bool | None, str]:
    """Get a known period's decision and direction, or explicit unavailability.

    A nonfinite rank correlation is unavailable, not a negative decision.
    The native facade leaves its score undefined below three defined bucket
    means or with constant means. This accessor does not recalculate that
    rule or the existing decision threshold. Finite supplied decisions and
    directions remain unchanged.

    Legacy raw boolean/direction maps retain their saved-model shape. Use
    this accessor or the spread DataFrame for availability-aware values;
    they return None/"unavailable" for an undefined score. Unknown periods
    raise ValueError rather than masquerading as unavailable analysis.
    """
    key = _normalize_period(period, self.periods)
    if key not in self.periods:
        raise ValueError(f"Period {key!r} not found. Available: {self.periods}")
    if not math.isfinite(self.rank_correlation[key]):
        return None, "unavailable"
    return self.is_monotonic[key], self.monotonicity_direction[key]
```

            get_dataframe

```python
get_dataframe(name=None)
```

        Get results as Polars DataFrame.
Parameters
name : str | None
    DataFrame to retrieve:
    - None or "mean_returns": Mean returns by quantile x period
    - "spread": Spread statistics by period
    - "cumulative": Cumulative returns time series (if available)
Returns
pl.DataFrame
    Requested DataFrame

              Source code in src/ml4t/diagnostic/results/signal_results/quantile.py
```python
261
262
263
264
265
266
267
268
269
270
271
272
273
274
275
276
277
278
279
280
281
282
283
284
285
286
287
288
289
290
291
292
293
294
295
296
297
298
299
300
301
302
303
304
305
306
307
308
309
310
311
312
313
314
315
316
317
318
319
320
321
322
323
324
325
326
327
328
```
```python
def get_dataframe(self, name: str | None = None) -> pl.DataFrame:
    """Get results as Polars DataFrame.

    Parameters
    ----------
    name : str | None
        DataFrame to retrieve:
        - None or "mean_returns": Mean returns by quantile x period
        - "spread": Spread statistics by period
        - "cumulative": Cumulative returns time series (if available)

    Returns
    -------
    pl.DataFrame
        Requested DataFrame
    """
    if name == "observations":
        return self._observations()
    if name is None or name == "mean_returns":
        mean_return_rows: list[dict[str, Any]] = []
        for period in self.periods:
            for q in self.quantile_labels:
                mean_return_rows.append(
                    {
                        "period": period,
                        "quantile": q,
                        "mean_return": self.mean_returns[period][q],
                        "std_return": self.std_returns[period][q],
                    }
                )
        return pl.DataFrame(mean_return_rows)

    if name == "spread":
        monotonicity = [self.get_monotonicity(period) for period in self.periods]
        return pl.DataFrame(
            {
                "period": self.periods,
                "spread_mean": [self.spread_mean[p] for p in self.periods],
                "spread_std": [self.spread_std[p] for p in self.periods],
                "spread_t_stat": [self.spread_t_stat[p] for p in self.periods],
                "spread_p_value": [self.spread_p_value[p] for p in self.periods],
                "spread_ci_lower": [self.spread_ci_lower[p] for p in self.periods],
                "spread_ci_upper": [self.spread_ci_upper[p] for p in self.periods],
                "is_monotonic": pl.Series(
                    "is_monotonic", [status for status, _ in monotonicity], dtype=pl.Boolean
                ),
                "monotonicity_direction": [direction for _, direction in monotonicity],
                "rank_correlation": [self.rank_correlation[p] for p in self.periods],
            }
        )

    if name == "cumulative":
        if self.cumulative_returns is None or self.cumulative_dates is None:
            raise ValueError("Cumulative returns not available")
        # Build wide DataFrame with dates and all quantile series
        rows: list[dict[str, Any]] = []
        for i, date in enumerate(self.cumulative_dates):
            row: dict[str, Any] = {"date": date}
            for period in self.periods:
                for q in self.quantile_labels:
                    col_name = f"{period}_{q}"
                    row[col_name] = self.cumulative_returns[period][q][i]
            rows.append(row)
        return pl.DataFrame(rows)

    raise ValueError(
        f"Unknown DataFrame name: {name}. Available: 'mean_returns', 'spread', 'cumulative'"
    )
```

            list_available_dataframes

```python
list_available_dataframes()
```

        List available DataFrame views.

              Source code in src/ml4t/diagnostic/results/signal_results/quantile.py
```python
330
331
332
333
334
335
336
337
```
```python
def list_available_dataframes(self) -> list[str]:
    """List available DataFrame views."""
    dfs = ["mean_returns", "spread"]
    if self.cumulative_returns is not None:
        dfs.append("cumulative")
    if self.observations_ipc_base64 is not None:
        dfs.append("observations")
    return dfs
```

Metrics
Use ml4t.diagnostic.metrics for reusable metric and feature-statistic helpers.

            metrics

        Metrics module for ML4T Diagnostic.
Provides statistical metrics and percentile computation utilities for model evaluation.

            QuantileProfile

      dataclass

```python
QuantileProfile(means, counts, monotonicity, is_pooled)
```

        Aggregated label behavior across feature quantiles.
Attributes
means
    Mean label value for each one-based quantile.
counts
    Number of valid observations in each quantile.
monotonicity
    Spearman correlation between quantile number and mean label. This is
    NaN when any quantile has fewer than min_per_bucket observations,
    any bucket mean is non-finite, or all bucket means are equal.
is_pooled
    Whether quantiles were assigned across all rows rather than within a
    grouping column.

            BrierDecomposition

      dataclass

```python
BrierDecomposition(
    brier,
    reliability,
    resolution,
    uncertainty,
    within_bin_variance,
    within_bin_covariance,
    base_rate,
    n_bins,
    n,
)
```

        Murphy decomposition of the Brier score.
The identity
brier = reliability - resolution + uncertainty + within_bin_variance -
within_bin_covariance holds exactly. The two within-bin terms are zero
when every bin holds a single forecast value, which is the default binning
of brier_decomposition.
Attributes
brier
    Mean squared difference between forecast and outcome.
reliability
    Weighted mean squared gap between each bin's mean forecast and its
    observed frequency. Lower is better; zero is perfectly calibrated.
resolution
    Weighted variance of bin observed frequencies around the overall base
    rate. Higher is better: the forecast separates events from non-events.
uncertainty
    base_rate * (1 - base_rate), the Brier score of always forecasting
    the base rate. It depends on the outcomes only.
within_bin_variance
    Weighted mean squared deviation of forecasts from their bin mean.
within_bin_covariance
    Twice the weighted mean within-bin covariance of forecasts and outcomes.
base_rate
    Weighted mean outcome.
n_bins
    Number of non-empty bins used.
n
    Number of observations.

            brier_skill_score

      property

```python
brier_skill_score
```

        1 - brier / uncertainty; positive beats the base-rate forecast.

            CalibrationSlope

      dataclass

```python
CalibrationSlope(
    intercept,
    slope,
    intercept_se,
    slope_se,
    intercept_ci,
    slope_ci,
    slope_p_value,
    spec,
    se_type,
    confidence,
    n,
    n_clusters,
)
```

        Regression of outcomes on forecasts.
outcome = intercept + slope * forecast for spec="linear" (a
Mincer-Zarnowitz regression on probabilities), or
logit P(outcome) = intercept + slope * logit(forecast) for
spec="logit" (Cox's calibration slope). A calibrated forecast has
slope = 1 and intercept = 0.
slope > 1: outcomes rise faster than forecasts, so low-probability
events (longshots) happen less often than priced and high-probability
events (favorites) more often. Longshots are overpriced and favorites
underpriced: the favorite-longshot bias. slope < 1 is the reverse, the
pattern of an overconfident forecaster.
Attributes
intercept, slope
    Point estimates.
intercept_se, slope_se
    Sandwich standard errors with the small-sample factor
    G / (G - 1) * (n - 1) / (n - 2): cluster-robust (CR1) with G
    clusters when clusters are given, heteroskedasticity-robust (HC1,
    G = n) otherwise.
intercept_ci, slope_ci
    Wald intervals at confidence, using a t distribution with
    n_clusters - 1 degrees of freedom under clustering and n - 2
    otherwise.
slope_p_value
    Two-sided p-value for the null slope = 1.
spec
    "linear" or "logit".
se_type
    "cluster" or "HC1".
confidence
    Confidence level of the intervals.
n
    Number of observations.
n_clusters
    Number of distinct clusters, or n without clusters.

            pooled_ic

```python
pooled_ic(
    predictions,
    returns,
    method="spearman",
    confidence_intervals=False,
    alpha=0.05,
)
```

        Calculate pooled IC across all observations.
This is a global correlation across the supplied arrays. For cross-sectional
ranking strategies, prefer :func:cross_sectional_ic or
:func:cross_sectional_ic_series so IC is computed per date before reduction.

              Source code in src/ml4t/diagnostic/metrics/ic.py
```python
154
155
156
157
158
159
160
161
162
163
164
165
166
167
168
169
170
171
172
173
```
```python
def pooled_ic(
    predictions: Union[pl.Series, pd.Series, "NDArray[Any]"],
    returns: Union[pl.Series, pd.Series, "NDArray[Any]"],
    method: str = "spearman",
    confidence_intervals: bool = False,
    alpha: float = 0.05,
) -> float | dict[str, float]:
    """Calculate pooled IC across all observations.

    This is a global correlation across the supplied arrays. For cross-sectional
    ranking strategies, prefer :func:`cross_sectional_ic` or
    :func:`cross_sectional_ic_series` so IC is computed per date before reduction.
    """
    return information_coefficient(
        predictions=predictions,
        returns=returns,
        method=method,
        confidence_intervals=confidence_intervals,
        alpha=alpha,
    )
```

            cross_sectional_ic_series

```python
cross_sectional_ic_series(
    predictions,
    returns,
    pred_col="prediction",
    ret_col="forward_return",
    date_col="date",
    entity_col=None,
    method="spearman",
    min_obs=10,
)
```

        Compute a per-date cross-sectional IC time series.
This function computes the Information Coefficient for each time period
(typically daily), enabling temporal analysis of prediction quality.
Declared observation keys must be unique and nonmissing on both inputs.
Only the selected value from each frame participates in the correlation;
extra columns and identical prediction/return column names are unambiguous.
Parameters

predictions : Union[pl.DataFrame, pd.DataFrame]
    DataFrame with predictions, indexed or with date column
returns : Union[pl.DataFrame, pd.DataFrame]
    DataFrame with forward returns, matching predictions structure
pred_col : str, default "prediction"
    Column name for predictions/features
ret_col : str, default "forward_return"
    Column name for forward returns
date_col : str, default "date"
    Column name for dates (for grouping by period)
entity_col : str or list[str] or None, default None
    Entity column(s) for panel data (e.g., "symbol" or ["symbol"]).
    When provided, join includes entity columns to avoid Cartesian
    products. Required for cross-sectional data with multiple
    entities per date.
method : str, default "spearman"
    Correlation method: "spearman" or "pearson"
min_obs : int, default 10
    Minimum observations per period for valid IC calculation
Returns
Union[pl.DataFrame, pd.DataFrame]
    Time series of IC values with columns: [date_col, 'ic', 'n_obs'].
    A date whose IC is undefined - fewer than min_obs valid
    observations, or all predictions or all returns tied so the
    correlation denominator is zero - carries a null ic, never a NaN.
Examples

Panel data with multiple symbols per date
pred_df = pl.DataFrame({
...     "date": ["2024-01-01"] * 4 + ["2024-01-02"] * 4,
...     "symbol": ["SPY", "QQQ", "IWM", "DIA"] * 2,
...     "prediction": np.random.randn(8),
... })
ret_df = pl.DataFrame({
...     "date": ["2024-01-01"] * 4 + ["2024-01-02"] * 4,
...     "symbol": ["SPY", "QQQ", "IWM", "DIA"] * 2,
...     "forward_return": np.random.randn(8) * 0.02,
... })
ic_series = cross_sectional_ic_series(pred_df, ret_df, entity_col="symbol")

              Source code in src/ml4t/diagnostic/metrics/ic.py
```python
176
177
178
179
180
181
182
183
184
185
186
187
188
189
190
191
192
193
194
195
196
197
198
199
200
201
202
203
204
205
206
207
208
209
210
211
212
213
214
215
216
217
218
219
220
221
222
223
224
225
226
227
228
229
230
231
232
233
234
235
236
237
238
239
240
241
242
243
244
245
246
247
248
249
250
251
252
253
254
255
256
257
258
259
260
261
262
263
264
265
266
267
268
269
270
271
272
273
274
275
276
277
278
279
280
281
282
283
284
285
286
287
288
289
290
291
292
293
294
295
296
297
298
299
300
301
302
303
304
305
306
307
308
309
310
311
312
313
314
315
316
317
318
319
320
321
322
323
324
325
326
327
328
329
330
331
332
333
334
335
336
337
338
```
```python
def cross_sectional_ic_series(
    predictions: pl.DataFrame | pd.DataFrame,
    returns: pl.DataFrame | pd.DataFrame,
    pred_col: str = "prediction",
    ret_col: str = "forward_return",
    date_col: str = "date",
    entity_col: str | list[str] | None = None,
    method: str = "spearman",
    min_obs: int = 10,
) -> pl.DataFrame | pd.DataFrame:
    """Compute a per-date cross-sectional IC time series.

    This function computes the Information Coefficient for each time period
    (typically daily), enabling temporal analysis of prediction quality.
    Declared observation keys must be unique and nonmissing on both inputs.
    Only the selected value from each frame participates in the correlation;
    extra columns and identical prediction/return column names are unambiguous.
    Parameters
    ----------
    predictions : Union[pl.DataFrame, pd.DataFrame]
        DataFrame with predictions, indexed or with date column
    returns : Union[pl.DataFrame, pd.DataFrame]
        DataFrame with forward returns, matching predictions structure
    pred_col : str, default "prediction"
        Column name for predictions/features
    ret_col : str, default "forward_return"
        Column name for forward returns
    date_col : str, default "date"
        Column name for dates (for grouping by period)
    entity_col : str or list[str] or None, default None
        Entity column(s) for panel data (e.g., "symbol" or ["symbol"]).
        When provided, join includes entity columns to avoid Cartesian
        products. Required for cross-sectional data with multiple
        entities per date.
    method : str, default "spearman"
        Correlation method: "spearman" or "pearson"
    min_obs : int, default 10
        Minimum observations per period for valid IC calculation

    Returns
    -------
    Union[pl.DataFrame, pd.DataFrame]
        Time series of IC values with columns: [date_col, 'ic', 'n_obs'].
        A date whose IC is undefined - fewer than ``min_obs`` valid
        observations, or all predictions or all returns tied so the
        correlation denominator is zero - carries a null `ic`, never a NaN.

    Examples
    --------
    >>> # Panel data with multiple symbols per date
    >>> pred_df = pl.DataFrame({
    ...     "date": ["2024-01-01"] * 4 + ["2024-01-02"] * 4,
    ...     "symbol": ["SPY", "QQQ", "IWM", "DIA"] * 2,
    ...     "prediction": np.random.randn(8),
    ... })
    >>> ret_df = pl.DataFrame({
    ...     "date": ["2024-01-01"] * 4 + ["2024-01-02"] * 4,
    ...     "symbol": ["SPY", "QQQ", "IWM", "DIA"] * 2,
    ...     "forward_return": np.random.randn(8) * 0.02,
    ... })
    >>> ic_series = cross_sectional_ic_series(pred_df, ret_df, entity_col="symbol")
    """
    output_as_pandas = isinstance(predictions, pd.DataFrame)

    # Build join columns (date + entity for panel data)
    join_on: list[str] = [date_col]
    if entity_col is not None:
        if isinstance(entity_col, str):
            join_on.append(entity_col)
        else:
            join_on.extend(entity_col)
    join_on = list(dict.fromkeys(join_on))

    predictions_pl = (
        predictions
        if isinstance(predictions, pl.DataFrame)
        else pl.from_pandas(cast(pd.DataFrame, predictions))
    )
    returns_pl = (
        returns
        if isinstance(returns, pl.DataFrame)
        else pl.from_pandas(cast(pd.DataFrame, returns))
    )

    _validate_observation_keys(predictions_pl, join_on, "predictions")
    _validate_observation_keys(returns_pl, join_on, "returns")
    predictions_pl, returns_pl = _align_datetime_key_resolution(
        predictions_pl, returns_pl, date_col
    )
    prediction_value, return_value = "__ic_prediction", "__ic_return"
    while prediction_value in join_on:
        prediction_value = "_" + prediction_value
    while return_value in join_on:
        return_value = "_" + return_value
    df = predictions_pl.select(*join_on, pl.col(pred_col).alias(prediction_value)).join(
        returns_pl.select(*join_on, pl.col(ret_col).alias(return_value)),
        on=join_on,
        how="inner",
    )
    pred_col, ret_col = prediction_value, return_value

    if method not in ("spearman", "pearson"):
        raise ValueError(f"Unknown method: {method!r}. Use 'spearman' or 'pearson'.")

    # Vectorized per-date IC via polars: rank within each date group, then
    # correlate ranks per group. This avoids a Python loop over dates.
    valid_expr = pl.col(pred_col).is_finite() & pl.col(ret_col).is_finite()

    if method == "spearman":
        # Set invalid rows to null so rank() leaves them as null within
        # each date group; pl.corr ignores null pairs.
        df_valid = df.with_columns(
            [
                pl.when(valid_expr).then(pl.col(pred_col)).otherwise(None).alias("__pred_valid"),
                pl.when(valid_expr).then(pl.col(ret_col)).otherwise(None).alias("__ret_valid"),
            ]
        ).with_columns(
            [
                pl.col("__pred_valid").rank(method="average").over(date_col).alias("__pred_r"),
                pl.col("__ret_valid").rank(method="average").over(date_col).alias("__ret_r"),
            ]
        )
        p_col, r_col = "__pred_r", "__ret_r"
    else:
        df_valid = df.with_columns(
            [
                pl.when(valid_expr).then(pl.col(pred_col)).otherwise(None).alias("__pred_valid"),
                pl.when(valid_expr).then(pl.col(ret_col)).otherwise(None).alias("__ret_valid"),
            ]
        )
        p_col, r_col = "__pred_valid", "__ret_valid"

    # Preserve every date present in the join, even those where all rows
    # were invalid; such a date gets n_obs=0 and a null IC.
    all_dates = df.select(date_col).unique().sort(date_col)
    grouped = df_valid.group_by(date_col, maintain_order=False).agg(
        [
            valid_expr.sum().alias("n_obs"),
            pl.corr(pl.col(p_col), pl.col(r_col)).alias("ic"),
        ]
    )
    # A date the correlation is undefined for - all predictions or all returns
    # tied, so the denominator is zero - comes back from pl.corr as NaN. Report
    # it as null, the same as a date below min_obs: polars treats NaN and null
    # as different values, and a NaN that survives drop_nulls poisons every
    # downstream mean.
    ic_series_pl = (
        all_dates.join(grouped, on=date_col, how="left")
        .with_columns(
            [
                pl.col("n_obs").fill_null(0),
                pl.when((pl.col("n_obs") >= min_obs) & pl.col("ic").is_finite())
                .then(pl.col("ic"))
                .otherwise(None)
                .alias("ic"),
            ]
        )
        .sort(date_col)
    )

    if output_as_pandas:
        return ic_series_pl.to_pandas()
    return ic_series_pl
```

            cross_sectional_ic

```python
cross_sectional_ic(
    predictions,
    returns,
    pred_col="prediction",
    ret_col="forward_return",
    date_col="date",
    entity_col=None,
    method="spearman",
    min_obs=10,
)
```

        Compute per-date cross-sectional IC and return aggregate statistics.
Returns the canonical non-HAC summary for the valid per-date IC series:
mean, sample standard deviation, t-statistic, p-value, percent positive,
number of periods, and non-annualized IC information ratio.

              Source code in src/ml4t/diagnostic/metrics/ic.py
```python
341
342
343
344
345
346
347
348
349
350
351
352
353
354
355
356
357
358
359
360
361
362
363
364
365
366
367
368
369
370
371
372
373
374
375
376
377
378
379
380
381
382
```
```python
def cross_sectional_ic(
    predictions: pl.DataFrame | pd.DataFrame,
    returns: pl.DataFrame | pd.DataFrame,
    pred_col: str = "prediction",
    ret_col: str = "forward_return",
    date_col: str = "date",
    entity_col: str | list[str] | None = None,
    method: str = "spearman",
    min_obs: int = 10,
) -> dict[str, float | int]:
    """Compute per-date cross-sectional IC and return aggregate statistics.

    Returns the canonical non-HAC summary for the valid per-date IC series:
    mean, sample standard deviation, t-statistic, p-value, percent positive,
    number of periods, and non-annualized IC information ratio.
    """
    ic_df = cross_sectional_ic_series(
        predictions=predictions,
        returns=returns,
        pred_col=pred_col,
        ret_col=ret_col,
        date_col=date_col,
        entity_col=entity_col,
        method=method,
        min_obs=min_obs,
    )

    from ml4t.diagnostic.metrics.ic_inference import compute_ic_summary_stats

    summary = compute_ic_summary_stats(ic_df, ic_col="ic")
    mean_ic = float(summary["mean_ic"])
    std_ic = float(summary["std_ic"])
    ic_ir = mean_ic / std_ic if np.isfinite(std_ic) and std_ic > 0 else np.nan
    return {
        "ic_mean": mean_ic,
        "ic_std": std_ic,
        "ic_t": float(summary["t_stat"]),
        "p_value": float(summary["p_value"]),
        "pct_positive": float(summary["pct_positive"]),
        "n_periods": int(summary["n_periods"]),
        "ic_ir": float(ic_ir),
    }
```

            compute_ic_summary_stats

```python
compute_ic_summary_stats(ic_series, ic_col='ic')
```

        Compute naive summary stats for an IC time series.
This is the canonical non-HAC summary used by signal-level diagnostics and
simple fallback paths where robust autocorrelation adjustment is disabled.

              Source code in src/ml4t/diagnostic/metrics/ic_inference.py
```python
39
40
41
42
43
44
45
46
47
48
49
50
51
52
53
54
55
56
57
58
59
60
61
62
63
64
65
66
67
68
69
70
71
72
73
74
75
76
77
78
79
80
81
82
```
```python
def compute_ic_summary_stats(
    ic_series: Union[pl.DataFrame, pd.DataFrame, "NDArray[Any]", list[float]],
    ic_col: str = "ic",
) -> dict[str, float | int]:
    """Compute naive summary stats for an IC time series.

    This is the canonical non-HAC summary used by signal-level diagnostics and
    simple fallback paths where robust autocorrelation adjustment is disabled.
    """
    ic_values: NDArray[Any]
    if isinstance(ic_series, pl.DataFrame | pd.DataFrame):
        if isinstance(ic_series, pl.DataFrame):
            ic_values = ic_series[ic_col].to_numpy()
        else:
            ic_values = ic_series[ic_col].to_numpy()
    else:
        ic_values = np.asarray(ic_series).flatten()

    ic_clean: NDArray[Any] = ic_values[~np.isnan(ic_values)]
    n = len(ic_clean)

    if n == 0:
        return {
            "mean_ic": np.nan,
            "std_ic": np.nan,
            "t_stat": np.nan,
            "p_value": np.nan,
            "pct_positive": np.nan,
            "n_periods": n,
        }

    mean_ic = float(np.mean(ic_clean))
    std_ic = float(np.std(ic_clean, ddof=1)) if n > 1 else np.nan
    t_stat = mean_ic / (std_ic / np.sqrt(n)) if std_ic > 0 else np.nan
    p_value = 2 * stats.t.sf(abs(t_stat), df=n - 1) if not np.isnan(t_stat) else np.nan

    return {
        "mean_ic": mean_ic,
        "std_ic": std_ic,
        "t_stat": float(t_stat),
        "p_value": float(p_value),
        "pct_positive": float(np.mean(ic_clean > 0)),
        "n_periods": n,
    }
```

            compute_ic_hac_stats

```python
compute_ic_hac_stats(
    ic_series,
    ic_col="ic",
    maxlags=None,
    label_horizon=None,
    kernel="bartlett",
    use_correction=True,
    allow_naive_fallback=False,
)
```

        Compute HAC-adjusted significance statistics for IC time series.
Uses Newey-West HAC (Heteroskedasticity and Autocorrelation Consistent)
standard errors to account for autocorrelation in IC time series. This
provides robust t-statistics and p-values when IC exhibits serial correlation.
The Newey-West estimator accounts for:
1. Heteroskedasticity: Non-constant variance in IC over time
2. Autocorrelation: Serial correlation in IC values
3. Lag selection: Automatic selection of optimal lag window
Parameters
ic_series : Union[pl.DataFrame, pd.DataFrame, np.ndarray]
    Time series of IC values (from cross_sectional_ic_series)
ic_col : str, default "ic"
    Column name for IC values (if DataFrame)
maxlags : int | None, default None
    Maximum lag for HAC adjustment. If None, uses Newey-West formula:
    maxlags = floor(4 * (T/100)^(2/9))
    where T is the sample size. For overlapping forward-return labels,
    pass label_horizon so the lag is at least label_horizon - 1.
label_horizon : int | None, default None
    Forward-return horizon used to build the IC series. If provided and
    maxlags is None, the HAC lag is
    max(label_horizon - 1, Newey-West auto) capped at T // 2.
    Pass the actual horizon when forward-return labels overlap. When both
    this value and maxlags are omitted, the function warns before using
    the generic Newey-West bandwidth.
kernel : str, default "bartlett"
    Kernel function for lag weighting:
    - "bartlett": Triangular kernel (Newey-West default)
    - "uniform": Equal weights
    - "parzen": Parzen kernel
use_correction : bool, default True
    Apply statsmodels' finite-sample degrees-of-freedom correction. The
    HAC covariance matrix is multiplied by n / (n - k), where n
    is the number of observations and k is the number of regression
    parameters. This intercept-only mean test has k = 1.
allow_naive_fallback : bool, default False
    Return the naive standard error if HAC covariance computation fails.
    The fallback emits a RuntimeWarning and sets used_naive_fallback.
    By default, a failed HAC computation raises RuntimeError.
Returns
dict[str, float | int | bool | str]
    Dictionary with HAC-adjusted statistics:
    - mean_ic: Mean IC across time series
    - hac_se: HAC-adjusted standard error
    - t_stat: t-statistic (mean_ic / hac_se)
    - p_value: Two-tailed p-value for H0: IC = 0
    - n_periods: Number of observations
    - effective_lags: Number of lags used in HAC adjustment
    - naive_se: Standard OLS standard error (for comparison)
    - naive_t_stat: Naive t-statistic without HAC adjustment
    - used_naive_fallback: Whether HAC failure caused substitution of the
      naive standard error
    - kernel: Kernel used for lag weighting
    - use_correction: Whether the finite-sample correction was requested
      for the HAC estimate. When used_naive_fallback is true, no HAC
      covariance estimate was returned.
Raises
ValueError
    If kernel is unknown.
RuntimeError
    If HAC covariance computation fails and allow_naive_fallback is false.
Examples

Compute IC series first
ic_series = cross_sectional_ic_series(pred_df, ret_df)
Compute HAC-adjusted statistics
stats = compute_ic_hac_stats(ic_series, label_horizon=1)
print(f"Mean IC: {stats['mean_ic']:.4f}")
print(f"HAC t-stat: {stats['t_stat']:.2f}")
print(f"P-value: {stats['p_value']:.4f}")
print(f"Significant: {stats['p_value'] < 0.05}")
Mean IC: 0.0234
HAC t-stat: 2.14
P-value: 0.0327
Significant: True
Compare with naive statistics
print(f"Naive t-stat: {stats['naive_t_stat']:.2f}")
print(f"HAC adjustment factor: {stats['naive_se'] / stats['hac_se']:.2f}x")
Naive t-stat: 3.45
HAC adjustment factor: 1.61x

Notes
HAC Adjustment Interpretation:
- HAC SE > Naive SE: Positive autocorrelation detected
- HAC SE < Naive SE: Negative autocorrelation (rare)
- HAC SE ~ Naive SE: Little autocorrelation

  The Newey-West automatic lag selection formula is
  maxlags = floor(4 * (T/100)^(2/9))
        For overlapping h-period forward-return labels, the lag should be at least
h-1 because overlap mechanically induces MA(h-1) serial dependence in the
daily IC series. Pass label_horizon=h to use this horizon-aware
bandwidth.
For example:
- T=100 -> maxlags=4
- T=252 -> maxlags=4
- T=500 -> maxlags=5
References
.. [1] Newey, W. K., & West, K. D. (1987). "A Simple, Positive Semi-Definite,
       Heteroskedasticity and Autocorrelation Consistent Covariance Matrix."
       Econometrica, 55(3), 703-708.
.. [2] Andrews, D. W. K. (1991). "Heteroskedasticity and Autocorrelation
       Consistent Covariance Matrix Estimation." Econometrica, 59(3), 817-858.

              Source code in src/ml4t/diagnostic/metrics/ic_inference.py
```python
 85
 86
 87
 88
 89
 90
 91
 92
 93
 94
 95
 96
 97
 98
 99
100
101
102
103
104
105
106
107
108
109
110
111
112
113
114
115
116
117
118
119
120
121
122
123
124
125
126
127
128
129
130
131
132
133
134
135
136
137
138
139
140
141
142
143
144
145
146
147
148
149
150
151
152
153
154
155
156
157
158
159
160
161
162
163
164
165
166
167
168
169
170
171
172
173
174
175
176
177
178
179
180
181
182
183
184
185
186
187
188
189
190
191
192
193
194
195
196
197
198
199
200
201
202
203
204
205
206
207
208
209
210
211
212
213
214
215
216
217
218
219
220
221
222
223
224
225
226
227
228
229
230
231
232
233
234
235
236
237
238
239
240
241
242
243
244
245
246
247
248
249
250
251
252
253
254
255
256
257
258
259
260
261
262
263
264
265
266
267
268
269
270
271
272
273
274
275
276
277
278
279
280
281
282
283
284
285
286
287
288
289
290
291
292
293
294
295
296
297
298
299
300
301
302
303
304
305
306
307
308
309
310
311
312
313
314
315
316
317
318
319
320
321
322
```
```python
def compute_ic_hac_stats(
    ic_series: Union[pl.DataFrame, pd.DataFrame, "NDArray[Any]"],
    ic_col: str = "ic",
    maxlags: int | None = None,
    label_horizon: int | None = None,
    kernel: str = "bartlett",
    use_correction: bool = True,
    allow_naive_fallback: bool = False,
) -> ICHACStats:
    """Compute HAC-adjusted significance statistics for IC time series.

    Uses Newey-West HAC (Heteroskedasticity and Autocorrelation Consistent)
    standard errors to account for autocorrelation in IC time series. This
    provides robust t-statistics and p-values when IC exhibits serial correlation.

    The Newey-West estimator accounts for:
    1. Heteroskedasticity: Non-constant variance in IC over time
    2. Autocorrelation: Serial correlation in IC values
    3. Lag selection: Automatic selection of optimal lag window

    Parameters
    ----------
    ic_series : Union[pl.DataFrame, pd.DataFrame, np.ndarray]
        Time series of IC values (from cross_sectional_ic_series)
    ic_col : str, default "ic"
        Column name for IC values (if DataFrame)
    maxlags : int | None, default None
        Maximum lag for HAC adjustment. If None, uses Newey-West formula:
        maxlags = floor(4 * (T/100)^(2/9))
        where T is the sample size. For overlapping forward-return labels,
        pass ``label_horizon`` so the lag is at least ``label_horizon - 1``.
    label_horizon : int | None, default None
        Forward-return horizon used to build the IC series. If provided and
        ``maxlags`` is None, the HAC lag is
        ``max(label_horizon - 1, Newey-West auto)`` capped at ``T // 2``.
        Pass the actual horizon when forward-return labels overlap. When both
        this value and ``maxlags`` are omitted, the function warns before using
        the generic Newey-West bandwidth.
    kernel : str, default "bartlett"
        Kernel function for lag weighting:
        - "bartlett": Triangular kernel (Newey-West default)
        - "uniform": Equal weights
        - "parzen": Parzen kernel
    use_correction : bool, default True
        Apply statsmodels' finite-sample degrees-of-freedom correction. The
        HAC covariance matrix is multiplied by ``n / (n - k)``, where ``n``
        is the number of observations and ``k`` is the number of regression
        parameters. This intercept-only mean test has ``k = 1``.
    allow_naive_fallback : bool, default False
        Return the naive standard error if HAC covariance computation fails.
        The fallback emits a RuntimeWarning and sets ``used_naive_fallback``.
        By default, a failed HAC computation raises RuntimeError.

    Returns
    -------
    dict[str, float | int | bool | str]
        Dictionary with HAC-adjusted statistics:
        - mean_ic: Mean IC across time series
        - hac_se: HAC-adjusted standard error
        - t_stat: t-statistic (mean_ic / hac_se)
        - p_value: Two-tailed p-value for H0: IC = 0
        - n_periods: Number of observations
        - effective_lags: Number of lags used in HAC adjustment
        - naive_se: Standard OLS standard error (for comparison)
        - naive_t_stat: Naive t-statistic without HAC adjustment
        - used_naive_fallback: Whether HAC failure caused substitution of the
          naive standard error
        - kernel: Kernel used for lag weighting
        - use_correction: Whether the finite-sample correction was requested
          for the HAC estimate. When ``used_naive_fallback`` is true, no HAC
          covariance estimate was returned.

    Raises
    ------
    ValueError
        If ``kernel`` is unknown.
    RuntimeError
        If HAC covariance computation fails and ``allow_naive_fallback`` is false.

    Examples
    --------
    >>> # Compute IC series first
    >>> ic_series = cross_sectional_ic_series(pred_df, ret_df)
    >>>
    >>> # Compute HAC-adjusted statistics
    >>> stats = compute_ic_hac_stats(ic_series, label_horizon=1)
    >>> print(f"Mean IC: {stats['mean_ic']:.4f}")
    >>> print(f"HAC t-stat: {stats['t_stat']:.2f}")
    >>> print(f"P-value: {stats['p_value']:.4f}")
    >>> print(f"Significant: {stats['p_value'] < 0.05}")
    Mean IC: 0.0234
    HAC t-stat: 2.14
    P-value: 0.0327
    Significant: True
    >>>
    >>> # Compare with naive statistics
    >>> print(f"Naive t-stat: {stats['naive_t_stat']:.2f}")
    >>> print(f"HAC adjustment factor: {stats['naive_se'] / stats['hac_se']:.2f}x")
    Naive t-stat: 3.45
    HAC adjustment factor: 1.61x

    Notes
    -----
    HAC Adjustment Interpretation:
    - HAC SE > Naive SE: Positive autocorrelation detected
    - HAC SE < Naive SE: Negative autocorrelation (rare)
    - HAC SE ~ Naive SE: Little autocorrelation

    The Newey-West automatic lag selection formula is:
        maxlags = floor(4 * (T/100)^(2/9))

    For overlapping h-period forward-return labels, the lag should be at least
    h-1 because overlap mechanically induces MA(h-1) serial dependence in the
    daily IC series. Pass ``label_horizon=h`` to use this horizon-aware
    bandwidth.

    For example:
    - T=100 -> maxlags=4
    - T=252 -> maxlags=4
    - T=500 -> maxlags=5

    References
    ----------
    .. [1] Newey, W. K., & West, K. D. (1987). "A Simple, Positive Semi-Definite,
           Heteroskedasticity and Autocorrelation Consistent Covariance Matrix."
           Econometrica, 55(3), 703-708.
    .. [2] Andrews, D. W. K. (1991). "Heteroskedasticity and Autocorrelation
           Consistent Covariance Matrix Estimation." Econometrica, 59(3), 817-858.
    """
    weights_func = _get_kernel_weights(kernel)

    # Extract IC values
    ic_values: NDArray[Any]
    if isinstance(ic_series, pl.DataFrame | pd.DataFrame):
        is_polars = isinstance(ic_series, pl.DataFrame)
        if is_polars:
            ic_values = ic_series[ic_col].to_numpy()
        else:
            ic_values = cast(pd.DataFrame, ic_series)[ic_col].to_numpy()
    else:
        ic_values = np.asarray(ic_series).flatten()

    # Remove NaN values
    ic_clean: NDArray[Any] = ic_values[~np.isnan(ic_values)]

    # Validate sufficient data
    n = len(ic_clean)
    if n < 3:
        return {
            "mean_ic": np.nan,
            "hac_se": np.nan,
            "t_stat": np.nan,
            "p_value": np.nan,
            "n_periods": n,
            "effective_lags": 0,
            "naive_se": np.nan,
            "naive_t_stat": np.nan,
            "used_naive_fallback": False,
            "kernel": kernel,
            "use_correction": use_correction,
        }

    # Compute mean IC
    mean_ic = float(np.mean(ic_clean))

    # Compute naive (OLS) standard error
    naive_var = float(np.var(ic_clean, ddof=1))  # Sample variance
    naive_se = np.sqrt(naive_var / n)  # Standard error of mean
    naive_t_stat = mean_ic / naive_se if naive_se > 0 else np.nan

    if maxlags is None:
        if label_horizon is None:
            warnings.warn(
                "label_horizon was not provided; the automatic HAC bandwidth may be "
                "anti-conservative for overlapping forward-return labels",
                UserWarning,
                stacklevel=2,
            )
            maxlags = _newey_west_lag(n)
        else:
            maxlags = _newey_west_lag(n, label_horizon)
    else:
        maxlags = max(0, min(int(maxlags), n // 2))

    # Fit OLS model: IC ~ constant (testing if mean IC != 0)
    # This is equivalent to a one-sample t-test
    exog = np.ones((n, 1))  # Just constant term
    y = ic_clean.reshape(-1, 1)
    # Compute HAC covariance matrix
    used_naive_fallback = False
    try:
        # Fit OLS model
        model = OLS(y, exog)
        ols_results = model.fit()

        # Get HAC-robust covariance matrix
        hac_cov = cov_hac(
            ols_results,
            nlags=maxlags,
            weights_func=weights_func,
            use_correction=use_correction,
        )

        # Extract HAC variance (it's a 1x1 matrix for the constant)
        hac_var = hac_cov[0, 0]
        hac_se = np.sqrt(hac_var)

    except Exception as exc:
        if not allow_naive_fallback:
            raise RuntimeError("HAC covariance computation failed") from exc
        warnings.warn(
            f"HAC covariance computation failed; using naive standard error: {exc}",
            RuntimeWarning,
            stacklevel=2,
        )
        hac_se = naive_se
        used_naive_fallback = True

    # Compute HAC-adjusted t-statistic
    t_stat = mean_ic / hac_se if hac_se > 0 else np.nan

    # Compute two-tailed p-value
    # Use t-distribution with n-1 degrees of freedom
    p_value = 2 * stats.t.sf(abs(t_stat), df=n - 1) if not np.isnan(t_stat) else np.nan

    return {
        "mean_ic": float(mean_ic),
        "hac_se": float(hac_se),
        "t_stat": float(t_stat),
        "p_value": float(p_value),
        "n_periods": n,
        "effective_lags": maxlags,
        "naive_se": float(naive_se),
        "naive_t_stat": float(naive_t_stat),
        "used_naive_fallback": used_naive_fallback,
        "kernel": kernel,
        "use_correction": use_correction,
    }
```

            compute_ic_decay

```python
compute_ic_decay(
    predictions,
    prices,
    horizons=None,
    pred_col="prediction",
    price_col="close",
    date_col="date",
    group_col=None,
    method="spearman",
    estimate_half_life=True,
)
```

        Analyze how IC decays over prediction horizons.
Computes IC at multiple forward-looking horizons to understand how long
predictions retain predictive power. Faster IC decay indicates shorter
signal persistence.
This is critical for:
1. Determining optimal holding periods
2. Understanding alpha decay dynamics
3. Identifying when to retrain models
4. Avoiding stale predictions
Parameters
predictions : Union[pl.DataFrame, pd.DataFrame]
    DataFrame with predictions, must have pred_col, date_col, and optionally group_col
prices : Union[pl.DataFrame, pd.DataFrame]
    DataFrame with prices, must have price_col, date_col, and optionally group_col
horizons : list[int] | None, default None
    List of forward horizons in days. If None, uses 1, 2, 5, 10, and 21.
pred_col : str, default "prediction"
    Column name for predictions
price_col : str, default "close"
    Column name for prices
date_col : str, default "date"
    Column name for dates
group_col : str | None, default None
    Column name for grouping (e.g., "symbol" for multi-asset)
method : str, default "spearman"
    Correlation method: "spearman" or "pearson"
estimate_half_life : bool, default True
    Whether to estimate IC half-life (horizon where IC drops to 50% of initial)
Returns
dict[str, Any]
    Dictionary with decay analysis:
    - ic_by_horizon: dict mapping horizon -> IC value
    - horizons: list of horizons analyzed
    - decay_rate: exponential decay rate (if estimable)
    - half_life: estimated half-life in days (if estimate_half_life=True)
    - optimal_horizon: horizon with highest IC
    - n_observations: aligned non-NaN prediction/return pairs per horizon.
      Counts can be positive even when IC is undefined (e.g., constant inputs).
Examples

Analyze IC decay for multi-asset predictions
decay = compute_ic_decay(
...     predictions=pred_df,
...     prices=price_df,
...     horizons=[1, 2, 5, 10, 21],
...     group_col="symbol"
... )
print(f"IC at 1-day: {decay['ic_by_horizon'].get(1):.3f}")
print(f"IC at 21-day: {decay['ic_by_horizon'].get(21):.3f}")
print(f"Half-life: {decay['half_life']:.1f} days")
print(f"Optimal horizon: {decay['optimal_horizon']} days")
IC at 1-day: 0.045
IC at 21-day: 0.012
Half-life: 8.3 days
Optimal horizon: 1 days

Notes
IC Decay Patterns:
- Fast decay: IC drops >50% within 5 days -> high-frequency signal
- Moderate decay: IC half-life 5-20 days -> medium-term signal
- Slow decay: IC half-life >20 days -> long-term signal
- No decay: IC stable -> structural/fundamental signal

  Half-life is estimated by fitting exponential decay
  IC(h) = IC(0) * exp(-lambda * h)
half_life = ln(2) / lambda
        Optimal horizon is the horizon with maximum IC, useful for determining
best rebalancing frequency.
References
.. [1] Kakushadze, Z. (2016). "101 Formulaic Alphas." Wilmott, 2016(84), 72-81.

              Source code in src/ml4t/diagnostic/metrics/ic_inference.py
```python
377
378
379
380
381
382
383
384
385
386
387
388
389
390
391
392
393
394
395
396
397
398
399
400
401
402
403
404
405
406
407
408
409
410
411
412
413
414
415
416
417
418
419
420
421
422
423
424
425
426
427
428
429
430
431
432
433
434
435
436
437
438
439
440
441
442
443
444
445
446
447
448
449
450
451
452
453
454
455
456
457
458
459
460
461
462
463
464
465
466
467
468
469
470
471
472
473
474
475
476
477
478
479
480
481
482
483
484
485
486
487
488
489
490
491
492
493
494
495
496
497
498
499
500
501
502
503
504
505
506
507
508
509
510
511
512
513
514
515
516
517
518
519
520
521
522
523
524
525
526
527
528
529
530
531
532
533
534
535
536
537
538
539
540
541
542
543
544
545
546
547
548
549
550
551
552
553
554
555
556
557
558
559
560
561
562
```
```python
def compute_ic_decay(
    predictions: pl.DataFrame | pd.DataFrame,
    prices: pl.DataFrame | pd.DataFrame,
    horizons: list[int] | None = None,
    pred_col: str = "prediction",
    price_col: str = "close",
    date_col: str = "date",
    group_col: str | None = None,
    method: str = "spearman",
    estimate_half_life: bool = True,
) -> dict[str, Any]:
    """Analyze how IC decays over prediction horizons.

    Computes IC at multiple forward-looking horizons to understand how long
    predictions retain predictive power. Faster IC decay indicates shorter
    signal persistence.

    This is critical for:
    1. Determining optimal holding periods
    2. Understanding alpha decay dynamics
    3. Identifying when to retrain models
    4. Avoiding stale predictions

    Parameters
    ----------
    predictions : Union[pl.DataFrame, pd.DataFrame]
        DataFrame with predictions, must have pred_col, date_col, and optionally group_col
    prices : Union[pl.DataFrame, pd.DataFrame]
        DataFrame with prices, must have price_col, date_col, and optionally group_col
    horizons : list[int] | None, default None
        List of forward horizons in days. If None, uses 1, 2, 5, 10, and 21.
    pred_col : str, default "prediction"
        Column name for predictions
    price_col : str, default "close"
        Column name for prices
    date_col : str, default "date"
        Column name for dates
    group_col : str | None, default None
        Column name for grouping (e.g., "symbol" for multi-asset)
    method : str, default "spearman"
        Correlation method: "spearman" or "pearson"
    estimate_half_life : bool, default True
        Whether to estimate IC half-life (horizon where IC drops to 50% of initial)

    Returns
    -------
    dict[str, Any]
        Dictionary with decay analysis:
        - ic_by_horizon: dict mapping horizon -> IC value
        - horizons: list of horizons analyzed
        - decay_rate: exponential decay rate (if estimable)
        - half_life: estimated half-life in days (if estimate_half_life=True)
        - optimal_horizon: horizon with highest IC
        - n_observations: aligned non-NaN prediction/return pairs per horizon.
          Counts can be positive even when IC is undefined (e.g., constant inputs).

    Examples
    --------
    >>> # Analyze IC decay for multi-asset predictions
    >>> decay = compute_ic_decay(
    ...     predictions=pred_df,
    ...     prices=price_df,
    ...     horizons=[1, 2, 5, 10, 21],
    ...     group_col="symbol"
    ... )
    >>> print(f"IC at 1-day: {decay['ic_by_horizon'].get(1):.3f}")
    >>> print(f"IC at 21-day: {decay['ic_by_horizon'].get(21):.3f}")
    >>> print(f"Half-life: {decay['half_life']:.1f} days")
    >>> print(f"Optimal horizon: {decay['optimal_horizon']} days")
    IC at 1-day: 0.045
    IC at 21-day: 0.012
    Half-life: 8.3 days
    Optimal horizon: 1 days

    Notes
    -----
    IC Decay Patterns:
    - Fast decay: IC drops >50% within 5 days -> high-frequency signal
    - Moderate decay: IC half-life 5-20 days -> medium-term signal
    - Slow decay: IC half-life >20 days -> long-term signal
    - No decay: IC stable -> structural/fundamental signal

    Half-life is estimated by fitting exponential decay:
        IC(h) = IC(0) * exp(-lambda * h)
        half_life = ln(2) / lambda

    Optimal horizon is the horizon with maximum IC, useful for determining
    best rebalancing frequency.

    References
    ----------
    .. [1] Kakushadze, Z. (2016). "101 Formulaic Alphas." Wilmott, 2016(84), 72-81.
    """
    # Set default horizons if not provided
    if horizons is None:
        horizons = [1, 2, 5, 10, 21]

    # Ensure horizons are sorted
    horizons = sorted(horizons)

    ic_by_horizon, n_obs_by_horizon = _ic_by_horizon_with_counts(
        predictions=predictions,
        prices=prices,
        horizons=horizons,
        pred_col=pred_col,
        price_col=price_col,
        date_col=date_col,
        group_col=group_col,
        method=method,
    )

    # Find optimal horizon (highest absolute IC)
    optimal_ic: float
    optimal_horizon: int | None
    if ic_by_horizon:
        optimal_horizon = max(ic_by_horizon.keys(), key=lambda h: abs(ic_by_horizon[h]))
        optimal_ic = ic_by_horizon[optimal_horizon]
    else:
        optimal_horizon = None
        optimal_ic = np.nan

    # Estimate decay rate and half-life
    decay_rate = np.nan
    half_life = np.nan

    if estimate_half_life and len(ic_by_horizon) >= 2:
        # Extract horizons and IC values for fitting
        h_vals = np.array(list(ic_by_horizon.keys()))
        ic_vals = np.array([ic_by_horizon[h] for h in h_vals])

        # Remove NaN values
        valid_mask = ~np.isnan(ic_vals)
        h_vals = h_vals[valid_mask]
        ic_vals = ic_vals[valid_mask]

        if len(h_vals) >= 2 and np.all(ic_vals > 0):
            # Fit exponential decay: IC(h) = IC(0) * exp(-lambda * h)
            # Take log: ln(IC(h)) = ln(IC(0)) - lambda * h
            # This is linear regression: y = a + b*x where b = -lambda

            try:
                log_ic = np.log(ic_vals)

                # Linear regression
                coeffs = np.polyfit(h_vals, log_ic, deg=1)
                decay_rate = -coeffs[0]  # -lambda from the linear fit

                # Half-life: t_{1/2} = ln(2) / lambda
                if decay_rate > 0:
                    half_life = np.log(2) / decay_rate
                elif decay_rate < 0:
                    # Negative decay rate means IC is increasing (unusual)
                    half_life = np.inf
                else:
                    half_life = np.nan

            except (ValueError, np.linalg.LinAlgError):
                # Fitting failed (e.g., all IC values identical)
                decay_rate = np.nan
                half_life = np.nan

        elif len(h_vals) >= 2:
            # Can't fit exponential if IC values are not all positive
            # Try fitting to absolute values
            try:
                abs_ic_vals = np.abs(ic_vals)
                if np.all(abs_ic_vals > 0):
                    log_abs_ic = np.log(abs_ic_vals)
                    coeffs = np.polyfit(h_vals, log_abs_ic, deg=1)
                    decay_rate = -coeffs[0]

                    half_life = np.log(2) / decay_rate if decay_rate > 0 else np.nan
            except (ValueError, np.linalg.LinAlgError):
                pass

    return {
        "ic_by_horizon": ic_by_horizon,
        "horizons": horizons,
        "decay_rate": float(decay_rate) if not np.isnan(decay_rate) else None,
        "half_life": float(half_life)
        if not np.isnan(half_life) and not np.isinf(half_life)
        else None,
        "optimal_horizon": optimal_horizon,
        "optimal_ic": optimal_ic if not np.isnan(optimal_ic) else None,
        "n_observations": n_obs_by_horizon,
    }
```

            compute_conditional_ic

```python
compute_conditional_ic(
    feature_a,
    feature_b,
    forward_returns,
    date_col=None,
    group_col=None,
    n_quantiles=5,
    method="spearman",
    min_periods=10,
)
```

        Compute IC of feature_a conditional on quantiles of feature_b.
This measures how feature_a's predictive power varies across different
regimes defined by feature_b. Strong variation suggests feature interaction,
which is critical for understanding when features work best.
This is a key ingredient for the Feature Interaction Tear Sheet, enabling
analysis like: "Does momentum (feature_a) work better in high or low
volatility (feature_b) regimes?"
Parameters
feature_a : DataFrame/Series/ndarray
    Feature to evaluate (IC will be computed for this)
    If DataFrame with date_col/group_col, will compute IC per date
    If Series/array, must align with feature_b and forward_returns
feature_b : DataFrame/Series/ndarray
    Conditioning feature (used to create quantile bins)
    Must match feature_a structure
forward_returns : DataFrame/Series/ndarray
    Forward returns to predict
    Must match feature_a structure
date_col : str | None, default None
    Column name for dates (for panel data grouping)
    If specified, quantiles computed cross-sectionally per date
group_col : str | None, default None
    Column name for groups/assets (for panel data)
n_quantiles : int, default 5
    Number of quantile bins for feature_b
method : str, default "spearman"
    Correlation method: "spearman" or "pearson"
min_periods : int, default 10
    Minimum observations per quantile for valid IC calculation
Returns
dict[str, Any]
    Dictionary with:
    - quantile_ics: IC of feature_a in each quantile of feature_b (array)
    - quantile_labels: Labels for each quantile (list of str)
    - quantile_bounds: Mean value of feature_b in each quantile (dict)
    - ic_variation: Std dev of ICs across quantiles (float)
    - ic_range: Max - min IC (float)
    - significance_pvalue: Friedman-test p-value for repeated per-date ICs,
      or None when the input cannot support inference
    - test_statistic: Friedman chi-squared statistic, or None
    - n_quantiles: Number of quantiles (int)
    - n_obs_per_quantile: Observations in each quantile (dict)
    - interpretation: Automated insight generation (str)
Examples

import numpy as np
import pandas as pd
Does momentum work better in high or low volatility?
np.random.seed(42)
n = 1000
volatility = np.random.randn(n)
momentum = np.random.randn(n)
Returns depend on momentum only when volatility is high
noise = 0.1 * np.random.randn(n)
returns = np.where(volatility > 0, momentum + noise, noise)
result = compute_conditional_ic(momentum, volatility, returns)
print(f"IC Range: {result['ic_range']:.3f}")
print(result["significance_pvalue"])
print(result['interpretation'])
IC Range: 0.234
None
Descriptive interaction signal: IC varies across quantiles with range=0.234 and std=0.091. Statistical significance requires panel data with repeated per-date IC observations.

Notes
Use Cases:
- Regime-dependent feature effectiveness
- Feature interaction discovery
- Risk factor analysis (does alpha persist in different market conditions?)
- Conditional portfolio construction
Panel Data Handling:
When date_col is specified, quantiles are computed WITHIN each cross-section
(date) to avoid lookahead bias. This ensures quantile bins are time-consistent.
Statistical Significance:
Panel inputs with date_col use a Friedman test across matched per-date
IC observations in each conditioning quantile. Ungrouped inputs provide one
aggregate IC per quantile and therefore return no p-value.
Comparison to SHAP Interactions:
- Conditional IC: Fast, interpretable, requires no model, pairwise only
- SHAP interactions: Slow, model-specific, captures complex interactions
Use conditional IC for quick screening, SHAP for deep dive on specific pairs
References
This metric combines concepts from:
- Alphalens factor analysis (cross-sectional IC)
- Conditional independence testing
- Interaction effect analysis from experimental design

              Source code in src/ml4t/diagnostic/metrics/conditional.py
```python
 87
 88
 89
 90
 91
 92
 93
 94
 95
 96
 97
 98
 99
100
101
102
103
104
105
106
107
108
109
110
111
112
113
114
115
116
117
118
119
120
121
122
123
124
125
126
127
128
129
130
131
132
133
134
135
136
137
138
139
140
141
142
143
144
145
146
147
148
149
150
151
152
153
154
155
156
157
158
159
160
161
162
163
164
165
166
167
168
169
170
171
172
173
174
175
176
177
178
179
180
181
182
183
184
185
186
187
188
189
190
191
192
193
194
195
196
197
198
199
200
201
202
203
204
205
206
207
208
209
210
211
212
213
214
215
216
217
218
219
220
221
222
223
224
225
226
227
228
229
230
231
232
233
234
235
236
237
238
239
240
241
242
243
244
245
246
247
248
249
250
251
252
253
254
255
256
257
258
259
260
261
262
263
264
265
266
267
268
269
270
271
272
273
274
275
276
277
278
279
280
281
282
283
284
285
286
287
288
289
290
291
292
293
294
295
296
297
298
299
300
301
302
303
304
305
306
307
308
309
310
311
312
313
314
315
316
317
318
319
320
321
322
323
324
325
326
327
328
329
330
331
332
333
334
335
336
337
338
339
340
341
342
343
344
345
346
347
348
349
350
351
352
353
354
355
356
357
358
359
360
361
362
363
364
365
366
367
368
369
370
371
372
373
374
375
376
377
378
379
380
381
382
383
384
385
386
387
388
389
390
391
392
393
394
395
396
397
398
399
400
401
402
403
404
405
406
407
408
409
410
411
412
413
414
415
416
417
418
419
420
421
422
423
424
425
426
427
428
429
430
431
432
433
434
435
436
437
438
439
440
441
442
443
444
445
446
447
448
449
450
451
452
453
454
455
456
457
458
459
460
```
```python
def compute_conditional_ic(
    feature_a: Union[pl.DataFrame, pd.DataFrame, pl.Series, pd.Series, "NDArray[Any]"],
    feature_b: Union[pl.DataFrame, pd.DataFrame, pl.Series, pd.Series, "NDArray[Any]"],
    forward_returns: Union[pl.DataFrame, pd.DataFrame, pl.Series, pd.Series, "NDArray[Any]"],
    date_col: str | None = None,
    group_col: str | None = None,
    n_quantiles: int = 5,
    method: str = "spearman",
    min_periods: int = 10,
) -> dict[str, Any]:
    """Compute IC of feature_a conditional on quantiles of feature_b.

    This measures how feature_a's predictive power varies across different
    regimes defined by feature_b. Strong variation suggests feature interaction,
    which is critical for understanding when features work best.

    This is a key ingredient for the Feature Interaction Tear Sheet, enabling
    analysis like: "Does momentum (feature_a) work better in high or low
    volatility (feature_b) regimes?"

    Parameters
    ----------
    feature_a : DataFrame/Series/ndarray
        Feature to evaluate (IC will be computed for this)
        If DataFrame with date_col/group_col, will compute IC per date
        If Series/array, must align with feature_b and forward_returns
    feature_b : DataFrame/Series/ndarray
        Conditioning feature (used to create quantile bins)
        Must match feature_a structure
    forward_returns : DataFrame/Series/ndarray
        Forward returns to predict
        Must match feature_a structure
    date_col : str | None, default None
        Column name for dates (for panel data grouping)
        If specified, quantiles computed cross-sectionally per date
    group_col : str | None, default None
        Column name for groups/assets (for panel data)
    n_quantiles : int, default 5
        Number of quantile bins for feature_b
    method : str, default "spearman"
        Correlation method: "spearman" or "pearson"
    min_periods : int, default 10
        Minimum observations per quantile for valid IC calculation

    Returns
    -------
    dict[str, Any]
        Dictionary with:
        - quantile_ics: IC of feature_a in each quantile of feature_b (array)
        - quantile_labels: Labels for each quantile (list of str)
        - quantile_bounds: Mean value of feature_b in each quantile (dict)
        - ic_variation: Std dev of ICs across quantiles (float)
        - ic_range: Max - min IC (float)
        - significance_pvalue: Friedman-test p-value for repeated per-date ICs,
          or None when the input cannot support inference
        - test_statistic: Friedman chi-squared statistic, or None
        - n_quantiles: Number of quantiles (int)
        - n_obs_per_quantile: Observations in each quantile (dict)
        - interpretation: Automated insight generation (str)

    Examples
    --------
    >>> import numpy as np
    >>> import pandas as pd
    >>>
    >>> # Does momentum work better in high or low volatility?
    >>> np.random.seed(42)
    >>> n = 1000
    >>> volatility = np.random.randn(n)
    >>> momentum = np.random.randn(n)
    >>> # Returns depend on momentum only when volatility is high
    >>> noise = 0.1 * np.random.randn(n)
    >>> returns = np.where(volatility > 0, momentum + noise, noise)
    >>>
    >>> result = compute_conditional_ic(momentum, volatility, returns)
    >>> print(f"IC Range: {result['ic_range']:.3f}")
    >>> print(result["significance_pvalue"])
    >>> print(result['interpretation'])
    IC Range: 0.234
    None
    Descriptive interaction signal: IC varies across quantiles with range=0.234 and std=0.091. Statistical significance requires panel data with repeated per-date IC observations.

    Notes
    -----
    **Use Cases**:
    - Regime-dependent feature effectiveness
    - Feature interaction discovery
    - Risk factor analysis (does alpha persist in different market conditions?)
    - Conditional portfolio construction

    **Panel Data Handling**:
    When date_col is specified, quantiles are computed WITHIN each cross-section
    (date) to avoid lookahead bias. This ensures quantile bins are time-consistent.

    **Statistical Significance**:
    Panel inputs with ``date_col`` use a Friedman test across matched per-date
    IC observations in each conditioning quantile. Ungrouped inputs provide one
    aggregate IC per quantile and therefore return no p-value.

    **Comparison to SHAP Interactions**:
    - Conditional IC: Fast, interpretable, requires no model, pairwise only
    - SHAP interactions: Slow, model-specific, captures complex interactions
    Use conditional IC for quick screening, SHAP for deep dive on specific pairs

    References
    ----------
    This metric combines concepts from:
    - Alphalens factor analysis (cross-sectional IC)
    - Conditional independence testing
    - Interaction effect analysis from experimental design
    """
    adapter = DataFrameAdapter()
    quantile_labels = [f"Q{i + 1}" for i in range(n_quantiles)]
    ic_samples_by_quantile: list[list[float]] | None = None

    # Handle Series/array inputs
    if isinstance(feature_a, pl.Series | pd.Series | np.ndarray):
        if date_col is not None or group_col is not None:
            raise ValueError(
                "date_col and group_col require DataFrame inputs with those columns. "
                "For Series/array inputs, use None for both."
            )
        # Convert to arrays
        feat_a_arr = adapter.to_numpy(feature_a).flatten()
        feat_b_arr = adapter.to_numpy(feature_b).flatten()
        ret_arr = adapter.to_numpy(forward_returns).flatten()

        # Validate lengths
        if not (len(feat_a_arr) == len(feat_b_arr) == len(ret_arr)):
            raise ValueError(
                f"All inputs must have same length. Got: feature_a={len(feat_a_arr)}, "
                f"feature_b={len(feat_b_arr)}, forward_returns={len(ret_arr)}"
            )

        # Remove NaN rows
        valid_mask = ~(np.isnan(feat_a_arr) | np.isnan(feat_b_arr) | np.isnan(ret_arr))
        feat_a_clean = feat_a_arr[valid_mask]
        feat_b_clean = feat_b_arr[valid_mask]
        ret_clean = ret_arr[valid_mask]

        if len(feat_a_clean) < min_periods * n_quantiles:
            return _empty_conditional_ic_result(
                n_quantiles, "Insufficient data for conditional IC analysis"
            )

        quantile_ids = _assign_quantile_labels(feat_b_clean, n_quantiles)
        if np.all(quantile_ids == -1):
            return _empty_conditional_ic_result(
                n_quantiles,
                "not enough unique values for requested quantiles",
                cannot_compute=True,
            )

        # Compute IC for each quantile
        ic_by_quantile: list[float] = []
        quantile_bounds: dict[Any, float] = {}
        n_obs_per_quantile: dict[Any, int] = {}
        for i, q_label in enumerate(quantile_labels, start=1):
            mask = quantile_ids == i
            n_obs = int(np.sum(mask))
            if n_obs < min_periods:
                ic_by_quantile.append(np.nan)
                quantile_bounds[q_label] = np.nan
                n_obs_per_quantile[q_label] = n_obs
                continue

            # Compute IC for this quantile (confidence_intervals=False returns float)
            ic_result = pooled_ic(feat_a_clean[mask], ret_clean[mask], method=method)
            # When confidence_intervals=False, returns float; otherwise dict
            if isinstance(ic_result, dict):
                ic_val = float(ic_result.get("ic", np.nan))
            else:
                ic_val = float(ic_result)
            ic_by_quantile.append(ic_val)
            quantile_bounds[q_label] = float(np.mean(feat_b_clean[mask]))
            n_obs_per_quantile[q_label] = n_obs

    else:
        # DataFrame input with Polars-first internal path
        if isinstance(feature_a, pl.DataFrame):
            df_a = feature_a.clone()
        elif isinstance(feature_a, pd.DataFrame):
            df_a = pl.from_pandas(feature_a)
        else:
            raise TypeError(f"feature_a must be DataFrame in this branch, got {type(feature_a)}")

        if isinstance(feature_b, pl.DataFrame):
            df_b = feature_b.clone()
        elif isinstance(feature_b, pd.DataFrame):
            df_b = pl.from_pandas(feature_b)
        else:
            raise TypeError(f"feature_b must be DataFrame in this branch, got {type(feature_b)}")

        if isinstance(forward_returns, pl.DataFrame):
            df_ret = forward_returns.clone()
        elif isinstance(forward_returns, pd.DataFrame):
            df_ret = pl.from_pandas(forward_returns)
        else:
            raise TypeError(
                f"forward_returns must be DataFrame in this branch, got {type(forward_returns)}"
            )

        # Validate structure
        if date_col is not None and date_col not in df_a.columns:
            raise ValueError(f"date_col '{date_col}' not found in feature_a DataFrame")
        if group_col is not None and group_col not in df_a.columns:
            raise ValueError(f"group_col '{group_col}' not found in feature_a DataFrame")

        # Infer feature column names (assume single value column after date/group)
        meta_cols = [c for c in [date_col, group_col] if c is not None]
        feat_a_col = [c for c in df_a.columns if c not in meta_cols][0]
        feat_b_col = [c for c in df_b.columns if c not in meta_cols][0]
        ret_col = [c for c in df_ret.columns if c not in meta_cols][0]

        # Assemble aligned arrays (same row order as current behavior)
        feat_a_arr = np.asarray(df_a[feat_a_col].to_numpy(), dtype=np.float64)
        feat_b_arr = np.asarray(df_b[feat_b_col].to_numpy(), dtype=np.float64)
        ret_arr = np.asarray(df_ret[ret_col].to_numpy(), dtype=np.float64)

        valid_mask = ~(np.isnan(feat_a_arr) | np.isnan(feat_b_arr) | np.isnan(ret_arr))
        feat_a_clean = feat_a_arr[valid_mask]
        feat_b_clean = feat_b_arr[valid_mask]
        ret_clean = ret_arr[valid_mask]

        if len(feat_a_clean) < min_periods * n_quantiles:
            return _empty_conditional_ic_result(
                n_quantiles, "Insufficient data for conditional IC analysis"
            )
        if len(feat_a_clean) == 0:
            return _empty_conditional_ic_result(n_quantiles, "No valid quantiles after filtering")

        if date_col is not None:
            date_arr = np.asarray(df_a[date_col].to_numpy())[valid_mask]
            quantile_ids = np.full(len(feat_b_clean), -1, dtype=np.int16)

            # Cross-sectional quantiles per date group.
            for date_value in np.unique(date_arr):
                group_mask = date_arr == date_value
                group_ids = _assign_quantile_labels(feat_b_clean[group_mask], n_quantiles)
                quantile_ids[group_mask] = group_ids
        else:
            quantile_ids = _assign_quantile_labels(feat_b_clean, n_quantiles)
            if np.all(quantile_ids == -1):
                return _empty_conditional_ic_result(
                    n_quantiles,
                    "not enough unique values for requested quantiles",
                    cannot_compute=True,
                )

        valid_quantile_mask = quantile_ids > 0
        if not np.any(valid_quantile_mask):
            return _empty_conditional_ic_result(n_quantiles, "No valid quantiles after filtering")

        feat_a_quant = feat_a_clean[valid_quantile_mask]
        feat_b_quant = feat_b_clean[valid_quantile_mask]
        ret_quant = ret_clean[valid_quantile_mask]
        quantile_ids = quantile_ids[valid_quantile_mask]

        ic_by_quantile = []
        quantile_bounds = {}
        n_obs_per_quantile = {}
        for i, q_label in enumerate(quantile_labels, start=1):
            mask = quantile_ids == i
            n_obs = int(np.sum(mask))
            if n_obs < min_periods:
                ic_by_quantile.append(np.nan)
                quantile_bounds[q_label] = np.nan
                n_obs_per_quantile[q_label] = n_obs
                continue

            ic_result = pooled_ic(feat_a_quant[mask], ret_quant[mask], method=method)
            if isinstance(ic_result, dict):
                ic_val = float(ic_result.get("ic", np.nan))
            else:
                ic_val = float(ic_result)
            ic_by_quantile.append(ic_val)
            quantile_bounds[q_label] = float(np.mean(feat_b_quant[mask]))
            n_obs_per_quantile[q_label] = n_obs
        if date_col is not None:
            ic_samples_by_quantile = _per_date_ic_samples(
                feat_a_quant,
                ret_quant,
                date_arr[valid_quantile_mask],
                quantile_ids,
                n_quantiles=n_quantiles,
                method=method,
                min_periods=min_periods,
            )

    # Convert to arrays
    ic_array = np.array(ic_by_quantile)

    # Remove NaN ICs for statistics
    valid_ics = ic_array[~np.isnan(ic_array)]

    if len(valid_ics) < 2:
        ic_variation = None
        ic_range = None
        test_statistic = None
        pvalue = None
        interpretation = "Insufficient valid quantiles for interaction analysis"
    else:
        # Compute variation metrics
        ic_variation = float(np.std(valid_ics))
        ic_range = float(np.max(valid_ics) - np.min(valid_ics))

        if (
            ic_samples_by_quantile is not None
            and len(ic_samples_by_quantile) >= 3
            and all(len(samples) >= 2 for samples in ic_samples_by_quantile)
        ):
            from scipy.stats import friedmanchisquare

            try:
                result = friedmanchisquare(*ic_samples_by_quantile)
                test_statistic = float(result.statistic)
                pvalue = float(result.pvalue)
            except ValueError:
                test_statistic = None
                pvalue = None
        else:
            test_statistic = None
            pvalue = None

        # Generate interpretation
        if pvalue is None or not np.isfinite(pvalue):
            interpretation = (
                "Descriptive interaction signal: IC varies across quantiles with "
                f"range={ic_range:.3f} and std={ic_variation:.3f}. "
                "Statistical significance requires panel data with repeated per-date IC "
                "observations."
            )
        elif ic_range > 0.1 and pvalue < 0.05:
            ic_min = float(np.min(valid_ics))
            ic_max = float(np.max(valid_ics))
            interpretation = (
                f"Strong interaction detected: IC ranges from {ic_min:.3f} to {ic_max:.3f} "
                f"across feature_b quantiles (p={pvalue:.3f}). "
                "Feature A's predictive power is highly regime-dependent."
            )
        elif ic_range > 0.05 and pvalue < 0.05:
            interpretation = (
                f"Moderate interaction detected: IC range={ic_range:.3f} (p={pvalue:.3f}). "
                "Feature A's effectiveness varies across feature_b regimes."
            )
        elif pvalue < 0.05:
            interpretation = (
                f"Weak but significant interaction detected (p={pvalue:.3f}). "
                "Some regime-dependence in feature A's predictive power."
            )
        else:
            interpretation = (
                f"No significant interaction detected (p={pvalue:.3f}). "
                "Feature A's predictive power is consistent across feature_b quantiles."
            )

    return {
        "quantile_ics": ic_array,
        "quantile_labels": quantile_labels,
        "quantile_bounds": quantile_bounds,
        "ic_variation": float(ic_variation)
        if ic_variation is not None and not np.isnan(ic_variation)
        else None,
        "ic_range": float(ic_range) if ic_range is not None and not np.isnan(ic_range) else None,
        "significance_pvalue": float(pvalue)
        if pvalue is not None and not np.isnan(pvalue)
        else None,
        "test_statistic": float(test_statistic)
        if test_statistic is not None and not np.isnan(test_statistic)
        else None,
        "n_quantiles": n_quantiles,
        "n_obs_per_quantile": n_obs_per_quantile,
        "interpretation": interpretation,
    }
```

            compute_monotonicity

```python
compute_monotonicity(
    features,
    outcomes,
    n_quantiles=5,
    feature_col=None,
    outcome_col=None,
    method="spearman",
)
```

        Test monotonic relationship between feature values and outcomes.
Monotonicity is a key property for predictive features - we expect higher
(or lower) feature values to consistently correspond to higher outcomes.
Non-monotonic relationships often indicate:
1. Feature needs transformation (e.g., absolute value, log)
2. Feature has regime-dependent behavior
3. Feature is not truly predictive
This function bins features into quantiles and checks if mean outcomes
increase/decrease monotonically across bins.
Parameters
features : Union[pl.DataFrame, pd.DataFrame, np.ndarray]
    Feature values to test
outcomes : Union[pl.DataFrame, pd.DataFrame, np.ndarray]
    Outcome values (typically returns)
n_quantiles : int, default 5
    Number of quantile bins (5 = quintiles, 10 = deciles)
feature_col : str | None, default None
    Column name for features (if DataFrame)
outcome_col : str | None, default None
    Column name for outcomes (if DataFrame)
method : str, default "spearman"
    Correlation method: "spearman" or "pearson"
Returns
dict[str, Any]
    Dictionary with monotonicity analysis:
    - correlation: Spearman/Pearson correlation
    - p_value: Statistical significance of correlation
    - quantile_means: Mean outcome per quantile
    - quantile_labels: Quantile labels (Q1, Q2, ...)
    - is_monotonic: Boolean, True if strictly monotonic
    - monotonicity_score: Fraction of quantile pairs that are monotonic (0-1)
    - direction: "increasing", "decreasing", or "non-monotonic"
    - n_observations: Total observations
    - n_per_quantile: Observations per quantile
Examples

Test if momentum predicts returns
features = df['momentum']
outcomes = df['forward_return']
result = compute_monotonicity(features, outcomes, n_quantiles=5)
print(f"Correlation: {result['correlation']:.3f}")
print(f"P-value: {result['p_value']:.4f}")
print(f"Monotonic: {result['is_monotonic']}")
print(f"Direction: {result['direction']}")
print(f"Quantile means: {result['quantile_means']}")
Correlation: 0.156
P-value: 0.0001
Monotonic: True
Direction: increasing
Quantile means: [-0.002, 0.001, 0.003, 0.005, 0.008]

Notes
Monotonicity Score:
- 1.0: Perfect monotonicity (all adjacent quantiles ordered correctly)
- 0.8-1.0: Strong monotonicity (minor violations)
- 0.6-0.8: Moderate monotonicity
- <0.6: Weak or no monotonicity
Common Patterns:
- Monotonic increasing: Good positive predictor
- Monotonic decreasing: Good negative predictor (consider sign flip)
- U-shaped: Consider absolute value or squared feature
- Flat: Feature not predictive
References
.. [1] Kakushadze, Z., & Serur, J. A. (2018). "151 Trading Strategies."

              Source code in src/ml4t/diagnostic/metrics/monotonicity.py
```python
 19
 20
 21
 22
 23
 24
 25
 26
 27
 28
 29
 30
 31
 32
 33
 34
 35
 36
 37
 38
 39
 40
 41
 42
 43
 44
 45
 46
 47
 48
 49
 50
 51
 52
 53
 54
 55
 56
 57
 58
 59
 60
 61
 62
 63
 64
 65
 66
 67
 68
 69
 70
 71
 72
 73
 74
 75
 76
 77
 78
 79
 80
 81
 82
 83
 84
 85
 86
 87
 88
 89
 90
 91
 92
 93
 94
 95
 96
 97
 98
 99
100
101
102
103
104
105
106
107
108
109
110
111
112
113
114
115
116
117
118
119
120
121
122
123
124
125
126
127
128
129
130
131
132
133
134
135
136
137
138
139
140
141
142
143
144
145
146
147
148
149
150
151
152
153
154
155
156
157
158
159
160
161
162
163
164
165
166
167
168
169
170
171
172
173
174
175
176
177
178
179
180
181
182
183
184
185
186
187
188
189
190
191
192
193
194
195
196
197
198
199
200
201
202
203
204
205
206
207
208
209
210
211
212
213
214
215
216
217
218
```
```python
def compute_monotonicity(
    features: Union[pl.DataFrame, pd.DataFrame, "NDArray[Any]"],
    outcomes: Union[pl.DataFrame, pd.DataFrame, "NDArray[Any]"],
    n_quantiles: int = 5,
    feature_col: str | None = None,
    outcome_col: str | None = None,
    method: str = "spearman",
) -> dict[str, Any]:
    """Test monotonic relationship between feature values and outcomes.

    Monotonicity is a key property for predictive features - we expect higher
    (or lower) feature values to consistently correspond to higher outcomes.
    Non-monotonic relationships often indicate:
    1. Feature needs transformation (e.g., absolute value, log)
    2. Feature has regime-dependent behavior
    3. Feature is not truly predictive

    This function bins features into quantiles and checks if mean outcomes
    increase/decrease monotonically across bins.

    Parameters
    ----------
    features : Union[pl.DataFrame, pd.DataFrame, np.ndarray]
        Feature values to test
    outcomes : Union[pl.DataFrame, pd.DataFrame, np.ndarray]
        Outcome values (typically returns)
    n_quantiles : int, default 5
        Number of quantile bins (5 = quintiles, 10 = deciles)
    feature_col : str | None, default None
        Column name for features (if DataFrame)
    outcome_col : str | None, default None
        Column name for outcomes (if DataFrame)
    method : str, default "spearman"
        Correlation method: "spearman" or "pearson"

    Returns
    -------
    dict[str, Any]
        Dictionary with monotonicity analysis:
        - correlation: Spearman/Pearson correlation
        - p_value: Statistical significance of correlation
        - quantile_means: Mean outcome per quantile
        - quantile_labels: Quantile labels (Q1, Q2, ...)
        - is_monotonic: Boolean, True if strictly monotonic
        - monotonicity_score: Fraction of quantile pairs that are monotonic (0-1)
        - direction: "increasing", "decreasing", or "non-monotonic"
        - n_observations: Total observations
        - n_per_quantile: Observations per quantile

    Examples
    --------
    >>> # Test if momentum predicts returns
    >>> features = df['momentum']
    >>> outcomes = df['forward_return']
    >>> result = compute_monotonicity(features, outcomes, n_quantiles=5)
    >>>
    >>> print(f"Correlation: {result['correlation']:.3f}")
    >>> print(f"P-value: {result['p_value']:.4f}")
    >>> print(f"Monotonic: {result['is_monotonic']}")
    >>> print(f"Direction: {result['direction']}")
    >>> print(f"Quantile means: {result['quantile_means']}")
    Correlation: 0.156
    P-value: 0.0001
    Monotonic: True
    Direction: increasing
    Quantile means: [-0.002, 0.001, 0.003, 0.005, 0.008]

    Notes
    -----
    Monotonicity Score:
    - 1.0: Perfect monotonicity (all adjacent quantiles ordered correctly)
    - 0.8-1.0: Strong monotonicity (minor violations)
    - 0.6-0.8: Moderate monotonicity
    - <0.6: Weak or no monotonicity

    Common Patterns:
    - Monotonic increasing: Good positive predictor
    - Monotonic decreasing: Good negative predictor (consider sign flip)
    - U-shaped: Consider absolute value or squared feature
    - Flat: Feature not predictive

    References
    ----------
    .. [1] Kakushadze, Z., & Serur, J. A. (2018). "151 Trading Strategies."
    """
    # Extract feature and outcome arrays
    feature_vals: NDArray[Any]
    if isinstance(features, pl.DataFrame) or isinstance(features, pd.DataFrame):
        if feature_col is None:
            raise ValueError("feature_col must be specified for DataFrame input")
        feature_vals = features[feature_col].to_numpy()
    else:
        feature_vals = np.asarray(features).flatten()

    outcome_vals: NDArray[Any]
    if isinstance(outcomes, pl.DataFrame) or isinstance(outcomes, pd.DataFrame):
        if outcome_col is None:
            raise ValueError("outcome_col must be specified for DataFrame input")
        outcome_vals = outcomes[outcome_col].to_numpy()
    else:
        outcome_vals = np.asarray(outcomes).flatten()

    # Validate inputs
    if len(feature_vals) != len(outcome_vals):
        raise ValueError(
            f"Features ({len(feature_vals)}) and outcomes ({len(outcome_vals)}) must have same length"
        )

    # Remove NaN values
    valid_mask = ~(np.isnan(feature_vals.astype(float)) | np.isnan(outcome_vals.astype(float)))
    feature_clean = feature_vals[valid_mask]
    outcome_clean = outcome_vals[valid_mask]

    n = len(feature_clean)
    if n < n_quantiles * 2:
        # Insufficient data for quantile analysis
        return {
            "correlation": np.nan,
            "p_value": np.nan,
            "quantile_means": [],
            "quantile_labels": [],
            "is_monotonic": False,
            "monotonicity_score": 0.0,
            "direction": "insufficient_data",
            "n_observations": n,
            "n_per_quantile": [],
        }

    # Compute correlation
    if method == "spearman":
        correlation, p_value = spearmanr(feature_clean, outcome_clean)
    elif method == "pearson":
        correlation, p_value = stats.pearsonr(feature_clean, outcome_clean)
    else:
        raise ValueError(f"Unknown method: {method}. Use 'spearman' or 'pearson'.")

    # Create quantile bins
    quantile_edges = np.linspace(0, 100, n_quantiles + 1)
    quantile_bins = np.percentile(feature_clean, quantile_edges)

    # Assign observations to quantiles
    quantile_assignments = np.digitize(feature_clean, quantile_bins[1:-1])  # 0-indexed bins

    # Compute mean outcome per quantile
    quantile_means = []
    n_per_quantile = []

    for q in range(n_quantiles):
        mask = quantile_assignments == q
        if np.sum(mask) > 0:
            quantile_means.append(float(np.mean(outcome_clean[mask])))
            n_per_quantile.append(int(np.sum(mask)))
        else:
            quantile_means.append(np.nan)
            n_per_quantile.append(0)

    # Check monotonicity
    # Count how many adjacent pairs are ordered correctly
    monotonic_pairs = 0
    total_pairs = 0

    for i in range(len(quantile_means) - 1):
        if not (np.isnan(quantile_means[i]) or np.isnan(quantile_means[i + 1])):
            total_pairs += 1
            # Check if ordered (either increasing or decreasing)
            if correlation > 0:
                # Expect increasing
                if quantile_means[i + 1] > quantile_means[i]:
                    monotonic_pairs += 1
            # Expect decreasing
            elif quantile_means[i + 1] < quantile_means[i]:
                monotonic_pairs += 1

    monotonicity_score = monotonic_pairs / total_pairs if total_pairs > 0 else 0.0

    # Strict monotonicity check (all pairs ordered correctly)
    is_monotonic = monotonicity_score == 1.0

    # Determine direction
    if is_monotonic:
        direction = "increasing" if correlation > 0 else "decreasing"
    elif monotonicity_score >= 0.8:
        direction = "mostly_" + ("increasing" if correlation > 0 else "decreasing")
    else:
        direction = "non_monotonic"

    # Create quantile labels
    quantile_labels = [f"Q{i + 1}" for i in range(n_quantiles)]

    return {
        "correlation": float(correlation),
        "p_value": float(p_value),
        "quantile_means": quantile_means,
        "quantile_labels": quantile_labels,
        "is_monotonic": is_monotonic,
        "monotonicity_score": float(monotonicity_score),
        "direction": direction,
        "n_observations": n,
        "n_per_quantile": n_per_quantile,
    }
```

            compute_mdi_importance

```python
compute_mdi_importance(
    model, feature_names=None, normalize=True
)
```

        Compute Mean Decrease in Impurity (MDI) feature importance from tree-based models.
MDI measures how much each feature contributes to decreasing the weighted
impurity (Gini for classification, MSE/MAE for regression) across all trees.
This is computed during model training and is available via the model's
feature_importances_ attribute.
Supported Models:
- LightGBM: lightgbm.LGBMClassifier, lightgbm.LGBMRegressor (recommended)
- XGBoost: xgboost.XGBClassifier, xgboost.XGBRegressor (recommended)
- sklearn: RandomForestClassifier, RandomForestRegressor (not recommended - slow)
- sklearn: GradientBoostingClassifier, GradientBoostingRegressor (not recommended - slow)
Not supported:
- sklearn's HistGradientBoosting* (doesn't expose feature_importances_)
Parameters
model : Any
    Fitted tree-based model with feature_importances_ attribute.
    Must be one of: LightGBM, XGBoost, or sklearn tree ensembles.
feature_names : list[str] | None, default None
    Feature names for labeling. If None, uses feature names from model
    or generates numeric names.
normalize : bool, default True
    If True, ensures importances sum to 1.0 (some models already normalize).
Returns
dict[str, Any]
    Dictionary with MDI importance results:
    - importances: Feature importance values (sorted descending)
    - feature_names: Feature labels (sorted by importance)
    - n_features: Number of features
    - normalized: Whether values sum to 1.0
    - model_type: Type of model used
Raises
AttributeError
    If model doesn't have feature_importances_ attribute
ImportError
    If LightGBM/XGBoost not installed and trying to use those models
Examples

import lightgbm as lgb
from sklearn.datasets import make_classification
Train LightGBM model
X, y = make_classification(n_samples=1000, n_features=10, random_state=42)
model = lgb.LGBMClassifier(n_estimators=100, random_state=42)
model.fit(X, y)
Extract MDI importance
mdi = compute_mdi_importance(
...     model=model,
...     feature_names=[f'feature_{i}' for i in range(10)]
... )
Results are sorted descending by importance
print(mdi['feature_names'])  # doctest: +SKIP
['feature_3', 'feature_0', ...]
print(mdi['model_type'])
lightgbm.LGBMClassifier

Notes
MDI vs PFI (Permutation Feature Importance):
MDI Advantages:
- Very fast: Computed during training (no additional overhead)
- No additional data required
- Deterministic: Same result every time
MDI Disadvantages:
- Biased toward high-cardinality features: Features with many unique values
  get inflated importance even if not truly predictive
- Only for tree-based models: Not model-agnostic
- Train set importance: May not reflect test set predictive power
- Correlated features: Can split importance between correlated predictors
When to use MDI:
- Quick exploratory analysis
- When computational budget is limited
- When working with tree-based models exclusively
When to use PFI instead:
- Need unbiased importance estimates
- Have high-cardinality categorical features
- Want model-agnostic importance
- Need to validate importance on test set
Comparison workflow:

Compare MDI and PFI
mdi = compute_mdi_importance(model, feature_names=features)
pfi = compute_permutation_importance(model, X_test, y_test, feature_names=features)
Large discrepancies may indicate:
- High-cardinality bias in MDI
- Correlated features splitting importance
- Overfitting (high MDI, low PFI)

Performance notes:
- LightGBM and XGBoost: Production-ready speed and accuracy (RECOMMENDED)
- sklearn RandomForest/GradientBoosting: 10-100x slower, avoid for large datasets
- sklearn HistGradientBoosting: Fast but doesn't expose feature_importances_ (use PFI instead)
References

Breiman, L. (2001). "Random Forests". Machine Learning.
Louppe, G. et al. (2013). "Understanding variable importances in forests of
  randomized trees". NeurIPS.
Strobl, C. et al. (2007). "Bias in random forest variable importance measures".
  BMC Bioinformatics.

              Source code in src/ml4t/diagnostic/metrics/importance_classical.py
```python
193
194
195
196
197
198
199
200
201
202
203
204
205
206
207
208
209
210
211
212
213
214
215
216
217
218
219
220
221
222
223
224
225
226
227
228
229
230
231
232
233
234
235
236
237
238
239
240
241
242
243
244
245
246
247
248
249
250
251
252
253
254
255
256
257
258
259
260
261
262
263
264
265
266
267
268
269
270
271
272
273
274
275
276
277
278
279
280
281
282
283
284
285
286
287
288
289
290
291
292
293
294
295
296
297
298
299
300
301
302
303
304
305
306
307
308
309
310
311
312
313
314
315
316
317
318
319
320
321
322
323
324
325
326
327
328
329
330
331
332
333
334
335
336
337
338
339
340
341
342
343
344
345
346
347
348
349
350
351
352
353
354
355
356
357
358
359
360
361
362
363
364
365
366
367
368
369
370
371
```
```python
def compute_mdi_importance(
    model: Any,
    feature_names: list[str] | None = None,
    normalize: bool = True,
) -> dict[str, Any]:
    """Compute Mean Decrease in Impurity (MDI) feature importance from tree-based models.

    MDI measures how much each feature contributes to decreasing the weighted
    impurity (Gini for classification, MSE/MAE for regression) across all trees.
    This is computed during model training and is available via the model's
    `feature_importances_` attribute.

    **Supported Models**:
    - LightGBM: `lightgbm.LGBMClassifier`, `lightgbm.LGBMRegressor` (recommended)
    - XGBoost: `xgboost.XGBClassifier`, `xgboost.XGBRegressor` (recommended)
    - sklearn: `RandomForestClassifier`, `RandomForestRegressor` (not recommended - slow)
    - sklearn: `GradientBoostingClassifier`, `GradientBoostingRegressor` (not recommended - slow)

    **Not supported**:
    - sklearn's HistGradientBoosting* (doesn't expose feature_importances_)

    Parameters
    ----------
    model : Any
        Fitted tree-based model with `feature_importances_` attribute.
        Must be one of: LightGBM, XGBoost, or sklearn tree ensembles.
    feature_names : list[str] | None, default None
        Feature names for labeling. If None, uses feature names from model
        or generates numeric names.
    normalize : bool, default True
        If True, ensures importances sum to 1.0 (some models already normalize).

    Returns
    -------
    dict[str, Any]
        Dictionary with MDI importance results:
        - importances: Feature importance values (sorted descending)
        - feature_names: Feature labels (sorted by importance)
        - n_features: Number of features
        - normalized: Whether values sum to 1.0
        - model_type: Type of model used

    Raises
    ------
    AttributeError
        If model doesn't have `feature_importances_` attribute
    ImportError
        If LightGBM/XGBoost not installed and trying to use those models

    Examples
    --------
    >>> import lightgbm as lgb
    >>> from sklearn.datasets import make_classification
    >>>
    >>> # Train LightGBM model
    >>> X, y = make_classification(n_samples=1000, n_features=10, random_state=42)
    >>> model = lgb.LGBMClassifier(n_estimators=100, random_state=42)
    >>> model.fit(X, y)
    >>>
    >>> # Extract MDI importance
    >>> mdi = compute_mdi_importance(
    ...     model=model,
    ...     feature_names=[f'feature_{i}' for i in range(10)]
    ... )
    >>>
    >>> # Results are sorted descending by importance
    >>> print(mdi['feature_names'])  # doctest: +SKIP
    ['feature_3', 'feature_0', ...]
    >>> print(mdi['model_type'])
    lightgbm.LGBMClassifier

    Notes
    -----
    **MDI vs PFI** (Permutation Feature Importance):

    **MDI Advantages**:
    - Very fast: Computed during training (no additional overhead)
    - No additional data required
    - Deterministic: Same result every time

    **MDI Disadvantages**:
    - **Biased toward high-cardinality features**: Features with many unique values
      get inflated importance even if not truly predictive
    - **Only for tree-based models**: Not model-agnostic
    - **Train set importance**: May not reflect test set predictive power
    - **Correlated features**: Can split importance between correlated predictors

    **When to use MDI**:
    - Quick exploratory analysis
    - When computational budget is limited
    - When working with tree-based models exclusively

    **When to use PFI instead**:
    - Need unbiased importance estimates
    - Have high-cardinality categorical features
    - Want model-agnostic importance
    - Need to validate importance on test set

    **Comparison workflow**:
    >>> # Compare MDI and PFI
    >>> mdi = compute_mdi_importance(model, feature_names=features)
    >>> pfi = compute_permutation_importance(model, X_test, y_test, feature_names=features)
    >>>
    >>> # Large discrepancies may indicate:
    >>> # - High-cardinality bias in MDI
    >>> # - Correlated features splitting importance
    >>> # - Overfitting (high MDI, low PFI)

    **Performance notes**:
    - LightGBM and XGBoost: Production-ready speed and accuracy (RECOMMENDED)
    - sklearn RandomForest/GradientBoosting: 10-100x slower, avoid for large datasets
    - sklearn HistGradientBoosting: Fast but doesn't expose feature_importances_ (use PFI instead)

    References
    ----------
    - Breiman, L. (2001). "Random Forests". Machine Learning.
    - Louppe, G. et al. (2013). "Understanding variable importances in forests of
      randomized trees". NeurIPS.
    - Strobl, C. et al. (2007). "Bias in random forest variable importance measures".
      BMC Bioinformatics.
    """
    # Check if model has feature_importances_
    if not hasattr(model, "feature_importances_"):
        raise AttributeError(
            f"Model of type {type(model).__name__} does not have 'feature_importances_' attribute. "
            "MDI is only available for tree-based models (LightGBM, XGBoost, sklearn tree ensembles)."
        )

    # Extract raw importances
    importances = model.feature_importances_

    # Get feature names
    if feature_names is None:
        # Try to get from model
        if hasattr(model, "feature_name_"):
            # LightGBM
            feature_names = model.feature_name_
        elif hasattr(model, "get_booster") and hasattr(model.get_booster(), "feature_names"):
            # XGBoost
            feature_names = model.get_booster().feature_names
            if feature_names is None and hasattr(model, "feature_names_in_"):
                feature_names = list(model.feature_names_in_)
        elif hasattr(model, "feature_names_in_"):
            # sklearn
            feature_names = list(model.feature_names_in_)
        if feature_names is None:
            # Fallback to numeric names
            feature_names = [f"feature_{i}" for i in range(len(importances))]
    else:
        feature_names = list(feature_names)

    # Validate length match
    if len(feature_names) != len(importances):
        raise ValueError(
            f"Number of feature names ({len(feature_names)}) does not match number of importances ({len(importances)})"
        )

    # Normalize if requested
    if normalize:
        importance_sum = importances.sum()
        if importance_sum > 0:
            importances = importances / importance_sum
        else:
            # All zeros - already normalized
            pass

    # Sort by importance (descending)
    sorted_idx = np.argsort(importances)[::-1]

    # Determine model type
    model_type = f"{type(model).__module__}.{type(model).__name__}"

    return {
        "importances": importances[sorted_idx],
        "feature_names": [feature_names[i] for i in sorted_idx],
        "n_features": len(feature_names),
        "normalized": normalize,
        "model_type": model_type,
    }
```

            compute_permutation_importance

```python
compute_permutation_importance(
    model,
    X,
    y,
    feature_names=None,
    scoring=None,
    n_repeats=10,
    random_state=42,
    n_jobs=None,
)
```

        Compute Permutation Feature Importance (PFI) for model-agnostic feature ranking.
Permutation Feature Importance measures the increase in model error when a
feature's values are randomly shuffled. Features with high importance cause
large performance drops when permuted, indicating they are critical for
the model's predictions.
This is a model-agnostic method that works with any fitted estimator,
making it superior to model-specific importance measures (e.g., tree-based
feature importances) which can be biased toward high-cardinality features.
Parameters
model : Any
    Fitted sklearn-compatible estimator (must have predict or predict_proba)
X : Union[pl.DataFrame, pd.DataFrame, np.ndarray]
    Feature matrix (n_samples, n_features)
y : Union[pl.Series, pd.Series, np.ndarray]
    Target values (n_samples,)
feature_names : list[str] | None, default None
    Feature names for labeling. If None, uses column names from DataFrame
    or generates numeric names for arrays
scoring : str | Callable | None, default None
    Scoring function to evaluate model performance. If None, uses model's
    default score method. Common options:
    - Classification: 'accuracy', 'roc_auc', 'f1'
    - Regression: 'r2', 'neg_mean_squared_error', 'neg_mean_absolute_error'
n_repeats : int, default 10
    Number of times to permute each feature (more repeats = more stable estimates)
random_state : int | None, default 42
    Random seed for reproducibility
n_jobs : int | None, default None
    Number of parallel jobs (-1 for all CPUs)
Returns
dict[str, Any]
    Dictionary with permutation importance results:
    - importances_mean: Mean importance per feature
    - importances_std: Standard deviation of importance per feature
    - importances_raw: All permutation results (n_features, n_repeats)
    - feature_names: Feature labels
    - baseline_score: Model score before permutation
    - n_repeats: Number of permutation rounds
    - scoring: Scoring function used
Examples

from sklearn.ensemble import RandomForestClassifier
from sklearn.datasets import make_classification
Train a simple model
X, y = make_classification(n_samples=1000, n_features=10, random_state=42)
model = RandomForestClassifier(n_estimators=10, random_state=42)
model.fit(X, y)
Compute permutation importance
pfi = compute_permutation_importance(
...     model=model,
...     X=X,
...     y=y,
...     n_repeats=10,
...     scoring='accuracy'
... )
Results are sorted descending by importance
print(pfi['baseline_score'])
0.92
print(pfi['feature_names'])  # doctest: +SKIP
['feature_0', 'feature_3', ...]

Notes
Interpretation:
- Importance = 0: Feature not useful
- Importance > 0: Feature contributes to predictions
- Importance < 0: Feature hurts performance (may indicate overfitting)
- Higher importance = More critical feature
Advantages over MDI (Mean Decrease in Impurity):
- Model-agnostic: Works with any estimator
- Unbiased: Not inflated by high-cardinality features
- Realistic: Measures actual predictive power, not just tree splits
Computational Cost:
- Time complexity: O(n_features * n_repeats * prediction_time)
- Can be slow for large datasets or complex models
- Use n_jobs=-1 for parallel computation
Best Practices:
- Use hold-out validation set (not training data) for unbiased estimates
- Increase n_repeats (20-30) for more stable results
- Check for negative importances (may indicate model instability)
- Compare with other importance methods (SHAP, MDI) for robustness
References
.. [BRE] L. Breiman, "Random Forests", Machine Learning, 45(1), 5-32, 2001.

              Source code in src/ml4t/diagnostic/metrics/importance_classical.py
```python
 18
 19
 20
 21
 22
 23
 24
 25
 26
 27
 28
 29
 30
 31
 32
 33
 34
 35
 36
 37
 38
 39
 40
 41
 42
 43
 44
 45
 46
 47
 48
 49
 50
 51
 52
 53
 54
 55
 56
 57
 58
 59
 60
 61
 62
 63
 64
 65
 66
 67
 68
 69
 70
 71
 72
 73
 74
 75
 76
 77
 78
 79
 80
 81
 82
 83
 84
 85
 86
 87
 88
 89
 90
 91
 92
 93
 94
 95
 96
 97
 98
 99
100
101
102
103
104
105
106
107
108
109
110
111
112
113
114
115
116
117
118
119
120
121
122
123
124
125
126
127
128
129
130
131
132
133
134
135
136
137
138
139
140
141
142
143
144
145
146
147
148
149
150
151
152
153
154
155
156
157
158
159
160
161
162
163
164
165
166
167
168
169
170
171
172
173
174
175
176
177
178
179
180
181
182
183
184
185
186
187
188
189
190
```
```python
def compute_permutation_importance(
    model: Any,
    X: Union[pl.DataFrame, pd.DataFrame, "NDArray[Any]"],
    y: Union[pl.Series, pd.Series, "NDArray[Any]"],
    feature_names: list[str] | None = None,
    scoring: str | Callable | None = None,
    n_repeats: int = 10,
    random_state: int | None = 42,
    n_jobs: int | None = None,
) -> dict[str, Any]:
    """Compute Permutation Feature Importance (PFI) for model-agnostic feature ranking.

    Permutation Feature Importance measures the increase in model error when a
    feature's values are randomly shuffled. Features with high importance cause
    large performance drops when permuted, indicating they are critical for
    the model's predictions.

    This is a model-agnostic method that works with any fitted estimator,
    making it superior to model-specific importance measures (e.g., tree-based
    feature importances) which can be biased toward high-cardinality features.

    Parameters
    ----------
    model : Any
        Fitted sklearn-compatible estimator (must have `predict` or `predict_proba`)
    X : Union[pl.DataFrame, pd.DataFrame, np.ndarray]
        Feature matrix (n_samples, n_features)
    y : Union[pl.Series, pd.Series, np.ndarray]
        Target values (n_samples,)
    feature_names : list[str] | None, default None
        Feature names for labeling. If None, uses column names from DataFrame
        or generates numeric names for arrays
    scoring : str | Callable | None, default None
        Scoring function to evaluate model performance. If None, uses model's
        default score method. Common options:
        - Classification: 'accuracy', 'roc_auc', 'f1'
        - Regression: 'r2', 'neg_mean_squared_error', 'neg_mean_absolute_error'
    n_repeats : int, default 10
        Number of times to permute each feature (more repeats = more stable estimates)
    random_state : int | None, default 42
        Random seed for reproducibility
    n_jobs : int | None, default None
        Number of parallel jobs (-1 for all CPUs)

    Returns
    -------
    dict[str, Any]
        Dictionary with permutation importance results:
        - importances_mean: Mean importance per feature
        - importances_std: Standard deviation of importance per feature
        - importances_raw: All permutation results (n_features, n_repeats)
        - feature_names: Feature labels
        - baseline_score: Model score before permutation
        - n_repeats: Number of permutation rounds
        - scoring: Scoring function used

    Examples
    --------
    >>> from sklearn.ensemble import RandomForestClassifier
    >>> from sklearn.datasets import make_classification
    >>>
    >>> # Train a simple model
    >>> X, y = make_classification(n_samples=1000, n_features=10, random_state=42)
    >>> model = RandomForestClassifier(n_estimators=10, random_state=42)
    >>> model.fit(X, y)
    >>>
    >>> # Compute permutation importance
    >>> pfi = compute_permutation_importance(
    ...     model=model,
    ...     X=X,
    ...     y=y,
    ...     n_repeats=10,
    ...     scoring='accuracy'
    ... )
    >>>
    >>> # Results are sorted descending by importance
    >>> print(pfi['baseline_score'])
    0.92
    >>> print(pfi['feature_names'])  # doctest: +SKIP
    ['feature_0', 'feature_3', ...]

    Notes
    -----
    **Interpretation**:
    - Importance = 0: Feature not useful
    - Importance > 0: Feature contributes to predictions
    - Importance < 0: Feature hurts performance (may indicate overfitting)
    - Higher importance = More critical feature

    **Advantages over MDI** (Mean Decrease in Impurity):
    - Model-agnostic: Works with any estimator
    - Unbiased: Not inflated by high-cardinality features
    - Realistic: Measures actual predictive power, not just tree splits

    **Computational Cost**:
    - Time complexity: O(n_features * n_repeats * prediction_time)
    - Can be slow for large datasets or complex models
    - Use n_jobs=-1 for parallel computation

    **Best Practices**:
    - Use hold-out validation set (not training data) for unbiased estimates
    - Increase n_repeats (20-30) for more stable results
    - Check for negative importances (may indicate model instability)
    - Compare with other importance methods (SHAP, MDI) for robustness

    References
    ----------
    .. [BRE] L. Breiman, "Random Forests", Machine Learning, 45(1), 5-32, 2001.
    """
    from sklearn.inspection import permutation_importance as sklearn_pfi

    # Convert inputs to numpy arrays
    X_array: NDArray[Any]
    if isinstance(X, pl.DataFrame):
        if feature_names is None:
            feature_names = X.columns
        X_array = X.to_numpy()
    elif isinstance(X, pd.DataFrame):
        if feature_names is None:
            feature_names = X.columns.tolist()
        X_array = X.to_numpy()
    else:
        X_array = np.asarray(X)
        if feature_names is None:
            feature_names = [f"feature_{i}" for i in range(X_array.shape[1])]

    # Type assertion: feature_names is guaranteed to be set at this point
    assert feature_names is not None, "feature_names should be set by this point"

    y_array: NDArray[Any]
    if isinstance(y, pl.Series) or isinstance(y, pd.Series):
        y_array = y.to_numpy()
    else:
        y_array = np.asarray(y)

    # Compute baseline score
    if scoring is None:
        baseline_score = model.score(X_array, y_array)
    else:
        from sklearn.metrics import get_scorer

        scorer = get_scorer(scoring) if isinstance(scoring, str) else scoring
        baseline_score = scorer(model, X_array, y_array)

    # Compute permutation importance using sklearn
    result = sklearn_pfi(
        estimator=model,
        X=X_array,
        y=y_array,
        scoring=scoring,
        n_repeats=n_repeats,
        random_state=random_state,
        n_jobs=n_jobs,
    )

    # Extract and format results
    importances_mean = result.importances_mean
    importances_std = result.importances_std
    importances_raw = result.importances  # Shape: (n_features, n_repeats)

    # Sort by importance (descending)
    sorted_idx = np.argsort(importances_mean)[::-1]

    return {
        "importances_mean": importances_mean[sorted_idx],
        "importances_std": importances_std[sorted_idx],
        "importances_raw": importances_raw[sorted_idx],
        "feature_names": [feature_names[i] for i in sorted_idx],
        "baseline_score": float(baseline_score),
        "n_repeats": n_repeats,
        "scoring": scoring if scoring is not None else "default",
        "n_features": len(feature_names),
    }
```

            compute_shap_importance

```python
compute_shap_importance(
    model,
    X,
    feature_names=None,
    check_additivity=True,
    max_samples=None,
    explainer_type="auto",
    *,
    background_data=None,
    explainer_kwargs=None,
    show_progress=False,
    performance_warning=True,
)
```

        Compute SHAP (SHapley Additive exPlanations) values and aggregate to feature importance.
SHAP values provide a unified measure of feature importance based on Shapley values
from cooperative game theory. Each feature's contribution to a prediction is
calculated by considering all possible feature coalitions, satisfying key
properties like additivity and consistency.
Key advantages over MDI and PFI:

Theoretically sound: Based on game theory (Shapley values)
Consistent: Removing a feature always decreases its importance
Local explanations: Provides per-prediction feature contributions
Interaction-aware: Accounts for feature interactions naturally
Unbiased: No bias toward high-cardinality features (unlike MDI)
Model-agnostic: Works with ANY sklearn-compatible model (v1.1+)

Multi-Explainer Support:
This function automatically selects the best SHAP explainer for your model:

TreeExplainer: Fast, exact computation for tree-based models
LinearExplainer: Fast, exact computation for linear models
KernelExplainer: Model-agnostic fallback (slower but universal)
DeepExplainer: Optimized for neural networks (TensorFlow/PyTorch)

Parameters
model : Any
    Fitted model compatible with SHAP explainers.
X : Union[pl.DataFrame, pd.DataFrame, np.ndarray]
    Feature matrix for SHAP computation (typically test/validation set)
    Shape: (n_samples, n_features)
feature_names : list[str] | None, default None
    Feature names for labeling. If None, uses column names from DataFrame
    or generates numeric names for arrays
check_additivity : bool, default True
    Verify that SHAP values sum to model predictions (sanity check).
    Only supported by TreeExplainer. Disable for speed if you trust the
    implementation.
max_samples : int | None, default None
    Maximum number of samples to compute SHAP values for.
explainer_type : str, default 'auto'
    SHAP explainer to use:
    - 'auto': Automatic selection (Tree -> Linear -> Kernel cascade)
    - 'tree': Force TreeExplainer
    - 'linear': Force LinearExplainer
    - 'kernel': Force KernelExplainer
    - 'deep': Force DeepExplainer
background_data : np.ndarray | None, default None
    Background dataset for KernelExplainer
explainer_kwargs : dict | None, default None
    Additional keyword arguments passed to the explainer constructor
show_progress : bool, default False
    Show progress bar for SHAP computation (requires tqdm)
performance_warning : bool, default True
    Issue warning if computation will take >10 seconds
Returns
dict[str, Any]
    Dictionary with SHAP importance results:
    - shap_values: SHAP values array, shape (n_samples, n_features)
    - importances: Mean absolute SHAP values per feature (sorted descending)
    - feature_names: Feature labels (sorted by importance)
    - base_value: Expected model output (average prediction)
    - n_features: Number of features
    - n_samples: Number of samples used for SHAP computation
    - model_type: Type of model used
    - explainer_type: Which explainer was used
    - additivity_verified: Whether additivity check passed
Raises
ImportError
    If shap library not installed
ValueError
    If model is not supported by specified explainer
RuntimeError
    If SHAP computation fails

              Source code in src/ml4t/diagnostic/metrics/importance_shap.py
```python
399
400
401
402
403
404
405
406
407
408
409
410
411
412
413
414
415
416
417
418
419
420
421
422
423
424
425
426
427
428
429
430
431
432
433
434
435
436
437
438
439
440
441
442
443
444
445
446
447
448
449
450
451
452
453
454
455
456
457
458
459
460
461
462
463
464
465
466
467
468
469
470
471
472
473
474
475
476
477
478
479
480
481
482
483
484
485
486
487
488
489
490
491
492
493
494
495
496
497
498
499
500
501
502
503
504
505
506
507
508
509
510
511
512
513
514
515
516
517
518
519
520
521
522
523
524
525
526
527
528
529
530
531
532
533
534
535
536
537
538
539
540
541
542
543
544
545
546
547
548
549
550
551
552
553
554
555
556
557
558
559
560
561
562
563
564
565
566
567
568
569
570
571
572
573
574
575
576
577
578
579
580
581
582
583
584
585
586
587
588
589
590
591
592
593
594
595
596
597
598
599
600
601
602
603
604
605
606
607
608
609
610
611
612
613
614
615
616
617
618
619
620
621
622
623
624
625
626
627
628
629
630
631
632
633
634
635
636
637
638
639
640
641
```
```python
def compute_shap_importance(
    model: Any,
    X: Union[pl.DataFrame, pd.DataFrame, "NDArray[Any]"],
    feature_names: list[str] | None = None,
    check_additivity: bool = True,
    max_samples: int | None = None,
    explainer_type: str = "auto",
    *,
    background_data: Union["NDArray[Any]", None] = None,
    explainer_kwargs: dict | None = None,
    show_progress: bool = False,
    performance_warning: bool = True,
) -> dict[str, Any]:
    """Compute SHAP (SHapley Additive exPlanations) values and aggregate to feature importance.

    SHAP values provide a unified measure of feature importance based on Shapley values
    from cooperative game theory. Each feature's contribution to a prediction is
    calculated by considering all possible feature coalitions, satisfying key
    properties like additivity and consistency.

    **Key advantages over MDI and PFI**:

    - **Theoretically sound**: Based on game theory (Shapley values)
    - **Consistent**: Removing a feature always decreases its importance
    - **Local explanations**: Provides per-prediction feature contributions
    - **Interaction-aware**: Accounts for feature interactions naturally
    - **Unbiased**: No bias toward high-cardinality features (unlike MDI)
    - **Model-agnostic**: Works with ANY sklearn-compatible model (v1.1+)

    **Multi-Explainer Support**:

    This function automatically selects the best SHAP explainer for your model:

    - **TreeExplainer**: Fast, exact computation for tree-based models
    - **LinearExplainer**: Fast, exact computation for linear models
    - **KernelExplainer**: Model-agnostic fallback (slower but universal)
    - **DeepExplainer**: Optimized for neural networks (TensorFlow/PyTorch)

    Parameters
    ----------
    model : Any
        Fitted model compatible with SHAP explainers.
    X : Union[pl.DataFrame, pd.DataFrame, np.ndarray]
        Feature matrix for SHAP computation (typically test/validation set)
        Shape: (n_samples, n_features)
    feature_names : list[str] | None, default None
        Feature names for labeling. If None, uses column names from DataFrame
        or generates numeric names for arrays
    check_additivity : bool, default True
        Verify that SHAP values sum to model predictions (sanity check).
        Only supported by TreeExplainer. Disable for speed if you trust the
        implementation.
    max_samples : int | None, default None
        Maximum number of samples to compute SHAP values for.
    explainer_type : str, default 'auto'
        SHAP explainer to use:
        - 'auto': Automatic selection (Tree -> Linear -> Kernel cascade)
        - 'tree': Force TreeExplainer
        - 'linear': Force LinearExplainer
        - 'kernel': Force KernelExplainer
        - 'deep': Force DeepExplainer
    background_data : np.ndarray | None, default None
        Background dataset for KernelExplainer
    explainer_kwargs : dict | None, default None
        Additional keyword arguments passed to the explainer constructor
    show_progress : bool, default False
        Show progress bar for SHAP computation (requires tqdm)
    performance_warning : bool, default True
        Issue warning if computation will take >10 seconds

    Returns
    -------
    dict[str, Any]
        Dictionary with SHAP importance results:
        - shap_values: SHAP values array, shape (n_samples, n_features)
        - importances: Mean absolute SHAP values per feature (sorted descending)
        - feature_names: Feature labels (sorted by importance)
        - base_value: Expected model output (average prediction)
        - n_features: Number of features
        - n_samples: Number of samples used for SHAP computation
        - model_type: Type of model used
        - explainer_type: Which explainer was used
        - additivity_verified: Whether additivity check passed

    Raises
    ------
    ImportError
        If shap library not installed
    ValueError
        If model is not supported by specified explainer
    RuntimeError
        If SHAP computation fails
    """
    # Check if shap is installed
    try:
        import shap  # noqa: F401 (availability check)
    except ImportError as e:
        raise ImportError(f"SHAP library is not installed. {DEPS.shap.install_guidance}") from e

    # Convert X to appropriate format
    if isinstance(X, pl.DataFrame):
        X_array = X.to_numpy()
        if feature_names is None:
            feature_names = X.columns
    elif isinstance(X, pd.DataFrame):
        X_array = X.values
        if feature_names is None:
            feature_names = list(X.columns)
    else:
        X_array = np.asarray(X)

    # Validate shape before accessing shape[1]
    if X_array.ndim != 2:
        raise ValueError(f"X must be 2D array, got shape {X_array.shape}")

    # Set default feature names if needed (after shape validation)
    if feature_names is None:
        feature_names = [f"feature_{i}" for i in range(X_array.shape[1])]

    # Ensure feature_names is a list
    if feature_names is not None:
        feature_names = list(feature_names)

    n_samples_full, n_features = X_array.shape

    # Subsample if requested
    if max_samples is not None and n_samples_full > max_samples:
        # Use random sampling for representative subset
        rng = np.random.default_rng(42)
        sample_idx = rng.choice(n_samples_full, size=max_samples, replace=False)
        X_array = X_array[sample_idx]
        n_samples = max_samples
    else:
        n_samples = n_samples_full

    # Validate feature names length
    if len(feature_names) != n_features:
        raise ValueError(
            f"Number of feature names ({len(feature_names)}) does not match number of features in X ({n_features})"
        )

    # Get appropriate explainer (auto-selects or uses explicit type)
    if explainer_kwargs is None:
        explainer_kwargs = {}

    explainer, explainer_type_used, ms_per_sample = _get_explainer(
        model=model,
        X_array=X_array,
        explainer_type=explainer_type,
        background_data=background_data,
        **explainer_kwargs,
    )

    # Issue performance warning if needed
    _estimate_computation_time(
        explainer_type=explainer_type_used,
        n_samples=n_samples,
        ms_per_sample=ms_per_sample,
        performance_warning=performance_warning,
    )

    # Compute SHAP values with optional progress bar
    try:
        # Only TreeExplainer supports check_additivity parameter
        shap_kwargs = {}
        if explainer_type_used == "tree":
            shap_kwargs["check_additivity"] = check_additivity

        if show_progress:
            try:
                from tqdm.auto import tqdm

                # Wrap computation with progress bar for slow explainers
                if explainer_type_used == "kernel":
                    # For kernel, show progress
                    with tqdm(total=n_samples, desc="Computing SHAP values") as pbar:
                        shap_values_raw = explainer.shap_values(X_array, **shap_kwargs)
                        pbar.update(n_samples)
                else:
                    # For tree/linear/deep, just compute (fast enough)
                    shap_values_raw = explainer.shap_values(X_array, **shap_kwargs)
            except ImportError:
                # tqdm not available, compute without progress bar
                shap_values_raw = explainer.shap_values(X_array, **shap_kwargs)
        else:
            shap_values_raw = explainer.shap_values(X_array, **shap_kwargs)
    except Exception as e:
        raise RuntimeError(
            f"Failed to compute SHAP values with {explainer_type_used}Explainer. "
            f"Model type: {type(model).__name__}. Error: {e}"
        ) from e

    # Handle binary classification (returns list of arrays OR 3D array)
    if isinstance(shap_values_raw, list):
        if len(shap_values_raw) == 2:
            # Binary classification (older SHAP versions)
            shap_values = shap_values_raw[1]
        else:
            # Multiclass - use first class for importance
            shap_values = shap_values_raw[0]
    else:
        shap_values = shap_values_raw
        # Handle 3D array for binary/multiclass (newer SHAP versions)
        if shap_values.ndim == 3:
            if shap_values.shape[2] == 2:
                # Binary classification: take positive class (index 1)
                shap_values = shap_values[:, :, 1]
            else:
                # Multiclass: aggregate across classes (mean absolute)
                shap_values = np.mean(np.abs(shap_values), axis=2)

    # Validate SHAP values shape
    if shap_values.shape != (n_samples, n_features):
        raise RuntimeError(
            f"Unexpected SHAP values shape: {shap_values.shape}, expected ({n_samples}, {n_features})"
        )

    # Compute feature importance as mean absolute SHAP value
    importances = np.mean(np.abs(shap_values), axis=0)

    # Sort by importance (descending)
    sorted_idx = np.argsort(importances)[::-1]

    # Get base value (expected value)
    base_value = explainer.expected_value
    if isinstance(base_value, list | np.ndarray):
        # For binary/multiclass, take positive class or first class
        base_value = base_value[1] if len(base_value) == 2 else base_value[0]

    # Determine model type
    model_type = f"{type(model).__module__}.{type(model).__name__}"

    return {
        "shap_values": shap_values,
        "importances": importances[sorted_idx],
        "feature_names": [feature_names[i] for i in sorted_idx],
        "base_value": float(base_value),
        "n_features": n_features,
        "n_samples": n_samples,
        "model_type": model_type,
        "explainer_type": explainer_type_used,
        "additivity_verified": check_additivity,
    }
```

            compute_mda_importance

```python
compute_mda_importance(
    model,
    X,
    y,
    feature_names=None,
    feature_groups=None,
    removal_method="mean",
    scoring=None,
    _n_jobs=None,
)
```

        Compute Mean Decrease in Accuracy (MDA) by feature removal.
MDA measures the drop in model performance when features are removed or
neutralized. Unlike Permutation Feature Importance (PFI) which shuffles
feature values, MDA replaces feature values with a constant (mean, median,
or zero), simulating complete feature unavailability.
This approach naturally supports feature groups (e.g., one-hot encoded
categoricals, related features like lat/lon) by removing multiple features
simultaneously and measuring the joint importance.
Supported Models:
- Any fitted sklearn-compatible estimator with score() or predict() method
- Classification: LogisticRegression, RandomForest, XGBoost, LightGBM, etc.
- Regression: LinearRegression, Ridge, GradientBoosting, etc.
Parameters
model : Any
    Fitted sklearn-compatible estimator (must have score() or predict() method)
X : Union[pl.DataFrame, pd.DataFrame, np.ndarray]
    Feature matrix (n_samples, n_features)
y : Union[pl.Series, pd.Series, np.ndarray]
    Target values (n_samples,)
feature_names : list[str] | None, default None
    Feature names for labeling. If None, uses column names from DataFrame
    or generates numeric names for arrays
feature_groups : dict[str, list[str]] | None, default None
    Dictionary mapping group names to lists of feature names.
    When provided, computes importance for feature groups instead of
    individual features. Example: {"location": ["lat", "lon"],
    "time": ["hour", "day", "month"]}
removal_method : str, default "mean"
    How to neutralize features:
    - "mean": Replace with feature mean (recommended for continuous features)
    - "median": Replace with feature median (robust to outliers)
    - "zero": Replace with zero (can distort if zero is out-of-distribution)
scoring : str | Callable | None, default None
    Scoring function to evaluate model performance. If None, uses model's
    default score method. Common options:
    - Classification: 'accuracy', 'roc_auc', 'f1'
    - Regression: 'r2', 'neg_mean_squared_error', 'neg_mean_absolute_error'
n_jobs : int | None, default None
    Number of parallel jobs for scoring (-1 for all CPUs).
    Note: Parallelization is limited compared to sklearn's implementation
    since we need to modify data for each feature.
Returns
dict[str, Any]
    Dictionary with MDA importance results:
    - importances: Performance drop per feature/group (sorted descending)
    - feature_names: Feature/group labels (sorted by importance)
    - baseline_score: Model score before feature removal
    - removal_method: Method used to neutralize features
    - scoring: Scoring function used
    - n_features: Number of features/groups evaluated
Raises
ValueError
    If removal_method is not one of: "mean", "median", "zero"
ValueError
    If feature_groups contains unknown feature names
ValueError
    If X and y have different numbers of samples
Examples

from sklearn.ensemble import RandomForestClassifier
from sklearn.datasets import make_classification
import numpy as np
Train a simple model
X, y = make_classification(n_samples=1000, n_features=10, n_informative=3, random_state=42)
model = RandomForestClassifier(n_estimators=50, random_state=42)
model.fit(X, y)
Compute MDA importance
mda = compute_mda_importance(
...     model=model,
...     X=X,
...     y=y,
...     removal_method='mean',
...     scoring='accuracy'
... )
Examine results
print(f"Baseline score: {mda['baseline_score']:.3f}")
print(f"Most important feature: {next(iter(mda['feature_names']))}")
print(f"Importance (accuracy drop): {next(iter(mda['importances'])):.3f}")
Baseline score: 0.920
Most important feature: feature_3
Importance (accuracy drop): 0.124

Feature Groups Example:

Group related features (e.g., one-hot encoded categorical)
feature_groups = {
...     "category_A": ["feature_0", "feature_1", "feature_2"],
...     "category_B": ["feature_3", "feature_4"],
...     "numeric": ["feature_5", "feature_6", "feature_7"]
... }
mda_groups = compute_mda_importance(
...     model=model,
...     X=X,
...     y=y,
...     feature_groups=feature_groups,
...     removal_method='mean'
... )
See which group is most important
print(f"Most important group: {next(iter(mda_groups['feature_names']))}")
print(f"Group importance: {next(iter(mda_groups['importances'])):.3f}")

Notes
MDA vs PFI (Permutation Feature Importance):
MDA Characteristics:
- Removes feature completely (sets to constant)
- Simulates true feature unavailability
- May show larger importance drops than PFI
- Naturally supports feature groups
- Similar computational cost to PFI
PFI Characteristics:
- Shuffles feature values (breaks feature-target relationship)
- Preserves feature distribution
- May show smaller importance drops
- Requires additional logic for feature groups
- More commonly used in literature
When to use MDA:
- Want to simulate complete feature removal
- Need to evaluate feature groups jointly
- Want more conservative importance estimates
- Comparing "with feature" vs "without feature" scenarios
When to use PFI instead:
- Want to match published baselines (PFI more common)
- Need to preserve feature distributions
- Want less conservative importance estimates
Feature Groups:
Feature groups are useful for:
- One-hot encoded categoricals (remove all dummy variables together)
- Related features (lat/lon, year/month/day)
- Multi-dimensional embeddings
- Polynomial features of same base feature
Removing feature groups jointly captures their combined importance,
which can be higher than the sum of individual importances due to
interactions between features in the group.
Removal Methods:

mean: Most common choice for continuous features. Replaces feature
  with its training set mean. This is a "neutral" value that doesn't
  distort the model's input distribution.

median: More robust to outliers than mean. Useful for features with
  skewed distributions or outliers.

zero: Simple but can be problematic if zero is out-of-distribution
  for a feature (e.g., if feature is always positive). Use with caution.

Computational Cost:
- Time complexity: O(n_features * prediction_time) or O(n_groups * prediction_time)
- Same order as PFI (one evaluation per feature/group)
- Cannot be trivially parallelized (requires data modification)
- Faster than SHAP for large datasets
Comparison with Other Methods:

Method
Speed
Groups
Local
Theory
Bias

MDI
Fastest
No
No
Weak
Yes

PFI
Slow
Hard
No
Strong
No

MDA
Slow
Yes
No
Strong
No

SHAP
Medium
No
Yes
Strongest
No

Speed: MDI instant (from training), PFI/MDA slow (repeated scoring),
  SHAP medium (depends on data size)
Groups: MDA naturally supports, PFI requires workarounds, MDI/SHAP no
Local: SHAP provides per-sample importances, others are global only
Theory: SHAP has strongest game-theoretic foundation, PFI/MDA empirical
Bias: MDI biased toward high-cardinality features, others unbiased

Best Practices:
- Use validation/test set (not training data) for unbiased estimates
- Compare MDA with PFI and SHAP for robustness
- Use feature groups for one-hot encoded categoricals
- Choose removal_method based on feature distributions
- Verify model still makes reasonable predictions after removal
References
.. [ALT] A. Altmann, L. Toloşi, O. Sander, T. Lengauer,
   "Permutation importance: a corrected feature importance measure",
   Bioinformatics, 26(10), 1340-1347, 2010.
.. [FIS] A. Fisher, C. Rudin, F. Dominici,
   "All Models are Wrong, but Many are Useful: Learning a Variable's
   Importance by Studying an Entire Class of Prediction Models Simultaneously",
   JMLR, 20(177):1-81, 2019.

              Source code in src/ml4t/diagnostic/metrics/importance_mda.py
```python
 18
 19
 20
 21
 22
 23
 24
 25
 26
 27
 28
 29
 30
 31
 32
 33
 34
 35
 36
 37
 38
 39
 40
 41
 42
 43
 44
 45
 46
 47
 48
 49
 50
 51
 52
 53
 54
 55
 56
 57
 58
 59
 60
 61
 62
 63
 64
 65
 66
 67
 68
 69
 70
 71
 72
 73
 74
 75
 76
 77
 78
 79
 80
 81
 82
 83
 84
 85
 86
 87
 88
 89
 90
 91
 92
 93
 94
 95
 96
 97
 98
 99
100
101
102
103
104
105
106
107
108
109
110
111
112
113
114
115
116
117
118
119
120
121
122
123
124
125
126
127
128
129
130
131
132
133
134
135
136
137
138
139
140
141
142
143
144
145
146
147
148
149
150
151
152
153
154
155
156
157
158
159
160
161
162
163
164
165
166
167
168
169
170
171
172
173
174
175
176
177
178
179
180
181
182
183
184
185
186
187
188
189
190
191
192
193
194
195
196
197
198
199
200
201
202
203
204
205
206
207
208
209
210
211
212
213
214
215
216
217
218
219
220
221
222
223
224
225
226
227
228
229
230
231
232
233
234
235
236
237
238
239
240
241
242
243
244
245
246
247
248
249
250
251
252
253
254
255
256
257
258
259
260
261
262
263
264
265
266
267
268
269
270
271
272
273
274
275
276
277
278
279
280
281
282
283
284
285
286
287
288
289
290
291
292
293
294
295
296
297
298
299
300
301
302
303
304
305
306
307
308
309
310
311
312
313
314
315
316
317
318
319
320
321
322
323
324
325
326
327
328
329
330
331
332
333
334
335
336
337
338
339
340
341
342
343
344
345
346
347
348
349
350
351
352
353
354
355
356
357
358
359
360
361
362
363
364
365
366
367
368
369
```
```python
def compute_mda_importance(
    model: Any,
    X: Union[pl.DataFrame, pd.DataFrame, "NDArray[Any]"],
    y: Union[pl.Series, pd.Series, "NDArray[Any]"],
    feature_names: list[str] | None = None,
    feature_groups: dict[str, list[str]] | None = None,
    removal_method: str = "mean",
    scoring: str | Callable | None = None,
    _n_jobs: int | None = None,
) -> dict[str, Any]:
    """Compute Mean Decrease in Accuracy (MDA) by feature removal.

    MDA measures the drop in model performance when features are removed or
    neutralized. Unlike Permutation Feature Importance (PFI) which shuffles
    feature values, MDA replaces feature values with a constant (mean, median,
    or zero), simulating complete feature unavailability.

    This approach naturally supports feature groups (e.g., one-hot encoded
    categoricals, related features like lat/lon) by removing multiple features
    simultaneously and measuring the joint importance.

    **Supported Models**:
    - Any fitted sklearn-compatible estimator with `score()` or `predict()` method
    - Classification: LogisticRegression, RandomForest, XGBoost, LightGBM, etc.
    - Regression: LinearRegression, Ridge, GradientBoosting, etc.

    Parameters
    ----------
    model : Any
        Fitted sklearn-compatible estimator (must have `score()` or `predict()` method)
    X : Union[pl.DataFrame, pd.DataFrame, np.ndarray]
        Feature matrix (n_samples, n_features)
    y : Union[pl.Series, pd.Series, np.ndarray]
        Target values (n_samples,)
    feature_names : list[str] | None, default None
        Feature names for labeling. If None, uses column names from DataFrame
        or generates numeric names for arrays
    feature_groups : dict[str, list[str]] | None, default None
        Dictionary mapping group names to lists of feature names.
        When provided, computes importance for feature groups instead of
        individual features. Example: {"location": ["lat", "lon"],
        "time": ["hour", "day", "month"]}
    removal_method : str, default "mean"
        How to neutralize features:
        - "mean": Replace with feature mean (recommended for continuous features)
        - "median": Replace with feature median (robust to outliers)
        - "zero": Replace with zero (can distort if zero is out-of-distribution)
    scoring : str | Callable | None, default None
        Scoring function to evaluate model performance. If None, uses model's
        default score method. Common options:
        - Classification: 'accuracy', 'roc_auc', 'f1'
        - Regression: 'r2', 'neg_mean_squared_error', 'neg_mean_absolute_error'
    n_jobs : int | None, default None
        Number of parallel jobs for scoring (-1 for all CPUs).
        Note: Parallelization is limited compared to sklearn's implementation
        since we need to modify data for each feature.

    Returns
    -------
    dict[str, Any]
        Dictionary with MDA importance results:
        - importances: Performance drop per feature/group (sorted descending)
        - feature_names: Feature/group labels (sorted by importance)
        - baseline_score: Model score before feature removal
        - removal_method: Method used to neutralize features
        - scoring: Scoring function used
        - n_features: Number of features/groups evaluated

    Raises
    ------
    ValueError
        If removal_method is not one of: "mean", "median", "zero"
    ValueError
        If feature_groups contains unknown feature names
    ValueError
        If X and y have different numbers of samples

    Examples
    --------
    >>> from sklearn.ensemble import RandomForestClassifier
    >>> from sklearn.datasets import make_classification
    >>> import numpy as np
    >>>
    >>> # Train a simple model
    >>> X, y = make_classification(n_samples=1000, n_features=10, n_informative=3, random_state=42)
    >>> model = RandomForestClassifier(n_estimators=50, random_state=42)
    >>> model.fit(X, y)
    >>>
    >>> # Compute MDA importance
    >>> mda = compute_mda_importance(
    ...     model=model,
    ...     X=X,
    ...     y=y,
    ...     removal_method='mean',
    ...     scoring='accuracy'
    ... )
    >>>
    >>> # Examine results
    >>> print(f"Baseline score: {mda['baseline_score']:.3f}")
    >>> print(f"Most important feature: {next(iter(mda['feature_names']))}")
    >>> print(f"Importance (accuracy drop): {next(iter(mda['importances'])):.3f}")
    Baseline score: 0.920
    Most important feature: feature_3
    Importance (accuracy drop): 0.124

    **Feature Groups Example**:

    >>> # Group related features (e.g., one-hot encoded categorical)
    >>> feature_groups = {
    ...     "category_A": ["feature_0", "feature_1", "feature_2"],
    ...     "category_B": ["feature_3", "feature_4"],
    ...     "numeric": ["feature_5", "feature_6", "feature_7"]
    ... }
    >>>
    >>> mda_groups = compute_mda_importance(
    ...     model=model,
    ...     X=X,
    ...     y=y,
    ...     feature_groups=feature_groups,
    ...     removal_method='mean'
    ... )
    >>>
    >>> # See which group is most important
    >>> print(f"Most important group: {next(iter(mda_groups['feature_names']))}")
    >>> print(f"Group importance: {next(iter(mda_groups['importances'])):.3f}")

    Notes
    -----
    **MDA vs PFI** (Permutation Feature Importance):

    **MDA Characteristics**:
    - Removes feature completely (sets to constant)
    - Simulates true feature unavailability
    - May show larger importance drops than PFI
    - Naturally supports feature groups
    - Similar computational cost to PFI

    **PFI Characteristics**:
    - Shuffles feature values (breaks feature-target relationship)
    - Preserves feature distribution
    - May show smaller importance drops
    - Requires additional logic for feature groups
    - More commonly used in literature

    **When to use MDA**:
    - Want to simulate complete feature removal
    - Need to evaluate feature groups jointly
    - Want more conservative importance estimates
    - Comparing "with feature" vs "without feature" scenarios

    **When to use PFI instead**:
    - Want to match published baselines (PFI more common)
    - Need to preserve feature distributions
    - Want less conservative importance estimates

    **Feature Groups**:
    Feature groups are useful for:
    - One-hot encoded categoricals (remove all dummy variables together)
    - Related features (lat/lon, year/month/day)
    - Multi-dimensional embeddings
    - Polynomial features of same base feature

    Removing feature groups jointly captures their combined importance,
    which can be higher than the sum of individual importances due to
    interactions between features in the group.

    **Removal Methods**:

    - **mean**: Most common choice for continuous features. Replaces feature
      with its training set mean. This is a "neutral" value that doesn't
      distort the model's input distribution.

    - **median**: More robust to outliers than mean. Useful for features with
      skewed distributions or outliers.

    - **zero**: Simple but can be problematic if zero is out-of-distribution
      for a feature (e.g., if feature is always positive). Use with caution.

    **Computational Cost**:
    - Time complexity: O(n_features * prediction_time) or O(n_groups * prediction_time)
    - Same order as PFI (one evaluation per feature/group)
    - Cannot be trivially parallelized (requires data modification)
    - Faster than SHAP for large datasets

    **Comparison with Other Methods**:

    | Method | Speed    | Groups | Local | Theory      | Bias |
    |--------|----------|--------|-------|-------------|------|
    | MDI    | Fastest  | No     | No    | Weak        | Yes  |
    | PFI    | Slow     | Hard   | No    | Strong      | No   |
    | MDA    | Slow     | Yes    | No    | Strong      | No   |
    | SHAP   | Medium   | No     | Yes   | Strongest   | No   |

    - **Speed**: MDI instant (from training), PFI/MDA slow (repeated scoring),
      SHAP medium (depends on data size)
    - **Groups**: MDA naturally supports, PFI requires workarounds, MDI/SHAP no
    - **Local**: SHAP provides per-sample importances, others are global only
    - **Theory**: SHAP has strongest game-theoretic foundation, PFI/MDA empirical
    - **Bias**: MDI biased toward high-cardinality features, others unbiased

    **Best Practices**:
    - Use validation/test set (not training data) for unbiased estimates
    - Compare MDA with PFI and SHAP for robustness
    - Use feature groups for one-hot encoded categoricals
    - Choose removal_method based on feature distributions
    - Verify model still makes reasonable predictions after removal

    References
    ----------
    .. [ALT] A. Altmann, L. Toloşi, O. Sander, T. Lengauer,
       "Permutation importance: a corrected feature importance measure",
       Bioinformatics, 26(10), 1340-1347, 2010.
    .. [FIS] A. Fisher, C. Rudin, F. Dominici,
       "All Models are Wrong, but Many are Useful: Learning a Variable's
       Importance by Studying an Entire Class of Prediction Models Simultaneously",
       JMLR, 20(177):1-81, 2019.
    """
    # Validate removal method
    valid_methods = ["mean", "median", "zero"]
    if removal_method not in valid_methods:
        raise ValueError(f"removal_method must be one of {valid_methods}, got '{removal_method}'")

    # Convert inputs to numpy arrays and extract feature names
    if isinstance(X, pl.DataFrame):
        if feature_names is None:
            feature_names = list(X.columns)  # Polars columns is already a list
        X_array = X.to_numpy()
    elif isinstance(X, pd.DataFrame):
        if feature_names is None:
            feature_names = X.columns.tolist()
        X_array = X.values
    else:
        X_array = np.asarray(X)
        if feature_names is None:
            feature_names = [f"feature_{i}" for i in range(X_array.shape[1])]

    y_array: NDArray[Any]
    if isinstance(y, pl.Series) or isinstance(y, pd.Series):
        y_array = y.to_numpy()
    else:
        y_array = np.asarray(y)

    # Validate dimensions
    n_samples, n_features = X_array.shape
    if len(y_array) != n_samples:
        raise ValueError(
            f"X and y have inconsistent numbers of samples: {n_samples} vs {len(y_array)}"
        )

    # Set up scoring function
    if scoring is None:
        scorer = None
        baseline_score = model.score(X_array, y_array)
        scoring_name = "default"
    else:
        from sklearn.metrics import get_scorer

        scorer = get_scorer(scoring) if isinstance(scoring, str) else scoring
        baseline_score = scorer(model, X_array, y_array)
        scoring_name = scoring if isinstance(scoring, str) else "custom"

    # Compute feature replacement values based on removal method
    if removal_method == "mean":
        replacement_values = np.mean(X_array, axis=0)
    elif removal_method == "median":
        replacement_values = np.median(X_array, axis=0)
    else:  # removal_method == "zero"
        replacement_values = np.zeros(n_features)

    # Determine whether we're evaluating individual features or groups
    if feature_groups is not None:
        # Validate feature groups (feature_names is always set by this point)
        assert feature_names is not None
        all_group_features: set[str] = set()
        for group_name, features in feature_groups.items():
            for feat in features:
                if feat not in feature_names:
                    raise ValueError(
                        f"Feature '{feat}' in group '{group_name}' not found in feature_names"
                    )
                all_group_features.add(feat)

        # Map feature names to indices
        feature_name_to_idx = {name: idx for idx, name in enumerate(feature_names)}

        # Compute importance for each group
        importances_list = []
        group_names = []

        for group_name, features in feature_groups.items():
            # Get indices for all features in this group
            feature_indices = [feature_name_to_idx[feat] for feat in features]

            # Create modified data with group features removed
            X_removed = X_array.copy()
            for idx in feature_indices:
                X_removed[:, idx] = replacement_values[idx]

            # Compute score with group removed
            removed_score = (
                model.score(X_removed, y_array)
                if scorer is None
                else scorer(model, X_removed, y_array)
            )

            # Importance is the drop in performance
            importance = baseline_score - removed_score
            importances_list.append(importance)
            group_names.append(group_name)

        importances = np.array(importances_list)
        eval_feature_names = group_names
        n_eval_features = len(feature_groups)

    else:
        # Compute importance for individual features
        importances_list = []

        for feature_idx in range(n_features):
            # Create modified data with feature removed
            X_removed = X_array.copy()
            X_removed[:, feature_idx] = replacement_values[feature_idx]

            # Compute score with feature removed
            removed_score = (
                model.score(X_removed, y_array)
                if scorer is None
                else scorer(model, X_removed, y_array)
            )

            # Importance is the drop in performance
            importance = baseline_score - removed_score
            importances_list.append(importance)

        importances = np.array(importances_list)
        eval_feature_names = feature_names
        n_eval_features = n_features

    # Sort by importance (descending)
    sorted_idx = np.argsort(importances)[::-1]

    # Type assertion: eval_feature_names is guaranteed to be set
    assert eval_feature_names is not None, "eval_feature_names should be set by this point"

    return {
        "importances": importances[sorted_idx],
        "feature_names": [eval_feature_names[i] for i in sorted_idx],
        "baseline_score": float(baseline_score),
        "removal_method": removal_method,
        "scoring": scoring_name,
        "n_features": n_eval_features,
    }
```

            analyze_ml_importance

```python
analyze_ml_importance(
    model,
    X,
    y,
    feature_names=None,
    methods=None,
    scoring=None,
    n_repeats=10,
    random_state=42,
)
```

        Comprehensive ML feature importance analysis comparing multiple methods.
Run multiple importance methods and generate a comparison report with
consensus ranking and interpretation.
Use this when you need to answer: "Which features does my model rely on,
and do different importance methods agree?"
The integrated analysis includes:
- Individual method results (MDI, PFI, MDA, SHAP)
- Consensus ranking (features important across methods)
- Method agreement/disagreement analysis
- Auto-generated insights and warnings
Why Compare Methods?
Different importance methods measure different aspects:
- MDI (Mean Decrease Impurity): Fast, but biased toward high-cardinality features
- PFI (Permutation): Unbiased, measures predictive importance
- MDA (Mean Decrease Accuracy): Similar to PFI but removes features completely
- SHAP: Theoretically sound, based on game theory
Strong consensus across methods indicates robust feature importance.
Disagreement suggests model-specific artifacts or feature interactions.
Parameters
model : Any
    Fitted model. Requirements vary by method:
    - MDI: Must have feature_importances_ (tree-based models)
    - PFI, MDA: Must have predict() or score()
    - SHAP: Must be compatible with TreeExplainer
X : Union[pl.DataFrame, pd.DataFrame, np.ndarray]
    Feature matrix (n_samples, n_features)
y : Union[pl.Series, pd.Series, np.ndarray]
    Target values (n_samples,)
feature_names : list[str] | None, default None
    Feature names for labeling. If None, uses column names from DataFrame
    or generates numeric names
methods : list[str] | None, default ["mdi", "pfi", "shap"]
    Which methods to run. Options: "mdi", "pfi", "mda", "shap"
scoring : str | Callable | None, default None
    Scoring metric for PFI and MDA
n_repeats : int, default 10
    Number of permutations for PFI
random_state : int | None, default 42
    Random seed for reproducibility
Returns
dict[str, Any]
    Comprehensive analysis results:
    - method_results: Dict of individual method outputs
    - consensus_ranking: Features ranked by average rank across methods
    - method_agreement: Spearman correlations between method rankings
    - top_features_consensus: Features in top 10 for ALL methods
    - warnings: Detected issues
    - interpretation: Auto-generated summary
    - methods_run: Methods successfully executed
    - methods_failed: Failed methods with error messages
Raises
ValueError
    If no methods specified or all methods fail
Examples

from sklearn.ensemble import RandomForestClassifier
from sklearn.datasets import make_classification
Create synthetic dataset
X, y = make_classification(n_samples=1000, n_features=10, random_state=42)
model = RandomForestClassifier(n_estimators=50, random_state=42)
model.fit(X, y)
Comprehensive importance analysis
result = analyze_ml_importance(model, X, y, methods=["mdi", "pfi"])
Quick summary
print(result["interpretation"])

              Source code in src/ml4t/diagnostic/metrics/importance_analysis.py
```python
 82
 83
 84
 85
 86
 87
 88
 89
 90
 91
 92
 93
 94
 95
 96
 97
 98
 99
100
101
102
103
104
105
106
107
108
109
110
111
112
113
114
115
116
117
118
119
120
121
122
123
124
125
126
127
128
129
130
131
132
133
134
135
136
137
138
139
140
141
142
143
144
145
146
147
148
149
150
151
152
153
154
155
156
157
158
159
160
161
162
163
164
165
166
167
168
169
170
171
172
173
174
175
176
177
178
179
180
181
182
183
184
185
186
187
188
189
190
191
192
193
194
195
196
197
198
199
200
201
202
203
204
205
206
207
208
209
210
211
212
213
214
215
216
217
218
219
220
221
222
223
224
225
226
227
228
229
230
231
232
233
234
235
236
237
238
239
240
241
242
243
244
245
246
247
248
249
250
251
252
253
254
255
256
257
258
259
260
261
262
263
264
265
266
267
268
269
270
271
272
273
274
275
276
277
278
279
280
281
282
283
284
285
286
287
288
289
290
291
292
293
294
295
296
297
298
299
300
301
302
303
304
305
306
307
308
309
310
311
312
313
314
315
316
317
318
319
320
321
322
323
324
325
326
327
328
329
330
331
332
333
334
335
336
337
338
```
```python
def analyze_ml_importance(
    model: Any,
    X: Union[pl.DataFrame, pd.DataFrame, "NDArray[Any]"],
    y: Union[pl.Series, pd.Series, "NDArray[Any]"],
    feature_names: list[str] | None = None,
    methods: list[str] | None = None,
    scoring: str | Callable | None = None,
    n_repeats: int = 10,
    random_state: int | None = 42,
) -> dict[str, Any]:
    """Comprehensive ML feature importance analysis comparing multiple methods.

    Run multiple importance methods and generate a comparison report with
    consensus ranking and interpretation.

    Use this when you need to answer: "Which features does my model rely on,
    and do different importance methods agree?"

    The integrated analysis includes:
    - Individual method results (MDI, PFI, MDA, SHAP)
    - Consensus ranking (features important across methods)
    - Method agreement/disagreement analysis
    - Auto-generated insights and warnings

    **Why Compare Methods?**

    Different importance methods measure different aspects:
    - **MDI** (Mean Decrease Impurity): Fast, but biased toward high-cardinality features
    - **PFI** (Permutation): Unbiased, measures predictive importance
    - **MDA** (Mean Decrease Accuracy): Similar to PFI but removes features completely
    - **SHAP**: Theoretically sound, based on game theory

    Strong consensus across methods indicates robust feature importance.
    Disagreement suggests model-specific artifacts or feature interactions.

    Parameters
    ----------
    model : Any
        Fitted model. Requirements vary by method:
        - MDI: Must have `feature_importances_` (tree-based models)
        - PFI, MDA: Must have `predict()` or `score()`
        - SHAP: Must be compatible with TreeExplainer
    X : Union[pl.DataFrame, pd.DataFrame, np.ndarray]
        Feature matrix (n_samples, n_features)
    y : Union[pl.Series, pd.Series, np.ndarray]
        Target values (n_samples,)
    feature_names : list[str] | None, default None
        Feature names for labeling. If None, uses column names from DataFrame
        or generates numeric names
    methods : list[str] | None, default ["mdi", "pfi", "shap"]
        Which methods to run. Options: "mdi", "pfi", "mda", "shap"
    scoring : str | Callable | None, default None
        Scoring metric for PFI and MDA
    n_repeats : int, default 10
        Number of permutations for PFI
    random_state : int | None, default 42
        Random seed for reproducibility

    Returns
    -------
    dict[str, Any]
        Comprehensive analysis results:
        - method_results: Dict of individual method outputs
        - consensus_ranking: Features ranked by average rank across methods
        - method_agreement: Spearman correlations between method rankings
        - top_features_consensus: Features in top 10 for ALL methods
        - warnings: Detected issues
        - interpretation: Auto-generated summary
        - methods_run: Methods successfully executed
        - methods_failed: Failed methods with error messages

    Raises
    ------
    ValueError
        If no methods specified or all methods fail

    Examples
    --------
    >>> from sklearn.ensemble import RandomForestClassifier
    >>> from sklearn.datasets import make_classification
    >>>
    >>> # Create synthetic dataset
    >>> X, y = make_classification(n_samples=1000, n_features=10, random_state=42)
    >>> model = RandomForestClassifier(n_estimators=50, random_state=42)
    >>> model.fit(X, y)
    >>>
    >>> # Comprehensive importance analysis
    >>> result = analyze_ml_importance(model, X, y, methods=["mdi", "pfi"])
    >>>
    >>> # Quick summary
    >>> print(result["interpretation"])
    """
    if methods is None:
        methods = ["mdi", "pfi", "shap"]

    if not methods:
        raise ValueError("At least one method must be specified")

    # Extract feature names if not provided
    if feature_names is None:
        if isinstance(X, pl.DataFrame | pd.DataFrame):
            feature_names = list(X.columns)
        else:
            # Generate numeric feature names
            n_features = X.shape[1] if hasattr(X, "shape") else len(X[0])
            feature_names = [f"f{i}" for i in range(n_features)]

    # Run each method with try/except for optional dependencies
    results = {}
    method_failures = []

    if "mdi" in methods:
        try:
            results["mdi"] = compute_mdi_importance(model, feature_names=feature_names)
        except Exception as e:
            method_failures.append(("mdi", str(e)))

    if "pfi" in methods:
        try:
            results["pfi"] = compute_permutation_importance(
                model,
                X,
                y,
                feature_names=feature_names,
                scoring=scoring,
                n_repeats=n_repeats,
                random_state=random_state,
            )
        except Exception as e:
            method_failures.append(("pfi", str(e)))

    if "mda" in methods:
        try:
            results["mda"] = compute_mda_importance(
                model, X, y, feature_names=feature_names, scoring=scoring
            )
        except Exception as e:
            method_failures.append(("mda", str(e)))

    if "shap" in methods:
        try:
            results["shap"] = compute_shap_importance(model, X, feature_names=feature_names)
        except ImportError:
            method_failures.append(
                (
                    "shap",
                    "shap library not installed. Install with: pip install ml4t-diagnostic[ml]",
                )
            )
        except Exception as e:
            method_failures.append(("shap", str(e)))

    # Check if at least one method succeeded
    if not results:
        error_msg = "All methods failed:\n" + "\n".join(
            f"  - {method}: {error}" for method, error in method_failures
        )
        raise ValueError(error_msg)

    # 2. Compute consensus ranking
    # Convert each method's importance to rankings (1 = most important)
    rankings = {}
    for method_name, result in results.items():
        # Get feature names and importances for this method
        method_feature_names = result["feature_names"]

        if method_name == "pfi":
            importances = result["importances_mean"]
        elif method_name in ["shap", "mdi", "mda"]:
            importances = result["importances"]
        else:
            # Shouldn't happen, but handle gracefully
            continue

        # Create a mapping from feature name to importance
        feature_to_importance = dict(zip(method_feature_names, importances, strict=False))

        # Map to our canonical feature_names list (handle missing features)
        importance_values = np.array(
            [feature_to_importance.get(fname, 0.0) for fname in feature_names]
        )

        # Rank (higher importance = lower rank number, i.e., rank 0 is most important)
        ranks = np.argsort(np.argsort(importance_values)[::-1])
        rankings[method_name] = ranks

    # Average ranks across methods
    avg_ranks = np.mean(list(rankings.values()), axis=0)
    consensus_order = np.argsort(avg_ranks)

    # Get feature names in consensus order
    consensus_ranking = [feature_names[i] for i in consensus_order]

    # 3. Compute method agreement (Spearman correlation between rankings)
    method_agreement = {}
    method_names = list(rankings.keys())
    for i, m1 in enumerate(method_names):
        for m2 in method_names[i + 1 :]:
            corr, _ = spearmanr(rankings[m1], rankings[m2])
            method_agreement[f"{m1}_vs_{m2}"] = float(corr)

    # 4. Identify consensus top features (top 10 in all methods)
    top_n = 10
    top_features_by_method = {}
    for method_name, result in results.items():
        # Get top N feature names from this method
        method_top_features = result["feature_names"][:top_n]
        top_features_by_method[method_name] = set(method_top_features)

    consensus_top = (
        set.intersection(*top_features_by_method.values()) if top_features_by_method else set()
    )

    # 5. Generate warnings
    warnings = []

    # Warning: High MDI but low PFI (possible overfitting)
    if "mdi" in results and "pfi" in results:
        mdi_top = set(results["mdi"]["feature_names"][:5])
        pfi_top = set(results["pfi"]["feature_names"][:5])
        disagreement = mdi_top - pfi_top
        if disagreement:
            warnings.append(
                f"Features {disagreement} rank high in MDI but not PFI - possible overfitting to tree structure"
            )

    # Warning: Low agreement between methods
    if method_agreement:
        min_agreement = min(method_agreement.values())
        if min_agreement < 0.5:
            warnings.append(
                f"Low agreement between methods (min correlation: {min_agreement:.2f}) - results may be unreliable"
            )

    # Add method failures to warnings
    if method_failures:
        for method, error in method_failures:
            warnings.append(f"Method '{method}' failed: {error}")

    # 6. Generate interpretation
    interpretation = _generate_ml_importance_interpretation(
        consensus_ranking[:10],
        method_agreement,
        warnings,
        len(consensus_top),
    )

    return {
        "method_results": results,
        "consensus_ranking": consensus_ranking,
        "method_agreement": method_agreement,
        "top_features_consensus": list(consensus_top),
        "warnings": warnings,
        "interpretation": interpretation,
        "methods_run": list(results.keys()),
        "methods_failed": method_failures,
    }
```

            compute_h_statistic

```python
compute_h_statistic(
    model,
    X,
    feature_pairs=None,
    feature_names=None,
    n_samples=100,
    grid_resolution=20,
)
```

        Compute Friedman's H-statistic for feature interaction strength.
The H-statistic (Friedman & Popescu 2008) measures how much of the variation
in predictions can be attributed to interactions between feature pairs, beyond
their individual main effects.
Algorithm:
1. For each feature pair (j, k):
   - Compute 2D partial dependence PD_{jk}(x_j, x_k)
   - Compute 1D partial dependences PD_j(x_j) and PD_k(x_k)
   - Compute H^2 = sum[PD_{jk} - PD_j - PD_k]^2 / sum[PD_{jk}^2]
   - H ranges from 0 (no interaction) to 1 (pure interaction)
Parameters
model : Any
    Trained model with .predict() method
X : Union[pl.DataFrame, pd.DataFrame, np.ndarray]
    Feature matrix (n_samples, n_features)
feature_pairs : list[tuple[int, int]] | list[tuple[str, str]] | None, default None
    List of (i, j) pairs to test. If None, tests all pairs.
feature_names : list[str] | None, default None
    Feature names. If None, uses column names or f0, f1, ...
n_samples : int, default 100
    Number of samples to use for PD computation (subsample if needed)
grid_resolution : int, default 20
    Grid size for PD evaluation
Returns
dict[str, Any]
    Dictionary with:
    - h_statistics: List of (feature_i, feature_j, H_value) sorted by H descending
    - feature_names: List of feature names used
    - n_features: Number of features
    - n_pairs_tested: Number of pairs tested
    - computation_time: Time in seconds
References

Friedman, J. H., & Popescu, B. E. (2008). Predictive learning via rule ensembles.
  The Annals of Applied Statistics, 2(3), 916-954.

Examples

import lightgbm as lgb
model = lgb.LGBMRegressor()
model.fit(X_train, y_train)
results = compute_h_statistic(model, X_test)
for feat_i, feat_j, h_val in results["h_statistics"]:
...     print(f"  {feat_i} x {feat_j}: H = {h_val:.4f}")

              Source code in src/ml4t/diagnostic/metrics/interactions.py
```python
 37
 38
 39
 40
 41
 42
 43
 44
 45
 46
 47
 48
 49
 50
 51
 52
 53
 54
 55
 56
 57
 58
 59
 60
 61
 62
 63
 64
 65
 66
 67
 68
 69
 70
 71
 72
 73
 74
 75
 76
 77
 78
 79
 80
 81
 82
 83
 84
 85
 86
 87
 88
 89
 90
 91
 92
 93
 94
 95
 96
 97
 98
 99
100
101
102
103
104
105
106
107
108
109
110
111
112
113
114
115
116
117
118
119
120
121
122
123
124
125
126
127
128
129
130
131
132
133
134
135
136
137
138
139
140
141
142
143
144
145
146
147
148
149
150
151
152
153
154
155
156
157
158
159
160
161
162
163
164
165
166
167
168
169
170
171
172
173
174
175
176
177
178
179
180
181
182
183
184
185
186
187
188
189
190
191
192
193
194
195
196
197
198
199
200
201
202
203
204
205
206
```
```python
def compute_h_statistic(
    model: Any,
    X: Union[pl.DataFrame, pd.DataFrame, "NDArray[Any]"],
    feature_pairs: list[tuple[int, int]] | list[tuple[str, str]] | None = None,
    feature_names: list[str] | None = None,
    n_samples: int = 100,
    grid_resolution: int = 20,
) -> dict[str, Any]:
    """Compute Friedman's H-statistic for feature interaction strength.

    The H-statistic (Friedman & Popescu 2008) measures how much of the variation
    in predictions can be attributed to interactions between feature pairs, beyond
    their individual main effects.

    **Algorithm**:
    1. For each feature pair (j, k):
       - Compute 2D partial dependence PD_{jk}(x_j, x_k)
       - Compute 1D partial dependences PD_j(x_j) and PD_k(x_k)
       - Compute H^2 = sum[PD_{jk} - PD_j - PD_k]^2 / sum[PD_{jk}^2]
       - H ranges from 0 (no interaction) to 1 (pure interaction)

    Parameters
    ----------
    model : Any
        Trained model with .predict() method
    X : Union[pl.DataFrame, pd.DataFrame, np.ndarray]
        Feature matrix (n_samples, n_features)
    feature_pairs : list[tuple[int, int]] | list[tuple[str, str]] | None, default None
        List of (i, j) pairs to test. If None, tests all pairs.
    feature_names : list[str] | None, default None
        Feature names. If None, uses column names or f0, f1, ...
    n_samples : int, default 100
        Number of samples to use for PD computation (subsample if needed)
    grid_resolution : int, default 20
        Grid size for PD evaluation

    Returns
    -------
    dict[str, Any]
        Dictionary with:
        - h_statistics: List of (feature_i, feature_j, H_value) sorted by H descending
        - feature_names: List of feature names used
        - n_features: Number of features
        - n_pairs_tested: Number of pairs tested
        - computation_time: Time in seconds

    References
    ----------
    - Friedman, J. H., & Popescu, B. E. (2008). Predictive learning via rule ensembles.
      The Annals of Applied Statistics, 2(3), 916-954.

    Examples
    --------
    >>> import lightgbm as lgb
    >>> model = lgb.LGBMRegressor()
    >>> model.fit(X_train, y_train)
    >>> results = compute_h_statistic(model, X_test)
    >>> for feat_i, feat_j, h_val in results["h_statistics"]:
    ...     print(f"  {feat_i} x {feat_j}: H = {h_val:.4f}")
    """
    start_time = time.time()

    # Convert input to numpy
    X_array, feature_names_list = _to_numpy_with_feature_names(X, feature_names)
    feature_names = feature_names_list

    n_total_samples, n_features = X_array.shape

    # Subsample if needed
    if n_total_samples > n_samples:
        rng = np.random.default_rng(42)
        indices = rng.choice(n_total_samples, size=n_samples, replace=False)
        X_sample = X_array[indices]
    else:
        X_sample = X_array
        n_samples = n_total_samples

    # Generate feature pairs if not provided - always convert to int pairs
    pairs_int: list[tuple[int, int]]
    if feature_pairs is None:
        # Test all pairs
        pairs_int = [(i, j) for i in range(n_features) for j in range(i + 1, n_features)]
    elif feature_names and len(feature_pairs) > 0 and isinstance(feature_pairs[0][0], str):
        # Convert string pairs to indices
        name_to_idx = {name: idx for idx, name in enumerate(feature_names)}
        pairs_int = [(name_to_idx[str(i)], name_to_idx[str(j)]) for i, j in feature_pairs]
    else:
        # Already integer pairs
        pairs_int = [(int(i), int(j)) for i, j in feature_pairs]

    # Ensure feature_names is a list for indexing
    feature_names_list = list(feature_names)

    h_results: list[tuple[str, str, float]] = []

    for feat_i, feat_j in pairs_int:
        # Create grids for features i and j
        x_i_grid = np.linspace(
            float(X_sample[:, feat_i].min()), float(X_sample[:, feat_i].max()), grid_resolution
        )
        x_j_grid = np.linspace(
            float(X_sample[:, feat_j].min()), float(X_sample[:, feat_j].max()), grid_resolution
        )

        # Compute 2D partial dependence PD_{ij}
        pd_2d = np.zeros((grid_resolution, grid_resolution))
        for gi, x_i_val in enumerate(x_i_grid):
            for gj, x_j_val in enumerate(x_j_grid):
                # Replace features i and j with grid values
                X_temp = X_sample.copy()
                X_temp[:, feat_i] = x_i_val
                X_temp[:, feat_j] = x_j_val
                # Average prediction over all samples
                pd_2d[gi, gj] = model.predict(X_temp).mean()

        # Compute 1D partial dependences PD_i and PD_j
        pd_i = np.zeros(grid_resolution)
        for gi, x_i_val in enumerate(x_i_grid):
            X_temp = X_sample.copy()
            X_temp[:, feat_i] = x_i_val
            pd_i[gi] = model.predict(X_temp).mean()

        pd_j = np.zeros(grid_resolution)
        for gj, x_j_val in enumerate(x_j_grid):
            X_temp = X_sample.copy()
            X_temp[:, feat_j] = x_j_val
            pd_j[gj] = model.predict(X_temp).mean()

        # Compute H-statistic
        # H^2 = sum[PD_{ij} - PD_i - PD_j + PD_const]^2 / sum[PD_{ij}^2]

        # For numerical stability, center everything
        pd_const = pd_2d.mean()
        pd_i_centered = pd_i - pd_const
        pd_j_centered = pd_j - pd_const
        pd_2d_centered = pd_2d - pd_const

        # Interaction component: PD_{ij} - PD_i - PD_j
        # Need to broadcast pd_i and pd_j to 2D
        pd_i_broadcast = pd_i_centered[:, np.newaxis]  # Shape: (grid_resolution, 1)
        pd_j_broadcast = pd_j_centered[np.newaxis, :]  # Shape: (1, grid_resolution)

        interaction = pd_2d_centered - pd_i_broadcast - pd_j_broadcast

        # H-statistic
        numerator = np.sum(interaction**2)
        denominator = np.sum(pd_2d_centered**2)

        if denominator > 1e-10:  # Avoid division by zero
            h_squared = numerator / denominator
            h_stat = np.sqrt(max(0, h_squared))  # Ensure non-negative
        else:
            h_stat = 0.0

        h_results.append((feature_names_list[feat_i], feature_names_list[feat_j], float(h_stat)))

    # Sort by H-statistic descending
    h_results.sort(key=lambda x: x[2], reverse=True)

    computation_time = time.time() - start_time

    return {
        "h_statistics": h_results,
        "feature_names": feature_names,
        "n_features": n_features,
        "n_pairs_tested": len(h_results),
        "n_samples_used": n_samples,
        "grid_resolution": grid_resolution,
        "computation_time": computation_time,
    }
```

            compute_shap_interactions

```python
compute_shap_interactions(
    model,
    X,
    feature_names=None,
    _check_additivity=False,
    max_samples=None,
    top_k=None,
)
```

        Compute SHAP interaction values for feature pairs.
SHAP interaction values decompose the SHAP value of each feature into:
- Main effect (the feature's individual contribution)
- Interaction effects (how the feature's impact changes with other features)
Parameters
model : Any
    Trained tree-based model
X : Union[pl.DataFrame, pd.DataFrame, np.ndarray]
    Feature matrix (n_samples, n_features)
feature_names : list[str] | None, default None
    Feature names. If None, uses column names or f0, f1, ...
_check_additivity : bool, default False
    Internal parameter (not used for interaction values)
max_samples : int | None, default None
    Maximum samples to use (subsample if larger)
top_k : int | None, default None
    Return only top K interactions by absolute magnitude
Returns
dict[str, Any]
    Dictionary with:
    - interaction_matrix: (n_features, n_features) mean absolute interactions
    - feature_names: List of feature names
    - top_interactions: List of (feature_i, feature_j, mean_interaction) sorted by magnitude
    - n_features: Number of features
    - n_samples_used: Number of samples used
    - computation_time: Time in seconds
Notes

Requires shap package (install with: pip install ml4t-diagnostic[ml])
Only works with tree-based models (uses TreeExplainer)
Interaction matrix is symmetric: interaction(i,j) = interaction(j,i)

              Source code in src/ml4t/diagnostic/metrics/interactions.py
```python
209
210
211
212
213
214
215
216
217
218
219
220
221
222
223
224
225
226
227
228
229
230
231
232
233
234
235
236
237
238
239
240
241
242
243
244
245
246
247
248
249
250
251
252
253
254
255
256
257
258
259
260
261
262
263
264
265
266
267
268
269
270
271
272
273
274
275
276
277
278
279
280
281
282
283
284
285
286
287
288
289
290
291
292
293
294
295
296
297
298
299
300
301
302
303
304
305
306
307
308
309
310
311
312
313
314
315
316
317
318
319
320
321
322
323
324
325
326
327
328
329
330
331
332
333
334
335
336
```
```python
def compute_shap_interactions(
    model: Any,
    X: Union[pl.DataFrame, pd.DataFrame, "NDArray[Any]"],
    feature_names: list[str] | None = None,
    _check_additivity: bool = False,
    max_samples: int | None = None,
    top_k: int | None = None,
) -> dict[str, Any]:
    """Compute SHAP interaction values for feature pairs.

    SHAP interaction values decompose the SHAP value of each feature into:
    - Main effect (the feature's individual contribution)
    - Interaction effects (how the feature's impact changes with other features)

    Parameters
    ----------
    model : Any
        Trained tree-based model
    X : Union[pl.DataFrame, pd.DataFrame, np.ndarray]
        Feature matrix (n_samples, n_features)
    feature_names : list[str] | None, default None
        Feature names. If None, uses column names or f0, f1, ...
    _check_additivity : bool, default False
        Internal parameter (not used for interaction values)
    max_samples : int | None, default None
        Maximum samples to use (subsample if larger)
    top_k : int | None, default None
        Return only top K interactions by absolute magnitude

    Returns
    -------
    dict[str, Any]
        Dictionary with:
        - interaction_matrix: (n_features, n_features) mean absolute interactions
        - feature_names: List of feature names
        - top_interactions: List of (feature_i, feature_j, mean_interaction) sorted by magnitude
        - n_features: Number of features
        - n_samples_used: Number of samples used
        - computation_time: Time in seconds

    Notes
    -----
    - Requires shap package (install with: pip install ml4t-diagnostic[ml])
    - Only works with tree-based models (uses TreeExplainer)
    - Interaction matrix is symmetric: interaction(i,j) = interaction(j,i)
    """
    start_time = time.time()

    # Check shap availability
    try:
        import shap
    except ImportError as e:
        raise ImportError(
            f"SHAP is required for interaction values. {DEPS.shap.install_guidance}"
        ) from e

    # Convert input to numpy and extract feature names
    X_array, feature_names = _to_numpy_with_feature_names(X, feature_names)

    n_total_samples, n_features = X_array.shape

    # Subsample if needed
    if max_samples is not None and n_total_samples > max_samples:
        rng = np.random.default_rng(42)
        indices = rng.choice(n_total_samples, size=max_samples, replace=False)
        X_sample = X_array[indices]
        n_samples_used = max_samples
    else:
        X_sample = X_array
        n_samples_used = n_total_samples

    # Compute SHAP interaction values using TreeExplainer
    explainer = shap.TreeExplainer(model)
    shap_interaction_values = explainer.shap_interaction_values(X_sample)

    # Handle multi-output models (classification)
    if isinstance(shap_interaction_values, list):
        # List format: use positive class for binary, average for multiclass
        if len(shap_interaction_values) == 2:
            shap_interaction_values = shap_interaction_values[1]
        else:
            shap_interaction_values = np.mean(shap_interaction_values, axis=0)

    # Check if we have a 4D array (n_samples, n_features, n_features, n_classes)
    if shap_interaction_values.ndim == 4:
        if shap_interaction_values.shape[-1] == 2:
            # Binary classification: use positive class (index 1)
            shap_interaction_values = shap_interaction_values[:, :, :, 1]
        else:
            # Multiclass: average absolute values across classes
            shap_interaction_values = np.mean(np.abs(shap_interaction_values), axis=-1)

    # Shape should now be: (n_samples, n_features, n_features)

    # Compute mean absolute interaction matrix
    interaction_matrix = np.mean(np.abs(shap_interaction_values), axis=0)

    # Ensure 2D matrix (n_features, n_features)
    if interaction_matrix.ndim != 2:
        raise ValueError(
            f"Interaction matrix should be 2D but got shape {interaction_matrix.shape}. "
            f"Raw SHAP values shape: {shap_interaction_values.shape}"
        )

    # Extract top interactions (off-diagonal, upper triangle to avoid duplicates)
    interactions_list = []
    for i in range(n_features):
        for j in range(i + 1, n_features):  # Upper triangle only
            mean_interaction = float(interaction_matrix[i, j])
            interactions_list.append((feature_names[i], feature_names[j], mean_interaction))

    # Sort by absolute interaction strength descending
    interactions_list.sort(key=lambda x: abs(x[2]), reverse=True)

    # Limit to top K if requested
    if top_k is not None:
        interactions_list = interactions_list[:top_k]

    computation_time = time.time() - start_time

    return {
        "interaction_matrix": interaction_matrix,
        "feature_names": feature_names,
        "top_interactions": interactions_list,
        "n_features": n_features,
        "n_samples_used": n_samples_used,
        "computation_time": computation_time,
    }
```

            analyze_interactions

```python
analyze_interactions(
    model,
    X,
    y,
    feature_pairs=None,
    methods=None,
    n_quantiles=5,
    grid_resolution=20,
    max_samples=200,
)
```

        Comprehensive feature interaction analysis comparing multiple methods.
Run multiple interaction detection methods and generate a comparison report
with consensus ranking and interpretation.
Use this when you need to answer: "Which feature pairs interact in my model,
and do different interaction methods agree?"
The integrated analysis includes:
- Individual method results (Conditional IC, H-statistic, SHAP interactions)
- Consensus ranking (interactions important across methods)
- Method agreement/disagreement analysis
- Auto-generated insights and warnings
Parameters
model : Any
    Fitted model. Requirements vary by method:
    - Conditional IC: Not used (analyzes feature correlations)
    - H-statistic: Must have predict() method
    - SHAP: Must be compatible with TreeExplainer
X : Union[pl.DataFrame, pd.DataFrame, np.ndarray]
    Feature matrix (n_samples, n_features)
y : Union[pl.Series, pd.Series, np.ndarray]
    Target values (n_samples,)
feature_pairs : list[tuple[str, str]] | None, default None
    Specific feature pairs to analyze. If None, tests all pairs.
methods : list[str] | None, default ["conditional_ic", "h_statistic", "shap"]
    Which methods to run.
n_quantiles : int, default 5
    Number of quantile bins for Conditional IC
grid_resolution : int, default 20
    Grid size for partial dependence in H-statistic
max_samples : int, default 200
    Maximum samples for SHAP and H-statistic
Returns
dict[str, Any]
    Comprehensive analysis results:
    - method_results: Dict of individual method outputs
    - consensus_ranking: Feature pairs ranked by average rank across methods
    - method_agreement: Spearman correlations between method rankings
    - top_interactions_consensus: Pairs in top 10 for ALL methods
    - warnings: Detected issues
    - interpretation: Auto-generated summary
    - methods_run: Methods successfully executed
    - methods_failed: Failed methods with error messages
Raises
ValueError
    If all methods fail or no methods specified

              Source code in src/ml4t/diagnostic/metrics/interactions.py
```python
398
399
400
401
402
403
404
405
406
407
408
409
410
411
412
413
414
415
416
417
418
419
420
421
422
423
424
425
426
427
428
429
430
431
432
433
434
435
436
437
438
439
440
441
442
443
444
445
446
447
448
449
450
451
452
453
454
455
456
457
458
459
460
461
462
463
464
465
466
467
468
469
470
471
472
473
474
475
476
477
478
479
480
481
482
483
484
485
486
487
488
489
490
491
492
493
494
495
496
497
498
499
500
501
502
503
504
505
506
507
508
509
510
511
512
513
514
515
516
517
518
519
520
521
522
523
524
525
526
527
528
529
530
531
532
533
534
535
536
537
538
539
540
541
542
543
544
545
546
547
548
549
550
551
552
553
554
555
556
557
558
559
560
561
562
563
564
565
566
567
568
569
570
571
572
573
574
575
576
577
578
579
580
581
582
583
584
585
586
587
588
589
590
591
592
593
594
595
596
597
598
599
600
601
602
603
604
605
606
607
608
609
610
611
612
613
614
615
616
617
618
619
620
621
622
623
624
625
626
627
628
629
630
631
632
633
634
635
636
637
638
639
640
641
642
643
644
645
646
647
648
649
650
651
652
653
654
655
656
657
658
659
660
661
662
663
664
665
666
667
668
669
670
671
672
673
674
675
676
677
678
679
680
681
682
683
684
685
686
687
688
689
690
691
692
693
694
695
696
697
698
699
700
701
702
703
704
705
706
707
708
709
710
711
712
713
714
715
716
717
718
719
720
721
722
723
724
725
726
727
728
729
730
731
732
733
734
735
736
737
738
739
740
741
742
743
744
745
746
747
748
749
750
751
752
753
754
755
756
757
758
759
```
```python
def analyze_interactions(
    model: Any,
    X: Union[pl.DataFrame, pd.DataFrame, "NDArray[Any]"],
    y: Union[pl.Series, pd.Series, "NDArray[Any]"],
    feature_pairs: list[tuple[str, str]] | None = None,
    methods: list[str] | None = None,
    n_quantiles: int = 5,
    grid_resolution: int = 20,
    max_samples: int = 200,
) -> dict[str, Any]:
    """Comprehensive feature interaction analysis comparing multiple methods.

    Run multiple interaction detection methods and generate a comparison report
    with consensus ranking and interpretation.

    Use this when you need to answer: "Which feature pairs interact in my model,
    and do different interaction methods agree?"

    The integrated analysis includes:
    - Individual method results (Conditional IC, H-statistic, SHAP interactions)
    - Consensus ranking (interactions important across methods)
    - Method agreement/disagreement analysis
    - Auto-generated insights and warnings

    Parameters
    ----------
    model : Any
        Fitted model. Requirements vary by method:
        - Conditional IC: Not used (analyzes feature correlations)
        - H-statistic: Must have `predict()` method
        - SHAP: Must be compatible with TreeExplainer
    X : Union[pl.DataFrame, pd.DataFrame, np.ndarray]
        Feature matrix (n_samples, n_features)
    y : Union[pl.Series, pd.Series, np.ndarray]
        Target values (n_samples,)
    feature_pairs : list[tuple[str, str]] | None, default None
        Specific feature pairs to analyze. If None, tests all pairs.
    methods : list[str] | None, default ["conditional_ic", "h_statistic", "shap"]
        Which methods to run.
    n_quantiles : int, default 5
        Number of quantile bins for Conditional IC
    grid_resolution : int, default 20
        Grid size for partial dependence in H-statistic
    max_samples : int, default 200
        Maximum samples for SHAP and H-statistic

    Returns
    -------
    dict[str, Any]
        Comprehensive analysis results:
        - method_results: Dict of individual method outputs
        - consensus_ranking: Feature pairs ranked by average rank across methods
        - method_agreement: Spearman correlations between method rankings
        - top_interactions_consensus: Pairs in top 10 for ALL methods
        - warnings: Detected issues
        - interpretation: Auto-generated summary
        - methods_run: Methods successfully executed
        - methods_failed: Failed methods with error messages

    Raises
    ------
    ValueError
        If all methods fail or no methods specified
    """
    if methods is None:
        methods = ["conditional_ic", "h_statistic", "shap"]

    if not methods:
        raise ValueError("At least one method must be specified")

    # Extract feature names if not provided
    if isinstance(X, pl.DataFrame | pd.DataFrame):
        feature_names = list(X.columns)
    else:
        # Generate numeric feature names
        n_features = X.shape[1] if hasattr(X, "shape") else len(X[0])
        feature_names = [f"f{i}" for i in range(n_features)]

    # Determine feature pairs to analyze
    if feature_pairs is None:
        # Test all pairs
        n_features = len(feature_names)
        all_pairs = []
        for i in range(n_features):
            for j in range(i + 1, n_features):
                all_pairs.append((feature_names[i], feature_names[j]))
        feature_pairs = all_pairs
    else:
        # Validate provided pairs
        feature_set = set(feature_names)
        for pair in feature_pairs:
            if len(pair) != 2:
                raise ValueError(f"Feature pair must have exactly 2 elements: {pair}")
            if pair[0] not in feature_set or pair[1] not in feature_set:
                raise ValueError(
                    f"Feature pair contains unknown features: {pair}. Available features: {feature_names}"
                )

    # Run each method with try/except for optional dependencies and errors
    results = {}
    method_failures = []

    if "conditional_ic" in methods:
        try:
            # For Conditional IC, we need to run it for each pair
            ic_results: list[tuple[str, str, float | None]] = []
            for feat_a, feat_b in feature_pairs:
                # Extract columns
                x_a: pl.Series | pd.Series | NDArray[Any]
                x_b: pl.Series | pd.Series | NDArray[Any]
                if isinstance(X, pl.DataFrame) or isinstance(X, pd.DataFrame):
                    x_a = X[feat_a]
                    x_b = X[feat_b]
                else:
                    # numpy array - need to find indices
                    idx_a = feature_names.index(feat_a)
                    idx_b = feature_names.index(feat_b)
                    X_arr = cast("NDArray[Any]", X)
                    x_a = X_arr[:, idx_a]
                    x_b = X_arr[:, idx_b]

                result = compute_conditional_ic(
                    feature_a=x_a,
                    feature_b=x_b,
                    forward_returns=y,
                    n_quantiles=n_quantiles,
                )

                # Extract interaction strength metric
                ic_range = result.get("ic_range", 0.0)
                ic_results.append((feat_a, feat_b, ic_range))

            # Sort by IC range descending
            ic_results.sort(key=lambda x: abs(x[2]) if x[2] is not None else 0.0, reverse=True)

            results["conditional_ic"] = {
                "top_interactions": ic_results,
                "n_pairs_tested": len(ic_results),
            }
        except Exception as e:
            method_failures.append(("conditional_ic", str(e)))

    if "h_statistic" in methods:
        try:
            # Convert feature pairs to indices for h_statistic
            pair_indices = []
            for feat_a, feat_b in feature_pairs:
                idx_a = feature_names.index(feat_a)
                idx_b = feature_names.index(feat_b)
                pair_indices.append((idx_a, idx_b))

            results["h_statistic"] = compute_h_statistic(
                model,
                X,
                feature_pairs=pair_indices,
                feature_names=feature_names,
                n_samples=max_samples,
                grid_resolution=grid_resolution,
            )
        except Exception as e:
            method_failures.append(("h_statistic", str(e)))

    if "shap" in methods:
        try:
            shap_result = compute_shap_interactions(
                model,
                X,
                feature_names=feature_names,
                max_samples=max_samples,
            )

            # Filter to requested pairs if feature_pairs was specified
            if feature_pairs is not None:
                pair_set = set(feature_pairs) | {(b, a) for a, b in feature_pairs}
                filtered_interactions = [
                    (a, b, score)
                    for a, b, score in shap_result["top_interactions"]
                    if (a, b) in pair_set or (b, a) in pair_set
                ]
                shap_result["top_interactions"] = filtered_interactions

            results["shap"] = shap_result
        except ImportError:
            method_failures.append(
                (
                    "shap",
                    "shap library not installed. Install with: pip install ml4t-diagnostic[ml]",
                )
            )
        except Exception as e:
            method_failures.append(("shap", str(e)))

    # Check if at least one method succeeded
    if not results:
        error_msg = "All methods failed:\n" + "\n".join(
            f"  - {method}: {error}" for method, error in method_failures
        )
        raise ValueError(error_msg)

    # 2. Compute consensus ranking
    rankings: dict[str, NDArray[Any]] = {}
    for method_name, result in results.items():
        # Get interaction scores for this method
        method_interactions: list[tuple[str, str, float]]
        if "top_interactions" in result:
            method_interactions = cast(list[tuple[str, str, float]], result["top_interactions"])
        elif "h_statistics" in result:
            method_interactions = cast(list[tuple[str, str, float]], result["h_statistics"])
        else:
            continue

        # Create a mapping from pair to rank
        pair_to_rank: dict[tuple[str, str], int] = {}
        for rank_idx, interaction_tuple in enumerate(method_interactions):
            feat_a_int, feat_b_int = str(interaction_tuple[0]), str(interaction_tuple[1])
            pair_key = (min(feat_a_int, feat_b_int), max(feat_a_int, feat_b_int))
            pair_to_rank[pair_key] = rank_idx

        # Map all requested pairs to ranks (handle missing pairs)
        ranks_array: list[int] = []
        for feat_a, feat_b in feature_pairs:
            pair_key = (min(feat_a, feat_b), max(feat_a, feat_b))
            rank_val = pair_to_rank.get(pair_key, len(method_interactions))
            ranks_array.append(rank_val)

        rankings[method_name] = np.array(ranks_array)

    # Average ranks across methods
    avg_ranks = np.mean(list(rankings.values()), axis=0)

    # Create consensus ranking with scores from each method
    consensus_ranking: list[tuple[str, str, float, dict[str, float]]] = []
    for idx, avg_rank in enumerate(avg_ranks):
        feat_a, feat_b = feature_pairs[idx]
        pair_tuple: tuple[str, str] = (min(feat_a, feat_b), max(feat_a, feat_b))

        # Collect scores from each method
        scores_dict: dict[str, float] = {}
        for method_name, result in results.items():
            method_ints: list[tuple[str, str, float]]
            if "top_interactions" in result:
                method_ints = cast(list[tuple[str, str, float]], result["top_interactions"])
            elif "h_statistics" in result:
                method_ints = cast(list[tuple[str, str, float]], result["h_statistics"])
            else:
                continue

            for int_tuple in method_ints:
                check_pair = (
                    min(str(int_tuple[0]), str(int_tuple[1])),
                    max(str(int_tuple[0]), str(int_tuple[1])),
                )
                if check_pair == pair_tuple:
                    scores_dict[method_name] = float(int_tuple[2])
                    break

        consensus_ranking.append((feat_a, feat_b, float(avg_rank), scores_dict))

    # Sort by average rank
    consensus_ranking.sort(key=lambda x: x[2])

    # 3. Compute method agreement (Spearman correlation between rankings)
    method_agreement = {}
    method_names = list(rankings.keys())
    for i, m1 in enumerate(method_names):
        for m2 in method_names[i + 1 :]:
            corr, _ = spearmanr(rankings[m1], rankings[m2])
            method_agreement[(m1, m2)] = float(corr)

    # 4. Identify consensus top interactions (top 10 in all methods)
    top_n = 10
    top_interactions_by_method: dict[str, set[tuple[str, str]]] = {}
    for method_name, result in results.items():
        method_ints_list: list[tuple[str, str, float]]
        if "top_interactions" in result:
            method_ints_list = cast(list[tuple[str, str, float]], result["top_interactions"])
        elif "h_statistics" in result:
            method_ints_list = cast(list[tuple[str, str, float]], result["h_statistics"])
        else:
            continue

        method_top_pairs: list[tuple[str, str]] = []
        for int_entry in method_ints_list[:top_n]:
            pair_sorted: tuple[str, str] = (
                min(str(int_entry[0]), str(int_entry[1])),
                max(str(int_entry[0]), str(int_entry[1])),
            )
            method_top_pairs.append(pair_sorted)
        top_interactions_by_method[method_name] = set(method_top_pairs)

    if top_interactions_by_method:
        consensus_top_pairs = set.intersection(*top_interactions_by_method.values())
    else:
        consensus_top_pairs = set()

    consensus_top_list = list(consensus_top_pairs)

    # 5. Generate warnings
    warnings = []

    # Warning: Disagreement between specific methods
    if "conditional_ic" in results and "h_statistic" in results:
        ic_interactions: list[tuple[str, str, float]]
        if "top_interactions" in results["conditional_ic"]:
            ic_interactions = cast(
                list[tuple[str, str, float]], results["conditional_ic"]["top_interactions"]
            )
        else:
            ic_interactions = []

        h_interactions: list[tuple[str, str, float]] = cast(
            list[tuple[str, str, float]], results["h_statistic"].get("h_statistics", [])
        )

        ic_top: set[tuple[str, str]] = {
            (min(str(x[0]), str(x[1])), max(str(x[0]), str(x[1]))) for x in ic_interactions[:5]
        }
        h_top: set[tuple[str, str]] = {
            (min(str(x[0]), str(x[1])), max(str(x[0]), str(x[1]))) for x in h_interactions[:5]
        }

        disagreement = ic_top - h_top
        if disagreement:
            pairs_str = ", ".join([f"({a}, {b})" for a, b in disagreement])
            warnings.append(
                f"Pairs {pairs_str} rank high in Conditional IC but not H-statistic - "
                "possible regime-specific interaction (time-varying)"
            )

    # Warning: Low agreement between methods
    if method_agreement:
        min_agreement = min(method_agreement.values())
        if min_agreement < 0.5:
            warnings.append(
                f"Low agreement between methods (min correlation: {min_agreement:.2f}) - "
                "results may be unreliable or methods capture different interaction types"
            )

    # Add method failures to warnings
    if method_failures:
        for method, error in method_failures:
            warnings.append(f"Method '{method}' failed: {error}")

    # 6. Generate interpretation
    top_pairs = [(a, b) for a, b, _, _ in consensus_ranking[:10]]
    interpretation = _generate_interaction_interpretation(
        top_pairs,
        method_agreement,
        warnings,
        len(consensus_top_list),
    )

    return {
        "method_results": results,
        "consensus_ranking": consensus_ranking,
        "method_agreement": method_agreement,
        "top_interactions_consensus": consensus_top_list,
        "warnings": warnings,
        "interpretation": interpretation,
        "methods_run": list(results.keys()),
        "methods_failed": method_failures,
    }
```

            sharpe_ratio

```python
sharpe_ratio(
    returns,
    risk_free_rate=0.0,
    periods_per_year=252,
    confidence_intervals=False,
    alpha=0.05,
    bootstrap_samples=1000,
    random_state=None,
)
```

        Calculate annualized Sharpe ratio.
The Sharpe Ratio measures risk-adjusted returns by dividing excess returns
by return volatility. Higher values indicate better risk-adjusted performance.
Parameters
returns : Union[pl.Series, pd.Series, np.ndarray]
    Time series of periodic returns
risk_free_rate : float, default 0.0
    Annual risk-free rate
periods_per_year : int, default 252
    Number of return periods per year
confidence_intervals : bool, default False
    Whether to compute bootstrap confidence intervals
alpha : float, default 0.05
    Significance level for confidence intervals
bootstrap_samples : int, default 1000
    Number of bootstrap samples for confidence intervals
random_state : Optional[int], default None
    Random seed for reproducible bootstrap samples
Returns
Union[float, dict]
    If confidence_intervals=False: Sharpe ratio value
    If confidence_intervals=True: dict with 'sharpe', 'lower_ci', 'upper_ci'
Examples

returns = np.array([0.01, 0.02, -0.01, 0.03, 0.00])
sharpe = sharpe_ratio(returns, periods_per_year=252)
print(f"Sharpe Ratio: {sharpe:.3f}")
With confidence intervals
result = sharpe_ratio(returns, confidence_intervals=True, random_state=42)
print(f"Sharpe: {result['sharpe']:.3f}")

              Source code in src/ml4t/diagnostic/metrics/risk_adjusted.py
```python
 85
 86
 87
 88
 89
 90
 91
 92
 93
 94
 95
 96
 97
 98
 99
100
101
102
103
104
105
106
107
108
109
110
111
112
113
114
115
116
117
118
119
120
121
122
123
124
125
126
127
128
129
130
131
132
133
134
135
136
137
138
139
140
141
142
143
144
145
```
```python
def sharpe_ratio(
    returns: Union[pl.Series, pd.Series, "NDArray[Any]"],
    risk_free_rate: float = 0.0,
    periods_per_year: int = 252,
    confidence_intervals: bool = False,
    alpha: float = 0.05,
    bootstrap_samples: int = 1000,
    random_state: int | None = None,
) -> float | dict[str, float]:
    """Calculate annualized Sharpe ratio.

    The Sharpe Ratio measures risk-adjusted returns by dividing excess returns
    by return volatility. Higher values indicate better risk-adjusted performance.

    Parameters
    ----------
    returns : Union[pl.Series, pd.Series, np.ndarray]
        Time series of periodic returns
    risk_free_rate : float, default 0.0
        Annual risk-free rate
    periods_per_year : int, default 252
        Number of return periods per year
    confidence_intervals : bool, default False
        Whether to compute bootstrap confidence intervals
    alpha : float, default 0.05
        Significance level for confidence intervals
    bootstrap_samples : int, default 1000
        Number of bootstrap samples for confidence intervals
    random_state : Optional[int], default None
        Random seed for reproducible bootstrap samples

    Returns
    -------
    Union[float, dict]
        If confidence_intervals=False: Sharpe ratio value
        If confidence_intervals=True: dict with 'sharpe', 'lower_ci', 'upper_ci'

    Examples
    --------
    >>> returns = np.array([0.01, 0.02, -0.01, 0.03, 0.00])
    >>> sharpe = sharpe_ratio(returns, periods_per_year=252)
    >>> print(f"Sharpe Ratio: {sharpe:.3f}")

    >>> # With confidence intervals
    >>> result = sharpe_ratio(returns, confidence_intervals=True, random_state=42)
    >>> print(f"Sharpe: {result['sharpe']:.3f}")
    """
    if confidence_intervals:
        return sharpe_ratio_with_ci(
            returns,
            risk_free_rate=risk_free_rate,
            periods_per_year=periods_per_year,
            alpha=alpha,
            bootstrap_samples=bootstrap_samples,
            random_state=random_state,
        )
    return periodic_sharpe_ratio(
        returns,
        periodic_risk_free_rate=_periodic_risk_free_rate(risk_free_rate, periods_per_year),
        annualization_factor=periods_per_year,
    )
```

            sortino_ratio

```python
sortino_ratio(
    returns,
    risk_free_rate=0.0,
    periods_per_year=252,
    target_return=0.0,
)
```

        Calculate annualized Sortino ratio.
The Sortino Ratio is similar to Sharpe ratio but only penalizes downside
volatility, making it more appropriate for asymmetric return distributions.
Parameters
returns : Union[pl.Series, pd.Series, np.ndarray]
    Time series of periodic returns
risk_free_rate : float, default 0.0
    Annual risk-free rate
periods_per_year : int, default 252
    Number of return periods per year
target_return : float, default 0.0
    Periodic target threshold after subtracting the risk-free rate
Returns
float
    Sortino ratio value
Examples

returns = np.array([0.01, 0.02, -0.01, 0.03, -0.02])
sortino = sortino_ratio(returns, periods_per_year=252)
print(f"Sortino Ratio: {sortino:.3f}")
Sortino Ratio: 9.525

              Source code in src/ml4t/diagnostic/metrics/risk_adjusted.py
```python
312
313
314
315
316
317
318
319
320
321
322
323
324
325
326
327
328
329
330
331
332
333
334
335
336
337
338
339
340
341
342
343
344
345
346
347
348
349
350
351
```
```python
def sortino_ratio(
    returns: Union[pl.Series, pd.Series, "NDArray[Any]"],
    risk_free_rate: float = 0.0,
    periods_per_year: int = 252,
    target_return: float = 0.0,
) -> float:
    """Calculate annualized Sortino ratio.

    The Sortino Ratio is similar to Sharpe ratio but only penalizes downside
    volatility, making it more appropriate for asymmetric return distributions.

    Parameters
    ----------
    returns : Union[pl.Series, pd.Series, np.ndarray]
        Time series of periodic returns
    risk_free_rate : float, default 0.0
        Annual risk-free rate
    periods_per_year : int, default 252
        Number of return periods per year
    target_return : float, default 0.0
        Periodic target threshold after subtracting the risk-free rate

    Returns
    -------
    float
        Sortino ratio value

    Examples
    --------
    >>> returns = np.array([0.01, 0.02, -0.01, 0.03, -0.02])
    >>> sortino = sortino_ratio(returns, periods_per_year=252)
    >>> print(f"Sortino Ratio: {sortino:.3f}")
    Sortino Ratio: 9.525
    """
    return periodic_sortino_ratio(
        returns,
        periodic_risk_free_rate=_periodic_risk_free_rate(risk_free_rate, periods_per_year),
        annualization_factor=periods_per_year,
        target_return=target_return,
    )
```

            maximum_drawdown

```python
maximum_drawdown(returns, cumulative=False)
```

        Calculate Maximum Drawdown and related statistics.
Maximum Drawdown measures the largest peak-to-trough decline in cumulative
returns. It represents the worst-case loss an investor would experience.
Parameters
returns : Union[pl.Series, pd.Series, np.ndarray]
    Time series of returns (or cumulative returns if cumulative=True)
cumulative : bool, default False
    Whether input is already cumulative returns
Returns
dict
    Dictionary with 'max_drawdown', 'max_drawdown_duration', 'peak_date', 'trough_date'
Examples

returns = np.array([0.10, -0.05, 0.08, -0.12, 0.03])
dd = maximum_drawdown(returns)
print(f"Max Drawdown: {dd['max_drawdown']:.3f}")
Max Drawdown: -0.120

              Source code in src/ml4t/diagnostic/metrics/risk_adjusted.py
```python
241
242
243
244
245
246
247
248
249
250
251
252
253
254
255
256
257
258
259
260
261
262
263
264
265
266
267
268
269
270
271
272
273
274
275
276
277
278
279
280
281
282
283
284
285
286
287
288
289
290
291
292
293
294
295
296
297
298
299
300
301
302
303
304
305
306
307
308
309
```
```python
def maximum_drawdown(
    returns: Union[pl.Series, pd.Series, "NDArray[Any]"],
    cumulative: bool = False,
) -> dict[str, float]:
    """Calculate Maximum Drawdown and related statistics.

    Maximum Drawdown measures the largest peak-to-trough decline in cumulative
    returns. It represents the worst-case loss an investor would experience.

    Parameters
    ----------
    returns : Union[pl.Series, pd.Series, np.ndarray]
        Time series of returns (or cumulative returns if cumulative=True)
    cumulative : bool, default False
        Whether input is already cumulative returns

    Returns
    -------
    dict
        Dictionary with 'max_drawdown', 'max_drawdown_duration', 'peak_date', 'trough_date'

    Examples
    --------
    >>> returns = np.array([0.10, -0.05, 0.08, -0.12, 0.03])
    >>> dd = maximum_drawdown(returns)
    >>> print(f"Max Drawdown: {dd['max_drawdown']:.3f}")
    Max Drawdown: -0.120
    """
    # Import here to avoid circular dependency
    from ml4t.diagnostic.core.numba_utils import calculate_drawdown_numba

    # Convert to numpy array
    ret_array = DataFrameAdapter.to_numpy(returns).flatten()

    # Remove NaN values
    ret_clean = ret_array[~np.isnan(ret_array)]

    if len(ret_clean) == 0:
        return {
            "max_drawdown": np.nan,
            "max_drawdown_duration": np.nan,
            "peak_date": np.nan,
            "trough_date": np.nan,
        }

    # Calculate cumulative returns if needed
    if cumulative:
        cum_returns = ret_clean
    else:
        cum_returns = np.cumprod(1 + ret_clean) - 1  # Compound returns

    # Use Numba-optimized function
    max_drawdown_val, dd_duration, peak_idx, trough_idx = calculate_drawdown_numba(cum_returns)

    # Handle case where no drawdown was found
    if max_drawdown_val == 0:
        return {
            "max_drawdown": 0.0,
            "max_drawdown_duration": 0,
            "peak_date": 0,
            "trough_date": 0,
        }

    return {
        "max_drawdown": float(max_drawdown_val),
        "max_drawdown_duration": int(dd_duration),
        "peak_date": int(peak_idx),
        "trough_date": int(trough_idx),
    }
```

            hit_rate

```python
hit_rate(predictions, returns)
```

        Calculate hit rate (percentage of correct directional predictions).
Hit rate measures what percentage of predictions correctly identify the
direction of subsequent returns (positive/negative).
Parameters
predictions : Union[pl.Series, pd.Series, np.ndarray]
    Model predictions or scores
returns : Union[pl.Series, pd.Series, np.ndarray]
    Forward returns corresponding to predictions
Returns
float
    Hit rate as a percentage (0-100)
Examples

predictions = np.array([0.1, -0.2, 0.3, -0.1])
returns = np.array([0.02, -0.01, 0.05, 0.01])  # Note: last one wrong direction
hr = hit_rate(predictions, returns)
print(f"Hit Rate: {hr:.1f}%")
Hit Rate: 75.0%

              Source code in src/ml4t/diagnostic/metrics/basic.py
```python
19
20
21
22
23
24
25
26
27
28
29
30
31
32
33
34
35
36
37
38
39
40
41
42
43
44
45
46
47
48
49
50
51
52
53
54
55
56
57
58
59
60
61
62
63
64
65
66
67
68
69
70
71
72
73
74
75
76
77
```
```python
def hit_rate(
    predictions: Union[pl.Series, pd.Series, "NDArray"],
    returns: Union[pl.Series, pd.Series, "NDArray"],
) -> float:
    """Calculate hit rate (percentage of correct directional predictions).

    Hit rate measures what percentage of predictions correctly identify the
    direction of subsequent returns (positive/negative).

    Parameters
    ----------
    predictions : Union[pl.Series, pd.Series, np.ndarray]
        Model predictions or scores
    returns : Union[pl.Series, pd.Series, np.ndarray]
        Forward returns corresponding to predictions

    Returns
    -------
    float
        Hit rate as a percentage (0-100)

    Examples
    --------
    >>> predictions = np.array([0.1, -0.2, 0.3, -0.1])
    >>> returns = np.array([0.02, -0.01, 0.05, 0.01])  # Note: last one wrong direction
    >>> hr = hit_rate(predictions, returns)
    >>> print(f"Hit Rate: {hr:.1f}%")
    Hit Rate: 75.0%
    """
    # Convert inputs to numpy
    pred_array = DataFrameAdapter.to_numpy(predictions).flatten()
    ret_array = DataFrameAdapter.to_numpy(returns).flatten()

    # Validate inputs
    if len(pred_array) != len(ret_array):
        raise ValueError("Predictions and returns must have the same length")

    # Remove NaN pairs
    valid_mask = ~(np.isnan(pred_array) | np.isnan(ret_array))
    pred_clean = pred_array[valid_mask]
    ret_clean = ret_array[valid_mask]

    if len(pred_clean) == 0:
        return np.nan

    # Calculate directional accuracy
    pred_direction = np.sign(pred_clean)
    ret_direction = np.sign(ret_clean)

    # Count correct predictions (same sign)
    correct_predictions = pred_direction == ret_direction

    # Handle zero returns/predictions by considering them neutral (correct)
    zero_mask = (pred_clean == 0) | (ret_clean == 0)
    correct_predictions[zero_mask] = True  # Conservative approach

    hit_rate_value = np.mean(correct_predictions) * 100

    return float(hit_rate_value)
```

            compute_forward_returns

```python
compute_forward_returns(
    prices,
    periods=1,
    price_col="close",
    group_col=None,
    date_col="date",
    output_col_template="fwd_ret_{period}",
    nan_to_null=False,
)
```

        Compute forward returns for given periods.
Row shifts are within each asset after sorting, not independently validated
trading days or bars. Returns use Float64; integer differences are taken
before floating conversion so one-tick changes are not rounded to zero.
Parameters
prices : Union[pl.DataFrame, pd.DataFrame]
    Price data with at least price_col and optionally group_col
periods : Union[int, list[int]], default 1
    Forward observation counts within each asset (e.g., [1, 5, 21]).
price_col : str, default "close"
    Column name containing prices
group_col : str | None, default None
    Column for grouping (e.g., 'symbol' for multi-asset)
date_col : str | None, default "date"
    Optional date/timestamp column used to sort before computing
    forward returns. Present dated keys must be unique within each group.
    Set to None to use input row order without timestamp-key uniqueness.
output_col_template : str, default "fwd_ret_{period}"
    Template for generated forward return column names.
    Use {period} placeholder for the horizon integer.
nan_to_null : bool, default False
    Convert NaN forward return values to null/None in Polars output.
Returns
Union[pl.DataFrame, pd.DataFrame]
    DataFrame with forward return columns: fwd_ret_1, fwd_ret_5, etc.
Examples

prices = pl.DataFrame({
...     "date": ["2024-01-01", "2024-01-02", "2024-01-03"],
...     "close": [100.0, 102.0, 101.0]
... })
fwd_returns = compute_forward_returns(prices, periods=[1, 2])
print(fwd_returns.columns)
['date', 'close', 'fwd_ret_1', 'fwd_ret_2']

              Source code in src/ml4t/diagnostic/metrics/basic.py
```python
 96
 97
 98
 99
100
101
102
103
104
105
106
107
108
109
110
111
112
113
114
115
116
117
118
119
120
121
122
123
124
125
126
127
128
129
130
131
132
133
134
135
136
137
138
139
140
141
142
143
144
145
146
147
148
149
150
151
152
153
154
155
156
157
158
159
160
161
162
163
164
165
166
167
168
169
170
171
172
173
174
175
176
177
178
179
180
181
182
183
184
185
186
187
188
189
190
191
192
193
194
195
196
197
198
199
200
201
202
203
204
205
206
207
```
```python
def compute_forward_returns(
    prices: pl.DataFrame | pd.DataFrame,
    periods: int | list[int] = 1,
    price_col: str = "close",
    group_col: str | None = None,
    date_col: str | None = "date",
    output_col_template: str = "fwd_ret_{period}",
    nan_to_null: bool = False,
) -> pl.DataFrame | pd.DataFrame:
    """Compute forward returns for given periods.

    Row shifts are within each asset after sorting, not independently validated
    trading days or bars. Returns use Float64; integer differences are taken
    before floating conversion so one-tick changes are not rounded to zero.

    Parameters
    ----------
    prices : Union[pl.DataFrame, pd.DataFrame]
        Price data with at least price_col and optionally group_col
    periods : Union[int, list[int]], default 1
        Forward observation counts within each asset (e.g., [1, 5, 21]).
    price_col : str, default "close"
        Column name containing prices
    group_col : str | None, default None
        Column for grouping (e.g., 'symbol' for multi-asset)
    date_col : str | None, default "date"
        Optional date/timestamp column used to sort before computing
        forward returns. Present dated keys must be unique within each group.
        Set to None to use input row order without timestamp-key uniqueness.
    output_col_template : str, default "fwd_ret_{period}"
        Template for generated forward return column names.
        Use ``{period}`` placeholder for the horizon integer.
    nan_to_null : bool, default False
        Convert NaN forward return values to null/None in Polars output.

    Returns
    -------
    Union[pl.DataFrame, pd.DataFrame]
        DataFrame with forward return columns: fwd_ret_1, fwd_ret_5, etc.

    Examples
    --------
    >>> prices = pl.DataFrame({
    ...     "date": ["2024-01-01", "2024-01-02", "2024-01-03"],
    ...     "close": [100.0, 102.0, 101.0]
    ... })
    >>> fwd_returns = compute_forward_returns(prices, periods=[1, 2])
    >>> print(fwd_returns.columns)
    ['date', 'close', 'fwd_ret_1', 'fwd_ret_2']
    """
    output_as_pandas = isinstance(prices, pd.DataFrame)

    # Ensure periods is a list
    if isinstance(periods, int):
        periods = [periods]

    df = (
        prices.clone()
        if isinstance(prices, pl.DataFrame)
        else pl.from_pandas(cast(pd.DataFrame, prices))
    )

    keys = [group_col] if group_col is not None else []
    dated = date_col is not None and date_col in df.columns
    if dated:
        keys.insert(0, date_col)
    _validate_observation_keys(df, keys, "price", unique=dated)

    if date_col is not None and date_col in df.columns:
        if group_col is not None and group_col in df.columns:
            df = df.sort([group_col, date_col])
        else:
            df = df.sort(date_col)

    if group_col is not None:
        # Group-wise forward returns
        return_cols = []
        for period in periods:
            col_name = output_col_template.format(period=period)
            return_cols.append(col_name)
            df = df.with_columns(
                _relative_price_return(
                    pl.col(price_col).shift(-period).over(group_col),
                    pl.col(price_col),
                    integer_prices=df.schema[price_col].is_integer(),
                ).alias(col_name)
            )
    else:
        # Simple forward returns
        return_cols = []
        for period in periods:
            col_name = output_col_template.format(period=period)
            return_cols.append(col_name)
            df = df.with_columns(
                _relative_price_return(
                    pl.col(price_col).shift(-period),
                    pl.col(price_col),
                    integer_prices=df.schema[price_col].is_integer(),
                ).alias(col_name)
            )

    if nan_to_null:
        df = df.with_columns(
            [
                pl.when(pl.col(c).is_nan()).then(None).otherwise(pl.col(c)).alias(c)
                for c in return_cols
            ]
        )

    if output_as_pandas:
        return df.to_pandas()
    return df
```

            brier_score

```python
brier_score(forecasts, outcomes, *, weights=None)
```

        Mean squared error of probability forecasts against binary outcomes.
Parameters
forecasts
    Probabilities in [0, 1].
outcomes
    Realized outcomes, 0 or 1.
weights
    Optional non-negative observation weights.
Returns
float
    Weighted mean of (forecast - outcome) ** 2; 0 is perfect, 0.25 is
    the score of a constant 0.5 forecast.

              Source code in src/ml4t/diagnostic/metrics/calibration.py
```python
281
282
283
284
285
286
287
288
289
290
291
292
293
294
295
296
297
298
299
300
301
302
303
304
305
```
```python
def brier_score(
    forecasts: ArrayLike,
    outcomes: ArrayLike,
    *,
    weights: ArrayLike | None = None,
) -> float:
    """Mean squared error of probability forecasts against binary outcomes.

    Parameters
    ----------
    forecasts
        Probabilities in ``[0, 1]``.
    outcomes
        Realized outcomes, 0 or 1.
    weights
        Optional non-negative observation weights.

    Returns
    -------
    float
        Weighted mean of ``(forecast - outcome) ** 2``; 0 is perfect, 0.25 is
        the score of a constant 0.5 forecast.
    """
    f, y, w = _prepare(forecasts, outcomes, weights)
    return float(np.average((f - y) ** 2, weights=w))
```

            brier_decomposition

```python
brier_decomposition(
    forecasts, outcomes, *, bins=None, weights=None
)
```

        Decompose the Brier score into reliability, resolution and uncertainty.
With bins=None every distinct forecast value is its own bin, which
gives Murphy's (1973) exact decomposition with zero within-bin terms. That
is the natural choice for prices quoted on a tick grid (prediction markets
quote in cents, so there are at most 101 values). For continuous model
probabilities pass bin edges; the two within-bin terms then absorb the
forecast variation inside each bin, keeping the identity exact
(Stephenson, Coelho and Jolliffe, 2008).
Parameters
forecasts
    Probabilities in [0, 1].
outcomes
    Realized outcomes, 0 or 1.
bins
    Strictly increasing bin edges from 0 to 1, or None for one bin per
    distinct forecast value.
weights
    Optional non-negative observation weights.
Returns
BrierDecomposition
    Components satisfying brier = reliability - resolution +
    uncertainty + within_bin_variance - within_bin_covariance.

              Source code in src/ml4t/diagnostic/metrics/calibration.py
```python
347
348
349
350
351
352
353
354
355
356
357
358
359
360
361
362
363
364
365
366
367
368
369
370
371
372
373
374
375
376
377
378
379
380
381
382
383
384
385
386
387
388
389
390
391
392
393
394
395
396
397
398
399
400
401
402
403
404
405
406
407
408
409
410
411
```
```python
def brier_decomposition(
    forecasts: ArrayLike,
    outcomes: ArrayLike,
    *,
    bins: Sequence[float] | None = None,
    weights: ArrayLike | None = None,
) -> BrierDecomposition:
    """Decompose the Brier score into reliability, resolution and uncertainty.

    With ``bins=None`` every distinct forecast value is its own bin, which
    gives Murphy's (1973) exact decomposition with zero within-bin terms. That
    is the natural choice for prices quoted on a tick grid (prediction markets
    quote in cents, so there are at most 101 values). For continuous model
    probabilities pass bin edges; the two within-bin terms then absorb the
    forecast variation inside each bin, keeping the identity exact
    (Stephenson, Coelho and Jolliffe, 2008).

    Parameters
    ----------
    forecasts
        Probabilities in ``[0, 1]``.
    outcomes
        Realized outcomes, 0 or 1.
    bins
        Strictly increasing bin edges from 0 to 1, or ``None`` for one bin per
        distinct forecast value.
    weights
        Optional non-negative observation weights.

    Returns
    -------
    BrierDecomposition
        Components satisfying ``brier = reliability - resolution +
        uncertainty + within_bin_variance - within_bin_covariance``.
    """
    f, y, w = _prepare(forecasts, outcomes, weights)
    if bins is None:
        _, idx = np.unique(f, return_inverse=True)
        idx = idx.astype(np.int64)
    else:
        idx = _bin_index(f, _validate_edges(bins))

    k = int(idx.max()) + 1
    total = w.sum()
    w_k = np.bincount(idx, weights=w, minlength=k)
    nonempty = w_k > 0
    f_bar = np.zeros(k)
    o_bar = np.zeros(k)
    f_bar[nonempty] = np.bincount(idx, weights=w * f, minlength=k)[nonempty] / w_k[nonempty]
    o_bar[nonempty] = np.bincount(idx, weights=w * y, minlength=k)[nonempty] / w_k[nonempty]
    base_rate = float((w * y).sum() / total)

    df = f - f_bar[idx]
    dy = y - o_bar[idx]
    return BrierDecomposition(
        brier=float((w * (f - y) ** 2).sum() / total),
        reliability=float((w_k * (f_bar - o_bar) ** 2).sum() / total),
        resolution=float((w_k * (o_bar - base_rate) ** 2).sum() / total),
        uncertainty=base_rate * (1.0 - base_rate),
        within_bin_variance=float((w * df**2).sum() / total),
        within_bin_covariance=float(2.0 * (w * df * dy).sum() / total),
        base_rate=base_rate,
        n_bins=int(nonempty.sum()),
        n=len(f),
    )
```

            log_loss

```python
log_loss(forecasts, outcomes, *, weights=None, eps=1e-15)
```

        Mean negative log-likelihood of binary outcomes under the forecasts.
Forecasts are clipped to [eps, 1 - eps] first. Without clipping, a
single market priced at 0 or 1 that resolves the other way makes the loss
infinite. With the default eps such an observation contributes about
34.5, so report how many forecasts were clipped when prices of exactly 0
or 1 occur in the data.
Parameters
forecasts
    Probabilities in [0, 1].
outcomes
    Realized outcomes, 0 or 1.
weights
    Optional non-negative observation weights.
eps
    Clipping bound, in (0, 0.5).
Returns
float
    Weighted mean of -(y log p + (1 - y) log(1 - p)) in nats.

              Source code in src/ml4t/diagnostic/metrics/calibration.py
```python
308
309
310
311
312
313
314
315
316
317
318
319
320
321
322
323
324
325
326
327
328
329
330
331
332
333
334
335
336
337
338
339
340
341
342
343
344
```
```python
def log_loss(
    forecasts: ArrayLike,
    outcomes: ArrayLike,
    *,
    weights: ArrayLike | None = None,
    eps: float = 1e-15,
) -> float:
    """Mean negative log-likelihood of binary outcomes under the forecasts.

    Forecasts are clipped to ``[eps, 1 - eps]`` first. Without clipping, a
    single market priced at 0 or 1 that resolves the other way makes the loss
    infinite. With the default ``eps`` such an observation contributes about
    34.5, so report how many forecasts were clipped when prices of exactly 0
    or 1 occur in the data.

    Parameters
    ----------
    forecasts
        Probabilities in ``[0, 1]``.
    outcomes
        Realized outcomes, 0 or 1.
    weights
        Optional non-negative observation weights.
    eps
        Clipping bound, in ``(0, 0.5)``.

    Returns
    -------
    float
        Weighted mean of ``-(y log p + (1 - y) log(1 - p))`` in nats.
    """
    if not 0.0 < eps < 0.5:
        raise ValueError("eps must be in (0, 0.5)")
    f, y, w = _prepare(forecasts, outcomes, weights)
    p = np.clip(f, eps, 1.0 - eps)
    losses = -(y * np.log(p) + (1.0 - y) * np.log1p(-p))
    return float(np.average(losses, weights=w))
```

            reliability_table

```python
reliability_table(
    forecasts,
    outcomes,
    *,
    bins=PREDICTION_MARKET_BIN_EDGES,
    clusters=None,
    weights=None,
    confidence=0.95,
    n_bootstrap=1000,
    seed=0,
)
```

        Observed outcome frequency against mean forecast, per probability bin.
Bins are half-open [lower, upper); the last bin also holds forecasts
equal to 1. Every bin appears in the output, and statistics of an empty bin
are null.
The interval for the observed frequency depends on the inputs:

no clusters, no weights: Wilson score interval (ci_method="wilson");
weights, no clusters: Wilson interval on the Kish effective sample size
  (sum w)^2 / sum w^2 ("wilson_effective_n");
clusters: percentile interval from a cluster bootstrap that resamples
  whole clusters with replacement across all bins ("cluster_bootstrap").
  Use this when outcomes are correlated within a group, for example
  several markets on one event. A Wilson interval treats them as
  independent and is too narrow. Bootstrap replicates in which a bin is
  empty are left out of that bin's interval.

Parameters
forecasts
    Probabilities in [0, 1].
outcomes
    Realized outcomes, 0 or 1.
bins
    Strictly increasing bin edges from 0 to 1. The default,
    PREDICTION_MARKET_BIN_EDGES, is finer near 0 and 1.
clusters
    Optional cluster label per observation (any hashable dtype).
weights
    Optional non-negative observation weights.
confidence
    Confidence level of the interval.
n_bootstrap
    Number of cluster-bootstrap replicates; ignored without clusters.
seed
    Seed or Generator for the cluster bootstrap. The default makes repeated
    calls on the same data return the same interval; None draws a fresh
    stream.
Returns
pl.DataFrame
    One row per bin with columns bin_lower, bin_upper, n,
    n_clusters, weight, mean_forecast, observed_frequency,
    difference (observed minus forecast; negative means the bin is
    overpriced), ci_lower, ci_upper and ci_method.

              Source code in src/ml4t/diagnostic/metrics/calibration.py
```python
452
453
454
455
456
457
458
459
460
461
462
463
464
465
466
467
468
469
470
471
472
473
474
475
476
477
478
479
480
481
482
483
484
485
486
487
488
489
490
491
492
493
494
495
496
497
498
499
500
501
502
503
504
505
506
507
508
509
510
511
512
513
514
515
516
517
518
519
520
521
522
523
524
525
526
527
528
529
530
531
532
533
534
535
536
537
538
539
540
541
542
543
544
545
546
547
548
549
550
551
552
553
554
555
556
557
558
559
560
561
562
563
564
565
566
567
568
569
570
571
572
573
574
575
576
577
578
579
580
581
582
583
584
585
586
587
588
589
590
591
592
593
```
```python
def reliability_table(
    forecasts: ArrayLike,
    outcomes: ArrayLike,
    *,
    bins: Sequence[float] = PREDICTION_MARKET_BIN_EDGES,
    clusters: ArrayLike | None = None,
    weights: ArrayLike | None = None,
    confidence: float = 0.95,
    n_bootstrap: int = 1000,
    seed: int | np.random.Generator | None = 0,
) -> pl.DataFrame:
    """Observed outcome frequency against mean forecast, per probability bin.

    Bins are half-open ``[lower, upper)``; the last bin also holds forecasts
    equal to 1. Every bin appears in the output, and statistics of an empty bin
    are null.

    The interval for the observed frequency depends on the inputs:

    - no clusters, no weights: Wilson score interval (``ci_method="wilson"``);
    - weights, no clusters: Wilson interval on the Kish effective sample size
      ``(sum w)^2 / sum w^2`` (``"wilson_effective_n"``);
    - clusters: percentile interval from a cluster bootstrap that resamples
      whole clusters with replacement across all bins (``"cluster_bootstrap"``).
      Use this when outcomes are correlated within a group, for example
      several markets on one event. A Wilson interval treats them as
      independent and is too narrow. Bootstrap replicates in which a bin is
      empty are left out of that bin's interval.

    Parameters
    ----------
    forecasts
        Probabilities in ``[0, 1]``.
    outcomes
        Realized outcomes, 0 or 1.
    bins
        Strictly increasing bin edges from 0 to 1. The default,
        ``PREDICTION_MARKET_BIN_EDGES``, is finer near 0 and 1.
    clusters
        Optional cluster label per observation (any hashable dtype).
    weights
        Optional non-negative observation weights.
    confidence
        Confidence level of the interval.
    n_bootstrap
        Number of cluster-bootstrap replicates; ignored without clusters.
    seed
        Seed or Generator for the cluster bootstrap. The default makes repeated
        calls on the same data return the same interval; ``None`` draws a fresh
        stream.

    Returns
    -------
    pl.DataFrame
        One row per bin with columns ``bin_lower``, ``bin_upper``, ``n``,
        ``n_clusters``, ``weight``, ``mean_forecast``, ``observed_frequency``,
        ``difference`` (observed minus forecast; negative means the bin is
        overpriced), ``ci_lower``, ``ci_upper`` and ``ci_method``.
    """
    f, y, w = _prepare(forecasts, outcomes, weights)
    edges = _validate_edges(bins)
    z = _z(confidence)
    idx = _bin_index(f, edges)
    k = len(edges) - 1

    n_k = np.bincount(idx, minlength=k)
    w_k = np.bincount(idx, weights=w, minlength=k)
    wy_k = np.bincount(idx, weights=w * y, minlength=k)
    wf_k = np.bincount(idx, weights=w * f, minlength=k)
    nonempty = w_k > 0
    with np.errstate(invalid="ignore", divide="ignore"):
        mean_f = np.where(nonempty, wf_k / w_k, np.nan)
        obs = np.where(nonempty, wy_k / w_k, np.nan)

    if clusters is None:
        nclu_k = n_k.copy()
        if weights is None:
            n_eff = n_k.astype(np.float64)
            method = "wilson"
        else:
            w2_k = np.bincount(idx, weights=w**2, minlength=k)
            with np.errstate(invalid="ignore", divide="ignore"):
                n_eff = np.where(w2_k > 0, w_k**2 / w2_k, 0.0)
            method = "wilson_effective_n"
        lo, hi = _wilson(obs, n_eff, z)
    else:
        if isinstance(n_bootstrap, bool) or not isinstance(n_bootstrap, int) or n_bootstrap < 2:
            raise ValueError("n_bootstrap must be an integer of at least 2")
        codes, g = _cluster_codes(clusters, len(f))
        nclu_k = np.bincount(np.unique(codes * k + idx) % k, minlength=k)
        rng = seed if isinstance(seed, np.random.Generator) else np.random.default_rng(seed)
        # Per-cluster, per-bin sums; a replicate's bin sums are counts @ sums.
        s_w = sparse.csr_matrix((w, (codes, idx)), shape=(g, k))
        s_wy = sparse.csr_matrix((w * y, (codes, idx)), shape=(g, k))
        replicates = []
        for counts in _cluster_bootstrap_counts(g, n_bootstrap, rng):
            bw = np.asarray((s_w.T @ counts.T).T)
            bwy = np.asarray((s_wy.T @ counts.T).T)
            with np.errstate(invalid="ignore", divide="ignore"):
                replicates.append(np.where(bw > 0, bwy / bw, np.nan))
        boot = np.vstack(replicates)
        alpha = 1.0 - confidence
        lo = np.full(k, np.nan)
        hi = np.full(k, np.nan)
        for j in np.flatnonzero(nonempty):
            col = boot[:, j]
            col = col[~np.isnan(col)]
            if col.size:
                lo[j], hi[j] = np.quantile(col, [alpha / 2.0, 1.0 - alpha / 2.0])
        method = "cluster_bootstrap"

    def _nullable(values: NDArray[np.float64]) -> list[float | None]:
        return [float(v) if m else None for v, m in zip(values, nonempty, strict=True)]

    return pl.DataFrame(
        {
            "bin_lower": edges[:-1],
            "bin_upper": edges[1:],
            "n": n_k.astype(np.int64),
            "n_clusters": nclu_k.astype(np.int64),
            "weight": w_k,
            "mean_forecast": _nullable(mean_f),
            "observed_frequency": _nullable(obs),
            "difference": _nullable(obs - mean_f),
            "ci_lower": _nullable(lo),
            "ci_upper": _nullable(hi),
            "ci_method": [method] * k,
        },
        schema={
            "bin_lower": pl.Float64,
            "bin_upper": pl.Float64,
            "n": pl.Int64,
            "n_clusters": pl.Int64,
            "weight": pl.Float64,
            "mean_forecast": pl.Float64,
            "observed_frequency": pl.Float64,
            "difference": pl.Float64,
            "ci_lower": pl.Float64,
            "ci_upper": pl.Float64,
            "ci_method": pl.String,
        },
    )
```

            expected_calibration_error

```python
expected_calibration_error(
    forecasts,
    outcomes,
    *,
    bins=PREDICTION_MARKET_BIN_EDGES,
    weights=None,
)
```

        Weight-averaged absolute gap between observed frequency and mean forecast.
ECE = sum_k (W_k / W) * |observed_k - forecast_k| over non-empty bins,
using the same bins as reliability_table. The value depends on the bin
edges, so report them with it. Sampling noise inflates ECE in thin bins:
a perfectly calibrated forecast has positive expected ECE.
Parameters
forecasts
    Probabilities in [0, 1].
outcomes
    Realized outcomes, 0 or 1.
bins
    Strictly increasing bin edges from 0 to 1.
weights
    Optional non-negative observation weights.
Returns
float
    Expected calibration error in probability units.

              Source code in src/ml4t/diagnostic/metrics/calibration.py
```python
614
615
616
617
618
619
620
621
622
623
624
625
626
627
628
629
630
631
632
633
634
635
636
637
638
639
640
641
642
643
644
645
```
```python
def expected_calibration_error(
    forecasts: ArrayLike,
    outcomes: ArrayLike,
    *,
    bins: Sequence[float] = PREDICTION_MARKET_BIN_EDGES,
    weights: ArrayLike | None = None,
) -> float:
    """Weight-averaged absolute gap between observed frequency and mean forecast.

    ``ECE = sum_k (W_k / W) * |observed_k - forecast_k|`` over non-empty bins,
    using the same bins as ``reliability_table``. The value depends on the bin
    edges, so report them with it. Sampling noise inflates ECE in thin bins:
    a perfectly calibrated forecast has positive expected ECE.

    Parameters
    ----------
    forecasts
        Probabilities in ``[0, 1]``.
    outcomes
        Realized outcomes, 0 or 1.
    bins
        Strictly increasing bin edges from 0 to 1.
    weights
        Optional non-negative observation weights.

    Returns
    -------
    float
        Expected calibration error in probability units.
    """
    gaps, shares = _bin_gaps(forecasts, outcomes, bins, weights)
    return float((gaps * shares).sum())
```

            max_calibration_error

```python
max_calibration_error(
    forecasts,
    outcomes,
    *,
    bins=PREDICTION_MARKET_BIN_EDGES,
    weights=None,
)
```

        Largest absolute gap between observed frequency and mean forecast.
Taken over non-empty bins. A bin with a handful of observations can
dominate this number; check n and the interval in
reliability_table for the bin that attains it.
Parameters
forecasts
    Probabilities in [0, 1].
outcomes
    Realized outcomes, 0 or 1.
bins
    Strictly increasing bin edges from 0 to 1.
weights
    Optional non-negative observation weights.
Returns
float
    Maximum calibration error in probability units.

              Source code in src/ml4t/diagnostic/metrics/calibration.py
```python
648
649
650
651
652
653
654
655
656
657
658
659
660
661
662
663
664
665
666
667
668
669
670
671
672
673
674
675
676
677
678
```
```python
def max_calibration_error(
    forecasts: ArrayLike,
    outcomes: ArrayLike,
    *,
    bins: Sequence[float] = PREDICTION_MARKET_BIN_EDGES,
    weights: ArrayLike | None = None,
) -> float:
    """Largest absolute gap between observed frequency and mean forecast.

    Taken over non-empty bins. A bin with a handful of observations can
    dominate this number; check ``n`` and the interval in
    ``reliability_table`` for the bin that attains it.

    Parameters
    ----------
    forecasts
        Probabilities in ``[0, 1]``.
    outcomes
        Realized outcomes, 0 or 1.
    bins
        Strictly increasing bin edges from 0 to 1.
    weights
        Optional non-negative observation weights.

    Returns
    -------
    float
        Maximum calibration error in probability units.
    """
    gaps, _ = _bin_gaps(forecasts, outcomes, bins, weights)
    return float(gaps.max())
```

            calibration_slope

```python
calibration_slope(
    forecasts,
    outcomes,
    *,
    spec="linear",
    clusters=None,
    weights=None,
    confidence=0.95,
    eps=0.001,
)
```

        Regress outcomes on forecasts to measure the favorite-longshot bias.
spec="linear" fits outcome = a + b * forecast by (weighted) least
squares, a Mincer-Zarnowitz regression on probabilities. spec="logit"
fits the logistic regression logit P(outcome) = a + b * logit(forecast),
Cox's (1958) calibration slope, which respects the [0, 1] range and
weights the tails more than the linear form does.
Interpretation, for either specification:

b = 1 and a = 0: calibrated.
b > 1: favorite-longshot bias. Low-priced outcomes (longshots) win
  less often than their price implies and high-priced outcomes
  (favorites) more often, so longshots are overpriced and favorites
  underpriced.
b < 1: reverse bias; forecasts are too extreme (overconfident).

Standard errors are cluster-robust (CR1) when clusters is given and
HC1 otherwise. Pass clusters whenever outcomes are correlated within a
group, such as markets that resolve on one event; ignoring that
correlation understates the standard errors.
Parameters
forecasts
    Probabilities in [0, 1].
outcomes
    Realized outcomes, 0 or 1.
spec
    "linear" or "logit".
clusters
    Optional cluster label per observation.
weights
    Optional non-negative observation weights.
confidence
    Confidence level of the Wald intervals.
eps
    For spec="logit", forecasts are clipped to [eps, 1 - eps]
    before the logit transform. A price of 0 or 1 has an infinite logit,
    and very small eps gives such observations extreme leverage.
    Ignored for spec="linear".
Returns
CalibrationSlope
    Coefficients, standard errors, intervals and the p-value for
    slope = 1.

              Source code in src/ml4t/diagnostic/metrics/calibration.py
```python
686
687
688
689
690
691
692
693
694
695
696
697
698
699
700
701
702
703
704
705
706
707
708
709
710
711
712
713
714
715
716
717
718
719
720
721
722
723
724
725
726
727
728
729
730
731
732
733
734
735
736
737
738
739
740
741
742
743
744
745
746
747
748
749
750
751
752
753
754
755
756
757
758
759
760
761
762
763
764
765
766
767
768
769
770
771
772
773
774
775
776
777
778
779
780
781
782
783
784
785
786
787
788
789
790
791
792
793
794
795
796
797
798
799
800
801
802
803
804
805
806
807
```
```python
def calibration_slope(
    forecasts: ArrayLike,
    outcomes: ArrayLike,
    *,
    spec: Literal["linear", "logit"] = "linear",
    clusters: ArrayLike | None = None,
    weights: ArrayLike | None = None,
    confidence: float = 0.95,
    eps: float = 1e-3,
) -> CalibrationSlope:
    """Regress outcomes on forecasts to measure the favorite-longshot bias.

    ``spec="linear"`` fits ``outcome = a + b * forecast`` by (weighted) least
    squares, a Mincer-Zarnowitz regression on probabilities. ``spec="logit"``
    fits the logistic regression ``logit P(outcome) = a + b * logit(forecast)``,
    Cox's (1958) calibration slope, which respects the ``[0, 1]`` range and
    weights the tails more than the linear form does.

    Interpretation, for either specification:

    - ``b = 1`` and ``a = 0``: calibrated.
    - ``b > 1``: favorite-longshot bias. Low-priced outcomes (longshots) win
      less often than their price implies and high-priced outcomes
      (favorites) more often, so longshots are overpriced and favorites
      underpriced.
    - ``b < 1``: reverse bias; forecasts are too extreme (overconfident).

    Standard errors are cluster-robust (CR1) when ``clusters`` is given and
    HC1 otherwise. Pass clusters whenever outcomes are correlated within a
    group, such as markets that resolve on one event; ignoring that
    correlation understates the standard errors.

    Parameters
    ----------
    forecasts
        Probabilities in ``[0, 1]``.
    outcomes
        Realized outcomes, 0 or 1.
    spec
        ``"linear"`` or ``"logit"``.
    clusters
        Optional cluster label per observation.
    weights
        Optional non-negative observation weights.
    confidence
        Confidence level of the Wald intervals.
    eps
        For ``spec="logit"``, forecasts are clipped to ``[eps, 1 - eps]``
        before the logit transform. A price of 0 or 1 has an infinite logit,
        and very small ``eps`` gives such observations extreme leverage.
        Ignored for ``spec="linear"``.

    Returns
    -------
    CalibrationSlope
        Coefficients, standard errors, intervals and the p-value for
        ``slope = 1``.
    """
    if spec not in ("linear", "logit"):
        raise ValueError("spec must be 'linear' or 'logit'")
    if not 0.0 < eps < 0.5:
        raise ValueError("eps must be in (0, 0.5)")
    _z(confidence)
    f, y, w = _prepare(forecasts, outcomes, weights)

    if spec == "logit":
        p = np.clip(f, eps, 1.0 - eps)
        x = np.log(p) - np.log1p(-p)
    else:
        x = f
    if np.ptp(x) == 0.0:
        raise ValueError("forecasts are constant; the slope is not identified")
    exog = np.column_stack([np.ones_like(x), x])

    n = len(f)
    if spec == "linear":
        sw = np.sqrt(w)
        params = np.linalg.lstsq(exog * sw[:, None], y * sw, rcond=None)[0]
        mu = exog @ params
        hessian = exog.T @ (exog * w[:, None])
    else:
        glm = sm.GLM(y, exog, family=sm.families.Binomial(), var_weights=w).fit()
        params = np.asarray(glm.params, dtype=np.float64)
        mu = 1.0 / (1.0 + np.exp(-(exog @ params)))
        hessian = exog.T @ (exog * (w * mu * (1.0 - mu))[:, None])
    scores = exog * (w * (y - mu))[:, None]

    if clusters is None:
        n_groups = n
        meat_scores = scores
        se_type = "HC1"
    else:
        codes, n_groups = _cluster_codes(clusters, n)
        if n_groups < 2:
            raise ValueError("cluster-robust standard errors need at least two clusters")
        meat_scores = np.column_stack(
            [np.bincount(codes, weights=scores[:, j], minlength=n_groups) for j in range(2)]
        )
        se_type = "cluster"
    bread = np.linalg.inv(hessian)
    correction = n_groups / (n_groups - 1) * (n - 1) / (n - 2)
    cov = correction * bread @ (meat_scores.T @ meat_scores) @ bread
    bse = np.sqrt(np.diag(cov))

    t_dist = stats.t(df=n_groups - 1 if clusters is not None else n - 2)
    q = float(t_dist.ppf(0.5 + confidence / 2.0))
    ci = np.column_stack([params - q * bse, params + q * bse])
    slope_p_value = float(2.0 * t_dist.sf(abs((params[1] - 1.0) / bse[1])))
    return CalibrationSlope(
        intercept=float(params[0]),
        slope=float(params[1]),
        intercept_se=float(bse[0]),
        slope_se=float(bse[1]),
        intercept_ci=(float(ci[0, 0]), float(ci[0, 1])),
        slope_ci=(float(ci[1, 0]), float(ci[1, 1])),
        slope_p_value=slope_p_value,
        spec=spec,
        se_type=se_type,
        confidence=confidence,
        n=n,
        n_clusters=int(n_groups),
    )
```

Cross-Validation

            splitters

        Time-series cross-validation splitters for financial data.
This module provides cross-validation methods designed specifically for
financial time-series data, addressing common issues like data leakage and
backtest overfitting.

            BaseSplitter

              Bases: ABC

        Abstract base class for all ml4t-diagnostic time-series splitters.
This class defines the interface that all splitters must implement to ensure
compatibility with scikit-learn's model selection tools while providing
additional functionality for financial time-series validation.
All splitters should support purging (removing training data that could leak
information into test data) and embargo (adding gaps between train and test
sets to account for serial correlation).
Session-Aware Splitting
Splitters can optionally align fold boundaries to trading session boundaries
by setting align_to_sessions=True. This requires the data to have a
session column (default: 'session_date') that identifies trading sessions.
Trading sessions are atomic units that should never be split across train/test
folds. For intraday data (e.g., CME futures with Sunday 5pm - Friday 4pm sessions),
this prevents subtle lookahead bias from mid-session splits.
Integration with qdata library:
The session column should be added using the qdata library's session
assignment functionality::
```python
from qdata import DataManager

manager = DataManager()
df = manager.load(symbol="BTC", exchange="CME", calendar="CME_Globex_Crypto")
# df now has 'session_date' column automatically assigned
```

Or manually using SessionAssigner::
```python
from ml4t.data.sessions import SessionAssigner

assigner = SessionAssigner.from_exchange('CME')
df_with_sessions = assigner.assign_sessions(df)
```

Then use with ml4t-diagnostic splitters::
```python
from ml4t.diagnostic.splitters import WalkForwardCV

cv = WalkForwardCV(
    n_splits=5,
    align_to_sessions=True,  # Align folds to session boundaries
    session_col='session_date'
)

for train_idx, test_idx in cv.split(df_with_sessions):
    # Fold boundaries respect session boundaries
    pass
```

            split

      abstractmethod

```python
split(X, y=None, groups=None)
```

        Generate indices to split data into training and test sets.
Parameters
X : polars.DataFrame, pandas.DataFrame, or numpy.ndarray
    Training data with shape (n_samples, n_features).

  polars.Series, pandas.Series, numpy.ndarray, or None, default=None
  Target variable with shape (n_samples,). Always ignored but kept
for scikit-learn compatibility.

  polars.Series, pandas.Series, numpy.ndarray, or None, default=None
  Group labels for samples, used for multi-asset splitting.
Shape (n_samples,).
        Yields:
train : numpy.ndarray
    The training set indices for that split.

  numpy.ndarray
  The testing set indices for that split.
        Notes:
The indices returned are integer positions, not labels or timestamps.
This ensures compatibility with numpy array indexing and scikit-learn.

              Source code in src/ml4t/diagnostic/splitters/base.py
```python
 74
 75
 76
 77
 78
 79
 80
 81
 82
 83
 84
 85
 86
 87
 88
 89
 90
 91
 92
 93
 94
 95
 96
 97
 98
 99
100
101
102
103
104
105
106
107
108
```
```python
@abstractmethod
def split(
    self,
    X: Union[pl.DataFrame, pd.DataFrame, "NDArray[Any]"],
    y: Union[pl.Series, pd.Series, "NDArray[Any]"] | None = None,
    groups: Union[pl.Series, pd.Series, "NDArray[Any]"] | None = None,
) -> Generator[tuple["NDArray[np.intp]", "NDArray[np.intp]"], None, None]:
    """Generate indices to split data into training and test sets.

    Parameters
    ----------
    X : polars.DataFrame, pandas.DataFrame, or numpy.ndarray
        Training data with shape (n_samples, n_features).

    y : polars.Series, pandas.Series, numpy.ndarray, or None, default=None
        Target variable with shape (n_samples,). Always ignored but kept
        for scikit-learn compatibility.

    groups : polars.Series, pandas.Series, numpy.ndarray, or None, default=None
        Group labels for samples, used for multi-asset splitting.
        Shape (n_samples,).

    Yields:
    ------
    train : numpy.ndarray
        The training set indices for that split.

    test : numpy.ndarray
        The testing set indices for that split.

    Notes:
    -----
    The indices returned are integer positions, not labels or timestamps.
    This ensures compatibility with numpy array indexing and scikit-learn.
    """
```

            get_n_splits

```python
get_n_splits(X=None, y=None, groups=None)
```

        Return the number of splitting iterations in the cross-validator.
Parameters
X : polars.DataFrame, pandas.DataFrame, numpy.ndarray, or None, default=None
    Training data. Some splitters may use properties of X to determine
    the number of splits.

  polars.Series, pandas.Series, numpy.ndarray, or None, default=None
  Always ignored, exists for compatibility.

  polars.Series, pandas.Series, numpy.ndarray, or None, default=None
  Group labels. Some splitters may use this to determine splits.
        Returns:
n_splits : int
    The number of splitting iterations.
Notes:
Most splitters can determine the number of splits from their parameters
alone, but some (like GroupKFold variants) may need to inspect the data.

              Source code in src/ml4t/diagnostic/splitters/base.py
```python
110
111
112
113
114
115
116
117
118
119
120
121
122
123
124
125
126
127
128
129
130
131
132
133
134
135
136
137
138
139
140
141
142
```
```python
def get_n_splits(
    self,
    X: Union[pl.DataFrame, pd.DataFrame, "NDArray[Any]"] | None = None,
    y: Union[pl.Series, pd.Series, "NDArray[Any]"] | None = None,
    groups: Union[pl.Series, pd.Series, "NDArray[Any]"] | None = None,
) -> int:
    """Return the number of splitting iterations in the cross-validator.

    Parameters
    ----------
    X : polars.DataFrame, pandas.DataFrame, numpy.ndarray, or None, default=None
        Training data. Some splitters may use properties of X to determine
        the number of splits.

    y : polars.Series, pandas.Series, numpy.ndarray, or None, default=None
        Always ignored, exists for compatibility.

    groups : polars.Series, pandas.Series, numpy.ndarray, or None, default=None
        Group labels. Some splitters may use this to determine splits.

    Returns:
    -------
    n_splits : int
        The number of splitting iterations.

    Notes:
    -----
    Most splitters can determine the number of splits from their parameters
    alone, but some (like GroupKFold variants) may need to inspect the data.
    """
    raise NotImplementedError(
        f"{self.__class__.__name__} must implement get_n_splits()",
    )
```

            __repr__

```python
__repr__()
```

        Return a string representation of the splitter.

              Source code in src/ml4t/diagnostic/splitters/base.py
```python
500
501
502
```
```python
def __repr__(self) -> str:
    """Return a string representation of the splitter."""
    return f"{self.__class__.__name__}()"
```

            CombinatorialCV

```python
CombinatorialCV(
    config=None,
    *,
    n_groups=8,
    n_test_groups=2,
    label_horizon=0,
    embargo_size=None,
    embargo_pct=None,
    max_combinations=None,
    random_state=None,
    calendar=UNSET_CALENDAR,
    feed_spec=None,
    align_to_sessions=False,
    session_col="session_date",
    timestamp_col=None,
    isolate_groups=True,
)
```

              Bases: BaseSplitter

        Combinatorial Cross-Validation for backtest overfitting detection.
CPCV partitions the time series into N contiguous groups and forms all combinations
C(N,k) of choosing k groups for testing. This generates multiple backtest paths
instead of a single chronological split, providing a robust assessment of strategy
performance and enabling detection of backtest overfitting.
How It Works

Partitioning: Divide time-series data into N contiguous groups of equal size
Combination Generation: Generate all C(N,k) combinations of choosing k groups for testing
Label Overlap Removal: For each combination, remove training samples whose labels overlap test data
Embargo Buffer: Optionally add buffer periods after test groups to exclude autocorrelated samples
Multi-Asset Handling: When groups are provided, handle each asset independently

Label Horizon (label_horizon)
Why needed?
    When labels are forward-looking (e.g., 5-day returns), training samples near the test
    set have labels that "see into" the test period. Without removing these, the model
    trains on information about test outcomes, leading to inflated performance estimates.
How it works:
    For each test group with range [t_start, t_end]:
```python
1. Remove train samples where: ``t_train > t_start - label_horizon``
2. This ensures no training sample's label period overlaps with test samples
```

Example::
```python
Test group: samples 100-119 (20 samples)
label_horizon: 5 samples
Removes: training samples 95-99
Reason: Sample 95's label (computed from samples 95-100) overlaps test data
```

Embargo Buffer (embargo_size)
Why needed?
    Unlike walk-forward CV where training always precedes test, CPCV can have
    training groups that follow test groups chronologically. Samples immediately
    after test data may be autocorrelated with it.
How it works:
    Remove training samples in a buffer zone after each test group:
```python
- **embargo_size**: Absolute number of samples (e.g., 10 samples)
- **embargo_pct**: Percentage of total samples (e.g., 0.01 = 1%)
```

Example::
```python
Test group: samples 100-119
embargo_size: 5 samples
Additional removal: training samples 120-124
When this matters: If predicting volatility and the test period has a volatility
spike, samples 120-124 likely share similar volatility due to clustering.
```

Multi-Asset Handling
When groups parameter is provided (e.g., asset symbols), CPCV handles
each asset independently. This prevents cross-asset leakage:
Process:
    1. For each asset, find its training and test samples
    2. Apply label_horizon/embargo only to that asset's data
    3. Combine results across all assets
Why Important?
    Without per-asset handling, information could leak between assets that trade at
    different times (e.g., European markets vs US markets).
Based on Bailey et al. (2014) "The Probability of Backtest Overfitting" and
López de Prado (2018) "Advances in Financial Machine Learning".
Parameters
n_groups : int, default=8
    Number of contiguous groups to partition the time series into.

  int, default=2
  Number of groups to use for testing in each combination.

  int or pd.Timedelta, default=0
  How far ahead labels look into the future. Removes training samples whose
prediction targets overlap with test data.

  int or pd.Timedelta, optional
  Buffer zone after test groups. Excludes autocorrelated training samples
that follow test data chronologically.

  float, optional
  Embargo size as percentage of total samples (alternative to embargo_size).

  int, optional
  Maximum number of combinations to generate. If None, generates all C(N,k).
Use this to limit computational cost for large N.

  int, optional
  Random seed for combination sampling when max_combinations is set.

  bool, default=False
  If True, align group boundaries to trading session boundaries.
Requires X to have a session column (specified by session_col parameter).
Trading sessions should be assigned using the qdata library before cross-validation:
- Use DataManager with exchange/calendar parameters, or
- Use SessionAssigner.from_exchange('CME') directly

  str, default='session_date'
  Name of the column containing session identifiers.
Only used if align_to_sessions=True.
This column should be added by qdata.sessions.SessionAssigner

  bool, default=True
  If True, prevent the same group (asset/symbol) from appearing in both
train and test sets. This is enabled by default for CPCV as it's designed
for multi-asset validation.
Requires passing groups parameter to split() method with asset IDs.
Note: CPCV already applies per-asset purging when groups are provided.
This parameter provides additional group isolation guarantee.
        Attributes:
n_groups_ : int
    The number of groups.

  int
  The number of test groups.
        Examples:

import numpy as np
from ml4t.diagnostic.splitters import CombinatorialCV
X = np.arange(200).reshape(200, 1)
cv = CombinatorialCV(n_groups=6, n_test_groups=2, label_horizon=5)
combinations = list(cv.split(X))
print(f"Generated {len(combinations)} combinations")
Generated 15 combinations
Each combination provides train/test indices
for i, (train, test) in enumerate(combinations[:3]):
...     print(f"Combination {i+1}: Train={len(train)}, Test={len(test)}")
Combination 1: Train=125, Test=50
Combination 2: Train=125, Test=50
Combination 3: Train=125, Test=50

Notes:
The total number of combinations is C(n_groups, n_test_groups). For large values,
this can become computationally expensive:
- C(8,2) = 28 combinations
- C(10,3) = 120 combinations
- C(12,4) = 495 combinations
Use max_combinations to limit computational cost for large datasets.

        Initialize CombinatorialCV.
This splitter uses a config-first architecture. You can either:
1. Pass a config object: CombinatorialCV(config=my_config)
2. Pass individual parameters: CombinatorialCV(n_groups=8, n_test_groups=2)
Parameters are automatically converted to a config object internally,
ensuring a single source of truth for all validation and logic.
Calendar intent uses the shared explicit argument, declared config, feed
metadata, then NYSE precedence. Explicit None disables calendars. Selection
does not convert CPCV's existing observation-count integer horizons or
elapsed Timedeltas, filter rows, or validate an expected bar grid. Session
alignment still uses the explicitly supplied session column.
Examples

Approach 1: Direct parameters (convenient)
cv = CombinatorialCV(n_groups=10, n_test_groups=3)
Approach 2: Config object (for serialization/reproducibility)
from ml4t.diagnostic.splitters.config import CombinatorialConfig
config = CombinatorialConfig(n_groups=10, n_test_groups=3)
cv = CombinatorialCV(config=config)
Config can be serialized
config.to_json("cpcv_config.json")
loaded = CombinatorialConfig.from_json("cpcv_config.json")
cv = CombinatorialCV(config=loaded)

                    Source code in src/ml4t/diagnostic/splitters/combinatorial.py
```python
321
322
323
324
325
326
327
328
329
330
331
332
333
334
335
336
337
338
339
340
341
342
343
344
345
346
347
348
349
350
351
352
353
354
355
356
357
358
359
360
361
362
363
364
365
366
367
368
369
370
371
372
373
374
375
376
377
378
379
380
381
382
383
384
385
386
387
388
389
390
391
392
393
394
395
396
397
398
399
400
401
402
403
404
405
406
407
```
```python
def __init__(
    self,
    config: CombinatorialConfig | None = None,
    *,
    n_groups: int = 8,
    n_test_groups: int = 2,
    label_horizon: int | pd.Timedelta = 0,
    embargo_size: int | pd.Timedelta | None = None,
    embargo_pct: float | None = None,
    max_combinations: int | None = None,
    random_state: int | None = None,
    calendar: str | CalendarConfig | TradingCalendar | CalendarUnset | None = UNSET_CALENDAR,
    feed_spec: FeedSpec | None = None,
    align_to_sessions: bool = False,
    session_col: str = "session_date",
    timestamp_col: str | None = None,
    isolate_groups: bool = True,
) -> None:
    """Initialize CombinatorialCV.

    This splitter uses a config-first architecture. You can either:
    1. Pass a config object: CombinatorialCV(config=my_config)
    2. Pass individual parameters: CombinatorialCV(n_groups=8, n_test_groups=2)

    Parameters are automatically converted to a config object internally,
    ensuring a single source of truth for all validation and logic.

    Calendar intent uses the shared explicit argument, declared config, feed
    metadata, then NYSE precedence. Explicit None disables calendars. Selection
    does not convert CPCV's existing observation-count integer horizons or
    elapsed Timedeltas, filter rows, or validate an expected bar grid. Session
    alignment still uses the explicitly supplied session column.

    Examples
    --------
    >>> # Approach 1: Direct parameters (convenient)
    >>> cv = CombinatorialCV(n_groups=10, n_test_groups=3)
    >>>
    >>> # Approach 2: Config object (for serialization/reproducibility)
    >>> from ml4t.diagnostic.splitters.config import CombinatorialConfig
    >>> config = CombinatorialConfig(n_groups=10, n_test_groups=3)
    >>> cv = CombinatorialCV(config=config)
    >>>
    >>> # Config can be serialized
    >>> config.to_json("cpcv_config.json")
    >>> loaded = CombinatorialConfig.from_json("cpcv_config.json")
    >>> cv = CombinatorialCV(config=loaded)
    """
    # Config-first: either use provided config or create from params
    if config is not None:
        # Verify no conflicting parameters when config is provided
        self._validate_no_param_conflicts(
            n_groups,
            n_test_groups,
            label_horizon,
            embargo_size,
            embargo_pct,
            max_combinations,
            random_state,
            align_to_sessions,
            session_col,
            timestamp_col,
            isolate_groups,
        )
        self.config = config
    else:
        # Create config from individual parameters
        # Note: embargo validation (mutual exclusivity) handled by config
        self.config = self._create_config_from_params(
            n_groups,
            n_test_groups,
            label_horizon,
            embargo_size,
            embargo_pct,
            max_combinations,
            random_state,
            align_to_sessions,
            session_col,
            timestamp_col,
            isolate_groups,
        )

    self.config, self.calendar = self.config._resolve_calendar(calendar, feed_spec)

    # Use parameter if provided, otherwise use config value
    # This allows random_state to be passed either via config or direct parameter
    self.random_state = random_state if random_state is not None else self.config.random_state
```

            n_groups

      property

```python
n_groups
```

        Number of groups to partition timeline into.

            n_test_groups

      property

```python
n_test_groups
```

        Number of groups per test set.

            label_horizon

      property

```python
label_horizon
```

        Forward-looking period of labels (int samples or Timedelta).

            embargo_size

      property

```python
embargo_size
```

        Embargo buffer size (int samples or Timedelta).

            embargo_pct

      property

```python
embargo_pct
```

        Embargo size as percentage of total samples.

            max_combinations

      property

```python
max_combinations
```

        Maximum number of folds to generate.

            align_to_sessions

      property

```python
align_to_sessions
```

        Whether to align group boundaries to sessions.

            session_col

      property

```python
session_col
```

        Column name containing session identifiers.

            timestamp_col

      property

```python
timestamp_col
```

        Column name containing timestamps for time-based operations.

            isolate_groups

      property

```python
isolate_groups
```

        Whether to prevent group overlap between train/test.

            get_n_splits

```python
get_n_splits(X=None, y=None, groups=None)
```

        Get number of splits (combinations).
Parameters
X : array-like, optional
    Always ignored, exists for compatibility.

  array-like, optional
  Always ignored, exists for compatibility.

  array-like, optional
  Always ignored, exists for compatibility.
        Returns:
n_splits : int
    Number of combinations that will be generated.

              Source code in src/ml4t/diagnostic/splitters/combinatorial.py
```python
560
561
562
563
564
565
566
567
568
569
570
571
572
573
574
575
576
577
578
579
580
581
582
583
584
585
586
587
588
589
```
```python
def get_n_splits(
    self,
    X: pl.DataFrame | pd.DataFrame | NDArray[Any] | None = None,
    y: pl.Series | pd.Series | NDArray[Any] | None = None,
    groups: pl.Series | pd.Series | NDArray[Any] | None = None,
) -> int:
    """Get number of splits (combinations).

    Parameters
    ----------
    X : array-like, optional
        Always ignored, exists for compatibility.

    y : array-like, optional
        Always ignored, exists for compatibility.

    groups : array-like, optional
        Always ignored, exists for compatibility.

    Returns:
    -------
    n_splits : int
        Number of combinations that will be generated.
    """
    del X, y, groups  # Unused, for sklearn compatibility
    total_combinations = math.comb(self.n_groups, self.n_test_groups)

    if self.max_combinations is None:
        return total_combinations
    return min(self.max_combinations, total_combinations)
```

            split

```python
split(X, y=None, groups=None)
```

        Generate train/test indices for combinatorial splits with purging and embargo.
This method generates all combinations C(N,k) of train/test splits, applying
purging and embargo to prevent information leakage. Each yielded split represents
an independent backtest path.
Parameters
X : DataFrame or ndarray of shape (n_samples, n_features)
    Training data. Must have a datetime index if using Timedelta-based
    label_horizon or embargo_size.

  Series or ndarray of shape (n_samples,), optional
  Target variable. Not used in splitting logic, but accepted for
API compatibility with scikit-learn.

  Series or ndarray of shape (n_samples,), optional
  Group labels for samples (e.g., asset symbols for multi-asset strategies).
When provided:
- Purging is applied independently per group (asset)
- Prevents information leakage across groups
- Essential for multi-asset portfolio validation
Example: groups = df["symbol"]  # ["AAPL", "MSFT", "GOOGL", ...]
        Yields
train : ndarray of shape (n_train_samples,)
    Indices of training samples for this combination.
    Purging and embargo have been applied to remove:
    - Samples overlapping with test labels (purging)
    - Samples in embargo buffer after test groups (embargo)

  ndarray of shape (n_test_samples,)
  Indices of test samples for this combination.
Consists of samples from the k selected test groups.
        Raises
ValueError
    If X has incompatible shape or missing required columns
    (e.g., session_col when align_to_sessions=True).
TypeError
    If X index is not datetime when using Timedelta parameters.
Notes
Number of Combinations:
    Generates C(n_groups, n_test_groups) combinations. For example:
    - C(8,2) = 28 combinations
    - C(10,3) = 120 combinations
    - C(12,4) = 495 combinations
```python
Use ``max_combinations`` parameter to limit the number of splits generated.
```

Purging Logic:
    For each test group:
    1. Identify test sample range [t_start, t_end]
    2. Remove training samples where: t_train > t_start - label_horizon
    3. This prevents training on samples whose labels overlap with test period
Embargo Logic:
    After purging, additionally remove training samples:
    - In range [t_end + 1, t_end + embargo_size]
    - This accounts for serial correlation in financial time series
Multi-Asset Handling:
    When groups is provided:
    1. For each asset, find its training and test indices
    2. Apply purging/embargo independently to that asset's data
    3. Combine purged results across all assets
    4. This prevents cross-asset information leakage
Session Alignment:
    When align_to_sessions=True:
    - Group boundaries align to trading session boundaries
    - Ensures each group contains complete trading days/sessions
    - Requires X to have column specified by session_col parameter
Examples
Basic usage with purging::
```python
>>> import polars as pl
>>> from ml4t.diagnostic.splitters import CombinatorialCV
>>>
>>> # Create sample data
>>> n = 1000
>>> X = pl.DataFrame({"feature1": range(n), "feature2": range(n, 2*n)})
>>> y = pl.Series(range(n))
>>>
>>> # Configure CPCV
>>> cv = CombinatorialCV(
...     n_groups=8,
...     n_test_groups=2,
...     label_horizon=5,
...     embargo_size=2
... )
>>>
>>> # Generate splits
>>> for fold, (train_idx, test_idx) in enumerate(cv.split(X)):
...     print(f"Fold {fold}: Train={len(train_idx)}, Test={len(test_idx)}")
Fold 0: Train=739, Test=250
Fold 1: Train=739, Test=250
...
```

Multi-asset usage::
```python
>>> # Multi-asset data with symbol column
>>> symbols = pl.Series(["AAPL"] * 250 + ["MSFT"] * 250 +
...                      ["GOOGL"] * 250 + ["AMZN"] * 250)
>>>
>>> cv = CombinatorialCV(
...     n_groups=6,
...     n_test_groups=2,
...     label_horizon=5,
...     embargo_size=2,
...     isolate_groups=True
... )
>>>
>>> for train_idx, test_idx in cv.split(X, groups=symbols):
...     # Purging applied independently per asset
...     train_symbols = symbols[train_idx].unique()
...     test_symbols = symbols[test_idx].unique()
```

Session-aligned usage::
```python
>>> import pandas as pd
>>>
>>> # Intraday data with session dates
>>> df = pd.DataFrame({
...     "timestamp": pd.date_range("2024-01-01", periods=1000, freq="1min"),
...     "session_date": pd.date_range("2024-01-01", periods=1000, freq="1min").date,
...     "feature1": range(1000)
... })
>>>
>>> cv = CombinatorialCV(
...     n_groups=10,
...     n_test_groups=2,
...     label_horizon=pd.Timedelta(minutes=30),
...     embargo_size=pd.Timedelta(minutes=15),
...     align_to_sessions=True,
...     session_col="session_date"
... )
>>>
>>> for train_idx, test_idx in cv.split(df):
...     # Group boundaries aligned to session boundaries
...     pass
```

See Also
CombinatorialConfig : Configuration object for CPCV parameters
apply_purging_and_embargo : Low-level purging/embargo function
BaseSplitter : Base class for all splitters

              Source code in src/ml4t/diagnostic/splitters/combinatorial.py
```python
591
592
593
594
595
596
597
598
599
600
601
602
603
604
605
606
607
608
609
610
611
612
613
614
615
616
617
618
619
620
621
622
623
624
625
626
627
628
629
630
631
632
633
634
635
636
637
638
639
640
641
642
643
644
645
646
647
648
649
650
651
652
653
654
655
656
657
658
659
660
661
662
663
664
665
666
667
668
669
670
671
672
673
674
675
676
677
678
679
680
681
682
683
684
685
686
687
688
689
690
691
692
693
694
695
696
697
698
699
700
701
702
703
704
705
706
707
708
709
710
711
712
713
714
715
716
717
718
719
720
721
722
723
724
725
726
727
728
729
730
731
732
733
734
735
736
737
738
739
740
741
742
743
744
745
746
747
748
749
750
751
752
753
754
755
756
757
758
759
760
761
762
763
764
765
766
767
768
769
770
771
772
773
774
775
776
777
778
779
780
781
782
783
784
785
786
787
788
789
790
791
792
793
794
795
796
797
798
799
800
801
802
803
804
805
806
807
808
809
810
811
812
813
814
815
816
817
818
819
820
821
822
823
824
825
826
827
828
829
830
831
832
833
834
835
836
837
838
839
840
841
842
843
844
845
846
847
848
849
850
851
852
853
854
855
856
857
858
859
860
861
862
```
```python
def split(
    self,
    X: pl.DataFrame | pd.DataFrame | NDArray[Any],
    y: pl.Series | pd.Series | NDArray[Any] | None = None,
    groups: pl.Series | pd.Series | NDArray[Any] | None = None,
) -> Generator[tuple[NDArray[np.intp], NDArray[np.intp]], None, None]:
    """Generate train/test indices for combinatorial splits with purging and embargo.

    This method generates all combinations C(N,k) of train/test splits, applying
    purging and embargo to prevent information leakage. Each yielded split represents
    an independent backtest path.

    Parameters
    ----------
    X : DataFrame or ndarray of shape (n_samples, n_features)
        Training data. Must have a datetime index if using Timedelta-based
        label_horizon or embargo_size.

    y : Series or ndarray of shape (n_samples,), optional
        Target variable. Not used in splitting logic, but accepted for
        API compatibility with scikit-learn.

    groups : Series or ndarray of shape (n_samples,), optional
        Group labels for samples (e.g., asset symbols for multi-asset strategies).

        When provided:
        - Purging is applied independently per group (asset)
        - Prevents information leakage across groups
        - Essential for multi-asset portfolio validation

        Example: ``groups = df["symbol"]``  # ["AAPL", "MSFT", "GOOGL", ...]

    Yields
    ------
    train : ndarray of shape (n_train_samples,)
        Indices of training samples for this combination.
        Purging and embargo have been applied to remove:
        - Samples overlapping with test labels (purging)
        - Samples in embargo buffer after test groups (embargo)

    test : ndarray of shape (n_test_samples,)
        Indices of test samples for this combination.
        Consists of samples from the k selected test groups.

    Raises
    ------
    ValueError
        If X has incompatible shape or missing required columns
        (e.g., session_col when align_to_sessions=True).

    TypeError
        If X index is not datetime when using Timedelta parameters.

    Notes
    -----
    **Number of Combinations**:
        Generates C(n_groups, n_test_groups) combinations. For example:
        - C(8,2) = 28 combinations
        - C(10,3) = 120 combinations
        - C(12,4) = 495 combinations

        Use ``max_combinations`` parameter to limit the number of splits generated.

    **Purging Logic**:
        For each test group:
        1. Identify test sample range [t_start, t_end]
        2. Remove training samples where: t_train > t_start - label_horizon
        3. This prevents training on samples whose labels overlap with test period

    **Embargo Logic**:
        After purging, additionally remove training samples:
        - In range [t_end + 1, t_end + embargo_size]
        - This accounts for serial correlation in financial time series

    **Multi-Asset Handling**:
        When ``groups`` is provided:
        1. For each asset, find its training and test indices
        2. Apply purging/embargo independently to that asset's data
        3. Combine purged results across all assets
        4. This prevents cross-asset information leakage

    **Session Alignment**:
        When ``align_to_sessions=True``:
        - Group boundaries align to trading session boundaries
        - Ensures each group contains complete trading days/sessions
        - Requires X to have column specified by ``session_col`` parameter

    Examples
    --------
    Basic usage with purging::

        >>> import polars as pl
        >>> from ml4t.diagnostic.splitters import CombinatorialCV
        >>>
        >>> # Create sample data
        >>> n = 1000
        >>> X = pl.DataFrame({"feature1": range(n), "feature2": range(n, 2*n)})
        >>> y = pl.Series(range(n))
        >>>
        >>> # Configure CPCV
        >>> cv = CombinatorialCV(
        ...     n_groups=8,
        ...     n_test_groups=2,
        ...     label_horizon=5,
        ...     embargo_size=2
        ... )
        >>>
        >>> # Generate splits
        >>> for fold, (train_idx, test_idx) in enumerate(cv.split(X)):
        ...     print(f"Fold {fold}: Train={len(train_idx)}, Test={len(test_idx)}")
        Fold 0: Train=739, Test=250
        Fold 1: Train=739, Test=250
        ...

    Multi-asset usage::

        >>> # Multi-asset data with symbol column
        >>> symbols = pl.Series(["AAPL"] * 250 + ["MSFT"] * 250 +
        ...                      ["GOOGL"] * 250 + ["AMZN"] * 250)
        >>>
        >>> cv = CombinatorialCV(
        ...     n_groups=6,
        ...     n_test_groups=2,
        ...     label_horizon=5,
        ...     embargo_size=2,
        ...     isolate_groups=True
        ... )
        >>>
        >>> for train_idx, test_idx in cv.split(X, groups=symbols):
        ...     # Purging applied independently per asset
        ...     train_symbols = symbols[train_idx].unique()
        ...     test_symbols = symbols[test_idx].unique()

    Session-aligned usage::

        >>> import pandas as pd
        >>>
        >>> # Intraday data with session dates
        >>> df = pd.DataFrame({
        ...     "timestamp": pd.date_range("2024-01-01", periods=1000, freq="1min"),
        ...     "session_date": pd.date_range("2024-01-01", periods=1000, freq="1min").date,
        ...     "feature1": range(1000)
        ... })
        >>>
        >>> cv = CombinatorialCV(
        ...     n_groups=10,
        ...     n_test_groups=2,
        ...     label_horizon=pd.Timedelta(minutes=30),
        ...     embargo_size=pd.Timedelta(minutes=15),
        ...     align_to_sessions=True,
        ...     session_col="session_date"
        ... )
        >>>
        >>> for train_idx, test_idx in cv.split(df):
        ...     # Group boundaries aligned to session boundaries
        ...     pass

    See Also
    --------
    CombinatorialConfig : Configuration object for CPCV parameters
    apply_purging_and_embargo : Low-level purging/embargo function
    BaseSplitter : Base class for all splitters
    """
    # Validate inputs (no numpy conversion - performance optimization)
    n_samples = self._validate_inputs(X, y, groups)

    # Validate session alignment if enabled
    self._validate_session_alignment(X, self.align_to_sessions, self.session_col)

    # Extract timestamps if available (supports both Polars and pandas)
    timestamps = self._extract_timestamps(X, self.timestamp_col)

    # Create group indices or boundaries
    # For session-aligned mode, we need exact indices (not boundaries) to handle
    # non-contiguous/interleaved data correctly
    if self.align_to_sessions:
        # align_to_sessions requires X to be a DataFrame (validation enforces this)
        # Use new method that returns exact indices per group
        group_indices_list = self._create_session_group_indices(
            cast(pl.DataFrame | pd.DataFrame, X)
        )
        use_exact_indices = True
        # Also create boundaries for backward compatibility with purging logic
        group_boundaries = [
            (int(indices[0]), int(indices[-1]) + 1) if len(indices) > 0 else (0, 0)
            for indices in group_indices_list
        ]
    else:
        group_boundaries = self._create_group_boundaries(n_samples)
        group_indices_list = None
        use_exact_indices = False

    # Generate combinations with memory-efficient sampling when max_combinations is set
    # Uses reservoir sampling when needed to avoid materializing all C(n,k) combinations
    combinations = iter_combinations(
        self.n_groups,
        self.n_test_groups,
        self.max_combinations,
        self.random_state,
    )

    # Generate splits for each combination
    for test_group_indices in combinations:
        # Create test set from selected groups
        if use_exact_indices and group_indices_list is not None:
            # Use exact indices (correct for non-contiguous/interleaved data)
            test_arrays = [group_indices_list[g] for g in test_group_indices]
            test_indices_array = (
                np.concatenate(test_arrays) if test_arrays else np.array([], dtype=np.intp)
            )
        else:
            # Use boundaries with range (only correct for contiguous data)
            test_indices: list[int] = []
            for group_idx in test_group_indices:
                start_idx, end_idx = group_boundaries[group_idx]
                test_indices.extend(range(start_idx, end_idx))
            test_indices_array = np.array(test_indices, dtype=np.intp)

        # Create initial training set from remaining groups
        train_group_indices_list = [
            i for i in range(self.n_groups) if i not in test_group_indices
        ]
        if use_exact_indices and group_indices_list is not None:
            # Use exact indices
            train_arrays = [group_indices_list[g] for g in train_group_indices_list]
            train_indices_array = (
                np.concatenate(train_arrays) if train_arrays else np.array([], dtype=np.intp)
            )
        else:
            # Use boundaries with range
            train_indices: list[int] = []
            for group_idx in train_group_indices_list:
                start_idx, end_idx = group_boundaries[group_idx]
                train_indices.extend(range(start_idx, end_idx))
            train_indices_array = np.array(train_indices, dtype=np.intp)

        # Apply purging and embargo between test groups and training data
        clean_train_indices = self._apply_group_purging_and_embargo(
            train_indices_array,
            test_group_indices,
            group_boundaries,
            n_samples,
            timestamps,
            groups,  # Pass groups for multi-asset awareness
            group_indices_list,  # Pass exact indices for session-aligned purging
        )

        # Apply group isolation if requested
        if self.isolate_groups and groups is not None:
            clean_train_indices = isolate_groups_from_train(
                clean_train_indices, test_indices_array, groups
            )

        # CPCV Invariant: train set must not be empty after purging
        if len(clean_train_indices) == 0:
            raise ValueError(
                f"CPCV invariant violated: train set is empty after purging/embargo. "
                f"Test groups: {test_group_indices}. "
                f"Consider reducing label_horizon ({self.label_horizon}) or "
                f"embargo_size ({self.embargo_size}) or embargo_pct ({self.embargo_pct})."
            )

        # CPCV Invariant: train and test sets must be disjoint
        overlap = np.intersect1d(clean_train_indices, test_indices_array)
        if len(overlap) > 0:
            raise ValueError(
                f"CPCV invariant violated: train and test sets have {len(overlap)} "
                f"overlapping indices. First few: {overlap[:5].tolist()}"
            )

        # Return sorted indices for deterministic behavior
        yield np.sort(clean_train_indices), np.sort(test_indices_array)
```

            CombinatorialConfig

              Bases: SplitterConfig

        Configuration for Combinatorial Cross-Validation (CPCV).
Combinatorial CV is designed for multi-asset strategies and combating overfitting
by creating multiple test sets from combinatorial group selections.
Reference: Bailey & Lopez de Prado (2014)
"The Deflated Sharpe Ratio: Correcting for Selection Bias, Backtest Overfitting and Non-Normality"
Attributes
n_groups : int
    Number of groups to partition the timeline into (typically 8-12).
n_test_groups : int
    Number of groups used for each test set (typically 2-3).
    Total folds = C(n_groups, n_test_groups).
max_combinations : int | None
    Maximum number of folds to generate.
    If C(n_groups, n_test_groups) > max_combinations, randomly sample.
contiguous_test_blocks : bool
    If True, only use contiguous test groups (reduces overfitting).
    If False, allow any combination (more folds).

            validate_n_test_groups

      classmethod

```python
validate_n_test_groups(v, info)
```

        Validate that n_test_groups < n_groups (must leave groups for training).

              Source code in src/ml4t/diagnostic/splitters/config.py
```python
625
626
627
628
629
630
631
632
633
634
635
636
```
```python
@field_validator("n_test_groups")
@classmethod
def validate_n_test_groups(cls, v: int, info) -> int:
    """Validate that n_test_groups < n_groups (must leave groups for training)."""
    n_groups = info.data.get("n_groups")
    if n_groups is not None and v >= n_groups:
        raise ValueError(
            f"n_test_groups ({v}) cannot exceed n_groups ({n_groups}). "
            f"Must leave at least one group for training. "
            f"Typically n_test_groups is 2-3 for CPCV."
        )
    return v
```

            validate_embargo_mutual_exclusivity

```python
validate_embargo_mutual_exclusivity()
```

        Validate that embargo_td and embargo_pct are mutually exclusive.

              Source code in src/ml4t/diagnostic/splitters/config.py
```python
638
639
640
641
642
643
644
645
646
```
```python
@model_validator(mode="after")
def validate_embargo_mutual_exclusivity(self) -> CombinatorialConfig:
    """Validate that embargo_td and embargo_pct are mutually exclusive."""
    if self.embargo_td is not None and self.embargo_pct is not None:
        raise ValueError(
            "Cannot specify both 'embargo_td' and 'embargo_pct'. "
            "Choose one method for setting the embargo period."
        )
    return self
```

            WalkForwardCV

```python
WalkForwardCV(
    config=None,
    *,
    n_splits=5,
    test_size=None,
    train_size=None,
    gap=0,
    label_horizon=0,
    embargo_size=None,
    embargo_pct=None,
    expanding=True,
    consecutive=False,
    calendar=UNSET_CALENDAR,
    feed_spec=None,
    align_to_sessions=False,
    session_col="session_date",
    timestamp_col=None,
    isolate_groups=False,
    test_period=None,
    test_start=None,
    test_end=None,
    fold_direction="forward",
)
```

              Bases: BaseSplitter

        Walk-forward cross-validator for time-series data.
Walk-forward CV creates sequential train/test splits where training data
always precedes test data. Includes optional safeguards against data leakage
from overlapping labels and autocorrelation.
Parameters
n_splits : int, default=5
    Number of splits to generate.

  int, float, str, or None, optional
  Size of each test set:
- If int: number of samples (e.g., 1000)
- If float: proportion of dataset (e.g., 0.1)
- If str: time period using pandas offset aliases (e.g., "4W", "30D", "3M")
- If None: uses 1 / (n_splits + 1)
Time-based specifications require X to have a DatetimeIndex.

  int, float, str, or None, optional
  Size of each training set:
- If int: number of samples (e.g., 10000)
- If float: proportion of dataset (e.g., 0.5)
- If str: time period using pandas offset aliases (e.g., "78W", "6M", "2Y")
- If None: uses all available data before test set
Time-based specifications require X to have a DatetimeIndex.

  int, default=0
  Gap between training and test set (in addition to label_horizon).

  int or pd.Timedelta, default=0
  How far ahead labels look into the future. Removes training samples whose
prediction targets overlap with validation/test data.
Example: If predicting 5-day forward returns, a training sample at day 95
has a label computed from prices on days 95-100. If validation starts at
day 98, this training sample's label "sees" validation data, creating leakage.
Setting label_horizon=5 removes training samples from days 93-97.

  int or pd.Timedelta, optional
  Buffer zone after test periods. For standard walk-forward CV where training
always precedes test, this has no effect. It is primarily used by CombinatorialCV.

  float, optional
  Embargo size as percentage of total samples.

  bool, default=True
  If True, training window expands with each split.
If False, uses fixed-size rolling window.

  bool, default=False
  If True, uses consecutive (back-to-back) test periods with no gaps.
This is appropriate for walk-forward validation where you want to
simulate realistic trading with sequential validation periods.
If False, spreads test periods across the dataset to sample different
time periods (useful for testing robustness across market regimes).

  str, CalendarConfig, or TradingCalendar, optional
  Trading calendar for calendar-aware time period calculations.
- If str: Name of pandas_market_calendars calendar (e.g., 'CME_Equity', 'NYSE')
  Creates default CalendarConfig with UTC timezone
- If CalendarConfig: Full configuration with exchange, timezone, and options
- If TradingCalendar: Pre-configured calendar instance
- If None: Disables calendars; integer horizons count observed rows
- If omitted: Uses a declared config calendar, then feed metadata, then NYSE
For intraday data with time-based test_size/train_size (e.g., '4W'),
using a calendar ensures proper session-aware splitting:
- Trading sessions are atomic units (won't split Sunday 5pm - Friday 4pm)
- Handles varying data density in activity-based data (dollar bars, trade bars)
- Proper timezone handling for tz-naive and tz-aware data
- '1D' selections: Complete trading sessions
- '4W' selections: Complete trading weeks (e.g., 4 weeks of 5 sessions each)
Examples:

from ml4t.diagnostic.splitters.calendar_config import CME_CONFIG
cv = WalkForwardCV(test_size='4W', calendar=CME_CONFIG)  # CME futures
cv = WalkForwardCV(test_size='1W', calendar='NYSE')  # US equities (simple)

  FeedSpec, optional
  Shared input metadata. Version 2 preserves omitted calendars separately
from explicit None. An explicit calendar argument overrides metadata;
no temporal version is inferred for legacy metadata.

  bool, default=False
  If True, align fold boundaries to trading session boundaries.
Requires X to have a session column (specified by session_col parameter).
Trading sessions should be assigned using the qdata library before cross-validation:
- Use DataManager with exchange/calendar parameters, or
- Use SessionAssigner.from_exchange('CME') directly
When enabled, fold boundaries will never split a trading session, preventing
subtle lookahead bias in intraday strategies.

  str, default='session_date'
  Name of the column containing session identifiers.
Only used if align_to_sessions=True.
This column should be added by qdata.sessions.SessionAssigner

  bool, default=False
  If True, prevent the same group (asset/symbol) from appearing in both
train and test sets. This is critical for multi-asset validation to
avoid data leakage.
Requires passing groups parameter to split() method with asset IDs.
Example:

cv = WalkForwardCV(n_splits=5, isolate_groups=True)
for train, test in cv.split(df, groups=df['symbol']):
...     # train and test will have completely different symbols
...     pass

        Attributes:
n_splits_ : int
    The number of splits.
Examples:

import numpy as np
from ml4t.diagnostic.splitters import WalkForwardCV
X = np.arange(100).reshape(100, 1)
cv = WalkForwardCV(n_splits=3, label_horizon=5, embargo_size=2)
for train, test in cv.split(X):
...     print(f"Train: {len(train)}, Test: {len(test)}")
Train: 17, Test: 25
Train: 40, Test: 25
Train: 63, Test: 25

        Initialize WalkForwardCV.
This splitter uses a config-first architecture. You can either:
1. Pass a config object: WalkForwardCV(config=my_config)
2. Pass individual parameters: WalkForwardCV(n_splits=5, test_size=100)
Parameters are automatically converted to a config object internally,
ensuring a single source of truth for all validation and logic.
Examples

Approach 1: Direct parameters (convenient)
cv = WalkForwardCV(n_splits=5, test_size=100)
Approach 2: Config object (for serialization/reproducibility)
from ml4t.diagnostic.splitters.config import WalkForwardConfig
config = WalkForwardConfig(n_splits=5, test_size=100)
cv = WalkForwardCV(config=config)
Approach 3: With held-out test period
cv = WalkForwardCV(
...     n_splits=5,
...     test_period="52D",      # Reserve most recent 52 days for final evaluation
...     test_size=20,           # 20-day validation folds
...     train_size=252,         # 1-year training windows
...     label_horizon=5,        # 5 trading days gap
...     calendar="NYSE",        # NYSE trading calendar
...     fold_direction="backward",  # Folds step backward from test
... )
Validation folds (step backward from held-out test)
for train_idx, val_idx in cv.split(X):
...     model.fit(X.iloc[train_idx], y.iloc[train_idx])
Final evaluation on held-out test
test_score = model.score(X.iloc[cv.test_indices_], y.iloc[cv.test_indices_])

                    Source code in src/ml4t/diagnostic/splitters/walk_forward.py
```python
177
178
179
180
181
182
183
184
185
186
187
188
189
190
191
192
193
194
195
196
197
198
199
200
201
202
203
204
205
206
207
208
209
210
211
212
213
214
215
216
217
218
219
220
221
222
223
224
225
226
227
228
229
230
231
232
233
234
235
236
237
238
239
240
241
242
243
244
245
246
247
248
249
250
251
252
253
254
255
256
257
258
259
260
261
262
263
264
265
266
267
268
269
270
271
272
273
274
275
276
277
278
279
280
281
282
283
284
285
286
287
288
289
290
291
292
293
294
295
296
297
298
299
300
301
302
303
304
305
306
307
308
309
310
311
312
313
314
315
316
317
```
```python
def __init__(
    self,
    config: WalkForwardConfig | None = None,
    *,
    n_splits: int = 5,
    test_size: float | None = None,
    train_size: float | None = None,
    gap: int = 0,
    label_horizon: int | pd.Timedelta = 0,
    embargo_size: int | pd.Timedelta | None = None,
    embargo_pct: float | None = None,
    expanding: bool = True,
    consecutive: bool = False,
    calendar: str | CalendarConfig | TradingCalendar | CalendarUnset | None = UNSET_CALENDAR,
    feed_spec: FeedSpec | None = None,
    align_to_sessions: bool = False,
    session_col: str = "session_date",
    timestamp_col: str | None = None,
    isolate_groups: bool = False,
    # New parameters for held-out test
    test_period: int | str | None = None,
    test_start: date | str | None = None,
    test_end: date | str | None = None,
    fold_direction: Literal["forward", "backward"] = "forward",
) -> None:
    """Initialize WalkForwardCV.

    This splitter uses a config-first architecture. You can either:
    1. Pass a config object: WalkForwardCV(config=my_config)
    2. Pass individual parameters: WalkForwardCV(n_splits=5, test_size=100)

    Parameters are automatically converted to a config object internally,
    ensuring a single source of truth for all validation and logic.

    Examples
    --------
    >>> # Approach 1: Direct parameters (convenient)
    >>> cv = WalkForwardCV(n_splits=5, test_size=100)
    >>>
    >>> # Approach 2: Config object (for serialization/reproducibility)
    >>> from ml4t.diagnostic.splitters.config import WalkForwardConfig
    >>> config = WalkForwardConfig(n_splits=5, test_size=100)
    >>> cv = WalkForwardCV(config=config)
    >>>
    >>> # Approach 3: With held-out test period
    >>> cv = WalkForwardCV(
    ...     n_splits=5,
    ...     test_period="52D",      # Reserve most recent 52 days for final evaluation
    ...     test_size=20,           # 20-day validation folds
    ...     train_size=252,         # 1-year training windows
    ...     label_horizon=5,        # 5 trading days gap
    ...     calendar="NYSE",        # NYSE trading calendar
    ...     fold_direction="backward",  # Folds step backward from test
    ... )
    >>>
    >>> # Validation folds (step backward from held-out test)
    >>> for train_idx, val_idx in cv.split(X):
    ...     model.fit(X.iloc[train_idx], y.iloc[train_idx])
    >>> # Final evaluation on held-out test
    >>> test_score = model.score(X.iloc[cv.test_indices_], y.iloc[cv.test_indices_])
    """
    # Config-first: either use provided config or create from params
    if config is not None:
        # Explicit config provided
        # Verify no conflicting parameters were passed
        non_default_params = []
        if n_splits != 5:
            non_default_params.append("n_splits")
        if test_size is not None:
            non_default_params.append("test_size")
        if train_size is not None:
            non_default_params.append("train_size")
        if gap != 0:
            non_default_params.append("gap")
        if label_horizon != 0:
            non_default_params.append("label_horizon")
        if embargo_size is not None:
            non_default_params.append("embargo_size")
        if embargo_pct is not None:
            non_default_params.append("embargo_pct")
        if not expanding:
            non_default_params.append("expanding")
        if consecutive:
            non_default_params.append("consecutive")
        if align_to_sessions:
            non_default_params.append("align_to_sessions")
        if session_col != "session_date":
            non_default_params.append("session_col")
        if timestamp_col is not None:
            non_default_params.append("timestamp_col")
        if isolate_groups:
            non_default_params.append("isolate_groups")
        if test_period is not None:
            non_default_params.append("test_period")
        if test_start is not None:
            non_default_params.append("test_start")
        if test_end is not None:
            non_default_params.append("test_end")
        if fold_direction != "forward":
            non_default_params.append("fold_direction")

        if non_default_params:
            raise ValueError(
                f"Cannot specify both 'config' and individual parameters. "
                f"Got config plus: {', '.join(non_default_params)}"
            )

        self.config = config
    else:
        # Create config from individual parameters
        # Note: embargo_size maps to embargo_td in config
        config_kwargs: dict[str, Any] = {
            "n_splits": n_splits,
            "test_size": test_size,
            "train_size": train_size,
            "label_horizon": label_horizon,
            "embargo_td": embargo_size,
            "align_to_sessions": align_to_sessions,
            "session_col": session_col,
            "timestamp_col": timestamp_col,
            "isolate_groups": isolate_groups,
            "test_period": test_period,
            "test_start": test_start,
            "test_end": test_end,
            "fold_direction": fold_direction,
        }
        self.config = WalkForwardConfig(**config_kwargs)

    self.config, self.calendar = self.config._resolve_calendar(calendar, feed_spec)

    # Legacy attributes for compatibility with existing split() implementation
    # These reference the config values
    self.gap = gap
    self.embargo_pct = embargo_pct
    self.expanding = expanding
    self.consecutive = consecutive

    # Private state for held-out test (populated after split() is called)
    self._test_indices: np.ndarray | None = None
    self._test_start_idx: int | None = None
    self._test_end_idx: int | None = None
```

            n_splits

      property

```python
n_splits
```

        Number of cross-validation folds.

            test_size

      property

```python
test_size
```

        Test set size specification.

            train_size

      property

```python
train_size
```

        Training set size specification.

            label_horizon

      property

```python
label_horizon
```

        Forward-looking period of labels.

            embargo_size

      property

```python
embargo_size
```

        Embargo buffer size.

            align_to_sessions

      property

```python
align_to_sessions
```

        Whether to align fold boundaries to sessions.

            session_col

      property

```python
session_col
```

        Column name containing session identifiers.

            timestamp_col

      property

```python
timestamp_col
```

        Column name containing timestamps for time-based sizes.

            isolate_groups

      property

```python
isolate_groups
```

        Whether to prevent group overlap between train/test.

            test_period

      property

```python
test_period
```

        Held-out test period specification.

            test_start_date

      property

```python
test_start_date
```

        Explicit start date for held-out test period.

            test_end_date

      property

```python
test_end_date
```

        Explicit end date for held-out test period.

            fold_direction

      property

```python
fold_direction
```

        Direction of validation folds.

            calendar_id

      property

```python
calendar_id
```

        Resolved trading calendar identifier, separate from its declaration.

            test_indices_

      property

```python
test_indices_
```

        Held-out test indices (populated after split() is called).
Returns
ndarray
    Indices reserved for the held-out test period.
Raises
ValueError
    If no held-out test is configured or split() hasn't been called.
Examples

cv = WalkForwardCV(n_splits=5, test_period="52D")
for train_idx, val_idx in cv.split(X):
...     pass  # Training loop
Now test_indices_ is available
final_score = model.score(X.iloc[cv.test_indices_], y.iloc[cv.test_indices_])

            fold_summary_

      property

```python
fold_summary_
```

        Per-fold summary of train/val boundaries, sizes, and buffer gaps.
Available after split() has been fully consumed (all folds yielded).
Returns
pd.DataFrame
    One row per fold with columns: fold, train_start, train_end,
    val_start, val_end, train_rows, val_rows, train_timestamps,
    val_timestamps, train_span, val_span, buffer_gap_timestamps,
    buffer_gap_duration.
Raises
ValueError
    If split() has not been called yet.
Examples

cv = WalkForwardCV(n_splits=5, label_horizon=21)
for train_idx, val_idx in cv.split(X):
...     pass
print(cv.fold_summary_)
cv.fold_summary_to_csv("folds.csv")

            fold_summary_to_csv

```python
fold_summary_to_csv(path)
```

        Write fold summary to CSV for verification.
Parameters
path : str
    Output CSV file path.

              Source code in src/ml4t/diagnostic/splitters/walk_forward.py
```python
486
487
488
489
490
491
492
493
494
495
```
```python
def fold_summary_to_csv(self, path: str) -> None:
    """Write fold summary to CSV for verification.

    Parameters
    ----------
    path : str
        Output CSV file path.
    """
    self.fold_summary_.to_csv(path, index=False)
    logger.info("Fold summary written to %s", path)
```

            get_n_splits

```python
get_n_splits(X=None, y=None, groups=None)
```

        Get number of splits.
Parameters
X : array-like, optional
    Always ignored, exists for compatibility.

  array-like, optional
  Always ignored, exists for compatibility.

  array-like, optional
  Always ignored, exists for compatibility.
        Returns:
n_splits : int
    Number of splits.

              Source code in src/ml4t/diagnostic/splitters/walk_forward.py
```python
625
626
627
628
629
630
631
632
633
634
635
636
637
638
639
640
641
642
643
644
645
646
647
648
649
650
```
```python
def get_n_splits(
    self,
    X: pl.DataFrame | pd.DataFrame | NDArray[Any] | None = None,
    y: pl.Series | pd.Series | NDArray[Any] | None = None,
    groups: pl.Series | pd.Series | NDArray[Any] | None = None,
) -> int:
    """Get number of splits.

    Parameters
    ----------
    X : array-like, optional
        Always ignored, exists for compatibility.

    y : array-like, optional
        Always ignored, exists for compatibility.

    groups : array-like, optional
        Always ignored, exists for compatibility.

    Returns:
    -------
    n_splits : int
        Number of splits.
    """
    del X, y, groups  # Unused, for sklearn compatibility
    return self.n_splits
```

            split

```python
split(X, y=None, groups=None)
```

        Generate train/validation indices for walk-forward splits.
When a held-out test period is configured (test_period or test_start),
this method yields train/validation splits for cross-validation, and
the held-out test indices are accessible via test_indices_ property.
Parameters
X : array-like of shape (n_samples, n_features)
    Training data.

  array-like of shape (n_samples,), optional
  Target variable.

  array-like of shape (n_samples,), optional
  Group labels for samples.
        Yields:
train : ndarray
    Training set indices for this split.

  ndarray
  Validation set indices for this split (or test if no held-out test).
        Notes
When using held-out test mode with fold_direction="backward":
```python
[train1][val1][train2][val2][train3][val3] | [HELD-OUT TEST]
        ←     ←     ←     ←     ←     ←     test_start
```

Validation folds are constructed backward from the test boundary, then
yielded in chronological order. This keeps all validation before the
held-out test while fold numbers increase with time.

              Source code in src/ml4t/diagnostic/splitters/walk_forward.py
```python
652
653
654
655
656
657
658
659
660
661
662
663
664
665
666
667
668
669
670
671
672
673
674
675
676
677
678
679
680
681
682
683
684
685
686
687
688
689
690
691
692
693
694
695
696
697
698
699
700
701
702
703
704
705
706
707
708
709
710
711
712
713
714
715
716
717
718
719
720
721
722
723
724
725
726
727
728
729
730
731
732
733
734
735
736
737
738
739
740
741
742
743
744
745
746
747
```
```python
def split(
    self,
    X: pl.DataFrame | pd.DataFrame | NDArray[Any],
    y: pl.Series | pd.Series | NDArray[Any] | None = None,
    groups: pl.Series | pd.Series | NDArray[Any] | None = None,
) -> Generator[tuple[NDArray[np.intp], NDArray[np.intp]], None, None]:
    """Generate train/validation indices for walk-forward splits.

    When a held-out test period is configured (test_period or test_start),
    this method yields train/validation splits for cross-validation, and
    the held-out test indices are accessible via test_indices_ property.

    Parameters
    ----------
    X : array-like of shape (n_samples, n_features)
        Training data.

    y : array-like of shape (n_samples,), optional
        Target variable.

    groups : array-like of shape (n_samples,), optional
        Group labels for samples.

    Yields:
    ------
    train : ndarray
        Training set indices for this split.

    val : ndarray
        Validation set indices for this split (or test if no held-out test).

    Notes
    -----
    When using held-out test mode with fold_direction="backward":

    ```
    [train1][val1][train2][val2][train3][val3] | [HELD-OUT TEST]
            ←     ←     ←     ←     ←     ←     test_start
    ```

    Validation folds are constructed backward from the test boundary, then
    yielded in chronological order. This keeps all validation before the
    held-out test while fold numbers increase with time.
    """
    # Validate inputs and get sample count
    n_samples = self._validate_data(X, y, groups)

    # Validate session alignment if enabled
    self._validate_session_alignment(X, self.align_to_sessions, self.session_col)

    # Extract timestamps for held-out test computation
    timestamps = self._extract_timestamps(X, self.timestamp_col)

    # Initialize fold summary tracking
    self._fold_records: list[dict[str, Any]] = []
    self._split_timestamps = timestamps

    # Select the appropriate splitting generator
    if self._has_held_out_test():
        test_start_idx, test_end_idx = self._compute_test_period(n_samples, timestamps)
        self._test_start_idx = test_start_idx
        self._test_end_idx = test_end_idx
        self._test_indices = np.arange(test_start_idx, test_end_idx, dtype=np.intp)

        if self.fold_direction == "backward":
            inner = self._split_backward(X, y, groups, n_samples, test_start_idx, timestamps)
        else:
            inner = self._split_forward_with_test(
                X, y, groups, n_samples, test_start_idx, timestamps
            )
    else:
        self._test_indices = None
        self._test_start_idx = None
        self._test_end_idx = None

        has_timestamps = self._extract_timestamps(X, self.timestamp_col) is not None
        if self._should_use_calendar_splitting() and has_timestamps:
            if self.align_to_sessions:
                warnings.warn(
                    "align_to_sessions=True is deprecated when calendar is active. "
                    "Calendar-first splitting subsumes session alignment.",
                    DeprecationWarning,
                    stacklevel=2,
                )
            inner = self._split_by_calendar(X, y, groups, n_samples)
        elif self.align_to_sessions:
            inner = self._split_by_sessions(
                cast(pl.DataFrame | pd.DataFrame, X), y, groups, n_samples
            )
        else:
            inner = self._split_by_samples(X, y, groups, n_samples)

    # Yield from inner generator while recording fold metadata
    for fold_i, (train_idx, val_idx) in enumerate(inner):
        self._record_fold(fold_i, train_idx, val_idx, timestamps)
        yield train_idx, val_idx
```

            WalkForwardConfig

              Bases: SplitterConfig

        Configuration for Walk-Forward Cross-Validation.
Walk-forward validation is the standard approach for time-series backtesting,
where the model is trained on historical data and tested on future periods.
Attributes
test_size : int | float | str | None
    Size of validation folds. Alias: val_size.
    - int: Number of samples (or sessions if align_to_sessions=True)
    - float: Proportion of dataset (0.0 to 1.0)
    - str: Time-based ('4W', '3M') - NOT supported with align_to_sessions=True
    - None: Auto-calculated to maintain equal test set sizes
train_size : int | float | str | None
    Training set size specification (same format as test_size).
    If None, uses expanding window (all data before test set).
step_size : int | None
    Step size between consecutive splits:
    - int: Number of samples (or sessions if align_to_sessions=True)
    - None: Defaults to test_size (non-overlapping test sets)
test_period : int | str | None
    Held-out test period specification (reserves most recent data for final evaluation):
    - int: Number of trading days (requires calendar_id)
    - str: Time-based ('52D', '4W')
    - None: No held-out test period (default, legacy behavior)
test_start : date | str | None
    Explicit start date for held-out test period. Mutually exclusive with test_period.
    Accepts date object or ISO format string ('2024-01-01').
    Alias: holdout_start.
test_end : date | str | None
    Explicit end date for held-out test period. Default: end of data.
    Accepts date object or ISO format string ('2024-12-31').
    Alias: holdout_end.
fold_direction : Literal["forward", "backward"]
    Direction of validation folds:
    - "forward": Traditional walk-forward (folds step forward in time)
    - "backward": Folds step backward from held-out test boundary
calendar : str | None
    Trading calendar for trading-day-aware gap calculations.
    Examples: "NYSE", "CME_Equity", "LSE"
    Required when label_horizon is int and you want trading-day interpretation.
    calendar_id remains a supported input and property alias.

            val_size

      property

```python
val_size
```

        Alias for test_size.

            holdout_start

      property

```python
holdout_start
```

        Alias for test_start.

            holdout_end

      property

```python
holdout_end
```

        Alias for test_end.

            validate_size_with_sessions

      classmethod

```python
validate_size_with_sessions(v, info)
```

        Validate that time-based sizes are not used with session alignment.

              Source code in src/ml4t/diagnostic/splitters/config.py
```python
465
466
467
468
469
470
471
472
473
474
475
476
477
478
479
480
```
```python
@field_validator("test_size", "train_size")
@classmethod
def validate_size_with_sessions(
    cls, v: int | float | str | None, info
) -> int | float | str | None:
    """Validate that time-based sizes are not used with session alignment."""
    if v is None:
        return v

    align_to_sessions = info.data.get("align_to_sessions", False)
    if align_to_sessions and isinstance(v, str):
        raise ValueError(
            f"align_to_sessions=True does not support time-based size specifications. "
            f"Use integer (number of sessions) or float (proportion). Got: {v!r}"
        )
    return v
```

            validate_test_dates

      classmethod

```python
validate_test_dates(v)
```

        Convert string dates to date objects.

              Source code in src/ml4t/diagnostic/splitters/config.py
```python
482
483
484
485
486
487
488
489
490
491
492
493
494
495
496
497
```
```python
@field_validator("test_start", "test_end")
@classmethod
def validate_test_dates(cls, v: date | str | None) -> date | None:
    """Convert string dates to date objects."""
    if v is None:
        return v
    if isinstance(v, date):
        return v
    if isinstance(v, str):
        try:
            return date.fromisoformat(v)
        except ValueError as e:
            raise ValueError(
                f"Could not parse date string '{v}'. Use ISO format: 'YYYY-MM-DD'"
            ) from e
    raise ValueError(f"test_start/test_end must be date or ISO string, got {type(v)}")
```

            validate_test_period

      classmethod

```python
validate_test_period(v, info)
```

        Validate test_period specification.

              Source code in src/ml4t/diagnostic/splitters/config.py
```python
499
500
501
502
503
504
505
506
507
508
509
510
511
512
513
514
515
516
517
518
519
520
521
522
523
524
```
```python
@field_validator("test_period")
@classmethod
def validate_test_period(cls, v: int | str | None, info) -> int | str | None:
    """Validate test_period specification."""
    if v is None:
        return v

    if isinstance(v, int):
        if v <= 0:
            raise ValueError("test_period must be a positive integer (trading days)")
        return v

    if isinstance(v, str):
        # Validate time-based format (e.g., "52D", "4W")
        import pandas as pd

        try:
            pd.Timedelta(v)
        except Exception as e:
            raise ValueError(
                f"Could not parse test_period string '{v}' as Timedelta. "
                f"Use formats like '52D', '4W', '3M'. Error: {e}"
            ) from e
        return v

    raise ValueError(f"test_period must be int or str, got {type(v)}")
```

            validate_calendar_and_sessions

```python
validate_calendar_and_sessions()
```

        Warn when align_to_sessions is used alongside calendar_id.

              Source code in src/ml4t/diagnostic/splitters/config.py
```python
526
527
528
529
530
531
532
533
534
535
536
537
```
```python
@model_validator(mode="after")
def validate_calendar_and_sessions(self) -> WalkForwardConfig:
    """Warn when align_to_sessions is used alongside calendar_id."""
    if self.align_to_sessions and self.calendar_id is not None:
        warnings.warn(
            "align_to_sessions=True is deprecated when calendar_id is set. "
            "Calendar-first splitting subsumes session alignment. "
            "Remove align_to_sessions=True to silence this warning.",
            DeprecationWarning,
            stacklevel=2,
        )
    return self
```

            validate_held_out_test_config

```python
validate_held_out_test_config()
```

        Validate held-out test configuration consistency.

              Source code in src/ml4t/diagnostic/splitters/config.py
```python
539
540
541
542
543
544
545
546
547
548
549
550
551
552
553
554
555
556
```
```python
@model_validator(mode="after")
def validate_held_out_test_config(self) -> WalkForwardConfig:
    """Validate held-out test configuration consistency."""
    # test_period and test_start are mutually exclusive
    if self.test_period is not None and self.test_start is not None:
        raise ValueError(
            "Cannot specify both 'test_period' and 'test_start'. "
            "'test_period' reserves most recent data, "
            "'test_start' specifies an explicit date range."
        )

    # test_end without test_start or test_period is invalid
    if self.test_end is not None and self.test_start is None and self.test_period is None:
        raise ValueError(
            "'test_end' requires either 'test_period' or 'test_start' to define the held-out test."
        )

    return self
```

            SplitterConfig

              Bases: BaseConfig

        Base configuration for all cross-validation splitters.
All splitter configs inherit from this class to ensure consistent
serialization, validation, and reproducibility.
Attributes
n_splits : int
    Number of cross-validation folds.

  int or pd.Timedelta
  Gap between train_end and val_start sized to the label horizon.
Removes training samples whose prediction targets overlap with
validation/test data ("label buffer").
Example: If predicting 5-day forward returns, a training sample at day 95
has a label computed from days 95-100. If the test set starts at day 98,
this training sample's label "sees" test data, creating leakage.
Setting label_horizon=5 removes training samples from days 93-97.
Aliases: label_buffer is accepted as an equivalent input name.

  int or pd.Timedelta or None
  Buffer zone after test periods where training samples are also excluded
("feature buffer"). Prevents autocorrelation leakage in combinatorial CV
where training data can follow test data chronologically.
For standard walk-forward CV (training always before test), this has no effect.
Aliases: feature_buffer is accepted as an equivalent input name.

  bool
  If True, fold boundaries are aligned to trading session boundaries.
Requires 'session_date' column in data (from ml4t.data.sessions.SessionAssigner).

  str
  Column name containing session identifiers.
Default: 'session_date' (standard qdata column name).

  bool
  If True, ensures no overlap between train/test group identifiers.
Useful for multi-asset validation to prevent data leakage.

            calendar_id

      property
      writable

```python
calendar_id
```

        Compatibility alias for the canonical calendar declaration.

            label_buffer

      property

```python
label_buffer
```

        Alias for label_horizon (preferred name).

            feature_buffer

      property

```python
feature_buffer
```

        Alias for embargo_td (preferred name).

            validate_label_horizon

      classmethod

```python
validate_label_horizon(v)
```

        Validate label_horizon is either int >= 0 or a timedelta-like object.

              Source code in src/ml4t/diagnostic/splitters/config.py
```python
265
266
267
268
269
270
271
272
273
274
275
276
277
278
279
280
281
282
283
284
285
286
287
288
289
290
291
```
```python
@field_validator("label_horizon")
@classmethod
def validate_label_horizon(cls, v: Any) -> Any:
    """Validate label_horizon is either int >= 0 or a timedelta-like object."""
    if isinstance(v, int):
        if v < 0:
            raise ValueError("label_horizon must be greater than or equal to 0")
        return v
    # Allow timedelta-like objects (pd.Timedelta, datetime.timedelta)
    if hasattr(v, "total_seconds"):
        return v
    # Handle ISO 8601 duration strings from JSON serialization
    if isinstance(v, str):
        import pandas as pd

        if match := MONTH_HORIZON_PATTERN.fullmatch(v):
            return pd.Timedelta(days=int(match.group(1)) * 30)
        try:
            return pd.Timedelta(v)
        except Exception as e:
            raise ValueError(  # noqa: B904
                f"Could not parse label_horizon/label_buffer string '{v}' as Timedelta. "
                "Expected fixed durations such as '5D', '1W', or '8h', or the "
                "30-day calendar-month approximation '1M'/'P1M'. "
                f"Use '30D' when an explicit fixed duration is clearer. Error: {e}"
            )
    raise ValueError(f"label_horizon must be int >= 0 or timedelta-like object, got {type(v)}")
```

            validate_embargo_td

      classmethod

```python
validate_embargo_td(v)
```

        Validate embargo_td is either None, int >= 0, or a timedelta-like object.

              Source code in src/ml4t/diagnostic/splitters/config.py
```python
293
294
295
296
297
298
299
300
301
302
303
304
305
306
307
308
309
310
311
312
313
314
315
316
317
318
319
```
```python
@field_validator("embargo_td")
@classmethod
def validate_embargo_td(cls, v: Any) -> Any:
    """Validate embargo_td is either None, int >= 0, or a timedelta-like object."""
    if v is None:
        return v
    if isinstance(v, int):
        if v < 0:
            raise ValueError("embargo_td must be greater than or equal to 0")
        return v
    # Allow timedelta-like objects (pd.Timedelta, datetime.timedelta)
    if hasattr(v, "total_seconds"):
        return v
    # Handle ISO 8601 duration strings from JSON serialization
    if isinstance(v, str):
        import pandas as pd

        try:
            return pd.Timedelta(v)
        except Exception as e:
            raise ValueError(  # noqa: B904
                f"Could not parse embargo_td/feature_buffer string '{v}' as Timedelta. "
                f"Expected formats: '5D', '1W', '0D'. Error: {e}"
            )
    raise ValueError(
        f"embargo_td must be None, int >= 0, or timedelta-like object, got {type(v)}"
    )
```

            save_config

```python
save_config(config, filepath)
```

        Save splitter configuration to disk.
This is a convenience wrapper around config.to_json() for consistency
with the persistence API.
Parameters
config : SplitterConfig
    Configuration object to save.
filepath : str or Path
    Path to save configuration (JSON format).
Examples

from ml4t.diagnostic.splitters.config import WalkForwardConfig
config = WalkForwardConfig(n_splits=5, test_size=100)
save_config(config, "cv_config.json")

              Source code in src/ml4t/diagnostic/splitters/persistence.py
```python
174
175
176
177
178
179
180
181
182
183
184
185
186
187
188
189
190
191
192
193
194
195
196
197
```
```python
def save_config(
    config: Any,  # SplitterConfig or subclass
    filepath: str | Path,
) -> None:
    """Save splitter configuration to disk.

    This is a convenience wrapper around config.to_json() for consistency
    with the persistence API.

    Parameters
    ----------
    config : SplitterConfig
        Configuration object to save.
    filepath : str or Path
        Path to save configuration (JSON format).

    Examples
    --------
    >>> from ml4t.diagnostic.splitters.config import WalkForwardConfig
    >>> config = WalkForwardConfig(n_splits=5, test_size=100)
    >>> save_config(config, "cv_config.json")
    """
    filepath = Path(filepath)
    config.to_json(filepath)
```

            load_config

```python
load_config(filepath, config_class)
```

        Load splitter configuration from disk.
This is a convenience wrapper around config_class.from_json() for consistency
with the persistence API.
Parameters
filepath : str or Path
    Path to saved configuration (JSON format).
config_class : type
    Configuration class to instantiate (e.g., WalkForwardConfig).
Returns
config : SplitterConfig
    Loaded configuration object.
Examples

from ml4t.diagnostic.splitters.config import WalkForwardConfig
config = load_config("cv_config.json", WalkForwardConfig)
print(config.n_splits)

              Source code in src/ml4t/diagnostic/splitters/persistence.py
```python
200
201
202
203
204
205
206
207
208
209
210
211
212
213
214
215
216
217
218
219
220
221
222
223
224
225
226
227
228
```
```python
def load_config(
    filepath: str | Path,
    config_class: type[BaseConfig],
) -> BaseConfig:
    """Load splitter configuration from disk.

    This is a convenience wrapper around config_class.from_json() for consistency
    with the persistence API.

    Parameters
    ----------
    filepath : str or Path
        Path to saved configuration (JSON format).
    config_class : type
        Configuration class to instantiate (e.g., WalkForwardConfig).

    Returns
    -------
    config : SplitterConfig
        Loaded configuration object.

    Examples
    --------
    >>> from ml4t.diagnostic.splitters.config import WalkForwardConfig
    >>> config = load_config("cv_config.json", WalkForwardConfig)
    >>> print(config.n_splits)
    """
    filepath = Path(filepath)
    return config_class.from_json(filepath)
```

            save_folds

```python
save_folds(
    folds,
    X,
    filepath,
    *,
    metadata=None,
    include_timestamps=True,
)
```

        Save cross-validation folds to disk.
Parameters
folds : list[tuple[NDArray, NDArray]]
    List of (train_indices, test_indices) tuples from CV splitter.
X : array-like or DataFrame
    Original data used for splitting (for timestamp extraction if DataFrame).
filepath : str or Path
    Path to save fold configuration (JSON format).
metadata : dict, optional
    Additional metadata to store (e.g., splitter config, data info).
include_timestamps : bool, default=True
    If True and X is a DataFrame with DatetimeIndex, save timestamps
    alongside indices for better human readability.
Examples

from ml4t.diagnostic.splitters import WalkForwardCV
cv = WalkForwardCV(n_splits=5, test_size=100)
folds = list(cv.split(X))
save_folds(folds, X, "cv_folds.json", metadata={"n_splits": 5})

              Source code in src/ml4t/diagnostic/splitters/persistence.py
```python
 38
 39
 40
 41
 42
 43
 44
 45
 46
 47
 48
 49
 50
 51
 52
 53
 54
 55
 56
 57
 58
 59
 60
 61
 62
 63
 64
 65
 66
 67
 68
 69
 70
 71
 72
 73
 74
 75
 76
 77
 78
 79
 80
 81
 82
 83
 84
 85
 86
 87
 88
 89
 90
 91
 92
 93
 94
 95
 96
 97
 98
 99
100
101
102
103
104
105
106
107
108
109
110
111
112
113
114
115
116
117
118
119
120
121
122
123
124
```
```python
def save_folds(
    folds: list[tuple[NDArray[np.int_], NDArray[np.int_]]],
    X: NDArray[np.floating] | pd.DataFrame | pl.DataFrame,
    filepath: str | Path,
    *,
    metadata: dict[str, Any] | None = None,
    include_timestamps: bool = True,
) -> None:
    """Save cross-validation folds to disk.

    Parameters
    ----------
    folds : list[tuple[NDArray, NDArray]]
        List of (train_indices, test_indices) tuples from CV splitter.
    X : array-like or DataFrame
        Original data used for splitting (for timestamp extraction if DataFrame).
    filepath : str or Path
        Path to save fold configuration (JSON format).
    metadata : dict, optional
        Additional metadata to store (e.g., splitter config, data info).
    include_timestamps : bool, default=True
        If True and X is a DataFrame with DatetimeIndex, save timestamps
        alongside indices for better human readability.

    Examples
    --------
    >>> from ml4t.diagnostic.splitters import WalkForwardCV
    >>> cv = WalkForwardCV(n_splits=5, test_size=100)
    >>> folds = list(cv.split(X))
    >>> save_folds(folds, X, "cv_folds.json", metadata={"n_splits": 5})
    """
    filepath = Path(filepath)

    # Extract timestamps if available
    timestamps = None
    if include_timestamps and isinstance(X, pd.DataFrame | pd.Series):
        if isinstance(X.index, pd.DatetimeIndex):
            timestamps = X.index.astype(str).tolist()
    elif include_timestamps and isinstance(X, pl.DataFrame):
        # Polars doesn't have index, check if first column is datetime
        first_col = X.columns[0]
        if X[first_col].dtype == pl.Datetime:
            timestamps = X[first_col].cast(pl.Utf8).to_list()

    # Build fold data structure
    fold_data: dict[str, Any] = {
        "version": "1.0",
        "n_folds": len(folds),
        "n_samples": len(X),
        "folds": [],
        "metadata": metadata or {},
    }

    if timestamps:
        fold_data["timestamps"] = timestamps

    for fold_idx, (train_idx, test_idx) in enumerate(folds):
        fold_info = {
            "fold_id": fold_idx,
            "train_indices": train_idx.tolist(),
            "test_indices": test_idx.tolist(),
            "train_size": len(train_idx),
            "test_size": len(test_idx),
        }

        # Add timestamp ranges if available (handle empty folds)
        if timestamps:
            if len(train_idx) > 0:
                fold_info["train_start"] = timestamps[train_idx[0]]
                fold_info["train_end"] = timestamps[train_idx[-1]]
            else:
                fold_info["train_start"] = None
                fold_info["train_end"] = None

            if len(test_idx) > 0:
                fold_info["test_start"] = timestamps[test_idx[0]]
                fold_info["test_end"] = timestamps[test_idx[-1]]
            else:
                fold_info["test_start"] = None
                fold_info["test_end"] = None

        fold_data["folds"].append(fold_info)

    # Save to JSON
    filepath.parent.mkdir(parents=True, exist_ok=True)
    with filepath.open("w", encoding="utf-8") as f:
        json.dump(fold_data, f, indent=2)
```

            load_folds

```python
load_folds(filepath)
```

        Load cross-validation folds from disk.
Parameters
filepath : str or Path
    Path to saved fold configuration (JSON format).
Returns
folds : list[tuple[NDArray, NDArray]]
    List of (train_indices, test_indices) tuples.
metadata : dict
    Metadata dictionary stored with folds.
Examples

folds, metadata = load_folds("cv_folds.json")
print(f"Loaded {len(folds)} folds")
print(f"Metadata: {metadata}")

              Source code in src/ml4t/diagnostic/splitters/persistence.py
```python
127
128
129
130
131
132
133
134
135
136
137
138
139
140
141
142
143
144
145
146
147
148
149
150
151
152
153
154
155
156
157
158
159
160
161
162
163
164
165
166
167
168
169
170
171
```
```python
def load_folds(
    filepath: str | Path,
) -> tuple[list[tuple[NDArray[np.int_], NDArray[np.int_]]], dict[str, Any]]:
    """Load cross-validation folds from disk.

    Parameters
    ----------
    filepath : str or Path
        Path to saved fold configuration (JSON format).

    Returns
    -------
    folds : list[tuple[NDArray, NDArray]]
        List of (train_indices, test_indices) tuples.
    metadata : dict
        Metadata dictionary stored with folds.

    Examples
    --------
    >>> folds, metadata = load_folds("cv_folds.json")
    >>> print(f"Loaded {len(folds)} folds")
    >>> print(f"Metadata: {metadata}")
    """
    filepath = Path(filepath)

    if not filepath.exists():
        raise FileNotFoundError(f"Fold file not found: {filepath}")

    with filepath.open("r", encoding="utf-8") as f:
        fold_data = json.load(f)

    # Validate version
    if fold_data.get("version") != "1.0":
        raise ValueError(f"Unsupported fold file version: {fold_data.get('version')}")

    # Reconstruct folds
    folds = []
    for fold_info in fold_data["folds"]:
        train_idx = np.array(fold_info["train_indices"], dtype=np.int_)
        test_idx = np.array(fold_info["test_indices"], dtype=np.int_)
        folds.append((train_idx, test_idx))

    metadata = fold_data.get("metadata", {})

    return folds, metadata
```

            verify_folds

```python
verify_folds(folds, n_samples)
```

        Verify fold integrity and compute statistics.
Parameters
folds : list[tuple[NDArray, NDArray]]
    List of (train_indices, test_indices) tuples.
n_samples : int
    Total number of samples in dataset.
Returns
stats : dict
    Dictionary containing fold statistics and validation results.
Examples

folds, _ = load_folds("cv_folds.json")
stats = verify_folds(folds, n_samples=1000)
print(f"Valid: {stats['valid']}")
print(f"Coverage: {stats['coverage']:.1%}")

              Source code in src/ml4t/diagnostic/splitters/persistence.py
```python
231
232
233
234
235
236
237
238
239
240
241
242
243
244
245
246
247
248
249
250
251
252
253
254
255
256
257
258
259
260
261
262
263
264
265
266
267
268
269
270
271
272
273
274
275
276
277
278
279
280
281
282
283
284
285
286
287
288
289
290
291
292
293
294
295
296
297
298
299
300
301
302
303
304
305
306
307
```
```python
def verify_folds(
    folds: list[tuple[NDArray[np.int_], NDArray[np.int_]]],
    n_samples: int,
) -> dict[str, Any]:
    """Verify fold integrity and compute statistics.

    Parameters
    ----------
    folds : list[tuple[NDArray, NDArray]]
        List of (train_indices, test_indices) tuples.
    n_samples : int
        Total number of samples in dataset.

    Returns
    -------
    stats : dict
        Dictionary containing fold statistics and validation results.

    Examples
    --------
    >>> folds, _ = load_folds("cv_folds.json")
    >>> stats = verify_folds(folds, n_samples=1000)
    >>> print(f"Valid: {stats['valid']}")
    >>> print(f"Coverage: {stats['coverage']:.1%}")
    """
    stats: dict[str, Any] = {
        "valid": True,
        "errors": [],
        "n_folds": len(folds),
        "n_samples": n_samples,
        "train_sizes": [],
        "test_sizes": [],
    }

    all_train_indices: set[int] = set()
    all_test_indices: set[int] = set()

    for fold_idx, (train_idx, test_idx) in enumerate(folds):
        stats["train_sizes"].append(len(train_idx))
        stats["test_sizes"].append(len(test_idx))

        # Check for index overlap within fold
        overlap = set(train_idx) & set(test_idx)
        if overlap:
            stats["valid"] = False
            stats["errors"].append(
                f"Fold {fold_idx}: {len(overlap)} overlapping indices between train and test"
            )

        # Check for out-of-range indices
        if np.any(train_idx < 0) or np.any(train_idx >= n_samples):
            stats["valid"] = False
            stats["errors"].append(f"Fold {fold_idx}: Train indices out of range")

        if np.any(test_idx < 0) or np.any(test_idx >= n_samples):
            stats["valid"] = False
            stats["errors"].append(f"Fold {fold_idx}: Test indices out of range")

        all_train_indices.update(train_idx)
        all_test_indices.update(test_idx)

    # Compute coverage statistics
    all_indices = all_train_indices | all_test_indices
    stats["coverage"] = len(all_indices) / n_samples
    stats["train_coverage"] = len(all_train_indices) / n_samples
    stats["test_coverage"] = len(all_test_indices) / n_samples

    # Compute size statistics
    if stats["train_sizes"]:
        train_sizes: list[int] = stats["train_sizes"]
        test_sizes: list[int] = stats["test_sizes"]
        stats["avg_train_size"] = np.mean(train_sizes)
        stats["std_train_size"] = np.std(train_sizes)
        stats["avg_test_size"] = np.mean(test_sizes)
        stats["std_test_size"] = np.std(test_sizes)

    return stats
```

Evaluation Workflows
These workflows live under ml4t.diagnostic.evaluation:

Area
Objects

Generic orchestration
Evaluator, EvaluationResult, ValidatedCrossValidation

Feature and signal diagnostics
FeatureDiagnostics, MultiSignalAnalysis, analyze_ml_importance, compute_ic_hac_stats

Portfolio and backtest evaluation
PortfolioAnalysis, factor attribution helpers

Trade diagnostics
TradeAnalysis, TradeShapAnalyzer, TradeShapResult

Event and barrier workflows
EventStudyAnalysis, BarrierAnalysis

For complete signed holdings on exact observed keys, see
prepared holdings.
Optional sector_mapping adds sector aggregates
without dropping unknown classifications or merging account cash with sector names.
The result also provides top holdings and signed weight summaries
over the supplied observations.
Calendar/session ingestion and full Pyfolio reporting remain separate work.

            compute_holdings_analysis

```python
compute_holdings_analysis(
    valuations=None,
    *,
    complete_snapshots=None,
    snapshot_kind=None,
    sector_mapping=None,
)
```

        Analyze complete holdings on exact supplied return observation keys.
Positions are signed market values in long date/asset/value format or
wide string asset columns. Pandas DatetimeIndex labels are retained.
Valuations supply date and optional reported equity/cash, in the same
currency as holdings. Missing NAV leaves NAV ratios unavailable; NAV is
never inferred from cash plus holdings. Missing position marks fail.
Explicit completeness declares absent assets zero within a snapshot;
every observation still requires a dated snapshot. No calendar grouping,
forward fill, intraday reconstruction or instrument valuation is done.
Snapshot kind is caller-declared provenance, not an inferred schedule.
The result and its tables are independent of inputs and previous calls.
Optional sector_mapping accepts a static mapping/Series or asset/sector
table with optional exact date keys. Unknown labels remain a null-sector
group. Dated labels are not filled between observations. Account cash
stays in timeline, separate from any sector literally named "cash".

              Source code in src/ml4t/diagnostic/evaluation/portfolio_analysis/analysis.py
```python
563
564
565
566
567
568
569
570
571
572
573
574
575
576
577
578
579
580
581
582
583
584
585
586
587
588
589
590
591
592
593
594
595
596
597
598
599
600
601
602
603
604
605
606
607
608
609
610
611
612
613
614
615
616
617
618
619
620
```
```python
def compute_holdings_analysis(
    self,
    valuations: DataFrameLike | None = None,
    *,
    complete_snapshots: bool | None = None,
    snapshot_kind: Literal["observed", "end_of_day", "intraday"] | None = None,
    sector_mapping: SectorMapping | None = None,
) -> HoldingsAnalysisResult:
    """Analyze complete holdings on exact supplied return observation keys.

    Positions are signed market values in long date/asset/value format or
    wide string asset columns. Pandas DatetimeIndex labels are retained.
    Valuations supply date and optional reported equity/cash, in the same
    currency as holdings. Missing NAV leaves NAV ratios unavailable; NAV is
    never inferred from cash plus holdings. Missing position marks fail.

    Explicit completeness declares absent assets zero within a snapshot;
    every observation still requires a dated snapshot. No calendar grouping,
    forward fill, intraday reconstruction or instrument valuation is done.
    Snapshot kind is caller-declared provenance, not an inferred schedule.
    The result and its tables are independent of inputs and previous calls.

    Optional sector_mapping accepts a static mapping/Series or asset/sector
    table with optional exact date keys. Unknown labels remain a null-sector
    group. Dated labels are not filled between observations. Account cash
    stays in timeline, separate from any sector literally named "cash".
    """
    self.require_dates()
    if self._positions is None:
        raise ValueError("positions are required for holdings analysis")
    metadata = self._input_data.metadata if self._input_data is not None else {}
    if complete_snapshots is None:
        complete_snapshots = metadata.get("complete_snapshots", False)
    if snapshot_kind is None:
        snapshot_kind = metadata.get("snapshot_kind", "observed")
    if valuations is None:
        valuations = self._input_data.valuations if self._input_data is not None else None
        if valuations is not None:
            from ml4t.diagnostic.utils.validation import _align_datetime_key_resolution

            valuations, keys = _align_datetime_key_resolution(
                valuations, pl.DataFrame({"date": self._dates}), "date"
            )
            valuations = valuations.join(keys, on="date", how="semi").sort("date")
        else:
            valuations = pl.DataFrame({"date": self._dates})
    result = analyze_holdings(
        self._positions,
        valuations,
        self._dates,
        complete_snapshots=complete_snapshots,
        snapshot_kind=snapshot_kind,
    )
    if sector_mapping is not None:
        result.positions, result.sectors = analyze_sector_exposures(
            result.positions, result.timeline, sector_mapping
        )
    return result
```

            HoldingsAnalysisResult

      dataclass

```python
HoldingsAnalysisResult(
    positions,
    timeline,
    metrics,
    coverage,
    snapshot_kind,
    sectors=None,
    metadata=dict(),
)
```

        Owned raw holdings, account timeline and defined-only occupancy summary.
Short exposure is a positive magnitude; signed per-asset NAV weights remain
negative for shorts. Concentration uses absolute invested capital, excluding
cash. An all-cash observation has zero exposure but undefined concentration.
Counts and averages describe supplied observations, not inferred sessions.
Optional sectors contains asset-sector aggregates; null labels retain unknown
classifications. Account cash stays in timeline, outside the sector namespace.
A None sector table means not requested; a requested all-cash table is empty.
Optional metadata retains method/calendar provenance for independent-clock
consumers without implying return observations or continuous-time coverage.

            top_positions

```python
top_positions(top=10, *, side='absolute')
```

        Return asset/value extrema across supplied observations, excluding cash.
Long uses each asset's largest positive marked value; short uses its most
negative value. Absolute uses its largest magnitude, including explicitly
zero-only assets. No NAV normalization or time weighting is applied.
Ties sort by stable asset ID. Zero top returns a typed empty table.

              Source code in src/ml4t/diagnostic/evaluation/portfolio_analysis/holdings.py
```python
38
39
40
41
42
43
44
45
46
47
48
```
```python
def top_positions(
    self, top: int = 10, *, side: Literal["long", "short", "absolute"] = "absolute"
) -> pl.DataFrame:
    """Return asset/value extrema across supplied observations, excluding cash.

    Long uses each asset's largest positive marked value; short uses its most
    negative value. Absolute uses its largest magnitude, including explicitly
    zero-only assets. No NAV normalization or time weighting is applied.
    Ties sort by stable asset ID. Zero top returns a typed empty table.
    """
    return _top_position_extrema(self.positions, top, side=side)
```

Statistical Tests

            stats

        Statistical tests for financial ML evaluation.
This package implements advanced statistical tests used in ml4t-diagnostic's
Three-Tier Framework:
Multiple Testing Corrections:
- Deflated Sharpe Ratio (DSR) for selection bias correction
- Rademacher Anti-Serum (RAS) for correlation-aware multiple testing
- False Discovery Rate (FDR) and Family-Wise Error Rate (FWER) corrections
Time Series Inference:
- HAC-adjusted Information Coefficient for autocorrelated data
- Stationary bootstrap for temporal dependence preservation
Strategy Comparison:
- White's Reality Check for multiple strategy comparison
- Probability of Backtest Overfitting (PBO)
All tests are implemented with:
- Mathematical correctness validated against academic references
- Proper handling of autocorrelation and heteroskedasticity
- Numerical stability for edge cases
- Support for both single and multiple hypothesis testing
Module Decomposition (v1.4+)
The stats package is organized into focused modules:
Sharpe Ratio Analysis:
- moments.py: Return statistics (Sharpe, skewness, kurtosis, autocorr)
- sharpe_inference.py: Variance estimation, expected max calculation
- effective_trials.py: Correlation-adjusted K_eff estimators for DSR
- minimum_track_record.py: Minimum Track Record Length
- backtest_overfitting.py: Probability of Backtest Overfitting
- deflated_sharpe_ratio.py: DSR/PSR orchestration layer (main entry points)
Other Statistical Tests:
- rademacher_adjustment.py: Rademacher complexity and RAS adjustments
- bootstrap.py: Stationary bootstrap methods
- hac_standard_errors.py: HAC-adjusted IC estimation
- false_discovery_rate.py: FDR and FWER corrections
- reality_check.py: White's Reality Check
All original imports are preserved for backward compatibility.

            hac_adjusted_ic

      module-attribute

```python
hac_adjusted_ic = robust_ic
```

            deflated_sharpe_ratio_from_statistics

```python
deflated_sharpe_ratio_from_statistics(
    observed_sharpe,
    n_samples,
    n_trials=1,
    variance_trials=0.0,
    benchmark_sharpe=0.0,
    skewness=0.0,
    excess_kurtosis=0.0,
    autocorrelation=0.0,
    confidence_level=0.95,
    frequency="daily",
    periods_per_year=None,
    *,
    effective_trials=None,
    correlation_method=None,
    min_k_eff=1.0,
)
```

        Compute DSR/PSR from pre-computed statistics.
Use this when you have already computed the required statistics.
For most users, deflated_sharpe_ratio() with raw returns is recommended.
Parameters
observed_sharpe : float
    Observed Sharpe ratio at native frequency.
n_samples : int
    Number of return observations (T).
n_trials : int, default 1
    Number of strategies tested (K).
variance_trials : float, default 0.0
    Cross-sectional variance of Sharpe ratios.
benchmark_sharpe : float, default 0.0
    Null hypothesis threshold.
skewness : float, default 0.0
    Return skewness.
excess_kurtosis : float, default 0.0
    Return excess kurtosis (Fisher, normal=0).
autocorrelation : float, default 0.0
    First-order autocorrelation.
confidence_level : float, default 0.95
    Confidence level for testing.
frequency : {"daily", "weekly", "monthly"}, default "daily"
    Return frequency.
periods_per_year : int, optional
    Periods per year.
effective_trials : float, optional
    Correlation-adjusted effective number of trials, K_eff.
correlation_method : {"effective_rank", "marchenko_pastur", "clustering"}, optional
    Metadata describing how effective_trials was estimated.
min_k_eff : float, default 1.0
    Lower bound applied to effective_trials before computing the
    expected-maximum Sharpe term. Ignored when raw n_trials is used.
Returns
DSRResult
    Same as deflated_sharpe_ratio().

              Source code in src/ml4t/diagnostic/evaluation/stats/deflated_sharpe_ratio.py
```python
548
549
550
551
552
553
554
555
556
557
558
559
560
561
562
563
564
565
566
567
568
569
570
571
572
573
574
575
576
577
578
579
580
581
582
583
584
585
586
587
588
589
590
591
592
593
594
595
596
597
598
599
600
601
602
603
604
605
606
607
608
609
610
611
612
613
614
615
616
617
618
619
620
621
622
623
624
625
626
627
628
629
630
631
632
633
634
635
636
637
638
639
640
641
642
643
644
645
646
647
648
649
650
651
652
653
654
655
656
657
658
659
660
661
662
663
664
665
666
667
668
669
670
671
672
673
674
675
676
677
678
679
680
681
682
683
684
685
686
687
688
689
690
691
692
693
694
695
696
697
698
699
700
```
```python
def deflated_sharpe_ratio_from_statistics(
    observed_sharpe: float,
    n_samples: int,
    n_trials: int = 1,
    variance_trials: float = 0.0,
    benchmark_sharpe: float = 0.0,
    skewness: float = 0.0,
    excess_kurtosis: float = 0.0,
    autocorrelation: float = 0.0,
    confidence_level: float = 0.95,
    frequency: Frequency = "daily",
    periods_per_year: int | None = None,
    *,
    effective_trials: float | None = None,
    correlation_method: EffectiveTrialsMethod | None = None,
    min_k_eff: float = 1.0,
) -> DSRResult:
    """Compute DSR/PSR from pre-computed statistics.

    Use this when you have already computed the required statistics.
    For most users, `deflated_sharpe_ratio()` with raw returns is recommended.

    Parameters
    ----------
    observed_sharpe : float
        Observed Sharpe ratio at native frequency.
    n_samples : int
        Number of return observations (T).
    n_trials : int, default 1
        Number of strategies tested (K).
    variance_trials : float, default 0.0
        Cross-sectional variance of Sharpe ratios.
    benchmark_sharpe : float, default 0.0
        Null hypothesis threshold.
    skewness : float, default 0.0
        Return skewness.
    excess_kurtosis : float, default 0.0
        Return excess kurtosis (Fisher, normal=0).
    autocorrelation : float, default 0.0
        First-order autocorrelation.
    confidence_level : float, default 0.95
        Confidence level for testing.
    frequency : {"daily", "weekly", "monthly"}, default "daily"
        Return frequency.
    periods_per_year : int, optional
        Periods per year.
    effective_trials : float, optional
        Correlation-adjusted effective number of trials, K_eff.
    correlation_method : {"effective_rank", "marchenko_pastur", "clustering"}, optional
        Metadata describing how ``effective_trials`` was estimated.
    min_k_eff : float, default 1.0
        Lower bound applied to ``effective_trials`` before computing the
        expected-maximum Sharpe term. Ignored when raw ``n_trials`` is used.

    Returns
    -------
    DSRResult
        Same as `deflated_sharpe_ratio()`.
    """
    # Validate inputs
    if n_samples < 1:
        raise ValueError("n_samples must be positive")
    if n_trials < 1:
        raise ValueError("n_trials must be positive")
    if n_trials > 1 and variance_trials <= 0:
        raise ValueError("variance_trials must be positive when n_trials > 1")
    if abs(autocorrelation) >= 1:
        raise ValueError("autocorrelation must be in (-1, 1)")
    if effective_trials is not None and effective_trials < 1:
        raise ValueError("effective_trials must be >= 1")
    if min_k_eff < 1:
        raise ValueError("min_k_eff must be >= 1")

    kurtosis = excess_kurtosis + 3.0

    if periods_per_year is None:
        periods_per_year = DEFAULT_PERIODS_PER_YEAR[frequency]

    annualization_factor = np.sqrt(periods_per_year)
    effective_k = (
        max(float(effective_trials), float(min_k_eff))
        if effective_trials is not None and n_trials > 1
        else effective_trials
    )
    trials_for_adjustment = effective_k if effective_k is not None else float(n_trials)

    # Expected max Sharpe
    expected_max = compute_expected_max_sharpe(trials_for_adjustment, variance_trials)
    adjusted_threshold = benchmark_sharpe + expected_max

    # Variance
    variance_sr = compute_sharpe_variance(
        sharpe=adjusted_threshold,
        n_samples=n_samples,
        skewness=skewness,
        kurtosis=kurtosis,
        autocorrelation=autocorrelation,
        n_trials=trials_for_adjustment,
    )
    std_sr = np.sqrt(variance_sr)

    # Z-score
    if std_sr > 0:
        z_score = (observed_sharpe - adjusted_threshold) / std_sr
    else:
        z_score = np.inf if observed_sharpe > adjusted_threshold else -np.inf

    probability = float(norm.cdf(z_score))
    p_value = float(norm.sf(z_score))
    is_significant = probability >= confidence_level

    sharpe_annualized = observed_sharpe * annualization_factor
    deflated = observed_sharpe - expected_max

    # MinTRL
    min_trl = _compute_min_trl_core(
        observed_sharpe=observed_sharpe,
        target_sharpe=benchmark_sharpe,
        confidence_level=confidence_level,
        skewness=skewness,
        kurtosis=kurtosis,
        autocorrelation=autocorrelation,
    )
    min_trl_years = min_trl / periods_per_year
    has_adequate = n_samples >= min_trl

    return DSRResult(
        probability=probability,
        is_significant=is_significant,
        z_score=float(z_score),
        p_value=p_value,
        sharpe_ratio=float(observed_sharpe),
        sharpe_ratio_annualized=float(sharpe_annualized),
        benchmark_sharpe=benchmark_sharpe,
        n_samples=n_samples,
        n_trials=n_trials,
        n_trials_raw=n_trials,
        n_trials_effective=float(effective_k) if effective_k is not None else None,
        correlation_method=correlation_method,
        min_k_eff=float(min_k_eff),
        frequency=frequency,
        periods_per_year=periods_per_year,
        skewness=float(skewness),
        excess_kurtosis=float(excess_kurtosis),
        autocorrelation=float(autocorrelation),
        expected_max_sharpe=float(expected_max),
        deflated_sharpe=float(deflated),
        variance_trials=float(variance_trials),
        min_trl=min_trl,
        min_trl_years=float(min_trl_years),
        has_adequate_sample=has_adequate,
        confidence_level=confidence_level,
    )
```

            compute_min_trl

```python
compute_min_trl(
    returns=None,
    observed_sharpe=None,
    target_sharpe=0.0,
    confidence_level=0.95,
    frequency="daily",
    periods_per_year=None,
    *,
    skewness=None,
    excess_kurtosis=None,
    autocorrelation=None,
)
```

        Compute Minimum Track Record Length (MinTRL).
MinTRL is the minimum number of observations required to reject the null
hypothesis (SR <= target) at the specified confidence level.
Parameters
returns : array-like, optional
    Return series. If provided, statistics are computed from it.
observed_sharpe : float, optional
    Observed Sharpe ratio. Required if returns not provided.
target_sharpe : float, default 0.0
    Null hypothesis threshold (SR₀).
confidence_level : float, default 0.95
    Required confidence level (1 - α).
frequency : {"daily", "weekly", "monthly"}, default "daily"
    Return frequency.
periods_per_year : int, optional
    Periods per year (for converting to calendar time).
skewness : float, optional
    Override computed skewness.
excess_kurtosis : float, optional
    Override computed excess kurtosis (Fisher convention, normal=0).
autocorrelation : float, optional
    Override computed autocorrelation.
Returns
MinTRLResult
    Results including min_trl, min_trl_years, and adequacy assessment.
    min_trl can be math.inf if observed SR <= target SR.
Examples
From returns:

result = compute_min_trl(daily_returns, frequency="daily")
print(f"Need {result.min_trl_years:.1f} years of data")

From statistics:

result = compute_min_trl(
...     observed_sharpe=0.5,
...     target_sharpe=0.0,
...     confidence_level=0.95,
...     skewness=-1.0,
...     excess_kurtosis=2.0,
...     autocorrelation=0.1,
... )

              Source code in src/ml4t/diagnostic/evaluation/stats/minimum_track_record.py
```python
196
197
198
199
200
201
202
203
204
205
206
207
208
209
210
211
212
213
214
215
216
217
218
219
220
221
222
223
224
225
226
227
228
229
230
231
232
233
234
235
236
237
238
239
240
241
242
243
244
245
246
247
248
249
250
251
252
253
254
255
256
257
258
259
260
261
262
263
264
265
266
267
268
269
270
271
272
273
274
275
276
277
278
279
280
281
282
283
284
285
286
287
288
289
290
291
292
293
294
295
296
297
298
299
300
301
302
303
304
305
306
307
308
309
310
311
312
313
314
315
316
317
318
319
```
```python
def compute_min_trl(
    returns: ArrayLike | None = None,
    observed_sharpe: float | None = None,
    target_sharpe: float = 0.0,
    confidence_level: float = 0.95,
    frequency: Frequency = "daily",
    periods_per_year: int | None = None,
    *,
    skewness: float | None = None,
    excess_kurtosis: float | None = None,
    autocorrelation: float | None = None,
) -> MinTRLResult:
    """Compute Minimum Track Record Length (MinTRL).

    MinTRL is the minimum number of observations required to reject the null
    hypothesis (SR <= target) at the specified confidence level.

    Parameters
    ----------
    returns : array-like, optional
        Return series. If provided, statistics are computed from it.
    observed_sharpe : float, optional
        Observed Sharpe ratio. Required if returns not provided.
    target_sharpe : float, default 0.0
        Null hypothesis threshold (SR₀).
    confidence_level : float, default 0.95
        Required confidence level (1 - α).
    frequency : {"daily", "weekly", "monthly"}, default "daily"
        Return frequency.
    periods_per_year : int, optional
        Periods per year (for converting to calendar time).
    skewness : float, optional
        Override computed skewness.
    excess_kurtosis : float, optional
        Override computed excess kurtosis (Fisher convention, normal=0).
    autocorrelation : float, optional
        Override computed autocorrelation.

    Returns
    -------
    MinTRLResult
        Results including min_trl, min_trl_years, and adequacy assessment.
        min_trl can be math.inf if observed SR <= target SR.

    Examples
    --------
    From returns:

    >>> result = compute_min_trl(daily_returns, frequency="daily")
    >>> print(f"Need {result.min_trl_years:.1f} years of data")

    From statistics:

    >>> result = compute_min_trl(
    ...     observed_sharpe=0.5,
    ...     target_sharpe=0.0,
    ...     confidence_level=0.95,
    ...     skewness=-1.0,
    ...     excess_kurtosis=2.0,
    ...     autocorrelation=0.1,
    ... )
    """
    # Resolve periods per year
    if periods_per_year is None:
        periods_per_year = DEFAULT_PERIODS_PER_YEAR[frequency]

    # Get statistics from returns or use provided values
    if returns is not None:
        ret_arr = np.asarray(returns).flatten()
        ret_arr = ret_arr[~np.isnan(ret_arr)]
        obs_sr, comp_skew, comp_kurt, comp_rho, n_samples = compute_return_statistics(ret_arr)

        if observed_sharpe is None:
            observed_sharpe = obs_sr
    else:
        if observed_sharpe is None:
            raise ValueError("Either returns or observed_sharpe must be provided")
        n_samples = 0  # Unknown
        comp_skew = 0.0
        comp_kurt = 3.0  # Pearson
        comp_rho = 0.0

    # Use provided or computed statistics
    skew = skewness if skewness is not None else comp_skew
    if excess_kurtosis is not None:
        kurt = excess_kurtosis + 3.0  # Fisher -> Pearson
    else:
        kurt = comp_kurt
    rho = autocorrelation if autocorrelation is not None else comp_rho

    # Compute MinTRL
    min_trl = _compute_min_trl_core(
        observed_sharpe=observed_sharpe,
        target_sharpe=target_sharpe,
        confidence_level=confidence_level,
        skewness=skew,
        kurtosis=kurt,
        autocorrelation=rho,
    )

    is_inf = math.isinf(min_trl)
    min_trl_years = float("inf") if is_inf else min_trl / periods_per_year
    has_adequate = False if is_inf or n_samples == 0 else n_samples >= min_trl
    deficit = (
        float("inf") if is_inf else max(0.0, min_trl - n_samples) if n_samples > 0 else min_trl
    )
    deficit_years = float("inf") if is_inf else deficit / periods_per_year

    return MinTRLResult(
        min_trl=min_trl,
        min_trl_years=float(min_trl_years),
        current_samples=n_samples,
        has_adequate_sample=has_adequate,
        deficit=deficit,
        deficit_years=float(deficit_years),
        observed_sharpe=float(observed_sharpe),
        target_sharpe=target_sharpe,
        confidence_level=confidence_level,
        skewness=float(skew),
        excess_kurtosis=float(kurt - 3.0),
        autocorrelation=float(rho),
        frequency=frequency,
        periods_per_year=periods_per_year,
    )
```

            min_trl_fwer

```python
min_trl_fwer(
    observed_sharpe,
    n_trials,
    variance_trials,
    target_sharpe=0.0,
    confidence_level=0.95,
    frequency="daily",
    periods_per_year=None,
    *,
    skewness=0.0,
    excess_kurtosis=0.0,
    autocorrelation=0.0,
)
```

        Compute MinTRL under FWER multiple testing adjustment.
When selecting the best strategy from K trials, the MinTRL must be adjusted
to account for the selection bias.
Parameters
observed_sharpe : float
    Observed Sharpe ratio of the best strategy.
n_trials : int
    Number of strategies tested (K).
variance_trials : float
    Cross-sectional variance of Sharpe ratios.
target_sharpe : float, default 0.0
    Original null hypothesis threshold.
confidence_level : float, default 0.95
    Required confidence level.
frequency : {"daily", "weekly", "monthly"}, default "daily"
    Return frequency.
periods_per_year : int, optional
    Periods per year.
skewness : float, default 0.0
    Return skewness.
excess_kurtosis : float, default 0.0
    Return excess kurtosis (Fisher, normal=0).
autocorrelation : float, default 0.0
    Return autocorrelation.
Returns
MinTRLResult
    Results with min_trl adjusted for multiple testing.

              Source code in src/ml4t/diagnostic/evaluation/stats/minimum_track_record.py
```python
322
323
324
325
326
327
328
329
330
331
332
333
334
335
336
337
338
339
340
341
342
343
344
345
346
347
348
349
350
351
352
353
354
355
356
357
358
359
360
361
362
363
364
365
366
367
368
369
370
371
372
373
374
375
376
377
378
379
380
381
382
383
384
385
386
387
388
389
390
391
392
393
394
395
396
397
398
399
400
401
402
403
404
405
```
```python
def min_trl_fwer(
    observed_sharpe: float,
    n_trials: int,
    variance_trials: float,
    target_sharpe: float = 0.0,
    confidence_level: float = 0.95,
    frequency: Frequency = "daily",
    periods_per_year: int | None = None,
    *,
    skewness: float = 0.0,
    excess_kurtosis: float = 0.0,
    autocorrelation: float = 0.0,
) -> MinTRLResult:
    """Compute MinTRL under FWER multiple testing adjustment.

    When selecting the best strategy from K trials, the MinTRL must be adjusted
    to account for the selection bias.

    Parameters
    ----------
    observed_sharpe : float
        Observed Sharpe ratio of the best strategy.
    n_trials : int
        Number of strategies tested (K).
    variance_trials : float
        Cross-sectional variance of Sharpe ratios.
    target_sharpe : float, default 0.0
        Original null hypothesis threshold.
    confidence_level : float, default 0.95
        Required confidence level.
    frequency : {"daily", "weekly", "monthly"}, default "daily"
        Return frequency.
    periods_per_year : int, optional
        Periods per year.
    skewness : float, default 0.0
        Return skewness.
    excess_kurtosis : float, default 0.0
        Return excess kurtosis (Fisher, normal=0).
    autocorrelation : float, default 0.0
        Return autocorrelation.

    Returns
    -------
    MinTRLResult
        Results with min_trl adjusted for multiple testing.
    """
    if periods_per_year is None:
        periods_per_year = DEFAULT_PERIODS_PER_YEAR[frequency]

    kurtosis = excess_kurtosis + 3.0

    # Compute expected max Sharpe (selection bias adjustment)
    expected_max = compute_expected_max_sharpe(n_trials, variance_trials)
    adjusted_target = target_sharpe + expected_max

    # Compute MinTRL with adjusted target
    min_trl = _compute_min_trl_core(
        observed_sharpe=observed_sharpe,
        target_sharpe=adjusted_target,
        confidence_level=confidence_level,
        skewness=skewness,
        kurtosis=kurtosis,
        autocorrelation=autocorrelation,
    )

    is_inf = math.isinf(min_trl)
    min_trl_years = float("inf") if is_inf else min_trl / periods_per_year

    return MinTRLResult(
        min_trl=min_trl,
        min_trl_years=float(min_trl_years),
        current_samples=0,
        has_adequate_sample=False,
        deficit=min_trl,
        deficit_years=float(min_trl_years),
        observed_sharpe=float(observed_sharpe),
        target_sharpe=float(adjusted_target),
        confidence_level=confidence_level,
        skewness=float(skewness),
        excess_kurtosis=float(excess_kurtosis),
        autocorrelation=float(autocorrelation),
        frequency=frequency,
        periods_per_year=periods_per_year,
    )
```

            compute_pbo

```python
compute_pbo(is_performance, oos_performance)
```

        Compute Probability of Backtest Overfitting (PBO).
PBO measures the probability that a strategy selected as best in-sample
performs below median out-of-sample. A high PBO indicates overfitting.
Definition
From Bailey & López de Prado (2014):
.. math::
```python
PBO = P(rank_{OOS}(\arg\max_{IS}) > N/2)
```

In plain English: what's the probability that the best in-sample strategy
ranks in the bottom half out-of-sample?
Interpretation

PBO = 0%: No overfitting (best IS is also best OOS)
PBO = 50%: Random selection (IS performance uncorrelated with OOS)
PBO > 50%: Severe overfitting (IS selection is counterproductive)

Parameters
is_performance : np.ndarray, shape (n_folds, n_strategies) or (n_combinations,)
    In-sample performance metrics (Sharpe, IC, returns) for each strategy.
oos_performance : np.ndarray, shape (n_folds, n_strategies) or (n_combinations,)
    Out-of-sample performance metrics (same structure as is_performance).
Returns
PBOResult
    Result object with PBO and diagnostic metrics.
    Call .interpret() for human-readable assessment.
Raises
ValueError
    If arrays have different shapes or fewer than 2 strategies.
Examples

import numpy as np
10 CV folds, 5 strategies
is_perf = np.random.randn(10, 5)
oos_perf = np.random.randn(10, 5)
result = compute_pbo(is_perf, oos_perf)
print(result.interpret())

References
Bailey, D. H., & López de Prado, M. (2014). "The Probability of Backtest
Overfitting." Journal of Computational Finance, 20(4), 39-69.

              Source code in src/ml4t/diagnostic/evaluation/stats/backtest_overfitting.py
```python
 98
 99
100
101
102
103
104
105
106
107
108
109
110
111
112
113
114
115
116
117
118
119
120
121
122
123
124
125
126
127
128
129
130
131
132
133
134
135
136
137
138
139
140
141
142
143
144
145
146
147
148
149
150
151
152
153
154
155
156
157
158
159
160
161
162
163
164
165
166
167
168
169
170
171
172
173
174
175
176
177
178
179
180
181
182
183
184
185
186
187
188
189
190
191
192
193
194
195
196
197
198
199
200
201
202
203
204
205
206
207
208
209
210
211
212
213
```
```python
def compute_pbo(
    is_performance: np.ndarray[Any, np.dtype[Any]],
    oos_performance: np.ndarray[Any, np.dtype[Any]],
) -> PBOResult:
    """Compute Probability of Backtest Overfitting (PBO).

    PBO measures the probability that a strategy selected as best in-sample
    performs below median out-of-sample. A high PBO indicates overfitting.

    Definition
    ----------
    From Bailey & López de Prado (2014):

    .. math::

        PBO = P(rank_{OOS}(\\arg\\max_{IS}) > N/2)

    In plain English: what's the probability that the best in-sample strategy
    ranks in the bottom half out-of-sample?

    Interpretation
    --------------
    - PBO = 0%: No overfitting (best IS is also best OOS)
    - PBO = 50%: Random selection (IS performance uncorrelated with OOS)
    - PBO > 50%: Severe overfitting (IS selection is counterproductive)

    Parameters
    ----------
    is_performance : np.ndarray, shape (n_folds, n_strategies) or (n_combinations,)
        In-sample performance metrics (Sharpe, IC, returns) for each strategy.
    oos_performance : np.ndarray, shape (n_folds, n_strategies) or (n_combinations,)
        Out-of-sample performance metrics (same structure as is_performance).

    Returns
    -------
    PBOResult
        Result object with PBO and diagnostic metrics.
        Call .interpret() for human-readable assessment.

    Raises
    ------
    ValueError
        If arrays have different shapes or fewer than 2 strategies.

    Examples
    --------
    >>> import numpy as np
    >>> # 10 CV folds, 5 strategies
    >>> is_perf = np.random.randn(10, 5)
    >>> oos_perf = np.random.randn(10, 5)
    >>> result = compute_pbo(is_perf, oos_perf)
    >>> print(result.interpret())

    References
    ----------
    Bailey, D. H., & López de Prado, M. (2014). "The Probability of Backtest
    Overfitting." Journal of Computational Finance, 20(4), 39-69.
    """
    is_performance = np.asarray(is_performance)
    oos_performance = np.asarray(oos_performance)

    if is_performance.shape != oos_performance.shape:
        raise ValueError(
            f"is_performance and oos_performance must have same shape. "
            f"Got {is_performance.shape} vs {oos_performance.shape}"
        )

    # Handle 1D input (single combination with multiple strategies)
    if is_performance.ndim == 1:
        is_performance = is_performance.reshape(1, -1)
        oos_performance = oos_performance.reshape(1, -1)

    n_combinations, n_strategies = is_performance.shape

    if n_strategies < 2:
        raise ValueError(f"Need at least 2 strategies, got {n_strategies}")

    # For each combination, find the IS-best strategy and its OOS rank
    is_best_oos_ranks = []
    degradations = []

    for i in range(n_combinations):
        is_row = is_performance[i, :]
        oos_row = oos_performance[i, :]

        # Find strategy with best IS performance
        is_best_idx = np.argmax(is_row)
        is_best_is_perf = is_row[is_best_idx]
        is_best_oos_perf = oos_row[is_best_idx]

        # Compute OOS rank of IS-best strategy (1 = best, N = worst)
        oos_ranks = n_strategies - np.argsort(np.argsort(oos_row))
        is_best_oos_rank = oos_ranks[is_best_idx]
        is_best_oos_ranks.append(is_best_oos_rank)

        # Compute degradation (IS - OOS performance)
        degradations.append(is_best_is_perf - is_best_oos_perf)

    ranks_arr = np.array(is_best_oos_ranks)
    degrad_arr = np.array(degradations)

    # PBO = P(IS-best ranks in bottom half OOS)
    median_rank = (n_strategies + 1) / 2
    n_below_median = np.sum(ranks_arr > median_rank)
    pbo = n_below_median / n_combinations

    return PBOResult(
        pbo=float(pbo),
        pbo_pct=float(pbo * 100),
        n_combinations=int(n_combinations),
        n_strategies=int(n_strategies),
        is_best_rank_oos_median=float(np.median(ranks_arr)),
        is_best_rank_oos_mean=float(np.mean(ranks_arr)),
        degradation_mean=float(np.mean(degrad_arr)),
        degradation_std=float(np.std(degrad_arr)),
    )
```

            ras_ic_adjustment

```python
ras_ic_adjustment(
    observed_ic,
    complexity,
    n_samples,
    delta=0.05,
    kappa=0.02,
    return_result=False,
)
```

        Apply RAS adjustment for Information Coefficients (bounded metrics).
Computes conservative lower bounds on true IC values accounting for
data snooping and estimation error.
Formula (Hoeffding concentration for |IC| ≤ κ):
```python
θₙ ≥ θ̂ₙ - 2R̂ - 2κ√(log(2/δ)/T)
       ───   ─────────────────
       (a)         (b)
```

  where
  (a) = data snooping penalty from testing N strategies
(b) = estimation error for bounded r.v. (Hoeffding's inequality)
        Parameters
observed_ic : ndarray of shape (N,)
    Observed Information Coefficients for N strategies.
complexity : float
    Rademacher complexity R̂ from rademacher_complexity().
n_samples : int
    Number of time periods T used to compute ICs.
delta : float, default=0.05
    Significance level (1 - confidence). Lower = more conservative.
kappa : float, default=0.02
    Bound on |IC|. Critical parameter.
```python
Practical guidance (Paleologo 2024, p.273):
- κ=0.02: Typical alpha signals
- κ=0.05: High-conviction signals
- κ=1.0: Theoretical maximum (usually too conservative)
```

return_result : bool, default=False
    If True, return RASResult dataclass with full diagnostics.
Returns
ndarray or RASResult
    If return_result=False: Adjusted IC lower bounds (N,).
    If return_result=True: RASResult with full diagnostics.
Raises
ValueError
    If inputs are invalid or observed ICs exceed kappa bound.
Warns
UserWarning
    If any |observed_ic| > κ (theoretical guarantee violated).
Notes
Derivation:
1. Data snooping: Standard Rademacher generalization bound gives 2R̂.
2. Estimation: For bounded r.v. |X| ≤ κ, Hoeffding gives
   P(|X̂ - X| > t) ≤ 2exp(-Tt²/2κ²). Setting RHS = δ yields
   t = κ√(2 log(2/δ)/T). Conservative factor 2 for two-sided.
Advantages over DSR:
- Accounts for strategy correlation (R̂ ↓ as correlation ↑)
- Non-asymptotic (valid for any T)
- Zero false positives in Paleologo's simulations
Examples

import numpy as np
X = np.random.randn(2500, 500) * 0.02
observed_ic = X.mean(axis=0)
R_hat = rademacher_complexity(X)
result = ras_ic_adjustment(observed_ic, R_hat, 2500, return_result=True)
print(f"Significant: {result.n_significant}/{len(observed_ic)}")

References
.. [1] Paleologo (2024), Section 8.3.2, Procedure 8.1.
.. [2] Hoeffding (1963), "Probability inequalities for sums of bounded
       random variables", JASA 58:13-30.

              Source code in src/ml4t/diagnostic/evaluation/stats/rademacher_adjustment.py
```python
155
156
157
158
159
160
161
162
163
164
165
166
167
168
169
170
171
172
173
174
175
176
177
178
179
180
181
182
183
184
185
186
187
188
189
190
191
192
193
194
195
196
197
198
199
200
201
202
203
204
205
206
207
208
209
210
211
212
213
214
215
216
217
218
219
220
221
222
223
224
225
226
227
228
229
230
231
232
233
234
235
236
237
238
239
240
241
242
243
244
245
246
247
248
249
250
251
252
253
254
255
256
257
258
259
260
261
262
263
264
265
266
267
268
269
270
271
272
273
274
275
276
277
278
279
280
281
282
283
284
285
286
287
288
289
290
291
292
293
294
295
296
297
298
```
```python
def ras_ic_adjustment(
    observed_ic: NDArray[Any],
    complexity: float,
    n_samples: int,
    delta: float = 0.05,
    kappa: float = 0.02,
    return_result: bool = False,
) -> NDArray[Any] | RASResult:
    """Apply RAS adjustment for Information Coefficients (bounded metrics).

    Computes conservative lower bounds on true IC values accounting for
    data snooping and estimation error.

    **Formula** (Hoeffding concentration for |IC| ≤ κ):

        θₙ ≥ θ̂ₙ - 2R̂ - 2κ√(log(2/δ)/T)
               ───   ─────────────────
               (a)         (b)

    where:
        (a) = data snooping penalty from testing N strategies
        (b) = estimation error for bounded r.v. (Hoeffding's inequality)

    Parameters
    ----------
    observed_ic : ndarray of shape (N,)
        Observed Information Coefficients for N strategies.
    complexity : float
        Rademacher complexity R̂ from `rademacher_complexity()`.
    n_samples : int
        Number of time periods T used to compute ICs.
    delta : float, default=0.05
        Significance level (1 - confidence). Lower = more conservative.
    kappa : float, default=0.02
        Bound on |IC|. **Critical parameter**.

        Practical guidance (Paleologo 2024, p.273):
        - κ=0.02: Typical alpha signals
        - κ=0.05: High-conviction signals
        - κ=1.0: Theoretical maximum (usually too conservative)
    return_result : bool, default=False
        If True, return RASResult dataclass with full diagnostics.

    Returns
    -------
    ndarray or RASResult
        If return_result=False: Adjusted IC lower bounds (N,).
        If return_result=True: RASResult with full diagnostics.

    Raises
    ------
    ValueError
        If inputs are invalid or observed ICs exceed kappa bound.

    Warns
    -----
    UserWarning
        If any |observed_ic| > κ (theoretical guarantee violated).

    Notes
    -----
    **Derivation**:
    1. Data snooping: Standard Rademacher generalization bound gives 2R̂.
    2. Estimation: For bounded r.v. |X| ≤ κ, Hoeffding gives
       P(|X̂ - X| > t) ≤ 2exp(-Tt²/2κ²). Setting RHS = δ yields
       t = κ√(2 log(2/δ)/T). Conservative factor 2 for two-sided.

    **Advantages over DSR**:
    - Accounts for strategy correlation (R̂ ↓ as correlation ↑)
    - Non-asymptotic (valid for any T)
    - Zero false positives in Paleologo's simulations

    Examples
    --------
    >>> import numpy as np
    >>> X = np.random.randn(2500, 500) * 0.02
    >>> observed_ic = X.mean(axis=0)
    >>> R_hat = rademacher_complexity(X)
    >>> result = ras_ic_adjustment(observed_ic, R_hat, 2500, return_result=True)
    >>> print(f"Significant: {result.n_significant}/{len(observed_ic)}")

    References
    ----------
    .. [1] Paleologo (2024), Section 8.3.2, Procedure 8.1.
    .. [2] Hoeffding (1963), "Probability inequalities for sums of bounded
           random variables", JASA 58:13-30.
    """
    observed_ic = np.asarray(observed_ic)

    if observed_ic.ndim != 1:
        raise ValueError(f"observed_ic must be 1D, got shape {observed_ic.shape}")

    if complexity < 0:
        raise ValueError(f"complexity must be non-negative, got {complexity}")

    if n_samples < 1:
        raise ValueError(f"n_samples must be positive, got {n_samples}")

    if not 0 < delta < 1:
        raise ValueError(f"delta must be in (0, 1), got {delta}")

    if kappa <= 0:
        raise ValueError(f"kappa must be positive, got {kappa}")

    # Warn if ICs exceed the bounded assumption
    max_abs_ic = np.max(np.abs(observed_ic))
    if max_abs_ic > kappa:
        warnings.warn(
            f"max(|IC|)={max_abs_ic:.4f} exceeds kappa={kappa}. "
            "Theoretical guarantees may not hold. Consider increasing kappa.",
            UserWarning,
            stacklevel=2,
        )

    N = len(observed_ic)
    T = n_samples

    # (a) Data snooping penalty: 2R̂
    data_snooping = 2 * complexity

    # (b) Estimation error: 2κ√(log(2/δ)/T) from Hoeffding
    estimation_error = 2 * kappa * np.sqrt(np.log(2 / delta) / T)

    # Conservative lower bound
    adjusted_ic = observed_ic - data_snooping - estimation_error

    if not return_result:
        return adjusted_ic

    # Compute diagnostics
    massart_bound = np.sqrt(2 * np.log(N) / T) if N > 1 else 0.0
    significant_mask = adjusted_ic > 0

    return RASResult(
        adjusted_values=adjusted_ic,
        observed_values=observed_ic,
        complexity=complexity,
        data_snooping_penalty=data_snooping,
        estimation_error=estimation_error,
        n_significant=int(np.sum(significant_mask)),
        significant_mask=significant_mask,
        massart_bound=massart_bound,
        complexity_ratio=complexity / massart_bound if massart_bound > 0 else 0.0,
    )
```

            ras_sharpe_adjustment

```python
ras_sharpe_adjustment(
    observed_sharpe,
    complexity,
    n_samples,
    n_strategies,
    delta=0.05,
    return_result=False,
)
```

        Apply RAS adjustment for Sharpe ratios (sub-Gaussian metrics).
Computes conservative lower bounds on true Sharpe ratios accounting for
data snooping, estimation error, and multiple testing.
Formula (sub-Gaussian concentration + union bound):
```python
θₙ ≥ θ̂ₙ - 2R̂ - 3√(2 log(2/δ)/T) - √(2 log(2N/δ)/T)
       ───   ─────────────────────────────────────
       (a)              (b)              (c)
```

  where
  (a) = data snooping penalty
(b) = sub-Gaussian estimation error (factor 3 for conservatism)
© = union bound over N strategies
        Parameters
observed_sharpe : ndarray of shape (N,)
    Observed (annualized) Sharpe ratios for N strategies.
complexity : float
    Rademacher complexity R̂ from rademacher_complexity().
n_samples : int
    Number of time periods T used to compute Sharpe ratios.
n_strategies : int
    Total number of strategies N tested.
delta : float, default=0.05
    Significance level (1 - confidence). Lower = more conservative.
return_result : bool, default=False
    If True, return RASResult dataclass with full diagnostics.
Returns
ndarray or RASResult
    If return_result=False: Adjusted Sharpe lower bounds (N,).
    If return_result=True: RASResult with full diagnostics.
Notes
Derivation:
1. Data snooping: 2R̂ (standard Rademacher bound)
2. Sub-Gaussian error: For σ²-sub-Gaussian X, P(X > t) ≤ exp(-t²/2σ²).
   Daily returns typically have σ ≈ 1 when standardized.
   Factor 3 provides conservatism for heavier tails.
3. Union bound: P(∃n: |X̂ₙ - Xₙ| > t) ≤ N × single-strategy bound.
   Contributes √(2 log(2N/δ)/T) term.
Comparison to DSR:
- DSR assumes independent strategies (overpenalizes correlated ones)
- RAS captures correlation via R̂ (correlated → lower R̂ → less penalty)
- RAS is non-asymptotic; DSR requires large T
Examples

import numpy as np
returns = np.random.randn(252, 100) * 0.01  # 100 strategies, 1 year
observed_sr = returns.mean(axis=0) / returns.std(axis=0) * np.sqrt(252)
R_hat = rademacher_complexity(returns)
result = ras_sharpe_adjustment(
...     observed_sr, R_hat, 252, 100, return_result=True
... )
print(f"Significant: {result.n_significant}/100")

References
.. [1] Paleologo (2024), Section 8.3.2, Procedure 8.2.

              Source code in src/ml4t/diagnostic/evaluation/stats/rademacher_adjustment.py
```python
301
302
303
304
305
306
307
308
309
310
311
312
313
314
315
316
317
318
319
320
321
322
323
324
325
326
327
328
329
330
331
332
333
334
335
336
337
338
339
340
341
342
343
344
345
346
347
348
349
350
351
352
353
354
355
356
357
358
359
360
361
362
363
364
365
366
367
368
369
370
371
372
373
374
375
376
377
378
379
380
381
382
383
384
385
386
387
388
389
390
391
392
393
394
395
396
397
398
399
400
401
402
403
404
405
406
407
408
409
410
411
412
413
414
415
416
417
418
419
420
421
422
423
424
425
426
427
428
```
```python
def ras_sharpe_adjustment(
    observed_sharpe: NDArray[Any],
    complexity: float,
    n_samples: int,
    n_strategies: int,
    delta: float = 0.05,
    return_result: bool = False,
) -> NDArray[Any] | RASResult:
    """Apply RAS adjustment for Sharpe ratios (sub-Gaussian metrics).

    Computes conservative lower bounds on true Sharpe ratios accounting for
    data snooping, estimation error, and multiple testing.

    **Formula** (sub-Gaussian concentration + union bound):

        θₙ ≥ θ̂ₙ - 2R̂ - 3√(2 log(2/δ)/T) - √(2 log(2N/δ)/T)
               ───   ─────────────────────────────────────
               (a)              (b)              (c)

    where:
        (a) = data snooping penalty
        (b) = sub-Gaussian estimation error (factor 3 for conservatism)
        (c) = union bound over N strategies

    Parameters
    ----------
    observed_sharpe : ndarray of shape (N,)
        Observed (annualized) Sharpe ratios for N strategies.
    complexity : float
        Rademacher complexity R̂ from `rademacher_complexity()`.
    n_samples : int
        Number of time periods T used to compute Sharpe ratios.
    n_strategies : int
        Total number of strategies N tested.
    delta : float, default=0.05
        Significance level (1 - confidence). Lower = more conservative.
    return_result : bool, default=False
        If True, return RASResult dataclass with full diagnostics.

    Returns
    -------
    ndarray or RASResult
        If return_result=False: Adjusted Sharpe lower bounds (N,).
        If return_result=True: RASResult with full diagnostics.

    Notes
    -----
    **Derivation**:
    1. Data snooping: 2R̂ (standard Rademacher bound)
    2. Sub-Gaussian error: For σ²-sub-Gaussian X, P(X > t) ≤ exp(-t²/2σ²).
       Daily returns typically have σ ≈ 1 when standardized.
       Factor 3 provides conservatism for heavier tails.
    3. Union bound: P(∃n: |X̂ₙ - Xₙ| > t) ≤ N × single-strategy bound.
       Contributes √(2 log(2N/δ)/T) term.

    **Comparison to DSR**:
    - DSR assumes independent strategies (overpenalizes correlated ones)
    - RAS captures correlation via R̂ (correlated → lower R̂ → less penalty)
    - RAS is non-asymptotic; DSR requires large T

    Examples
    --------
    >>> import numpy as np
    >>> returns = np.random.randn(252, 100) * 0.01  # 100 strategies, 1 year
    >>> observed_sr = returns.mean(axis=0) / returns.std(axis=0) * np.sqrt(252)
    >>> R_hat = rademacher_complexity(returns)
    >>> result = ras_sharpe_adjustment(
    ...     observed_sr, R_hat, 252, 100, return_result=True
    ... )
    >>> print(f"Significant: {result.n_significant}/100")

    References
    ----------
    .. [1] Paleologo (2024), Section 8.3.2, Procedure 8.2.
    """
    observed_sharpe = np.asarray(observed_sharpe)

    if observed_sharpe.ndim != 1:
        raise ValueError(f"observed_sharpe must be 1D, got shape {observed_sharpe.shape}")

    if complexity < 0:
        raise ValueError(f"complexity must be non-negative, got {complexity}")

    if n_samples < 1:
        raise ValueError(f"n_samples must be positive, got {n_samples}")

    if n_strategies < 1:
        raise ValueError(f"n_strategies must be positive, got {n_strategies}")

    if not 0 < delta < 1:
        raise ValueError(f"delta must be in (0, 1), got {delta}")

    T = n_samples
    N = n_strategies

    # (a) Data snooping penalty: 2R̂
    data_snooping = 2 * complexity

    # (b) Sub-Gaussian estimation error (independent of N)
    # Factor 3 for conservatism with potential heavy tails
    error_term1 = 3 * np.sqrt(2 * np.log(2 / delta) / T)

    # (c) Union bound over N strategies
    error_term2 = np.sqrt(2 * np.log(2 * N / delta) / T)

    estimation_error = error_term1 + error_term2

    # Conservative lower bound
    adjusted_sharpe = observed_sharpe - data_snooping - estimation_error

    if not return_result:
        return adjusted_sharpe

    # Compute diagnostics
    massart_bound = np.sqrt(2 * np.log(N) / T) if N > 1 else 0.0
    significant_mask = adjusted_sharpe > 0

    return RASResult(
        adjusted_values=adjusted_sharpe,
        observed_values=observed_sharpe,
        complexity=complexity,
        data_snooping_penalty=data_snooping,
        estimation_error=estimation_error,
        n_significant=int(np.sum(significant_mask)),
        significant_mask=significant_mask,
        massart_bound=massart_bound,
        complexity_ratio=complexity / massart_bound if massart_bound > 0 else 0.0,
    )
```

            benjamini_hochberg_fdr

```python
benjamini_hochberg_fdr(
    p_values, alpha=0.05, return_details=False
)
```

        Apply Benjamini-Hochberg False Discovery Rate correction.
Controls the False Discovery Rate (FDR) - the expected proportion of false
discoveries among the rejected hypotheses. More powerful than Bonferroni
correction for multiple hypothesis testing.
Based on Benjamini & Hochberg (1995): "Controlling the False Discovery Rate"
Parameters
p_values : Sequence[float]
    P-values from multiple hypothesis tests
alpha : float, default 0.05
    Target FDR level (e.g., 0.05 for 5% FDR)
return_details : bool, default False
    Whether to return detailed information
Returns
Union[NDArray, dict]
    If return_details=False: Boolean array of rejected hypotheses
    If return_details=True: dict with 'rejected', 'adjusted_p_values',
                           'critical_values', 'n_rejected'
Examples

p_values = [0.001, 0.01, 0.03, 0.08, 0.12]
rejected = benjamini_hochberg_fdr(p_values, alpha=0.05)
print(f"Rejected: {rejected}")
Rejected: [ True  True  True False False]

              Source code in src/ml4t/diagnostic/evaluation/stats/false_discovery_rate.py
```python
 20
 21
 22
 23
 24
 25
 26
 27
 28
 29
 30
 31
 32
 33
 34
 35
 36
 37
 38
 39
 40
 41
 42
 43
 44
 45
 46
 47
 48
 49
 50
 51
 52
 53
 54
 55
 56
 57
 58
 59
 60
 61
 62
 63
 64
 65
 66
 67
 68
 69
 70
 71
 72
 73
 74
 75
 76
 77
 78
 79
 80
 81
 82
 83
 84
 85
 86
 87
 88
 89
 90
 91
 92
 93
 94
 95
 96
 97
 98
 99
100
101
102
103
104
105
106
107
```
```python
def benjamini_hochberg_fdr(
    p_values: Sequence[float],
    alpha: float = 0.05,
    return_details: bool = False,
) -> Union["NDArray[Any]", dict[str, Any]]:
    """Apply Benjamini-Hochberg False Discovery Rate correction.

    Controls the False Discovery Rate (FDR) - the expected proportion of false
    discoveries among the rejected hypotheses. More powerful than Bonferroni
    correction for multiple hypothesis testing.

    Based on Benjamini & Hochberg (1995): "Controlling the False Discovery Rate"

    Parameters
    ----------
    p_values : Sequence[float]
        P-values from multiple hypothesis tests
    alpha : float, default 0.05
        Target FDR level (e.g., 0.05 for 5% FDR)
    return_details : bool, default False
        Whether to return detailed information

    Returns
    -------
    Union[NDArray, dict]
        If return_details=False: Boolean array of rejected hypotheses
        If return_details=True: dict with 'rejected', 'adjusted_p_values',
                               'critical_values', 'n_rejected'

    Examples
    --------
    >>> p_values = [0.001, 0.01, 0.03, 0.08, 0.12]
    >>> rejected = benjamini_hochberg_fdr(p_values, alpha=0.05)
    >>> print(f"Rejected: {rejected}")
    Rejected: [ True  True  True False False]
    """
    p_array = np.array(p_values)
    n = len(p_array)

    if n == 0:
        if return_details:
            return {
                "rejected": np.array([], dtype=bool),
                "adjusted_p_values": np.array([]),
                "critical_values": np.array([]),
                "n_rejected": 0,
            }
        return np.array([], dtype=bool)

    # Sort p-values and keep track of original indices
    sorted_indices = np.argsort(p_array)
    sorted_p_values = p_array[sorted_indices]

    # Calculate critical values: (i/n) * alpha
    critical_values = np.arange(1, n + 1) / n * alpha

    # Find largest i such that P(i) <= (i/n) * alpha
    # Work backwards from largest p-value
    rejected_sorted = np.zeros(n, dtype=bool)

    for i in range(n - 1, -1, -1):
        if sorted_p_values[i] <= critical_values[i]:
            # Reject this and all smaller p-values
            rejected_sorted[: i + 1] = True
            break

    # Map back to original order
    rejected = np.zeros(n, dtype=bool)
    rejected[sorted_indices] = rejected_sorted

    if not return_details:
        return rejected

    # Calculate adjusted p-values (step-up method)
    adjusted_p_values = np.zeros(n)
    adjusted_p_values[sorted_indices] = np.minimum.accumulate(
        sorted_p_values[::-1] * n / np.arange(n, 0, -1),
    )[::-1]

    # Ensure adjusted p-values don't exceed 1
    adjusted_p_values = np.minimum(adjusted_p_values, 1.0)

    return {
        "rejected": rejected,
        "adjusted_p_values": adjusted_p_values,
        "critical_values": critical_values[sorted_indices],
        "n_rejected": int(np.sum(rejected)),
    }
```

            holm_bonferroni

```python
holm_bonferroni(p_values, alpha=0.05)
```

        Holm-Bonferroni step-down procedure for FWER control.
Controls the Family-Wise Error Rate (FWER) - the probability of making
at least one false discovery. More powerful than Bonferroni correction
while maintaining strong FWER control.
Based on Holm (1979): "A Simple Sequentially Rejective Multiple Test Procedure"
Parameters
p_values : Sequence[float]
    P-values from multiple hypothesis tests
alpha : float, default 0.05
    Target FWER significance level
Returns
dict
    Dictionary with:
    - rejected: list[bool] - Whether each hypothesis is rejected
    - adjusted_p_values: list[float] - Holm-adjusted p-values
    - n_rejected: int - Number of rejections
    - critical_values: list[float] - Holm critical thresholds
Notes
The Holm procedure is a step-down method:

Sort p-values ascending: p_(1) <= p_(2) <= ... <= p_(m)
For p_(i), compare to alpha / (m - i + 1)
Reject all hypotheses up to (and including) the last rejection
Stop at first non-rejection; accept remaining hypotheses

This is uniformly more powerful than Bonferroni while controlling FWER.
Examples

p_values = [0.001, 0.01, 0.03, 0.08, 0.12]
result = holm_bonferroni(p_values, alpha=0.05)
print(f"Rejected: {result['rejected']}")
Rejected: [True, True, False, False, False]

              Source code in src/ml4t/diagnostic/evaluation/stats/false_discovery_rate.py
```python
110
111
112
113
114
115
116
117
118
119
120
121
122
123
124
125
126
127
128
129
130
131
132
133
134
135
136
137
138
139
140
141
142
143
144
145
146
147
148
149
150
151
152
153
154
155
156
157
158
159
160
161
162
163
164
165
166
167
168
169
170
171
172
173
174
175
176
177
178
179
180
181
182
183
184
185
186
187
188
189
190
191
192
193
194
195
196
197
198
199
200
201
202
203
204
205
```
```python
def holm_bonferroni(
    p_values: Sequence[float],
    alpha: float = 0.05,
) -> dict[str, Any]:
    """Holm-Bonferroni step-down procedure for FWER control.

    Controls the Family-Wise Error Rate (FWER) - the probability of making
    at least one false discovery. More powerful than Bonferroni correction
    while maintaining strong FWER control.

    Based on Holm (1979): "A Simple Sequentially Rejective Multiple Test Procedure"

    Parameters
    ----------
    p_values : Sequence[float]
        P-values from multiple hypothesis tests
    alpha : float, default 0.05
        Target FWER significance level

    Returns
    -------
    dict
        Dictionary with:
        - rejected: list[bool] - Whether each hypothesis is rejected
        - adjusted_p_values: list[float] - Holm-adjusted p-values
        - n_rejected: int - Number of rejections
        - critical_values: list[float] - Holm critical thresholds

    Notes
    -----
    The Holm procedure is a step-down method:

    1. Sort p-values ascending: p_(1) <= p_(2) <= ... <= p_(m)
    2. For p_(i), compare to alpha / (m - i + 1)
    3. Reject all hypotheses up to (and including) the last rejection
    4. Stop at first non-rejection; accept remaining hypotheses

    This is uniformly more powerful than Bonferroni while controlling FWER.

    Examples
    --------
    >>> p_values = [0.001, 0.01, 0.03, 0.08, 0.12]
    >>> result = holm_bonferroni(p_values, alpha=0.05)
    >>> print(f"Rejected: {result['rejected']}")
    Rejected: [True, True, False, False, False]
    """
    p_array = np.asarray(p_values, dtype=np.float64)
    m = len(p_array)

    if m == 0:
        return {
            "rejected": [],
            "adjusted_p_values": [],
            "n_rejected": 0,
            "critical_values": [],
        }

    # Sort p-values and track original indices
    sorted_indices = np.argsort(p_array)
    sorted_p = p_array[sorted_indices]

    # Holm critical values: alpha / (m - i + 1) for i = 0, 1, ..., m-1
    # i.e., alpha/m, alpha/(m-1), ..., alpha/1
    critical_values = alpha / (m - np.arange(m))

    # Step-down procedure: reject while p_(i) <= critical_(i)
    rejected_sorted = sorted_p <= critical_values

    # Once we fail to reject, accept all remaining
    if not rejected_sorted.all():
        first_fail = np.argmin(rejected_sorted)
        rejected_sorted[first_fail:] = False

    # Map back to original order
    rejected = np.zeros(m, dtype=bool)
    rejected[sorted_indices] = rejected_sorted

    # Compute Holm-adjusted p-values
    # adjusted_p_(i) = max_{j <= i} { (m - j + 1) * p_(j) }
    adjusted_sorted = np.maximum.accumulate(sorted_p * (m - np.arange(m)))
    adjusted_sorted = np.clip(adjusted_sorted, 0.0, 1.0)

    # Map adjusted p-values back to original order
    adjusted_p_values = np.zeros(m)
    adjusted_p_values[sorted_indices] = adjusted_sorted

    # Critical values in original order
    critical_original = np.zeros(m)
    critical_original[sorted_indices] = critical_values

    return {
        "rejected": rejected.tolist(),
        "adjusted_p_values": adjusted_p_values.tolist(),
        "n_rejected": int(rejected.sum()),
        "critical_values": critical_original.tolist(),
    }
```

            multiple_testing_summary

```python
multiple_testing_summary(
    test_results, method="benjamini_hochberg", alpha=0.05
)
```

        Summarize results from multiple statistical tests with corrections.
Provides a comprehensive summary of multiple hypothesis testing results
with appropriate corrections for multiple comparisons.
Parameters
test_results : Sequence[dict]
    List of test result dictionaries (each should have 'p_value' key)
method : str, default "benjamini_hochberg"
    Multiple testing correction method
alpha : float, default 0.05
    Significance level
Returns
dict
    Summary with original and corrected results
Examples

results = [{'name': 'Strategy A', 'p_value': 0.01},
...           {'name': 'Strategy B', 'p_value': 0.08}]
summary = multiple_testing_summary(results)
print(f"Significant after correction: {summary['n_significant_corrected']}")

              Source code in src/ml4t/diagnostic/evaluation/stats/false_discovery_rate.py
```python
208
209
210
211
212
213
214
215
216
217
218
219
220
221
222
223
224
225
226
227
228
229
230
231
232
233
234
235
236
237
238
239
240
241
242
243
244
245
246
247
248
249
250
251
252
253
254
255
256
257
258
259
260
261
262
263
264
265
266
267
268
269
270
271
272
273
274
275
276
277
278
279
280
281
282
283
284
285
286
287
288
```
```python
def multiple_testing_summary(
    test_results: Sequence[dict[str, Any]],
    method: str = "benjamini_hochberg",
    alpha: float = 0.05,
) -> dict[str, Any]:
    """Summarize results from multiple statistical tests with corrections.

    Provides a comprehensive summary of multiple hypothesis testing results
    with appropriate corrections for multiple comparisons.

    Parameters
    ----------
    test_results : Sequence[dict]
        List of test result dictionaries (each should have 'p_value' key)
    method : str, default "benjamini_hochberg"
        Multiple testing correction method
    alpha : float, default 0.05
        Significance level

    Returns
    -------
    dict
        Summary with original and corrected results

    Examples
    --------
    >>> results = [{'name': 'Strategy A', 'p_value': 0.01},
    ...           {'name': 'Strategy B', 'p_value': 0.08}]
    >>> summary = multiple_testing_summary(results)
    >>> print(f"Significant after correction: {summary['n_significant_corrected']}")
    """
    if not test_results:
        return {
            "n_tests": 0,
            "n_significant_uncorrected": 0,
            "n_significant_corrected": 0,
            "correction_method": method,
            "alpha": alpha,
        }

    # Extract p-values
    p_values = [result.get("p_value", np.nan) for result in test_results]
    valid_p_values = [p for p in p_values if not np.isnan(p)]

    if not valid_p_values:
        return {
            "n_tests": len(test_results),
            "n_significant_uncorrected": 0,
            "n_significant_corrected": 0,
            "correction_method": method,
            "alpha": alpha,
            "warning": "No valid p-values found",
        }

    # Uncorrected significance
    n_significant_uncorrected = sum(p <= alpha for p in valid_p_values)

    # Apply correction
    if method == "benjamini_hochberg":
        correction_result = benjamini_hochberg_fdr(
            valid_p_values,
            alpha=alpha,
            return_details=True,
        )
        n_significant_corrected = correction_result["n_rejected"]
        adjusted_p_values = correction_result["adjusted_p_values"]
        rejected = correction_result["rejected"]
    else:
        raise ValueError(f"Unknown correction method: {method}")

    return {
        "n_tests": len(test_results),
        "n_significant_uncorrected": n_significant_uncorrected,
        "n_significant_corrected": n_significant_corrected,
        "correction_method": method,
        "alpha": alpha,
        "adjusted_p_values": adjusted_p_values.tolist(),
        "rejected_hypotheses": rejected.tolist(),
        "uncorrected_rate": n_significant_uncorrected / len(valid_p_values),
        "corrected_rate": n_significant_corrected / len(valid_p_values),
    }
```

            robust_ic

```python
robust_ic(
    predictions,
    returns,
    n_samples=1000,
    return_details=False,
    seed=0,
)
```

        Calculate Information Coefficient with robust standard errors.
Uses stationary bootstrap [1]_ to compute standard errors that properly
account for temporal dependence in time series data.
The stationary bootstrap is the correct method because:
1. Preserves temporal dependence structure
2. No asymptotic approximations required
3. Theoretically valid for rank correlation (Spearman IC)
Parameters
predictions : Union[pl.Series, pd.Series, NDArray]
    Model predictions or scores
returns : Union[pl.Series, pd.Series, NDArray]
    Forward returns corresponding to predictions
n_samples : int, default 1000
    Number of bootstrap samples
return_details : bool, default False
    Whether to return detailed statistics
seed : int or np.random.Generator or None, default 0
    Source of randomness for the bootstrap, forwarded to
    stationary_bootstrap_ic. The default makes a repeated call on the
    same data return the same p-value, so a Benjamini-Hochberg count taken
    from those p-values reproduces.
Returns
Union[dict, float]
    If return_details=False: t-statistic (IC / bootstrap_std)
    If return_details=True: dict with 'ic', 'bootstrap_std', 't_stat',
        'p_value', 'ci_lower', 'ci_upper'
Examples

predictions = np.random.randn(252)
returns = 0.1 * predictions + np.random.randn(252) * 0.5
result = robust_ic(predictions, returns, return_details=True)
print(f"IC: {result['ic']:.3f}, t-stat: {result['t_stat']:.3f}")

References
.. [1] Politis, D.N. & Romano, J.P. (1994). "The Stationary Bootstrap."
       Journal of the American Statistical Association 89:1303-1313.

              Source code in src/ml4t/diagnostic/evaluation/stats/hac_standard_errors.py
```python
 28
 29
 30
 31
 32
 33
 34
 35
 36
 37
 38
 39
 40
 41
 42
 43
 44
 45
 46
 47
 48
 49
 50
 51
 52
 53
 54
 55
 56
 57
 58
 59
 60
 61
 62
 63
 64
 65
 66
 67
 68
 69
 70
 71
 72
 73
 74
 75
 76
 77
 78
 79
 80
 81
 82
 83
 84
 85
 86
 87
 88
 89
 90
 91
 92
 93
 94
 95
 96
 97
 98
 99
100
101
102
103
104
```
```python
def robust_ic(
    predictions: Union[pl.Series, pd.Series, "NDArray[Any]"],
    returns: Union[pl.Series, pd.Series, "NDArray[Any]"],
    n_samples: int = 1000,
    return_details: bool = False,
    seed: int | np.random.Generator | None = 0,
) -> dict[str, float] | float:
    """Calculate Information Coefficient with robust standard errors.

    Uses stationary bootstrap [1]_ to compute standard errors that properly
    account for temporal dependence in time series data.

    The stationary bootstrap is the correct method because:
    1. Preserves temporal dependence structure
    2. No asymptotic approximations required
    3. Theoretically valid for rank correlation (Spearman IC)

    Parameters
    ----------
    predictions : Union[pl.Series, pd.Series, NDArray]
        Model predictions or scores
    returns : Union[pl.Series, pd.Series, NDArray]
        Forward returns corresponding to predictions
    n_samples : int, default 1000
        Number of bootstrap samples
    return_details : bool, default False
        Whether to return detailed statistics
    seed : int or np.random.Generator or None, default 0
        Source of randomness for the bootstrap, forwarded to
        ``stationary_bootstrap_ic``. The default makes a repeated call on the
        same data return the same p-value, so a Benjamini-Hochberg count taken
        from those p-values reproduces.

    Returns
    -------
    Union[dict, float]
        If return_details=False: t-statistic (IC / bootstrap_std)
        If return_details=True: dict with 'ic', 'bootstrap_std', 't_stat',
            'p_value', 'ci_lower', 'ci_upper'

    Examples
    --------
    >>> predictions = np.random.randn(252)
    >>> returns = 0.1 * predictions + np.random.randn(252) * 0.5
    >>> result = robust_ic(predictions, returns, return_details=True)
    >>> print(f"IC: {result['ic']:.3f}, t-stat: {result['t_stat']:.3f}")

    References
    ----------
    .. [1] Politis, D.N. & Romano, J.P. (1994). "The Stationary Bootstrap."
           Journal of the American Statistical Association 89:1303-1313.
    """
    bootstrap_result = stationary_bootstrap_ic(
        predictions, returns, n_samples=n_samples, return_details=True, seed=seed
    )
    assert isinstance(bootstrap_result, dict)

    if not return_details:
        if bootstrap_result["bootstrap_std"] > 0:
            return bootstrap_result["ic"] / bootstrap_result["bootstrap_std"]
        return np.nan

    # Compute t-statistic
    t_stat = (
        bootstrap_result["ic"] / bootstrap_result["bootstrap_std"]
        if bootstrap_result["bootstrap_std"] > 0
        else np.nan
    )

    return {
        "ic": bootstrap_result["ic"],
        "bootstrap_std": bootstrap_result["bootstrap_std"],
        "t_stat": t_stat,
        "p_value": bootstrap_result.get("p_value", np.nan),
        "ci_lower": bootstrap_result.get("ci_lower", np.nan),
        "ci_upper": bootstrap_result.get("ci_upper", np.nan),
    }
```

            whites_reality_check

```python
whites_reality_check(
    returns_benchmark,
    returns_strategies,
    bootstrap_samples=1000,
    block_size=None,
    random_state=None,
)
```

        Perform White's Reality Check for multiple strategy comparison.
Tests whether any strategy significantly outperforms a benchmark after
adjusting for multiple comparisons and data mining bias. Uses stationary
bootstrap to preserve temporal dependencies.
Parameters
returns_benchmark : Union[pl.Series, pd.Series, NDArray]
    Benchmark strategy returns
returns_strategies : Union[pd.DataFrame, pl.DataFrame, NDArray]
    Returns for multiple strategies being tested
bootstrap_samples : int, default 1000
    Number of bootstrap samples for null distribution
block_size : Optional[int], default None
    Block size for stationary bootstrap. If None, uses optimal size
random_state : Optional[int], default None
    Random seed for reproducible results
Returns
dict
    Dictionary with 'test_statistic', 'p_value', 'critical_values',
    'best_strategy_performance', 'null_distribution'
Notes
Test Hypothesis:
- H0: No strategy beats the benchmark (max E[r_i - r_benchmark] <= 0)
- H1: At least one strategy beats the benchmark
Interpretation:
- p_value < 0.05: Reject H0, at least one strategy beats benchmark
- p_value >= 0.05: Cannot reject H0, no evidence of outperformance
Examples

benchmark_returns = np.random.normal(0.001, 0.02, 252)
strategy_returns = np.random.normal(0.002, 0.02, (252, 10))
result = whites_reality_check(benchmark_returns, strategy_returns)
print(f"Reality Check p-value: {result['p_value']:.3f}")

References
White, H. (2000). "A Reality Check for Data Snooping."
Econometrica, 68(5), 1097-1126.

              Source code in src/ml4t/diagnostic/evaluation/stats/reality_check.py
```python
 26
 27
 28
 29
 30
 31
 32
 33
 34
 35
 36
 37
 38
 39
 40
 41
 42
 43
 44
 45
 46
 47
 48
 49
 50
 51
 52
 53
 54
 55
 56
 57
 58
 59
 60
 61
 62
 63
 64
 65
 66
 67
 68
 69
 70
 71
 72
 73
 74
 75
 76
 77
 78
 79
 80
 81
 82
 83
 84
 85
 86
 87
 88
 89
 90
 91
 92
 93
 94
 95
 96
 97
 98
 99
100
101
102
103
104
105
106
107
108
109
110
111
112
113
114
115
116
117
118
119
120
121
122
123
124
125
126
127
128
129
130
131
132
133
134
135
136
137
138
139
140
141
142
143
144
145
146
147
148
149
150
151
```
```python
def whites_reality_check(
    returns_benchmark: Union[pl.Series, pd.Series, "NDArray[Any]"],
    returns_strategies: Union[pd.DataFrame, pl.DataFrame, "NDArray[Any]"],
    bootstrap_samples: int = 1000,
    block_size: int | None = None,
    random_state: int | None = None,
) -> dict[str, Any]:
    """Perform White's Reality Check for multiple strategy comparison.

    Tests whether any strategy significantly outperforms a benchmark after
    adjusting for multiple comparisons and data mining bias. Uses stationary
    bootstrap to preserve temporal dependencies.

    Parameters
    ----------
    returns_benchmark : Union[pl.Series, pd.Series, NDArray]
        Benchmark strategy returns
    returns_strategies : Union[pd.DataFrame, pl.DataFrame, NDArray]
        Returns for multiple strategies being tested
    bootstrap_samples : int, default 1000
        Number of bootstrap samples for null distribution
    block_size : Optional[int], default None
        Block size for stationary bootstrap. If None, uses optimal size
    random_state : Optional[int], default None
        Random seed for reproducible results

    Returns
    -------
    dict
        Dictionary with 'test_statistic', 'p_value', 'critical_values',
        'best_strategy_performance', 'null_distribution'

    Notes
    -----
    **Test Hypothesis**:
    - H0: No strategy beats the benchmark (max E[r_i - r_benchmark] <= 0)
    - H1: At least one strategy beats the benchmark

    **Interpretation**:
    - p_value < 0.05: Reject H0, at least one strategy beats benchmark
    - p_value >= 0.05: Cannot reject H0, no evidence of outperformance

    Examples
    --------
    >>> benchmark_returns = np.random.normal(0.001, 0.02, 252)
    >>> strategy_returns = np.random.normal(0.002, 0.02, (252, 10))
    >>> result = whites_reality_check(benchmark_returns, strategy_returns)
    >>> print(f"Reality Check p-value: {result['p_value']:.3f}")

    References
    ----------
    White, H. (2000). "A Reality Check for Data Snooping."
    Econometrica, 68(5), 1097-1126.
    """
    # Convert inputs
    benchmark = DataFrameAdapter.to_numpy(returns_benchmark).flatten()

    if isinstance(returns_strategies, pd.DataFrame | pl.DataFrame):
        strategies = DataFrameAdapter.to_numpy(returns_strategies)
        if strategies.ndim == 1:
            strategies = strategies.reshape(-1, 1)
    else:
        strategies = np.array(returns_strategies)
        if strategies.ndim == 1:
            strategies = strategies.reshape(-1, 1)

    n_periods, n_strategies = strategies.shape

    if len(benchmark) != n_periods:
        raise ValueError("Benchmark and strategies must have same number of periods")

    # Calculate relative performance (strategies vs benchmark)
    relative_returns = strategies - benchmark.reshape(-1, 1)

    # Test statistic: maximum mean relative performance
    mean_relative_returns = np.mean(relative_returns, axis=0)
    test_statistic = np.max(mean_relative_returns)
    best_strategy_idx = np.argmax(mean_relative_returns)

    # Bootstrap null distribution. The generator is local: seeding numpy's global
    # state would reach every other draw in the process, and leave the caller's
    # stream advanced by however many blocks this happened to need.
    rng = np.random.default_rng(random_state)

    # Optimal block size for stationary bootstrap (rule of thumb)
    if block_size is None:
        block_size = max(1, int(n_periods ** (1 / 3)))

    null_dist_list: list[float] = []

    for _ in range(bootstrap_samples):
        # Stationary bootstrap resampling
        bootstrap_indices = _stationary_bootstrap_indices(n_periods, float(block_size), rng)

        # Resample relative returns
        bootstrap_means = np.mean(relative_returns[bootstrap_indices], axis=0)

        # Impose the null by recentring on the ORIGINAL sample means, as in White
        # (2000), p. 1105: V*_l = max_k n^(1/2) (f*_k - f_k). Subtracting the bootstrap
        # sample's own means instead drives every column mean to zero, so the null
        # collapses onto float error and the test rejects for any positive statistic.
        bootstrap_max = np.max(bootstrap_means - mean_relative_returns)
        null_dist_list.append(float(bootstrap_max))

    null_distribution = np.array(null_dist_list)

    # Calculate p-value
    p_value = np.mean(null_distribution >= test_statistic)

    # Calculate critical values
    critical_values = {
        "90%": np.percentile(null_distribution, 90),
        "95%": np.percentile(null_distribution, 95),
        "99%": np.percentile(null_distribution, 99),
    }

    return {
        "test_statistic": float(test_statistic),
        "p_value": float(p_value),
        "critical_values": critical_values,
        "best_strategy_idx": int(best_strategy_idx),
        "best_strategy_performance": float(mean_relative_returns[best_strategy_idx]),
        "null_distribution": null_distribution,
        "n_strategies": n_strategies,
        "n_periods": n_periods,
    }
```

Integration
The integration surface focuses on contracts and the ml4t-backtest bridge:

Category
Objects

Contracts
TradeRecord, DataQualityReport, DataQualityMetrics, DataAnomaly, BacktestReportMetadata

Backtest bridge
compute_metrics_from_result, analyze_backtest_result, portfolio_analysis_from_result

Tearsheet generation
generate_tearsheet_from_result, profile_from_run_artifacts, generate_tearsheet_from_run_artifacts

analyze_backtest_result(result).occupancy provides timeline, metrics and
coverage. Exposure fractions require finite positive equity and finite
exposures. Undefined ratios remain null; normalized aggregates use defined
snapshots only. Raw exposure amounts and position counts remain available.
Coverage names the total and normalized sample sizes; an empty observed window
has no estimates. See the executed exposure workflow
for the zero/negative-equity behavior and full performance-report restriction.
The profile's activity provides metrics, turnover_timeline,
rebalance_summary and coverage. Turnover/cost-drag ratios require finite
positive equity; raw execution totals remain available otherwise. The turnover
mean uses defined active observations only. Coverage discloses both all-observation
and active-observation sample sizes. The result-to-report bridge retains this
definition instead of replacing it with a producer summary's turnover convention.
The executed transaction workflow
describes the current timestamp/NAV denominator and remaining session/cost gaps.
Visualization
The visualization namespace is Plotly-first and grouped by workflow:

Area
Representative functions

Cross-validation
plot_cv_folds

Signal analysis
plot_ic_ts, plot_quantile_returns_bar, SignalDashboard, MultiSignalDashboard

Portfolio analysis
create_portfolio_dashboard, plot_portfolio_cumulative_returns, plot_monthly_returns_heatmap, plot_drawdown_underwater, plot_rolling_sharpe

Factor analysis
plot_factor_betas_bar, plot_rolling_betas, plot_return_attribution_waterfall

Reporting
combine_figures_to_html, generate_combined_report, export_figures_to_pdf

The existing portfolio dashboard accepts explicit prepared holdings. See
holdings report input, units and availability.

            create_portfolio_dashboard

```python
create_portfolio_dashboard(
    analysis,
    theme=None,
    include_positions=True,
    include_transactions=True,
    include_benchmark=True,
    height_per_row=300,
    width=None,
    *,
    holdings=None,
    transactions=None,
    capacity=None,
    intraday=None,
    stress=None,
    live=None,
    wealth_cones=None,
)
```

        Create a return dashboard with optional prepared holdings.
Includes:
- Performance metrics summary
- Cumulative returns chart
- Drawdown underwater curve
- Rolling Sharpe ratio
- Rolling volatility
- Monthly returns heatmap
- Returns distribution
- Prepared holdings panels when supplied and requested
Parameters
analysis : PortfolioAnalysis
    Portfolio analysis object with returns data
theme : str, optional
    Plot theme ("default", "dark", "print", "presentation")
include_positions : bool, default True
    Render explicit holdings, or record why preparation is required
include_transactions : bool, default True
    Render explicitly prepared transactions, or explain missing preparation
include_benchmark : bool, default True
    Include benchmark comparison (if benchmark available)
height_per_row : int, default 300
    Height per subplot row
width : int, optional
    Figure width
holdings : HoldingsAnalysisResult, optional
    Explicitly prepared complete holdings on this analysis's exact observation
    keys. Computed analytics are rendered without inferring NAV or positions.
    Requested but absent results have an explicit availability reason.
transactions : TransactionAnalysisResult, optional
    Prepared actual execution activity and incremental-cost scenarios.
capacity : CapacityAnalysisResult, optional
    Prepared supplied-market liquidity and hypothetical capital scenarios.
    Exact observation keys and any supplied returns must match this analysis.
intraday : HoldingsAnalysisResult, optional
    Explicit complete intraday snapshots on their own observation clock.
    They are not resampled or joined onto return/EOD observations. Reported
    maxima describe this supplied sample, not continuous-time peak exposure.
    Explicit estimated_intraday projections instead use daily labels and
    distinct estimated panels; they are not promoted to observed account facts.
Returns
PortfolioTearSheet
    Figures, metrics, owned holdings and explicit component availability
Examples

analysis = PortfolioAnalysis(returns=daily_returns)
tear_sheet = create_portfolio_dashboard(analysis)
tear_sheet.show()  # Display in notebook
tear_sheet.save_html("report.html")  # Export to file

              Source code in src/ml4t/diagnostic/visualization/portfolio/dashboard.py
```python
374
375
376
377
378
379
380
381
382
383
384
385
386
387
388
389
390
391
392
393
394
395
396
397
398
399
400
401
402
403
404
405
406
407
408
409
410
411
412
413
414
415
416
417
418
419
420
421
422
423
424
425
426
427
428
429
430
431
432
433
434
435
436
437
438
439
440
441
442
443
444
445
446
447
448
449
450
451
452
453
454
455
456
457
458
459
460
461
462
463
464
465
466
467
468
469
470
471
472
473
474
475
476
477
478
479
480
481
482
483
484
485
486
487
488
489
490
491
492
493
494
495
496
497
498
499
500
501
502
503
504
505
506
507
508
509
510
511
512
513
514
515
516
517
518
519
520
521
522
523
524
525
526
527
528
529
530
531
532
533
534
535
536
537
538
539
540
541
542
543
544
545
546
547
548
549
550
551
552
553
554
555
556
557
558
559
560
561
562
563
564
565
566
567
568
569
570
571
572
573
574
575
576
577
578
579
580
581
582
583
584
585
586
587
588
589
590
591
592
593
594
595
596
597
598
599
600
601
602
603
604
605
606
607
608
609
610
611
612
613
614
615
616
617
618
619
620
621
622
623
624
625
626
627
628
629
630
631
632
633
634
635
636
637
638
639
640
641
642
643
644
645
646
647
648
649
650
651
652
653
654
655
656
657
658
659
660
661
662
663
664
665
666
667
668
669
670
671
672
673
674
675
676
677
678
679
680
681
682
683
684
685
686
687
688
689
690
691
692
693
694
695
696
697
698
699
700
701
702
703
704
705
706
707
708
709
710
711
712
713
714
715
716
717
718
719
720
721
722
723
724
725
726
727
728
729
730
731
732
733
734
735
736
737
738
739
740
741
742
743
744
745
746
747
748
749
750
751
752
753
754
755
756
757
758
759
760
761
762
763
764
765
766
767
768
769
770
```
```python
def create_portfolio_dashboard(
    analysis: PortfolioAnalysis,
    theme: str | None = None,
    include_positions: bool = True,
    include_transactions: bool = True,
    include_benchmark: bool = True,
    height_per_row: int = 300,
    width: int | None = None,
    *,
    holdings: HoldingsAnalysisResult | None = None,
    transactions: TransactionAnalysisResult | None = None,
    capacity: CapacityAnalysisResult | None = None,
    intraday: HoldingsAnalysisResult | None = None,
    stress: PortfolioRegimeResult | None = None,
    live: PortfolioRegimeResult | None = None,
    wealth_cones: WealthConeResult | None = None,
) -> PortfolioTearSheet:
    """Create a return dashboard with optional prepared holdings.

    Includes:
    - Performance metrics summary
    - Cumulative returns chart
    - Drawdown underwater curve
    - Rolling Sharpe ratio
    - Rolling volatility
    - Monthly returns heatmap
    - Returns distribution
    - Prepared holdings panels when supplied and requested

    Parameters
    ----------
    analysis : PortfolioAnalysis
        Portfolio analysis object with returns data
    theme : str, optional
        Plot theme ("default", "dark", "print", "presentation")
    include_positions : bool, default True
        Render explicit holdings, or record why preparation is required
    include_transactions : bool, default True
        Render explicitly prepared transactions, or explain missing preparation
    include_benchmark : bool, default True
        Include benchmark comparison (if benchmark available)
    height_per_row : int, default 300
        Height per subplot row
    width : int, optional
        Figure width
    holdings : HoldingsAnalysisResult, optional
        Explicitly prepared complete holdings on this analysis's exact observation
        keys. Computed analytics are rendered without inferring NAV or positions.
        Requested but absent results have an explicit availability reason.
    transactions : TransactionAnalysisResult, optional
        Prepared actual execution activity and incremental-cost scenarios.
    capacity : CapacityAnalysisResult, optional
        Prepared supplied-market liquidity and hypothetical capital scenarios.
        Exact observation keys and any supplied returns must match this analysis.
    intraday : HoldingsAnalysisResult, optional
        Explicit complete intraday snapshots on their own observation clock.
        They are not resampled or joined onto return/EOD observations. Reported
        maxima describe this supplied sample, not continuous-time peak exposure.
        Explicit estimated_intraday projections instead use daily labels and
        distinct estimated panels; they are not promoted to observed account facts.

    Returns
    -------
    PortfolioTearSheet
        Figures, metrics, owned holdings and explicit component availability

    Examples
    --------
    >>> analysis = PortfolioAnalysis(returns=daily_returns)
    >>> tear_sheet = create_portfolio_dashboard(analysis)
    >>> tear_sheet.show()  # Display in notebook
    >>> tear_sheet.save_html("report.html")  # Export to file
    """
    theme = validate_theme(theme)
    get_theme_config(theme)

    analysis.require_dates()
    availability = {
        "positions": {"status": "not_requested", "reason": "Position analysis was not requested."},
        "transactions": {
            "status": "unavailable" if include_transactions else "not_requested",
            "reason": "Supply transactions=analysis.compute_transaction_analysis(); actual fills and denominator methods are not inferred."
            if include_transactions
            else "Transaction analysis was not requested.",
        },
    }
    if analysis.input_data is not None:
        flows = analysis.input_data.metadata.get("source", {}).get("capital_flows")
        if flows is not None:
            total = sum(event["cash_delta"] for event in flows)
            availability["external_capital_flows"] = {
                "status": "available",
                "reason": f"{len(flows)} supplied external capital events; net cash flow {total:g} "
                "in account currency. Reported NAV includes these flows; investment wealth "
                "uses the producer's flow-adjusted net returns without subtracting fees again.",
                "events": deepcopy(flows),
                "net_cash_flow": total,
            }
    prepared = None
    prepared_transactions = None
    if capacity is not None:
        from ml4t.diagnostic.evaluation.portfolio_analysis import CapacityAnalysisResult

        if not isinstance(capacity, CapacityAnalysisResult):
            raise TypeError("capacity must be a prepared CapacityAnalysisResult")
        dates = capacity.timeline["date"]
        if dates.dtype != analysis.dates.dtype or not dates.equals(analysis.dates):
            raise ValueError("capacity must match the exact analysis observation keys")
        if not capacity.observations.is_empty() and not capacity.observations.equals(
            pl.DataFrame({"date": analysis.dates, "return": analysis.returns})
        ):
            raise ValueError("capacity must match the exact analysis return observations")
    prepared_intraday = None
    from .regime_plots import (
        regime_figures,
        validate_cone_result,
        validate_regime_result,
        wealth_cone_figure,
    )

    prepared_stress = None if stress is None else validate_regime_result(analysis, stress, "stress")
    prepared_live = None if live is None else validate_regime_result(analysis, live, "live")
    prepared_cones = None if wealth_cones is None else validate_cone_result(analysis, wealth_cones)
    for name, prepared_result in (
        ("stress", prepared_stress),
        ("live", prepared_live),
        ("wealth_cones", prepared_cones),
    ):
        availability[name] = {
            "status": "not_requested" if prepared_result is None else "available",
            "reason": "Supply the corresponding explicitly prepared native result."
            if prepared_result is None
            else None,
        }
    if intraday is not None:
        from ml4t.diagnostic.evaluation.portfolio_analysis import HoldingsAnalysisResult

        if not isinstance(intraday, HoldingsAnalysisResult):
            raise TypeError("intraday must be a prepared HoldingsAnalysisResult")
        estimated = intraday.snapshot_kind == "estimated_intraday"
        valid_clock = isinstance(intraday.timeline["date"].dtype, pl.Datetime) or (
            estimated and intraday.timeline["date"].dtype == pl.Date
        )
        if intraday.snapshot_kind not in {"intraday", "estimated_intraday"} or not valid_clock:
            raise ValueError(
                "intraday requires actual Datetime instants, or an explicitly labeled estimated_intraday daily projection; EOD/date labels cannot become observed intraday peaks"
            )
        prepared_intraday = deepcopy(intraday)
        availability["intraday"] = {
            "status": "available" if intraday.timeline.height else "empty",
            "reason": "Explicit retrospective daily transaction-notional estimate; not observed or reconstructed marked account peaks."
            if estimated
            else "Independent supplied intraday clock; no return/EOD resampling. Maximum "
            "over supplied observations, not a continuous-time maximum. Means/time-in-market "
            "describe observations, not elapsed-time weighting.",
        }
    if include_transactions and transactions is not None:
        from ml4t.diagnostic.evaluation.portfolio_analysis import TransactionAnalysisResult

        if not isinstance(transactions, TransactionAnalysisResult):
            raise TypeError("transactions must be a prepared TransactionAnalysisResult")
        expected = pl.DataFrame({"date": analysis.dates, "return": analysis.returns})
        if not transactions.observations.equals(expected):
            raise ValueError("transactions must match the exact analysis return observations")
        prepared_transactions = deepcopy(transactions)
        availability["transactions"] = {"status": "available", "reason": None}
    if include_positions:
        if holdings is None:
            availability["positions"] = {
                "status": "unavailable",
                "reason": "Supply holdings=analysis.compute_holdings_analysis(valuations, complete_snapshots=True); NAV and snapshot completeness are not inferred.",
            }
        else:
            from ml4t.diagnostic.evaluation.portfolio_analysis import HoldingsAnalysisResult
            from ml4t.diagnostic.evaluation.portfolio_analysis.inputs import date_index

            if not isinstance(holdings, HoldingsAnalysisResult):
                raise TypeError("holdings must be a prepared HoldingsAnalysisResult")
            actual, expected = date_index(holdings.timeline["date"]), date_index(analysis.dates)
            if (holdings.timeline["date"].dtype == pl.Date) != (analysis.dates.dtype == pl.Date):
                raise ValueError(
                    "holdings observation keys must preserve Date labels versus Datetime values"
                )
            if (
                len(actual) != len(expected)
                or actual.tz != expected.tz
                or not (actual == expected).all()
            ):
                raise ValueError(
                    "holdings must match the exact analysis observation keys and timezone"
                )
            prepared = deepcopy(holdings)
            availability["positions"] = {"status": "available", "reason": None}
    # Compute all metrics
    metrics = analysis.compute_summary_stats()

    # Import visualization functions
    from .drawdown_plots import (
        plot_drawdown_periods,
        plot_drawdown_underwater,
    )
    from .returns_plots import (
        plot_annual_returns_bar,
        plot_cumulative_returns,
        plot_monthly_returns_heatmap,
        plot_returns_distribution,
    )
    from .risk_plots import (
        plot_rolling_beta,
        plot_rolling_sharpe,
        plot_rolling_volatility,
    )

    figures = {}

    # 1. Cumulative returns
    figures["Cumulative Returns"] = plot_cumulative_returns(
        analysis,
        theme=theme,
        show_benchmark=include_benchmark and analysis.has_benchmark,
        height=height_per_row,
        width=width,
    )

    # 2. Drawdown underwater
    figures["Drawdown"] = plot_drawdown_underwater(
        analysis,
        theme=theme,
        height=int(height_per_row * 0.8),
        width=width,
    )

    # 3. Rolling metrics
    rolling_result = analysis.compute_rolling_metrics(
        windows=[21, 63, 252],
        metrics=["sharpe", "volatility", "returns"],
    )

    figures["Rolling Sharpe Ratio"] = plot_rolling_sharpe(
        rolling_result=rolling_result,
        windows=[63, 252],
        theme=theme,
        height=height_per_row,
        width=width,
    )

    figures["Rolling Volatility"] = plot_rolling_volatility(
        rolling_result=rolling_result,
        windows=[21, 63, 252],
        theme=theme,
        height=height_per_row,
        width=width,
    )

    # 4. Rolling beta (if benchmark available)
    if include_benchmark and analysis.has_benchmark:
        beta_rolling = analysis.compute_rolling_metrics(
            windows=[126],
            metrics=["beta"],
        )
        figures["Rolling Beta"] = plot_rolling_beta(
            rolling_result=beta_rolling,
            window=126,
            theme=theme,
            height=height_per_row,
            width=width,
        )

    # 5. Annual returns
    figures["Annual Returns"] = plot_annual_returns_bar(
        analysis,
        theme=theme,
        show_benchmark=include_benchmark and analysis.has_benchmark,
        height=height_per_row,
        width=width,
    )

    # 6. Monthly returns heatmap
    figures["Monthly Returns Heatmap"] = plot_monthly_returns_heatmap(
        analysis,
        theme=theme,
        height=int(height_per_row * 1.2),
        width=width,
    )

    # 7. Returns distribution
    figures["Returns Distribution"] = plot_returns_distribution(
        analysis,
        theme=theme,
        height=height_per_row,
        width=width,
    )
    availability["normal_fit"] = deepcopy(figures["Returns Distribution"].layout.meta["normal_fit"])

    # 8. Top drawdowns
    figures["Top Drawdowns"] = plot_drawdown_periods(
        analysis,
        top_n=5,
        theme=theme,
        height=height_per_row,
        width=width,
    )

    if prepared is not None:
        from .holdings_plots import _holdings_figures

        position_figures, position_availability = _holdings_figures(
            prepared, theme, height_per_row, width
        )
        figures.update(position_figures)
        availability.update(position_availability)
    if prepared_transactions is not None:
        from .transaction_plots import _transaction_figures

        transaction_figures, transaction_availability = _transaction_figures(
            prepared_transactions, theme, height_per_row, width
        )
        figures.update(transaction_figures)
        availability.update(transaction_availability)
    if capacity is not None:
        from .capacity_plots import _capacity_figures

        capacity_figures, capacity_availability = _capacity_figures(
            capacity, theme, height_per_row, width, analysis._periods_per_year, analysis._risk_free
        )
        figures.update(capacity_figures)
        availability.update(capacity_availability)
    if prepared_intraday is not None and prepared_intraday.timeline.height:
        from .holdings_plots import _holdings_figures

        intraday_figures, intraday_availability = _holdings_figures(
            prepared_intraday, theme, height_per_row, width, sample_axis=True
        )
        for name, fig in intraday_figures.items():
            estimated = prepared_intraday.snapshot_kind == "estimated_intraday"
            meta = dict(fig.layout.meta or {})
            meta.update(
                analysis="estimated_intraday" if estimated else "prepared_intraday",
                description=(
                    "Retrospective daily transaction-notional estimate, not observed positions or continuous marked peaks. Daily labels are not intraday instants; selected execution times and exact sample membership stay in the export. "
                    if estimated
                    else "Independent prepared intraday observations; no EOD/return-grid compression. "
                    "Maxima describe the observed sample, not continuous-time peaks. "
                    "Time-series axes show observation order, not elapsed spacing; exact instants remain on hover/export. "
                )
                + meta.get("description", ""),
            )
            fig.update_layout(meta=meta)
            figures[("Estimated Intraday " if estimated else "Intraday ") + name] = fig
        availability.update(
            {"intraday_" + name: value for name, value in intraday_availability.items()}
        )
    if prepared_stress is not None:
        figures.update(
            regime_figures(prepared_stress, "Stress samples", theme, height_per_row, width)
        )
    if prepared_live is not None:
        figures.update(
            regime_figures(prepared_live, "Live regime samples", theme, height_per_row, width)
        )
    if prepared_cones is not None:
        figures["Training-only wealth cones"] = wealth_cone_figure(
            prepared_cones, theme, height_per_row, width
        )
    for name, fig in figures.items():
        fig.update_layout(font_size=14, title_font_size=16, legend_font_size=14)
        fig.update_xaxes(tickfont_size=14, title_font_size=14)
        fig.update_yaxes(tickfont_size=14, title_font_size=14)
        fig.update_annotations(font_size=13)
        for trace in fig.data:
            if hasattr(trace, "colorbar"):
                trace.update(colorbar_tickfont_size=14, colorbar_title_font_size=14)
            if trace.type == "heatmap":
                trace.update(textfont_size=14)
        if width is None:
            wide_matrix = name == "Monthly Returns Heatmap"
            fig.update_layout(width=1000 if wide_matrix else None, autosize=not wide_matrix)
        if name == "Monthly Returns Heatmap":
            fig.update_layout(
                meta={
                    "description": "Monthly values compound the supplied observations. Scroll horizontally to read all months on narrow screens."
                }
            )

    return PortfolioTearSheet(
        metrics=metrics,
        figures=figures,
        _analysis=analysis,
        holdings=prepared,
        availability=availability,
        transactions=prepared_transactions,
        capacity=capacity,
        intraday=prepared_intraday,
        stress=prepared_stress,
        live=prepared_live,
        wealth_cones=prepared_cones,
    )
```

            PortfolioTearSheet

      dataclass

```python
PortfolioTearSheet(
    metrics,
    figures=dict(),
    html_content=None,
    _analysis=None,
    holdings=None,
    availability=dict(),
    transactions=None,
    capacity=None,
    round_trips=None,
    round_trip_statistics=None,
    round_trip_attribution=None,
    intraday=None,
    stress=None,
    live=None,
    wealth_cones=None,
)
```

        Portfolio figures, owned prepared holdings and availability.
Provides methods to display in notebooks, export to HTML,
and access individual figures.

Attributes:

          Name
          Type
          Description

            metrics

                  PortfolioMetrics | None

                Portfolio performance metrics

            figures

                  dict[str, Figure]

                Dictionary of individual Plotly figures

            html_content

                  str | None

                Pre-rendered HTML content (if generated)

            holdings

                  HoldingsAnalysisResult | None

                Independent prepared snapshot, or None if absent or disabled

            availability

                  dict[str, dict[str, Any]]

                Component statuses and reasons for unavailable/disabled analysis

            show

```python
show(compact=False)
```

        Display tear sheet in Jupyter notebook or browser.
In Jupyter: renders the 4-panel overview inline (compact=True) or
displays all individual figures (compact=False).
Individual figures use Plotly's configured renderer. Compact mode is
the existing returns-only overview, not the prepared holdings report.
Parameters
compact : bool, default False
    If True, show 4-panel overview only. If False, show all figures.

              Source code in src/ml4t/diagnostic/visualization/portfolio/dashboard.py
```python
120
121
122
123
124
125
126
127
128
129
130
131
132
133
134
135
136
137
138
139
140
141
142
143
144
145
146
147
148
149
150
151
152
153
154
155
156
157
158
159
160
161
162
163
```
```python
def show(self, compact: bool = False) -> None:
    """Display tear sheet in Jupyter notebook or browser.

    In Jupyter: renders the 4-panel overview inline (compact=True) or
    displays all individual figures (compact=False).
    Individual figures use Plotly's configured renderer. Compact mode is
    the existing returns-only overview, not the prepared holdings report.

    Parameters
    ----------
    compact : bool, default False
        If True, show 4-panel overview only. If False, show all figures.
    """
    if compact and self._analysis is not None:
        fig = create_simple_dashboard(self._analysis)
        fig.show()
        return

    # Try Jupyter inline display first
    try:
        from IPython.display import HTML, display

        if self.metrics is not None:
            display(HTML(f"<pre>{escape(self.metrics.summary())}</pre>"))
        if self.availability:
            display(HTML(self._availability_html()))
        for tables in self._prepared_tables_html():
            display(HTML(tables))
        for fig in self.figures.values():
            _display_figure(fig).show()
    except ImportError:
        # Terminal fallback: print metrics, show each figure
        if self.metrics is not None:
            print(self.metrics.summary())
        if self.round_trip_statistics is not None:
            for name, table in self.round_trip_statistics.tables.items():
                print(name, table, sep="\n")
        for name, info in self.availability.items():
            if info.get("reason") or info["status"] != "available":
                print(f"{name.replace('_', ' ')}: {info['status']}. {info.get('reason') or ''}")
        print()
        for name, fig in self.figures.items():
            print(f"\n  {name}")
            _display_figure(fig).show()
```

            save_html

```python
save_html(path, include_plotlyjs='cdn', full_html=True)
```

        Save HTML with embedded or linked Plotly.js.
Parameters
path : str or Path
    Output file path
include_plotlyjs : bool or str, default "cdn"
    How to include Plotly.js:
    - True: Embed full library (~3MB)
    - "cdn": Link to CDN (smaller file, requires internet)
    - False: Don't include (for embedding in larger page)
full_html : bool, default True
    Include full HTML structure (<!DOCTYPE>, , etc.)

              Source code in src/ml4t/diagnostic/visualization/portfolio/dashboard.py
```python
165
166
167
168
169
170
171
172
173
174
175
176
177
178
179
180
181
182
183
184
185
186
187
188
189
190
191
192
193
194
195
196
197
198
199
200
201
202
203
204
205
206
207
208
209
210
211
212
213
214
215
216
217
218
219
220
221
222
223
224
225
226
227
228
229
230
231
232
233
234
235
236
237
238
239
240
241
242
243
244
245
246
247
248
249
250
251
252
253
254
255
256
257
258
259
260
261
262
263
264
265
266
267
268
269
270
271
272
273
274
275
276
277
278
279
280
281
282
283
284
285
286
287
288
289
290
291
292
293
294
295
296
297
298
```
```python
    def save_html(
        self,
        path: str | Path,
        include_plotlyjs: bool | str = "cdn",
        full_html: bool = True,
    ) -> None:
        """Save HTML with embedded or linked Plotly.js.

        Parameters
        ----------
        path : str or Path
            Output file path
        include_plotlyjs : bool or str, default "cdn"
            How to include Plotly.js:
            - True: Embed full library (~3MB)
            - "cdn": Link to CDN (smaller file, requires internet)
            - False: Don't include (for embedding in larger page)
        full_html : bool, default True
            Include full HTML structure (<!DOCTYPE>, <head>, etc.)
        """
        path = Path(path)

        # Build HTML content
        html_parts = []

        if full_html:
            html_parts.append(f"""<!DOCTYPE html>
<html>
<head>
    <meta charset="utf-8">
    <meta name="viewport" content="width=device-width, initial-scale=1">
    <title>Portfolio Tear Sheet</title>
    <style>
        body {{
            font-family: 'DM Sans', 'DejaVu Sans', -apple-system, sans-serif;
            max-width: 1400px;
            margin: 0 auto;
            padding: 20px;
            background: {COLORS["bg_light"]};
            color: {COLORS["blue"]};
        }}
        .metrics-summary {{
            background: white;
            border-radius: 8px;
            padding: 20px;
            margin-bottom: 20px;
            box-shadow: 0 2px 4px rgba(10,22,40,0.08);
            overflow-wrap: anywhere;
        }}
        .metrics-summary pre {{
            font-family: 'JetBrains Mono', 'Monaco', 'Consolas', monospace;
            font-size: 13px;
            line-height: 1.5;
            color: {COLORS["neutral"]};
            white-space: pre-wrap;
            overflow-wrap: anywhere;
        }}
        body > .plot-container {{
            background: white;
            border-radius: 8px;
            padding: 15px;
            margin-bottom: 20px;
            box-shadow: 0 2px 4px rgba(10,22,40,0.08);
            overflow-x: auto;
        }}
        h1 {{
            color: {COLORS["blue"]};
            border-bottom: 2px solid {COLORS["amber"]};
            padding-bottom: 10px;
        }}
        h2, h3 {{
            color: {COLORS["slate"]};
            margin-top: 0;
            font-size: 16px;
        }}
        .figure-note {{ font-size: 13px; line-height: 1.5; }}
        .capacity-table {{ border-collapse: collapse; font: inherit; font-size: 14px; }}
        .capacity-table th, .capacity-table td {{ padding: 6px 8px; text-align: left;
            border-bottom: 1px solid {COLORS["silver"]}; white-space: nowrap; }}
    </style>
</head>
<body>
    <h1>Portfolio Tear Sheet</h1>
""")

        # Add metrics summary
        if self.metrics is not None:
            html_parts.append(f"""
    <div class="metrics-summary">
        <h2>Performance Summary</h2>
        <pre>{escape(self.metrics.summary())}</pre>
    </div>
""")

        html_parts.append(self._availability_html())
        html_parts.extend(self._prepared_tables_html())

        # Add each figure
        for name, fig in self.figures.items():
            description = (fig.layout.meta or {}).get("description", "")
            fig = _display_figure(fig).update_layout(title=None)
            fig_html = fig.to_html(
                include_plotlyjs=include_plotlyjs
                if name == list(self.figures.keys())[0]
                else False,
                full_html=False,
            )
            html_parts.append(f"""
    <div class="plot-container">
        <h2>{escape(name)}</h2>
        <p class="figure-note">{escape(description)}</p>
        {fig_html}
    </div>
""")

        if full_html:
            html_parts.append("""
</body>
</html>
""")

        temporary = path.with_name(f".{path.name}.{uuid4().hex}.tmp")
        created = False
        try:
            with temporary.open("x", encoding="utf-8") as output:
                created = True
                output.write("".join(html_parts))
            if path.exists():
                temporary.chmod(S_IMODE(path.stat().st_mode))
            temporary.replace(path)
            created = False
        finally:
            if created:
                temporary.unlink(missing_ok=True)
```

            get_figures

```python
get_figures()
```

        Get dictionary of all figures.
Raw figure payloads retain native ID types. Report show/save_html applies
lossless categorical display labels to a copy before browser rendering.
Returns
dict[str, go.Figure]
    Named Plotly figures

              Source code in src/ml4t/diagnostic/visualization/portfolio/dashboard.py
```python
300
301
302
303
304
305
306
307
308
309
310
311
```
```python
def get_figures(self) -> dict[str, go.Figure]:
    """Get dictionary of all figures.

    Raw figure payloads retain native ID types. Report show/save_html applies
    lossless categorical display labels to a copy before browser rendering.

    Returns
    -------
    dict[str, go.Figure]
        Named Plotly figures
    """
    return self.figures.copy()
```

            to_dict

```python
to_dict()
```

        Get all underlying data as dictionary.
Returns
dict
    Contains metrics and figure data

              Source code in src/ml4t/diagnostic/visualization/portfolio/dashboard.py
```python
313
314
315
316
317
318
319
320
321
322
323
324
325
326
327
328
329
330
331
332
333
334
335
336
337
338
339
340
341
342
343
344
345
346
347
348
349
350
351
352
353
354
355
356
357
358
359
360
361
362
363
364
365
366
367
368
369
370
371
```
```python
def to_dict(self) -> dict[str, Any]:
    """Get all underlying data as dictionary.

    Returns
    -------
    dict
        Contains metrics and figure data
    """
    from .holdings_plots import _holdings_records
    from .round_trip_plots import _round_trip_export

    def holdings_dict(prepared: HoldingsAnalysisResult | None) -> dict[str, Any] | None:
        if prepared is None:
            return None
        return {
            "positions": _holdings_records(prepared.positions),
            "timeline": _holdings_records(prepared.timeline),
            "sectors": _holdings_records(prepared.sectors),
            "metrics": deepcopy(prepared.metrics),
            "coverage": deepcopy(prepared.coverage),
            "snapshot_kind": prepared.snapshot_kind,
            "metadata": deepcopy(prepared.metadata),
            "top_positions": {
                side: prepared.top_positions(side=side).to_dicts()
                for side in ["long", "short", "absolute"]
            },
        }

    return {
        "metrics": self.metrics.to_dict() if self.metrics is not None else None,
        "figures": {name: fig.to_dict() for name, fig in self.figures.items()},
        "holdings": holdings_dict(self.holdings),
        "intraday": holdings_dict(self.intraday),
        "availability": deepcopy(self.availability),
        "capacity": None if self.capacity is None else json.loads(self.capacity.to_json()),
        "round_trips": _round_trip_export(self),
        "stress": None if self.stress is None else json.loads(self.stress.to_json()),
        "live": None if self.live is None else json.loads(self.live.to_json()),
        "wealth_cones": None
        if self.wealth_cones is None
        else json.loads(self.wealth_cones.to_json()),
        "transactions": None
        if self.transactions is None
        else {
            "timeline": _holdings_records(self.transactions.timeline),
            "scenarios": _holdings_records(self.transactions.scenarios),
            "metrics": deepcopy(self.transactions.metrics),
            "metadata": deepcopy(self.transactions.metadata),
            "observations": _holdings_records(self.transactions.observations),
            "executions": [
                {**row, "timestamp": timestamp}
                for row, timestamp in zip(
                    self.transactions.executions.to_dicts(),
                    self.transactions.executions["timestamp"].cast(pl.String).to_list(),
                    strict=True,
                )
            ],
        },
    }
```

For task-by-task input conversion from Alphalens and Pyfolio, see the
migration guide. For a package-layout overview,
see the Architecture page.
