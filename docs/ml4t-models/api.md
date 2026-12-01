<!-- vendored from https://ml4trading.io/docs/models/api/ on 2026-12-01; upstream page text, navigation stripped -->
# ml4t-models — api

source: https://ml4trading.io/docs/models/api/

API Reference
This reference is organized by stable import surface and by conceptual family.
Recommended Imports

Use case
Import surface

Notebook and exploratory work
ml4t.models

Structural model protocols
ml4t.models.api

Batch and result contracts
ml4t.models.types

Config objects
ml4t.models.configs

Cross-library handoff
ml4t.models.integration

Package Root
The package root re-exports the main model classes, configs, batches, results, and integration helpers.

            models

        Public package surface for ml4t-models.

            AssetMapper

              Bases: Protocol

        Protocol for mapping factor forecasts back to asset forecasts.

            AssetPredictionModel

              Bases: Protocol

        Protocol for direct asset-level predictive models.

            FactorForecaster

              Bases: Protocol

        Protocol for factor-premium forecasters.

            LatentFactorModel

              Bases: Protocol

        Protocol for structural latent-factor estimators.

            PortfolioModel

              Bases: Protocol

        Protocol for end-to-end portfolio learners.

            PortfolioPostprocessor

              Bases: Protocol

        Protocol for portfolio-weight post-processing hooks.

            StochasticDiscountFactorEstimator

              Bases: Protocol

        Protocol for stochastic discount factor models with weight-native outputs.

            SAEModel

```python
SAEModel(config)
```

              Bases: BaseAssetPredictionModel[SAEConfig]

        Checkpointed supervised autoencoder for direct asset prediction.

                    Source code in src/ml4t/models/asset_prediction/sae.py
```python
42
43
44
45
46
47
```
```python
def __init__(self, config: SAEConfig) -> None:
    super().__init__(config)
    self._checkpoint_states: dict[int, dict[str, Any]] = {}
    self._n_features: int | None = None
    self._asset_ids: tuple[str, ...] = ()
    self._history: tuple[dict[str, float | str], ...] = ()
```

            AR1ForecasterConfig

      dataclass

```python
AR1ForecasterConfig(seed=42, device='cpu', dtype='float64')
```

              Bases: BaseModelConfig

        Config for per-factor AR(1) forecasts.

            CAEConfig

      dataclass

```python
CAEConfig(
    seed=42,
    device="cpu",
    dtype="float64",
    n_factors=5,
    task_type="regression",
    hidden_units=(32,),
    n_ensemble=1,
    n_epochs=50,
    checkpoint_interval=5,
    checkpoint_epochs=(),
    default_checkpoint=None,
    lr=0.001,
    lambda_l1=0.0001,
    batch_size=10000,
)
```

              Bases: LatentFactorConfig

        Config for conditional autoencoders.

            DeepPortfolioConfig

      dataclass

```python
DeepPortfolioConfig(
    seed=42,
    device="cpu",
    dtype="float64",
    turnover_penalty=0.0,
    dropout=0.1,
    asset_embedding_dim=8,
    group_embedding_dim=4,
    use_group_embedding=False,
    use_cost_in_context=False,
    vvsn_hidden_dim=64,
    batch_size=16,
    learning_rate=0.0001,
    weight_decay=0.0001,
    max_grad_norm=1.0,
    annualization_factor=252.0,
    sharpe_eps=1e-08,
    gamma_cost=0.5,
    softmin_tau=0.2,
    softmin_lambda=0.1,
    burn_in=0,
    max_iters=200,
    eval_every=10,
    metric_ema_alpha=0.45,
    metric_min_delta=0.001,
    early_stopping_patience=20,
    early_stopping_burn_in_iters=20,
    checkpoint_every=10,
    checkpoint_steps=(),
    default_checkpoint=None,
    d_model=64,
    n_heads=2,
    lstm_layers=1,
    temporal_mha_layers=1,
    cross_attention_heads=2,
    cross_attention_lag=1,
    macro_gnn_heads=2,
    adapter_hidden_mult=2,
)
```

              Bases: PortfolioConfig

        Config for DeePM-style end-to-end portfolio learners.

            EWMABaseForecasterConfig

      dataclass

```python
EWMABaseForecasterConfig(
    seed=42, device="cpu", dtype="float64", half_life=12.0
)
```

              Bases: BaseModelConfig

        Config for EWMA factor-premium forecasts.

            ExpandingMeanForecasterConfig

      dataclass

```python
ExpandingMeanForecasterConfig(
    seed=42, device="cpu", dtype="float64"
)
```

              Bases: BaseModelConfig

        Config for the historical-mean factor-premium baseline.

            IPCAConfig

      dataclass

```python
IPCAConfig(
    seed=42,
    device="cpu",
    dtype="float64",
    n_factors=5,
    max_iter=10000,
    tol=1e-06,
    factor_ridge=1e-06,
    gamma_ridge=1e-06,
)
```

              Bases: LatentFactorConfig

        Config for IPCA.

            LinearPortfolioConfig

      dataclass

```python
LinearPortfolioConfig(
    seed=42,
    device="cpu",
    dtype="float64",
    turnover_penalty=0.0,
    dropout=0.1,
    asset_embedding_dim=8,
    group_embedding_dim=4,
    use_group_embedding=False,
    use_cost_in_context=False,
    vvsn_hidden_dim=64,
    batch_size=16,
    learning_rate=0.0001,
    weight_decay=0.0001,
    max_grad_norm=1.0,
    annualization_factor=252.0,
    sharpe_eps=1e-08,
    gamma_cost=0.5,
    softmin_tau=0.2,
    softmin_lambda=0.1,
    burn_in=0,
    max_iters=200,
    eval_every=10,
    metric_ema_alpha=0.45,
    metric_min_delta=0.001,
    early_stopping_patience=20,
    early_stopping_burn_in_iters=20,
    checkpoint_every=10,
    checkpoint_steps=(),
    default_checkpoint=None,
    ridge_alpha=0.0001,
    fit_intercept=True,
    gross_exposure=1.0,
    net_exposure=0.0,
    max_abs_weight=None,
)
```

              Bases: PortfolioConfig

        Config for a pooled linear feature portfolio baseline.

            LSTMPortfolioConfig

      dataclass

```python
LSTMPortfolioConfig(
    seed=42,
    device="cpu",
    dtype="float64",
    turnover_penalty=0.0,
    dropout=0.1,
    asset_embedding_dim=8,
    group_embedding_dim=4,
    use_group_embedding=False,
    use_cost_in_context=False,
    vvsn_hidden_dim=64,
    batch_size=16,
    learning_rate=0.0001,
    weight_decay=0.0001,
    max_grad_norm=1.0,
    annualization_factor=252.0,
    sharpe_eps=1e-08,
    gamma_cost=0.5,
    softmin_tau=0.2,
    softmin_lambda=0.1,
    burn_in=0,
    max_iters=200,
    eval_every=10,
    metric_ema_alpha=0.45,
    metric_min_delta=0.001,
    early_stopping_patience=20,
    early_stopping_burn_in_iters=20,
    checkpoint_every=10,
    checkpoint_steps=(),
    default_checkpoint=None,
    hidden_size=64,
    n_layers=1,
)
```

              Bases: PortfolioConfig

        Starter config for a sequence-based portfolio learner.

            PCAConfig

      dataclass

```python
PCAConfig(
    seed=42, device="cpu", dtype="float64", n_factors=5
)
```

              Bases: LatentFactorConfig

        Config for PCA and related persistent-panel baselines.

            RPPCAConfig

      dataclass

```python
RPPCAConfig(
    seed=42,
    device="cpu",
    dtype="float64",
    n_factors=5,
    gamma=0.0,
    base_moment="second_moment",
    scale_by_asset_volatility=False,
    normalize_loadings="unit_length",
    orthogonalize_factors=False,
)
```

              Bases: LatentFactorConfig

        Config for risk-premium-aware PCA.

            SAEConfig

      dataclass

```python
SAEConfig(
    seed=42,
    device="cpu",
    dtype="float64",
    task_type="regression",
    bottleneck_dim=96,
    aux_hidden_dim=96,
    main_hidden_units=(896, 448, 448, 256),
    dropout_rates=None,
    noise_std=0.035,
    alpha=1.0,
    aux_weight=1.0,
    n_epochs=50,
    batch_size=None,
    checkpoint_interval=5,
    checkpoint_epochs=(),
    default_checkpoint=None,
    lr=0.0001,
)
```

              Bases: AssetPredictionConfig

        Config for supervised autoencoder predictors.

            StochasticDiscountFactorConfig

      dataclass

```python
StochasticDiscountFactorConfig(
    seed=42,
    device="cpu",
    dtype="float64",
    state_dim_sdf=4,
    state_dim_moment=32,
    hidden_dim=64,
    n_instruments=8,
    dropout=0.05,
    n_epochs_unc=256,
    n_epochs_moment=64,
    n_epochs_cond=1024,
    checkpoint_interval=None,
    checkpoint_epochs=(),
    default_checkpoint=None,
    beta_state_dim=4,
    beta_hidden_dim=64,
    beta_n_epochs=256,
    beta_checkpoint_interval=None,
    beta_checkpoint_epochs=(),
    beta_default_checkpoint=None,
    beta_lr=0.001,
    burn_in_epochs=0,
    lr=0.001,
    weight_decay=0.0,
)
```

              Bases: BaseModelConfig

        Config for stochastic discount factor networks.

            AR1FactorForecaster

```python
AR1FactorForecaster(config=None)
```

              Bases: BaseFactorForecaster[AR1ForecasterConfig]

        Forecast factor premia with independent AR(1) models.

                    Source code in src/ml4t/models/forecasters/ar.py
```python
29
30
31
32
33
34
```
```python
def __init__(self, config: AR1ForecasterConfig | None = None) -> None:
    super().__init__(config or AR1ForecasterConfig())
    self._intercepts: np.ndarray | None = None
    self._slopes: np.ndarray | None = None
    self._last_values: np.ndarray | None = None
    self._fallback_mean: np.ndarray | None = None
```

            EWMABaseFactorForecaster

```python
EWMABaseFactorForecaster(config=None)
```

              Bases: BaseFactorForecaster[EWMABaseForecasterConfig]

        Forecast factor premia with exponentially weighted moving averages.

                    Source code in src/ml4t/models/forecasters/ewma.py
```python
29
30
31
```
```python
def __init__(self, config: EWMABaseForecasterConfig | None = None) -> None:
    super().__init__(config or EWMABaseForecasterConfig())
    self._ewma_level: np.ndarray | None = None
```

            ExpandingMeanFactorForecaster

```python
ExpandingMeanFactorForecaster(config=None)
```

              Bases: BaseFactorForecaster[ExpandingMeanForecasterConfig]

        Forecast factor premia with the training-sample mean.

                    Source code in src/ml4t/models/forecasters/mean.py
```python
29
30
31
```
```python
def __init__(self, config: ExpandingMeanForecasterConfig | None = None) -> None:
    super().__init__(config or ExpandingMeanForecasterConfig())
    self._mean_factor_premium: np.ndarray | None = None
```

            BacktestDataFeedInputs

      dataclass

```python
BacktestDataFeedInputs(
    feed_spec,
    prices_frame=None,
    prices_path=None,
    signals=None,
    context=None,
    metadata=dict(),
)
```

        Structured handoff payload for ml4t.backtest.DataFeed.

            to_datafeed_kwargs

```python
to_datafeed_kwargs()
```

        Return kwargs compatible with ml4t.backtest.DataFeed.

              Source code in src/ml4t/models/integration/backtest.py
```python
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
```
```python
def to_datafeed_kwargs(self) -> dict[str, Any]:
    """Return kwargs compatible with ``ml4t.backtest.DataFeed``."""

    kwargs: dict[str, Any] = {"feed_spec": dict(self.feed_spec)}
    if self.prices_frame is not None:
        kwargs["prices_df"] = self.prices_frame
    if self.prices_path is not None:
        kwargs["prices_path"] = str(self.prices_path)
    if self.signals is not None:
        kwargs["signals_df"] = self.signals.to_polars()
    if self.context is not None:
        kwargs["context_df"] = self.context.to_polars()
    return kwargs
```

            ContextFrame

      dataclass

```python
ContextFrame(columns, rows, metadata=dict())
```

              Bases: ResultsFrame

        Wide context features for backtest handoff.

            PredictionsFrame

      dataclass

```python
PredictionsFrame(columns, rows, metadata=dict())
```

              Bases: ResultsFrame

        Long-format asset prediction results.

            ResolvedDatasetSchema

      dataclass

```python
ResolvedDatasetSchema(
    timestamp_col, entity_col, metadata=dict()
)
```

        Resolved timestamp/entity column contract for a tabular dataset.

            ResultsFrame

      dataclass

```python
ResultsFrame(columns, rows, metadata=dict())
```

        Tabular model results with optional export helpers.

            to_dicts

```python
to_dicts()
```

        Return the frame as a list of row dictionaries.

              Source code in src/ml4t/models/integration/surfaces.py
```python
32
33
34
35
```
```python
def to_dicts(self) -> list[dict[str, Any]]:
    """Return the frame as a list of row dictionaries."""

    return [dict(zip(self.columns, row, strict=True)) for row in self.rows]
```

            to_columnar

```python
to_columnar()
```

        Return the frame as columnar Python lists.

              Source code in src/ml4t/models/integration/surfaces.py
```python
37
38
39
40
41
42
43
44
```
```python
def to_columnar(self) -> dict[str, list[Any]]:
    """Return the frame as columnar Python lists."""

    data = {column: [] for column in self.columns}
    for row in self.rows:
        for column, value in zip(self.columns, row, strict=True):
            data[column].append(value)
    return data
```

            to_polars

```python
to_polars()
```

        Return the frame as a Polars DataFrame when Polars is installed.

              Source code in src/ml4t/models/integration/surfaces.py
```python
46
47
48
49
50
```
```python
def to_polars(self) -> Any:
    """Return the frame as a Polars DataFrame when Polars is installed."""

    pl = _import_polars()
    return pl.DataFrame(self.to_dicts())
```

            write_parquet

