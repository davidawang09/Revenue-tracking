"""MISO's and SPP's expedited projects and EIA's newer list against NERC's 2029-2030 shortfall (WP92, 2026-12-19).

Question: NERC's 2025 LTRA puts MISO 4.3 GW short of its reference margin in summer 2030 on our P50 data-center
path (11.3 GW at P90, and 1.4 GW short in 2029 at P90), and SPP 1.8 GW short in 2030 at P90 (WP88). NERC says
its model leaves out the projects in MISO's Expedited Resource Addition Study (ERAS) and in SPP's Expedited
Resource Adequacy Study (pages 9, 15, 16, 34, 62). How much of the gap does the newer list close?

The newer list: EIA-860M, October 2026. Shared-grid firm units (gas, nuclear, other dispatchable; not the units
built for named data-center campuses) and storage in MISO and SPP that are new on EIA's list since October 2025
(matched on plant and generator codes), dated by July of the summer. NERC collected its data in mid-2025, so these
units are not in its model: NERC says MISO's signed-agreement additions hold only small amounts of gas (page 15),
and SPP's expedited gas, solar and batteries were added to its queue after July 2025 (page 62).
Cases for summers 2029 and 2030, on our P50 and P90 paths: NERC as printed; the newer list as dated; at WP87's
arrival rates by status; at the rates with firm units only; the two dated cases with WP88's late-retirement case;
and NERC's own expedited figures in full (upper bound). Sensitivities: storage credit 30-80%; WP91's overlap rule
(less NERC's own Tier 1 rise after 2028).
Outputs keep totals only: no project, plant, owner or county names.

Usage: python3 -I gov/miso_spp_newer_lists.py gov/inputs/miso_spp_newer_lists.json gov/out/miso_spp_newer_lists.json \
           gov/out/nerc_margins.json gov/out/eia_pipeline.json gov/inputs/eia_pipeline.json data/wp87_eia860m \
           [data/nerc_ltra_20261218/nerc_ltra_2025.pdf]
The EIA directory holds the October 2025 and 2026 workbooks named in gov/inputs/eia_pipeline.json. With the PDF
path, each NERC quote is checked against its page (needs pdftotext). Writes the JSON and a .md beside it. Feeds no model.
"""
import sys, os, re, json, subprocess
from decimal import Decimal, ROUND_HALF_UP
import pandas as pd
import os as _os, sys as _sys  # noqa: E401  WP109: one rounding rule for every script
_sys.path.insert(0, _os.path.join(_os.path.dirname(_os.path.abspath(__file__)), "..", "lib"))
from hround import hround, hq  # noqa: E402  (lib/hround.py: round half-up on a tie, as the doc does)

inp_p, out_p, nerc_p, eia_p, eia_inp_p, eia_dir = sys.argv[1:7]
pdf_p = sys.argv[7] if len(sys.argv) > 7 else None
I = json.load(open(inp_p, encoding="utf-8"))
N = json.load(open(nerc_p, encoding="utf-8"))
E = json.load(open(eia_p, encoding="utf-8"))
EI = json.load(open(eia_inp_p, encoding="utf-8"))


def q(x, nd=1):
    return float(hq(Decimal(str(x)), Decimal(1).scaleb(-nd)))


def gwf(x, nd=1):
    v = q(x, nd)
    s = f"{abs(v):.{nd}f}"
    return ("\u2212" if v < 0 else "") + s


def norm(s):
    return re.sub(r"\s+", " ", s)


# ---------- 0. NERC's quotes, checked against their pages ----------
QT = {f["id"]: f for f in I["nerc_quotes"]}
for f in I["nerc_quotes"]:
    assert "value_gw" not in f or f"{f['value_gw']:g}" in f["quote"], ("a quote's value is not in its quote", f["id"])
quotes_checked = False
if pdf_p:
    pages = subprocess.run(["pdftotext", pdf_p, "-"], capture_output=True, text=True, check=True).stdout.split("\f")
    for f in I["nerc_quotes"]:
        assert norm(f["quote"]) in norm(pages[f["page"] - 1]), ("a quoted fact is not on its page", f["id"], f["page"])
    quotes_checked = True
    del pages

