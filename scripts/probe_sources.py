"""One-off check: can GitHub's servers download each data source? Prints status and a preview."""
import urllib.request, sys
UA = "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0 Safari/537.36"
URLS = {
  "TSP csv": "https://www.tsp.gov/data/fund-price-history.csv?startdate=2003-01-01&enddate=2026-12-31&Lfunds=0&InvFunds=1&download=1",
  "TSP csv plain": "https://www.tsp.gov/data/fund-price-history.csv",
  "TSP json": "https://www.tsp.gov/data/fund-price-history.json",
  "FRED CPIAUCNS": "https://fred.stlouisfed.org/graph/fredgraph.csv?id=CPIAUCNS",
  "FRED ECIWAG": "https://fred.stlouisfed.org/graph/fredgraph.csv?id=ECIWAG",
  "FRED T5YIE": "https://fred.stlouisfed.org/graph/fredgraph.csv?id=T5YIE",
  "BLS CPI-U api": "https://api.bls.gov/publicAPI/v1/timeseries/data/CUUR0000SA0",
  "OPM GS 2004 html": "https://www.opm.gov/policy-data-oversight/pay-leave/salaries-wages/salary-tables/04Tables/html/GS.aspx",
  "OPM GS 2026 pdf": "https://www.opm.gov/policy-data-oversight/pay-leave/salaries-wages/salary-tables/pdf/2026/GS.pdf",
  "DFAS pay tables page": "https://www.dfas.mil/MilitaryMembers/payentitlements/Pay-Tables/",
}
for name, url in URLS.items():
    try:
        req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept": "*/*"})
        with urllib.request.urlopen(req, timeout=40) as r:
            body = r.read()
            print(f"OK   {name}: HTTP {r.status} {r.headers.get('Content-Type')} {len(body)} bytes")
            print("     " + body[:300].decode("utf-8", "replace").replace("\n", " | ")[:300])
    except Exception as e:
        print(f"FAIL {name}: {e}")
    sys.stdout.flush()