```python
write_parquet(path, *, compression='zstd')
```

        Write the frame to parquet when Polars is installed.

              Source code in src/ml4t/models/integration/surfaces.py
```python
52
53
54
55
56
57
58
```
```python
def write_parquet(self, path: str | Path, *, compression: str = "zstd") -> Path:
    """Write the frame to parquet when Polars is installed."""

    output_path = Path(path)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    self.to_polars().write_parquet(output_path, compression=compression)
    return output_path
```

            SignalsFrame

      dataclass

```python
SignalsFrame(columns, rows, metadata=dict())
```

              Bases: ResultsFrame

        Long-format asset or portfolio signal results.

            WeightsFrame

      dataclass

```python
WeightsFrame(columns, rows, metadata=dict())
```

              Bases: ResultsFrame

        Long-format target-weight results.

            CAEModel

```python
CAEModel(config)
```

              Bases: BaseLatentFactorModel[CAEConfig]

        Conditional autoencoder with checkpoint-aware structural extraction.

                    Source code in src/ml4t/models/latent_factors/cae.py
```python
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
def __init__(self, config: CAEConfig) -> None:
    super().__init__(config)
    self._checkpoint_states: dict[int, list[dict[str, Any]]] = {}
    self._asset_ids: tuple[str, ...] = ()
    self._n_characteristics: int | None = None
    self._n_instruments: int | None = None
    self._history: tuple[dict[str, float | str], ...] = ()
    self._fit_default_checkpoint: int | None = None
```

            IPCAModel

```python
IPCAModel(config)
```

              Bases: BaseLatentFactorModel[IPCAConfig]

        Instrumented PCA structural extractor for ragged cross-sections.

                    Source code in src/ml4t/models/latent_factors/ipca.py
```python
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
```
```python
def __init__(self, config: IPCAConfig) -> None:
    super().__init__(config)
    self._gamma: np.ndarray | None = None
    self._train_factor_returns: np.ndarray | None = None
    self._asset_ids: tuple[str, ...] = ()
    self._n_features: int | None = None
    self._fit_iterations = 0
    self._fit_converged = False
    self._fit_parameter_delta = float("inf")
    self._fit_objective_delta = float("inf")
    self._fit_forecast_delta = float("inf")
```

            PCAModel

```python
PCAModel(config)
```

              Bases: BaseLatentFactorModel[PCAConfig]

        Persistent-panel PCA structural extractor.

                    Source code in src/ml4t/models/latent_factors/pca.py
```python
30
31
32
33
34
35
```
```python
def __init__(self, config: PCAConfig) -> None:
    super().__init__(config)
    self._asset_mean: np.ndarray | None = None
    self._loadings: np.ndarray | None = None
    self._train_factor_returns: np.ndarray | None = None
    self._asset_ids: tuple[str, ...] = ()
```

            RPPCAModel

```python
RPPCAModel(config)
```

              Bases: BaseLatentFactorModel[RPPCAConfig]

        Persistent-panel RP-PCA structural extractor.

                    Source code in src/ml4t/models/latent_factors/rp_pca.py
```python
31
32
33
34
35
36
37
```
```python
def __init__(self, config: RPPCAConfig) -> None:
    super().__init__(config)
    self._asset_betas: np.ndarray | None = None
    self._factor_weights: np.ndarray | None = None
    self._train_factor_returns: np.ndarray | None = None
    self._eigenvalues: np.ndarray | None = None
    self._asset_ids: tuple[str, ...] = ()
```

            BetaLambdaMapper

```python
BetaLambdaMapper(config=None)
```

              Bases: BaseAssetMapper

        Map factor forecasts to asset returns via beta times factor premium.

                    Source code in src/ml4t/models/mappers/base.py
```python
14
15
```
```python
def __init__(self, config: MapperConfig | None = None) -> None:
    self.config = config or MapperConfig()
```

            LatentFactorForecastPipeline

```python
LatentFactorForecastPipeline(model, forecaster, mapper)
```

        Compose structural extraction, factor forecasting, and asset mapping.

                    Source code in src/ml4t/models/pipelines.py
```python
41
42
43
44
45
46
47
48
49
```
```python
def __init__(
    self,
    model: LatentFactorModel,
    forecaster: FactorForecaster,
    mapper: AssetMapper,
) -> None:
    self.model = model
    self.forecaster = forecaster
    self.mapper = mapper
```

            PipelineFitResult

      dataclass

```python
PipelineFitResult(structural_fit, factor_forecast_fit)
```

        Fit summaries for each stage of a latent-factor pipeline.

            PortfolioAllocationPipeline

```python
PortfolioAllocationPipeline(model, *, postprocessors=())
```

        Compose a portfolio model with optional weight post-processing hooks.

                    Source code in src/ml4t/models/pipelines.py
```python
79
80
81
82
83
84
85
86
```
```python
def __init__(
    self,
    model: PortfolioModel,
    *,
    postprocessors: tuple[PortfolioPostprocessor, ...] = (),
) -> None:
    self.model = model
    self.postprocessors = postprocessors
```

            PortfolioPipelineFitResult

      dataclass

```python
PortfolioPipelineFitResult(model_fit)
```

        Fit summaries for a portfolio-allocation pipeline.

            LinearStochasticDiscountFactorReturnMapper

```python
LinearStochasticDiscountFactorReturnMapper()
```

              Bases: FitObservable

        Map stochastic discount factor weights to expected returns via a fitted linear projection.

                    Source code in src/ml4t/models/stochastic_discount_factor/mapper.py
```python
50
51
52
53
54
55
```
```python
def __init__(self) -> None:
    self.config = MapperConfig(model_name="linear_stochastic_discount_factor_return")
    self._last_fit_record = None
    self._intercept = 0.0
    self._slope = 0.0
    self._is_fitted = False
```

            StochasticDiscountFactorBetaNetworkHead

```python
StochasticDiscountFactorBetaNetworkHead(config)
```

              Bases: FitObservable

        Paper-faithful beta-network predictive head for stochastic discount factor models.

                    Source code in src/ml4t/models/stochastic_discount_factor/mapper.py
```python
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
def __init__(self, config: StochasticDiscountFactorConfig) -> None:
    self.config = config
    self._last_fit_record = None
    self._checkpoint_states: dict[int, dict[str, Any]] = {}
    self._n_asset_features: int | None = None
    self._n_context_features: int = 0
    self._asset_ids: tuple[str, ...] = ()
    self._f_hat_scale: float = 1.0
    self._history: tuple[dict[str, float | str], ...] = ()
```

            StochasticDiscountFactorModel

```python
StochasticDiscountFactorModel(config)
```

              Bases: BaseStochasticDiscountFactorModel

        Stochastic discount factor model with weight-native structural outputs.

                    Source code in src/ml4t/models/stochastic_discount_factor/model.py
```python
49
50
51
52
53
54
55
```
```python
def __init__(self, config: StochasticDiscountFactorConfig) -> None:
    super().__init__(config)
    self._checkpoint_states: dict[SDFCheckpoint, dict[str, dict[str, Any]]] = {}
    self._asset_ids: tuple[str, ...] = ()
    self._n_characteristics: int | None = None
    self._n_context_features: int = 0
    self._history: tuple[dict[str, float | str], ...] = ()
```

            AssetForecastResult

      dataclass

```python
AssetForecastResult(
    expected_returns,
    timestamps=(),
    asset_ids=(),
    metadata=dict(),
)
```

        Asset-level expected-return forecasts.

            AssetSignalResult

      dataclass

```python
AssetSignalResult(
    signal_values,
    timestamps=(),
    asset_ids=(),
    metadata=dict(),
)
```

        Asset-level predictive signals.

            AssetWeightsResult

      dataclass

```python
AssetWeightsResult(
    weights, timestamps=(), asset_ids=(), metadata=dict()
)
```

        Cross-sectional asset-weight output indexed by date and asset.

            CrossSectionBatch

      dataclass

```python
CrossSectionBatch(
    characteristics,
    returns=None,
    factor_returns=None,
    context_features=None,
    timestamps=(),
    asset_ids=(),
    mask=None,
    metadata=dict(),
)
```

        Dated observed cross-sections with a date-local slot axis.

            FactorForecastResult

      dataclass

```python
FactorForecastResult(
    factor_premia, timestamps=(), metadata=dict()
)
```

        Forecast of latent factor premia.

            FitRunRecord

      dataclass

```python
FitRunRecord(
    schema_version,
    package_version,
    model_name,
    config,
    seed,
    resolved_device,
    resolved_dtype,
    input_dimensions,
    input_sha256,
    stopping_reason,
    skipped_updates,
    elapsed_seconds,
    error_type=None,
)
```

        Versioned, redacted execution context for one fit attempt.

            FitSummary

      dataclass

```python
FitSummary(
    converged,
    train_metrics=dict(),
    val_metrics=dict(),
    best_epoch=None,
    history=(),
    notes=(),
    run_record=None,
)
```

        Fit outcome for a model or forecaster.

            LatentFactorPrediction

      dataclass

```python
LatentFactorPrediction(
    state, factor_forecast, asset_forecast
)
```

        Full prediction bundle from a latent-factor pipeline.

            LatentFactorState

      dataclass

```python
LatentFactorState(
    asset_betas,
    factor_returns=None,
    checkpoint_epoch=None,
    timestamps=(),
    asset_ids=(),
    metadata=dict(),
)
```

        Structural latent-factor state extracted from a batch.

            PersistentPanelBatch

      dataclass

```python
PersistentPanelBatch(
    returns=None,
    characteristics=None,
    timestamps=(),
    asset_ids=(),
    metadata=dict(),
)
```

        Stable-entity panel for models such as PCA and RP-PCA.

            PortfolioPrediction

      dataclass

```python
PortfolioPrediction(raw_weights, processed_weights)
```

        Full prediction bundle from a portfolio-allocation pipeline.

            PortfolioSequenceBatch

      dataclass

```python
PortfolioSequenceBatch(
    features,
    returns=None,
    vol_scale=None,
    prev_weights=None,
    mask=None,
    group_ids=None,
    costs=None,
    adjacency_mask=None,
    timestamps=(),
    asset_ids=(),
    metadata=dict(),
)
```

        Sequence batch for end-to-end portfolio learners.

            PortfolioWeightsResult

      dataclass

```python
PortfolioWeightsResult(
    weights,
    checkpoint_step=None,
    timestamps=(),
    asset_ids=(),
    metadata=dict(),
)
```

        Portfolio-weight output for end-to-end allocators.

            StochasticDiscountFactorState

      dataclass

```python
StochasticDiscountFactorState(
    asset_weights,
    sdf_values=None,
    checkpoint_epoch=None,
    timestamps=(),
    asset_ids=(),
    metadata=dict(),
)
```

        Structural state extracted from a stochastic discount factor model.

            backtest_datafeed_inputs

```python
backtest_datafeed_inputs(
    *,
    prices_frame=None,
    prices_path=None,
    signals=None,
    context=None,
    schema=None,
    timestamp_col=None,
    entity_col=None,
    price_col=None,
    open_col=None,
    high_col=None,
    low_col=None,
    close_col=None,
    volume_col=None,
    bid_col=None,
    ask_col=None,
    mid_col=None,
    bid_size_col=None,
    ask_size_col=None,
    calendar=UNSET,
    timezone=None,
    data_frequency=None,
    bar_type=None,
    timestamp_semantics=None,
    session_start_time=None,
    metadata=None,
)
```

        Build a structured DataFeed handoff from model outputs and market-data metadata.

              Source code in src/ml4t/models/integration/backtest.py
```python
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
```
```python
def backtest_datafeed_inputs(
    *,
    prices_frame: Any | None = None,
    prices_path: str | Path | None = None,
    signals: PredictionsFrame | SignalsFrame | WeightsFrame | None = None,
    context: ContextFrame | None = None,
    schema: Any | None = None,
    timestamp_col: str | None = None,
    entity_col: str | None = None,
    price_col: str | None = None,
    open_col: str | None = None,
    high_col: str | None = None,
    low_col: str | None = None,
    close_col: str | None = None,
    volume_col: str | None = None,
    bid_col: str | None = None,
    ask_col: str | None = None,
    mid_col: str | None = None,
    bid_size_col: str | None = None,
    ask_size_col: str | None = None,
    calendar: str | None | _CalendarUnset = _CalendarUnset.UNSET,
    timezone: str | None = None,
    data_frequency: Any | None = None,
    bar_type: str | None = None,
    timestamp_semantics: str | None = None,
    session_start_time: str | None = None,
    metadata: dict[str, Any] | None = None,
) -> BacktestDataFeedInputs:
    """Build a structured ``DataFeed`` handoff from model outputs and market-data metadata."""

    if prices_frame is None and prices_path is None:
        raise ValueError("Provide either prices_frame or prices_path")
    if prices_frame is not None and prices_path is not None:
        raise ValueError("Provide prices_frame or prices_path, not both")

    feed_spec = resolve_feed_spec_mapping(
        prices_frame,
        schema=schema,
        timestamp_col=timestamp_col,
        entity_col=entity_col,
        price_col=price_col,
        open_col=open_col,
        high_col=high_col,
        low_col=low_col,
        close_col=close_col,
        volume_col=volume_col,
        bid_col=bid_col,
        ask_col=ask_col,
        mid_col=mid_col,
        bid_size_col=bid_size_col,
        ask_size_col=ask_size_col,
        calendar=calendar,
        timezone=timezone,
        data_frequency=data_frequency,
        bar_type=bar_type,
        timestamp_semantics=timestamp_semantics,
        session_start_time=session_start_time,
    )
    combined_metadata = dict(metadata or {})
    if signals is not None:
        combined_metadata.setdefault("signal_frame_type", signals.metadata.get("frame_type"))
    return BacktestDataFeedInputs(
        feed_spec=feed_spec,
        prices_frame=prices_frame,
        prices_path=prices_path,
        signals=signals,
        context=context,
        metadata=combined_metadata,
    )
```

            backtest_inputs_from_asset_forecast