# ---------- 1. EIA-860M October lists: MISO and SPP units ----------
SH, RG, ST, GR = EI["sheets"], EI["regions"], EI["status_classes"], EI["groups"]
FIRM = GR["firm"]
CODE2CLS = {c: k for k in ST["order"] for c in ST[k]}
REGS = list(I["regions"])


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
df = df[df["region"].isin(REGS)].copy()
df["group"] = df["Technology"].map(group)
df["scls"] = df["Status"].map(scls)
TOK = [t.lower() for t in EI["dc_dedicated"]["tokens"]]
names = (df["Entity Name"].fillna("").astype(str) + " | " + df["Plant Name"].fillna("").astype(str)).str.lower()
df["dedicated"] = names.map(lambda s: any(t in s for t in TOK)) & df["group"].isin(FIRM)
del names
k25 = set(planned("2025-10")["key"])
df["new"] = ~df["key"].isin(k25)
df.drop(columns=["Entity Name", "Plant Name"], inplace=True)
v26 = [x for x in EI["vintages"] if x["vintage"] == "2026-10"][0]
op = pd.read_excel(os.path.join(eia_dir, v26["file"]), sheet_name=SH["operating"], header=SH["header_row"], dtype={"Plant ID": str, "Generator ID": str})
op = op[pd.to_numeric(op["Plant ID"], errors="coerce").notna()]
PLANTS_OP = set(op["Plant ID"].astype(str).str.strip())          # plants with units running in October 2026
PLANTS_COAL_RET = set(op.loc[op["Technology"].astype(str).str.contains("Coal") & pd.to_numeric(op["Planned Retirement Year"], errors="coerce").notna(), "Plant ID"].astype(str).str.strip())
del op
df["pid"] = df["Plant ID"].astype(str).str.strip()

SM = I["summer_month"]


def mi(y, m):
    return y * 12 + (m - 1)


LIST_MONTH = mi(2026, 10)                      # the October 2026 list
YRS = I["years"]
F = E["fate"]


def rates_for(cohort):
    out = {}
    for kind in ("firm_by_status", "storage_by_status"):
        out[kind] = {s: (F[cohort][kind][s]["share"].get("operating") if s in F[cohort][kind] else None) for s in ST["order"]}
    return out


R_NEAR = rates_for(I["rates"]["near"]["cohort"])
R_FAR = rates_for(I["rates"]["far"]["cohort"])
for kind in R_NEAR:                            # a status with no measured near rate takes its two-years-on rate
    for s in ST["order"]:
        if R_NEAR[kind][s] is None:
            R_NEAR[kind][s] = R_FAR[kind][s]
assert all(v is not None for t in (R_NEAR, R_FAR) for k in t for v in t[k].values()), "a status has no arrival rate"
SC = E["storage_credit"]

W = {"to_jul_2028": (None, mi(2028, SM)), "aug_2028_to_jul_2029": (mi(2028, SM + 1), mi(2029, SM)),
     "aug_2029_to_jul_2030": (mi(2029, SM + 1), mi(2030, SM)), "after_jul_2030": (mi(2030, SM + 1), None)}
WNAME = {"to_jul_2028": "by July 2028", "aug_2028_to_jul_2029": "August 2028 to July 2029",
         "aug_2029_to_jul_2030": "August 2029 to July 2030", "after_jul_2030": "after July 2030"}


def inwin(d, w):
    lo, hi = W[w]
    m = pd.Series(True, index=d.index)
    if lo is not None: m &= d["pm"] >= lo
    if hi is not None: m &= d["pm"] <= hi
    return d[m]


