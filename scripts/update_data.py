"""Daily refresh: download market and price data from official sources and combine it
with the parsed pay tables into data/data.json, which the web page reads.

Sources (all official, all free, no API keys):
  TSP share prices  - tsp.gov share-price history CSV (G, F, C, S, I funds).
                      TSP funds reinvest all income in the share price, so the price
                      series is already a total return; nothing to adjust.
  CPI-U             - U.S. Bureau of Labor Statistics API, series CUUR0000SA0
                      (all items, U.S. city average, not seasonally adjusted).
  ECI               - BLS API, series CIU2020000000000I (Employment Cost Index,
                      wages and salaries, private industry, index). By law this
                      index sets the default size of both the military and the GS raise.
  Treasury yields   - U.S. Treasury daily par yield curve (nominal) and real yield
                      curve (TIPS) CSVs. 5-year breakeven inflation = nominal - real.
  Pay tables        - data/gs_base.csv and data/mil_base.csv (built by
                      parse_pay_tables.py from the saved OPM and DFAS originals).

Course conventions applied here: every return and rate is a continuously compounded
(log) rate; Treasury yields (semiannual bond-equivalent) are converted to continuous
compounding with r_cc = 2 * ln(1 + y/2).
"""
import csv, datetime as dt, io, json, math, os, sys, time, urllib.request

ROOT = os.path.join(os.path.dirname(__file__), "..")
UA = "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0 Safari/537.36"
BASE_DATE = "2003-12-31"   # every cumulative series starts here (= 0)
FUNDS = ["G Fund", "F Fund", "C Fund", "S Fund", "I Fund"]
WARN = []