```python
backtest_inputs_from_asset_forecast(
    forecast,
    *,
    prices_frame=None,
    prices_path=None,
    schema=None,
    context=None,
    timestamp_col=None,
    entity_col=None,
    price_col=None,
    open_col=None,
    high_col=None,
    low_col=None,
    close_col=None,
    volume_col=None,
    bid_col=None,
    ask_col=None,
    mid_col=None,
    bid_size_col=None,
    ask_size_col=None,
    calendar=UNSET,
    timezone=None,
    data_frequency=None,
    bar_type=None,
    timestamp_semantics=None,
    session_start_time=None,
    constants=None,
    metadata=None,
)
```

        Build DataFeed inputs directly from an asset-forecast result.

              Source code in src/ml4t/models/integration/backtest.py
```python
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
```
```python
def backtest_inputs_from_asset_forecast(
    forecast: AssetForecastResult,
    *,
    prices_frame: Any | None = None,
    prices_path: str | Path | None = None,
    schema: Any | None = None,
    context: ContextFrame | None = None,
    timestamp_col: str | None = None,
    entity_col: str | None = None,
    price_col: str | None = None,
    open_col: str | None = None,
    high_col: str | None = None,
    low_col: str | None = None,
    close_col: str | None = None,
    volume_col: str | None = None,
    bid_col: str | None = None,
    ask_col: str | None = None,
    mid_col: str | None = None,
    bid_size_col: str | None = None,
    ask_size_col: str | None = None,
    calendar: str | None | _CalendarUnset = _CalendarUnset.UNSET,
    timezone: str | None = None,
    data_frequency: Any | None = None,
    bar_type: str | None = None,
    timestamp_semantics: str | None = None,
    session_start_time: str | None = None,
    constants: dict[str, Any] | None = None,
    metadata: dict[str, Any] | None = None,
) -> BacktestDataFeedInputs:
    """Build ``DataFeed`` inputs directly from an asset-forecast result."""

    return backtest_datafeed_inputs(
        prices_frame=prices_frame,
        prices_path=prices_path,
        signals=predictions_frame_from_asset_forecast(forecast, constants=constants),
        context=context,
        schema=schema,
        timestamp_col=timestamp_col,
        entity_col=entity_col,
        price_col=price_col,
        open_col=open_col,
        high_col=high_col,
        low_col=low_col,
        close_col=close_col,
        volume_col=volume_col,
        bid_col=bid_col,
        ask_col=ask_col,
        mid_col=mid_col,
        bid_size_col=bid_size_col,
        ask_size_col=ask_size_col,
        calendar=calendar,
        timezone=timezone,
        data_frequency=data_frequency,
        bar_type=bar_type,
        timestamp_semantics=timestamp_semantics,
        session_start_time=session_start_time,
        metadata=metadata,
    )
```

            backtest_inputs_from_asset_signal

```python
backtest_inputs_from_asset_signal(
    signal,
    *,
    prices_frame=None,
    prices_path=None,
    schema=None,
    context=None,
    timestamp_col=None,
    entity_col=None,
    price_col=None,
    open_col=None,
    high_col=None,
    low_col=None,
    close_col=None,
    volume_col=None,
    bid_col=None,
    ask_col=None,
    mid_col=None,
    bid_size_col=None,
    ask_size_col=None,
    calendar=UNSET,
    timezone=None,
    data_frequency=None,
    bar_type=None,
    timestamp_semantics=None,
    session_start_time=None,
    constants=None,
    metadata=None,
)
```

        Build DataFeed inputs directly from an asset-signal result.

              Source code in src/ml4t/models/integration/backtest.py
```python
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
```
```python
def backtest_inputs_from_asset_signal(
    signal: AssetSignalResult,
    *,
    prices_frame: Any | None = None,
    prices_path: str | Path | None = None,
    schema: Any | None = None,
    context: ContextFrame | None = None,
    timestamp_col: str | None = None,
    entity_col: str | None = None,
    price_col: str | None = None,
    open_col: str | None = None,
    high_col: str | None = None,
    low_col: str | None = None,
    close_col: str | None = None,
    volume_col: str | None = None,
    bid_col: str | None = None,
    ask_col: str | None = None,
    mid_col: str | None = None,
    bid_size_col: str | None = None,
    ask_size_col: str | None = None,
    calendar: str | None | _CalendarUnset = _CalendarUnset.UNSET,
    timezone: str | None = None,
    data_frequency: Any | None = None,
    bar_type: str | None = None,
    timestamp_semantics: str | None = None,
    session_start_time: str | None = None,
    constants: dict[str, Any] | None = None,
    metadata: dict[str, Any] | None = None,
) -> BacktestDataFeedInputs:
    """Build ``DataFeed`` inputs directly from an asset-signal result."""

    return backtest_datafeed_inputs(
        prices_frame=prices_frame,
        prices_path=prices_path,
        signals=predictions_frame_from_asset_signal(signal, constants=constants),
        context=context,
        schema=schema,
        timestamp_col=timestamp_col,
        entity_col=entity_col,
        price_col=price_col,
        open_col=open_col,
        high_col=high_col,
        low_col=low_col,
        close_col=close_col,
        volume_col=volume_col,
        bid_col=bid_col,
        ask_col=ask_col,
        mid_col=mid_col,
        bid_size_col=bid_size_col,
        ask_size_col=ask_size_col,
        calendar=calendar,
        timezone=timezone,
        data_frequency=data_frequency,
        bar_type=bar_type,
        timestamp_semantics=timestamp_semantics,
        session_start_time=session_start_time,
        metadata=metadata,
    )
```

            backtest_inputs_from_weights

```python
backtest_inputs_from_weights(
    weights,
    *,
    prices_frame=None,
    prices_path=None,
    schema=None,
    as_context=False,
    context_prefix="w_",
    timestamp_col=None,
    entity_col=None,
    price_col=None,
    open_col=None,
    high_col=None,
    low_col=None,
    close_col=None,
    volume_col=None,
    bid_col=None,
    ask_col=None,
    mid_col=None,
    bid_size_col=None,
    ask_size_col=None,
    calendar=UNSET,
    timezone=None,
    data_frequency=None,
    bar_type=None,
    timestamp_semantics=None,
    session_start_time=None,
    constants=None,
    metadata=None,
)
```

        Build DataFeed inputs directly from target-weight outputs.

              Source code in src/ml4t/models/integration/backtest.py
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
```
```python
def backtest_inputs_from_weights(
    weights: AssetWeightsResult | PortfolioWeightsResult,
    *,
    prices_frame: Any | None = None,
    prices_path: str | Path | None = None,
    schema: Any | None = None,
    as_context: bool = False,
    context_prefix: str = "w_",
    timestamp_col: str | None = None,
    entity_col: str | None = None,
    price_col: str | None = None,
    open_col: str | None = None,
    high_col: str | None = None,
    low_col: str | None = None,
    close_col: str | None = None,
    volume_col: str | None = None,
    bid_col: str | None = None,
    ask_col: str | None = None,
    mid_col: str | None = None,
    bid_size_col: str | None = None,
    ask_size_col: str | None = None,
    calendar: str | None | _CalendarUnset = _CalendarUnset.UNSET,
    timezone: str | None = None,
    data_frequency: Any | None = None,
    bar_type: str | None = None,
    timestamp_semantics: str | None = None,
    session_start_time: str | None = None,
    constants: dict[str, Any] | None = None,
    metadata: dict[str, Any] | None = None,
) -> BacktestDataFeedInputs:
    """Build ``DataFeed`` inputs directly from target-weight outputs."""

    signals = None if as_context else _weights_frame(weights, constants=constants)
    context = context_frame_from_weights(weights, prefix=context_prefix, constants=constants)
    return backtest_datafeed_inputs(
        prices_frame=prices_frame,
        prices_path=prices_path,
        signals=signals,
        context=context if as_context else None,
        schema=schema,
        timestamp_col=timestamp_col,
        entity_col=entity_col,
        price_col=price_col,
        open_col=open_col,
        high_col=high_col,
        low_col=low_col,
        close_col=close_col,
        volume_col=volume_col,
        bid_col=bid_col,
        ask_col=ask_col,
        mid_col=mid_col,
        bid_size_col=bid_size_col,
        ask_size_col=ask_size_col,
        calendar=calendar,
        timezone=timezone,
        data_frequency=data_frequency,
        bar_type=bar_type,
        timestamp_semantics=timestamp_semantics,
        session_start_time=session_start_time,
        metadata=metadata,
    )
```

            context_frame_from_weights

```python
context_frame_from_weights(
    weights, *, prefix="w_", constants=None
)
```

        Convert asset weights to a wide context frame for backtest strategies.

              Source code in src/ml4t/models/integration/surfaces.py
```python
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
```
```python
def context_frame_from_weights(
    weights: AssetWeightsResult | PortfolioWeightsResult,
    *,
    prefix: str = "w_",
    constants: dict[str, Any] | None = None,
) -> ContextFrame:
    """Convert asset weights to a wide context frame for backtest strategies."""

    weight_matrix, timestamps, assets = _resolve_weight_matrix(weights)
    constant_columns = tuple((constants or {}).keys())
    columns = ("timestamp", *(f"{prefix}{asset}" for asset in assets), *constant_columns)
    rows: list[tuple[Any, ...]] = []

    for t_idx, timestamp in enumerate(timestamps):
        values = [
            float(weight_matrix[t_idx, a_idx]) if np.isfinite(weight_matrix[t_idx, a_idx]) else 0.0
            for a_idx in range(len(assets))
        ]
        rows.append((timestamp, *values, *tuple((constants or {}).values())))

    metadata = {"frame_type": "context", **weights.metadata}
    if isinstance(weights, PortfolioWeightsResult) and weights.checkpoint_step is not None:
        metadata["checkpoint_step"] = weights.checkpoint_step

    return ContextFrame(columns=columns, rows=tuple(rows), metadata=metadata)
```

            cross_section_batch_from_long_frame

```python
cross_section_batch_from_long_frame(
    frame,
    *,
    schema=None,
    feature_cols,
    return_col=None,
    context_cols=(),
    timestamp_col=None,
    entity_col=None,
    metadata=None,
)
```

        Build a ragged cross-sectional batch from a long-format frame.

              Source code in src/ml4t/models/integration/data.py
```python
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
```
```python
def cross_section_batch_from_long_frame(
    frame: Any,
    *,
    schema: Any | None = None,
    feature_cols: Sequence[str],
    return_col: str | None = None,
    context_cols: Sequence[str] = (),
    timestamp_col: str | None = None,
    entity_col: str | None = None,
    metadata: Mapping[str, Any] | None = None,
) -> CrossSectionBatch:
    """Build a ragged cross-sectional batch from a long-format frame."""

    resolved = resolve_dataset_schema(
        frame,
        schema=schema,
        timestamp_col=timestamp_col,
        entity_col=entity_col,
    )
    records = _sorted_records(
        frame, timestamp_col=resolved.timestamp_col, entity_col=resolved.entity_col
    )
    timestamps = tuple(_ordered_unique(record[resolved.timestamp_col] for record in records))
    asset_ids = tuple(
        str(asset) for asset in _ordered_unique(record[resolved.entity_col] for record in records)
    )
    asset_index = {asset: idx for idx, asset in enumerate(asset_ids)}
    grouped_assets = {
        timestamp: [record for record in records if record[resolved.timestamp_col] == timestamp]
        for timestamp in timestamps
    }
    characteristics = np.full(
        (len(timestamps), len(asset_ids), len(feature_cols)),
        np.nan,
        dtype=np.float64,
    )
    returns = (
        np.full((len(timestamps), len(asset_ids)), np.nan, dtype=np.float64)
        if return_col is not None
        else None
    )
    mask = np.zeros((len(timestamps), len(asset_ids)), dtype=bool)

    context_features = None
    if context_cols:
        context_features = np.full((len(timestamps), len(context_cols)), np.nan, dtype=np.float64)

    for t_idx, timestamp in enumerate(timestamps):
        records_t = grouped_assets[timestamp]
        seen_assets: set[str] = set()
        for record in records_t:
            asset = str(record[resolved.entity_col])
            if asset in seen_assets:
                raise ValueError(
                    "Duplicate (timestamp, entity) row encountered in long-format "
                    f"cross-sectional data: {(timestamp, asset)}"
                )
            seen_assets.add(asset)
            a_idx = asset_index[asset]
            mask[t_idx, a_idx] = True
            for f_idx, feature_col in enumerate(feature_cols):
                value = record[feature_col]
                characteristics[t_idx, a_idx, f_idx] = float(value) if _is_finite(value) else np.nan
            if returns is not None and return_col is not None:
                value = record[return_col]
                returns[t_idx, a_idx] = float(value) if _is_finite(value) else np.nan

        if context_features is not None and records_t:
            for c_idx, context_col in enumerate(context_cols):
                values = np.asarray([record[context_col] for record in records_t], dtype=object)
                finite_values = [value for value in values if _is_finite(value)]
                if not finite_values:
                    context_features[t_idx, c_idx] = np.nan
                    continue
                first_value = float(finite_values[0])
                if any(abs(float(value) - first_value) > 1e-12 for value in finite_values[1:]):
                    raise ValueError(
                        f"context column {context_col!r} must be constant within timestamp "
                        f"{timestamp!r}"
                    )
                context_features[t_idx, c_idx] = first_value

    combined_metadata = dict(metadata or {})
    combined_metadata.update(resolved.metadata)
    return CrossSectionBatch(
        characteristics=characteristics,
        returns=returns,
        context_features=context_features,
        timestamps=timestamps,
        asset_ids=asset_ids,
        mask=mask,
        metadata=combined_metadata,
    )