EIA, RATED_RAW = {}, {}                       # RATED_RAW: rated MW before rounding; the cases add raw parts (round once)
for r in REGS:
    d = df[df["region"] == r]
    firm = d[d["group"].isin(FIRM) & ~d["dedicated"]]
    sto = d[d["group"] == "storage"]
    fn, sn = firm[firm["new"]], sto[sto["new"]]
    e = {"by_window_mw": {}, "listed_mw": {}, "rated_mw": {}, "status_mw": {}}
    RATED_RAW[r] = {}
    for w in W:
        fw, sw = inwin(firm, w), inwin(sto, w)
        e["by_window_mw"][w] = {
            "firm_shared_mw": hround(float(fw["SMW"].sum()), 1),
            "firm_shared_new_mw": hround(float(fw.loc[fw["new"], "SMW"].sum()), 1),
            "firm_shared_new_by_group_mw": {g: hround(float(fw.loc[fw["new"] & (fw["group"] == g), "SMW"].sum()), 1) for g in FIRM},
            "firm_shared_new_by_status_mw": {s: hround(float(fw.loc[fw["new"] & (fw["scls"] == s), "SMW"].sum()), 1) for s in ST["order"]},
            "storage_mw": hround(float(sw["SMW"].sum()), 1),
            "storage_new_mw": hround(float(sw.loc[sw["new"], "SMW"].sum()), 1),
            "solar_new_mw": hround(float(inwin(d[(d["group"] == "solar") & d["new"]], w)["SMW"].sum()), 1)}
    e["firm_dedicated_mw"] = hround(float(d.loc[d["group"].isin(FIRM) & d["dedicated"], "SMW"].sum()), 1)
    f30 = fn[fn["pm"] <= mi(2030, SM)]
    e["new_firm_by_july_2030_at_running_plants_mw"] = hround(float(f30.loc[f30["pid"].isin(PLANTS_OP), "SMW"].sum()), 1)
    e["new_firm_by_july_2030_at_plants_with_coal_to_retire_mw"] = hround(float(f30.loc[f30["pid"].isin(PLANTS_COAL_RET), "SMW"].sum()), 1)
    e["firm_new_overdue_mw"] = hround(float(fn.loc[fn["pm"] <= LIST_MONTH, "SMW"].sum()), 1)
    for y in YRS:
        hi = mi(int(y), SM)
        f_, s_ = fn[fn["pm"] <= hi], sn[sn["pm"] <= hi]
        near = mi(int(y) - 1, SM)                # dated in the 12 months to July of the summer
        def rated(x, kind):
            return float(sum(x["SMW"].iloc[i] * (R_NEAR if x["pm"].iloc[i] > near else R_FAR)[kind][x["scls"].iloc[i]] for i in range(len(x))))
        e["listed_mw"][y] = {"firm": hround(float(f_["SMW"].sum()), 1), "storage": hround(float(s_["SMW"].sum()), 1)}
        RATED_RAW[r][y] = {"firm": rated(f_, "firm_by_status"), "storage": rated(s_, "storage_by_status")}
        e["rated_mw"][y] = {k: hround(v, 1) for k, v in RATED_RAW[r][y].items()}
        e["status_mw"][y] = {s: hround(float(f_.loc[f_["scls"] == s, "SMW"].sum()), 1) for s in ST["order"]}
        assert abs(e["listed_mw"][y]["firm"] - I["eia_check"][r][y]) < 0.05, ("EIA totals moved; re-read the sentences", r, y, e["listed_mw"][y])
    EIA[r] = e
assert all(EIA[r]["firm_dedicated_mw"] == 0.0 for r in REGS), "a campus-dedicated unit is on the MISO or SPP list; re-read"
assert EIA["SPP"]["new_firm_by_july_2030_at_plants_with_coal_to_retire_mw"] < 50.0 and EIA["MISO"]["new_firm_by_july_2030_at_plants_with_coal_to_retire_mw"] > 500.0, "re-read the replacement sentence"

# ---------- 2. NERC's room and the cases ----------
TOL = I["about_even_gw"]


def state(x):
    return "short" if x < -TOL else ("about even" if x <= TOL else "room")


def room(r, y, case, p):
    return N["regions"][r]["by_year"][y]["room_on_our_path_gw"][case][p]


T1 = {}
for r in REGS:
    A = N["areas"][I["regions"][r]["nerc_area"]]
    t1 = dict(zip(A["years"], A["tier1_mw"]))
    T1[r] = {"tier1_mw": t1, "rise_after_2028_mw": {y: t1[y] - t1["2028"] for y in YRS}}


def adds(r, y, mode, credit, storage=True):
    v = RATED_RAW[r][y] if mode == "rates" else EIA[r]["listed_mw"][y]   # listed MW are sums of 1-decimal MW: exact
    return (v["firm"] + (v["storage"] * credit if storage else 0.0)) / 1000.0


XU = I["expedited_upper_bound"]


def expedited(r, y):
    if r == "MISO":
        return XU["MISO"][y]["gw"]
    return XU["SPP"]["gas_gw"] + XU["SPP"]["battery_gw"] * SC["central"]


assert XU["MISO"]["2029"]["gw"] == QT["miso_eras_winter"]["value_gw"] and XU["MISO"]["2030"]["gw"] == QT["miso_eras_2030"]["value_gw"]
assert XU["SPP"]["gas_gw"] == QT["spp_expedited_gas"]["value_gw"] and "1.8 GW nameplate in batteries" in QT["spp_expedited_gas"]["quote"]

