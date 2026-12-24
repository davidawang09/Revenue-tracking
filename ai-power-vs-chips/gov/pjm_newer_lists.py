"""PJM's newer supply lists against NERC's 2029-2030 PJM shortfall (WP91, 2026-12-19).

Question: NERC's 2025 LTRA puts PJM 6.1 GW short of its reference margin in summer 2029 on our P50
data-center path, and 15.4 GW short in 2030 (WP88). NERC's table was set on PJM's 2025 data submittal:
its PJM Tier 1 stops growing after 2028, and it leaves out PJM's expedited projects. How much of the
gap do PJM's newer lists close?

Two newer lists:
  1. EIA-860M, October 2026: shared-grid firm units (gas, nuclear, other dispatchable; not the units
     built for named data-center campuses) that PJM plants plan to run from November 2028. Only units
     that are new on EIA's list since October 2025 count as new to NERC's table: units that were on the
     2025 list had earlier dates then, so NERC's Tier 1 may hold them already. NERC's own 2029 Tier 1
     rise (0.19 GW) comes off as well, so nothing is counted twice.
  2. PJM's Expedited Interconnection Track (EIT): four approved requests (2.5 GW of capacity rights,
     all for 31 July 2029). None of the four sites is on EIA's list (checked in scratch; inputs).
Cases for summers 2029 and 2030, on our P50 and P90 paths: NERC as printed; the lists as dated; the
lists at WP87's measured arrival rates for units not yet started; each with WP88's late-retirement
case; and, undated, all of NERC's later PJM Tier 1 (8.3 GW over seven years) by the year.
Outputs keep totals only: no project, plant, developer or county names.

Usage: python3 -I gov/pjm_newer_lists.py gov/inputs/pjm_newer_lists.json gov/out/pjm_newer_lists.json \
           gov/out/nerc_margins.json gov/out/eia_pipeline.json gov/inputs/eia_pipeline.json \
           data/wp87_eia860m [data/wp91_pjm/eit-request-status.xlsx]
The EIA directory holds the October 2024, 2025 and 2026 workbooks named in gov/inputs/eia_pipeline.json.
Writes the JSON and a .md beside it. Feeds no model.
"""
import sys, os, re, json
from decimal import Decimal, ROUND_HALF_UP
import pandas as pd
import os as _os, sys as _sys  # noqa: E401  WP109: one rounding rule for every script
_sys.path.insert(0, _os.path.join(_os.path.dirname(_os.path.abspath(__file__)), "..", "lib"))
from hround import hround, hq  # noqa: E402  (lib/hround.py: round half-up on a tie, as the doc does)

inp_p, out_p, nerc_p, eia_p, eia_inp_p, eia_dir = sys.argv[1:7]
eit_book = sys.argv[7] if len(sys.argv) > 7 else None
I = json.load(open(inp_p, encoding="utf-8"))
N = json.load(open(nerc_p, encoding="utf-8"))
E = json.load(open(eia_p, encoding="utf-8"))
EI = json.load(open(eia_inp_p, encoding="utf-8"))
A30 = json.load(open(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "supply", "power_street", "inputs", "ipp_street.json"),
                     encoding="utf-8"))["pjm"]["auction_2029_30"]   # WP135: the stored result of 22 December 2026

def q(x, nd=1):
    return float(hq(Decimal(str(x)), Decimal(1).scaleb(-nd)))

def gwf(x, nd=1):
    v = q(x, nd)
    s = f"{abs(v):.{nd}f}"
    return ("\u2212" if v < 0 else "") + s

# ---------- 1. EIA-860M October lists: PJM units by planned month ----------
SH, RG, ST, GR = EI["sheets"], EI["regions"], EI["status_classes"], EI["groups"]
FIRM = GR["firm"]
CODE2CLS = {c: k for k in ST["order"] for c in ST[k]}

def scls(s):
    m = re.match(r"\s*\((\w+)\)", s if isinstance(s, str) else "")
    return CODE2CLS.get(m.group(1), "not_started") if m else "not_started"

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

