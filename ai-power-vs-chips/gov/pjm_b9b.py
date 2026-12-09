"""PJM 2026 Load Forecast, Table B-9b: total large-load adjustments to summer peak (MW) by zone.
Usage: python3 -I pjm_b9b.py <total-load-adjustments-breakdown.xlsx> <out.json>"""
import sys, json, openpyxl
src, out = sys.argv[1], sys.argv[2]
wb = openpyxl.load_workbook(src, read_only=True, data_only=True)
rows = list(wb.worksheets[0].iter_rows(values_only=True))
hdr = next(i for i, r in enumerate(rows) if r and 2026 in r)
yrs = {c: j for j, c in enumerate(rows[hdr]) if isinstance(c, int)}
zones, subs = {}, {}
for r in rows[hdr + 1:]:
    if not r:
        continue
    vals = {y: (round(r[j]) if isinstance(r[j], (int, float)) else None) for y, j in yrs.items() if 2026 <= y <= 2036}
    if r[0] and str(r[0]).strip():
        zones[str(r[0]).strip()] = vals
    elif r[2]:
        subs[f"{r[1]}/{str(r[2]).strip()}"] = vals
rto = zones.pop("PJM RTO")
inc = {y: rto[y] - rto[y - 1] for y in range(2027, 2031)}
json.dump({"source": "PJM 2026 Load Forecast, Table B-9b (total-load-adjustments-breakdown.xlsx)", "units": "MW, summer peak",
           "rto": rto, "rto_increments": inc, "zones": zones, "sub_areas": subs}, open(out, "w"), indent=1)
print("RTO", {y: rto[y] for y in range(2026, 2031)}, "increments", inc)
for z, v in sorted(zones.items(), key=lambda kv: -(kv[1].get(2030) or 0)):
    if v.get(2030):
        print(f"{z:8}", [v[y] for y in range(2026, 2031)])