CASES = [
    ("nerc", "NERC as printed (WP88)", "F/E", lambda r, y, p: room(r, y, "nerc", p)),
    ("listed", "Newer list as dated: EIA's shared-grid firm units new since October 2025, dated by July of the summer, and new storage at half credit", "E",
     lambda r, y, p: room(r, y, "nerc", p) + adds(r, y, "listed", SC["central"])),
    ("rates", "Newer list at WP87's arrival rates by status", "E", lambda r, y, p: room(r, y, "nerc", p) + adds(r, y, "rates", SC["central"])),
    ("rates_firm_only", "At the arrival rates, firm units only (storage with signed agreements may already be in NERC's Tier 1)", "E",
     lambda r, y, p: room(r, y, "nerc", p) + adds(r, y, "rates", SC["central"], storage=False)),
    ("listed_retire_late", "As dated, and planned retirements a year late (WP88's case)", "E", lambda r, y, p: room(r, y, "retire_late", p) + adds(r, y, "listed", SC["central"])),
    ("rates_retire_late", "At the arrival rates, and planned retirements a year late", "E", lambda r, y, p: room(r, y, "retire_late", p) + adds(r, y, "rates", SC["central"])),
    ("nerc_expedited", "Upper bound: NERC's own figures for the expedited projects, in full by the year", "S", lambda r, y, p: room(r, y, "nerc", p) + expedited(r, y)),
]
NEWER = ("listed", "rates", "rates_firm_only", "listed_retire_late", "rates_retire_late")
res, RAW = {}, {}                            # RAW keeps unrounded values: each shown number is rounded once, from these
for r in REGS:
    res[r], RAW[r] = {}, {}
    for key, name, lab, fn in CASES:
        c = {"name": name, "label": lab, "room_on_our_path_gw": {}, "state": {}}
        RAW[r][key] = {}
        for y in YRS:
            r50, r90 = fn(r, y, "p50"), fn(r, y, "p90")
            RAW[r][key][y] = {"p50": r50, "p90": r90}
            c["room_on_our_path_gw"][y] = {"p50": hround(r50, 4), "p90": hround(r90, 4)}
            c["state"][y] = {"p50": state(r50), "p90": state(r90)}
        c["first_summer_short"] = {p: next((int(y) for y in YRS if c["state"][y][p] == "short"), None) for p in ("p50", "p90")}
        res[r][key] = c
credit_raw = {r: {k: {y: room(r, y, "nerc", "p50") + adds(r, y, "listed", SC[k]) for y in YRS} for k in ("low", "central", "high")} for r in REGS}
overlap_raw = {r: {y: {p: room(r, y, "nerc", p) + max(RATED_RAW[r][y]["firm"] - T1[r]["rise_after_2028_mw"][y], 0.0) / 1000.0 for p in ("p50", "p90")} for y in YRS} for r in REGS}
credit_range = {r: {k: {y: hround(v, 4) for y, v in credit_raw[r][k].items()} for k in credit_raw[r]} for r in REGS}
overlap_rule = {r: {y: {p: hround(v, 4) for p, v in overlap_raw[r][y].items()} for y in YRS} for r in REGS}
breakeven = {r: {y: {p: hround(max(-room(r, y, "nerc", p), 0.0), 2) for p in ("p50", "p90")} for y in YRS} for r in REGS}

# ---------- checks: each one guards a sentence below ----------
for r in REGS:
    for key in res[r]:
        for y in YRS:
            g = RAW[r][key][y]
            assert g["p90"] <= g["p50"] + 1e-9, (r, key, y)
    for y in YRS:
        g = {k: RAW[r][k][y]["p50"] for k in res[r]}
        assert g["listed"] > g["rates"] > g["rates_firm_only"] > g["nerc"], ("re-read the case order", r, y)
assert {r: res[r]["nerc"]["first_summer_short"] for r in REGS} == {"MISO": {"p50": 2030, "p90": 2029}, "SPP": {"p50": None, "p90": 2030}}, "NERC's first short years moved; re-read"
assert all(res["MISO"][k]["first_summer_short"]["p50"] is None for k in NEWER), "re-read: MISO has room to 2030 at P50 on the newer list"
assert all(res["MISO"][k]["first_summer_short"]["p90"] == 2030 for k in ("listed", "rates", "rates_firm_only", "rates_retire_late")), "re-read: MISO short in 2030 at P90"
assert res["MISO"]["listed_retire_late"]["first_summer_short"]["p90"] is None, "re-read the MISO late-retirement sentence"
assert all(res["MISO"][k]["state"]["2029"]["p90"] == "room" for k in NEWER), "re-read: MISO's 2029 P90 gap closes"
assert all(res["SPP"][k]["first_summer_short"] == {"p50": None, "p90": None} for k in NEWER), "re-read: SPP has room to 2030"
assert all(res[r]["nerc_expedited"]["first_summer_short"] == {"p50": None, "p90": None} for r in REGS), "re-read the upper-bound sentence"
assert abs(overlap_raw["MISO"]["2029"]["p50"] - RAW["MISO"]["nerc"]["2029"]["p50"]) < 1e-9, "re-read: WP91's rule adds nothing for MISO in 2029"
assert overlap_raw["MISO"]["2030"]["p50"] < -TOL and overlap_raw["SPP"]["2030"]["p90"] < -TOL, "re-read the overlap-rule sentence"
for r in REGS:                                  # the not-started share of the new firm units dated by July 2030
    st = EIA[r]["status_mw"]["2030"]
    EIA[r]["not_started_share_2030"] = hround(st["not_started"] / sum(st.values()), 4)
