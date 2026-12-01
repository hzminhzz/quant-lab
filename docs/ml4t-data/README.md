# Vendored `ml4t-data` user guide

All 65 pages of `https://ml4trading.io/docs/data/` from that section's own
`docs/data/sitemap.xml`, copied 2026-12-01 with navigation stripped and code blocks kept
verbatim. Installed here: `ml4t-data` 0.4.0 (`uv.lock`).

**This documents the library, not the data lake.** `/home/quant/dev/quant/ml4t-data` is a
different artifact — a data-pipeline ops repo (`pyproject` 0.1.0) holding provider scripts
and operational runbooks (Dukascopy wave contracts, index-data-authority, Syncster). Its
docs stay there. What quant-lab needs from *this* guide is the contract of the code it
calls: `ml4t.data.anomaly`, `ml4t.data.validation`, `ml4t.data.sessions`, and the
dataset-builder quality path in `src/warden_evidence/` (9 files), plus what `warden data
compile` may rely on. Gate policy is `../WORKFLOW.md`; data governance is
`../DATA-REQUIREMENT.md` and `../VENUE-POLICY.md`.

| Page | What it settles |
|---|---|
| [overview.md](overview.md) | The one acquisition → validate → store → update interface |
| [getting-started/installation.md](getting-started/installation.md) | Install, Python range, optional deps |
| [getting-started/quickstart.md](getting-started/quickstart.md) | Deterministic OHLCV with no network or credentials |
| [getting-started/provider-selection.md](getting-started/provider-selection.md) | Choosing a provider by asset class, auth, licence, cadence |
| [getting-started/migration.md](getting-started/migration.md) | Moving an existing data workflow across |
| [user-guide.md](user-guide.md) | Guide index |
| [user-guide/configuration.md](user-guide/configuration.md) | YAML config validated by Pydantic |
| [user-guide/storage.md](user-guide/storage.md) | Parquet, Hive-partitioned vs single-file |
| [user-guide/data-quality.md](user-guide/data-quality.md) | OHLCV validation and anomaly detection — the code warden's quality gate calls |
| [user-guide/sessions.md](user-guide/sessions.md) | Session dates when an exchange day ≠ a calendar day |
| [user-guide/incremental-updates.md](user-guide/incremental-updates.md) | Refreshing a dataset without replacing valid history |
| [user-guide/exporting.md](user-guide/exporting.md) | CSV / JSON / Parquet export |
| [user-guide/cli-reference.md](user-guide/cli-reference.md) | The `ml4t-data` CLI surface |
| [tutorials.md](tutorials.md), [tutorials/01_understanding_ohlcv.md](tutorials/01_understanding_ohlcv.md) | OHLCV semantics |
| [tutorials/02_rate_limiting.md](tutorials/02_rate_limiting.md) | Working inside provider quotas |
| [tutorials/03_incremental_updates.md](tutorials/03_incremental_updates.md) | Incremental refresh in practice |
| [tutorials/04_data_quality.md](tutorials/04_data_quality.md) | Quality validation worked end to end |
| [tutorials/05_multi_provider.md](tutorials/05_multi_provider.md) | Multi-provider resilience |
| [contributing.md](contributing.md), [contributing/architecture.md](contributing/architecture.md) | How providers, validation, storage and orchestration separate |
| [contributing/creating-a-provider.md](contributing/creating-a-provider.md) | Adding a synchronous OHLCV adapter |
| [contributing/testing.md](contributing/testing.md) | Offline deterministic lane vs credentialed live lane |
| [book-guide.md](book-guide.md) | Book chapter map |
| [api.md](api.md) | Full API reference — grep it |

## Provider pages

Asset-class references (read these before pinning a new source):
[market_data](providers/market_data.md) · [equities](providers/equities.md) ·
[etfs](providers/etfs.md) · [futures](providers/futures.md) · [options](providers/options.md) ·
[fx](providers/fx.md) · [crypto](providers/crypto.md) · [macro](providers/macro.md) ·
[fundamentals](providers/fundamentals.md) · [factors](providers/factors.md) ·
[fixed_income](providers/fixed_income.md) · [alternative_data](providers/alternative_data.md) ·
[prediction_markets](providers/prediction_markets.md)

Individual adapters: [alpaca](providers/alpaca.md) · [aqr](providers/aqr.md) ·
[binance](providers/binance.md) · [binance_public](providers/binance_public.md) ·
[coingecko](providers/coingecko.md) · [coinmetrics](providers/coinmetrics.md) ·
[cryptocompare](providers/cryptocompare.md) · [databento](providers/databento.md) ·
[eodhd](providers/eodhd.md) · [fama_french](providers/fama_french.md) ·
[finnhub](providers/finnhub.md) · [forecastex](providers/forecastex.md) · [fred](providers/fred.md) ·
[fxmacrodata](providers/fxmacrodata.md) · [kalshi](providers/kalshi.md) ·
[massive](providers/massive.md) · [nasdaq_itch](providers/nasdaq_itch.md) ·
[oanda](providers/oanda.md) · [okx](providers/okx.md) · [polymarket](providers/polymarket.md) ·
[polymarket_us](providers/polymarket_us.md) · [synthetic](providers/synthetic.md) ·
[tiingo](providers/tiingo.md) · [twelve_data](providers/twelve_data.md) ·
[wiki_prices](providers/wiki_prices.md) · [yahoo](providers/yahoo.md) ·
[providers index](providers.md)

Refresh: re-crawl `https://ml4trading.io/docs/data/sitemap.xml` when the installed
`ml4t-data` version changes.
