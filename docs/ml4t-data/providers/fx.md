<!-- vendored from https://ml4trading.io/docs/data/providers/fx/ on 2026-12-01; upstream page text, navigation stripped -->
# ml4t-data — providers/fx

source: https://ml4trading.io/docs/data/providers/fx/

Foreign Exchange Data Sources
Spot foreign exchange trades over the counter, so there is no consolidated tape. A dealer quote,
an interdealer venue price, and an official reference rate answer different research questions.
Reported volume is source-specific.

Verified September 2026
Entries were checked against the linked official product documentation. Coverage and access
depend on the vendor contract and can change.

Source and product
Coverage or history
Acquisition
Access
Material research caveat
ml4t-data provider

OANDA v20
OANDA account prices and candles for supported instruments
REST and streaming APIs
OANDA account and token
One broker's executable or indicative prices are not the whole OTC market
OandaProvider

Twelve Data
Currency-pair time series and streaming data
REST and WebSocket APIs
API key; plan-dependent
Provider aggregation and delay differ by pair and account
TwelveDataProvider

FXMacroData
Public USD rates and plan-dependent FX macro context
REST API
Public endpoints or API key
Macro and reference series are not executable dealer quotes
FXMacroDataProvider

Massive Forex
Currency aggregates, quotes, and reference data
REST, WebSocket, and flat files
API key; plan-dependent
Confirm contributor, timestamp, and quote-side semantics
MassiveProvider

Dukascopy historical data
FX and CFD history from the Dukascopy trading environment
Download interface
Free
Single broker and venue context; CFD instruments are not spot transactions
No

TrueFX historical downloads
Top-of-book quotes for major and cross currency pairs
Registered file download
Free registration
Contributor set and retention differ from an institutional consolidated product
No

ECB Data Portal exchange rates
Official euro reference rates and related statistical series
SDMX REST API and downloads
Free
Daily reference rates are not intraday or executable market prices
No

LSEG Tick History
Contributed and venue FX quotes within a cross-asset archive
API and managed file delivery
Institutional license
Contributor and venue coverage depend on the licensed package
No

Related References

Macroeconomic data sources
Futures data sources
Market data selection