assert EIA["MISO"]["not_started_share_2030"] > 0.8 and EIA["SPP"]["not_started_share_2030"] > 0.7, "re-read the not-started sentences"
mw30 = {r: EIA[r]["by_window_mw"] for r in REGS}
for r in REGS:                                  # shown parts add to the shown total (GW, 2 decimals)
    parts = [EIA[r]["by_window_mw"][w]["firm_shared_new_mw"] for w in ("to_jul_2028", "aug_2028_to_jul_2029", "aug_2029_to_jul_2030")]
    assert abs(sum(q(x / 1000.0, 2) for x in parts) - q(EIA[r]["listed_mw"]["2030"]["firm"] / 1000.0, 2)) < 1e-9, ("shown parts do not add", r)

# ---------- 3. Output ----------
def rg(r, k, y, p):
    return RAW[r][k][y][p]


def rng_short(vals):
    """'a-b GW short' text from negative rooms (ascending shortfall)."""
    s = sorted(-v for v in vals)
    return f"{gwf(s[0])}-{gwf(s[-1])}"


def rng_room(vals):
    s = sorted(vals)
    return f"{gwf(s[0])}-{gwf(s[-1])}"


M30 = [rg("MISO", k, "2030", "p50") for k in ("listed", "rates", "rates_firm_only")]
M30_90 = [rg("MISO", k, "2030", "p90") for k in ("listed", "rates", "rates_firm_only")]
M29_90 = [rg("MISO", k, "2029", "p90") for k in ("listed", "rates", "rates_firm_only")]
S30_90 = [rg("SPP", k, "2030", "p90") for k in ("listed", "rates", "rates_firm_only")]
assert all(v > TOL for v in M30 + M29_90 + S30_90) and all(v < -TOL for v in M30_90)
for r in REGS:                                  # "almost all of it is gas"
    b = EIA[r]["by_window_mw"]
    gas = sum(b[w]["firm_shared_new_by_group_mw"][g] for w in ("to_jul_2028", "aug_2028_to_jul_2029", "aug_2029_to_jul_2030") for g in ("gas, combined cycle", "gas, turbines and engines"))
    assert gas / EIA[r]["listed_mw"]["2030"]["firm"] > 0.95, ("re-read: not almost all gas", r)
