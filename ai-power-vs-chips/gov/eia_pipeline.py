"""US generation pipeline by region from EIA-860M (WP87, 2026-12-19).

Question: where and when does new power arrive, region by region, against our data-center grid path?
EIA-860M is EIA's monthly inventory of operating, planned, retired and canceled generators of 1 MW or more.
This script reads three October vintages (2024, 2025, 2026) and:
  1. tracks each planned unit one and two years on (operating, still planned with a later date, canceled, not found),
     by group (gas, nuclear, other firm, storage, solar, wind), build status and region;
  2. sets each 12-month window's realized additions against what the list showed one and two years before;
  3. measures how many planned retirements went ahead on time;
  4. applies the measured on-time rates to the October 2026 list, region by region, and sets the result against
     our data-center grid adds (WS11 for 2027-2028, WS19 for 2029-2030);
  5. cross-checks ERCOT against ERCOT's own interconnection report (WP86).
Outputs keep totals by region, group and status only: no plant, owner or county names.

Usage: python3 -I gov/eia_pipeline.py gov/inputs/eia_pipeline.json gov/out/eia_pipeline.json \
           supply/grid/out/grid_balance.json gov/out/ercot_gis.json data/wp87_eia860m/october_generator20*.xlsx
Writes the JSON and a .md beside it.
"""
import sys, os, re, json
from decimal import Decimal, ROUND_HALF_UP
import pandas as pd
import os as _os, sys as _sys  # noqa: E401  WP109: one rounding rule for every script
_sys.path.insert(0, _os.path.join(_os.path.dirname(_os.path.abspath(__file__)), "..", "lib"))
from hround import hround, hq  # noqa: E402  (lib/hround.py: round half-up on a tie, as the doc does)

inp_p, out_p, grid_p, gis_p = sys.argv[1:5]
books = sys.argv[5:]
I = json.load(open(inp_p, encoding="utf-8"))
GRID = json.load(open(grid_p, encoding="utf-8"))
GIS = json.load(open(gis_p, encoding="utf-8"))
SH, RG, GR, ST, RT = I["sheets"], I["regions"], I["groups"], I["status_classes"], I["rates"]
REGIONS, GROUPS, SCLS = RG["order"], GR["order"], ST["order"]
FIRM = GR["firm"]
WIN = I["windows"]

def oct_index(y):
    return y * 12 + 9                      # October of year y, months counted from year 0

def month_index(y, m):
    y = pd.to_numeric(y, errors="coerce"); m = pd.to_numeric(m, errors="coerce")
    return y * 12 + (m.fillna(6) - 1)     # a missing month counts as mid-year

def region(ba, st):
    st = st.strip() if isinstance(st, str) else ""
    if st in RG["excluded_states"]:
        return None
    ba = ba.strip() if isinstance(ba, str) else ""
    if not ba:
        return RG["state_fallback"].get(st, "WECC")
    if ba in RG["ba"]:
        return RG["ba"][ba]
    return "SERC" if ba in RG["serc_ba"] else "WECC"

def group(t):
    t = t if isinstance(t, str) else ""
    if "Natural Gas" in t: return "gas, combined cycle" if "Combined Cycle" in t else "gas, turbines and engines"
    if "Nuclear" in t: return "nuclear"
    if "Batter" in t or "Pumped Storage" in t or "Flywheel" in t: return "storage"
    if "Solar" in t: return "solar"
    if "Wind" in t: return "wind"
    return "other firm"

CODE2CLS = {c: k for k in SCLS for c in ST[k]}
def scls(s):
    m = re.match(r"\s*\((\w+)\)", s if isinstance(s, str) else "")
    return CODE2CLS.get(m.group(1), "not_started") if m else "not_started"

TOK = [t.lower() for t in I["dc_dedicated"]["tokens"]]
def read_vintage(path, title_has):
    out = {}
    for k in ("operating", "planned", "retired", "canceled"):
        title = str(pd.read_excel(path, sheet_name=SH[k], header=None, nrows=1).iloc[0, 0])
        assert title_has in title, (path, k, title)
        df = pd.read_excel(path, sheet_name=SH[k], header=SH["header_row"], dtype={"Plant ID": str, "Generator ID": str})
        df = df[pd.to_numeric(df["Plant ID"], errors="coerce").notna()].copy()
        df["MW"] = pd.to_numeric(df["Nameplate Capacity (MW)"], errors="coerce")
        df = df[df["MW"].notna()].copy()
        df["SMW"] = pd.to_numeric(df["Net Summer Capacity (MW)"], errors="coerce").fillna(df["MW"])
        df["key"] = pd.to_numeric(df["Plant ID"]).astype("int64").astype(str) + "|" + df["Generator ID"].fillna("").astype(str).str.strip()
        df["region"] = [region(a, b) for a, b in zip(df["Balancing Authority Code"], df["Plant State"])]
        df["florida"] = df["Balancing Authority Code"].fillna("").astype(str).str.strip().isin(RG["florida_ba"])
        df["group"] = df["Technology"].map(group)
        names = (df["Entity Name"].fillna("").astype(str) + " | " + df["Plant Name"].fillna("").astype(str)).str.lower()
        df["dedicated"] = names.map(lambda s: any(t in s for t in TOK)) & df["group"].isin(FIRM)
        keep = ["key", "region", "florida", "group", "dedicated", "MW", "SMW"]
        if k == "planned":
            df["pm"] = month_index(df["Planned Operation Year"], df["Planned Operation Month"])
            df["scls"] = df["Status"].map(scls)
            keep += ["pm", "scls"]
        if k == "operating":
            df["om"] = month_index(df["Operating Year"], df["Operating Month"])
            df["rm"] = month_index(df["Planned Retirement Year"], df["Planned Retirement Month"])
            df["up_m"] = month_index(df["Planned Uprate Year"], df["Planned Uprate Month"])
            df["up_mw"] = pd.to_numeric(df["Planned Uprate of Summer Capacity (MW)"], errors="coerce").fillna(0.0)
            df["dn_m"] = month_index(df["Planned Derate Year"], df["Planned Derate Month"])
            df["dn_mw"] = pd.to_numeric(df["Planned Derate of Summer Capacity (MW)"], errors="coerce").fillna(0.0)
            keep += ["om", "rm", "up_m", "up_mw", "dn_m", "dn_mw"]
        if k == "retired":
            df["xm"] = month_index(df["Retirement Year"], df["Retirement Month"])
            keep += ["xm"]
        out[k] = df.loc[df["region"].notna(), keep].copy()
        out[k + "_all_rows"] = (int(len(df)), hround(float(df["MW"].sum()), 1))
    return out

