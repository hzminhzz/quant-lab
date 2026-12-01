<!-- vendored from https://ml4trading.io/docs/data/providers/twelve_data/ on 2026-12-01; upstream page text, navigation stripped -->
# ml4t-data — providers/twelve_data

source: https://ml4trading.io/docs/data/providers/twelve_data/

TwelveData Provider
Provider: TwelveDataProvider
Website: twelvedata.com
API Key: Required
Free Tier: 800 API calls/day

Overview
Twelve Data provides authenticated stock, foreign exchange, and cryptocurrency data. Account plans determine quotas and historical depth.
Best For: Multi-asset coverage, alternative data source

Quick Start
```python
import os
os.environ["TWELVE_DATA_API_KEY"] = "your_key_here"

from ml4t.data.providers import TwelveDataProvider

provider = TwelveDataProvider()
df = provider.fetch_ohlcv("AAPL", "2024-01-01", "2024-12-01", frequency="daily")
provider.close()
```

Supported Frequencies

Frequency
Available

daily
✅

weekly
✅

1h
✅

1m
✅

Coverage

US and international stocks
Forex pairs
Cryptocurrencies
ETFs

API Key Setup
```python
# Environment variable
export TWELVE_DATA_API_KEY=your_api_key_here
```

Get your API key at twelvedata.com/account.

Rate Limits

Free: 800 API calls/day, 8 calls/minute
Paid tiers available

See Also

Equity and foreign exchange source references
TwelveData Pricing
Provider reference
