"""Census C30: private data-center construction put in place (SAAR, $M).
Usage: python3 -I census_dc.py <privsatime.xlsx> <out.json>
Writes the monthly series and calendar-year means of the SAAR (approx annual spend)."""
import sys, json, datetime, openpyxl
from collections import defaultdict
import os as _os, sys as _sys  # noqa: E401  WP109: one rounding rule for every script
_sys.path.insert(0, _os.path.join(_os.path.dirname(_os.path.abspath(__file__)), "..", "lib"))
from hround import hround  # noqa: E402  (lib/hround.py: round half-up on a tie, as the doc does)
src, out = sys.argv[1], sys.argv[2]
wb = openpyxl.load_workbook(src, read_only=True, data_only=True)
ws = wb.worksheets[0]
rows = list(ws.iter_rows(values_only=True))
hdr_i = next(i for i, r in enumerate(rows[:10]) if r and r[0] == 'Date')
col = next(j for j, c in enumerate(rows[hdr_i]) if isinstance(c, str) and 'ata center' in c)
mon = {m: i + 1 for i, m in enumerate(['Jan','Feb','Mar','Apr','May','Jun','Jul','Aug','Sep','Oct','Nov','Dec'])}
series = []
for r in rows[hdr_i + 1:]:
    d, v = r[0], r[col]
    if d is None or v is None:
        continue
    if isinstance(d, datetime.datetime):
        y, m, flag = d.year, d.month, ''
    else:
        s = str(d).strip()
        try:
            mm, yy = s[:3], s[4:6]
            y, m, flag = 2000 + int(yy), mon[mm], s[6:]
        except Exception:
            continue
    if isinstance(v, (int, float)):
        series.append({"year": y, "month": m, "saar_musd": v, "flag": flag})
series.sort(key=lambda x: (x["year"], x["month"]))
by_year = defaultdict(list)
for s in series:
    by_year[s["year"]].append(s["saar_musd"])
annual = {y: {"mean_saar_busd": hround(sum(v) / len(v) / 1000, 1), "months": len(v)} for y, v in sorted(by_year.items())}
json.dump({"source": "US Census Bureau, Value of Construction Put in Place (C30), privsatime.xlsx, Private SA, 'Data center' column",
           "units": "SAAR, millions of USD; annual = mean of monthly SAAR (approx calendar-year spend)",
           "annual": annual, "monthly": series}, open(out, "w"), indent=1)
for y, a in annual.items():
    print(y, a)
print("last 6:", [(s["year"], s["month"], s["saar_musd"], s["flag"]) for s in series[-6:]])
