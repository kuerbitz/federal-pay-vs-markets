"""Parse the saved OPM and DFAS originals in data/raw/ into two tidy CSV files:

  data/gs_base.csv   year, grade (1-15), step (1-10), annual_usd
  data/mil_base.csv  effective_date, grade (E-1..O-10, W-1..W-5, O-1E..O-3E), yos_col, monthly_usd

Every number is read from the text layer of the original PDF/Word file, never typed.
Built-in checks stop the build if a table is incomplete or out of order.
Needs: pdftotext (poppler-utils); python-docx for the Word files.
"""
import csv, glob, math, os, re, subprocess, sys

ROOT = os.path.join(os.path.dirname(__file__), "..")
FIRST_YEAR = 2003          # Dec 31, 2003 is the base date of every comparison
RAW = os.path.join(ROOT, "data", "raw")
NUM = r"\$?\s*([\d,]+(?:\.\d{2})?)"


def text_of(path):
    if path.endswith(".pdf"):
        return subprocess.run(["pdftotext", "-layout", path, "-"], capture_output=True, text=True, check=True).stdout
    if path.endswith(".docx"):
        import docx  # python-docx
        d = docx.Document(path)
        lines = []
        for t in d.tables:
            for row in t.rows:
                lines.append("   ".join(c.text.strip() for c in row.cells))
        for p in d.paragraphs:
            lines.append(p.text)
        return "\n".join(lines)
    raise ValueError(path)


def num(s):
    return float(s.replace(",", "").replace("$", "").strip())


# ---------------------------------------------------------------- GS (OPM)
def parse_gs(path, year):
    rows = {}
    for line in text_of(path).splitlines():
        m = re.match(r"^\s*(?:GS-)?(\d{1,2})\s+((?:\$?\s*[\d,]{5,7}\s+){9}\$?\s*[\d,]{5,7})", line)
        if m and 1 <= int(m.group(1)) <= 15:
            vals = [num(v) for v in re.findall(r"[\d,]{5,7}", m.group(2))]
            if len(vals) == 10:
                rows[int(m.group(1))] = vals
    if sorted(rows) != list(range(1, 16)):
        raise ValueError(f"GS {year}: found grades {sorted(rows)}")
    for g, v in rows.items():
        if any(b < a for a, b in zip(v, v[1:])):
            raise ValueError(f"GS {year} grade {g}: steps not increasing {v}")
    for g in range(2, 16):
        if rows[g][0] <= rows[g - 1][0]:
            raise ValueError(f"GS {year}: grade {g} step 1 not above grade {g-1}")
    return rows