V = {}
for v in I["vintages"]:
    path = [b for b in books if os.path.basename(b) == v["file"]]
    assert len(path) == 1, ("missing workbook", v["file"])
    V[int(v["vintage"][:4])] = read_vintage(path[0], v["title_has"])
YEARS = sorted(V)
assert YEARS == [2024, 2025, 2026], YEARS
LAST = YEARS[-1]

def r1(x): return hround(float(x), 1)
def r4(x): return hround(float(x), 4)


class KeepRaw(float):
    """WP109: a stored number that keeps its unrounded value: json writes the stored value, and a later step of
    this script reads the unrounded one with unr(), so each number is rounded once, from raw parts."""
    __slots__ = ("unr",)


def kr(x, nd):
    k = KeepRaw(hround(x, nd)); k.unr = float(x); return k


def unr(x):
    return getattr(x, "unr", x)


def k1(x): return kr(float(x), 1)
def k4(x): return kr(float(x), 4)

# ---------------------------------------------------------------- 1. fate of planned units
FATES = ["operating", "later", "same_or_earlier", "canceled", "retired", "not_found"]
def cohort(base, lo, hi):
    """Units on the October `base` list due at most `hi` months after it (and more than `lo`, if lo is given)."""
    P = V[base]["planned"]; b0 = oct_index(base)
    m = P["pm"] <= b0 + hi
    if lo is not None:
        m &= P["pm"] > b0 + lo
    return P[m].copy()

def fate(units, nxt):
    op = set(V[nxt]["operating"]["key"])
    pl = V[nxt]["planned"].drop_duplicates("key").set_index("key")["pm"]
    ca, rt = set(V[nxt]["canceled"]["key"]), set(V[nxt]["retired"]["key"])
    f = []
    for k, pm in zip(units["key"], units["pm"]):
        if k in op: f.append("operating")
        elif k in pl.index: f.append("later" if pl[k] > pm else "same_or_earlier")
        elif k in ca: f.append("canceled")
        elif k in rt: f.append("retired")
        else: f.append("not_found")
    return units.assign(fate=f)

def shares(df, by=None):
    """MW-weighted fate shares (net summer MW), overall or by one column."""
    def one(d):
        tot = float(d["SMW"].sum())
        s = {f: (float(d.loc[d["fate"] == f, "SMW"].sum()) / tot if tot else 0.0) for f in FATES}
        assert not tot or abs(sum(s.values()) - 1) < 1e-9
        return {"mw": r1(tot), "share": {f: r4(x) for f, x in s.items() if x}}
    if by is None:
        return one(df)
    return {str(k): one(d) for k, d in df.groupby(by, sort=True)}

COH = {
    "due_12m_2024_list": fate(cohort(2024, None, 12), 2025),
    "due_12m_2025_list": fate(cohort(2025, None, 12), 2026),
    "due_12m_2024_list_two_years_on": fate(cohort(2024, None, 12), 2026),
    "due_12_24m_2024_list": fate(cohort(2024, 12, 24), 2026),
}
COH_ABOUT = {
    "due_12m_2024_list": "Units on the October 2024 list due by October 2025; fate on the October 2025 list",
    "due_12m_2025_list": "Units on the October 2025 list due by October 2026; fate on the October 2026 list",
    "due_12m_2024_list_two_years_on": "Units on the October 2024 list due by October 2025; fate on the October 2026 list (two years on)",
    "due_12_24m_2024_list": "Units on the October 2024 list due November 2025 to October 2026; fate on the October 2026 list",
}
fate_out = {}
for k, d in COH.items():
    fate_out[k] = {"about": COH_ABOUT[k], "all": shares(d), "by_group": shares(d, "group"), "by_status": shares(d, "scls"),
                   "by_region": shares(d, "region"),
                   "firm_by_status": shares(d[d["group"].isin(FIRM)], "scls"),
                   "storage_by_status": shares(d[d["group"] == "storage"], "scls")}

# ---------------------------------------------------------------- 2. rates used for the October 2026 list
H = {"H1": pd.concat([COH["due_12m_2024_list"], COH["due_12m_2025_list"]]), "H2": COH["due_12_24m_2024_list"]}
def op_share(d):
    tot = float(d["SMW"].sum())
    return (float(d.loc[d["fate"] == "operating", "SMW"].sum()) / tot if tot else None), tot