```

            persistent_panel_batch_from_long_frame

```python
persistent_panel_batch_from_long_frame(
    frame,
    *,
    schema=None,
    return_col=None,
    feature_cols=(),
    timestamp_col=None,
    entity_col=None,
    metadata=None,
)
```

        Build a persistent panel batch from a long-format frame.

              Source code in src/ml4t/models/integration/data.py
```python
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
```
```python
def persistent_panel_batch_from_long_frame(
    frame: Any,
    *,
    schema: Any | None = None,
    return_col: str | None = None,
    feature_cols: Sequence[str] = (),
    timestamp_col: str | None = None,
    entity_col: str | None = None,
    metadata: Mapping[str, Any] | None = None,
) -> PersistentPanelBatch:
    """Build a persistent panel batch from a long-format frame."""

    resolved = resolve_dataset_schema(
        frame,
        schema=schema,
        timestamp_col=timestamp_col,
        entity_col=entity_col,
    )
    records = _sorted_records(
        frame, timestamp_col=resolved.timestamp_col, entity_col=resolved.entity_col
    )
    timestamps = tuple(_ordered_unique(record[resolved.timestamp_col] for record in records))
    asset_ids = tuple(
        str(asset) for asset in _ordered_unique(record[resolved.entity_col] for record in records)
    )
    time_index = {timestamp: idx for idx, timestamp in enumerate(timestamps)}
    asset_index = {asset: idx for idx, asset in enumerate(asset_ids)}

    returns = None
    if return_col is not None:
        returns = np.full((len(timestamps), len(asset_ids)), np.nan, dtype=np.float64)

    characteristics = None
    if feature_cols:
        characteristics = np.full(
            (len(timestamps), len(asset_ids), len(feature_cols)),
            np.nan,
            dtype=np.float64,
        )

    seen: set[tuple[Any, str]] = set()
    for record in records:
        key = (record[resolved.timestamp_col], str(record[resolved.entity_col]))
        if key in seen:
            raise ValueError(
                f"Duplicate (timestamp, entity) row encountered in long-format panel data: {key}"
            )
        seen.add(key)
        t_idx = time_index[record[resolved.timestamp_col]]
        a_idx = asset_index[str(record[resolved.entity_col])]
        if returns is not None and return_col is not None:
            return_value = record[return_col]
            returns[t_idx, a_idx] = float(return_value) if _is_finite(return_value) else np.nan
        if characteristics is not None:
            for f_idx, feature_col in enumerate(feature_cols):
                value = record[feature_col]
                characteristics[t_idx, a_idx, f_idx] = float(value) if _is_finite(value) else np.nan

    combined_metadata = dict(metadata or {})
    combined_metadata.update(resolved.metadata)
    return PersistentPanelBatch(
        returns=returns,
        characteristics=characteristics,
        timestamps=timestamps,
        asset_ids=asset_ids,
        metadata=combined_metadata,
    )
```

            predictions_frame_from_asset_forecast

```python
predictions_frame_from_asset_forecast(
    forecast, *, constants=None
)
```

        Convert asset expected returns to a diagnostic-ready predictions frame.

              Source code in src/ml4t/models/integration/surfaces.py
```python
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
```
```python
def predictions_frame_from_asset_forecast(
    forecast: AssetForecastResult,
    *,
    constants: dict[str, Any] | None = None,
) -> PredictionsFrame:
    """Convert asset expected returns to a diagnostic-ready predictions frame."""

    expected_returns = np.asarray(forecast.expected_returns, dtype=np.float64)
    timestamps = _resolve_timestamps(expected_returns.shape[0], forecast.timestamps)
    assets = _resolve_assets(expected_returns.shape[1], forecast.asset_ids)
    constant_columns = tuple((constants or {}).keys())
    rows: list[tuple[Any, ...]] = []

    for t_idx, timestamp in enumerate(timestamps):
        for a_idx, asset in enumerate(assets):
            value = expected_returns[t_idx, a_idx]
            if not np.isfinite(value):
                continue
            rows.append(
                (
                    timestamp,
                    asset,
                    float(value),
                    *tuple((constants or {}).values()),
                )
            )

    return PredictionsFrame(
        columns=("timestamp", "asset", "prediction_value", *constant_columns),
        rows=tuple(rows),
        metadata={"frame_type": "prediction", **forecast.metadata},
    )
```

            predictions_frame_from_asset_signal

```python
predictions_frame_from_asset_signal(
    signal, *, constants=None
)
```

        Convert asset-level signals to a diagnostic-ready predictions frame.

              Source code in src/ml4t/models/integration/surfaces.py
```python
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
```
```python
def predictions_frame_from_asset_signal(
    signal: AssetSignalResult,
    *,
    constants: dict[str, Any] | None = None,
) -> PredictionsFrame:
    """Convert asset-level signals to a diagnostic-ready predictions frame."""

    signal_values = np.asarray(signal.signal_values, dtype=np.float64)
    timestamps = _resolve_timestamps(signal_values.shape[0], signal.timestamps)
    assets = _resolve_assets(signal_values.shape[1], signal.asset_ids)
    constant_columns = tuple((constants or {}).keys())
    rows: list[tuple[Any, ...]] = []

    for t_idx, timestamp in enumerate(timestamps):
        for a_idx, asset in enumerate(assets):
            value = signal_values[t_idx, a_idx]
            if not np.isfinite(value):
                continue
            rows.append(
                (
                    timestamp,
                    asset,
                    float(value),
                    *tuple((constants or {}).values()),
                )
            )

    return PredictionsFrame(
        columns=("timestamp", "asset", "prediction_value", *constant_columns),
        rows=tuple(rows),
        metadata={"frame_type": "prediction", **signal.metadata},
    )
```

            resolve_dataset_schema

```python
resolve_dataset_schema(
    frame,
    *,
    schema=None,
    timestamp_col=None,
    entity_col=None,
    timestamp_candidates=(
        "timestamp",
        "datetime",
        "date",
        "time",
    ),
    entity_candidates=(
        "asset",
        "symbol",
        "ticker",
        "instrument",
        "security",
    ),
)
```

        Resolve timestamp and entity columns from explicit names or ML4T-style metadata.

              Source code in src/ml4t/models/integration/data.py
```python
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
```
```python
def resolve_dataset_schema(
    frame: Any,
    *,
    schema: Any | None = None,
    timestamp_col: str | None = None,
    entity_col: str | None = None,
    timestamp_candidates: Sequence[str] = ("timestamp", "datetime", "date", "time"),
    entity_candidates: Sequence[str] = ("asset", "symbol", "ticker", "instrument", "security"),
) -> ResolvedDatasetSchema:
    """Resolve timestamp and entity columns from explicit names or ML4T-style metadata."""

    columns = tuple(_frame_columns(frame))
    inferred_schema = _coerce_schema(schema)

    resolved_timestamp = (
        timestamp_col
        or inferred_schema.get("timestamp_col")
        or _first_present(columns, timestamp_candidates)
    )
    if resolved_timestamp is None:
        raise ValueError(
            f"Could not resolve a timestamp column from columns {list(columns)}. "
            f"Expected one of {tuple(timestamp_candidates)} or explicit schema metadata."
        )
    if resolved_timestamp not in columns:
        raise ValueError(
            f"Resolved timestamp column {resolved_timestamp!r} not found in columns {list(columns)}"
        )

    resolved_entity = (
        entity_col
        or inferred_schema.get("entity_col")
        or _first_present(columns, entity_candidates)
    )
    if resolved_entity is None:
        raise ValueError(
            f"Could not resolve an entity column from columns {list(columns)}. "
            f"Expected one of {tuple(entity_candidates)} or explicit schema metadata."
        )
    if resolved_entity not in columns:
        raise ValueError(
            f"Resolved entity column {resolved_entity!r} not found in columns {list(columns)}"
        )

    return ResolvedDatasetSchema(
        timestamp_col=resolved_timestamp,
        entity_col=resolved_entity,
        metadata=inferred_schema,
    )
```

            resolve_feed_spec_mapping

```python
resolve_feed_spec_mapping(
    frame=None,
    *,
    schema=None,
    timestamp_col=None,
    entity_col=None,
    price_col=None,
    open_col=None,
    high_col=None,
    low_col=None,
    close_col=None,
    volume_col=None,
    bid_col=None,
    ask_col=None,
    mid_col=None,
    bid_size_col=None,
    ask_size_col=None,
    calendar=UNSET,
    timezone=None,
    data_frequency=None,
    bar_type=None,
    timestamp_semantics=None,
    session_start_time=None,
)
```

        Resolve a FeedSpec-compatible mapping from schema metadata and overrides.

              Source code in src/ml4t/models/integration/backtest.py
```python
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
```
```python
def resolve_feed_spec_mapping(
    frame: Any | None = None,
    *,
    schema: Any | None = None,
    timestamp_col: str | None = None,
    entity_col: str | None = None,
    price_col: str | None = None,
    open_col: str | None = None,
    high_col: str | None = None,
    low_col: str | None = None,
    close_col: str | None = None,
    volume_col: str | None = None,
    bid_col: str | None = None,
    ask_col: str | None = None,
    mid_col: str | None = None,
    bid_size_col: str | None = None,
    ask_size_col: str | None = None,
    calendar: str | None | _CalendarUnset = _CalendarUnset.UNSET,
    timezone: str | None = None,
    data_frequency: Any | None = None,
    bar_type: str | None = None,
    timestamp_semantics: str | None = None,
    session_start_time: str | None = None,
) -> dict[str, Any]:
    """Resolve a ``FeedSpec``-compatible mapping from schema metadata and overrides."""

    spec_mapping = _coerce_feed_spec_mapping(schema)

    if frame is not None and _supports_schema_resolution(frame):
        resolved_schema = resolve_dataset_schema(
            frame,
            schema=schema,
            timestamp_col=timestamp_col,
            entity_col=entity_col,
        )
        spec_mapping["timestamp_col"] = resolved_schema.timestamp_col
        spec_mapping["entity_col"] = resolved_schema.entity_col
    else:
        if timestamp_col is not None:
            spec_mapping["timestamp_col"] = timestamp_col
        else:
            spec_mapping.setdefault("timestamp_col", spec_mapping.get("timestamp_col", "timestamp"))
        if entity_col is not None:
            spec_mapping["entity_col"] = entity_col
        else:
            spec_mapping.setdefault("entity_col", spec_mapping.get("entity_col", "asset"))

    overrides = {
        "price_col": price_col,
        "open_col": open_col,
        "high_col": high_col,
        "low_col": low_col,
        "close_col": close_col,
        "volume_col": volume_col,
        "bid_col": bid_col,
        "ask_col": ask_col,
        "mid_col": mid_col,
        "bid_size_col": bid_size_col,
        "ask_size_col": ask_size_col,
        "timezone": timezone,
        "data_frequency": data_frequency,
        "bar_type": bar_type,
        "timestamp_semantics": timestamp_semantics,
        "session_start_time": session_start_time,
    }
    for key, value in overrides.items():
        if value is not None:
            spec_mapping[key] = value

    if calendar is not _CalendarUnset.UNSET:
        if calendar is not None and (not isinstance(calendar, str) or not calendar.strip()):
            raise ValueError("calendar must be a non-empty name or None")
        spec_mapping["calendar"] = calendar
        spec_mapping["time_contract_version"] = 2

    if price_col is None:
        if close_col is not None:
            spec_mapping["price_col"] = close_col
        elif spec_mapping.get("price_col") == "close" and spec_mapping.get("close_col") not in (
            None,
            "close",
        ):
            spec_mapping["price_col"] = spec_mapping["close_col"]
    if "close_col" in spec_mapping and "price_col" not in spec_mapping:
        spec_mapping["price_col"] = spec_mapping["close_col"]
    spec_mapping.setdefault("price_col", "close")
    spec_mapping.setdefault("open_col", "open")
    spec_mapping.setdefault("high_col", "high")
    spec_mapping.setdefault("low_col", "low")
    spec_mapping.setdefault("close_col", spec_mapping["price_col"])
    spec_mapping.setdefault("volume_col", "volume")
    return spec_mapping
```

            signals_frame_from_asset_weights

```python
signals_frame_from_asset_weights(
    weights, *, constants=None, selected_threshold=1e-09
)
```

        Convert cross-sectional asset weights to a diagnostic-ready signals frame.

              Source code in src/ml4t/models/integration/surfaces.py
```python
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
```
```python
def signals_frame_from_asset_weights(
    weights: AssetWeightsResult,
    *,
    constants: dict[str, Any] | None = None,
    selected_threshold: float = 1e-9,
) -> SignalsFrame:
    """Convert cross-sectional asset weights to a diagnostic-ready signals frame."""

    return _frame_from_asset_weights(
        weights,
        value_column="signal_value",
        include_selected=True,
        selected_threshold=selected_threshold,
        constants=constants,
        frame_type="signal",
        frame_cls=SignalsFrame,
    )
```

            signals_frame_from_portfolio_weights

```python
signals_frame_from_portfolio_weights(
    weights, *, constants=None, selected_threshold=1e-09
)
```

        Convert portfolio weights to a diagnostic-ready signals frame.

              Source code in src/ml4t/models/integration/surfaces.py
```python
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
```
```python
def signals_frame_from_portfolio_weights(
    weights: PortfolioWeightsResult,
    *,
    constants: dict[str, Any] | None = None,
    selected_threshold: float = 1e-9,
) -> SignalsFrame:
    """Convert portfolio weights to a diagnostic-ready signals frame."""

    return _frame_from_portfolio_weights(
        weights,
        value_column="signal_value",
        include_selected=True,
        selected_threshold=selected_threshold,
        constants=constants,
        frame_type="signal",
        frame_cls=SignalsFrame,
    )
```

            weights_frame_from_asset_weights

```python
weights_frame_from_asset_weights(
    weights, *, constants=None, selected_threshold=1e-09
)
```

        Convert cross-sectional asset weights to a backtest-ready weights frame.

              Source code in src/ml4t/models/integration/surfaces.py
```python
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
```
```python
def weights_frame_from_asset_weights(
    weights: AssetWeightsResult,
    *,
    constants: dict[str, Any] | None = None,
    selected_threshold: float = 1e-9,
) -> WeightsFrame:
    """Convert cross-sectional asset weights to a backtest-ready weights frame."""

    return _frame_from_asset_weights(
        weights,
        value_column="weight",
        include_selected=True,
        selected_threshold=selected_threshold,
        constants=constants,
        frame_type="weight",
        frame_cls=WeightsFrame,
    )
