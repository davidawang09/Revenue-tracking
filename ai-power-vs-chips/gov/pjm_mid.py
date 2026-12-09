"""PJM July 2026 mid-year update vs January 2026 forecast. Usage: python3 -I pjm_mid.py <midyear.xlsx>"""
import sys, openpyxl
wb = openpyxl.load_workbook(sys.argv[1], read_only=True, data_only=True)
ws = wb.worksheets[0]
rows = [r for r in ws.iter_rows(values_only=True)]
blk, out = None, {}
for r in rows:
    t = [c for c in r if c is not None]
    if len(t) == 1 and isinstance(t[0], str) and "/" in t[0] and t[0][:2] == "20":
        blk = t[0]; continue
    if blk and len(t) >= 3 and isinstance(t[0], str) and isinstance(t[1], (int, float)):
        out.setdefault(t[0].strip(), {})[blk] = (t[1], t[2])
yrs = sorted({b for z in out.values() for b in z})
print("zone", " | ".join(f"{y} Jul/Jan" for y in yrs))
for z, d in out.items():
    print(f"{z:10s}", " | ".join(f"{d[y][0]:7.0f}/{d[y][1]:7.0f} ({d[y][0]-d[y][1]:+6.0f})" if y in d else "-" for y in yrs))
