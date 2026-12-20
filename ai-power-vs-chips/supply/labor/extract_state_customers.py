"""EIA-861M: residential electricity customers by state (a count of households, from a government source).

WS9 uses each state's share of US residential customers to spread the national count of wage-and-salary
electricians (BLS OEWS) across states, as a first estimate of the local electrician pool [E].

Usage: python3 -I supply/labor/extract_state_customers.py data/gov/eia861m/sales_revenue.xlsx \
           supply/labor/inputs/state_customers.json
"""
import json
import sys

import openpyxl
import os as _os, sys as _sys  # noqa: E401  WP109: one rounding rule for every script
_sys.path.insert(0, _os.path.join(_os.path.dirname(_os.path.abspath(__file__)), "..", "..", "lib"))
from hround import hround  # noqa: E402  (lib/hround.py: round half-up on a tie, as the doc does)

src, out = sys.argv[1:3]
wb = openpyxl.load_workbook(src, read_only=True, data_only=True)
ws = wb["Monthly-States"]
rows = list(ws.iter_rows(values_only=True))
hdr = next(i for i, r in enumerate(rows[:6]) if r and r[0] == "Year")
RES_CUST = 6  # RESIDENTIAL / Customers / Count
by_month = {}
for r in rows[hdr + 1:]:
    if not r or not isinstance(r[0], (int, float)) or not isinstance(r[RES_CUST], (int, float)):
        continue
    key = (int(r[0]), int(r[1]))
    by_month.setdefault(key, {})[str(r[2]).strip()] = int(r[RES_CUST])
last = max(by_month)
states = {s: c for s, c in by_month[last].items() if len(s) == 2 and s != "US"}
total = sum(states.values())
json.dump({
    "source": "US EIA, Form EIA-861M, sales_revenue.xlsx, sheet Monthly-States, residential customers (count)",
    "url": "https://www.eia.gov/electricity/data/eia861m/xls/sales_revenue.xlsx",
    "month": "%d-%02d" % last,
    "us_total": total,
    "states": dict(sorted(states.items())),
    "share": {s: hround(c / total, 5) for s, c in sorted(states.items())},
}, open(out, "w"), indent=1)
print("month", last, "states", len(states), "total", total, "TX share", hround(states.get("TX", 0) / total, 4))