out = {
    "about": "MISO's and SPP's expedited projects and EIA's newer list against NERC's 2029-2030 shortfall on our data-center path (WP92). Totals only.",
    "label": I["label"], "as_of": "2026-12-19",
    "sources": I["sources"],
    "nerc_quotes_checked_against_pdf": quotes_checked,
    "nerc_quotes": I["nerc_quotes"],
    "eia_oct_2026": {r: {"windows": WNAME, "by_window_mw": EIA[r]["by_window_mw"], "new_firm_dated_by_july_mw": EIA[r]["listed_mw"],
                         "new_firm_at_rates_mw": EIA[r]["rated_mw"], "new_firm_by_status_dated_by_july_mw": EIA[r]["status_mw"],
                         "new_firm_overdue_mw": EIA[r]["firm_new_overdue_mw"], "not_started_share_of_new_firm_by_july_2030": EIA[r]["not_started_share_2030"],
                         "new_firm_by_july_2030_at_running_plants_mw": EIA[r]["new_firm_by_july_2030_at_running_plants_mw"],
                         "new_firm_by_july_2030_at_plants_with_coal_to_retire_mw": EIA[r]["new_firm_by_july_2030_at_plants_with_coal_to_retire_mw"]}
                     for r in REGS},
    "nerc_tier1": T1,
    "rates": {"near": R_NEAR, "far": R_FAR, "storage_credit": SC, "basis": I["rates"]["_basis"]},
    "adds_gw": {r: {y: {"listed": hround(adds(r, y, "listed", SC["central"]), 2), "rates": hround(adds(r, y, "rates", SC["central"]), 2),
                        "rates_firm_only": hround(adds(r, y, "rates", SC["central"], storage=False), 2), "expedited_upper_bound": hround(expedited(r, y), 2)} for y in YRS} for r in REGS},
    "cases": res,
    "breakeven_gw": breakeven,
    "listed_storage_credit_range_p50_gw": credit_range,
    "wp91_overlap_rule_gw": overlap_rule,
}
mx = lambda r, w: EIA[r]["by_window_mw"][w]
x_listed = -rg("MISO", "listed", "2030", "p90")                        # more firm MW (GW) needed, as dated
x_rates = -rg("MISO", "rates", "2030", "p90") / R_NEAR["firm_by_status"]["not_started"]   # at the near not-started rate
assert x_listed > 0 and x_rates > x_listed
out["more_firm_needed_for_miso_2030_p90_gw"] = {"as_dated": hround(x_listed, 4), "at_rates_not_started": hround(x_rates, 4)}
m_new30 = EIA["MISO"]["listed_mw"]["2030"]["firm"] / 1000.0
s_new30 = EIA["SPP"]["listed_mw"]["2030"]["firm"] / 1000.0
out["reading"] = [
    f"[F] NERC leaves the expedited projects out of its 2025 model (page 9). For MISO it says ERAS adds over 20 GW of summer on-peak capacity by summer 2030 and that, if the projects come in as planned, MISO's reserve-margin shortfall goes away (pages 15-16). For SPP, nearly 8 GW of gas, 2.2 GW of solar and 1.8 GW of batteries joined its queue after July 2025 and are not in the 2025 model (page 62).",
    f"[F] EIA's October 2026 list already holds {gwf(m_new30, 2)} GW of MISO shared-grid firm units dated by July 2030 that were not on its list a year earlier ({gwf(mx('MISO', 'aug_2029_to_jul_2030')['firm_shared_new_mw'] / 1000.0, 2)} GW of them dated August 2029 to July 2030), and {gwf(s_new30, 2)} GW in SPP; {EIA['MISO']['not_started_share_2030']:.0%} and {EIA['SPP']['not_started_share_2030']:.0%} of it was not started in October 2026. Almost all of it is gas.",
    f"[I] MISO: with the newer list, 2030 has {rng_room(M30)} GW of room on our P50 path (NERC as printed: {gwf(-rg('MISO', 'nerc', '2030', 'p50'))} GW short), and the 2029 P90 gap ({gwf(-rg('MISO', 'nerc', '2029', 'p90'))} GW) closes. At P90 MISO is still {rng_short(M30_90)} GW short in 2030 (NERC: {gwf(-rg('MISO', 'nerc', '2030', 'p90'))} GW); only NERC's own ERAS figure, in full, leaves room ({gwf(rg('MISO', 'nerc_expedited', '2030', 'p90'))} GW). MISO's first summer short moves from 2030 at P50 and 2029 at P90 to none at P50 and 2030 at P90 (as dated and at the rates).",
    f"[I] SPP: the newer list turns NERC's 2030 P90 shortfall ({gwf(-rg('SPP', 'nerc', '2030', 'p90'))} GW) into {rng_room(S30_90)} GW of room; SPP has room to 2030 at P50 and P90 in every case, in line with NERC's view that SPP's margins stay above its reference level until after 2030 (page 20).",
    f"[I] With WP91, PJM is the one large region still short from 2029 on every list. MISO's 2030 question is whether the new gas arrives on time, not how much is planned: {EIA['MISO']['not_started_share_2030']:.0%} of it was not started in October 2026, and WP87's rates put {R_NEAR['firm_by_status']['not_started']:.0%} of such units on time.",
    "[I] No model change: the model is national, and the call for 2029-2030 already has chips as the limit in most runs. More room in MISO and SPP supports that, and it says where the 2029-2030 build can go when PJM cannot take it.",
]
out["basis"] = [
    "[E] Room is NERC's: GW of summer peak load at each region's reference margin, less our data-center load above the data-center growth that NERC's forecast holds (WP88). The newer list adds net summer MW: firm units in full, storage at the WP87 credit (50%; 30% and 80% tested). Solar and wind are not counted.",
    f"[E] New means not on EIA's October 2025 list (plant and generator codes). NERC collected its data in mid-2025 and says MISO's signed-agreement additions are predominantly solar with only small amounts of gas (page 15), so the new gas is outside its Tier 1. WP91's stricter rule (less NERC's own Tier 1 rise after 2028) leaves MISO's 2029 adds at nothing and MISO {gwf(-overlap_raw['MISO']['2030']['p50'])} GW short in 2030 at P50, and SPP {gwf(-overlap_raw['SPP']['2030']['p90'])} GW short in 2030 at P90.",
    f"[E] Replacements: {gwf(EIA['MISO']['new_firm_by_july_2030_at_plants_with_coal_to_retire_mw'] / 1000.0, 2)} GW of MISO's new firm units dated by July 2030 sit at plants whose coal units are planned to retire (none in SPP). NERC's resources already drop for those retirements, so the units add in the dated cases; in the late-retirement cases both may not run at once, so those cases may overstate MISO by up to that much (MISO's 2030 P90 room as dated with retirements late would be {gwf(rg('MISO', 'listed_retire_late', '2030', 'p90') - EIA['MISO']['new_firm_by_july_2030_at_plants_with_coal_to_retire_mw'] / 1000.0)} GW).",
    f"[E] Arrival rates by status, from WP87's cohorts: a unit dated in the 12 months to July of the summer takes the 12-24 month rate (firm not started {R_NEAR['firm_by_status']['not_started']:.0%}, approved {R_NEAR['firm_by_status']['approved']:.0%}, early construction {R_NEAR['firm_by_status']['build_early']:.0%}; storage not started {R_NEAR['storage_by_status']['not_started']:.0%}); a unit dated earlier takes the two-years-on rate (firm not started {R_FAR['firm_by_status']['not_started']:.0%}). A status with no measured near rate takes its two-years-on rate.",
    "[S] The upper bound adds NERC's own expedited figures in full: MISO 8.6 GW in 2029 (NERC's winter 2028-29 figure) and 20 GW in 2030; SPP 8 GW of gas and 1.8 GW of batteries at half credit by the year (NERC gives no dates).",
]
out["signposts"] = [
    "EIA-860M November 2026 data (23 December 2026), then monthly: MISO's and SPP's new firm units for 2029-2030 move from not started to approved or building, or slip past July of their summer.",
    "NERC's 2026 LTRA (about January 2027): MISO's ERAS projects (input data as of July 2026) and SPP's expedited projects with signed agreements in Tier 1, and MISO's 2030 margin with them.",
    f"MISO's 2030 gap at P90 ({rng_short(M30_90)} GW on the newer list): it closes if about {gwf(x_listed)} GW more firm units dated by July 2030 join EIA's list and arrive as dated ({gwf(x_rates)} GW at the arrival rate for units not yet started), or if NERC's own ERAS figure proves right.",
]
os.makedirs(os.path.dirname(out_p), exist_ok=True)

