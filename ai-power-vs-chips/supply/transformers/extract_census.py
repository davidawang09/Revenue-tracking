"""WS8: pull the two Census series we use for grid equipment into a small JSON.

Usage:
  python3 -I supply/transformers/extract_census.py data/m3_ws8 data/ft900_ws8 supply/transformers/inputs/census_extract.json

Inputs (download first; both are keyless files on www.census.gov):
  data/m3_ws8/naics{vsp,nop,uop}.xlsx  M3 historical sheets (seasonally adjusted rows start with "A"):
      https://www.census.gov/manufacturing/m3/prel/historical_data/histshts/naics/naicsvsp.xlsx  (shipments)
      .../naicsnop.xlsx (new orders), .../naicsuop.xlsx (unfilled orders)
      Series 35C = "Electrical equipment" (NAICS 3353: transformers, switchgear, motors, generators, relays).
  data/ft900_ws8/<YYMM>/exh8.xlsx      FT-900 exhibit 8, imports by end-use, $ million (fetch_ft900.sh).
      End-use "Generators, accessories" (generators, transformers and parts) and "Electric apparatus".

All values are US$ million, seasonally adjusted. Domestic output only in M3; imports only in FT-900.
"""
import json
import os
import sys

import openpyxl
import os as _os, sys as _sys  # noqa: E401  WP109: one rounding rule for every script
_sys.path.insert(0, _os.path.join(_os.path.dirname(_os.path.abspath(__file__)), "..", "..", "lib"))
from hround import hround  # noqa: E402  (lib/hround.py: round half-up on a tie, as the doc does)


def m3_series(path, code):
    wb = openpyxl.load_workbook(path, read_only=True, data_only=True)
    ws = wb.worksheets[0]
    out = {}
    for r in ws.iter_rows(values_only=True):
        if r[0] == code and isinstance(r[1], int):
            out[r[1]] = [v for v in r[2:14]]
    return out


def ft900_lines(path, names):
    wb = openpyxl.load_workbook(path, read_only=True, data_only=True)
    ws = wb.worksheets[0]
    got = {}
    for r in ws.iter_rows(values_only=True):
        cells = [c for c in r if c is not None]
        if cells and str(cells[0]).strip() in names:
            got[str(cells[0]).strip()] = cells[1:]
    return got


def main(m3_dir, ft_dir, out_path):
    res = {"_about": __doc__.strip().splitlines()[0],
           "units": "US$ million, seasonally adjusted"}
    m3 = {}
    for key, fn, code in (("shipments", "naicsvsp.xlsx", "A35CVS"),
                          ("new_orders", "naicsnop.xlsx", "A35CNO"),
                          ("unfilled_orders", "naicsuop.xlsx", "A35CUO")):
        s = m3_series(os.path.join(m3_dir, fn), code)
        m3[key] = {str(y): s[y] for y in sorted(s) if y >= 2019}
    ann = {}
    for y in range(2019, 2027):
        ys = str(y)
        sh = [v for v in m3["shipments"][ys] if v is not None]
        no = [v for v in m3["new_orders"][ys] if v is not None]
        uo = [v for v in m3["unfilled_orders"][ys] if v is not None]
        ann[ys] = dict(months=len(sh), shipments_sum=sum(sh), new_orders_sum=sum(no),
                       shipments_monthly_avg=hround(sum(sh) / len(sh), 1),
                       new_orders_monthly_avg=hround(sum(no) / len(no), 1),
                       unfilled_orders_last=uo[-1],
                       backlog_months_last=hround(uo[-1] / (sum(sh[-3:]) / 3), 2),
                       book_to_bill=hround(sum(no) / sum(sh), 3))
    jan_oct = {}
    for y in (2025, 2026):
        sh = m3["shipments"][str(y)][:10]
        no = m3["new_orders"][str(y)][:10]
        jan_oct[str(y)] = dict(shipments=sum(sh), new_orders=sum(no))
    m3_summary = dict(
        series="35C Electrical equipment (NAICS 3353)",
        annual=ann,
        jan_oct=jan_oct,
        shipments_growth_jan_oct_2026=hround(jan_oct["2026"]["shipments"] / jan_oct["2025"]["shipments"] - 1, 4),
        new_orders_growth_jan_oct_2026=hround(jan_oct["2026"]["new_orders"] / jan_oct["2025"]["new_orders"] - 1, 4),
        unfilled_oct_2026=m3["unfilled_orders"]["2026"][9],
        unfilled_oct_2025=m3["unfilled_orders"]["2025"][9],
        unfilled_dec_2019=m3["unfilled_orders"]["2019"][11],
        unfilled_peak_2022=max(v for v in m3["unfilled_orders"]["2022"] if v is not None),
    )
    res["m3_electrical_equipment"] = m3_summary
    res["m3_monthly"] = m3

    names = ("Generators, accessories", "Electric apparatus")
    ft = {}
    for ym in sorted(os.listdir(ft_dir)):
        p = os.path.join(ft_dir, ym, "exh8.xlsx")
        if not os.path.exists(p):
            continue
        got = ft900_lines(p, names)
        for n, cells in got.items():
            # columns: month, prior month, change, YTD this year, YTD last year, YTD change
            yy = 2000 + int(ym[:2])
            mm = int(ym[2:])
            ft.setdefault(n, {})[ym] = dict(year=yy, month=mm, month_value=cells[0],
                                            ytd=cells[3], ytd_prior_year=cells[4])
    annual = {}
    for n, by in ft.items():
        a = {}
        for ym, v in by.items():
            if v["month"] == 12:
                a[str(v["year"])] = v["ytd"]
                a[str(v["year"] - 1)] = v["ytd_prior_year"]
        annual[n] = dict(sorted(a.items()))
    latest = {n: by[max(by)] for n, by in ft.items()}
    res["ft900_imports_end_use"] = dict(
        _note="Exhibit 8, imports by end-use, $ million. December releases give full-year totals.",
        annual=annual,
        latest_ytd=latest,
        ytd_growth={n: hround(v["ytd"] / v["ytd_prior_year"] - 1, 4) for n, v in latest.items()},
    )
    with open(out_path, "w") as f:
        json.dump(res, f, indent=1)
    print(json.dumps({"m3": {k: v for k, v in m3_summary.items() if k != "annual"},
                      "m3_annual": {y: (a["shipments_sum"], a["new_orders_sum"], a["unfilled_orders_last"],
                                        a["backlog_months_last"]) for y, a in ann.items()},
                      "ft900_annual": annual, "ft900_ytd_growth": res["ft900_imports_end_use"]["ytd_growth"]},
                     indent=1))


if __name__ == "__main__":
    main(*sys.argv[1:4])
