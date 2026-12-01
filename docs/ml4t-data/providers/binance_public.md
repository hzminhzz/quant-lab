<!-- vendored from https://ml4trading.io/docs/data/providers/binance_public/ on 2026-12-01; upstream page text, navigation stripped -->
# ml4t-data — providers/binance_public

source: https://ml4trading.io/docs/data/providers/binance_public/

Binance Public Provider
Provider: BinancePublicProvider
Website: data.binance.vision
API Key: Not required
Free Tier: Unlimited

Overview
BinancePublic downloads bulk historical data from Binance's public data repository. No API key or authentication required.
Best For: Bulk crypto historical downloads, no geo-restrictions

Quick Start
```python
from ml4t.data.providers import BinancePublicProvider

provider = BinancePublicProvider()

# Download historical data
df = provider.fetch_ohlcv("BTCUSDT", "2020-01-01", "2024-12-01", frequency="daily")
df = provider.fetch_ohlcv("ETHUSDT", "2023-01-01", "2024-12-01", frequency="1h")

provider.close()
```

Data Source
Data is downloaded from data.binance.vision, Binance's public data archive:

Pre-aggregated OHLCV data
No rate limits
No geo-restrictions
Monthly/daily zip files

Supported Frequencies

Frequency
Available

1m
✅

5m
✅

15m
✅

1h
✅

daily
✅

Symbol Format
Same as Binance:
- BTCUSDT, ETHUSDT, BNBUSDT, etc.

Advantages Over BinanceProvider

Feature
BinancePublic
Binance

Geo-restrictions
None
Yes (some countries)

Rate limits
None
1,200/min

Bulk downloads
Optimized
Standard API

Authentication
Not required
Optional

See Also

Cryptocurrency data sources
Binance Data Portal
Binance Provider
Provider reference
