# Federal Pay vs. Markets

Live tracker comparing **military basic pay** and **GS base pay** since 2004 against **inflation (CPI-U)**, **private-sector wage growth (ECI)**, and **TSP fund returns**, with a 2027 outlook based on the Treasury market's inflation forecast.

**Live site:** https://kuerbitz.github.io/federal-pay-vs-markets/

## How it stays current
| Workflow | When | What |
|---|---|---|
| `update-and-deploy.yml` | Weekdays ~6:23 pm ET | Re-parses the saved pay tables, downloads TSP prices, BLS CPI and ECI, and Treasury yields, commits `data/`, publishes the page |
| `fetch-raw-pay-sources.yml` | On change of the fetch script | Downloads the official OPM and DFAS pay-table originals into `data/raw/` (skips files already saved) |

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
- `index.html` – the page (Plotly charts; all calculations visible in the code)

All rates are continuously compounded (log) rates, per FINTECH 534 course conventions.