```

            weights_frame_from_portfolio_weights

```python
weights_frame_from_portfolio_weights(
    weights, *, constants=None, selected_threshold=1e-09
)
```

        Convert portfolio weights to a backtest-ready weights frame.

              Source code in src/ml4t/models/integration/surfaces.py
```python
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
```
```python
def weights_frame_from_portfolio_weights(
    weights: PortfolioWeightsResult,
    *,
    constants: dict[str, Any] | None = None,
    selected_threshold: float = 1e-9,
) -> WeightsFrame:
    """Convert portfolio weights to a backtest-ready weights frame."""

    return _frame_from_portfolio_weights(
        weights,
        value_column="weight",
        include_selected=True,
        selected_threshold=selected_threshold,
        constants=constants,
        frame_type="weight",
        frame_cls=WeightsFrame,
    )
```

            write_backtest_frames

```python
write_backtest_frames(
    artifact_dir,
    *,
    predictions=None,
    weights=None,
    compression="zstd",
)
```

        Atomically replace one complete generation of backtest frame artifacts.

              Source code in src/ml4t/models/integration/surfaces.py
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
```
```python
def write_backtest_frames(
    artifact_dir: str | Path,
    *,
    predictions: PredictionsFrame | None = None,
    weights: WeightsFrame | None = None,
    compression: str = "zstd",
) -> dict[str, Path]:
    """Atomically replace one complete generation of backtest frame artifacts."""

    output_dir = Path(artifact_dir)
    if output_dir.exists() and not output_dir.is_dir():
        raise ValueError(f"artifact_dir must be a directory; got {output_dir}")
    output_dir.parent.mkdir(parents=True, exist_ok=True)
    staging_dir = Path(
        tempfile.mkdtemp(prefix=f".{output_dir.name}.staging-", dir=output_dir.parent)
    )
    requested: dict[str, ResultsFrame] = {}
    if predictions is not None:
        requested["predictions"] = predictions
    if weights is not None:
        requested["weights"] = weights

    try:
        for name, frame in requested.items():
            staged_path = staging_dir / f"{name}.parquet"
            frame.write_parquet(staged_path, compression=compression)
            if not staged_path.is_file():
                raise OSError(f"{name} frame writer did not create {staged_path}")
        manifest_path = staging_dir / "manifest.json"
        manifest_path.write_text(
            json.dumps(
                {
                    "format_version": 1,
                    "files": [f"{name}.parquet" for name in sorted(requested)],
                },
                sort_keys=True,
                separators=(",", ":"),
            ),
            encoding="utf-8",
        )
        _publish_generation(staging_dir, output_dir)
    except BaseException:
        shutil.rmtree(staging_dir, ignore_errors=True)
        raise

    return {name: output_dir / f"{name}.parquet" for name in requested}
```

Protocols

            api

        Public protocols for ml4t-models.

            LatentFactorModel

              Bases: Protocol

        Protocol for structural latent-factor estimators.

            FactorForecaster

              Bases: Protocol

        Protocol for factor-premium forecasters.

            AssetMapper

              Bases: Protocol

        Protocol for mapping factor forecasts back to asset forecasts.

            AssetPredictionModel

              Bases: Protocol

        Protocol for direct asset-level predictive models.

            StochasticDiscountFactorEstimator

              Bases: Protocol

        Protocol for stochastic discount factor models with weight-native outputs.

            PortfolioModel

              Bases: Protocol

        Protocol for end-to-end portfolio learners.

            PortfolioPostprocessor

              Bases: Protocol

        Protocol for portfolio-weight post-processing hooks.

Typed Contracts

            types

        Typed batches and result objects for ml4t-models.

            PersistentPanelBatch

      dataclass

```python
PersistentPanelBatch(
    returns=None,
    characteristics=None,
    timestamps=(),
    asset_ids=(),
    metadata=dict(),
)
```

        Stable-entity panel for models such as PCA and RP-PCA.

            CrossSectionBatch

      dataclass

```python
CrossSectionBatch(
    characteristics,
    returns=None,
    factor_returns=None,
    context_features=None,
    timestamps=(),
    asset_ids=(),
    mask=None,
    metadata=dict(),
)
```

        Dated observed cross-sections with a date-local slot axis.

            PortfolioSequenceBatch

      dataclass

```python
PortfolioSequenceBatch(
    features,
    returns=None,
    vol_scale=None,
    prev_weights=None,
    mask=None,
    group_ids=None,
    costs=None,
    adjacency_mask=None,
    timestamps=(),
    asset_ids=(),
    metadata=dict(),
)
```

        Sequence batch for end-to-end portfolio learners.

            FitSummary

      dataclass

```python
FitSummary(
    converged,
    train_metrics=dict(),
    val_metrics=dict(),
    best_epoch=None,
    history=(),
    notes=(),
    run_record=None,
)
```

        Fit outcome for a model or forecaster.

            LatentFactorState

      dataclass

```python
LatentFactorState(
    asset_betas,
    factor_returns=None,
    checkpoint_epoch=None,
    timestamps=(),
    asset_ids=(),
    metadata=dict(),
)
```

        Structural latent-factor state extracted from a batch.

            FactorForecastResult

      dataclass

```python
FactorForecastResult(
    factor_premia, timestamps=(), metadata=dict()
)
```

        Forecast of latent factor premia.

            AssetForecastResult

      dataclass

```python
AssetForecastResult(
    expected_returns,
    timestamps=(),
    asset_ids=(),
    metadata=dict(),
)
```

        Asset-level expected-return forecasts.

            AssetSignalResult

      dataclass

```python
AssetSignalResult(
    signal_values,
    timestamps=(),
    asset_ids=(),
    metadata=dict(),
)
```

        Asset-level predictive signals.

            AssetWeightsResult

      dataclass

```python
AssetWeightsResult(
    weights, timestamps=(), asset_ids=(), metadata=dict()
)
```

        Cross-sectional asset-weight output indexed by date and asset.

            StochasticDiscountFactorState

      dataclass

```python
StochasticDiscountFactorState(
    asset_weights,
    sdf_values=None,
    checkpoint_epoch=None,
    timestamps=(),
    asset_ids=(),
    metadata=dict(),
)
```

        Structural state extracted from a stochastic discount factor model.

            PortfolioWeightsResult

      dataclass

```python
PortfolioWeightsResult(
    weights,
    checkpoint_step=None,
    timestamps=(),
    asset_ids=(),
    metadata=dict(),
)
```

        Portfolio-weight output for end-to-end allocators.

            LatentFactorPrediction

      dataclass

```python
LatentFactorPrediction(
    state, factor_forecast, asset_forecast
)
```

        Full prediction bundle from a latent-factor pipeline.

            PortfolioPrediction

      dataclass

```python
PortfolioPrediction(raw_weights, processed_weights)
```

        Full prediction bundle from a portfolio-allocation pipeline.

Configs

            configs

        Public config dataclasses.

            SAEConfig

      dataclass

```python
SAEConfig(
    seed=42,
    device="cpu",
    dtype="float64",
    task_type="regression",
    bottleneck_dim=96,
    aux_hidden_dim=96,
    main_hidden_units=(896, 448, 448, 256),
    dropout_rates=None,
    noise_std=0.035,
    alpha=1.0,
    aux_weight=1.0,
    n_epochs=50,
    batch_size=None,
    checkpoint_interval=5,
    checkpoint_epochs=(),
    default_checkpoint=None,
    lr=0.0001,
)
```

              Bases: AssetPredictionConfig

        Config for supervised autoencoder predictors.

            AR1ForecasterConfig

      dataclass

```python
AR1ForecasterConfig(seed=42, device='cpu', dtype='float64')
```

              Bases: BaseModelConfig

        Config for per-factor AR(1) forecasts.

            EWMABaseForecasterConfig

      dataclass

```python
EWMABaseForecasterConfig(
    seed=42, device="cpu", dtype="float64", half_life=12.0
)
```

              Bases: BaseModelConfig

        Config for EWMA factor-premium forecasts.

            ExpandingMeanForecasterConfig

      dataclass

```python
ExpandingMeanForecasterConfig(
    seed=42, device="cpu", dtype="float64"
)
```

              Bases: BaseModelConfig

        Config for the historical-mean factor-premium baseline.

            CAEConfig

      dataclass

```python
CAEConfig(
    seed=42,
    device="cpu",
    dtype="float64",
    n_factors=5,
    task_type="regression",
    hidden_units=(32,),
    n_ensemble=1,
    n_epochs=50,
    checkpoint_interval=5,
    checkpoint_epochs=(),
    default_checkpoint=None,
    lr=0.001,
    lambda_l1=0.0001,
    batch_size=10000,
)
```

              Bases: LatentFactorConfig

        Config for conditional autoencoders.

            IPCAConfig

      dataclass

```python
IPCAConfig(
    seed=42,
    device="cpu",
    dtype="float64",
    n_factors=5,
    max_iter=10000,
    tol=1e-06,
    factor_ridge=1e-06,
    gamma_ridge=1e-06,
)
```

              Bases: LatentFactorConfig

        Config for IPCA.

            PCAConfig

      dataclass

```python
PCAConfig(
    seed=42, device="cpu", dtype="float64", n_factors=5
)
```

              Bases: LatentFactorConfig

        Config for PCA and related persistent-panel baselines.

            RPPCAConfig

      dataclass

```python
RPPCAConfig(
    seed=42,
    device="cpu",
    dtype="float64",
    n_factors=5,
    gamma=0.0,
    base_moment="second_moment",
    scale_by_asset_volatility=False,
    normalize_loadings="unit_length",
    orthogonalize_factors=False,
)
```

              Bases: LatentFactorConfig

        Config for risk-premium-aware PCA.

            StochasticDiscountFactorConfig

      dataclass

```python
StochasticDiscountFactorConfig(
    seed=42,
    device="cpu",
    dtype="float64",
    state_dim_sdf=4,
    state_dim_moment=32,
    hidden_dim=64,
    n_instruments=8,
    dropout=0.05,
    n_epochs_unc=256,
    n_epochs_moment=64,
    n_epochs_cond=1024,
    checkpoint_interval=None,
    checkpoint_epochs=(),
    default_checkpoint=None,
    beta_state_dim=4,
    beta_hidden_dim=64,
    beta_n_epochs=256,
    beta_checkpoint_interval=None,
    beta_checkpoint_epochs=(),
    beta_default_checkpoint=None,
    beta_lr=0.001,
    burn_in_epochs=0,
    lr=0.001,
    weight_decay=0.0,
)
```

              Bases: BaseModelConfig

        Config for stochastic discount factor networks.

            DeepPortfolioConfig

      dataclass

```python
DeepPortfolioConfig(
    seed=42,
    device="cpu",
    dtype="float64",
    turnover_penalty=0.0,
    dropout=0.1,
    asset_embedding_dim=8,
    group_embedding_dim=4,
    use_group_embedding=False,
    use_cost_in_context=False,
    vvsn_hidden_dim=64,
    batch_size=16,
    learning_rate=0.0001,
    weight_decay=0.0001,
    max_grad_norm=1.0,
    annualization_factor=252.0,
    sharpe_eps=1e-08,
    gamma_cost=0.5,
    softmin_tau=0.2,
    softmin_lambda=0.1,
    burn_in=0,
    max_iters=200,
    eval_every=10,
    metric_ema_alpha=0.45,
    metric_min_delta=0.001,
    early_stopping_patience=20,
    early_stopping_burn_in_iters=20,
    checkpoint_every=10,
    checkpoint_steps=(),
    default_checkpoint=None,
    d_model=64,
    n_heads=2,
    lstm_layers=1,
    temporal_mha_layers=1,
    cross_attention_heads=2,
    cross_attention_lag=1,
    macro_gnn_heads=2,
    adapter_hidden_mult=2,
)
```

              Bases: PortfolioConfig

        Config for DeePM-style end-to-end portfolio learners.

            LinearPortfolioConfig

      dataclass

```python
LinearPortfolioConfig(
    seed=42,
    device="cpu",
    dtype="float64",
    turnover_penalty=0.0,
    dropout=0.1,
    asset_embedding_dim=8,
    group_embedding_dim=4,
    use_group_embedding=False,
    use_cost_in_context=False,
    vvsn_hidden_dim=64,
    batch_size=16,
    learning_rate=0.0001,
    weight_decay=0.0001,
    max_grad_norm=1.0,
    annualization_factor=252.0,
    sharpe_eps=1e-08,
    gamma_cost=0.5,
    softmin_tau=0.2,
    softmin_lambda=0.1,
    burn_in=0,
    max_iters=200,
    eval_every=10,
    metric_ema_alpha=0.45,
    metric_min_delta=0.001,
    early_stopping_patience=20,
    early_stopping_burn_in_iters=20,
    checkpoint_every=10,
    checkpoint_steps=(),
    default_checkpoint=None,
    ridge_alpha=0.0001,
    fit_intercept=True,
    gross_exposure=1.0,
    net_exposure=0.0,
    max_abs_weight=None,
)
```

              Bases: PortfolioConfig

        Config for a pooled linear feature portfolio baseline.

            LSTMPortfolioConfig

      dataclass

```python
LSTMPortfolioConfig(
    seed=42,
    device="cpu",
    dtype="float64",
    turnover_penalty=0.0,
    dropout=0.1,
    asset_embedding_dim=8,
    group_embedding_dim=4,
    use_group_embedding=False,
    use_cost_in_context=False,
    vvsn_hidden_dim=64,
    batch_size=16,
    learning_rate=0.0001,
    weight_decay=0.0001,
    max_grad_norm=1.0,
    annualization_factor=252.0,
    sharpe_eps=1e-08,
    gamma_cost=0.5,
    softmin_tau=0.2,
    softmin_lambda=0.1,
    burn_in=0,
    max_iters=200,
    eval_every=10,
    metric_ema_alpha=0.45,
    metric_min_delta=0.001,
    early_stopping_patience=20,
    early_stopping_burn_in_iters=20,
    checkpoint_every=10,
    checkpoint_steps=(),
    default_checkpoint=None,
    hidden_size=64,
    n_layers=1,
)
```

              Bases: PortfolioConfig

        Starter config for a sequence-based portfolio learner.

