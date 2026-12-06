"""Download the official source documents for the pay tables and save them unchanged
in data/raw/, so every number on the site can be traced back to a saved original.

  * Federal Register: each year's Executive Order "Adjustments of Certain Rates of Pay",
    listed by the Federal Register API and downloaded from GovInfo (the Government
    Publishing Office's official copy, HTML). Schedule 1 = General Schedule; the uniformed-services schedule =
    military basic pay. One order per calendar year, 2004-present.
  * OPM: General Schedule base table (PDF) for each year, used to cross-check Schedule 1.
  * DFAS (archived copies): the two mid-year military tables not in any executive order,
    effective April 1, 2007 and April 1, 2025.
"""
import json, os, sys, time, urllib.request

UA = "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0 Safari/537.36"
RAW = os.path.join(os.path.dirname(__file__), "..", "data", "raw")
FIRST_YEAR = 2004


def looks_blocked(body):
    head = body[:3000].lower()
    return b"request access" in head or b"captcha" in head


def get(url, tries=3):
    for i in range(tries):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept": "*/*"})
            with urllib.request.urlopen(req, timeout=90) as r:
                body = r.read()
            if looks_blocked(body):
                raise RuntimeError("block page returned")
            return body
        except Exception as e:
            print(f"  retry {i + 1} {url}: {e}")
            time.sleep(5 * (i + 1))
    raise RuntimeError(f"failed: {url}")


def save(path, body):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "wb") as f:
        f.write(body)
    print(f"saved {os.path.relpath(path, RAW)} ({len(body)} bytes)")


def executive_orders():
    url = ("https://www.federalregister.gov/api/v1/documents.json?conditions[term]=%22Adjustments+of+Certain+Rates+of+Pay%22"
           "&conditions[type][]=PRESDOCU&conditions[presidential_document_type]=executive_order&per_page=100"
           "&fields[]=title&fields[]=executive_order_number&fields[]=publication_date&fields[]=signing_date"
           "&fields[]=full_text_xml_url&fields[]=html_url&order=oldest")
    docs = json.loads(get(url))["results"]
    index = []
    for d in docs:
        if not d.get("full_text_xml_url") or d["publication_date"] < f"{FIRST_YEAR - 1}-12-01":
            continue
        # e.g. .../full_text/xml/2025/12/23/2025-23844.xml -> FR-2025-12-23 / 2025-23844
        frdoc = d["full_text_xml_url"].rsplit("/", 1)[1][:-4]
        pub = d["publication_date"]
        name = f"EO{d['executive_order_number']}_{pub}.htm"
        url = f"https://www.govinfo.gov/content/pkg/FR-{pub}/html/{frdoc}.htm"
        try:
            save(os.path.join(RAW, "eo", name), get(url))
        except RuntimeError as e:
            print(e)
            continue
        index.append({k: d.get(k) for k in ("executive_order_number", "signing_date", "publication_date", "title", "html_url")} | {"file": name})
    save(os.path.join(RAW, "eo", "index.json"), json.dumps(index, indent=1).encode())


def opm_gs():
    for y in range(FIRST_YEAR, time.gmtime().tm_year + 1):
        url = f"https://www.opm.gov/policy-data-oversight/pay-leave/salaries-wages/salary-tables/pdf/{y}/GS.pdf"
        try:
            body = get(url)
            if not body.startswith(b"%PDF"):
                raise RuntimeError(f"not a PDF: {url}")
            save(os.path.join(RAW, "opm", f"GS_{y}.pdf"), body)
        except RuntimeError as e:
            print(e)


def dfas_midyear():
    files = {
        "MilPayTable2007.pdf": "https://webarchive.library.unt.edu/web/20161018235339id_/http://www.dfas.mil/dam/jcr:4d82158d-e7a6-4969-aa7f-0aea27177624/MilPayTable2007.pdf",
        "DFAS_EM_April2025.html": "https://web.archive.org/web/20250801000000id_/https://www.dfas.mil/MilitaryMembers/payentitlements/Pay-Tables/Basic-Pay/EM/",
        "Navy_2025_ActiveDutyPay_April2025.pdf": "https://navy.com/sites/default/files/2025-04/2025%20Active%20Duty%20Pay.pdf",
    }
    for name, url in files.items():
        try:
            save(os.path.join(RAW, "dfas", name), get(url))
        except RuntimeError as e:
            print(e)


if __name__ == "__main__":
    executive_orders()
    opm_gs()
    dfas_midyear()