def rate(g, s, h):
    d = H[h]
    x, b = op_share(d[(d["group"] == g) & (d["scls"] == s)])
    if b >= RT["min_cell_mw"]: return x, b, "group and status"
    x, b = op_share(H["H1"][(H["H1"]["group"] == g) & (H["H1"]["scls"] == s)])
    if h != "H1" and b >= RT["min_cell_mw"]: return x, b, "same group and status, due within 12 months"
    x, b = op_share(d[d["scls"] == s])
    if b >= RT["min_pooled_mw"]: return x, b, "all groups, same status"
    x, b = op_share(d[d["group"] == g])
    if b >= RT["min_cell_mw"]: return x, b, "group, all statuses"
    x, b = op_share(d)
    return x, b, "all units"

RATES = {h: {g: {s: rate(g, s, h) for s in SCLS} for g in GROUPS} for h in H}
rates_out = {h: {g: {s: {"rate": r4(x), "basis_mw": r1(b), "from": f} for s, (x, b, f) in RATES[h][g].items()} for g in GROUPS} for h in H}

# ---------------------------------------------------------------- 3. windows: realized against the list
def realized(wy):
    o = V[wy]["operating"]
    return o[(o["om"] > oct_index(wy - 1)) & (o["om"] <= oct_index(wy))]

def by_group_mw(d): return {g: r1(d.loc[d["group"] == g, "SMW"].sum()) for g in GROUPS}
def by_region_mw(d, groups=None):
    if groups is not None: d = d[d["group"].isin(groups)]
    return {r: r1(d.loc[d["region"] == r, "SMW"].sum()) for r in REGIONS}

windows_out = {}
for wy in (2025, 2026):
    rz = realized(wy)
    w = {"window": f"Nov {wy - 1} to Oct {wy}", "realized_mw": by_group_mw(rz), "realized_firm_by_region_mw": by_region_mw(rz, FIRM),
         "realized_storage_by_region_mw": by_region_mw(rz, ["storage"])}
    for lag in (1, 2):
        b = wy - lag
        if b not in V: continue
        lst = cohort(b, None if lag == 1 else 12, 12 if lag == 1 else 24)
        on = rz["key"].isin(set(lst["key"]))
        w[f"listed_{lag}y_mw"] = by_group_mw(lst)
        w[f"listed_{lag}y_firm_by_region_mw"] = by_region_mw(lst, FIRM)
        w[f"realized_from_that_list_mw"if lag == 1 else "realized_from_2y_list_mw"] = by_group_mw(rz[on])
        w[f"late_entries_{lag}y_mw"] = by_group_mw(rz[~on])
        tot_r, tot_l = float(rz["SMW"].sum()), float(lst["SMW"].sum())
        f_r, f_l = float(rz.loc[rz["group"].isin(FIRM), "SMW"].sum()), float(lst.loc[lst["group"].isin(FIRM), "SMW"].sum())
        w[f"ratio_realized_to_listed_{lag}y"] = {"all": k4(tot_r / tot_l), "firm": k4(f_r / f_l)}
    windows_out[str(wy)] = w

# ---------------------------------------------------------------- 4. retirements
def ret_cohort(v):
    o = V[v]["operating"]
    d = o[o["rm"] <= oct_index(v) + 12].copy()
    rt = set(V[v + 1]["retired"]["key"]); op = V[v + 1]["operating"].drop_duplicates("key").set_index("key")["rm"]
    f = []
    for k, rm in zip(d["key"], d["rm"]):
        if k in rt: f.append("retired")
        elif k in op.index: f.append("still operating, later date" if pd.notna(op[k]) and op[k] > rm else ("still operating, no date" if pd.isna(op[k]) else "still operating, same date"))
        else: f.append("other")
    return d.assign(fate=f)

RC = {v: ret_cohort(v) for v in (2024, 2025)}
def ret_share(d):
    tot = float(d["SMW"].sum()); x = float(d.loc[d["fate"] == "retired", "SMW"].sum())
    return (x / tot if tot else None), tot
pool = pd.concat(RC.values())
nat_rate, nat_basis = ret_share(pool)
RET_RATE = {}
for r in REGIONS:
    x, b = ret_share(pool[pool["region"] == r])
    RET_RATE[r] = (x, b, "region") if b >= RT["min_pooled_mw"] else (nat_rate, nat_basis, "national")
ret_out = {"cohorts": {}, "rate_used": {r: {"rate": r4(x), "basis_mw": r1(b), "from": f} for r, (x, b, f) in RET_RATE.items()},
           "national_rate": r4(nat_rate), "national_basis_mw": r1(nat_basis)}
for v, d in RC.items():
    fs = sorted(set(d["fate"]))
    ret_out["cohorts"][f"due_12m_{v}_list"] = {
        "about": f"Operating units on the October {v} list with a planned retirement by October {v + 1}; fate on the October {v + 1} list",
        "mw": r1(d["SMW"].sum()), "by_fate_mw": {f: r1(d.loc[d["fate"] == f, "SMW"].sum()) for f in fs},
        "by_region": {r: {f: r1(d.loc[(d["region"] == r) & (d["fate"] == f), "SMW"].sum()) for f in fs} for r in REGIONS}}
    x = V[v + 1]["retired"]; xr = x[(x["xm"] > oct_index(v)) & (x["xm"] <= oct_index(v + 1))]
    ret_out["cohorts"][f"due_12m_{v}_list"]["all_retired_in_window_mw"] = r1(xr["SMW"].sum())
    ret_out["cohorts"][f"due_12m_{v}_list"]["all_retired_in_window_by_region_mw"] = by_region_mw(xr)

# ---------------------------------------------------------------- 5. the October 2026 list
b0 = oct_index(LAST)
P26 = V[LAST]["planned"]
SPAN = {"H1": (None, 12), "H2": (12, 24), "H3": (24, 36), "H4": (36, 48)}
def win26(h):
    lo, hi = SPAN[h]
    return cohort(LAST, lo, hi)

