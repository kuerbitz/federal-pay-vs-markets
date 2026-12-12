"""Download the official source documents for the pay tables and save them unchanged
in data/raw/, so every number on the site traces back to a saved original.

Military basic pay: DFAS pay-table PDFs/Word files (Defense Finance and Accounting
Service). DFAS blocks automated requests, so older files come from public web
archives of the dfas.mil originals (University of North Texas CyberCemetery for
2004-2016, Internet Archive for later years). The April 2025 table comes from the
U.S. Navy's copy (navy.com) of the DFAS table.

GS base pay: OPM (Office of Personnel Management) salary-table PDFs, from opm.gov
or archived copies of opm.gov.

Each target lists candidate URLs; the first that returns a real file wins.
"""
import json, os, sys, time, urllib.parse, urllib.request

UA = "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0 Safari/537.36"
RAW = os.path.join(os.path.dirname(__file__), "..", "data", "raw")
UNT = "https://webarchive.library.unt.edu/web/20161018235339id_/http://www.dfas.mil/dam/"
WB = "https://web.archive.org/web/{ts}id_/{url}"
DFAS_PT = "https://www.dfas.mil/Portals/98/Documents/militarymembers/militarymembers/pay-tables/"

MPAY = "cdxprefix:militarypay.defense.gov/Portals/3/Documents/ActiveDutyTables/"
MIL = {  # file name -> candidate URLs
    "MIL_2003.pdf": [UNT + "jcr:a65c9407-25d4-4935-9248-00596e1feee9/MilPayTable2003.pdf"],
    "MIL_2004.pdf": [UNT + "jcr:8d4bf407-dd17-4492-b077-fe4885581529/MilPayTable2004.pdf"],
    "MIL_2005.pdf": [UNT + "jcr:1d854c8e-3a34-4e9f-94bf-13d52fa0c53a/MilPayTable2005.pdf"],
    "MIL_2006.pdf": [UNT + "jcr:9ef69d0a-2c1b-4f88-813e-c98e09b71fe5/MilPayTable2006.pdf"],
    "MIL_2007.pdf": [UNT + "jcr:4d82158d-e7a6-4969-aa7f-0aea27177624/MilPayTable2007.pdf"],  # Jan + Apr 2007
    "MIL_2008.pdf": ["cdx:www.dfas.mil/dms/dfas/militarymembers/pdf/MilPayTable2008.pdf",
                     "cdx:www.dfas.mil/militarypay/2008MilitaryPayTables.pdf"],
    "MIL_2009.pdf": ["cdx:www.dfas.mil/dms/dfas/militarymembers/pdf/MilPayTable2009.pdf",
                     UNT + "jcr:5b0c431d-718c-4b27-b396-1ba198197c4d/MilPayTable2009.pdf"],
    "MIL_2010.pdf": [UNT + "jcr:cade00d2-3305-4e96-8b1e-c91b30e5647b/MilPayTable2010.pdf"],
    "MIL_2011.pdf": [UNT + "jcr:85e204fb-b643-4fa0-8592-8adbd8aea8c7/MilPayTable2011.pdf"],
    "MIL_2012.pdf": [UNT + "jcr:db53ae5b-5afe-41aa-8ebb-6878e6cb4aab/MilPayTable2012.pdf"],
    "MIL_2013.pdf": [UNT + "jcr:6bd80437-9b54-4909-8c89-e70cfd1deb44/MilPayTable2013_1.pdf"],
    "MIL_2014.pdf": [UNT + "jcr:f7c23091-f6a9-40ca-aee7-be4d59114788/MilPayTable2014.pdf"],
    "MIL_2015.pdf": [UNT + "jcr:b6ef41d4-f071-45f9-b863-70b202be05a6/2015MilitaryPayChart_2.pdf"],
    "MIL_2016.pdf": [UNT + "jcr:81e6bd2c-a106-461b-851d-c77c7066baa5/2016MilitaryPayChart.pdf"],
    "MIL_2017.pdf": ["cdxprefix:militarypay.defense.gov/Portals/3/Documents/ActiveDutyTables/2017",
                     "cdxprefix:www.dfas.mil/dam/jcr:|2017"],
    "MIL_2018.pdf": ["cdxprefix:militarypay.defense.gov/Portals/3/Documents/ActiveDutyTables/2018",
                     "cdxprefix:www.dfas.mil/dam/jcr:|2018"],
    "MIL_2019.pdf": ["cdxprefix:militarypay.defense.gov/Portals/3/Documents/ActiveDutyTables/2019",
                     "cdxprefix:www.dfas.mil/Portals/98/Documents/militarymembers/militarymembers/pay-tables/2019"],
    "MIL_2020.pdf": [WB.format(ts="20201204180055", url=DFAS_PT + "2020%20MilPay%20General.pdf")],
    "MIL_2021.pdf": [WB.format(ts="20210117074125", url=DFAS_PT + "2021%20MilPay%20General.pdf")],
    "MIL_2022.pdf": [WB.format(ts="20211230055359", url=DFAS_PT + "2022%20Military%20Pay%20Tables.pdf")],
    "MIL_2023.pdf": [WB.format(ts="20230103143335", url=DFAS_PT + "2023%20AC_RC%20Pay%20Table1.pdf")],
    "MIL_2024.docx": [WB.format(ts="20240619220849", url=DFAS_PT + "2024%20AC%20Pay%20Tables%20Final.docx")],
    "MIL_2025.docx": [WB.format(ts="20250309050451", url=DFAS_PT + "2025%20AC%20BP.docx?ver=sCEBdPdn1ZCRBxYkShiOQA%3d%3d")],
    "MIL_2025-04.pdf": ["https://navy.com/sites/default/files/2025-04/2025%20Active%20Duty%20Pay.pdf"],
    "MIL_2026.pdf": ["cdxprefix:www.dfas.mil/Portals/98/Documents/militarymembers/militarymembers/pay-tables/2026",
                     "cdxprefix:navy.com/sites/default/files/2026"],
}