def planned(vintage):
    v = [x for x in EI["vintages"] if x["vintage"] == vintage][0]
    p = os.path.join(eia_dir, v["file"])
    title = str(pd.read_excel(p, sheet_name=SH["planned"], header=None, nrows=1).iloc[0, 0])
    assert v["title_has"] in title, (vintage, title)
    d = pd.read_excel(p, sheet_name=SH["planned"], header=SH["header_row"], dtype={"Plant ID": str, "Generator ID": str})
    d = d[pd.to_numeric(d["Plant ID"], errors="coerce").notna()].copy()
    d["key"] = d["Plant ID"].astype(str).str.strip() + "|" + d["Generator ID"].astype(str).str.strip()
    yy = pd.to_numeric(d["Planned Operation Year"], errors="coerce")
    mm = pd.to_numeric(d["Planned Operation Month"], errors="coerce").fillna(6)
    d["pm"] = yy * 12 + (mm - 1)
    return d

df = planned("2026-10")
df["MW"] = pd.to_numeric(df["Nameplate Capacity (MW)"], errors="coerce")
df = df[df["MW"].notna()].copy()
df["SMW"] = pd.to_numeric(df["Net Summer Capacity (MW)"], errors="coerce").fillna(df["MW"])
df["region"] = [region(a, b) for a, b in zip(df["Balancing Authority Code"], df["Plant State"])]
df = df[df["region"] == "PJM"].copy()
df["group"] = df["Technology"].map(group)
df["scls"] = df["Status"].map(scls)
TOK = [t.lower() for t in EI["dc_dedicated"]["tokens"]]
names = (df["Entity Name"].fillna("").astype(str) + " | " + df["Plant Name"].fillna("").astype(str)).str.lower()
df["dedicated"] = names.map(lambda s: any(t in s for t in TOK)) & df["group"].isin(FIRM)
del names
d25, d24 = planned("2025-10"), planned("2024-10")
pm25 = dict(zip(d25["key"], d25["pm"])); pm24 = dict(zip(d24["key"], d24["pm"]))
del d25, d24
df["on_2025"] = df["key"].map(lambda k: k in pm25)
df.drop(columns=["Entity Name", "Plant Name"], inplace=True)

SM = I["summer_month"]                         # July: a unit dated by July of year y counts for summer y
def mi(y, m): return y * 12 + (m - 1)
lo29 = mi(2028, 11)                            # NERC's PJM Tier 1 is flat after 2028: count from November 2028
firm_sh = df[df["group"].isin(FIRM) & ~df["dedicated"]]
sto_sh = df[df["group"] == "storage"]

def mw(d, lo, hi, new_only=False):
    x = d[(d["pm"] >= lo) & (d["pm"] <= hi)]
    if new_only:
        x = x[~x["on_2025"]]
    return float(x["SMW"].sum())

w3 = firm_sh[(firm_sh["pm"] >= lo29) & (firm_sh["pm"] <= mi(2029, 10))]
h3 = {"firm_shared_mw": float(w3["SMW"].sum()),
      "firm_shared_new_since_2025_mw": float(w3.loc[~w3["on_2025"], "SMW"].sum()),
      "firm_shared_on_2025_list_mw": float(w3.loc[w3["on_2025"], "SMW"].sum()),
      "firm_dedicated_mw": float(df.loc[df["group"].isin(FIRM) & df["dedicated"] & (df["pm"] >= lo29) & (df["pm"] <= mi(2029, 10)), "SMW"].sum()),
      "storage_mw": mw(sto_sh, lo29, mi(2029, 10))}
