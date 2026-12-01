<!-- vendored from https://ml4trading.io/docs/data/providers/fixed_income/ on 2026-12-01; upstream page text, navigation stripped -->
# ml4t-data — providers/fixed_income

source: https://ml4trading.io/docs/data/providers/fixed_income/

Fixed-Income Data Sources
Fixed-income research combines security reference data, evaluated or traded prices, yields,
cash flows, ratings, and transactions. A yield curve or evaluated price is a model output, while a
TRACE record is an executed trade. Keep those sources distinct.

Verified September 2026
Entries were checked against the linked official product documentation. Coverage and access
depend on the vendor contract and can change.

Source and product
Coverage or history
Acquisition
Access
Material research caveat
ml4t-data provider

FRED and ALFRED
Treasury yields, credit spreads, policy rates, indexes, and other fixed-income series from contributing agencies
REST API
Free API key
Many series are aggregates or model outputs; use ALFRED vintages when release-time correctness matters
FREDProvider

US Treasury Fiscal Data
Marketable debt, interest expense, auction, ownership, and related fiscal datasets
REST API and downloadable files
Free
Fiscal series and security records are not secondary-market quotes
No

New York Fed Markets Data
SOFR, EFFR, OBFR, repo rates, operations, and related money-market data
Markets Data APIs and downloads
Free
Reference rates are published aggregates with documented revision rules, not executable quotes
No

FINRA Fixed Income and TRACE
Corporate, agency, securitized, and 144A security and trade data
Website, daily files, feeds, and enhanced historical products
Public summaries or licensed subscription
TRACE disseminates executed trades, not quotes; caps, delays, and corrections affect interpretation
No

CRSP US Treasury Database
Bills, notes, bonds, and fixed-term indexes for academic research
Institutional files
Academic or institutional license
CRSP conventions and month-end index calculations differ from live execution data
No

ICE Fixed Income Data
Evaluated pricing, reference data, indexes, analytics, and market data across global debt markets
Feeds, APIs, and managed files
Institutional license
Evaluated prices are estimates and methodology, contributor coverage, and redistribution rights are product-specific
No

For exchange-traded interest-rate and bond futures, use the futures data reference.
For policy rates and economic releases, use the macroeconomic data reference.
Selection Notes

Use security-level reference data with dated identifiers, coupons, call schedules, and cash
  flows. CUSIPs can change and a current description is not a historical master.
Avoid treating a stale last trade as a current market price. Corporate bonds can trade
  infrequently, and evaluated prices add a pricing model.
Preserve publication and revision timestamps for curves and macro-derived spreads.
