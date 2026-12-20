"""Units held open by DOE's emergency orders against NERC's 2029-2030 room (WP101, 2026-12-19).

Question: DOE's Federal Power Act 202(c) emergency orders keep coal and oil-gas units available past their
retirement dates (three more on 19 December 2026: a new order for one Minnesota unit and renewals for two Indiana
plants and one Colorado unit). NERC says it leaves the units under these orders out of its anticipated resources
(2026 Summer Reliability Assessment; 2026-2027 Winter Reliability Assessment), and its long-term table drops units
with formal retirement notices. How much room would the held units add to MISO, PJM and SPP in summers 2029-2030
on our data-center path if the orders keep running, and how much would a full stop to retirements add?

Cases on WP91's (PJM) and WP92's (MISO, SPP) newer lists: as dated; at WP87's arrival rates; each with the held
units kept, net of new units at the same plants [S]; and, as an upper bound, no retirements after summer 2026
(NERC's existing-certain capacity held at its 2026 level, plus the held units dated before summer 2026) [S].
Outputs keep totals only: no plant, owner or county names.

Usage: python3 -I gov/doe_held_units.py gov/inputs/doe_held_units.json gov/out/doe_held_units.json \
           gov/out/nerc_margins.json gov/out/pjm_newer_lists.json gov/out/miso_spp_newer_lists.json \
           gov/inputs/eia_pipeline.json data/wp87_eia860m [data/nerc_ltra_20261218 [data/wp101_sweep]]
The EIA directory holds the October 2025 and 2026 workbooks named in gov/inputs/eia_pipeline.json. With the NERC
directory, each NERC quote and each Table 5 value is checked against its page (needs pdftotext); with the DOE
directory, each DOE quote is checked against its saved page. Writes the JSON and a .md beside it. Feeds no model.
"""
import sys, os, re, json, html, subprocess
from decimal import Decimal, ROUND_HALF_UP
import pandas as pd
import os as _os, sys as _sys  # noqa: E401  WP109: one rounding rule for every script
_sys.path.insert(0, _os.path.join(_os.path.dirname(_os.path.abspath(__file__)), "..", "lib"))
from hround import hround, hq  # noqa: E402  (lib/hround.py: round half-up on a tie, as the doc does)

inp_p, out_p, nerc_p, pjm_p, ms_p, eia_inp_p, eia_dir = sys.argv[1:8]
nerc_dir = sys.argv[8] if len(sys.argv) > 8 else None
doe_dir = sys.argv[9] if len(sys.argv) > 9 else None
I = json.load(open(inp_p, encoding="utf-8"))
N = json.load(open(nerc_p, encoding="utf-8"))
P = json.load(open(pjm_p, encoding="utf-8"))
MS = json.load(open(ms_p, encoding="utf-8"))
EI = json.load(open(eia_inp_p, encoding="utf-8"))
TOL = 1e-9


def q(x, nd=1):
    return float(hq(Decimal(repr(float(x))), Decimal(1).scaleb(-nd)))


def gwf(x, nd=1):
    v = q(x, nd)
    return ("\u2212" if v < 0 else "") + f"{abs(v):.{nd}f}"


def norm(s):
    return re.sub(r"\s+", " ", s).strip()


# ---------- 0. NERC's and DOE's text, checked against the local copies ----------
nerc_checked = False
if nerc_dir:
    pages = {}
    for f in I["nerc_quotes"]:
        d = f["doc"]
        if d not in pages:
            pdf = os.path.join(nerc_dir, I["sources"][d]["local"])
            pages[d] = subprocess.run(["pdftotext", pdf, "-"], capture_output=True, text=True, check=True).stdout.split("\f")
        assert norm(f["quote"]) in norm(pages[d][f["page"] - 1]), ("a NERC quote is not on its page", f["id"], f["page"])
    if "nerc_wra_2026_2027" not in pages:
        pages["nerc_wra_2026_2027"] = subprocess.run(["pdftotext", os.path.join(nerc_dir, I["sources"]["nerc_wra_2026_2027"]["local"]), "-"],
                                                     capture_output=True, text=True, check=True).stdout.split("\f")
    t5 = norm(pages["nerc_wra_2026_2027"][16 - 1])
    for o in I["orders"]:
        if o["nerc_row"]:
            for v in (f"{o['nerc_row']['nameplate_mw']:,}", f"{o['nerc_row']['winter_mw']:,}", o["nerc_row"]["expires"]):
                assert v in t5, ("a Table 5 value is not on its page", o["id"], v)
    nerc_checked = True
    del pages
