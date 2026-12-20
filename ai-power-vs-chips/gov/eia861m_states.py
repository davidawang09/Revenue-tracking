"""EIA-861M monthly retail sales by state -> realized load growth (average MW).
Usage: python3 -I eia861m_states.py <sales_revenue.xlsx> <out.json>
Compares trailing-12-month (TTM) commercial and industrial sales ending at the latest month
with the TTM a year earlier and two years earlier. Average MW = MWh / hours in the window.
Data centers are mostly billed as commercial (some as industrial), so the commercial delta is a
proxy for data-center load growth; weather and other loads add noise."""
import sys, json, calendar, openpyxl
from collections import defaultdict
import os as _os, sys as _sys  # noqa: E401  WP109: one rounding rule for every script
_sys.path.insert(0, _os.path.join(_os.path.dirname(_os.path.abspath(__file__)), "..", "lib"))
from hround import hround  # noqa: E402  (lib/hround.py: round half-up on a tie, as the doc does)
src, out = sys.argv[1], sys.argv[2]
wb = openpyxl.load_workbook(src, read_only=True, data_only=True)
ws = wb["Monthly-States"]
rows = list(ws.iter_rows(values_only=True))
hdr = next(i for i, r in enumerate(rows[:6]) if r and r[0] == 'Year')
COM, IND, TOT = 9, 13, 21
data = defaultdict(dict)  # state -> (y,m) -> (com, ind, tot)
for r in rows[hdr + 1:]:
    if not r or not isinstance(r[0], (int, float)):
        continue
    y, m, st = int(r[0]), int(r[1]), r[2]
    f = lambda v: float(v) if isinstance(v, (int, float)) else 0.0
    data[st][(y, m)] = (f(r[COM]), f(r[IND]), f(r[TOT]))
last = max(k for st in data for k in data[st])
ly, lm = last

def window(end_y, end_m):
    ms = []
    y, m = end_y, end_m
    for _ in range(12):
        ms.append((y, m))
        m -= 1
        if m == 0:
            y, m = y - 1, 12
    return ms

def hours(ms):
    return sum(calendar.monthrange(y, m)[1] * 24 for y, m in ms)

W = {k: window(ly - k, lm) for k in (0, 1, 2)}
res = {}
for st, d in data.items():
    ok = all(all(mm in d for mm in W[k]) for k in W)
    if not ok:
        continue
    avg = {}
    for k, ms in W.items():
        h = hours(ms)
        avg[k] = [sum(d[mm][i] for mm in ms) / h for i in range(3)]  # MWh/h = average MW
    res[st] = {
        "com_avg_mw": [hround(avg[k][0]) for k in (2, 1, 0)],
        "ind_avg_mw": [hround(avg[k][1]) for k in (2, 1, 0)],
        "tot_avg_mw": [hround(avg[k][2]) for k in (2, 1, 0)],
        "d_com_mw_last": hround(avg[0][0] - avg[1][0]), "d_com_mw_prev": hround(avg[1][0] - avg[2][0]),
        "d_ind_mw_last": hround(avg[0][1] - avg[1][1]), "d_ind_mw_prev": hround(avg[1][1] - avg[2][1]),
    }
us = {k: sum(v[k][2] for v in res.values()) for k in ("com_avg_mw",)}
summary = {
    "source": "EIA-861M sales_revenue.xlsx (Monthly-States), latest month %d-%02d (preliminary)" % (ly, lm),
    "windows": {"TTM-2": [W[2][-1], W[2][0]], "TTM-1": [W[1][-1], W[1][0]], "TTM": [W[0][-1], W[0][0]]},
    "us_com_avg_mw": [sum(v["com_avg_mw"][i] for v in res.values()) for i in range(3)],
    "us_ind_avg_mw": [sum(v["ind_avg_mw"][i] for v in res.values()) for i in range(3)],
    "states": res,
}
json.dump(summary, open(out, "w"), indent=1)
print(summary["source"], summary["windows"])
print("US commercial avg MW (TTM-2, TTM-1, TTM):", summary["us_com_avg_mw"], "industrial:", summary["us_ind_avg_mw"])
top = sorted(res.items(), key=lambda kv: -kv[1]["d_com_mw_last"])[:18]
print("state  dCom_last dCom_prev  dInd_last dInd_prev  com_avg(TTM)")
for st, v in top:
    print(f'{st:5} {v["d_com_mw_last"]:9} {v["d_com_mw_prev"]:9}  {v["d_ind_mw_last"]:9} {v["d_ind_mw_prev"]:9}  {v["com_avg_mw"][2]:9}')

# Latest-quarter y/y (3 months ending at the latest month vs same months a year earlier)
q = [mm for mm in W[0][:3]]
qp = [(y - 1, m) for (y, m) in q]
qpp = [(y - 2, m) for (y, m) in q]
def qavg(d, ms, i):
    return sum(d[mm][i] for mm in ms) / hours(ms)
qres = {}
for st, d in data.items():
    if all(mm in d for mm in q + qp + qpp):
        qres[st] = [hround(qavg(d, ms, 0)) for ms in (qpp, qp, q)]
summary["latest_quarter"] = {"months": q, "com_avg_mw_by_state": qres,
                             "us_com_avg_mw": [sum(v[i] for v in qres.values()) for i in range(3)]}
json.dump(summary, open(out, "w"), indent=1)
print("Latest quarter", q, "US com avg MW (2y ago, 1y ago, now):", summary["latest_quarter"]["us_com_avg_mw"])
for st in ["TX", "VA", "OH", "GA", "AZ", "IN", "NE", "IA", "IL", "PA", "OR", "WA", "NC", "SC", "TN", "MS", "LA", "WI", "MN", "NV", "UT", "OK", "MO", "NJ", "NY"]:
    if st in qres:
        a, b, c = qres[st]
        print(f"{st}: {a} -> {b} -> {c}  (y/y {c-b:+}, prior {b-a:+})")
