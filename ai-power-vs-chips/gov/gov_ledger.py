"""Regional ledger: frontier AI campuses and chips (Epoch) vs grid data (EIA-860M, EIA-861M, PJM B-9b).
Usage: python3 -I gov_ledger.py <epoch_us_sites.tsv> <site_rollup.py> <eia_region.json> <eia861m_states.json> <pjm_b9b.json> <out.json>
The ISO map is read from site_rollup.py with ast.literal_eval (no code is run)."""
import sys, csv, json, ast, collections
import os as _os, sys as _sys  # noqa: E401  WP109: one rounding rule for every script
_sys.path.insert(0, _os.path.join(_os.path.dirname(_os.path.abspath(__file__)), "..", "lib"))
from hround import hround  # noqa: E402  (lib/hround.py: round half-up on a tie, as the doc does)
tsv, rollup_py, eia_reg, e861, b9b, out = sys.argv[1:7]

# 1) Epoch sites -> ledger regions
tree = ast.parse(open(rollup_py).read())
ISO = next(ast.literal_eval(n.value) for n in tree.body if isinstance(n, ast.Assign) and getattr(n.targets[0], "id", "") == "ISO")
EPOCH2LEDGER = {"PJM": "PJM", "ERCOT": "ERCOT", "Texas off-grid": "ERCOT", "MISO": "MISO", "SERC/TVA": "SERC",
                "SPP": "SPP", "WECC": "WECC", "WECC (off-grid)": "WECC", "NYISO": "NY/NE"}
OFFGRID = {"Texas off-grid", "WECC (off-grid)"}
REGIONS = ["PJM", "ERCOT", "MISO", "SERC", "SPP", "WECC", "NY/NE"]
f = lambda x: float(x or 0)
camp = {r: collections.defaultdict(float) for r in REGIONS}
for row in csv.DictReader(open(tsv), delimiter="\t"):
    iso = ISO.get(row["name"])
    if iso is None:
        continue
    L = EPOCH2LEDGER[iso]
    c = camp[L]
    c["sites"] += 1
    c["mw26"] += f(row["mw_e26"]); c["mw27"] += f(row["mw_e27"]); c["mw28"] += f(row["mw_e28"])
    c["h_cur"] += f(row["cur_h100e"]); c["h27"] += f(row["h_e27"]); c["h28"] += f(row["h_e28"])
    if iso in OFFGRID:
        c["offgrid_mw28"] += f(row["mw_e28"])

# 2) EIA-860M firm additions (gas + nuclear) by ledger region
E2L = {"PJM": "PJM", "ERCOT": "ERCOT", "MISO": "MISO", "SPP": "SPP", "NYISO": "NY/NE", "ISO-NE": "NY/NE", "CAISO": "WECC"}
def e2l(k):
    if k in E2L: return E2L[k]
    if k.startswith("SERC") or k == "Florida": return "SERC"
    return "WECC"
eia = json.load(open(eia_reg))
FIRM = ("gas CC", "gas CT/IC", "nuclear")
firm = {r: collections.defaultdict(float) for r in REGIONS}
for kind in ("planned_all", "planned_uc", "operating_added"):
    for key, tech in eia[kind].items():
        y, reg = key.split("|")
        L = e2l(reg)
        firm[L][f"{kind}_{y}"] += sum(v for t, v in tech.items() if t in FIRM)

# 3) EIA-861M meters by ledger region (dominant data-center region per state; approximate)
S2L = {**{s: "PJM" for s in ("VA", "OH", "PA", "NJ", "MD", "DE", "DC", "WV", "IL")}, "TX": "ERCOT",
       **{s: "MISO" for s in ("MN", "IA", "WI", "MI", "IN", "AR", "LA", "MS", "ND", "SD")},
       **{s: "SERC" for s in ("GA", "AL", "TN", "NC", "SC", "FL", "KY")},
       **{s: "SPP" for s in ("OK", "KS", "NE", "MO")},
       **{s: "WECC" for s in ("AZ", "NV", "OR", "WA", "UT", "CO", "NM", "ID", "MT", "WY", "CA")},
       **{s: "NY/NE" for s in ("NY", "CT", "MA", "ME", "NH", "RI", "VT")}}
