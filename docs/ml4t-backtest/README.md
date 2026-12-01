# Vendored `ml4t-backtest` user guide

All 33 pages of `https://ml4trading.io/docs/backtest/` from that section's own
`docs/backtest/sitemap.xml`, copied 2026-12-01 with navigation stripped and code blocks kept
verbatim. Installed here: `ml4t-backtest` 0.2.2 (`uv.lock`).

This is the Engine Warden executes through. The seams that matter in this repo are
`src/warden/engine_sim.py` (run, costs, funding, execution), `src/warden/signal_strategy.py`
(`TopKSignalStrategy` / `EventSignalStrategy` built on `TargetWeightExecutor` and
`RebalanceConfig`), and `src/warden/protocols.py` (`configure_strategy`). Gate *policy* —
what counts as a pass — is `../WORKFLOW.md`, not this library.

| Page | What it settles |
|---|---|
| [overview.md](overview.md) | Package shape and the pieces a backtest is made of |
| [concepts/how-it-works.md](concepts/how-it-works.md) | Event loop, bar timing, why fills land where they do |
| [getting-started/installation.md](getting-started/installation.md) | Install and import surface |
| [getting-started/quickstart.md](getting-started/quickstart.md) | Smallest working run |
| [user-guide/strategies.md](user-guide/strategies.md) | `Strategy` contract, `on_data`, hooks |
| [user-guide/stateful-strategies.md](user-guide/stateful-strategies.md) | Carrying state across bars without look-ahead |
| [user-guide/data-feed.md](user-guide/data-feed.md) | `DataFeed`, panel shape, signal frames |
| [user-guide/execution-semantics.md](user-guide/execution-semantics.md) | Fill timing, NEXT_BAR, rejections (31 KB — read before trusting a fill) |
| [user-guide/orders.md](user-guide/orders.md) | Order types and lifecycle |
| [user-guide/rebalancing.md](user-guide/rebalancing.md) | `TargetWeightExecutor`, cadence, cancel-on-rebalance |
| [user-guide/accounts.md](user-guide/accounts.md) | Account policies, leverage, cash constraints |
| [user-guide/configuration.md](user-guide/configuration.md) | `BacktestConfig` and profiles |
| [user-guide/profiles.md](user-guide/profiles.md) | Preset profiles and their assumptions |
| [user-guide/market-impact.md](user-guide/market-impact.md) | Impact models beyond commission/slippage |
| [user-guide/risk-management.md](user-guide/risk-management.md) | Stops, limits, risk state |
| [user-guide/results.md](user-guide/results.md) | Result objects, trades, equity, artefacts (34 KB) |
| [user-guide/corporate-actions.md](user-guide/corporate-actions.md) | Splits, dividends, adjustments |
| [user-guide/dated-futures.md](user-guide/dated-futures.md) | Rolls and continuous contracts |
| [user-guide/futures-accounting.md](user-guide/futures-accounting.md) | Margin and futures P&L accounting |
| [user-guide/migrate-from-zipline.md](user-guide/migrate-from-zipline.md) | Zipline porting (92 KB) |
| [user-guide/offline-migration.md](user-guide/offline-migration.md) | Offline migration workflow |
| [user-guide.md](user-guide.md) | Guide index |
| [tutorials/orders-and-timing.md](tutorials/orders-and-timing.md) | Decision bar vs fill bar, worked |
| [tutorials/costs-and-funding.md](tutorials/costs-and-funding.md) | Cost and funding arithmetic |
| [tutorials/accounts-and-constraints.md](tutorials/accounts-and-constraints.md) | Cash-rejection cases |
| [tutorials/multiasset-rebalancing.md](tutorials/multiasset-rebalancing.md) | Multi-asset target weights |
| [tutorials/data.md](tutorials/data.md) | Example data shapes |
| [tutorials/risk-and-state.md](tutorials/risk-and-state.md) | Risk state through a run |
| [tutorials/results-and-analysis.md](tutorials/results-and-analysis.md) | Reading the output |
| [tutorials/profiles-and-parity.md](tutorials/profiles-and-parity.md) | Profile parity checks |
| [tutorials/diagnostic-handoff.md](tutorials/diagnostic-handoff.md) | Passing results to `ml4t-diagnostic` |
| [book-guide.md](book-guide.md) | Book chapter map |
| [api.md](api.md) | Full API reference (404 KB, 447 signatures) — grep it, never read it whole |

Refresh: re-crawl `https://ml4trading.io/docs/backtest/sitemap.xml` when the installed
`ml4t-backtest` version changes.
