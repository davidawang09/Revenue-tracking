"""Planned and recent generator additions by region, year and technology (EIA-860M).
Usage: python3 -I eia_region.py <eia860m.xlsx> <out.json>"""
import sys, json
import pandas as pd
import os as _os, sys as _sys  # noqa: E401  WP109: one rounding rule for every script
_sys.path.insert(0, _os.path.join(_os.path.dirname(_os.path.abspath(__file__)), "..", "lib"))
from hround import hround  # noqa: E402  (lib/hround.py: round half-up on a tie, as the doc does)
xl, out = sys.argv[1], sys.argv[2]
def load(sheet):
    df = pd.read_excel(xl, sheet_name=sheet, header=2)
    df["MW"] = pd.to_numeric(df["Nameplate Capacity (MW)"], errors="coerce")
    return df[df["MW"].notna()].copy()
pl = load("Planned"); op = load("Operating")
op["Y"] = pd.to_numeric(op["Operating Year"], errors="coerce"); pl["Y"] = pd.to_numeric(pl["Planned Operation Year"], errors="coerce")
REG = {"ERCO": "ERCOT", "PJM": "PJM", "MISO": "MISO", "SWPP": "SPP", "NYIS": "NYISO", "ISNE": "ISO-NE", "CISO": "CAISO", "TVA": "SERC-TVA", "SOCO": "SERC-Southeast",
       "DUK": "SERC-Carolinas", "CPLE": "SERC-Carolinas", "CPLW": "SERC-Carolinas", "SC": "SERC-Carolinas", "SCEG": "SERC-Carolinas", "AEC": "SERC-Southeast", "SEPA": "SERC-Southeast",
       "FPL": "Florida", "FPC": "Florida", "TEC": "Florida", "JEA": "Florida", "FMPP": "Florida", "TAL": "Florida", "GVL": "Florida", "SEC": "Florida", "HST": "Florida", "NSB": "Florida",
       "LGEE": "SERC-Other", "AECI": "SERC-Other", "SPA": "SPP"}
def reg(ba):
    ba = str(ba).strip()
    return REG.get(ba, "WECC/other" if ba not in ("", "nan", "NA") else "Unassigned")
def tech(t):
    t = str(t)
    if "Combined Cycle" in t: return "gas CC"
    if "Combustion Turbine" in t or "Internal Combustion" in t or "Steam Turbine" in t and "Natural Gas" in t: return "gas CT/IC"
    if "Nuclear" in t: return "nuclear"
    if "Batter" in t: return "batteries"
    if "Solar" in t: return "solar"
    if "Wind" in t: return "wind"
    if "Fuel Cell" in t: return "fuel cell"
    return "other"
for d in (pl, op):
    d["region"] = d["Balancing Authority Code"].map(reg); d["tech"] = d["Technology"].map(tech)
pl["firm_status"] = pl["Status"].astype(str).str.match(r"\((V|U|TS)\)")
res = {}
# actual additions 2024-2026 YTD (operating sheet)
a = op[op["Y"].between(2024, 2026)].pivot_table(index=["Y", "region"], columns="tech", values="MW", aggfunc="sum", fill_value=0)
res["operating_added"] = {f"{int(y)}|{r}": {k: hround(v) for k, v in row.items() if v} for (y, r), row in a.iterrows()}
# planned 2026-2029, all statuses and under construction only
for lab, d in (("planned_all", pl), ("planned_uc", pl[pl["firm_status"]])):
    b = d[d["Y"].between(2026, 2029)].pivot_table(index=["Y", "region"], columns="tech", values="MW", aggfunc="sum", fill_value=0)
    res[lab] = {f"{int(y)}|{r}": {k: hround(v) for k, v in row.items() if v} for (y, r), row in b.iterrows()}
json.dump(res, open(out, "w"), indent=1)
# compact print: US totals by year and tech
def tot(lab, y):
    s = {}
    for k, v in res[lab].items():
        if k.startswith(f"{y}|"):
            for t, mw in v.items(): s[t] = s.get(t, 0) + mw
    return s
for lab in ("operating_added", "planned_all", "planned_uc"):
    for y in (2024, 2025, 2026, 2027, 2028, 2029):
        s = tot(lab, y)
        if s: print(lab, y, {k: hround(v/1000, 1) for k, v in sorted(s.items())}, "GW; total", hround(sum(s.values())/1000, 1))
print("--- gas+nuclear+batteries by region (GW): operating 2025, 2026YTD | planned all 2026r, 2027, 2028 | under constr 2027, 2028")
regs = sorted({k.split("|")[1] for lab in res for k in res[lab]})
def g(lab, y, r, techs=("gas CC", "gas CT/IC", "nuclear", "fuel cell")):
    v = res[lab].get(f"{y}|{r}", {}); return hround(sum(v.get(t, 0) for t in techs)/1000, 1)
def bt(lab, y, r): return g(lab, y, r, ("batteries",))
for r in regs:
    print(f"{r:16s} firm-thermal: {g('operating_added',2025,r):5} {g('operating_added',2026,r):5} | {g('planned_all',2026,r):5} {g('planned_all',2027,r):5} {g('planned_all',2028,r):5} | {g('planned_uc',2027,r):5} {g('planned_uc',2028,r):5}   batteries: {bt('operating_added',2025,r):5} {bt('operating_added',2026,r):5} | {bt('planned_all',2027,r):5} {bt('planned_all',2028,r):5}")