m = json.load(open(e861))
meters = {r: collections.defaultdict(float) for r in REGIONS}
for st, v in m["states"].items():
    L = S2L.get(st)
    if not L: continue
    meters[L]["d_com_ttm"] += v["d_com_mw_last"]; meters[L]["d_com_ttm_prev"] += v["d_com_mw_prev"]
    q = m["latest_quarter"]["com_avg_mw_by_state"].get(st)
    if q: meters[L]["d_com_q_yoy"] += q[2] - q[1]

pjm = json.load(open(b9b))
res = {"regions": {}, "notes": {"state_map": S2L, "epoch_map": EPOCH2LEDGER, "firm_techs": FIRM}}
for r in REGIONS:
    c, fm, mt = camp[r], firm[r], meters[r]
    res["regions"][r] = {
        "sites": int(c["sites"]), "campus_gw": [hround(c["mw26"] / 1000, 1), hround((c["mw27"] - c["mw26"]) / 1000, 1), hround((c["mw28"] - c["mw27"]) / 1000, 1), hround(c["mw28"] / 1000, 1)],
        # WP109: the MW behind campus_gw, so a total across regions rounds once (from MW, not from the GW stores)
        "campus_mw": [hround(c["mw26"], 1), hround(c["mw27"] - c["mw26"], 1), hround(c["mw28"] - c["mw27"], 1), hround(c["mw28"], 1)],
        "offgrid_gw_2028": hround(c["offgrid_mw28"] / 1000, 1),
        "h100e_m": [hround(c["h_cur"] / 1e6, 2), hround(c["h27"] / 1e6, 2), hround(c["h28"] / 1e6, 2)],
        "firm_planned_gw": {y: hround(fm[f"planned_all_{y}"] / 1000, 1) for y in ("2027", "2028")},
        "firm_uc_gw": {y: hround(fm[f"planned_uc_{y}"] / 1000, 1) for y in ("2027", "2028")},
        "firm_added_gw": {y: hround(fm[f"operating_added_{y}"] / 1000, 1) for y in ("2024", "2025", "2026")},
        "meters_gw": {"ttm": hround(mt["d_com_ttm"] / 1000, 2), "ttm_prev": hround(mt["d_com_ttm_prev"] / 1000, 2), "q3_yoy": hround(mt["d_com_q_yoy"] / 1000, 2)},
    }
res["regions"]["PJM"]["iso_ll_increment_gw"] = {y: hround(v / 1000, 1) for y, v in pjm["rto_increments"].items()}
json.dump(res, open(out, "w"), indent=1)
hdr = f"{'region':7}{'sites':>6} {'campus GW e26/+27/+28/e28':>28} {'H100e M cur/e27/e28':>22} {'firm plan 27/28 (uc)':>24} {'firm added 24/25/26':>20} {'meters TTM/prev/Q3':>22}"
print(hdr)
for r, v in res["regions"].items():
    print(f"{r:7}{v['sites']:>6} {str(v['campus_gw']):>28} {str(v['h100e_m']):>22} "
          f"{v['firm_planned_gw']['2027']:>5}/{v['firm_planned_gw']['2028']:<5}({v['firm_uc_gw']['2027']}/{v['firm_uc_gw']['2028']}) "
          f"{str(list(v['firm_added_gw'].values())):>20} {str(list(v['meters_gw'].values())):>22}")
tot = lambda k, i: hround(sum(v[k][i] for v in res["regions"].values()), 1)
print("TOTAL campus", [tot("campus_gw", i) for i in range(4)], "H100e", [tot("h100e_m", i) for i in range(3)])
print("TOTAL meters TTM", hround(sum(v["meters_gw"]["ttm"] for v in res["regions"].values()), 2))