def gs_candidates(y):
    yy = f"{y % 100:02d}"
    base = "https://www.opm.gov/policy-data-oversight/pay-leave/salaries-wages/salary-tables/"
    return [base + f"pdf/{y}/GS.pdf", base + f"{yy}Tables/pdf/GS.pdf",
            f"cdx:www.opm.gov/policy-data-oversight/pay-leave/salaries-wages/salary-tables/pdf/{y}/GS.pdf",
            f"cdx:www.opm.gov/oca/{yy}tables/pdf/gs.pdf", f"cdx:www.opm.gov/oca/{yy}tables/pdf/GS.pdf",
            f"cdxprefix:www.opm.gov/policy-data-oversight/pay-leave/salaries-wages/salary-tables/pdf/{y}/GS",
            f"cdxprefix:www.opm.gov/oca/{yy}tables/pdf/gs"]


def http(url, timeout=120):
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept": "*/*"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.read()


def real_file(body):
    return body[:4] == b"%PDF" or body[:2] == b"PK"   # PDF or .docx (zip)


def cdx_rows(url, prefix=False):
    q = {"url": url, "output": "json", "filter": "statuscode:200", "limit": "200"}
    if prefix:
        q["matchType"] = "prefix"
    rows = json.loads(http("https://web.archive.org/cdx/search/cdx?" + urllib.parse.urlencode(q), 180) or b"[]")
    return rows[1:]


def resolve(candidate):
    """Turn a candidate into concrete download URLs (archive lookups for cdx: forms)."""
    if candidate.startswith("cdx:"):
        rows = cdx_rows(candidate[4:])
        return [WB.format(ts=r[1], url=r[2]) for r in reversed(rows)]
    if candidate.startswith("cdxprefix:"):
        spec = candidate[len("cdxprefix:"):]
        prefix, _, must = spec.partition("|")
        rows = cdx_rows(prefix, prefix=True)
        rows = [r for r in rows if r[2].lower().endswith((".pdf", ".docx")) or ".pdf?" in r[2].lower()]
        if must:
            rows = [r for r in rows if must in r[2]]
        rows = [r for r in rows if "drill" not in r[2].lower() and "/rc" not in r[2].lower()
                and "%20rc" not in r[2].lower() and "reserve" not in r[2].lower()]
        print("    archive has:", [r[2].rsplit("/", 1)[-1] for r in rows][:12])
        return [WB.format(ts=r[1], url=r[2]) for r in reversed(rows)]
    return [candidate]


def fetch(name, candidates, folder):
    path = os.path.join(RAW, folder, name)
    if os.path.exists(path):
        print(f"have {folder}/{name}")
        return
    for cand in candidates:
        try:
            urls = resolve(cand)
        except Exception as e:
            print(f"    lookup failed {cand}: {e}")
            continue
        for url in urls[:6]:
            try:
                body = http(url)
            except Exception as e:
                print(f"    {e} {url[:140]}")
                time.sleep(2)
                continue
            if real_file(body):
                os.makedirs(os.path.dirname(path), exist_ok=True)
                open(path, "wb").write(body)
                with open(os.path.join(RAW, folder, "SOURCES.txt"), "a") as f:
                    f.write(f"{name}\t{url}\n")
                print(f"saved {folder}/{name} ({len(body)} bytes) from {url[:160]}")
                return
            print(f"    not a file: {url[:140]}")
    print(f"MISSING {folder}/{name}")


# The President's annual pay Executive Order carries both schedules (Schedule 1 = GS,
# uniformed-services schedule = military basic pay). Text copies: the White House PDF and the
# Federal Register public-inspection PDF (the printed Federal Register uses images).
PI = "https://public-inspection.federalregister.gov/{}.pdf"
EO_DOCS = {2003: "03-464", 2009: "E8-30700", 2011: "2010-32960", 2013: "2013-08626", 2020: "2019-28286",
           2021: "2021-00040", 2023: "2022-28474", 2026: "2025-23844"}
EO_EXTRA = {2026: ["https://www.whitehouse.gov/wp-content/uploads/2025/12/2025PayTables.eo_.TABLES.pdf"]}

# second source for every year: OSD Military Compensation site (militarypay.defense.gov), archived
for _name in list(MIL):
    _y = _name[4:8]
    if "-" not in _name:
        MIL[_name].append(MPAY + _y)


for _y, _doc in EO_DOCS.items():
    _eo = EO_EXTRA.get(_y, []) + [PI.format(_doc)]
    _k = f"MIL_{_y}.pdf"
    MIL[_k] = MIL.get(_k, []) + _eo


def eo_discover(year):
    """Find the pay Executive Order that sets rates for `year` (usually signed in December of the
    year before) through the Federal Register API; return its text PDF (public-inspection copy)."""
    q = urllib.parse.urlencode({
        "conditions[term]": '"Adjustments of Certain Rates of Pay"',
        "conditions[type][]": "PRESDOCU",
        "conditions[presidential_document_type]": "executive_order",
        "conditions[publication_date][gte]": f"{year - 1}-11-01",
        "conditions[publication_date][lte]": f"{year}-06-30",
        "fields[]": ["publication_date", "public_inspection_pdf_url", "title"],
        "order": "newest", "per_page": "10"}, doseq=True)
    try:
        docs = json.loads(http("https://www.federalregister.gov/api/v1/documents.json?" + q))["results"]
    except Exception as e:
        print(f"    Federal Register lookup failed for {year}: {e}")
        return []
    urls = [d["public_inspection_pdf_url"] for d in docs if d.get("public_inspection_pdf_url")]
    print(f"    Federal Register: {len(urls)} pay order(s) for {year}")
    return urls


def gs_candidates_all(y):
    extra = EO_EXTRA.get(y, []) + [PI.format(EO_DOCS[y])] if y in EO_DOCS else []
    if y > max(EO_DOCS):
        extra = eo_discover(y)
    return gs_candidates(y) + extra


if __name__ == "__main__":
    # future years: find the new pay Executive Order automatically (no code change needed)
    for _y in range(max(EO_DOCS) + 1, time.gmtime().tm_year + 2):
        if not os.path.exists(os.path.join(RAW, "military", f"MIL_{_y}.pdf")):
            MIL[f"MIL_{_y}.pdf"] = eo_discover(_y)
    for name, cands in MIL.items():
        eo = [c for c in cands if "federalregister" in c or "whitehouse" in c]
        fetch(name, eo + [c for c in cands if c not in eo], "military")
    for y in range(2003, time.gmtime().tm_year + 2):   # through next year: tables appear in December
        fetch(f"GS_{y}.pdf", gs_candidates_all(y), "gs")
    sys.stdout.flush()
