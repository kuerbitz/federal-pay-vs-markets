# Federal Pay vs. Markets

Live tracker comparing **military basic pay** and **GS base pay** since 2004 against **inflation (CPI-U)**, **private-sector wage growth (ECI)**, and **TSP fund returns**, with a 2027 outlook based on the Treasury market's inflation forecast.

**Live site:** https://kuerbitz.github.io/federal-pay-vs-markets/

## How it stays current
| Workflow | When | What |
|---|---|---|
| `update-and-deploy.yml` | Every business day (evening ET) | Re-parses the saved pay tables, downloads TSP prices, BLS CPI and ECI, and Treasury yields, works out next year's raise, commits `data/`, publishes the page |
| `fetch-raw-pay-sources.yml` | Daily | Downloads the official OPM, DFAS and Executive Order pay-table originals into `data/raw/` (skips files already saved). New years are found automatically through the Federal Register API and OPM |

## Data sources (all official)
| Data | Source |
|---|---|
| Military basic pay | DFAS pay tables (archived copies of dfas.mil / militarypay.defense.gov originals); `data/raw/military/SOURCES.txt` lists the exact URL of every file |
| GS base pay | OPM salary tables; `data/raw/gs/SOURCES.txt` |
| CPI-U (CUUR0000SA0), ECI private wages & salaries (CIU2020000000000I) | Bureau of Labor Statistics API |
| TSP share prices (G, F, C, S, I) | tsp.gov share-price history CSV |
| 5-year breakeven inflation | U.S. Treasury par yield curve and real yield curve |

## Files
- `scripts/fetch_raw_pay_sources.py` – downloads pay-table originals
- `scripts/parse_pay_tables.py` – reads every pay table from the original PDFs into `data/gs_base.csv` and `data/mil_base.csv`, with built-in checks (complete grades, pay rising with service, no stray values)
- `scripts/update_data.py` – downloads market data and writes `data/data.json`
- `data/next_raise.json` – optional: the latest announced raise for next year, used only until the official table is published (otherwise the ECI formula in current law is used)
- `verification/check_workbook.xlsx` – Excel workbook that recomputes the page's headline numbers from the same inputs
- `index.html` – the page (Plotly charts; all calculations visible in the code)

All rates are continuously compounded (log) rates, per FINTECH 534 course conventions.