Pipelines

            pipelines

        Composable pipelines for finance-native model workflows.

            LatentFactorForecastPipeline

```python
LatentFactorForecastPipeline(model, forecaster, mapper)
```

        Compose structural extraction, factor forecasting, and asset mapping.

                    Source code in src/ml4t/models/pipelines.py
```python
41
42
43
44
45
46
47
48
49
```
```python
def __init__(
    self,
    model: LatentFactorModel,
    forecaster: FactorForecaster,
    mapper: AssetMapper,
) -> None:
    self.model = model
    self.forecaster = forecaster
    self.mapper = mapper
```

            PipelineFitResult

      dataclass

```python
PipelineFitResult(structural_fit, factor_forecast_fit)
```

        Fit summaries for each stage of a latent-factor pipeline.

            PortfolioAllocationPipeline

```python
PortfolioAllocationPipeline(model, *, postprocessors=())
```

        Compose a portfolio model with optional weight post-processing hooks.

                    Source code in src/ml4t/models/pipelines.py
```python
79
80
81
82
83
84
85
86
```
```python
def __init__(
    self,
    model: PortfolioModel,
    *,
    postprocessors: tuple[PortfolioPostprocessor, ...] = (),
) -> None:
    self.model = model
    self.postprocessors = postprocessors
```

            PortfolioPipelineFitResult

      dataclass

```python
PortfolioPipelineFitResult(model_fit)
```

        Fit summaries for a portfolio-allocation pipeline.

Stability
The API Stability page defines the public
surface for the 0.1 stable line.
Integration

            integration

        Integration helpers for cross-library data contracts.

            BacktestDataFeedInputs

      dataclass

```python
BacktestDataFeedInputs(
    feed_spec,
    prices_frame=None,
    prices_path=None,
    signals=None,
    context=None,
    metadata=dict(),
)
```

        Structured handoff payload for ml4t.backtest.DataFeed.

            to_datafeed_kwargs

```python
to_datafeed_kwargs()
```

        Return kwargs compatible with ml4t.backtest.DataFeed.

              Source code in src/ml4t/models/integration/backtest.py
```python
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
```
```python
def to_datafeed_kwargs(self) -> dict[str, Any]:
    """Return kwargs compatible with ``ml4t.backtest.DataFeed``."""

    kwargs: dict[str, Any] = {"feed_spec": dict(self.feed_spec)}
    if self.prices_frame is not None:
        kwargs["prices_df"] = self.prices_frame
    if self.prices_path is not None:
        kwargs["prices_path"] = str(self.prices_path)
    if self.signals is not None:
        kwargs["signals_df"] = self.signals.to_polars()
    if self.context is not None:
        kwargs["context_df"] = self.context.to_polars()
    return kwargs
```

            ResolvedDatasetSchema

      dataclass

```python
ResolvedDatasetSchema(
    timestamp_col, entity_col, metadata=dict()
)
```

        Resolved timestamp/entity column contract for a tabular dataset.

            ContextFrame

      dataclass

```python
ContextFrame(columns, rows, metadata=dict())
```

              Bases: ResultsFrame

        Wide context features for backtest handoff.

            PredictionsFrame

      dataclass

```python
PredictionsFrame(columns, rows, metadata=dict())
```

              Bases: ResultsFrame

        Long-format asset prediction results.

            ResultsFrame

      dataclass

```python
ResultsFrame(columns, rows, metadata=dict())
```

        Tabular model results with optional export helpers.

            to_dicts

```python
to_dicts()
```

        Return the frame as a list of row dictionaries.

              Source code in src/ml4t/models/integration/surfaces.py
```python
32
33
34
35
```
```python
def to_dicts(self) -> list[dict[str, Any]]:
    """Return the frame as a list of row dictionaries."""

    return [dict(zip(self.columns, row, strict=True)) for row in self.rows]
```

            to_columnar

```python
to_columnar()
```

        Return the frame as columnar Python lists.

              Source code in src/ml4t/models/integration/surfaces.py
```python
37
38
39
40
41
42
43
44
```
```python
def to_columnar(self) -> dict[str, list[Any]]:
    """Return the frame as columnar Python lists."""

    data = {column: [] for column in self.columns}
    for row in self.rows:
        for column, value in zip(self.columns, row, strict=True):
            data[column].append(value)
    return data
```

            to_polars

```python
to_polars()
```

        Return the frame as a Polars DataFrame when Polars is installed.

              Source code in src/ml4t/models/integration/surfaces.py
```python
46
47
48
49
50
```
```python
def to_polars(self) -> Any:
    """Return the frame as a Polars DataFrame when Polars is installed."""

    pl = _import_polars()
    return pl.DataFrame(self.to_dicts())
```

            write_parquet

```python
write_parquet(path, *, compression='zstd')
```

        Write the frame to parquet when Polars is installed.

              Source code in src/ml4t/models/integration/surfaces.py
```python
52
53
54
55
56
57
58
```
```python
def write_parquet(self, path: str | Path, *, compression: str = "zstd") -> Path:
    """Write the frame to parquet when Polars is installed."""

    output_path = Path(path)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    self.to_polars().write_parquet(output_path, compression=compression)
    return output_path
```

            SignalsFrame

      dataclass

```python
SignalsFrame(columns, rows, metadata=dict())
```

              Bases: ResultsFrame

        Long-format asset or portfolio signal results.

            WeightsFrame

      dataclass

```python
WeightsFrame(columns, rows, metadata=dict())
```

              Bases: ResultsFrame

        Long-format target-weight results.

            backtest_datafeed_inputs

```python
backtest_datafeed_inputs(
    *,
    prices_frame=None,
    prices_path=None,
    signals=None,
    context=None,
    schema=None,
    timestamp_col=None,
    entity_col=None,
    price_col=None,
    open_col=None,
    high_col=None,
    low_col=None,
    close_col=None,
    volume_col=None,
    bid_col=None,
    ask_col=None,
    mid_col=None,
    bid_size_col=None,
    ask_size_col=None,
    calendar=UNSET,
    timezone=None,
    data_frequency=None,
    bar_type=None,
    timestamp_semantics=None,
    session_start_time=None,
    metadata=None,
)
```

        Build a structured DataFeed handoff from model outputs and market-data metadata.

              Source code in src/ml4t/models/integration/backtest.py
```python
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
```
```python
def backtest_datafeed_inputs(
    *,
    prices_frame: Any | None = None,
    prices_path: str | Path | None = None,
    signals: PredictionsFrame | SignalsFrame | WeightsFrame | None = None,
    context: ContextFrame | None = None,
    schema: Any | None = None,
    timestamp_col: str | None = None,
    entity_col: str | None = None,
    price_col: str | None = None,
    open_col: str | None = None,
    high_col: str | None = None,
    low_col: str | None = None,
    close_col: str | None = None,
    volume_col: str | None = None,
    bid_col: str | None = None,
    ask_col: str | None = None,
    mid_col: str | None = None,
    bid_size_col: str | None = None,
    ask_size_col: str | None = None,
    calendar: str | None | _CalendarUnset = _CalendarUnset.UNSET,
    timezone: str | None = None,
    data_frequency: Any | None = None,
    bar_type: str | None = None,
    timestamp_semantics: str | None = None,
    session_start_time: str | None = None,
    metadata: dict[str, Any] | None = None,
) -> BacktestDataFeedInputs:
    """Build a structured ``DataFeed`` handoff from model outputs and market-data metadata."""

    if prices_frame is None and prices_path is None:
        raise ValueError("Provide either prices_frame or prices_path")
    if prices_frame is not None and prices_path is not None:
        raise ValueError("Provide prices_frame or prices_path, not both")

    feed_spec = resolve_feed_spec_mapping(
        prices_frame,
        schema=schema,
        timestamp_col=timestamp_col,
        entity_col=entity_col,
        price_col=price_col,
        open_col=open_col,
        high_col=high_col,
        low_col=low_col,
        close_col=close_col,
        volume_col=volume_col,
        bid_col=bid_col,
        ask_col=ask_col,
        mid_col=mid_col,
        bid_size_col=bid_size_col,
        ask_size_col=ask_size_col,
        calendar=calendar,
        timezone=timezone,
        data_frequency=data_frequency,
        bar_type=bar_type,
        timestamp_semantics=timestamp_semantics,
        session_start_time=session_start_time,
    )
    combined_metadata = dict(metadata or {})
    if signals is not None:
        combined_metadata.setdefault("signal_frame_type", signals.metadata.get("frame_type"))
    return BacktestDataFeedInputs(
        feed_spec=feed_spec,
        prices_frame=prices_frame,
        prices_path=prices_path,
        signals=signals,
        context=context,
        metadata=combined_metadata,
    )
```

            backtest_inputs_from_asset_forecast

```python
backtest_inputs_from_asset_forecast(
    forecast,
    *,
    prices_frame=None,
    prices_path=None,
    schema=None,
    context=None,
    timestamp_col=None,
    entity_col=None,
    price_col=None,
    open_col=None,
    high_col=None,
    low_col=None,
    close_col=None,
    volume_col=None,
    bid_col=None,
    ask_col=None,
    mid_col=None,
    bid_size_col=None,
    ask_size_col=None,
    calendar=UNSET,
    timezone=None,
    data_frequency=None,
    bar_type=None,
    timestamp_semantics=None,
    session_start_time=None,
    constants=None,
    metadata=None,
)
```

        Build DataFeed inputs directly from an asset-forecast result.

              Source code in src/ml4t/models/integration/backtest.py
```python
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
```
```python
def backtest_inputs_from_asset_forecast(
    forecast: AssetForecastResult,
    *,
    prices_frame: Any | None = None,
    prices_path: str | Path | None = None,
    schema: Any | None = None,
    context: ContextFrame | None = None,
    timestamp_col: str | None = None,
    entity_col: str | None = None,
    price_col: str | None = None,
    open_col: str | None = None,
    high_col: str | None = None,
    low_col: str | None = None,
    close_col: str | None = None,
    volume_col: str | None = None,
    bid_col: str | None = None,
    ask_col: str | None = None,
    mid_col: str | None = None,
    bid_size_col: str | None = None,
    ask_size_col: str | None = None,
    calendar: str | None | _CalendarUnset = _CalendarUnset.UNSET,
    timezone: str | None = None,
    data_frequency: Any | None = None,
    bar_type: str | None = None,
    timestamp_semantics: str | None = None,
    session_start_time: str | None = None,
    constants: dict[str, Any] | None = None,
    metadata: dict[str, Any] | None = None,
) -> BacktestDataFeedInputs:
    """Build ``DataFeed`` inputs directly from an asset-forecast result."""

    return backtest_datafeed_inputs(
        prices_frame=prices_frame,
        prices_path=prices_path,
        signals=predictions_frame_from_asset_forecast(forecast, constants=constants),
        context=context,
        schema=schema,
        timestamp_col=timestamp_col,
        entity_col=entity_col,
        price_col=price_col,
        open_col=open_col,
        high_col=high_col,
        low_col=low_col,
        close_col=close_col,
        volume_col=volume_col,
        bid_col=bid_col,
        ask_col=ask_col,
        mid_col=mid_col,
        bid_size_col=bid_size_col,
        ask_size_col=ask_size_col,
        calendar=calendar,
        timezone=timezone,
        data_frequency=data_frequency,
        bar_type=bar_type,
        timestamp_semantics=timestamp_semantics,
        session_start_time=session_start_time,
        metadata=metadata,
    )
```

            backtest_inputs_from_asset_signal

```python
backtest_inputs_from_asset_signal(
    signal,
    *,
    prices_frame=None,
    prices_path=None,
    schema=None,
    context=None,
    timestamp_col=None,
    entity_col=None,
    price_col=None,
    open_col=None,
    high_col=None,
    low_col=None,
    close_col=None,
    volume_col=None,
    bid_col=None,
    ask_col=None,
    mid_col=None,
    bid_size_col=None,
    ask_size_col=None,
    calendar=UNSET,
    timezone=None,
    data_frequency=None,
    bar_type=None,
    timestamp_semantics=None,
    session_start_time=None,
    constants=None,
    metadata=None,
)
```

        Build DataFeed inputs directly from an asset-signal result.

              Source code in src/ml4t/models/integration/backtest.py
```python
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
```
```python
def backtest_inputs_from_asset_signal(
    signal: AssetSignalResult,
    *,
    prices_frame: Any | None = None,
    prices_path: str | Path | None = None,
    schema: Any | None = None,
    context: ContextFrame | None = None,
    timestamp_col: str | None = None,
    entity_col: str | None = None,
    price_col: str | None = None,
    open_col: str | None = None,
    high_col: str | None = None,
    low_col: str | None = None,
    close_col: str | None = None,
    volume_col: str | None = None,
    bid_col: str | None = None,
    ask_col: str | None = None,
    mid_col: str | None = None,
    bid_size_col: str | None = None,
    ask_size_col: str | None = None,
    calendar: str | None | _CalendarUnset = _CalendarUnset.UNSET,
    timezone: str | None = None,
    data_frequency: Any | None = None,
    bar_type: str | None = None,
    timestamp_semantics: str | None = None,
    session_start_time: str | None = None,
    constants: dict[str, Any] | None = None,
    metadata: dict[str, Any] | None = None,
) -> BacktestDataFeedInputs:
    """Build ``DataFeed`` inputs directly from an asset-signal result."""

    return backtest_datafeed_inputs(
        prices_frame=prices_frame,
        prices_path=prices_path,
        signals=predictions_frame_from_asset_signal(signal, constants=constants),
        context=context,
        schema=schema,
        timestamp_col=timestamp_col,
        entity_col=entity_col,
        price_col=price_col,
        open_col=open_col,
        high_col=high_col,
        low_col=low_col,
        close_col=close_col,
        volume_col=volume_col,
        bid_col=bid_col,
        ask_col=ask_col,
        mid_col=mid_col,
        bid_size_col=bid_size_col,
        ask_size_col=ask_size_col,
        calendar=calendar,
        timezone=timezone,
        data_frequency=data_frequency,
        bar_type=bar_type,
        timestamp_semantics=timestamp_semantics,
        session_start_time=session_start_time,
        metadata=metadata,
    )
```

            backtest_inputs_from_weights

