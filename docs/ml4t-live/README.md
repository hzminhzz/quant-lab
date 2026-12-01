# Vendored `ml4t-live` user guide

All 16 pages of `https://ml4trading.io/docs/live/`, copied 2026-12-01 with navigation
stripped and code blocks kept verbatim. Coverage was cross-checked two ways: the section's
`docs/live/sitemap.xml` lists 16 URLs and the rendered docs nav contains exactly the same 16
paths — no hidden or sub-page links were missed.

`ml4t.live` is deliberately **absent** from this repo: `src/warden_ops/integrity.py` bans the
module repo-wide (`_BANNED_REPO_MODULES`, AST-checked) and
`tests/test_bootstrap.py::test_ml4t_live_is_not_a_project_dependency` asserts it appears in
neither `pyproject.toml` nor `uv.lock` — "the live runtime stays out of the exploratory
environment and its lockfile". Live execution, broker sessions and operator duties belong to
`prop-production` / `copytrade-pm`. These pages are the boundary contract this harness feeds:
read them when deciding what a qualified candidate must carry across, never as something to
import here.

| Page | What it settles |
|---|---|
| [overview.md](overview.md) | What the live package owns: sessions, feeds, risk, recovery |
| [getting-started/installation.md](getting-started/installation.md) | Install and extras |
| [getting-started/quickstart.md](getting-started/quickstart.md) | Smallest live session |
| [qualification.md](qualification.md) | Candidate qualification — the gate before anything can trade |
| [claim-evidence.md](claim-evidence.md) | What evidence a live claim must carry |
| [user-guide/backtest-to-live.md](user-guide/backtest-to-live.md) | Carrying a backtested strategy across the boundary |
| [user-guide/feeds.md](user-guide/feeds.md) | Live data feeds and reconnection semantics |
| [user-guide/brokers.md](user-guide/brokers.md) | Broker adapters and session handling |
| [user-guide/risk.md](user-guide/risk.md) | Risk controls that act inside a live session |
| [user-guide/operator-guide.md](user-guide/operator-guide.md) | Day-2 operation: start, stop, watch, intervene |
| [user-guide/cli.md](user-guide/cli.md) | The live CLI surface |
| [user-guide/migration.md](user-guide/migration.md) | Lifecycle migration |
| [user-guide/examples.md](user-guide/examples.md) | Worked examples |
| [release-recovery.md](release-recovery.md) | Recovery after a failed release |
| [book-guide.md](book-guide.md) | Book chapter map |
| [api.md](api.md) | Full API reference (258 KB, 580 signatures) — grep it |

Refresh: re-crawl `https://ml4trading.io/docs/live/sitemap.xml` when the installed
`ml4t-live` version changes.