# ---------- 4. Markdown ----------
L = ["# MISO's and SPP's expedited projects and EIA's newer list against NERC's 2029-2030 shortfall (WP92, 2026-12-19)", "",
     "NERC's 2025 LTRA (WP88) leaves out MISO's ERAS and SPP's expedited projects. EIA-860M (October 2026) units new since October 2025 against it. Room on our data-center path at each region's reference margin, GW. Totals only.", ""]
for r in REGS:
    L += [f"## {r}", "", "| Case | Label | Summer 2029, P50 | Summer 2029, P90 | Summer 2030, P50 | Summer 2030, P90 | First summer short, P50 / P90 |", "|---|---|--:|--:|--:|--:|---|"]
    for key, name, lab, fn in CASES:
        c = res[r][key]; g = RAW[r][key]; fs = c["first_summer_short"]
        L.append(f"| {name} | {lab} | {gwf(g['2029']['p50'])} | {gwf(g['2029']['p90'])} | {gwf(g['2030']['p50'])} | {gwf(g['2030']['p90'])} | {fs['p50'] or 'none to 2030'} / {fs['p90'] or 'none to 2030'} |")
    cr, ov = credit_raw[r], overlap_raw[r]
    L += ["", "Storage credit in the as-dated case (P50, 2029 / 2030): " + "; ".join(f"{k} {int(SC[k] * 100)}%: {gwf(cr[k]['2029'])} / {gwf(cr[k]['2030'])} GW" for k in ("low", "central", "high")) +
          f". WP91's overlap rule (at the rates, firm only, less NERC's Tier 1 rise after 2028), P50 / P90: 2029 {gwf(ov['2029']['p50'])} / {gwf(ov['2029']['p90'])}; 2030 {gwf(ov['2030']['p50'])} / {gwf(ov['2030']['p90'])} GW.", ""]