doe_checked = False
if doe_dir:
    txt = {}
    for f in I["doe_quotes"]:
        if f["page"] not in txt:
            s = open(os.path.join(doe_dir, f["page"]), encoding="utf-8", errors="replace").read()
            s = re.sub(r"(?s)<script.*?</script>|<style.*?</style>", " ", s)
            txt[f["page"]] = norm(html.unescape(re.sub(r"<[^>]+>", " ", s)))
        assert norm(f["quote"]) in txt[f["page"]], ("a DOE quote is not on its page", f["id"])
    doe_checked = True
    del txt
DQ = {f["id"]: f["quote"] for f in I["doe_quotes"]}

# ---------- 1. EIA-860M: the held units, their dates, and new units at the same plants ----------
SH, RG = EI["sheets"], EI["regions"]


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


def sheet(vintage, name):
    v = [x for x in EI["vintages"] if x["vintage"] == vintage][0]
    d = pd.read_excel(os.path.join(eia_dir, v["file"]), sheet_name=SH[name], header=SH["header_row"], dtype={"Plant ID": str, "Generator ID": str})
    d = d[pd.to_numeric(d["Plant ID"], errors="coerce").notna()].copy()
    d["pid"] = d["Plant ID"].astype(str).str.strip()
    d["gid"] = d["Generator ID"].astype(str).str.strip()
    d["key"] = d["pid"] + "|" + d["gid"]
    d["MW"] = pd.to_numeric(d["Nameplate Capacity (MW)"], errors="coerce")
    d["SMW"] = pd.to_numeric(d["Net Summer Capacity (MW)"], errors="coerce").fillna(d["MW"])
    d["WMW"] = pd.to_numeric(d["Net Winter Capacity (MW)"], errors="coerce").fillna(d["SMW"])
    d["region"] = [region(a, b) for a, b in zip(d["Balancing Authority Code"], d["Plant State"])]
    return d


op26, op25 = sheet("2026-10", "operating"), sheet("2025-10", "operating")
for d in (op26, op25):
    d["ry"] = pd.to_numeric(d["Planned Retirement Year"], errors="coerce")
    d["rm"] = pd.to_numeric(d["Planned Retirement Month"], errors="coerce")
