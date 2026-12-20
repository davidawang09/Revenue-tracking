"""EIA STEO monthly workbook -> retail electricity sales by sector, annual, and implied average-load change.
Usage: python3 -I steo_sales.py <STEO_m.xlsx> <out.json>
Table 7a rows (billion kWh per month): ELRCP_US residential, ELCCP_US commercial, ELICP_US industrial, ELTCTWH sales to ultimate customers."""
import sys, json, openpyxl
import os as _os, sys as _sys  # noqa: E401  WP109: one rounding rule for every script
_sys.path.insert(0, _os.path.join(_os.path.dirname(_os.path.abspath(__file__)), "..", "lib"))
from hround import hround  # noqa: E402  (lib/hround.py: round half-up on a tie, as the doc does)
src, out = sys.argv[1], sys.argv[2]
wb = openpyxl.load_workbook(src, read_only=True, data_only=True)
want = {"ELRCP_US": "residential", "ELCCP_US": "commercial", "ELICP_US": "industrial", "ELTCTWH": "total_sales"}
found = {}
for ws in wb.worksheets:
    rows = list(ws.iter_rows(values_only=True))
    # header rows hold years (row with ints) and months; find column years
    yr_row = None
    for i, r in enumerate(rows[:6]):
        if r and sum(1 for c in r if isinstance(c, (int, float)) and 1990 < c < 2100) > 3:
            yr_row = i
            break
    if yr_row is None:
        continue
    years = []
    cur = None
    for c in rows[yr_row]:
        if isinstance(c, (int, float)) and 1990 < c < 2100:
            cur = int(c)
        years.append(cur)
    for r in rows:
        if r and r[0] in want and r[0] not in found:
            vals = {}
            for j, c in enumerate(r):
                if j < len(years) and years[j] and isinstance(c, (int, float)):
                    vals.setdefault(years[j], []).append(c)
            found[r[0]] = {"sheet": ws.title, "label": r[1], "annual_twh": {y: hround(sum(v), 1) for y, v in vals.items() if len(v) == 12}}
res = {}
for sid, name in want.items():
    if sid in found:
        a = found[sid]["annual_twh"]
        hrs = lambda y: 8784 if y % 4 == 0 else 8760
        res[name] = {y: {"twh": v, "avg_gw": hround(v * 1000 / hrs(y), 1)} for y, v in sorted(a.items()) if 2023 <= y <= 2027}
json.dump({"source": "EIA STEO monthly data workbook (STEO_m.xlsx), December 2026 release", "series": found and {k: found[k]["label"] for k in found}, "annual": res}, open(out, "w"), indent=1)
for name, d in res.items():
    ys = sorted(d)
    print(name, " ".join(f"{y}:{d[y]['avg_gw']}" for y in ys), " d:", " ".join(f"{ys[i]}:{d[ys[i]]['avg_gw']-d[ys[i-1]]['avg_gw']:+.1f}" for i in range(1, len(ys))))
