"""Parse the saved OPM and DFAS originals in data/raw/ into two tidy CSV files:

  data/gs_base.csv   year, grade (1-15), step (1-10), annual_usd
  data/mil_base.csv  effective_date, grade (E-1..O-10, W-1..W-5, O-1E..O-3E), yos_col, monthly_usd

Every number is read from the text layer of the original PDF/Word file, never typed.
Built-in checks stop the build if a table is incomplete or out of order.
Needs: pdftotext (poppler-utils); python-docx for the Word files.
"""
import csv, glob, os, re, subprocess, sys

ROOT = os.path.join(os.path.dirname(__file__), "..")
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
        m = re.match(r"^\s*(\d{1,2})\s+((?:\$?\s*[\d,]{5,7}\s+){9}\$?\s*[\d,]{5,7})", line)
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
    return out


if __name__ == "__main__":
    build_gs()
    if len(sys.argv) > 1 and sys.argv[1] == "--mil":
        build_mil()  # defined below once military files are in