HELD_PIDS = {u["plant"] for o in I["orders"] for u in o["units"]}
CUT = I["nerc_era_cutoff"]["year"] * 12 + I["nerc_era_cutoff"]["month"] - 1
EXPECT_REGION = {"MISO": "MISO", "PJM": "PJM", "WECC-Northwest": "WECC", "WECC-Rocky Mountain": "WECC", "SERC-Central": "SERC"}
ORD = {}
for o in I["orders"]:
    keys = [f"{u['plant']}|{g}" for u in o["units"] for g in u["generators"]]
    a, b = op26[op26["key"].isin(keys)], op25[op25["key"].isin(keys)]
    assert len(a) == len(keys) and len(b) == len(keys), ("a held unit is missing from an operating list", o["id"])
    assert set(a["region"]) == {EXPECT_REGION[o["nerc_area"]]}, ("a held unit sits in another region", o["id"], set(a["region"]))
    m26 = a.set_index("key"); m25 = b.set_index("key")
    shift = []; pre = 0.0
    for k in keys:
        y6, n6, y5, n5 = m26.at[k, "ry"], m26.at[k, "rm"], m25.at[k, "ry"], m25.at[k, "rm"]
        if pd.notna(y6) and pd.notna(y5):
            shift.append((float(m26.at[k, "SMW"]), (y6 * 12 + (n6 if pd.notna(n6) else 6)) - (y5 * 12 + (n5 if pd.notna(n5) else 6))))
        if pd.notna(y5) and y5 * 12 + ((n5 if pd.notna(n5) else 6) - 1) < CUT:
            pre += float(m26.at[k, "SMW"])
    ORD[o["id"]] = dict(name=o["name"], region=EXPECT_REGION[o["nerc_area"]], nerc_area=o["nerc_area"], counted=o["counted"], units=len(keys),
                        nameplate_mw=hround(float(a["MW"].sum()), 1), summer_mw=hround(float(a["SMW"].sum()), 1), winter_mw=hround(float(a["WMW"].sum()), 1),
                        dated_before_summer_2026_on_2025_list_mw=hround(pre, 1),
                        listed_retirement_2025=sorted({f"{int(y)}-{int(n):02d}" for y, n in zip(b["ry"], b["rm"]) if pd.notna(y) and pd.notna(n)}),
                        listed_retirement_2026=sorted({f"{int(y)}-{int(n):02d}" for y, n in zip(a["ry"], a["rm"]) if pd.notna(y) and pd.notna(n)}),
                        moved_later_mw=hround(sum(w for w, s in shift if s > 0), 1), moved_months_mw_weighted=hround(sum(w * s for w, s in shift if s > 0) / max(1e-9, sum(w for w, s in shift if s > 0)), 2),
                        since=o["since"], in_force_to=o["in_force_to"], in_force_basis=o["in_force_basis"])
    if o["nerc_row"]:   # EIA's codes match NERC's Table 5 row
        assert abs(ORD[o["id"]]["nameplate_mw"] - o["nerc_row"]["nameplate_mw"]) <= 1.0 and abs(ORD[o["id"]]["winter_mw"] - o["nerc_row"]["winter_mw"]) <= 1.0, ("EIA and NERC differ", o["id"])
# DOE's own figures against EIA's codes
mn = I["orders"][[o["id"] for o in I["orders"]].index("minnesota_miso")]
mn_all = op26[op26["key"].isin([f"{mn['units'][0]['plant']}|{g}" for g in mn["plant_all_coal_generators"]])]
assert "1,703" in DQ["mn_nameplate"] and abs(float(mn_all["MW"].sum()) - 1703.0) <= 2.0, "re-read the Minnesota nameplate"
assert "950" in DQ["in_950"] and ORD["indiana_miso_small"]["nameplate_mw"] + ORD["indiana_miso_large"]["nameplate_mw"] > 950.0, "re-read the Indiana total"
assert "nearly 25 gigawatts" in DQ["doe_25gw"] and "446" in DQ["co_446"] and ORD["colorado_wecc"]["nameplate_mw"] > 446.0, "re-read the Colorado nameplate"

HELD = {}
for r in ("MISO", "PJM", "SPP", "WECC", "SERC"):
    os_ = [v for v in ORD.values() if v["region"] == r and v["counted"]]
    HELD[r] = dict(orders=len(os_), units=sum(v["units"] for v in os_), summer_mw=hround(sum(v["summer_mw"] for v in os_), 1),
                   dated_before_summer_2026_mw=hround(sum(v["dated_before_summer_2026_on_2025_list_mw"] for v in os_), 1),
                   moved_later_mw=hround(sum(v["moved_later_mw"] for v in os_), 1))
EC = I["eia_check"]
for r, k in (("MISO", "miso_held_summer_mw"), ("PJM", "pjm_held_summer_mw"), ("WECC", "wecc_held_summer_mw")):
    assert abs(HELD[r]["summer_mw"] - EC[k]) <= EC["tolerance_mw"], ("re-read the held total", r, HELD[r]["summer_mw"])
assert HELD["SPP"]["summer_mw"] == 0.0, "SPP holds no unit under an order on EIA's codes"

