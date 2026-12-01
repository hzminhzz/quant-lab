<!-- vendored from https://ml4trading.io/docs/data/providers/oanda/ on 2026-12-01; upstream page text, navigation stripped -->
# ml4t-data — providers/oanda

source: https://ml4trading.io/docs/data/providers/oanda/

Oanda Provider
Provider: OandaProvider
Website: oanda.com
API Key: Required
Free Tier: Practice account available

Overview
Oanda provides institutional-grade forex data with comprehensive currency pair coverage.
Best For: Forex trading, institutional FX data

Quick Start
```python
import os
os.environ["OANDA_API_KEY"] = "your_key_here"

from ml4t.data.providers import OandaProvider

provider = OandaProvider()
df = provider.fetch_ohlcv("EUR_USD", "2024-01-01", "2024-12-01", frequency="daily")
provider.close()
```

Symbol Format
Use Oanda's instrument format with underscore:
- EUR_USD, GBP_USD, USD_JPY, etc.

Supported Frequencies

Frequency
Available

1m
✅

5m
✅

1h
✅

daily
✅

weekly
✅

API Key Setup
```python
# Environment variable
export OANDA_API_KEY=your_api_key_here
```

Get credentials by opening a practice account at oanda.com.

Coverage

Major pairs: EUR/USD, GBP/USD, USD/JPY, etc.
Minor pairs: EUR/GBP, GBP/JPY, etc.
Exotic pairs: USD/ZAR, USD/MXN, etc.
Metals: XAU/USD, XAG/USD

See Also

Foreign exchange data sources
Oanda API
Provider reference
