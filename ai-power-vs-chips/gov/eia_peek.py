"""Peek at EIA-860M sheets. Usage: python3 -I eia_peek.py <xlsx>"""
import sys, openpyxl
wb = openpyxl.load_workbook(sys.argv[1], read_only=True)
for ws in wb.worksheets:
    rows = ws.iter_rows(min_row=1, max_row=4, values_only=True)
    print("==", ws.title, ws.max_row, ws.max_column)
    for r in rows:
        print("  ", [c for c in r][:40])