# MISO's coal dated to retire in 2026 on the October 2026 list, and the held share of it
c26 = op26[op26["Technology"].fillna("").astype(str).str.contains("Coal") & (op26["region"] == "MISO") & (op26["ry"] == 2026)]
miso_coal_2026_mw = float(c26["SMW"].sum())
miso_coal_2026_held_mw = float(c26.loc[c26["pid"].isin(HELD_PIDS), "SMW"].sum())
miso_coal_by_year = {str(int(y)): hround(float(v), 1) for y, v in op26[op26["Technology"].fillna("").astype(str).str.contains("Coal") & (op26["region"] == "MISO")].groupby("ry")["SMW"].sum().items() if 2026 <= y <= 2030}
assert miso_coal_2026_held_mw / miso_coal_2026_mw > 0.99, "re-read: the held units are all of MISO's coal dated to retire in 2026"

# new firm units at the held plants (shared grid, new since October 2025, dated by July 2030)
pl26, pl25 = sheet("2026-10", "planned"), sheet("2025-10", "planned")
TOK = [t.lower() for t in EI["dc_dedicated"]["tokens"]]
names = (pl26["Entity Name"].fillna("").astype(str) + " | " + pl26["Plant Name"].fillna("").astype(str)).str.lower()
pl26["dedicated"] = names.map(lambda s: any(t in s for t in TOK))
del names
FIRM_TECH = ("Natural Gas", "Nuclear", "Coal", "Petroleum", "Wood", "Geothermal", "Landfill", "Other Gases", "Other Waste", "Municipal")
pl26["firm"] = pl26["Technology"].fillna("").astype(str).map(lambda t: any(x in t for x in FIRM_TECH))
pm = pd.to_numeric(pl26["Planned Operation Year"], errors="coerce") * 12 + pd.to_numeric(pl26["Planned Operation Month"], errors="coerce").fillna(6) - 1
SM = I["summer_month"]
new_same = pl26[pl26["pid"].isin(HELD_PIDS) & ~pl26["key"].isin(set(pl25["key"])) & pl26["firm"] & ~pl26["dedicated"] & (pm <= 2030 * 12 + SM - 1)]
SAME = {r: hround(float(new_same.loc[new_same["region"] == r, "SMW"].sum()), 1) for r in ("MISO", "PJM", "SPP")}
assert abs(SAME["MISO"] - EC["miso_same_plant_new_mw"]) <= EC["tolerance_mw"] and SAME["PJM"] == 0.0 and SAME["SPP"] == 0.0, ("re-read the same-plant units", SAME)
pl26.drop(columns=["Entity Name", "Plant Name"], inplace=True)
op26.drop(columns=["Plant Name"], inplace=True, errors="ignore")
same_plant_date = sorted({f"{int(y)}-{int(n):02d}" for y, n in zip(pd.to_numeric(new_same['Planned Operation Year'], errors='coerce'), pd.to_numeric(new_same['Planned Operation Month'], errors='coerce')) if pd.notna(y) and pd.notna(n)})

# ---------- 2. Room on our path: the held units and the no-retirement bound ----------
YRS = I["years"]; REGS = I["regions"]
NY = {y: N["areas"]["MISO"]["years"].index(y) for y in YRS}
AREA = {}
for r in REGS:
    assert len(N["region_map"][r]) == 1, ("one NERC area per region", r)
    a = N["areas"][N["region_map"][r][0]]
    ex = [e - t for e, t in zip(a["existing_certain_and_transfers_mw"], a["net_firm_transfers_mw"])]
    AREA[r] = dict(area=N["region_map"][r][0], ex=ex, rml=a["reference_margin"])
BASE = {"MISO": MS["cases"]["MISO"], "SPP": MS["cases"]["SPP"], "PJM": P["cases"]}
for r in REGS:
    for k in ("nerc", "listed", "rates"):
        assert k in BASE[r], (r, k)
DROP = {r: {y: AREA[r]["ex"][0] - AREA[r]["ex"][NY[y]] for y in YRS} for r in REGS}
assert all(DROP[r][y] >= 0.0 for r in REGS for y in YRS), "existing-certain capacity rises in a case year: re-read the bound"


def held_room(r, y):
    j = NY[y]
    return (HELD[r]["summer_mw"] - SAME[r]) / (1.0 + AREA[r]["rml"][j]) / 1000.0


