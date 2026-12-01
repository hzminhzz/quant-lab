<!-- vendored from https://ml4trading.io/docs/backtest/getting-started/installation/ on 2026-12-01; upstream page text, navigation stripped -->
# ml4t-backtest — getting-started/installation

source: https://ml4trading.io/docs/backtest/getting-started/installation/

Installation
Requirements

Python 3.12 or higher
Polars
PyYAML
NumPy

Install from PyPI
```python
pip install ml4t-backtest
```

Or with uv:
```python
uv add ml4t-backtest
```

Install from Source
```python
git clone https://github.com/ml4t/backtest.git
cd backtest
pip install -e .
```

Verify Installation

```python
from ml4t.backtest import Engine, Strategy, DataFeed, BacktestConfig, run_backtest
from ml4t.backtest import StopLoss, TakeProfit, TrailingStop, RuleChain

print("ml4t-backtest installed successfully")
```

Optional Dependencies
Trading calendars for session enforcement (skip weekends/holidays):
```python
pip install pandas-market-calendars
```

ml4t-diagnostic for post-backtest analysis (tearsheets, trade analytics):
```python
pip install ml4t-diagnostic
```

Next Steps

Quickstart -- build and run your first backtest
