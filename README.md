# Federal Pay vs. Markets

How military and federal civilian (GS) base pay have grown since 2003, compared with prices (CPI-U), private-sector wages (ECI), and the TSP funds both groups invest in, plus a look at whether next year's raise is likely to beat inflation. Updated every business day from official data.

**Live site:** https://kuerbitz.github.io/federal-pay-vs-markets/

**Who this is for:** A service member considering transitioning to a GS job, anyone who wants to know how federal pay tables have treated people over time, or a federal employee checking how their raises have kept up.

*Note: Only military basic pay and the GS base pay schedule are compared. Military housing and food allowances (BAH, BAS), GS locality pay, special and incentive pays, bonuses, and retirement or health benefits are not included.*

## What the page shows
- **Pickers:** a military pay grade and years of service, a GS grade and step, a start year (2003 or later), and a Real / Nominal toggle. Every number, chart, and table updates.
- **Headline numbers:** growth per year (GMRR) of each selected pay cell after inflation, inflation itself, and the TSP C Fund after inflation.
- **Two growth charts:** selected pay vs. prices (CPI) and private-sector wages (ECI), and selected pay vs. selected TSP funds.
- **Key takeaways:** written from the live numbers, so they stay correct as the data and selections change.
- **Year-to-year table:** each year's raises, inflation, wage growth, and C/F/G Fund returns, with GMRR and AMRR side by side.
- **TSP funds risk and return:** growth, real growth, volatility, Sharpe ratio (G Fund as the risk-free rate), and worst drop for the G, F, C, S, and I Funds, from daily share prices.
- **Next year's raise vs. expected inflation:** the market's inflation forecast (5-year Treasury breakeven), the expected real raise, and the chance each raise beats inflation, computed with the N(d₂) term of Black-Scholes.
- **Reading guide and key terms** in drop-down menus, and a full Method, Assumptions, and Sources section.

## How it stays current
| Workflow | When | What |
|---|---|---|
| `update-and-deploy.yml` | Every business day (evening ET) | Re-parses the saved pay tables; downloads TSP prices, BLS CPI and ECI, and Treasury yields; works out next year's raise; commits `data/`; publishes the page (with one automatic retry) |
| `fetch-raw-pay-sources.yml` | Daily | Downloads the official OPM, DFAS, and Executive Order pay-table originals into `data/raw/` (skips files already saved). New years are found automatically through the Federal Register API and OPM |

**Next year's raise** comes from the best source available: (1) the official pay table once published; (2) until then, the latest announced rate in `data/next_raise.json`; (3) otherwise, the formula in current law (12-month growth of the ECI to September two years earlier, which matches every enacted military raise from 2021 to 2026; GS base default is 0.5 point lower). Each year the projection rolls forward with no code changes.

## Data sources (all official)
| Data | Source |
|---|---|
| Military basic pay, 2003–present | DFAS pay tables (archived copies of dfas.mil / militarypay.defense.gov originals) and the annual pay Executive Order schedules; `data/raw/military/SOURCES.txt` lists the exact URL of every file |
| GS base pay, 2003–present | OPM salary tables and the annual pay Executive Order (Schedule 1); `data/raw/gs/SOURCES.txt` |
| CPI-U (series CUUR0000SA0), ECI private wages and salaries (series CIU2020000000000I) | Bureau of Labor Statistics API |
| TSP share prices (G, F, C, S, I) | tsp.gov share-price history |
| 5-year breakeven inflation | U.S. Treasury daily par yield curve and real (TIPS) yield curve |

## Accuracy checks
- Every pay figure is read from the saved original documents, never typed by hand.
- The build refuses to publish if any year is missing, if a pay cell ever decreases, or if a year's raise does not move every cell of the table by the same percentage. Every year matches the enacted raise.
- `verification/check_workbook.xlsx` recomputes the page's headline numbers in Excel from the same inputs (default view: O-3 with over 6 years, GS-13 step 1, start 2003).

## Files
- `index.html` – the page (Plotly charts; all calculations visible in the code)
- `scripts/fetch_raw_pay_sources.py` – downloads the pay-table originals
- `scripts/parse_pay_tables.py` – reads every pay table from the originals into `data/gs_base.csv` and `data/mil_base.csv`, with the checks above
- `scripts/update_data.py` – downloads market data, works out next year's raise, and writes `data/data.json`
- `data/next_raise.json` – optional: the latest announced raise for next year, used only until the official table is published
- `verification/check_workbook.xlsx` – Excel check of the headline numbers

All rates are continuously compounded (log) rates, per course conventions.

## About the author
Jack Kuerbitz is a student in the Duke Master of Engineering Management program, graduating December 2026.
Professionally, he serves in the United States Navy as a Surface Warfare Officer.
[LinkedIn](https://www.linkedin.com/in/jack-kuerbitz-89290710a/)

*The content on this page is for educational purposes only and does not represent the views of the U.S. Navy or the Department of Defense.*

Built for Duke EGRMGMT 534 (Quantitative Financial Analysis for Technology-Driven Investment Decisions), Fall 2026.
