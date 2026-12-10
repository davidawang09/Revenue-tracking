"""Build monthly US import series for AI hardware and power gear from Census FT-900 releases.

Usage: python3 -I build_series.py FT900_DIR OUT_DIR

FT900_DIR holds one folder per release (YYMM) with exh8, exh14, exh16a and exh1s
(written by fetch_ft900.sh). For each month we take the revised value from the next
release (its "prior month" column) when that release exists; else the first print.

Exhibits used [F]:
  exh8  - Imports by end-use category, seasonally adjusted, $M
  exh7  - Exports by end-use category, seasonally adjusted, $M (keys start with exp_)
  exh16a- Advanced technology products (ATP) by group and by country, not SA, $M
  exh14 - Total goods imports by country, not SA, $M
  exh1s - Imports by NAICS product group, with calculated duty, not SA, $M
"""
import csv
import json
import os
import re
import sys

import openpyxl

END_USE = [
    "Computers",
    "Computer accessories",
    "Semiconductors",
    "Telecommunications equipment",
    "Electric apparatus",
    "Generators, accessories",
    "Industrial engines",
    "Other industrial machinery",
    "Measuring, testing, control instruments",
]
ATP_GROUPS = ["Information and Communications", "Electronics", "Opto-Electronics"]
ATP_COUNTRIES = [
    "Taiwan", "Mexico", "Thailand", "Malaysia", "Korea, South", "China", "Japan",
    "Philippines", "Singapore", "India", "Canada", "Israel",
]
TOTAL_COUNTRIES = [
    "Taiwan", "Mexico", "Vietnam", "Thailand", "Malaysia", "Korea, South", "China",
    "Japan", "Philippines", "Singapore", "India", "Canada",
]
NAICS_ROWS = {
    "Computers and Electronic Products": "naics334",
    "Electrical Equipment, Appliances and Components": "naics335",
    "Machinery, Except Electrical": "naics333",
}


def rows_of(path):
    wb = openpyxl.load_workbook(path, read_only=True, data_only=True)
    ws = wb.worksheets[0]
    out = []
    for r in ws.iter_rows(values_only=True):
        out.append(["" if c is None else c for c in r])
    return out


def num(v):
    if isinstance(v, (int, float)):
        return float(v)
    s = str(v).strip().replace(",", "")
    if s in ("(-)", "-", ""):
        return 0.0 if s == "(-)" else None
    try:
        return float(s)
    except ValueError:
        return None


def label(v):
    s = re.sub(r"\s+", " ", str(v)).strip()
    return re.sub(r"\s*\(\d\)$", "", s)  # drop footnote markers such as "(1)"


def nums_after_label(row):
    """Numeric cells after the label, skipping '(R)' marker cells."""
    vals = []
    for c in row[1:]:
        if isinstance(c, str) and c.strip() in ("(R)", ""):
            continue
        vals.append(num(c))
    return vals


def parse_exh8(path, prefix=""):
    """exh8 (imports) and exh7 (exports) share one layout: cur month, prior month, ..."""
    cur, prev = {}, {}
    for r in rows_of(path):
        if not r:
            continue
        name = label(r[0])
        if name in END_USE or name == "Total, Census Basis":
            v = nums_after_label(r)
            cur[prefix + name] = v[0]
            prev[prefix + name] = v[1]
    return cur, prev


def parse_exh16a(path):
    rows = rows_of(path)
    cur, prev = {}, {}
    in_countries = False
    for r in rows:
        if not r:
            continue
        name = label(r[0])
        if name.startswith("Selected Countries"):
            in_countries = True
            continue
        v = nums_after_label(r)
        if len(v) < 6:
            continue
        # columns: cur balance, cur exports, cur imports, prev balance, prev exports, prev imports, ...
        if not in_countries and (name in ATP_GROUPS or name == "Total"):
            key = "atp_" + ("total" if name == "Total" else name)
            cur[key], prev[key] = v[2], v[5]
        elif in_countries and name in ATP_COUNTRIES:
            key = "atp_cty_" + name
            if key not in cur:  # first match only
                cur[key], prev[key] = v[2], v[5]
    return cur, prev


def parse_exh14(path):
    rows = rows_of(path)
    imp_col = None
    for r in rows[:12]:
        for i, c in enumerate(r):
            if isinstance(c, str) and c.strip() == "Imports":
                imp_col = i
        if imp_col is not None:
            break
    cur, prev = {}, {}
    if imp_col is None:
        return cur, prev
    for r in rows:
        if not r or len(r) <= imp_col:
            continue
        name = label(r[0])
        if name in TOTAL_COUNTRIES:
            key = "imp_cty_" + name
            if key in cur:
                continue
            tail = [c for c in r[imp_col:] if not (isinstance(c, str) and c.strip() in ("(R)", ""))]
            vals = [num(c) for c in tail]
            if len(vals) >= 2:
                cur[key], prev[key] = vals[0], vals[1]
    return cur, prev


def parse_exh1s(path):
    cur = {}
    for r in rows_of(path):
        if not r:
            continue
        name = label(r[0]).replace(" (1)", "")
        if name in NAICS_ROWS:
            v = [num(c) for c in r[1:] if c != ""]
            # balance m, balance ytd, exports m, exports ytd, imports m, imports ytd, duty m, duty ytd
            if len(v) >= 7:
                cur[NAICS_ROWS[name] + "_imports"] = v[4]
                cur[NAICS_ROWS[name] + "_duty"] = v[6]
    return cur


def ym_key(ym):
    return f"20{ym[:2]}-{ym[2:]}"


def prev_month(ym):
    y, m = int(ym[:2]), int(ym[2:])
    m -= 1
    if m == 0:
        y, m = y - 1, 12
    return f"{y:02d}{m:02d}"


def main(src, out):
    os.makedirs(out, exist_ok=True)
    releases = sorted(d for d in os.listdir(src) if re.fullmatch(r"\d{4}", d))
    first, revised = {}, {}
    for ym in releases:
        d = os.path.join(src, ym)
        c8, p8 = parse_exh8(os.path.join(d, "exh8.xlsx"))
        c7, p7 = parse_exh8(os.path.join(d, "exh7.xlsx"), prefix="exp_")
        c16, p16 = parse_exh16a(os.path.join(d, "exh16a.xlsx"))
        c14, p14 = parse_exh14(os.path.join(d, "exh14.xlsx"))
        c1 = parse_exh1s(os.path.join(d, "exh1s.xlsx"))
        first.setdefault(ym, {}).update({**c8, **c7, **c16, **c14, **c1})
        pm = prev_month(ym)
        revised.setdefault(pm, {}).update({**p8, **p7, **p16, **p14})
    months = releases
    series = {}
    for ym in months:
        row = dict(first.get(ym, {}))
        for k, v in revised.get(ym, {}).items():
            if v is not None:
                row[k] = v  # prefer the revised print
        series[ym_key(ym)] = row
    keys = sorted({k for r in series.values() for k in r})
    with open(os.path.join(out, "census_imports_monthly.csv"), "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["month"] + keys)
        for m in sorted(series):
            w.writerow([m] + [series[m].get(k) for k in keys])
    with open(os.path.join(out, "census_imports_monthly.json"), "w") as f:
        json.dump(series, f, indent=1, sort_keys=True)
    # report gaps
    missing = {k: [m for m in sorted(series) if series[m].get(k) is None] for k in keys}
    for k, ms in missing.items():
        if ms:
            print(f"missing {k}: {len(ms)} months, e.g. {ms[:3]}")
    print(f"wrote {len(series)} months x {len(keys)} series")


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