assert abs(h3["firm_shared_mw"] - I["eia_check"]["pjm_h3_shared_firm_mw"]) < 0.05, h3
assert abs(h3["firm_shared_new_since_2025_mw"] - I["eia_check"]["pjm_h3_new_since_2025_mw"]) < 0.05, h3
h3["firm_shared_by_status_mw"] = {s: hround(float(w3.loc[w3["scls"] == s, "SMW"].sum()), 1) for s in ST["order"]}
h3["firm_shared_by_group_mw"] = {g: hround(float(w3.loc[w3["group"] == g, "SMW"].sum()), 1) for g in FIRM}
slip = w3[w3["on_2025"]].copy()
slip["y25"] = slip["key"].map(pm25) // 12
slip["y24"] = slip["key"].map(lambda k: pm24[k] // 12 if k in pm24 else -1)
slip_dates = {"on_2025_list_by_year_mw": {str(int(k)): hround(float(v), 1) for k, v in slip.groupby("y25")["SMW"].sum().items()},
              "on_2024_list_by_year_mw": {str(int(k)): hround(float(v), 1) for k, v in slip[slip["y24"] > 0].groupby("y24")["SMW"].sum().items()}}
slipped_each_year_mw = float(slip.loc[(slip["y24"] == 2027) & (slip["y25"] == 2028), "SMW"].sum())
firm_by_summer = {"2029": mw(firm_sh, lo29, mi(2029, SM)), "2030_new": mw(firm_sh, mi(2029, SM + 1), mi(2030, SM))}
firm_new_by_summer = {"2029": mw(firm_sh, lo29, mi(2029, SM), True), "2030_new": mw(firm_sh, mi(2029, SM + 1), mi(2030, SM), True)}
firm_after_july_2029 = mw(firm_sh, mi(2029, SM + 1), mi(2029, 10))
sto_new_by_summer = {"2029": mw(sto_sh, lo29, mi(2029, SM), True), "2030_new": mw(sto_sh, mi(2029, SM + 1), mi(2030, SM), True)}
h4 = {"firm_shared_mw": mw(firm_sh, mi(2029, 11), mi(2030, 10)),
      "firm_dedicated_mw": float(df.loc[df["group"].isin(FIRM) & df["dedicated"] & (df["pm"] >= mi(2029, 11)) & (df["pm"] <= mi(2030, 10)), "SMW"].sum())}
not_started_share = h3["firm_shared_by_status_mw"]["not_started"] / h3["firm_shared_mw"] if h3["firm_shared_mw"] else 0.0

# ---------- 2. PJM's expedited track ----------
R = I["eit"]["requests"]
eit_gas = sum(r["mwc_mw"] for r in R if r["fuel"] != "Storage")
eit_sto = sum(r["mwc_mw"] for r in R if r["fuel"] == "Storage")
assert all(r["status"] == "Approved" and r["requested_in_service"] == "2029-07-31" for r in R)
eit_check = None
if eit_book:
    w = pd.read_excel(eit_book, sheet_name=0)
    w.columns = [str(c).strip() for c in w.columns]
    w = w[w["EIT Request Number"].notna()]
    got = {"n": int(len(w)), "mwc": hround(float(pd.to_numeric(w["MWC"]).sum()), 1),
           "storage_mwc": hround(float(pd.to_numeric(w.loc[w["Fuel Type"].astype(str).str.strip() == "Storage", "MWC"]).sum()), 1),
           "isd": sorted(set(pd.to_datetime(w["Requested In service date"]).dt.strftime("%Y-%m-%d")))}
    assert got["n"] == len(R) and abs(got["mwc"] - (eit_gas + eit_sto)) < 0.05 and abs(got["storage_mwc"] - eit_sto) < 0.05 and got["isd"] == ["2029-07-31"], got
    eit_check = "The workbook matches the hand-kept rows (4 requests, 2,526.8 MW of capacity rights, all for 2029-07-31)."
    del w

# ---------- 3. Rates, storage credit, NERC's room ----------
F = E["fate"]
def rate(cohort, kind):
    return F[cohort][kind]["not_started"]["share"].get("operating", 0.0)
r1_firm = rate(I["rates"]["summer_1"]["cohort"], "firm_by_status")
r1_sto = rate(I["rates"]["summer_1"]["cohort"], "storage_by_status")
r2_firm = rate(I["rates"]["summer_2"]["cohort"], "firm_by_status")
r2_sto = rate(I["rates"]["summer_2"]["cohort"], "storage_by_status")
SC = E["storage_credit"]
ret_on_time = E["retirements"]["rate_used"]["PJM"]["rate"]

PJ = N["regions"]["PJM"]["by_year"]
A = N["areas"]["PJM"]
t1 = dict(zip(A["years"], A["tier1_mw"]))
t1_rise = {"2029": t1["2029"] - t1["2028"], "2030": t1["2030"] - t1["2028"]}
assert t1["2030"] == t1["2029"] and t1_rise["2029"] < 500, t1          # NERC's PJM Tier 1 is near flat after 2028
later = [x for x in I["nerc_quotes"] if x["id"] == "pjm_later_tier1"][0]["value_gw"]

def room(y, case, p):
    return PJ[y]["room_on_our_path_gw"][case][p]

f29 = max(firm_new_by_summer["2029"] - t1_rise["2029"], 0.0)
f30 = firm_new_by_summer["2030_new"]
s29, s30 = sto_new_by_summer["2029"], sto_new_by_summer["2030_new"]
def adds(y, mode, credit):
    """GW added to NERC's resources by summer y on the newer lists (net summer / capacity rights)."""
    if y == "2029":
        if mode == "listed":
            return (f29 + eit_gas + (s29 + eit_sto) * credit) / 1000.0
        return ((f29 + eit_gas) * r1_firm + (s29 + eit_sto) * credit * r1_sto) / 1000.0
    if mode == "listed":
        return (f29 + f30 + eit_gas + (s29 + s30 + eit_sto) * credit) / 1000.0
    return ((f29 + eit_gas) * r2_firm + f30 * r1_firm + ((s29 + eit_sto) * r2_sto + s30 * r1_sto) * credit) / 1000.0

TOL = I["about_even_gw"]
def state(x):
    return "short" if x < -TOL else ("about even" if x <= TOL else "room")

CASES = [
    ("nerc", "NERC as printed (WP88)", "F/E", lambda y, p: room(y, "nerc", p)),
    ("listed", "Newer lists as dated: EIA's shared-grid firm units new since October 2025 and PJM's four expedited projects (storage at half credit)", "E", lambda y, p: room(y, "nerc", p) + adds(y, "listed", SC["central"])),
    ("rates", "Newer lists at WP87's arrival rates for units not yet started", "E", lambda y, p: room(y, "nerc", p) + adds(y, "rates", SC["central"])),
    ("listed_retire_late", "Newer lists as dated, and planned retirements a year late (WP88's case)", "E", lambda y, p: room(y, "retire_late", p) + adds(y, "listed", SC["central"])),
    ("rates_retire_late", "Newer lists at the arrival rates, and planned retirements a year late", "E", lambda y, p: room(y, "retire_late", p) + adds(y, "rates", SC["central"])),
    ("all_later_tier1", "Undated upper bound: all of NERC's later PJM Tier 1 (8.3 GW) and the expedited projects by the year", "S", lambda y, p: room(y, "nerc", p) + later + (eit_gas + eit_sto * SC["central"]) / 1000.0),
]
res = {}
for key, name, lab, fn in CASES:
    res[key] = {"name": name, "label": lab, "room_on_our_path_gw": {}, "state": {}}
    for y in I["years"]:
        r50, r90 = fn(y, "p50"), fn(y, "p90")
        res[key]["room_on_our_path_gw"][y] = {"p50": r50, "p90": r90}   # raw: shown text rounds once (WP93); JSON keeps 4 decimals
        res[key]["state"][y] = {"p50": state(r50), "p90": state(r90)}
    res[key]["first_summer_short"] = {p: next((int(y) for y in I["years"] if res[key]["state"][y][p] == "short"), None) for p in ("p50", "p90")}
credit_range = {k: {y: room(y, "nerc", "p50") + adds(y, "listed", SC[k]) for y in I["years"]} for k in ("low", "central", "high")}
with_slipped = {y: room(y, "nerc", "p50") + adds(y, "listed", SC["central"]) + h3["firm_shared_on_2025_list_mw"] / 1000.0 for y in I["years"]}

def r4(o):
    """JSON copy at 4 decimals; every shown number rounds once from the raw value (WP93)."""
    if isinstance(o, dict):
        return {k: r4(v) for k, v in o.items()}
    if isinstance(o, list):
        return [r4(v) for v in o]
    return q(o, 4) if isinstance(o, float) else o

# checks
assert res["nerc"]["first_summer_short"] == {"p50": 2029, "p90": 2029}
for key in res:
    for y in I["years"]:
        assert res[key]["room_on_our_path_gw"][y]["p90"] <= res[key]["room_on_our_path_gw"][y]["p50"] + 1e-9
assert res["listed"]["room_on_our_path_gw"]["2029"]["p50"] > res["rates"]["room_on_our_path_gw"]["2029"]["p50"] > res["nerc"]["room_on_our_path_gw"]["2029"]["p50"]
assert all(res[k]["first_summer_short"] == {"p50": 2029, "p90": 2029} for k in res if k != "all_later_tier1"), "re-read: PJM short from 2029 in every dated case"
assert all(res[k]["state"]["2030"]["p50"] == "short" for k in res), "re-read the 2030 sentences"
assert res["all_later_tier1"]["first_summer_short"] == {"p50": 2030, "p90": 2029}, "re-read the upper-bound sentence"
assert max(with_slipped.values()) < -TOL, "re-read: short even with the slipped units"
assert not_started_share > 0.99, "every PJM unit on EIA's 2029 list was not started; re-read the rates basis"
assert firm_after_july_2029 < 0.05, "a 2029-window unit falls after July; re-read the summer basis"
assert slipped_each_year_mw > 0.9 * h3["firm_shared_on_2025_list_mw"], "re-read the slip sentence"

# ---------- 4. Auction note and queue context ----------
new_for_2029_30_gw = (h3["firm_shared_mw"] + eit_gas + eit_sto) / 1000.0
assert abs(q(h3["firm_shared_mw"] / 1000.0, 2) + q((eit_gas + eit_sto) / 1000.0, 2) - q(new_for_2029_30_gw, 2)) < 1e-9
assert abs(q(h3["firm_shared_new_since_2025_mw"] / 1000.0, 2) + q(h3["firm_shared_on_2025_list_mw"] / 1000.0, 2) - q(h3["firm_shared_mw"] / 1000.0, 2)) < 1e-9
QS = I["queue_stats"]
out = {
    "about": "PJM's newer supply lists against NERC's 2029-2030 PJM shortfall on our data-center path (WP91). Totals only.",
    "label": I["label"], "as_of": "2026-12-19",
    "sources": I["sources"],
    "eia_oct_2026_pjm": {
        "h3_window": EI["windows"]["names"]["H3"], "h4_window": EI["windows"]["names"]["H4"],
        "h3": {k: (hround(v, 1) if isinstance(v, float) else v) for k, v in h3.items()},
        "h3_units_on_earlier_lists": slip_dates,
        "h3_slipped_a_year_on_each_list_mw": hround(slipped_each_year_mw, 1),
        "h4": {k: hround(v, 1) for k, v in h4.items()},
        "firm_shared_by_summer_mw": {k: hround(v, 1) for k, v in firm_by_summer.items()},
        "firm_shared_new_since_2025_by_summer_mw": {k: hround(v, 1) for k, v in firm_new_by_summer.items()},
        "storage_new_since_2025_by_summer_mw": {k: hround(v, 1) for k, v in sto_new_by_summer.items()},
        "firm_after_july_2029_mw": hround(firm_after_july_2029, 1),
        "not_started_share_of_h3_shared_firm": hround(not_started_share, 4),
    },
    "nerc_pjm_tier1_mw": t1, "nerc_tier1_rise_after_2028_mw": t1_rise,
    "eit": {"requests": len(R), "gas_mwc_mw": eit_gas, "storage_mwc_mw": eit_sto, "total_mwc_mw": hround(eit_gas + eit_sto, 1),
            "requested_in_service": "2029-07-31", "workbook_check": eit_check, "overlap_with_eia": I["eit"]["overlap_with_eia"]["value"]},
    "rates": {"firm_not_started_12_24m": r1_firm, "storage_not_started_12_24m": r1_sto,
              "firm_not_started_two_years_on": r2_firm, "storage_not_started_two_years_on": r2_sto,
              "storage_credit": SC, "pjm_retirements_on_time": ret_on_time},
    "adds_gw": {y: {"listed": q(adds(y, "listed", SC["central"]), 4), "rates": q(adds(y, "rates", SC["central"]), 4)} for y in I["years"]},
    "cases": r4(res),
    "listed_storage_credit_range_p50_gw": r4(credit_range),
    "listed_with_slipped_units_p50_gw": r4(with_slipped),
    "new_capacity_for_2029_30_gw": q(new_for_2029_30_gw, 4),
    "queue_stats": QS,
    "nerc_later_tier1_gw": later,
}
r29 = {k: res[k]["room_on_our_path_gw"]["2029"]["p50"] for k in res}
r30 = {k: res[k]["room_on_our_path_gw"]["2030"]["p50"] for k in res}
p29 = {k: res[k]["room_on_our_path_gw"]["2029"]["p90"] for k in res}
out["reading"] = [
    f"[I] PJM's newer lists cut NERC's 2029 shortfall on our P50 path from {gwf(-r29['nerc'])} GW to {gwf(-r29['listed'])} GW as dated and {gwf(-r29['rates'])} GW at WP87's arrival rates ({gwf(-r29['listed_retire_late'])}-{gwf(-r29['rates_retire_late'])} GW if planned retirements run a year late; only {ret_on_time:.0%} of PJM's planned retirements came on time, WP87). At P90 the 2029 shortfall falls from {gwf(-p29['nerc'])} GW to {gwf(-p29['listed'])}-{gwf(-p29['rates'])} GW. PJM is still short from summer 2029 in every dated case, at P50 and P90.",
    f"[I] 2030 stays {gwf(-r30['listed'])}-{gwf(-r30['rates'])} GW short on our P50 path; even all of NERC's later PJM Tier 1 (8.3 GW) and the four expedited projects by 2030 leave {gwf(-r30['all_later_tier1'])} GW short. In 2029 the gap on the newer lists ({gwf(-r29['listed_retire_late'])}-{gwf(-r29['rates'])} GW at P50) is of a size that uprates, orders that keep old plants running (WP43) and slower hookups can close; in 2030 ({gwf(-r30['listed'])}-{gwf(-r30['rates'])} GW) it is not.",
    f"[F] Of EIA's {gwf(h3['firm_shared_mw']/1000.0, 2)} GW of PJM shared-grid firm units dated November 2028 to October 2029, {gwf(h3['firm_shared_new_since_2025_mw']/1000.0, 2)} GW is new on the list since October 2025 and {gwf(h3['firm_shared_on_2025_list_mw']/1000.0, 2)} GW was on the October 2024 and 2025 lists ({gwf(slipped_each_year_mw/1000.0, 2)} GW of it moved a year later on each list). None of it was started in October 2026.",
    f"[F/I] The 2029/30 auction (results of 22 December 2026) cleared {gwf(A30['new_gen_mw']/1000.0, 2)} GW of new and uprated plants, against up to {gwf(new_for_2029_30_gw, 2)} GW of new capacity on these lists that could offer ({gwf(h3['firm_shared_mw']/1000.0, 2)} GW of shared-grid firm units on EIA's list and {gwf((eit_gas + eit_sto)/1000.0, 2)} GW of expedited-track capacity rights, most of it batteries). The 2028/29 auction cleared {gwf(A30['new_gen_prior_mw']/1000.0, 1)} GW. WP46's rule opens the plant owners' 2029 rent only if more than about 2 GW of new generation clears: it stays shut. The auction was {gwf(A30['short_mw']/1000.0, 1)} GW short of the reliability requirement.",
    f"[F] PJM's queue on 18 November 2026: {QS['with_agreements']['projects']} projects with signed agreements ({QS['with_agreements']['gw']} GW), of which {QS['with_agreements']['by_fuel_projects']['natural gas']} gas; {QS['under_study']['projects']} in study ({QS['under_study']['gw']} GW), of which {QS['under_study']['by_fuel_projects']['natural gas']} gas. NERC on PJM's later Tier 1 (page 17): many of these projects 'continue to be slowed or stopped' by local opposition, permitting delays, supply chain challenges or financing.",
    "[I] No model change: the call already treats PJM's 2029-2030 shortfall as a risk case (WP46, WP88), not as base. The newer lists make a PJM hold in 2029 less likely and leave 2030 where it was.",
]
out["basis"] = [
    "[E] Room is NERC's: GW of summer peak load at PJM's reference margin, less our data-center load above the data-center growth that NERC's forecast holds (WP88). The newer lists add resources on NERC's installed basis: net summer MW for EIA's units, capacity rights (MWC) for the expedited projects.",
    "[E] EIA units: PJM's shared-grid firm units dated November 2028 or later (NERC's PJM Tier 1 is flat after 2028) that are new on EIA's list since October 2025, less NERC's own 2029 Tier 1 rise (0.19 GW), dated by July for the summer. Units that were on the 2025 list had 2027-2028 dates then and may be in NERC's Tier 1 already; counting them too moves each case by 0.56 GW. Units built for named data-center campuses are left out, as in WP87.",
    "[E] Storage at half credit (30% and 80% tested), as in WP87. Arrival rates for units not yet started, from WP87's cohorts: 64% of firm MW and 21% of storage MW due in 12-24 months ran on time; two years on, 94% and 36%. No cohort measures 24-36 months out.",
    "[S] The upper bound adds NERC's later PJM Tier 1 (8.3 GW of summer capacity over seven years, page 17) in full by the year; NERC gives no dates and says many of these projects are slowed or stopped.",
]
out["signposts"] = [
    f"PJM's detailed report on the 2029/30 auction and its reliability backstop: which new plants cleared ({gwf(A30['new_gen_mw']/1000.0, 2)} GW of new and uprated plants on 22 December 2026, below the WP46 rule of about 2 GW) and what the backstop buys against the shortfall of {gwf(A30['short_mw']/1000.0, 1)} GW.",
    "EIA-860M November 2026 data (23 December 2026), then monthly: PJM's shared-grid firm units for 2029 move from not started to approved or building, or slip past July 2029. On WP87's cohorts, units still not started within 12 months of their date almost never run on time.",
    "PJM's EIT workbook: more requests approved for 2029-2030, or the four listed move their dates.",
    "NERC's 2026 LTRA (about January 2027): PJM's Tier 1 for 2029-2030 with the expedited projects in it.",
]
os.makedirs(os.path.dirname(out_p), exist_ok=True)

# ---------- 5. Markdown ----------
L = ["# PJM's newer supply lists against NERC's 2029-2030 PJM shortfall (WP91, 2026-12-19)", "",
     "NERC's 2025 LTRA (WP88) against two newer lists: EIA-860M (October 2026) and PJM's Expedited Interconnection Track (EIT). Room on our data-center path at PJM's reference margin, GW. Totals only.", "",
     "| Case | Label | Summer 2029, P50 | Summer 2029, P90 | Summer 2030, P50 | Summer 2030, P90 | First summer short, P50 / P90 |",
     "|---|---|--:|--:|--:|--:|---|"]
for key, name, lab, fn in CASES:
    c = res[key]; g = c["room_on_our_path_gw"]; fs = c["first_summer_short"]
    L.append(f"| {name} | {lab} | {gwf(g['2029']['p50'])} | {gwf(g['2029']['p90'])} | {gwf(g['2030']['p50'])} | {gwf(g['2030']['p90'])} | {fs['p50'] or 'none to 2030'} / {fs['p90'] or 'none to 2030'} |")
L += ["", "Storage credit in the as-dated case (P50, 2029 / 2030): " + "; ".join(f"{k} {int(SC[k]*100)}%: {gwf(credit_range[k]['2029'])} / {gwf(credit_range[k]['2030'])} GW" for k in ("low", "central", "high")) + f". With the units that were on the 2025 list counted too: {gwf(with_slipped['2029'])} / {gwf(with_slipped['2030'])} GW.", "",
      "## The newer lists [F]", "",
      f"- EIA-860M, October 2026, PJM: {gwf(h3['firm_shared_mw']/1000.0)} GW of shared-grid firm units (net summer) dated {EI['windows']['names']['H3']}, all not started ({gwf(h3['firm_shared_by_group_mw']['gas, combined cycle']/1000.0)} GW combined cycle, {gwf(h3['firm_shared_by_group_mw']['gas, turbines and engines']/1000.0)} GW turbines and engines, {gwf(h3['firm_shared_by_group_mw']['other firm']/1000.0)} GW other); all dated by July 2029. {gwf(h3['firm_shared_new_since_2025_mw']/1000.0, 2)} GW is new on the list since October 2025; {gwf(h3['firm_shared_on_2025_list_mw']/1000.0, 2)} GW was on the 2024 and 2025 lists ({gwf(slipped_each_year_mw/1000.0, 2)} GW of it dated 2027 on the 2024 list and 2028 on the 2025 list). Units for named campuses: {gwf(h3['firm_dedicated_mw']/1000.0)} GW in that window, {gwf(h4['firm_dedicated_mw']/1000.0)} GW in the next. Shared-grid firm units dated {EI['windows']['names']['H4']}: {gwf(h4['firm_shared_mw']/1000.0, 2)} GW. Storage new since October 2025 and dated by July 2029: {gwf(sto_new_by_summer['2029']/1000.0, 2)} GW.",
      f"- NERC's PJM Tier 1 (cumulative, MW): " + ", ".join(f"{y} {t1[y]:,.0f}" for y in A["years"]) + f". It rises {t1_rise['2029']:,.0f} MW in 2029 and not at all in 2030.",
      f"- PJM's EIT workbook: {len(R)} approved requests, {eit_gas + eit_sto:,.1f} MW of capacity rights ({eit_gas:,.1f} MW gas; {eit_sto:,.0f} MW batteries in three requests), all for 31 July 2029; applied July-August 2026, accepted September-October 2026. None of the four sites is on EIA's list. " + (eit_check or "Workbook not re-read in this run."),
      f"- PJM's queue on {QS['as_of']}: {QS['with_agreements']['projects']} projects with signed agreements ({QS['with_agreements']['gw']} GW; {QS['with_agreements']['by_fuel_projects']['natural gas']} gas, {QS['with_agreements']['by_fuel_projects']['solar']} solar, {QS['with_agreements']['by_fuel_projects']['storage']} storage); {QS['under_study']['projects']} in study ({QS['under_study']['gw']} GW; {QS['under_study']['by_fuel_projects']['natural gas']} gas, {QS['under_study']['by_fuel_projects']['storage']} storage).",
      "- NERC (page 17): since its 2025 data submittal, PJM projected 8.3 GW more Tier 1 summer capacity over seven years; many of these projects continue to be slowed or stopped. The Reliability Resource Initiative attracted 11,000 MW of nameplate (page 17); its projects were not far enough along to include (page 8).",
      "", "## Rates and credit [E]", "",
      f"- Not started, due in 12-24 months, on time: firm {r1_firm:.1%}, storage {r1_sto:.1%}. Due within 12 months, operating two years on: firm {r2_firm:.1%}, storage {r2_sto:.1%}. Storage credit {int(SC['central']*100)}% ({int(SC['low']*100)}-{int(SC['high']*100)}%). PJM's planned retirements on time: {ret_on_time:.1%}.",
      f"- Added to NERC's resources (GW; as dated / at the rates): 2029 {gwf(adds('2029', 'listed', SC['central']), 2)} / {gwf(adds('2029', 'rates', SC['central']), 2)}; 2030 {gwf(adds('2030', 'listed', SC['central']), 2)} / {gwf(adds('2030', 'rates', SC['central']), 2)}.",
      "", "## Reading", ""] + [f"- {r}" for r in out["reading"]] + ["", "## Bases", ""] + [f"- {b}" for b in out["basis"]] + ["", "## Signposts", ""] + [f"- {s}" for s in out["signposts"]]
md = "\n".join(L) + "\n"
txt = json.dumps(out, ensure_ascii=False).lower() + md.lower()
assert not any(t in txt for t in TOK), "a name token reached the outputs"
json.dump(out, open(out_p, "w", encoding="utf-8"), indent=1, ensure_ascii=False)
open(os.path.splitext(out_p)[0] + ".md", "w", encoding="utf-8").write(md)
print(json.dumps({k: {"2029": out["cases"][k]["room_on_our_path_gw"]["2029"], "2030": out["cases"][k]["room_on_our_path_gw"]["2030"], "first": res[k]["first_summer_short"]} for k in res}))
print("adds", out["adds_gw"], "new_for_2029_30", out["new_capacity_for_2029_30_gw"], "with_slipped", with_slipped, "eit_check", bool(eit_check))