def noret_room(r, y):
    j = NY[y]
    return (DROP[r][y] + HELD[r]["dated_before_summer_2026_mw"]) / (1.0 + AREA[r]["rml"][j]) / 1000.0


def base(r, k, y, p):
    return BASE[r][k]["room_on_our_path_gw"][y][p]


CASES = [
    ("nerc", "NERC as printed (WP88)", "F/E", lambda r, y, p: base(r, "nerc", y, p)),
    ("as_dated", "Newer lists as dated (WP91, WP92)", "E", lambda r, y, p: base(r, "listed", y, p)),
    ("at_rates", "Newer lists at WP87's arrival rates (WP91, WP92)", "E", lambda r, y, p: base(r, "rates", y, p)),
    ("as_dated_held", "As dated, units under DOE orders kept (net of new units at the same plants)", "S", lambda r, y, p: base(r, "listed", y, p) + held_room(r, y)),
    ("at_rates_held", "At the rates, units under DOE orders kept", "S", lambda r, y, p: base(r, "rates", y, p) + held_room(r, y)),
    ("as_dated_no_retire", "As dated, no retirements after summer 2026 (upper bound)", "S", lambda r, y, p: base(r, "listed", y, p) + noret_room(r, y)),
]
RAW = {r: {k: {y: {p: fn(r, y, p) for p in ("p50", "p90")} for y in YRS} for k, _, _, fn in CASES} for r in REGS}
ADD = {r: {y: {"held_gw": held_room(r, y), "no_retire_gw": noret_room(r, y)} for y in YRS} for r in REGS}

# checks behind the reading
m90 = RAW["MISO"]["as_dated_held"]["2030"]["p90"]
assert RAW["MISO"]["as_dated"]["2030"]["p90"] < -1.0 and abs(m90) < 0.5, ("re-read: the held units about close MISO's 2030 P90 gap as dated", m90)
assert RAW["MISO"]["at_rates_held"]["2030"]["p90"] < -1.0, "re-read: at the rates MISO stays short at P90 in 2030"
assert all(RAW["PJM"][k]["2030"]["p50"] < -5.0 for k in ("as_dated_held", "at_rates_held", "as_dated_no_retire")), "re-read: PJM stays short in 2030"
assert DROP["MISO"]["2030"] / 1000.0 > 10.0 and DROP["PJM"]["2030"] / 1000.0 < 2.5 and DROP["SPP"]["2030"] / 1000.0 < 0.5, "re-read the drop sentence"
assert all(RAW["SPP"][k][y][p] > 0 for k in ("as_dated", "at_rates") for y in YRS for p in ("p50", "p90")), "re-read: SPP has room"
assert RAW["PJM"]["as_dated_no_retire"]["2030"]["p50"] < RAW["MISO"]["as_dated"]["2030"]["p90"], "re-read: PJM's gap is wider than MISO's worst dated case"
for r in REGS:                                       # the shown add is the difference of the shown values
    for y in YRS:
        for p in ("p50", "p90"):
            assert RAW[r]["as_dated_held"][y][p] >= RAW[r]["as_dated"][y][p] - TOL and RAW[r]["as_dated_no_retire"][y][p] >= RAW[r]["as_dated_held"][y][p] - TOL, (r, y, p)

# ---------- 3. Output ----------
def r4(x):
    return hround(float(x), 4)