L += ["## The newer list [F]", ""]
for r in REGS:
    b = EIA[r]["by_window_mw"]
    gsum = {g: sum(b[w]["firm_shared_new_by_group_mw"][g] for w in ("to_jul_2028", "aug_2028_to_jul_2029", "aug_2029_to_jul_2030")) for g in FIRM}
    assert gsum["nuclear"] + gsum["other firm"] < 30.0, ("re-read: 'nearly all the rest gas turbines and engines'", r)
    L.append(f"- {r}, EIA-860M October 2026: shared-grid firm units new since October 2025 (net summer GW) dated {WNAME['to_jul_2028']} {gwf(b['to_jul_2028']['firm_shared_new_mw'] / 1000.0, 2)}, {WNAME['aug_2028_to_jul_2029']} {gwf(b['aug_2028_to_jul_2029']['firm_shared_new_mw'] / 1000.0, 2)}, "
             f"{WNAME['aug_2029_to_jul_2030']} {gwf(b['aug_2029_to_jul_2030']['firm_shared_new_mw'] / 1000.0, 2)} ({gwf(EIA[r]['listed_mw']['2030']['firm'] / 1000.0, 2)} by July 2030, of which "
             f"{gwf(gsum['gas, combined cycle'] / 1000.0, 2)} combined cycle and nearly all the rest gas turbines and engines), and {gwf(b['after_jul_2030']['firm_shared_new_mw'] / 1000.0, 2)} after July 2030. "
             f"All shared-grid firm units on the list in the same windows: {gwf(b['to_jul_2028']['firm_shared_mw'] / 1000.0, 2)}, {gwf(b['aug_2028_to_jul_2029']['firm_shared_mw'] / 1000.0, 2)} and {gwf(b['aug_2029_to_jul_2030']['firm_shared_mw'] / 1000.0, 2)} GW. "
             f"New storage dated by July 2029 / 2030: {gwf(EIA[r]['listed_mw']['2029']['storage'] / 1000.0, 2)} / {gwf(EIA[r]['listed_mw']['2030']['storage'] / 1000.0, 2)} GW; new solar by July 2030 (not counted): {gwf(sum(b[w]['solar_new_mw'] for w in ('to_jul_2028', 'aug_2028_to_jul_2029', 'aug_2029_to_jul_2030')) / 1000.0, 2)} GW. "
             f"Not started: {EIA[r]['not_started_share_2030']:.0%} of the new firm MW dated by July 2030.")
for r in REGS:
    t = T1[r]["tier1_mw"]
    L.append(f"- NERC's {I['regions'][r]['nerc_area']} Tier 1 (cumulative, MW): " + ", ".join(f"{y} {t[y]:,.0f}" for y in sorted(t)) + f". It rises {T1[r]['rise_after_2028_mw']['2029']:,.0f} MW in 2029 and {T1[r]['rise_after_2028_mw']['2030']:,.0f} MW by 2030 from 2028.")
L += ["- NERC's text (each quote checked against its page" + ("" if quotes_checked else "; not re-checked in this run") + "):"]
L += [f"  - p. {f['page']}: \"{f['quote']}\"" for f in I["nerc_quotes"]]
L += ["", "## Adds and break-even [E]", ""]
for r in REGS:
    a = out["adds_gw"][r]
    L.append(f"- {r}, added to NERC's resources (GW; as dated / at the rates / at the rates, firm only / NERC's expedited figure): " +
             "; ".join(f"{y} {gwf(a[y]['listed'], 2)} / {gwf(a[y]['rates'], 2)} / {gwf(a[y]['rates_firm_only'], 2)} / {gwf(a[y]['expedited_upper_bound'], 2)}" for y in YRS) +
             ". GW needed to reach the reference margin on our path (P50 / P90): " + "; ".join(f"{y} {gwf(breakeven[r][y]['p50'], 2)} / {gwf(breakeven[r][y]['p90'], 2)}" for y in YRS) + ".")
L += ["", "## Reading", ""] + [f"- {x}" for x in out["reading"]] + ["", "## Bases", ""] + [f"- {x}" for x in out["basis"]] + ["", "## Signposts", ""] + [f"- {x}" for x in out["signposts"]]
md = "\n".join(L) + "\n"
txt = json.dumps(out, ensure_ascii=False).lower() + md.lower()
assert not any(t in txt for t in TOK), "a name token reached the outputs"
json.dump(out, open(out_p, "w", encoding="utf-8"), indent=1, ensure_ascii=False)
open(os.path.splitext(out_p)[0] + ".md", "w", encoding="utf-8").write(md)
print(json.dumps({r: {k: {y: {p: q(RAW[r][k][y][p], 1) for p in ("p50", "p90")} for y in YRS} | {"first": res[r][k]["first_summer_short"]} for k in res[r]} for r in REGS}))
print("adds", json.dumps(out["adds_gw"]), "overlap", json.dumps(overlap_rule), "quotes_checked", quotes_checked)