O26 = V[LAST]["operating"]
def planned_ret(h):
    lo, hi = SPAN[h]
    m = O26["rm"] <= b0 + hi
    m &= (O26["rm"] > b0 + lo) if lo is not None else (O26["rm"] > b0 - 1200)
    return O26[m]

def uprates(h):
    lo, hi = SPAN[h]
    up = O26[(O26["up_m"] <= b0 + hi) & (O26["up_m"] > (b0 + lo if lo is not None else b0 - 1200))]
    dn = O26[(O26["dn_m"] <= b0 + hi) & (O26["dn_m"] > (b0 + lo if lo is not None else b0 - 1200))]
    return {r: r1(up.loc[up["region"] == r, "up_mw"].sum() - dn.loc[dn["region"] == r, "dn_mw"].sum()) for r in REGIONS}

DC = {}
for r in REGIONS:
    DC[r] = {y: GRID["regions"][r][y] for y in ("2026", "2027", "2028")}
    DC[r].update({y: GRID["ws19"]["regions"][r][y] for y in ("2029", "2030")})

SC = I["storage_credit"]
pipeline_out, expected_out = {}, {}
for h in ("H1", "H2", "H3", "H4"):
    w = win26(h)
    shared, ded = w[~w["dedicated"]], w[w["dedicated"]]
    pr = planned_ret(h)
    pipeline_out[h] = {
        "window": WIN["names"][h], "dc_year": WIN["dc_year"][h],
        "listed_mw": {r: by_group_mw(w[w["region"] == r]) for r in REGIONS},
        "listed_total_mw": by_group_mw(w),
        "firm_by_status_mw": {s: r1(shared.loc[shared["group"].isin(FIRM) & (shared["scls"] == s), "SMW"].sum()) for s in SCLS},
        "firm_by_group_and_status_mw": {g: {s: r1(shared.loc[(shared["group"] == g) & (shared["scls"] == s), "SMW"].sum()) for s in SCLS} for g in FIRM},
        "storage_by_status_mw": {s: r1(shared.loc[(shared["group"] == "storage") & (shared["scls"] == s), "SMW"].sum()) for s in SCLS},
        "firm_dedicated_mw": by_region_mw(ded),
        "firm_dedicated_projects": int(ded["key"].str.split("|").str[0].nunique()),
        "serc_florida_firm_mw": r1(shared.loc[(shared["region"] == "SERC") & shared["florida"] & shared["group"].isin(FIRM), "SMW"].sum()),
        "planned_retirements_mw": by_region_mw(pr),
        "net_uprates_mw": uprates(h),
    }
    if h not in H:
        continue
    ex = {}
    for r in REGIONS:
        d = shared[shared["region"] == r]
        def exp(groups):
            t = 0.0
            for g in groups:
                for s in SCLS:
                    t += float(d.loc[(d["group"] == g) & (d["scls"] == s), "SMW"].sum()) * RATES[h][g][s][0]
            return t
        firm_l = float(d.loc[d["group"].isin(FIRM), "SMW"].sum())
        firm_b = float(d.loc[d["group"].isin(FIRM) & d["scls"].isin(["build_late", "build_early"]), "SMW"].sum())
        sto_l = float(d.loc[d["group"] == "storage", "SMW"].sum())
        firm_e, sto_e = exp(FIRM), exp(["storage"])
        ret_p = float(pr.loc[pr["region"] == r, "SMW"].sum()); ret_e = ret_p * RET_RATE[r][0]
        add = {k: firm_e + c * sto_e - ret_e for k, c in (("low", SC["low"]), ("central", SC["central"]), ("high", SC["high"]))}
        y = WIN["dc_year"][h]; p10, p50, p90 = DC[r][y]
        ex[r] = {"firm_listed_mw": k1(firm_l), "firm_building_mw": k1(firm_b), "firm_expected_mw": k1(firm_e),
                 "storage_listed_mw": k1(sto_l), "storage_expected_mw": k1(sto_e),
                 "solar_wind_listed_mw": k1(d.loc[d["group"].isin(["solar", "wind"]), "SMW"].sum()),
                 "retirements_planned_mw": k1(ret_p), "retirements_expected_mw": k1(ret_e),
                 "net_added_mw": {k: k1(v) for k, v in add.items()},
                 "dc_adds_gw": {"p10": p10, "p50": p50, "p90": p90},
                 "net_added_less_dc_p50_mw": r1(add["central"] - p50 * 1000), "net_added_less_dc_p90_mw": r1(add["central"] - p90 * 1000),
                 "firm_expected_to_dc_p50": r4(firm_e / (p50 * 1000))}
    nat = {k: k1(sum(unr(ex[r][k]) for r in REGIONS)) for k in ("firm_listed_mw", "firm_building_mw", "firm_expected_mw", "storage_listed_mw", "storage_expected_mw", "solar_wind_listed_mw", "retirements_planned_mw", "retirements_expected_mw")}
    nat["net_added_mw"] = {k: k1(sum(unr(ex[r]["net_added_mw"][k]) for r in REGIONS)) for k in ("low", "central", "high")}
    nat["dc_adds_p50_gw"] = kr(sum(DC[r][WIN["dc_year"][h]][1] for r in REGIONS), 1)
    nat["dc_adds_p90_sum_gw"] = hround(sum(DC[r][WIN["dc_year"][h]][2] for r in REGIONS), 1)
    ex["US (seven regions)"] = nat
    expected_out[h] = ex