res = {r: {k: {"name": nm, "label": lab, "room_on_our_path_gw": {y: {p: r4(RAW[r][k][y][p]) for p in ("p50", "p90")} for y in YRS}} for k, nm, lab, _ in CASES} for r in REGS}
held_total = sum(HELD[r]["summer_mw"] for r in HELD) / 1000.0
miso_ex26, miso_ex30 = AREA["MISO"]["ex"][0] / 1000.0, AREA["MISO"]["ex"][NY["2030"]] / 1000.0
out = {
    "about": "Units held open by DOE's 202(c) emergency orders against NERC's 2029-2030 room on our data-center path (WP101). Totals only; no plant, owner or county names.",
    "label": I["label"], "as_of": "2026-12-19",
    "sources": I["sources"],
    "nerc_text_checked_against_pdf": nerc_checked, "doe_text_checked_against_pages": doe_checked,
    "nerc_quotes": I["nerc_quotes"], "doe_quotes": I["doe_quotes"],
    "orders": ORD,
    "held_by_region": HELD,
    "held_total_summer_gw": hround(held_total, 4),
    "miso_coal_dated_2026_on_oct_2026_list_mw": hround(miso_coal_2026_mw, 1),
    "miso_coal_dated_2026_held_share": hround(miso_coal_2026_held_mw / miso_coal_2026_mw, 4),
    "miso_coal_listed_to_retire_by_year_mw": miso_coal_by_year,
    "same_plant_new_firm_mw": SAME, "same_plant_new_firm_dates": same_plant_date,
    "nerc_existing_certain_drop_since_2026_mw": {r: {y: hround(DROP[r][y], 0) for y in YRS} for r in REGS},
    "nerc_area": {r: {"area": AREA[r]["area"], "reference_margin": {y: AREA[r]["rml"][NY[y]] for y in YRS}} for r in REGS},
    "adds_gw": {r: {y: {k: r4(v) for k, v in ADD[r][y].items()} for y in YRS} for r in REGS},
    "cases": res,
}
o_in = ORD["indiana_miso_small"]; o_mi = ORD["michigan_miso"]
out["reading"] = [
    f"[F] DOE's three orders of 19 December 2026 keep {gwf((ORD['minnesota_miso']['summer_mw'] + o_in['summer_mw'] + ORD['indiana_miso_large']['summer_mw']) / 1000.0, 2)} GW of MISO coal (summer, EIA) and {gwf(ORD['colorado_wecc']['summer_mw'] / 1000.0, 2)} GW in Colorado available into March 2027; the Indiana and Colorado orders renew orders in place since the end of 2025. Adding the orders that NERC lists for Michigan, Pennsylvania and Washington, {gwf(held_total, 2)} GW of summer capacity is held open in all: {gwf(HELD['MISO']['summer_mw'] / 1000.0, 2)} GW in MISO, {gwf(HELD['PJM']['summer_mw'] / 1000.0, 2)} GW in PJM, {gwf(HELD['WECC']['summer_mw'] / 1000.0, 2)} GW in the West, none in SPP.",
    f"[F] The held MISO units are {miso_coal_2026_held_mw / miso_coal_2026_mw:.0%} of the MISO coal that EIA's October 2026 list dates to retire in 2026 ({gwf(miso_coal_2026_mw / 1000.0, 2)} GW). On the October 2025 list, {gwf(HELD['MISO']['moved_later_mw'] / 1000.0, 2)} GW of them had earlier dates (end of 2025 or early 2026); the owners moved the dates to late 2026 as the orders ran on.",
    f"[F] NERC leaves the units under these orders out of its anticipated resources (summer 2026 and winter 2026-2027), and its long-term table counts a retirement once a formal notice is given. So the held units are outside NERC's 2029-2030 room as long as the notices stand [I].",
    f"[S] If the orders keep running to 2030, MISO gains {gwf(ADD['MISO']['2030']['held_gw'])} GW of room on our path (net of {gwf(SAME['MISO'] / 1000.0, 2)} GW of new gas at one of the held plants), which about closes its 2030 P90 gap as dated ({gwf(RAW['MISO']['as_dated']['2030']['p90'])} GW becomes {gwf(m90)} GW); at the arrival rates MISO stays {gwf(-RAW['MISO']['at_rates_held']['2030']['p90'])} GW short at P90. PJM gains {gwf(ADD['PJM']['2030']['held_gw'])} GW if its order was renewed; SPP gains nothing.",
    f"[I] Retirements drive MISO's tightening, not PJM's. NERC's MISO existing-certain capacity falls {gwf(DROP['MISO']['2030'] / 1000.0)} GW from summer 2026 to 2030 ({gwf(miso_ex26)} to {gwf(miso_ex30)} GW); PJM's falls {gwf(DROP['PJM']['2030'] / 1000.0)} GW and SPP's {gwf(DROP['SPP']['2030'] / 1000.0, 2)} GW. With no retirements at all after summer 2026 and the held units kept, PJM is still {gwf(-RAW['PJM']['as_dated_no_retire']['2030']['p50'])} GW short in 2030 at P50 (as dated): PJM's gap is load growth, and orders that keep old plants open cannot close it.",
    "[I] No model number moves and the call is unchanged. The orders add room where our path already has it (MISO at P50, SPP) and leave PJM, the binding region for 2029-2030, short. For the PJM plant owners, the 2029-2030 scarcity does not rest on retirements, so DOE's retirement orders do not weaken it.",
]
out["basis"] = [
    "[E] Room is NERC's: GW of summer peak load at each region's reference margin, less our data-center load above the data-center growth that NERC's forecast holds (WP88), on WP91's (PJM) and WP92's (MISO, SPP) newer lists. A held unit adds its EIA net summer MW, divided by one plus the area's reference margin.",
    f"[E] New units at a held plant are netted out of the held case: {gwf(SAME['MISO'] / 1000.0, 2)} GW of new gas turbines at one held MISO plant (dated {', '.join(same_plant_date)}; approved, not started) may use the held units' grid connection. The 1.52 GW of WP92's new MISO units at plants with coal to retire is the wider form of the same caveat.",
    f"[S] The held case assumes each 90-day order is renewed to summer 2030, past the change of administration in January 2029. The no-retirement bound adds back NERC's whole fall in existing-certain capacity from summer 2026 (retirements and any other drop) and the held units dated before summer 2026 ({gwf(HELD['MISO']['dated_before_summer_2026_mw'] / 1000.0, 2)} GW in MISO, {gwf(HELD['PJM']['dated_before_summer_2026_mw'] / 1000.0, 2)} GW in PJM); it does not net out new units at retiring plants.",
    f"[F] Units are matched on EIA plant and generator codes; nameplate and winter MW agree with NERC's Table 5 within 1 MW for every listed plant, and with DOE's figures (1,703 MW for the Minnesota plant's two units; more than 950 MW in Indiana; more than 446 MW in Colorado).",
    f"[F] Left out: the Tennessee order of 15 December 2026 (WP65), because the air permit lets one of its two units run at a time and EIA's list already dates their retirements to the end of 2028 and 2034. DOE's own figure, nearly 25 GW 'saved from going offline' since January 2025, is wider than the units under orders that NERC leaves out; we count only the latter.",
]
out["signposts"] = [
    "Order renewals: Michigan by 12 February 2027; Indiana by 18 March, Colorado by 24 March and Minnesota by 31 March 2027; Washington by 11 March 2027 (WP65). Renewals through summer 2027 keep the held case live; a lapse or a court ruling against an order moves MISO back to the as-dated rows.",
    "Pennsylvania: NERC lists that order to 20 November 2026; a renewal was not read.",
    "NERC's 2026 Long-Term Reliability Assessment (about January 2027): whether NERC counts units under orders in its long-term table.",
    "EIA-860M each month from 23 December 2026: the held units' planned retirement dates (do the owners move them past 2026 again?).",
]

