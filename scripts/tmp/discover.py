import urllib.request, json, re, sys
UA = "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 Chrome/124.0 Safari/537.36"
def get(u):
    with urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": UA}), timeout=120) as r: return r.read()
def cdx(pattern, extra=""):
    u = f"https://web.archive.org/cdx/search/cdx?url={pattern}&output=json&filter=statuscode:200&collapse=urlkey&limit=400{extra}"
    try:
        rows = json.loads(get(u) or b"[]")
        print(f"== CDX {pattern}: {max(len(rows)-1,0)} rows")
        for r in rows[1:]: print("  ", r[1], r[2], r[3])
    except Exception as e: print(f"== CDX {pattern}: FAIL {e}")
    sys.stdout.flush()
cdx("dfas.mil/Portals/98/Documents/militarymembers/militarymembers/pay-tables/*")
cdx("www.dfas.mil/dam/jcr*", "&filter=original:.*MilPayTable.*")
cdx("opm.gov/oca/*tables/pdf/gs.pdf")
cdx("www.opm.gov/policy-data-oversight/pay-leave/salaries-wages/salary-tables/pdf/20*/GS.pdf")
cdx("www.opm.gov/policy-data-oversight/pay-leave/salaries-wages/salary-tables/pdf/201*")
try:
    s = get("https://webarchive.library.unt.edu/web/20161018235339id_/http://www.dfas.mil/militarymembers/payentitlements/Pay-Tables/PayTableArchives.html").decode("utf-8","replace")
    print("== UNT archive page links:"); [print("  ", m) for m in sorted(set(re.findall(r'href="([^"]*MilPayTable[^"]*)"', s)))]
except Exception as e: print("UNT page FAIL", e)
try:
    s = get("https://webarchive.library.unt.edu/web/20130214195421id_/http://www.dfas.mil/militarymembers/payentitlements/militarypaytables.html").decode("utf-8","replace")
    print("== UNT 2013 page links:"); [print("  ", m) for m in sorted(set(re.findall(r'href="([^"]*\.pdf)"', s)))]
except Exception as e: print("UNT 2013 FAIL", e)
