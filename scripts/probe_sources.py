"""One-off check: can GitHub's servers download each data source? Prints status and a preview."""
import urllib.request, sys, json
UA = "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0 Safari/537.36"
def fetch(url, n=300):
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept": "*/*"})
    with urllib.request.urlopen(req, timeout=60) as r:
        b = r.read(); return r.status, r.headers.get("Content-Type"), b
URLS = {
  "FR EO search": "https://www.federalregister.gov/api/v1/documents.json?conditions[term]=%22Adjustments+of+Certain+Rates+of+Pay%22&conditions[type][]=PRESDOCU&conditions[presidential_document_type]=executive_order&per_page=40&fields[]=title&fields[]=executive_order_number&fields[]=publication_date&fields[]=body_html_url&fields[]=pdf_url&fields[]=full_text_xml_url&order=oldest",
  "UNT DFAS 2004 pdf": "https://webarchive.library.unt.edu/web/20161018235339/http://www.dfas.mil/dam/jcr:8d4bf407-dd17-4492-b077-fe4885581529/MilPayTable2004.pdf",
  "Wayback DFAS EM 2026": "https://web.archive.org/web/2026id_/https://www.dfas.mil/MilitaryMembers/payentitlements/Pay-Tables/BasicPay/EM/",
  "BLS ECI": "https://api.bls.gov/publicAPI/v1/timeseries/data/CIU2020000000000I",
  "Treasury real yields 2026": "https://home.treasury.gov/resource-center/data-chart-center/interest-rates/daily-treasury-rates.csv/2026/all?type=daily_treasury_real_yield_curve&field_tdr_date_value=2026&page&_format=csv",
  "OPM GS 2015 html": "https://www.opm.gov/policy-data-oversight/pay-leave/salaries-wages/salary-tables/15Tables/html/GS.aspx",
  "OPM GS 2026 html": "https://www.opm.gov/policy-data-oversight/pay-leave/salaries-wages/salary-tables/26Tables/html/GS.aspx",
}
for name, url in URLS.items():
    try:
        s, ct, b = fetch(url)
        print(f"OK   {name}: HTTP {s} {ct} {len(b)} bytes")
        if name == "FR EO search":
            js = json.loads(b)
            print("     count", js.get("count"))
            for d in js.get("results", []):
                print("     ", d["publication_date"], d.get("executive_order_number"), d["title"][:60], d.get("full_text_xml_url"))
        else:
            print("     " + b[:300].decode("utf-8", "replace").replace("\n", " | ")[:300])
    except Exception as e:
        print(f"FAIL {name}: {e}")
    sys.stdout.flush()