# ---------- 4. Markdown ----------
L = ["# Units held open by DOE's emergency orders against NERC's 2029-2030 room (WP101, 2026-12-19)", "",
     "Units under DOE's 202(c) orders, which NERC leaves out of its resources, against the room on our data-center path at each region's reference margin (GW). Totals only.", "",
     "## The held units [F]", "",
     "| Order | Region | Units | Summer GW (EIA) | Listed retirement, Oct 2025 list | Listed retirement, Oct 2026 list | Order in force to | Counted |", "|---|---|--:|--:|---|---|---|---|"]
for k, v in ORD.items():
    L.append(f"| {v['name']} | {v['region']} | {v['units']} | {gwf(v['summer_mw'] / 1000.0, 2)} | {', '.join(v['listed_retirement_2025']) or 'no date'} | {', '.join(v['listed_retirement_2026']) or 'no date'} | {v['in_force_to']}; {v['in_force_basis']} | {'yes' if v['counted'] else 'no'} |")
L += ["", f"Held, summer GW: MISO {gwf(HELD['MISO']['summer_mw'] / 1000.0, 2)}, PJM {gwf(HELD['PJM']['summer_mw'] / 1000.0, 2)}, WECC {gwf(HELD['WECC']['summer_mw'] / 1000.0, 2)}, SPP 0.00; total {gwf(held_total, 2)}. "
      f"MISO coal dated to retire in 2026 on the October 2026 list: {gwf(miso_coal_2026_mw / 1000.0, 2)} GW, {miso_coal_2026_held_mw / miso_coal_2026_mw:.0%} of it held. MISO coal listed to retire, summer GW by year: " +
      ", ".join(f"{y} {gwf(v / 1000.0, 2)}" for y, v in miso_coal_by_year.items()) + ".", ""]