def build_gs():
    out = []
    for path in sorted(glob.glob(os.path.join(RAW, "gs", "GS_*.pdf"))):
        year = int(re.search(r"GS_(\d{4})", path).group(1))
        for g, vals in parse_gs(path, year).items():
            for s, v in enumerate(vals, 1):
                out.append([year, g, s, int(v)])
    with open(os.path.join(ROOT, "data", "gs_base.csv"), "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["year", "grade", "step", "annual_usd"])
        w.writerows(out)
    years = sorted({r[0] for r in out})
    print(f"GS: {len(years)} years {years[0]}-{years[-1]}, {len(out)} cells")
    gaps = [y for y in range(FIRST_YEAR, years[-1] + 1) if y not in years]
    if gaps:
        raise SystemExit(f"GS tables missing for {gaps}: not publishing (a gap would carry an old table forward)")
    for y in years[1:]:                          # the GS base table moves by one percentage for every cell
        ratios = [b[3] / a[3] for a, b in zip([r for r in out if r[0] == y - 1], [r for r in out if r[0] == y])]
        if max(ratios) - min(ratios) > 0.002:
            raise SystemExit(f"GS {y}: cells did not move together ({min(ratios):.4f}-{max(ratios):.4f}); check parsing")
    return out


# ---------------------------------------------------------------- military (DFAS)
GRADES = [f"E-{i}" for i in range(1, 10)] + [f"W-{i}" for i in range(1, 6)] + [f"O-{i}" for i in range(1, 7)]
YOS = [2, 3, 4, 6, 8, 10, 12, 14, 16, 18, 20, 22, 24, 26]   # column "Over N"; 0 = "2 or less"
YOS_COLS = [0] + YOS
MONTHS = {m: i for i, m in enumerate(["JANUARY", "FEBRUARY", "MARCH", "APRIL", "MAY", "JUNE", "JULY",
                                      "AUGUST", "SEPTEMBER", "OCTOBER", "NOVEMBER", "DECEMBER"], 1)}
STOP_WORDS = ("ALLOWANCE", "DRILL", "INCENTIVE", "SUBSISTENCE", "HOUSING", "CAREER SEA", "SUBMARINE", "AVIATION")


def grade_label(word):
    """'O-81' -> 'O-8' (trailing footnote digit), '0-9' -> 'O-9', 'E-7' -> 'E-7'."""
    m = re.match(r"^([OWE0])-(\d{1,3})(E?)$", word.rstrip("/*"))
    if not m:
        return None
    letter = "O" if m.group(1) in "O0" else m.group(1)
    digits = m.group(2)
    top = {"O": 10, "W": 5, "E": 9}[letter]
    n = int(digits)
    if n > top:                      # footnote digit glued on: O-81 -> O-8, O-102 -> O-10
        n = int(digits[:-1]) if digits[:-1] else n
    if m.group(3):
        return f"{letter}-{n}E"
    return f"{letter}-{n}"


def effective_in(line):
    u = line.upper()
    m = re.search(r"EFFECTIVE\s+(?:ON\s+)?([A-Z]+)\s+1,?\s+(\d{4})", u) or \
        re.search(r"EFFECTIVE\s+1\s+([A-Z]+),?\s+(\d{4})", u)
    if m and m.group(1) in MONTHS:
        return f"{m.group(2)}-{MONTHS[m.group(1)]:02d}-01"
    return None


HDR = re.compile(r"<2|less|Over\s*\d{1,2}|\b\d{1,2}\b|\bor\b")
VAL = re.compile(r"\$?\d[\d,]*\.\d{2}|(?<=\s)-(?=\s|$)")
VALTOK = re.compile(r"\$?\d[\d,]*\.\d{2}|-")


def value_run(line, skip_first=True):
    """[(token, char_center)] for the run of numbers at the start of a row.
    Skips a grade label and up to 3 short non-numeric tokens (footnote digit, '>4 Mon',
    '4 mos +'), then reads numbers until the first word (footnote text can share the line)."""
    out, started, skipped = [], False, 0
    toks = list(re.finditer(r"\S+", line))[1 if skip_first else 0:]
    for m in toks:
        if VALTOK.fullmatch(m.group()):
            out.append((m.group(), (m.start() + m.end()) / 2))
            started = True
        elif started or skipped >= 3:
            break
        else:
            skipped += 1
    return out


def header_cols(line):
    """[(yos, char_center), ...] for a header line, or None if the line is not a header."""
    toks = [(m.group(), (m.start() + m.end()) / 2) for m in HDR.finditer(line)]
    cols = []
    for i, (t, x) in enumerate(toks):
        nxt = toks[i + 1][0] if i + 1 < len(toks) else ""
        if t in ("<2", "less"):
            cols.append((0, x))
        elif t == "or":
            continue
        else:
            n = int(re.sub(r"\D", "", t))
            if n == 2 and nxt == "or":
                continue                      # the "2" of "2 or less"
            if n in YOS + [28, 30, 32, 34, 36, 38, 40]:
                cols.append((n, x))
    ys = [c for c, _ in cols]
    if len(cols) >= 5 and ys == sorted(ys) and len(set(ys)) == len(ys) and (
            "less" in line or "<2" in line or "Over" in line):
        return cols
    return None


BASIC_CONTEXT = ("BASIC PAY", "ACTIVE DUTY PAY", "PAY TABLE", "UNIFORMED SERVICES")


def map_values(g, vals, cols, path):
    """vals: [(token, char_center)]. Returns {yos: value}."""
    ncol = len(cols)
    # 1) position: each value goes to the nearest header column
    pos = {}
    for t, x in vals:
        yos, cx = min(cols, key=lambda c: abs(c[1] - x))
        pos.setdefault(yos, []).append(t)
    collide = any(len(v) > 1 for y, v in pos.items() if y in YOS_COLS)   # columns past 26 are not used
    if len(vals) == ncol:
        out = {c[0]: t for c, (t, _) in zip(cols, vals)}           # complete row: read in order
    elif not collide:
        out = {y: v[0] for y, v in pos.items()}                    # partial row: by position
    elif len(vals) < ncol:
        # partial row squeezed by the PDF layout: its blanks are the first (junior) columns,
        # e.g. E-8/E-9/W-5 have no rate below 8-20 years of service
        out = {c[0]: t for c, (t, _) in zip(cols[ncol - len(vals):], vals)}
    else:
        raise ValueError(f"{path}: {g} values do not line up with the column headers")
    return {y: num(t) for y, t in out.items() if t != "-" and num(t) > 0}


def parse_mil_pdf(path, default_date):
    text = subprocess.run(["pdftotext", "-layout", path, "-"], capture_output=True, text=True, check=True).stdout
    lines = text.splitlines()
    tables = {}
    eff, cols, seen = default_date, None, set()
    used = set()                                  # line numbers whose numbers are already assigned
    for i, line in enumerate(lines):
        u = line.upper()
        context = " ".join(lines[max(0, i - 3):i + 1]).upper()
        e = effective_in(line)
        if e:
            eff = e if any(c in context for c in BASIC_CONTEXT) else None   # None = not a basic-pay table
            cols = None
        if any(sw in u for sw in STOP_WORDS) and "BASIC" not in u:
            cols = None
            eff = None if not any(c in u for c in BASIC_CONTEXT) else eff
        h = header_cols(line)
        if h is None and "less" in line and line.count("Over") >= 5 and i + 1 < len(lines):
            # header split over two lines: "2 or less  Over  Over ..." / "  2  3  4 ..."
            nums = [(int(m.group()), (m.start() + m.end()) / 2) for m in re.finditer(r"\b\d{1,2}\b", lines[i + 1])]
            if len(nums) >= 5 and [n for n, _ in nums] == sorted(n for n, _ in nums):
                h = [(0, (line.index("less") + line.index("less") + 4) / 2)] + nums
        if h:
            cols, seen = h, set()
            continue
        parts = line.split()
        g = grade_label(parts[0]) if parts else None
        if cols is None or g is None or eff is None:
            continue
        if g == "E-1" and any("<" in t for t in parts[1:3]):
            continue                              # E-1 with < 4 months: not the standard rate
        vals = value_run(line)
        if vals:
            used.add(i)
        for k in range(1, 4):                     # label on its own line, numbers a line or two below
            if vals or i + k >= len(lines):
                break
            if grade_label((lines[i + k].split() or [""])[0]):
                break                             # next grade's row: this grade has no values here
            lead = value_run(lines[i + k], skip_first=False)
            if lead and (len(lead) >= 2 or g == "E-1") and not grade_label((lines[i + k].split() or [""])[0]):
                vals = lead
                used.add(i + k)
        if not vals and i > 0 and (i - 1) not in used and lines[i - 1].strip() and \
                not grade_label((lines[i - 1].split() or [""])[0]):
            above = value_run(lines[i - 1], skip_first=False)
            if len(above) >= 2:
                vals = above                      # label printed below its numbers
        if vals:
            used.add(i)
        if g in seen:                             # repeated O-3/O-2/O-1 = the O-1E..O-3E rows
            continue
        seen.add(g)
        if not vals or g not in GRADES:
            continue
        for yos, v in map_values(g, vals, cols, path).items():
            if yos in YOS_COLS:
                tables.setdefault(eff, {}).setdefault(g, {})[yos] = v
    # Older DFAS tables leave a cell blank once pay stops rising: blank = same as the last rate shown.
    for t in tables.values():
        for g, row in t.items():
            last = None
            for y in YOS_COLS:
                if y in row:
                    last = row[y]
                elif last is not None:
                    row[y] = last
    return tables


def docx_grid(row):
    """[(grid_col, span, text)] using the Word table grid, so merged cells keep their true position."""
    from docx.oxml.ns import qn
    out, col = [], 0
    for tc in row._tr.tc_lst:
        span = tc.tcPr.gridSpan.val if (tc.tcPr is not None and tc.tcPr.gridSpan is not None) else 1
        txt = "".join(t.text or "" for t in tc.iter(qn("w:t"))).strip()
        out.append((col, span, txt))
        col += span
    return out


def parse_mil_docx(path, default_date):
    """DFAS Word pay tables (2024-2025). The header row may sit in its own table, so the
    column map carries over to the tables that follow it."""
    import docx
    d = docx.Document(path)
    eff = default_date
    for p in d.paragraphs:
        e = effective_in(p.text)
        if e:
            eff = e
            break
    tables, cols = {}, None
    for tb in d.tables:
        for row in tb.rows:
            cells = docx_grid(row)
            hc = {}
            for col, span, t in cells:
                if re.fullmatch(r"<\s*2|2 or less", t):
                    hc[col] = 0
                else:
                    m = re.fullmatch(r"(?:Over\s*|>\s*)?(\d{1,2})", t)
                    if m and int(m.group(1)) in YOS + [28, 30, 32, 34, 36, 38, 40]:
                        hc[col] = int(m.group(1))
            if len(hc) >= 5:
                if 0 not in hc.values() and min(hc) > 1:
                    hc[min(hc) - 1] = 0               # "2 or less" printed on a separate header line
                cols = hc
                continue
            if cols is None or not cells or not cells[0][2].split():
                continue
            g = grade_label(cells[0][2].split()[0])
            if g not in GRADES or (g == "E-1" and "<" in cells[0][2]):
                continue
            for col, span, t in cells[1:]:
                last_col = col + span - 1             # a merged cell's rate belongs to its last column
                t = t.replace(" ", "")
                if last_col in cols and VALTOK.fullmatch(t) and t != "-" and num(t) > 0 and cols[last_col] in YOS_COLS:
                    tables.setdefault(eff, {}).setdefault(g, {})[cols[last_col]] = num(t)
    for t in tables.values():
        for row in t.values():
            last = None
            for y in YOS_COLS:
                if y in row:
                    last = row[y]
                elif last is not None:
                    row[y] = last
    return tables


def check_mil(tables, src):
    for eff, t in tables.items():
        missing = [g for g in GRADES if g not in t]
        if missing:
            raise ValueError(f"{src} {eff}: missing grades {missing}")
        for g in GRADES:
            vals = [t[g][y] for y in YOS_COLS if y in t[g]]
            drops = [(a, b) for a, b in zip(vals, vals[1:]) if b < a]
            if any(a - b > 1.0 for a, b in drops):
                raise ValueError(f"{src} {eff} {g}: pay decreases with service {vals}")
            for a, b in drops:   # e.g. DFAS 2004 O-2: 3,609.90 -> 3,609.50 at 18 yrs, as printed by DFAS
                print(f"  note: {src} {eff} {g} drops {a} -> {b} with service (as printed in the source)")
            if g.startswith("E") or g.startswith("O"):
                pass
            lo = min(vals)
            if max(vals) > 3 * lo:
                raise ValueError(f"{src} {eff} {g}: implausible spread {vals}")
        for a, b in zip(GRADES, GRADES[1:]):
            if a[0] == b[0] and 0 in t[a] and 0 in t[b] and t[b][0] < t[a][0]:
                raise ValueError(f"{src} {eff}: {b} below {a} at entry")


def build_mil():
    out = {}
    src = {}
    for path in sorted(glob.glob(os.path.join(RAW, "military", "MIL_*"))):
        name = os.path.basename(path)
        year = name[4:8]
        default = f"{year}-04-01" if "-04" in name else f"{year}-01-01"
        if path.endswith(".pdf"):
            tables = parse_mil_pdf(path, default)
        elif path.endswith(".docx"):
            tables = parse_mil_docx(path, default)
        else:
            continue
        tables = {e: t for e, t in tables.items() if e[:4] == year}   # ignore prior-year tables reprinted
        check_mil(tables, name)
        for eff, t in tables.items():
            out[eff] = t
            src[eff] = name
    rows = []
    for eff in sorted(out):
        for g in GRADES:
            for y in YOS_COLS:
                if y in out[eff][g]:
                    rows.append([eff, g, "2 or less" if y == 0 else f"Over {y}", out[eff][g][y], src[eff]])
    with open(os.path.join(ROOT, "data", "mil_base.csv"), "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["effective_date", "grade", "yos", "monthly_usd", "source_file"])
        w.writerows(rows)
    print(f"Military: {len(out)} tables {sorted(out)}, {len(rows)} cells")
    have = {e[:4] for e in out if e.endswith("-01-01")}
    gaps = [y for y in range(FIRST_YEAR, int(max(out)[:4]) + 1) if str(y) not in have]
    if gaps:
        raise SystemExit(f"Military January tables missing for {gaps}: not publishing")
    effs = sorted(out)
    for a, b in zip(effs, effs[1:]):             # every cell should move by (about) the same raise
        r = sorted(out[b][g][y] / out[a][g][y] for g in GRADES for y in YOS_COLS if y in out[a][g] and y in out[b][g])
        print(f"  {a} -> {b}: median change {100 * math.log(r[len(r) // 2]):.2f}% (log), range {r[0]:.4f}-{r[-1]:.4f}")
        if r[0] < 0.999:                         # basic pay is never cut: a drop means a misread column
            raise SystemExit(f"Military {a} -> {b}: a cell fell ({r[0]:.4f}); check parsing")
    return out


if __name__ == "__main__":
    build_gs()
    build_mil()