```python
backtest_inputs_from_weights(
    weights,
    *,
    prices_frame=None,
    prices_path=None,
    schema=None,
    as_context=False,
    context_prefix="w_",
    timestamp_col=None,
    entity_col=None,
    price_col=None,
    open_col=None,
    high_col=None,
    low_col=None,
    close_col=None,
    volume_col=None,
    bid_col=None,
    ask_col=None,
    mid_col=None,
    bid_size_col=None,
    ask_size_col=None,
    calendar=UNSET,
    timezone=None,
    data_frequency=None,
    bar_type=None,
    timestamp_semantics=None,
    session_start_time=None,
    constants=None,
    metadata=None,
)
```

        Build DataFeed inputs directly from target-weight outputs.

              Source code in src/ml4t/models/integration/backtest.py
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
```
```python
def backtest_inputs_from_weights(
    weights: AssetWeightsResult | PortfolioWeightsResult,
    *,
    prices_frame: Any | None = None,
    prices_path: str | Path | None = None,
    schema: Any | None = None,
    as_context: bool = False,
    context_prefix: str = "w_",
    timestamp_col: str | None = None,
    entity_col: str | None = None,
    price_col: str | None = None,
    open_col: str | None = None,
    high_col: str | None = None,
    low_col: str | None = None,
    close_col: str | None = None,
    volume_col: str | None = None,
    bid_col: str | None = None,
    ask_col: str | None = None,
    mid_col: str | None = None,
    bid_size_col: str | None = None,
    ask_size_col: str | None = None,
    calendar: str | None | _CalendarUnset = _CalendarUnset.UNSET,
    timezone: str | None = None,
    data_frequency: Any | None = None,
    bar_type: str | None = None,
    timestamp_semantics: str | None = None,
    session_start_time: str | None = None,
    constants: dict[str, Any] | None = None,
    metadata: dict[str, Any] | None = None,
) -> BacktestDataFeedInputs:
    """Build ``DataFeed`` inputs directly from target-weight outputs."""

    signals = None if as_context else _weights_frame(weights, constants=constants)
    context = context_frame_from_weights(weights, prefix=context_prefix, constants=constants)
    return backtest_datafeed_inputs(
        prices_frame=prices_frame,
        prices_path=prices_path,
        signals=signals,
        context=context if as_context else None,
        schema=schema,
        timestamp_col=timestamp_col,
        entity_col=entity_col,
        price_col=price_col,
        open_col=open_col,
        high_col=high_col,
        low_col=low_col,
        close_col=close_col,
        volume_col=volume_col,
        bid_col=bid_col,
        ask_col=ask_col,
        mid_col=mid_col,
        bid_size_col=bid_size_col,
        ask_size_col=ask_size_col,
        calendar=calendar,
        timezone=timezone,
        data_frequency=data_frequency,
        bar_type=bar_type,
        timestamp_semantics=timestamp_semantics,
        session_start_time=session_start_time,
        metadata=metadata,
    )
```

            resolve_feed_spec_mapping

```python
resolve_feed_spec_mapping(
    frame=None,
    *,
    schema=None,
    timestamp_col=None,
    entity_col=None,
    price_col=None,
    open_col=None,
    high_col=None,
    low_col=None,
    close_col=None,
    volume_col=None,
    bid_col=None,
    ask_col=None,
    mid_col=None,
    bid_size_col=None,
    ask_size_col=None,
    calendar=UNSET,
    timezone=None,
    data_frequency=None,
    bar_type=None,
    timestamp_semantics=None,
    session_start_time=None,
)
```

        Resolve a FeedSpec-compatible mapping from schema metadata and overrides.

              Source code in src/ml4t/models/integration/backtest.py
```python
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
```
```python
def resolve_feed_spec_mapping(
    frame: Any | None = None,
    *,
    schema: Any | None = None,
    timestamp_col: str | None = None,
    entity_col: str | None = None,
    price_col: str | None = None,
    open_col: str | None = None,
    high_col: str | None = None,
    low_col: str | None = None,
    close_col: str | None = None,
    volume_col: str | None = None,
    bid_col: str | None = None,
    ask_col: str | None = None,
    mid_col: str | None = None,
    bid_size_col: str | None = None,
    ask_size_col: str | None = None,
    calendar: str | None | _CalendarUnset = _CalendarUnset.UNSET,
    timezone: str | None = None,
    data_frequency: Any | None = None,
    bar_type: str | None = None,
    timestamp_semantics: str | None = None,
    session_start_time: str | None = None,
) -> dict[str, Any]:
    """Resolve a ``FeedSpec``-compatible mapping from schema metadata and overrides."""

    spec_mapping = _coerce_feed_spec_mapping(schema)

    if frame is not None and _supports_schema_resolution(frame):
        resolved_schema = resolve_dataset_schema(
            frame,
            schema=schema,
            timestamp_col=timestamp_col,
            entity_col=entity_col,
        )
        spec_mapping["timestamp_col"] = resolved_schema.timestamp_col
        spec_mapping["entity_col"] = resolved_schema.entity_col
    else:
        if timestamp_col is not None:
            spec_mapping["timestamp_col"] = timestamp_col
        else:
            spec_mapping.setdefault("timestamp_col", spec_mapping.get("timestamp_col", "timestamp"))
        if entity_col is not None:
            spec_mapping["entity_col"] = entity_col
        else:
            spec_mapping.setdefault("entity_col", spec_mapping.get("entity_col", "asset"))

    overrides = {
        "price_col": price_col,
        "open_col": open_col,
        "high_col": high_col,
        "low_col": low_col,
        "close_col": close_col,
        "volume_col": volume_col,
        "bid_col": bid_col,
        "ask_col": ask_col,
        "mid_col": mid_col,
        "bid_size_col": bid_size_col,
        "ask_size_col": ask_size_col,
        "timezone": timezone,
        "data_frequency": data_frequency,
        "bar_type": bar_type,
        "timestamp_semantics": timestamp_semantics,
        "session_start_time": session_start_time,
    }
    for key, value in overrides.items():
        if value is not None:
            spec_mapping[key] = value

    if calendar is not _CalendarUnset.UNSET:
        if calendar is not None and (not isinstance(calendar, str) or not calendar.strip()):
            raise ValueError("calendar must be a non-empty name or None")
        spec_mapping["calendar"] = calendar
        spec_mapping["time_contract_version"] = 2

    if price_col is None:
        if close_col is not None:
            spec_mapping["price_col"] = close_col
        elif spec_mapping.get("price_col") == "close" and spec_mapping.get("close_col") not in (
            None,
            "close",
        ):
            spec_mapping["price_col"] = spec_mapping["close_col"]
    if "close_col" in spec_mapping and "price_col" not in spec_mapping:
        spec_mapping["price_col"] = spec_mapping["close_col"]
    spec_mapping.setdefault("price_col", "close")
    spec_mapping.setdefault("open_col", "open")
    spec_mapping.setdefault("high_col", "high")
    spec_mapping.setdefault("low_col", "low")
    spec_mapping.setdefault("close_col", spec_mapping["price_col"])
    spec_mapping.setdefault("volume_col", "volume")
    return spec_mapping
```

            cross_section_batch_from_long_frame

```python
cross_section_batch_from_long_frame(
    frame,
    *,
    schema=None,
    feature_cols,
    return_col=None,
    context_cols=(),
    timestamp_col=None,
    entity_col=None,
    metadata=None,
)
```

        Build a ragged cross-sectional batch from a long-format frame.

              Source code in src/ml4t/models/integration/data.py
```python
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
```
```python
def cross_section_batch_from_long_frame(
    frame: Any,
    *,
    schema: Any | None = None,
    feature_cols: Sequence[str],
    return_col: str | None = None,
    context_cols: Sequence[str] = (),
    timestamp_col: str | None = None,
    entity_col: str | None = None,
    metadata: Mapping[str, Any] | None = None,
) -> CrossSectionBatch:
    """Build a ragged cross-sectional batch from a long-format frame."""

    resolved = resolve_dataset_schema(
        frame,
        schema=schema,
        timestamp_col=timestamp_col,
        entity_col=entity_col,
    )
    records = _sorted_records(
        frame, timestamp_col=resolved.timestamp_col, entity_col=resolved.entity_col
    )
    timestamps = tuple(_ordered_unique(record[resolved.timestamp_col] for record in records))
    asset_ids = tuple(
        str(asset) for asset in _ordered_unique(record[resolved.entity_col] for record in records)
    )
    asset_index = {asset: idx for idx, asset in enumerate(asset_ids)}
    grouped_assets = {
        timestamp: [record for record in records if record[resolved.timestamp_col] == timestamp]
        for timestamp in timestamps
    }
    characteristics = np.full(
        (len(timestamps), len(asset_ids), len(feature_cols)),
        np.nan,
        dtype=np.float64,
    )
    returns = (
        np.full((len(timestamps), len(asset_ids)), np.nan, dtype=np.float64)
        if return_col is not None
        else None
    )
    mask = np.zeros((len(timestamps), len(asset_ids)), dtype=bool)

    context_features = None
    if context_cols:
        context_features = np.full((len(timestamps), len(context_cols)), np.nan, dtype=np.float64)

    for t_idx, timestamp in enumerate(timestamps):
        records_t = grouped_assets[timestamp]
        seen_assets: set[str] = set()
        for record in records_t:
            asset = str(record[resolved.entity_col])
            if asset in seen_assets:
                raise ValueError(
                    "Duplicate (timestamp, entity) row encountered in long-format "
                    f"cross-sectional data: {(timestamp, asset)}"
                )
            seen_assets.add(asset)
            a_idx = asset_index[asset]
            mask[t_idx, a_idx] = True
            for f_idx, feature_col in enumerate(feature_cols):
                value = record[feature_col]
                characteristics[t_idx, a_idx, f_idx] = float(value) if _is_finite(value) else np.nan
            if returns is not None and return_col is not None:
                value = record[return_col]
                returns[t_idx, a_idx] = float(value) if _is_finite(value) else np.nan

        if context_features is not None and records_t:
            for c_idx, context_col in enumerate(context_cols):
                values = np.asarray([record[context_col] for record in records_t], dtype=object)
                finite_values = [value for value in values if _is_finite(value)]
                if not finite_values:
                    context_features[t_idx, c_idx] = np.nan
                    continue
                first_value = float(finite_values[0])
                if any(abs(float(value) - first_value) > 1e-12 for value in finite_values[1:]):
                    raise ValueError(
                        f"context column {context_col!r} must be constant within timestamp "
                        f"{timestamp!r}"
                    )
                context_features[t_idx, c_idx] = first_value

    combined_metadata = dict(metadata or {})
    combined_metadata.update(resolved.metadata)
    return CrossSectionBatch(
        characteristics=characteristics,
        returns=returns,
        context_features=context_features,
        timestamps=timestamps,
        asset_ids=asset_ids,
        mask=mask,
        metadata=combined_metadata,
    )
```

            persistent_panel_batch_from_long_frame

```python
persistent_panel_batch_from_long_frame(
    frame,
    *,
    schema=None,
    return_col=None,
    feature_cols=(),
    timestamp_col=None,
    entity_col=None,
    metadata=None,
)
```

        Build a persistent panel batch from a long-format frame.

              Source code in src/ml4t/models/integration/data.py
```python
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
```
```python
def persistent_panel_batch_from_long_frame(
    frame: Any,
    *,
    schema: Any | None = None,
    return_col: str | None = None,
    feature_cols: Sequence[str] = (),
    timestamp_col: str | None = None,
    entity_col: str | None = None,
    metadata: Mapping[str, Any] | None = None,
) -> PersistentPanelBatch:
    """Build a persistent panel batch from a long-format frame."""

    resolved = resolve_dataset_schema(
        frame,
        schema=schema,
        timestamp_col=timestamp_col,
        entity_col=entity_col,
    )
    records = _sorted_records(
        frame, timestamp_col=resolved.timestamp_col, entity_col=resolved.entity_col
    )
    timestamps = tuple(_ordered_unique(record[resolved.timestamp_col] for record in records))
    asset_ids = tuple(
        str(asset) for asset in _ordered_unique(record[resolved.entity_col] for record in records)
    )
    time_index = {timestamp: idx for idx, timestamp in enumerate(timestamps)}
    asset_index = {asset: idx for idx, asset in enumerate(asset_ids)}

    returns = None
    if return_col is not None:
        returns = np.full((len(timestamps), len(asset_ids)), np.nan, dtype=np.float64)

    characteristics = None
    if feature_cols:
        characteristics = np.full(
            (len(timestamps), len(asset_ids), len(feature_cols)),
            np.nan,
            dtype=np.float64,
        )

    seen: set[tuple[Any, str]] = set()
    for record in records:
        key = (record[resolved.timestamp_col], str(record[resolved.entity_col]))
        if key in seen:
            raise ValueError(
                f"Duplicate (timestamp, entity) row encountered in long-format panel data: {key}"
            )
        seen.add(key)
        t_idx = time_index[record[resolved.timestamp_col]]
        a_idx = asset_index[str(record[resolved.entity_col])]
        if returns is not None and return_col is not None:
            return_value = record[return_col]
            returns[t_idx, a_idx] = float(return_value) if _is_finite(return_value) else np.nan
        if characteristics is not None:
            for f_idx, feature_col in enumerate(feature_cols):
                value = record[feature_col]
                characteristics[t_idx, a_idx, f_idx] = float(value) if _is_finite(value) else np.nan

    combined_metadata = dict(metadata or {})
    combined_metadata.update(resolved.metadata)
    return PersistentPanelBatch(
        returns=returns,
        characteristics=characteristics,
        timestamps=timestamps,
        asset_ids=asset_ids,
        metadata=combined_metadata,
    )
