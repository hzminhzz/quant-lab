<!-- vendored from https://ml4trading.io/docs/models/getting-started/installation/ on 2026-12-01; upstream page text, navigation stripped -->
# ml4t-models — getting-started/installation

source: https://ml4trading.io/docs/models/getting-started/installation/

Installation
Base Installation
```python
pip install ml4t-models
```

ml4t-models keeps the base dependency set small. The default install gives you:

typed batch and result contracts
closed-form and NumPy-based model families
pipeline composition utilities
frame adapters that do not require heavy optional dependencies

Optional Extras
Neural Models
Install torch-backed models:
```python
pip install ml4t-models[deep]
```

This extra is required for:

CAEModel
SAEModel
StochasticDiscountFactorModel
LSTMPortfolioModel
DeepPortfolioModel

Cross-Library Integration
Install tabular and spec helpers:
```python
pip install ml4t-models[integration]
```

This extra is useful when you want:

ResultsFrame.to_polars()
parquet writing via write_backtest_frames
ml4t-specs-aware schema resolution

Documentation
Documentation tools are contributor dependencies. From a source checkout, install them with:
```python
uv sync --extra docs
uv run mkdocs build --strict
```

Everything
```python
pip install ml4t-models[all]
```

The all extra installs only user-facing runtime capabilities from deep and integration. It
does not install test, lint, type-check, or documentation tools.
Python Version
Stable releases support:

Python 3.12
Python 3.13
Python 3.14

Python 3.15 is stable. This package currently qualifies its NumPy-based core through a
separate installed-wheel gate. The deep extra enables Torch only below Python 3.15;
use Python 3.12-3.14 for CAE, SAE, SDF and neural portfolio models. Passing the core gate
does not establish neural or accelerator support on Python 3.15.
Development Setup
Using uv:
```python
git clone https://github.com/ml4t/models.git
cd ml4t-models
uv sync --dev --extra docs
```

Run the quality gates:
```python
uv run ruff check src/ tests/ examples/ scripts/
uv run ruff format --check src/ tests/ examples/ scripts/
uv run ty check
uv run pytest tests/ -q
uv build
```

Build the docs:
```python
uv run mkdocs build --strict
```

Related Libraries
ml4t-models is designed to integrate at boundaries with the rest of the ML4T stack:

ml4t-data for dataset loading and canonical schema metadata
ml4t-engineer for feature generation and labels
ml4t-diagnostic for IC, validation, and report generation
ml4t-backtest for execution and backtest state transitions