# realized firm and storage by calendar year, from the October 2026 list (pace of the build)
built = {}
for y in (2023, 2024, 2025, 2026):
    o = O26[(O26["om"] >= y * 12) & (O26["om"] <= min(y * 12 + 11, b0))]
    built[str(y) if y < LAST else f"{y} (Jan-Oct)"] = {"firm_by_region_mw": by_region_mw(o, FIRM), "storage_by_region_mw": by_region_mw(o, ["storage"]),
                                                     "total_by_group_mw": by_group_mw(o)}

# ---------------------------------------------------------------- 6. ERCOT cross-check with the GIS report (WP86)
gis_y = GIS["snapshots"]["2026-11"]["gas_by_cod_year"]
pyear = (P26["pm"] // 12).astype("int64")
erc = P26[(P26["region"] == "ERCOT") & P26["group"].str.startswith("gas")]
ercot_out = {}
for y in ("2027", "2028", "2029", "2030"):
    d = erc[pyear[erc.index] == int(y)]
    g = gis_y.get(y, {})
    ercot_out[y] = {"eia_gas_nameplate_mw": r1(d["MW"].sum()), "eia_gas_summer_mw": r1(d["SMW"].sum()),
                    "eia_gas_dedicated_nameplate_mw": r1(d.loc[d["dedicated"], "MW"].sum()),
                    "eia_gas_building_nameplate_mw": r1(d.loc[d["scls"].isin(["build_late", "build_early"]), "MW"].sum()),
                    "gis_gas_all_mw": g.get("all_mw"), "gis_gas_signed_mw": g.get("ia_mw"), "gis_gas_signed_with_security_mw": g.get("ia_fs_mw")}

# ---------------------------------------------------------------- 7. checks
assert all(abs(sum(expected_out[h][r]["firm_expected_mw"] for r in REGIONS) - expected_out[h]["US (seven regions)"]["firm_expected_mw"]) < 1 for h in expected_out)
for wy, w in windows_out.items():
    for g in GROUPS:
        assert abs(w["realized_from_that_list_mw"][g] + w["late_entries_1y_mw"][g] - w["realized_mw"][g]) < 0.5
checks = {
    "sheet_rows_and_mw": {str(v): {k: V[v][k + "_all_rows"] for k in ("operating", "planned", "retired", "canceled")} for v in YEARS},
    "fate_shares_sum_to_one": True,
    "regions_sum_to_us": True,
    "realized_split_adds_up": True,
}

# ---------------------------------------------------------------- 8. summary numbers and the reading
def q(x, nd=1):
    return float(hq(Decimal(str(x)), Decimal(1).scaleb(-nd))) + 0.0  # + 0.0 turns -0.0 into 0.0
def gw(mw, nd=1): return q(mw / 1000.0, nd)
def mwgw(mw):
    """Show small amounts in MW, others in GW."""
    if mw < 0.5: return "none"
    return f"{int(q(mw, 0)):,} MW" if mw < 100 else f"{gw(mw)} GW"
def pc(x): return int(hq(Decimal(str(x * 100)), Decimal(1)))

E1, E2 = expected_out["H1"], expected_out["H2"]
CCG = "gas, combined cycle"
CCW = pipeline_out["H2"]["firm_by_group_and_status_mw"][CCG]["not_started"]
assert rates_out["H2"][CCG]["not_started"]["rate"] == 0 and rates_out["H1"][CCG]["not_started"]["rate"] == 0, "combined-cycle wording assumes a zero rate"
for _h in ("H1", "H2"):
    assert abs(sum(pipeline_out[_h]["firm_by_status_mw"].values()) - expected_out[_h]["US (seven regions)"]["firm_listed_mw"]) < 0.5, _h
US1, US2 = E1["US (seven regions)"], E2["US (seven regions)"]
c12 = pd.concat([COH["due_12m_2024_list"], COH["due_12m_2025_list"]])
firm12 = c12[c12["group"].isin(FIRM)]
ns_firm12 = firm12[firm12["scls"] == "not_started"]
c24 = COH["due_12_24m_2024_list"]
summary = {
    "on_time_share_due_12m": r4(op_share(c12)[0]),
    "on_time_share_due_12m_firm": r4(op_share(firm12)[0]),
    "on_time_share_due_12m_firm_not_started": r4(op_share(ns_firm12)[0]), "firm_not_started_due_12m_mw": r1(ns_firm12["SMW"].sum()),
    "on_time_share_due_12_24m": r4(op_share(c24)[0]),
    "on_time_share_due_12_24m_firm": r4(op_share(c24[c24["group"].isin(FIRM)])[0]),
    "on_time_share_due_12_24m_storage": r4(op_share(c24[c24["group"] == "storage"])[0]),
    "on_time_share_due_12m_storage": r4(op_share(c12[c12["group"] == "storage"])[0]),
    "late_entries_firm_1y_mw": {wy: r1(sum(windows_out[wy]["late_entries_1y_mw"][g] for g in FIRM)) for wy in windows_out},
    "late_entries_firm_2y_mw": r1(sum(windows_out["2026"]["late_entries_2y_mw"][g] for g in FIRM)),
    "realized_firm_mw": {wy: r1(sum(windows_out[wy]["realized_mw"][g] for g in FIRM)) for wy in windows_out},
    "realized_storage_mw": {wy: r1(windows_out[wy]["realized_mw"]["storage"]) for wy in windows_out},
    "retirements_on_time_share": r4(nat_rate), "retirements_basis_mw": r1(nat_basis),
    "pjm_retirements_on_time_share": r4(RET_RATE["PJM"][0]) if RET_RATE["PJM"][2] == "region" else None,
    "firm_listed_by_window_gw": {h: gw(sum(pipeline_out[h]["listed_total_mw"][g] for g in FIRM)) for h in pipeline_out},
    "firm_dedicated_by_window_gw": {h: gw(sum(pipeline_out[h]["firm_dedicated_mw"].values())) for h in pipeline_out},
    "dedicated_projects": max(pipeline_out[h]["firm_dedicated_projects"] for h in pipeline_out),
}
pjm1, pjm2 = E1["PJM"], E2["PJM"]
PJMA = I["context"]["pjm_2028_29_auction"]
if os.path.exists("supply/power_street/inputs/ipp_street.json"):      # one source of truth for PJM's auction facts (WP70)
    _ip = json.load(open("supply/power_street/inputs/ipp_street.json", encoding="utf-8"))["pjm"]["auction_2028_29"]
    assert (_ip["short_mw"], _ip["new_gen_mw"]) == (PJMA["short_of_requirement_mw"], PJMA["new_and_uprated_mw"]), "PJM auction facts differ from ipp_street.json"
EROOM = {y: (GIS["rooms"][y]["drifted"]["reference_now"]["room_mw"], GIS["rooms"][y]["our_new_load_mw"]["p50"]) for y in ("2027", "2028")}

# national range for firm MW expected on time: low = unstarted and approved units at the all-group rates; high = the window ratio (late entries in)
def firm_low(h):
    d = win26(h); d = d[(~d["dedicated"]) & d["group"].isin(FIRM)]
    t = 0.0
    for g in FIRM:
        for s_ in SCLS:
            x = float(d.loc[(d["group"] == g) & (d["scls"] == s_), "SMW"].sum())
            if s_ in ("approved", "not_started"):
                rr, bb = op_share(H[h][H[h]["scls"] == s_])
            else:
                rr = RATES[h][g][s_][0]
            t += x * rr
    return t
ratio = {"H1": (sum(summary["realized_firm_mw"].values())) / sum(sum(windows_out[w]["listed_1y_mw"][g] for g in FIRM) for w in windows_out),
         "H2": unr(windows_out["2026"]["ratio_realized_to_listed_2y"]["firm"])}
firm_range = {}
for h in ("H1", "H2"):
    ways = {"all_group_rates_mw": r1(firm_low(h)), "central_mw": expected_out[h]["US (seven regions)"]["firm_expected_mw"],
            "window_ratio_mw": r1(unr(expected_out[h]["US (seven regions)"]["firm_listed_mw"]) * ratio[h])}
    firm_range[h] = {**ways, "window_ratio": r4(ratio[h]), "low_mw": min(ways.values()), "high_mw": max(ways.values())}
cover = {h: r4(unr(expected_out[h]["US (seven regions)"]["net_added_mw"]["central"]) / (unr(expected_out[h]["US (seven regions)"]["dc_adds_p50_gw"]) * 1000))
         for h in ("H1", "H2")}
summary["firm_expected_range_mw"] = firm_range
summary["net_added_to_dc_p50"] = cover
summary["net_added_storage_credit_range_mw"] = {h: expected_out[h]["US (seven regions)"]["net_added_mw"] for h in ("H1", "H2")}
big = [r for r in REGIONS if expected_out["H1"][r]["dc_adds_gw"]["p50"] >= 0.5]          # leave out regions with a tiny path (NY/NE)
gapc = {r: [gw(expected_out[h][r]["net_added_mw"]["central"]) < expected_out[h][r]["dc_adds_gw"]["p50"] for h in ("H1", "H2")] for r in big}
short = [r for r in big if all(gapc[r])]
over = [r for r in big if not any(gapc[r])]
mixed = [r for r in big if r not in short and r not in over]
nsf = summary["on_time_share_due_12m_firm_not_started"]
reading = [
    f"[F] Firm plants (gas, nuclear and other dispatchable) are a thin slice of what gets built: {gw(summary['realized_firm_mw']['2025'])} GW and {gw(summary['realized_firm_mw']['2026'])} GW in the 12 months to October 2025 and October 2026, against {gw(summary['realized_storage_mw']['2025'])} GW and {gw(summary['realized_storage_mw']['2026'])} GW of storage.",
    f"[F] On-time base rates: {pc(summary['on_time_share_due_12m'])}% of MW due within 12 months was operating by the end of the window, firm {pc(summary['on_time_share_due_12m_firm'])}%; of the {gw(summary['firm_not_started_due_12m_mw'])} GW of firm MW due within 12 months that was still waiting for its regulatory approvals, {'almost none' if nsf < 0.01 else str(pc(nsf)) + '%'} arrived. Due in 12-24 months (one cohort): {pc(summary['on_time_share_due_12_24m'])}% overall, firm {pc(summary['on_time_share_due_12_24m_firm'])}%, storage {pc(summary['on_time_share_due_12_24m_storage'])}%.",
    f"[F] Planned retirements mostly slip: {pc(nat_rate)}% of the MW due to retire within 12 months (October 2024 and 2025 lists) retired on time" + (f"; in PJM {pc(RET_RATE['PJM'][0])}%." if RET_RATE['PJM'][2] == 'region' else "."),
    f"[E] 12 months to October 2027: {gw(US1['firm_listed_mw'])} GW of firm MW listed for the shared grid in our seven regions, {gw(firm_range['H1']['central_mw'])} GW expected on time ({gw(firm_range['H1']['low_mw'])}-{gw(firm_range['H1']['high_mw'])}). With storage at half credit and less the retirements that go ahead, new plants add {gw(US1['net_added_mw']['central'])} GW, {pc(cover['H1'])}% of our {US1['dc_adds_p50_gw']} GW of data-center grid adds at P50 in 2027.",
    f"[E] 12 months to October 2028: {gw(US2['firm_listed_mw'])} GW of firm MW listed for the shared grid (plus {summary['firm_dedicated_by_window_gw']['H2']} GW planned for {summary['dedicated_projects']} named data-center campuses, already in our on-site line), {gw(firm_range['H2']['central_mw'])} GW expected on time ({gw(firm_range['H2']['low_mw'])}-{gw(firm_range['H2']['high_mw'])}); {pc(US2['firm_building_mw'] / US2['firm_listed_mw'])}% of the listed MW is under construction and {pc(pipeline_out['H2']['firm_by_status_mw']['not_started'] / US2['firm_listed_mw'])}% still waits for its regulatory approvals; we expect none of the {gw(CCW)} GW of combined-cycle plant among it by October 2028 (none of the {gw(rates_out['H1'][CCG]['not_started']['basis_mw'])} GW of such MW in our 12-month cohorts arrived, and a combined cycle takes about 24-36 months to build). New plants add {gw(US2['net_added_mw']['central'])} GW net, {pc(cover['H2'])}% of our {US2['dc_adds_p50_gw']} GW at P50 in 2028. At 80% storage credit the cover is {pc(US1['net_added_mw']['high'] / (US1['dc_adds_p50_gw'] * 1000))}% and {pc(US2['net_added_mw']['high'] / (US2['dc_adds_p50_gw'] * 1000))}%.",
    f"[E] PJM: {mwgw(pjm1['firm_listed_mw'])} of firm capacity listed for the shared grid in the 12 months to October 2027 and {mwgw(pjm2['firm_listed_mw'])} in the next 12 months, against {pjm1['dc_adds_gw']['p50']} GW and {pjm2['dc_adds_gw']['p50']} GW of our data-center adds; the other firm units listed in PJM before November 2028 are for one named campus. PJM's own 2028/29 auction counted {gw(PJMA['new_and_uprated_mw'])} GW of new and uprated generation and cleared {gw(PJMA['short_of_requirement_mw'])} GW short of its reliability requirement [F].",
    f"[I] Where new plants fall short of our path in both years ({', '.join(short)}), the gap comes out of existing reserve margins, slower retirements, imports and on-site power. " + (f"{', '.join(over)} cover{'s' if len(over) == 1 else ''} it, mostly on storage. " if over else "") + (f"{', '.join(mixed)} fall{'s' if len(mixed) == 1 else ''} short in one of the two years. " if mixed else "") + f"ERCOT's own list leaves room at its 13.75% reference margin about equal to our P50 load in 2028 ({gw(EROOM['2028'][0])} GW against {gw(EROOM['2028'][1])} GW; WP86), so Texas carries its shortfall on today's margin. PJM has no margin left, which is the PJM hold case on our shock ladder and the plant owners' rent.",
    "[I] No model change: our 2027-2028 path rests on hookup evidence region by region, and the PJM hold case is already on the shock ladder. The list says where power arrives: storage and a little gas in 2027; a gas wave in 2028 led by Texas and MISO, most of it not yet building; PJM gets almost nothing new before late 2028.",
]
res = {
    "about": "US generation pipeline by region from EIA-860M (WP87): on-time base rates for planned units, retirements that went ahead, and the October 2026 list against our data-center grid adds. Totals only.",
    "label": I["label"], "sources": I["sources"],
    "vintages": [{k: v[k] for k in ("vintage", "file", "url")} for v in I["vintages"]],
    "checks": checks, "summary": summary,
    "fate": fate_out, "rates": rates_out, "windows": windows_out, "retirements": ret_out,
    "pipeline_2026": pipeline_out, "expected": expected_out, "built_by_year": built,
    "ercot_cross_check": ercot_out, "storage_credit": SC,
    "basis": {"regions": RG["_basis"], "groups": GR["_basis"], "status": ST["_basis"], "rates": RT["_basis"], "dedicated": I["dc_dedicated"]["_basis"], "windows": WIN["_basis"]},
    "reading": reading, "signposts": I["signposts"],
}
txt = json.dumps(res, indent=1, ensure_ascii=False)
low = txt.lower()
assert not any(t in low for t in TOK), "a plant or owner name token reached the output"
open(out_p, "w", encoding="utf-8").write(txt + "\n")

# ---------------------------------------------------------------- 9. markdown
L = []
A = L.append
A("# US generation pipeline by region from EIA-860M (WP87, 2026-12-19)\n")
A("EIA's monthly generator inventory, October lists for 2024, 2025 and 2026: what arrives on time, what retires, and the October 2026 list against our data-center grid path. Net summer GW. Totals only.\n")
A("## Reading\n")
for x in reading: A(f"- {x}")
A("\n## On-time base rates (share of net summer MW operating by the end of its window)\n")
A("| Cohort | MW | Operating | Later date | Canceled | Not found |")
A("|---|---|---|---|---|---|")
for k, f in fate_out.items():
    s = f["all"]["share"]
    A(f"| {COH_ABOUT[k]} | {hround(f['all']['mw']):,} | {pc(s.get('operating', 0))}% | {pc(s.get('later', 0))}% | {pc(s.get('canceled', 0))}% | {pc(s.get('not_found', 0))}% |")
A("\nRates used for the October 2026 list (share operating by window end):\n")
A("| Group | Status | Due within 12 months | Due in 12-24 months |")
A("|---|---|---|---|")
for g in ("gas, combined cycle", "gas, turbines and engines", "storage", "solar", "wind"):
    for s in SCLS:
        a, b = rates_out["H1"][g][s], rates_out["H2"][g][s]
        A(f"| {g} | {ST['names'][s]} | {pc(a['rate'])}% ({hround(a['basis_mw']):,} MW; {a['from']}) | {pc(b['rate'])}% ({hround(b['basis_mw']):,} MW; {b['from']}) |")
A("\n## Realized against the list, by 12-month window (net summer GW)\n")
A("| Window | Realized, all | Listed a year before | Listed two years before | Realized firm | Firm listed a year before | Firm listed two years before | Late entries, firm (1 year) |")
A("|---|---|---|---|---|---|---|---|")
for wy, w in windows_out.items():
    l2 = gw(sum(w["listed_2y_mw"].values())) if "listed_2y_mw" in w else "n/a"
    f2 = gw(sum(w["listed_2y_mw"][g] for g in FIRM)) if "listed_2y_mw" in w else "n/a"
    A(f"| {w['window']} | {gw(sum(w['realized_mw'].values()))} | {gw(sum(w['listed_1y_mw'].values()))} | {l2} | {gw(sum(w['realized_mw'][g] for g in FIRM))} | {gw(sum(w['listed_1y_mw'][g] for g in FIRM))} | {f2} | {gw(sum(w['late_entries_1y_mw'][g] for g in FIRM))} |")
A("\n## Retirements due within 12 months: share that retired on time\n")
A("| Region | Rate used | Basis MW | From |")
A("|---|---|---|---|")
for r, x in ret_out["rate_used"].items():
    A(f"| {r} | {pc(x['rate'])}% | {x['basis_mw']:,.0f} | {x['from']} |")
for h in ("H1", "H2"):
    A(f"\n## {WIN['names'][h]} against our data-center adds in {WIN['dc_year'][h]} (GW)\n")
    A("| Region | Firm listed | Building | Firm expected | Storage expected | Retirements expected | Net added (storage at 50%) | Data-center adds P50 (P90) | Net added less P50 |")
    A("|---|---|---|---|---|---|---|---|---|")
    for r in REGIONS + ["US (seven regions)"]:
        e = expected_out[h][r]
        if r == "US (seven regions)":
            dc = f"{e['dc_adds_p50_gw']} ({e['dc_adds_p90_sum_gw']}, sum of P90s)"; p50 = e["dc_adds_p50_gw"]
        else:
            dc = f"{e['dc_adds_gw']['p50']} ({e['dc_adds_gw']['p90']})"; p50 = e["dc_adds_gw"]["p50"]
        na = gw(e["net_added_mw"]["central"])
        A(f"| {r} | {gw(e['firm_listed_mw'])} | {gw(e['firm_building_mw'])} | {gw(e['firm_expected_mw'])} | {gw(e['storage_expected_mw'])} | {gw(e['retirements_expected_mw'])} | {na} | {dc} | {q(na - p50)} |")
A("\n## Later windows: listed only (lists three and four years out are incomplete by design)\n")
A("| Region | Firm listed to Oct 2029 window | Storage | Our adds 2029 P50 | Firm listed to Oct 2030 window | Storage | Our adds 2030 P50 |")
A("|---|---|---|---|---|---|---|")
for r in REGIONS:
    a, b = pipeline_out["H3"]["listed_mw"][r], pipeline_out["H4"]["listed_mw"][r]
    A(f"| {r} | {gw(sum(a[g] for g in FIRM) - pipeline_out['H3']['firm_dedicated_mw'][r])} | {gw(a['storage'])} | {DC[r]['2029'][1]} | {gw(sum(b[g] for g in FIRM) - pipeline_out['H4']['firm_dedicated_mw'][r])} | {gw(b['storage'])} | {DC[r]['2030'][1]} |")
A("\n## ERCOT: EIA's list against ERCOT's interconnection report (gas, by year, GW)\n")
A("| Year | EIA gas (nameplate) | of which building | of which for named campuses | GIS gas, signed | GIS gas, signed with financial security | GIS gas, all queued |")
A("|---|---|---|---|---|---|---|")
for y, e in ercot_out.items():
    f = lambda v: gw(v) if v is not None else "n/a"
    A(f"| {y} | {gw(e['eia_gas_nameplate_mw'])} | {gw(e['eia_gas_building_nameplate_mw'])} | {gw(e['eia_gas_dedicated_nameplate_mw'])} | {f(e['gis_gas_signed_mw'])} | {f(e['gis_gas_signed_with_security_mw'])} | {f(e['gis_gas_all_mw'])} |")
A("\n## Comparison basis\n")
A(I["comparison"]["_basis"])
A(f"\nFirm MW expected on time, US (GW): due within 12 months {gw(firm_range['H1']['central_mw'])} ({gw(firm_range['H1']['low_mw'])}-{gw(firm_range['H1']['high_mw'])}); due in 12-24 months {gw(firm_range['H2']['central_mw'])} ({gw(firm_range['H2']['low_mw'])}-{gw(firm_range['H2']['high_mw'])}). The range is the lowest and highest of three counts: our status-weighted rates; unstarted and approved units at the rates for all groups; and listed MW x the measured ratio of realized to listed firm MW ({q(firm_range['H1']['window_ratio'], 2)} one year out, {q(firm_range['H2']['window_ratio'], 2)} two years out, one window), which brings in late entries.")
A("\n## Signposts\n")
for s in I["signposts"]:
    A(f"- {s['what']}: {s['watch']} Toward chips binding: {s['toward_chips']} Toward power binding: {s['toward_power']}")
md = "\n".join(L) + "\n"
assert not any(t in md.lower() for t in TOK)
open(os.path.splitext(out_p)[0] + ".md", "w", encoding="utf-8").write(md)
print("\n".join(reading))
print("H1 US", json.dumps(US1)); print("H2 US", json.dumps(US2))