```

            resolve_dataset_schema

```python
resolve_dataset_schema(
    frame,
    *,
    schema=None,
    timestamp_col=None,
    entity_col=None,
    timestamp_candidates=(
        "timestamp",
        "datetime",
        "date",
        "time",
    ),
    entity_candidates=(
        "asset",
        "symbol",
        "ticker",
        "instrument",
        "security",
    ),
)
```

        Resolve timestamp and entity columns from explicit names or ML4T-style metadata.

              Source code in src/ml4t/models/integration/data.py
```python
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
```
```python
def resolve_dataset_schema(
    frame: Any,
    *,
    schema: Any | None = None,
    timestamp_col: str | None = None,
    entity_col: str | None = None,
    timestamp_candidates: Sequence[str] = ("timestamp", "datetime", "date", "time"),
    entity_candidates: Sequence[str] = ("asset", "symbol", "ticker", "instrument", "security"),
) -> ResolvedDatasetSchema:
    """Resolve timestamp and entity columns from explicit names or ML4T-style metadata."""

    columns = tuple(_frame_columns(frame))
    inferred_schema = _coerce_schema(schema)

    resolved_timestamp = (
        timestamp_col
        or inferred_schema.get("timestamp_col")
        or _first_present(columns, timestamp_candidates)
    )
    if resolved_timestamp is None:
        raise ValueError(
            f"Could not resolve a timestamp column from columns {list(columns)}. "
            f"Expected one of {tuple(timestamp_candidates)} or explicit schema metadata."
        )
    if resolved_timestamp not in columns:
        raise ValueError(
            f"Resolved timestamp column {resolved_timestamp!r} not found in columns {list(columns)}"
        )

    resolved_entity = (
        entity_col
        or inferred_schema.get("entity_col")
        or _first_present(columns, entity_candidates)
    )
    if resolved_entity is None:
        raise ValueError(
            f"Could not resolve an entity column from columns {list(columns)}. "
            f"Expected one of {tuple(entity_candidates)} or explicit schema metadata."
        )
    if resolved_entity not in columns:
        raise ValueError(
            f"Resolved entity column {resolved_entity!r} not found in columns {list(columns)}"
        )

    return ResolvedDatasetSchema(
        timestamp_col=resolved_timestamp,
        entity_col=resolved_entity,
        metadata=inferred_schema,
    )
```

            context_frame_from_weights

```python
context_frame_from_weights(
    weights, *, prefix="w_", constants=None
)
```

        Convert asset weights to a wide context frame for backtest strategies.

              Source code in src/ml4t/models/integration/surfaces.py
```python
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
```
```python
def context_frame_from_weights(
    weights: AssetWeightsResult | PortfolioWeightsResult,
    *,
    prefix: str = "w_",
    constants: dict[str, Any] | None = None,
) -> ContextFrame:
    """Convert asset weights to a wide context frame for backtest strategies."""

    weight_matrix, timestamps, assets = _resolve_weight_matrix(weights)
    constant_columns = tuple((constants or {}).keys())
    columns = ("timestamp", *(f"{prefix}{asset}" for asset in assets), *constant_columns)
    rows: list[tuple[Any, ...]] = []

    for t_idx, timestamp in enumerate(timestamps):
        values = [
            float(weight_matrix[t_idx, a_idx]) if np.isfinite(weight_matrix[t_idx, a_idx]) else 0.0
            for a_idx in range(len(assets))
        ]
        rows.append((timestamp, *values, *tuple((constants or {}).values())))

    metadata = {"frame_type": "context", **weights.metadata}
    if isinstance(weights, PortfolioWeightsResult) and weights.checkpoint_step is not None:
        metadata["checkpoint_step"] = weights.checkpoint_step

    return ContextFrame(columns=columns, rows=tuple(rows), metadata=metadata)
```

            predictions_frame_from_asset_forecast

```python
predictions_frame_from_asset_forecast(
    forecast, *, constants=None
)
```

        Convert asset expected returns to a diagnostic-ready predictions frame.

              Source code in src/ml4t/models/integration/surfaces.py
```python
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
```
```python
def predictions_frame_from_asset_forecast(
    forecast: AssetForecastResult,
    *,
    constants: dict[str, Any] | None = None,
) -> PredictionsFrame:
    """Convert asset expected returns to a diagnostic-ready predictions frame."""

    expected_returns = np.asarray(forecast.expected_returns, dtype=np.float64)
    timestamps = _resolve_timestamps(expected_returns.shape[0], forecast.timestamps)
    assets = _resolve_assets(expected_returns.shape[1], forecast.asset_ids)
    constant_columns = tuple((constants or {}).keys())
    rows: list[tuple[Any, ...]] = []

    for t_idx, timestamp in enumerate(timestamps):
        for a_idx, asset in enumerate(assets):
            value = expected_returns[t_idx, a_idx]
            if not np.isfinite(value):
                continue
            rows.append(
                (
                    timestamp,
                    asset,
                    float(value),
                    *tuple((constants or {}).values()),
                )
            )

    return PredictionsFrame(
        columns=("timestamp", "asset", "prediction_value", *constant_columns),
        rows=tuple(rows),
        metadata={"frame_type": "prediction", **forecast.metadata},
    )
```

            predictions_frame_from_asset_signal

```python
predictions_frame_from_asset_signal(
    signal, *, constants=None
)
```

        Convert asset-level signals to a diagnostic-ready predictions frame.

              Source code in src/ml4t/models/integration/surfaces.py
```python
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
```
```python
def predictions_frame_from_asset_signal(
    signal: AssetSignalResult,
    *,
    constants: dict[str, Any] | None = None,
) -> PredictionsFrame:
    """Convert asset-level signals to a diagnostic-ready predictions frame."""

    signal_values = np.asarray(signal.signal_values, dtype=np.float64)
    timestamps = _resolve_timestamps(signal_values.shape[0], signal.timestamps)
    assets = _resolve_assets(signal_values.shape[1], signal.asset_ids)
    constant_columns = tuple((constants or {}).keys())
    rows: list[tuple[Any, ...]] = []

    for t_idx, timestamp in enumerate(timestamps):
        for a_idx, asset in enumerate(assets):
            value = signal_values[t_idx, a_idx]
            if not np.isfinite(value):
                continue
            rows.append(
                (
                    timestamp,
                    asset,
                    float(value),
                    *tuple((constants or {}).values()),
                )
            )

    return PredictionsFrame(
        columns=("timestamp", "asset", "prediction_value", *constant_columns),
        rows=tuple(rows),
        metadata={"frame_type": "prediction", **signal.metadata},
    )
```

            signals_frame_from_asset_weights

```python
signals_frame_from_asset_weights(
    weights, *, constants=None, selected_threshold=1e-09
)
```

        Convert cross-sectional asset weights to a diagnostic-ready signals frame.

              Source code in src/ml4t/models/integration/surfaces.py
```python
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
```
```python
def signals_frame_from_asset_weights(
    weights: AssetWeightsResult,
    *,
    constants: dict[str, Any] | None = None,
    selected_threshold: float = 1e-9,
) -> SignalsFrame:
    """Convert cross-sectional asset weights to a diagnostic-ready signals frame."""

    return _frame_from_asset_weights(
        weights,
        value_column="signal_value",
        include_selected=True,
        selected_threshold=selected_threshold,
        constants=constants,
        frame_type="signal",
        frame_cls=SignalsFrame,
    )
```

            signals_frame_from_portfolio_weights

```python
signals_frame_from_portfolio_weights(
    weights, *, constants=None, selected_threshold=1e-09
)
```

        Convert portfolio weights to a diagnostic-ready signals frame.

              Source code in src/ml4t/models/integration/surfaces.py
```python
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
```
```python
def signals_frame_from_portfolio_weights(
    weights: PortfolioWeightsResult,
    *,
    constants: dict[str, Any] | None = None,
    selected_threshold: float = 1e-9,
) -> SignalsFrame:
    """Convert portfolio weights to a diagnostic-ready signals frame."""

    return _frame_from_portfolio_weights(
        weights,
        value_column="signal_value",
        include_selected=True,
        selected_threshold=selected_threshold,
        constants=constants,
        frame_type="signal",
        frame_cls=SignalsFrame,
    )
```

            weights_frame_from_asset_weights

```python
weights_frame_from_asset_weights(
    weights, *, constants=None, selected_threshold=1e-09
)
```

        Convert cross-sectional asset weights to a backtest-ready weights frame.

              Source code in src/ml4t/models/integration/surfaces.py
```python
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
```
```python
def weights_frame_from_asset_weights(
    weights: AssetWeightsResult,
    *,
    constants: dict[str, Any] | None = None,
    selected_threshold: float = 1e-9,
) -> WeightsFrame:
    """Convert cross-sectional asset weights to a backtest-ready weights frame."""

    return _frame_from_asset_weights(
        weights,
        value_column="weight",
        include_selected=True,
        selected_threshold=selected_threshold,
        constants=constants,
        frame_type="weight",
        frame_cls=WeightsFrame,
    )
```

            weights_frame_from_portfolio_weights

```python
weights_frame_from_portfolio_weights(
    weights, *, constants=None, selected_threshold=1e-09
)
```

        Convert portfolio weights to a backtest-ready weights frame.

              Source code in src/ml4t/models/integration/surfaces.py
```python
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
```
```python
def weights_frame_from_portfolio_weights(
    weights: PortfolioWeightsResult,
    *,
    constants: dict[str, Any] | None = None,
    selected_threshold: float = 1e-9,
) -> WeightsFrame:
    """Convert portfolio weights to a backtest-ready weights frame."""

    return _frame_from_portfolio_weights(
        weights,
        value_column="weight",
        include_selected=True,
        selected_threshold=selected_threshold,
        constants=constants,
        frame_type="weight",
        frame_cls=WeightsFrame,
    )
```

            write_backtest_frames

```python
write_backtest_frames(
    artifact_dir,
    *,
    predictions=None,
    weights=None,
    compression="zstd",
)
```

        Atomically replace one complete generation of backtest frame artifacts.

              Source code in src/ml4t/models/integration/surfaces.py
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
```
```python
def write_backtest_frames(
    artifact_dir: str | Path,
    *,
    predictions: PredictionsFrame | None = None,
    weights: WeightsFrame | None = None,
    compression: str = "zstd",
) -> dict[str, Path]:
    """Atomically replace one complete generation of backtest frame artifacts."""

    output_dir = Path(artifact_dir)
    if output_dir.exists() and not output_dir.is_dir():
        raise ValueError(f"artifact_dir must be a directory; got {output_dir}")
    output_dir.parent.mkdir(parents=True, exist_ok=True)
    staging_dir = Path(
        tempfile.mkdtemp(prefix=f".{output_dir.name}.staging-", dir=output_dir.parent)
    )
    requested: dict[str, ResultsFrame] = {}
    if predictions is not None:
        requested["predictions"] = predictions
    if weights is not None:
        requested["weights"] = weights

    try:
        for name, frame in requested.items():
            staged_path = staging_dir / f"{name}.parquet"
            frame.write_parquet(staged_path, compression=compression)
            if not staged_path.is_file():
                raise OSError(f"{name} frame writer did not create {staged_path}")
        manifest_path = staging_dir / "manifest.json"
        manifest_path.write_text(
            json.dumps(
                {
                    "format_version": 1,
                    "files": [f"{name}.parquet" for name in sorted(requested)],
                },
                sort_keys=True,
                separators=(",", ":"),
            ),
            encoding="utf-8",
        )
        _publish_generation(staging_dir, output_dir)
    except BaseException:
        shutil.rmtree(staging_dir, ignore_errors=True)
        raise

    return {name: output_dir / f"{name}.parquet" for name in requested}
```

Family Namespaces

Namespace
Purpose

ml4t.models.latent_factors
structural latent-factor estimators

ml4t.models.forecasters
factor-premium forecasters

ml4t.models.mappers
asset-level mapping from factor forecasts

ml4t.models.stochastic_discount_factor
weight-native SDF estimation and return projections

ml4t.models.asset_prediction
direct asset-level predictors

ml4t.models.portfolio
end-to-end portfolio learners

Portfolio model signatures
The portfolio models are imported lazily from ml4t.models. Their class signatures are rendered
here explicitly so all three supported allocators are covered by the generated reference.

            LinearFeaturePortfolioModel

```python
LinearFeaturePortfolioModel(config)
```

              Bases: BasePortfolioModel

        Fit pooled linear factor scores and map them to cross-sectional portfolio weights.

                    Source code in src/ml4t/models/portfolio/linear.py
```python
31
32
33
34
35
36
```
```python
def __init__(self, config: LinearPortfolioConfig) -> None:
    super().__init__(config)
    self.config: LinearPortfolioConfig = config
    self._coefficients: np.ndarray | None = None
    self._asset_ids: tuple[str, ...] = ()
    self._n_features: int | None = None
```

            LSTMPortfolioModel

```python
LSTMPortfolioModel(config)
```

              Bases: BasePortfolioModel

        Sequence-based end-to-end portfolio baseline.

                    Source code in src/ml4t/models/portfolio/lstm.py
```python
138
139
140
141
142
143
144
145
146
```
```python
def __init__(self, config: LSTMPortfolioConfig) -> None:
    super().__init__(config)
    self.config: LSTMPortfolioConfig = config
    self._asset_ids: tuple[str, ...] = ()
    self._n_assets: int | None = None
    self._n_features: int | None = None
    self._n_groups: int | None = None
    self._checkpoint_states: dict[int, dict[str, torch.Tensor]] = {}
    self._history: tuple[dict[str, float | str], ...] = ()
```

            DeepPortfolioModel

```python
DeepPortfolioModel(config)
```

              Bases: BasePortfolioModel

        End-to-end portfolio learner following the DeePM architecture.

                    Source code in src/ml4t/models/portfolio/deep_portfolio.py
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
```
```python
def __init__(self, config: DeepPortfolioConfig) -> None:
    super().__init__(config)
    self.config: DeepPortfolioConfig = config
    self._asset_ids: tuple[str, ...] = ()
    self._n_assets: int | None = None
    self._n_features: int | None = None
    self._n_groups: int | None = None
    self._adjacency_mask: np.ndarray | None = None
    self._checkpoint_states: dict[int, dict[str, torch.Tensor]] = {}
    self._history: tuple[dict[str, float | str], ...] = ()
```