def get(url, tries=4, timeout=90):
    for i in range(tries):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept": "*/*"})
            with urllib.request.urlopen(req, timeout=timeout) as r:
                return r.read()
        except Exception as e:
            print(f"  retry {i + 1}: {url[:120]} ({e})")
            time.sleep(5 * (i + 1))
    raise RuntimeError(f"download failed: {url}")


# ------------------------------------------------------------------ TSP
def tsp():
    body = get("https://www.tsp.gov/data/fund-price-history.csv").decode("utf-8-sig")
    rows = list(csv.DictReader(io.StringIO(body)))
    out = {f: [] for f in FUNDS}
    for r in sorted(rows, key=lambda r: r["Date"]):
        for f in FUNDS:
            v = (r.get(f) or "").strip()
            if v:
                out[f].append([r["Date"], round(float(v), 4)])
    for f in FUNDS:
        if len(out[f]) < 1000 or out[f][-1][0] < (dt.date.today() - dt.timedelta(days=10)).isoformat():
            raise ValueError(f"TSP {f}: too few or stale rows")
    print(f"TSP: {out['C Fund'][0][0]} to {out['C Fund'][-1][0]}, {len(out['C Fund'])} days")
    return out


# ------------------------------------------------------------------ BLS
def bls(series, first_year):
    """BLS public API v1 (no key) returns at most 10 years per request."""
    pts = {}
    this_year = dt.date.today().year
    for start in range(first_year, this_year + 1, 10):
        end = min(start + 9, this_year)
        # the year range is honored only in a POST request (a plain GET returns the last 3 years)
        body = json.dumps({"seriesid": [series], "startyear": str(start), "endyear": str(end)}).encode()
        req = urllib.request.Request("https://api.bls.gov/publicAPI/v1/timeseries/data/", data=body,
                                     headers={"Content-Type": "application/json", "User-Agent": UA})
        for attempt in range(4):
            try:
                with urllib.request.urlopen(req, timeout=90) as r:
                    js = json.loads(r.read())
                break
            except Exception as e:
                print(f"  BLS retry {attempt + 1}: {e}")
                time.sleep(5 * (attempt + 1))
        else:
            raise RuntimeError(f"BLS {series} {start}-{end} failed")
        if js.get("status") != "REQUEST_SUCCEEDED":
            raise ValueError(f"BLS {series}: {js.get('message')}")
        for d in js["Results"]["series"][0]["data"]:
            p = d["period"]
            if p.startswith("M") and p != "M13":
                key = f"{d['year']}-{p[1:]}"
            elif p.startswith("Q"):
                key = f"{d['year']}-Q{p[2]}"
            else:
                continue
            if d["value"] not in ("-", ""):
                pts[key] = float(d["value"])
        time.sleep(1)
    out = sorted(pts.items())
    print(f"BLS {series}: {out[0][0]} to {out[-1][0]}, {len(out)} obs")
    if int(out[0][0][:4]) > first_year:
        raise ValueError(f"BLS {series}: history starts {out[0][0]}, need {first_year}")
    return [[k, v] for k, v in out]


# ------------------------------------------------------------------ Treasury
def treasury(kind, year):
    url = ("https://home.treasury.gov/resource-center/data-chart-center/interest-rates/daily-treasury-rates.csv/"
           f"{year}/all?type={kind}&field_tdr_date_value={year}&page&_format=csv")
    rows = list(csv.DictReader(io.StringIO(get(url).decode("utf-8-sig"))))
    out = {}
    for r in rows:
        m, d, y = r["Date"].split("/")
        out[f"{y}-{m}-{d}"] = r
    return out


def cc(y_pct):
    """Semiannual bond-equivalent yield (%) -> continuously compounded rate (%/yr)."""
    return 100 * 2 * math.log(1 + y_pct / 200)


def breakeven():
    this_year = dt.date.today().year
    pts = []
    for year in (this_year - 1, this_year):
        nom = treasury("daily_treasury_yield_curve", year)
        real = treasury("daily_treasury_real_yield_curve", year)
        for d in sorted(set(nom) & set(real)):
            try:
                n, r = float(nom[d]["5 Yr"]), float(real[d]["5 YR"])
            except (KeyError, ValueError):
                continue
            pts.append([d, round(cc(n), 4), round(cc(r), 4), round(cc(n) - cc(r), 4)])
    if not pts:
        raise ValueError("no Treasury breakeven data")
    print(f"Treasury 5y breakeven: {pts[-1]}")
    return pts


# ------------------------------------------------------------------ pay tables
def pay_tables():
    gs = {}
    with open(os.path.join(ROOT, "data", "gs_base.csv")) as f:
        for r in csv.DictReader(f):
            gs.setdefault(f"GS-{r['grade']}", {}).setdefault(f"Step {r['step']}", []).append(
                [f"{r['year']}-01-01", int(r["annual_usd"])])
    mil = {}
    path = os.path.join(ROOT, "data", "mil_base.csv")
    if os.path.exists(path):
        with open(path) as f:
            for r in csv.DictReader(f):
                mil.setdefault(r["grade"], {}).setdefault(r["yos"], []).append(
                    [r["effective_date"], float(r["monthly_usd"])])
    return gs, mil


def next_raise(gs, mil, eci):
    """Next year's raise for each pay system, from the best source available:
       1. the official pay table for that year (if it exists, nothing to project),
       2. data/next_raise.json if it names that year (latest official signal),
       3. otherwise the formula in current law: the 12-month change in the ECI
          (private wages and salaries) to September two years before the raise
          (37 U.S.C. 1009 for the military; 5 U.S.C. 5303 sets GS base at that minus 0.5 point).
    """
    eci_q = dict(eci)
    def eci_formula(year):
        a, b = eci_q.get(f"{year - 3}-Q3"), eci_q.get(f"{year - 2}-Q3")
        return None if a is None or b is None else round(100 * (b / a - 1), 1)
    override = {}
    path = os.path.join(ROOT, "data", "next_raise.json")
    if os.path.exists(path):
        override = json.load(open(path))
    out = {}
    last_gs = max(int(d[:4]) for cells in gs.values() for pts in cells.values() for d, _ in pts)
    last_mil = max(int(d[:4]) for cells in mil.values() for pts in cells.values() for d, _ in pts)
    for key, last in (("gs", last_gs), ("military", last_mil)):
        year = last + 1
        f = eci_formula(year)
        if override.get("year") == year and key in override:
            o = override[key]
            out[key] = {"year": year, "status": o["status"], "source": o["source"], "basis": "announced",
                        "rules": o.get("rules") or [{"grades": "all GS grades and steps", "match": ".*", "pct": o["pct"]}]}
        else:
            pct = f if key == "military" else (None if f is None else round(f - 0.5, 1))
            out[key] = {"year": year, "basis": "formula",
                        "status": "default under current law (ECI formula); replaced by the official table when published",
                        "source": f"BLS ECI, private wages and salaries, 12 months to Sep {year - 2}: {f}%",
                        "rules": [{"grades": "all grades", "match": ".*", "pct": pct}]}
        out[key]["eci_formula_pct"] = f
    print("next raise:", {k: (v["year"], v["basis"], [r["pct"] for r in v["rules"]]) for k, v in out.items()})
    return out


def main():
    old = {}
    path = os.path.join(ROOT, "data", "data.json")
    if os.path.exists(path):
        old = json.load(open(path))
    out = {"updated_utc": dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%d %H:%M UTC"), "base_date": BASE_DATE}
    for key, fn in [("tsp", tsp),
                    ("cpi", lambda: bls("CUUR0000SA0", 2003)),
                    ("eci", lambda: bls("CIU2020000000000I", 2003)),
                    ("breakeven", breakeven)]:
        try:
            out[key] = fn()
        except Exception as e:
            WARN.append(f"{key}: {e}; kept previous data")
            print("WARNING", WARN[-1])
            if key in old:
                out[key] = old[key]
            else:
                raise
    out["gs"], out["mil"] = pay_tables()
    out["next_raise"] = next_raise(out["gs"], out["mil"], out["eci"])
    out["warnings"] = WARN
    with open(path, "w") as f:
        json.dump(out, f, separators=(",", ":"))
    print(f"wrote data.json ({os.path.getsize(path) // 1024} KB)")


if __name__ == "__main__":
    main()