for r in REGS:
    L += [f"## {r}", "", "| Case | Label | Summer 2029, P50 | Summer 2029, P90 | Summer 2030, P50 | Summer 2030, P90 |", "|---|---|--:|--:|--:|--:|"]
    for k, nm, lab, _ in CASES:
        g = RAW[r][k]
        L.append(f"| {nm} | {lab} | {gwf(g['2029']['p50'])} | {gwf(g['2029']['p90'])} | {gwf(g['2030']['p50'])} | {gwf(g['2030']['p90'])} |")
    L += ["", f"Adds (GW of room): held units {gwf(ADD[r]['2029']['held_gw'], 2)} (2029) / {gwf(ADD[r]['2030']['held_gw'], 2)} (2030); no-retirement bound {gwf(ADD[r]['2029']['no_retire_gw'], 2)} / {gwf(ADD[r]['2030']['no_retire_gw'], 2)}. "
          f"NERC's {AREA[r]['area']} existing-certain capacity falls {gwf(DROP[r]['2029'] / 1000.0, 2)} GW by 2029 and {gwf(DROP[r]['2030'] / 1000.0, 2)} GW by 2030 from summer 2026.", ""]
L += ["## NERC's and DOE's text", "", "Each quote is checked against its page" + ("" if nerc_checked and doe_checked else " (not re-checked in this run)") + ":", ""]
L += [f"- NERC, {I['sources'][f['doc']]['url'].rsplit('/', 1)[-1]}, PDF p. {f['page']}: \"{f['quote']}\"" for f in I["nerc_quotes"]]
L += [f"- DOE, 19 December 2026 ({'Minnesota' if f['page'] == 'doe_mn.html' else 'Indiana' if f['page'] == 'doe_in.html' else 'Colorado'}): \"{f['quote']}\"" for f in I["doe_quotes"]]
L += ["", "## Reading", ""] + [f"- {x}" for x in out["reading"]] + ["", "## Bases", ""] + [f"- {x}" for x in out["basis"]] + ["", "## Signposts", ""] + [f"- {x}" for x in out["signposts"]]
md = "\n".join(L) + "\n"
BAN = ["campbell", "culley", "schahfer", "sherburne", "sherco", "eddystone", "centralia", "craig", "cumberland", "nipsco", "centerpoint", "xcel",
       "tri-state", "consumers energy", "transalta", "constellation", "trump", "wright", "tva"] + TOK
txt = (json.dumps(out, ensure_ascii=False) + md).lower()
assert not [t for t in BAN if t in txt], ("a name token reached the outputs", [t for t in BAN if t in txt])
os.makedirs(os.path.dirname(out_p), exist_ok=True)
json.dump(out, open(out_p, "w", encoding="utf-8"), indent=1, ensure_ascii=False)
open(os.path.splitext(out_p)[0] + ".md", "w", encoding="utf-8").write(md)
print(json.dumps({r: {k: {y: {p: q(RAW[r][k][y][p], 1) for p in ("p50", "p90")} for y in YRS} for k in RAW[r]} for r in REGS}))
print(json.dumps({"held": HELD, "same": SAME, "drop": {r: DROP[r] for r in REGS}, "miso_2026_held_share": hround(miso_coal_2026_held_mw / miso_coal_2026_mw, 4), "checked": [nerc_checked, doe_checked]}))
