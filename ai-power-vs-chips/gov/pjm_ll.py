"""PJM large-load adjustments (Table B-9 etc.) by zone. Usage: python3 -I pjm_ll.py <breakdown.xlsx> <midyear.xlsx>"""
import sys
import openpyxl
def dump(path, maxrows=70, years=(2026, 2027, 2028, 2029, 2030)):
    wb = openpyxl.load_workbook(path, read_only=True, data_only=True)
    for ws in wb.worksheets:
        rows = list(ws.iter_rows(values_only=True))
        print("==", ws.title, len(rows))
        hdr_i = None
        for i, r in enumerate(rows[:15]):
            if r and any(c == 2026 or c == "2026" for c in r):
                hdr_i = i; break
        if hdr_i is None:
            for r in rows[:12]: print("   ", [c for c in r if c is not None][:14])
            continue
        hdr = rows[hdr_i]
        for r in rows[:hdr_i]:
            t = [c for c in r if c is not None]
            if t: print("   #", str(t)[:220])
        idx = {y: hdr.index(y) if y in hdr else hdr.index(str(y)) for y in years}
        lab_cols = [j for j, c in enumerate(hdr) if isinstance(c, str) and c.strip() and not c.strip().isdigit()]
        for r in rows[hdr_i + 1: hdr_i + 1 + maxrows]:
            if not r or all(c is None for c in r): continue
            lab = " / ".join(str(r[j]) for j in lab_cols if r[j] is not None) or str(r[0])
            vals = []
            for y in years:
                v = r[idx[y]]
                vals.append(f"{v:8.0f}" if isinstance(v, (int, float)) else f"{str(v):>8s}")
            print(f"   {lab[:46]:46s}", " ".join(vals))
for p in sys.argv[1:]:
    print("#####", p.split("/")[-1]); dump(p)
