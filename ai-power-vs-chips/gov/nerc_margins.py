#!/usr/bin/env python3
"""Reserve-margin room by region, 2026-2030, from NERC's 2025 Long-Term Reliability Assessment, against our
data-center path (WP88, WORKPLAN row 106; 2026-12-19).

NERC's 2025 LTRA (published 2026-01-29) gives, for each assessment area and year, the net internal demand (peak
demand less demand response), the existing-certain resources with firm transfers, the Tier 1 additions (under
construction or with signed agreements), the anticipated reserve margin and the reference margin level (the area's
own reliability target). The script:

1. Reads every area table ("Demand, Resources, and Reserve Margins") and NERC's summary table (Table 2) from the PDF
   text, and checks NERC's own identity: margin = (existing-certain + Tier 1) / net internal demand - 1. Where the
   printed margins disagree with the rows, the lowest margin sets the resources (the rule in the input).
2. Room at the reference margin, by area and year: surplus = resources - demand x (1 + reference margin); load room =
   surplus / (1 + reference margin), the firm peak load an area can add to NERC's forecast before its margin falls to
   the reference level.
3. Our path: the model's regions (WP27's region map) and our data-center grid adds by region (WS11 for 2026-2028,
   WS19 for 2029-2030; facility GW x the model's peak use, 0.75). By a summer, our new load since summer 2026 is half
   of 2026, all of the years between, and half of the summer's own year. NERC's forecast already holds data-center
   load (the shares in the input); our path replaces it. Room on our path = load room - (our new load - the
   data-center part of NERC's growth). Cases: NERC as printed; Tier 1 late and retirements late at WP87's measured
   rates; both. Bear: half of NERC's growth is data centers.
4. ERCOT: NERC's table counts most new large load as demand response (curtailable at the summer peak). The script
   gives the margin with no large-load curtailment, the curtailment that holds the reference margin on NERC's loads
   and on our data-center path, and WP85's room on ERCOT's own newer lists.
5. PJM: NERC's numbers against PJM's last two capacity auctions (UCAP shortfalls).
6. Hold case [S]: PJM and MISO hold data-center growth from the July their room on our P50 path is gone. The cut runs
   on the gap model's own draws (the code of supply/grid/room_2029_2030.py); the PJM part must give WP46's stored case.

Writes gov/out/nerc_margins.json and .md: totals by area and region only. It changes no model output.
Run after the grid model, sites/nerc_check.py, gov/ercot_gen_forecast.py, gov/eia_pipeline.py and
supply/grid/room_2029_2030.py (about 2 minutes). Needs pdftotext (poppler-utils). Usage:
  python3 -I gov/nerc_margins.py gov/inputs/nerc_margins.json gov/out/nerc_margins.json data/nerc_ltra_20261218/nerc_ltra_2025.pdf
"""
import json, os, re, subprocess, sys, time
from decimal import Decimal, ROUND_HALF_UP
import os as _os, sys as _sys  # noqa: E401  WP109: one rounding rule for every script
_sys.path.insert(0, _os.path.join(_os.path.dirname(_os.path.abspath(__file__)), "..", "lib"))
from hround import hround  # noqa: E402  (lib/hround.py: round half-up on a tie, as the doc does)

HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
def J(p): return json.load(open(os.path.join(ROOT, p), encoding="utf-8"))
A30 = J("supply/power_street/inputs/ipp_street.json")["pjm"]["auction_2029_30"]   # WP135: the stored result of 22 December 2026
def r(x, n=1): return hround(float(x), n)  # WP109: half-up with the tie rule (lib/hround.py)
def edge(v, n):
    """Round half-up once from the raw value (float noise cleared at 9 decimals); a value on a rounding edge shows one more decimal."""
    s = r(v, 9)
    if r(s, n + 1) == s and round(abs(s) * 10 ** (n + 1)) % 10 == 5:
        n += 1
    return r(s, n), n
def pc(x, n=0):
    v, n = edge(100 * x, n)
    return ("\u2212" if v < 0 else "") + f"{abs(v):.{n}f}%"
def rnd(o, n=None):
    """Round floats for the JSON output only (displays round once from the raw values): MW 0, GW 4, margins and shares 4 decimals.
    GW keep 4 decimals so that scripts that read this file (WP91, WP92, the report) also round once (WP93)."""
    if isinstance(o, dict):
        return {k: rnd(v, 0 if k.endswith("_mw") else 4 if k.endswith("_gw") else 4 if ("margin" in k or "share" in k) else n) for k, v in o.items()}
    if isinstance(o, list):
        return [rnd(v, n) for v in o]
    return r(o, n) if (isinstance(o, float) and n is not None) else o
def smw(x): return ("+" if x >= 0 else "\u2212") + f"{abs(x):,.0f}"
def norm(s): return re.sub(r"\s+", " ", s)

V = json.load(open(sys.argv[1], encoding="utf-8")); OUT = sys.argv[2]; PDF = sys.argv[3]
t0 = time.time()
text = subprocess.run(["pdftotext", "-layout", PDF, "-"], capture_output=True, text=True, check=True).stdout
pages = text.split("\f")
YRS = V["years"]; NY = len(YRS); assert YRS == list(range(2026, 2031))

# ---------- facts quoted from the text ----------
for f in V["facts"] + [dict(id="miso_dc", **V["miso_dc"])]:
    assert norm(f["quote"]) in norm(pages[f["page"] - 1]), ("a quoted fact is not on its page", f["id"], f["page"])
    assert "value_gw" not in f or f"{f['value_gw']:g}" in f["quote"], ("a fact's value is not in its quote", f["id"])
FV = {f["id"]: f.get("value_gw") for f in V["facts"]}

# ---------- 1. area tables and Table 2 ----------
NUM = re.compile(r"-?\d[\d,]*(?:\.\d+)?%?")
def nums(s):
    return [float(n[:-1]) / 100.0 if n.endswith("%") else float(n.replace(",", "")) for n in NUM.findall(s)]
A = {}
for i, p in enumerate(pages, 1):
    if V["table_heading"] not in p or "Reference Margin Level" not in p:
        continue
    area = next(l.strip() for l in p.splitlines() if l.strip())
    seg = p[p.find(V["table_heading"]):].splitlines()
    hdr = next(l for l in seg if l.strip().startswith("Quantity"))
    d = dict(page=i, years=re.findall(r"\d{4}(?:–\d{4})?", hdr))
    for l in seg:
        s = l.strip()
        for k, v in V["rows"].items():
            if s.startswith(k):
                if v not in d:
                    d[v] = nums(s[len(k):])
                break
    assert area not in A, ("two tables for one area", area)
    A[area] = d
assert len(A) == V["areas_expected"], ("the LTRA's area tables changed", len(A))
NEED = ("tid", "dr", "nid", "t1", "nft", "ec", "arm", "rml")
for a, d in A.items():
    assert len(d["years"]) == 10 and d["years"][0][:4] == "2026" and all(len(d[k]) == 10 for k in NEED), ("an area table did not parse", a)
    assert all(abs(d["nid"][j] - (d["tid"][j] - d["dr"][j])) <= 1.5 for j in range(10)), ("net internal demand is not total less demand response", a)

ST = V["summary_table"]; p2 = pages[ST["page"] - 1]
assert ST["title"] in p2, "NERC's Table 2 moved"
T2 = {}
for a in A:
    hit = [l.strip() for l in p2.splitlines() if re.match(re.escape(a) + r"\s{2,}-?\d", l.strip())]
    assert len(hit) == 1, ("Table 2 has no single row for", a, hit)
    tok = re.findall(r"-?[\d,]+(?:\.\d+)?%?", hit[0][len(a):])
    plain = [float(x.replace(",", "")) for x in tok if not x.endswith("%")]; pcts = [float(x[:-1]) / 100.0 for x in tok if x.endswith("%")]
    assert len(plain) == 4 and len(pcts) == 10, ("a Table 2 row did not parse", a, hit[0])
    T2[a] = dict(neue_ppm={"2027": plain[0], "2029": plain[1]}, lolh_hours={"2027": plain[2], "2029": plain[3]}, arm=pcts[:5], rml=pcts[5:])

TOL = V["margin_tolerance"]
disagree = []
for a, d in A.items():
    d["arm_rows"] = [(d["ec"][j] + d["t1"][j]) / d["nid"][j] - 1.0 for j in range(NY)]
    d["ar"] = []; d["ar_basis"] = []
    for j in range(NY):
        assert abs(d["rml"][j] - T2[a]["rml"][j]) <= TOL, ("reference margins differ between the area table and Table 2", a, YRS[j])
        m3 = (d["arm_rows"][j], d["arm"][j], T2[a]["arm"][j])
        if max(m3) - min(m3) > TOL:
            d["ar"].append(d["nid"][j] * (1.0 + min(m3))); d["ar_basis"].append("lowest printed margin")
            disagree.append(dict(area=a, year=YRS[j], margin_from_rows=r(m3[0], 6), area_table_margin=r(m3[1], 6), table2_margin=r(m3[2], 6),
                                 used=r(min(m3), 6), resources_change_mw=r(d["nid"][j] * (1.0 + min(m3)) - d["ec"][j] - d["t1"][j], 0)))
        else:
            d["ar"].append(d["ec"][j] + d["t1"][j]); d["ar_basis"].append("rows")

# ---------- 2. cases and room by area ----------
EP = J("gov/out/eia_pipeline.json")["summary"]
LATE_T1 = 1.0 - EP["on_time_share_due_12m"]; LATE_RET = 1.0 - EP["retirements_on_time_share"]
SKIP_T1 = set(V["tier1_late"]["skip_areas"])
CASES = ("nerc", "tier1_late", "retire_late", "both")
def ar_case(a, j, c):
    d = A[a]; x = d["ar"][j]
    if j == 0:
        return x
    if c in ("tier1_late", "both") and a not in SKIP_T1:
        x -= LATE_T1 * max(0.0, d["t1"][j] - d["t1"][j - 1])
    if c in ("retire_late", "both"):
        ex = [d["ec"][k] - d["nft"][k] for k in range(NY)]
        x += LATE_RET * max(0.0, ex[j - 1] - ex[j])
    return x
def area_room(a, j, c):
    d = A[a]; rq = d["nid"][j] * (1.0 + d["rml"][j]); s = ar_case(a, j, c) - rq
    return s, s / (1.0 + d["rml"][j]), rq

N = J("sites/inputs/nerc_area_forecasts.json"); NC = J("sites/out/nerc_check.json")
GB = J("supply/grid/out/grid_balance.json"); GI = J("supply/grid/inputs/grid_inputs.json")
RMAP = N["region_map"]; U = GI["pjm"]["u_peak"][1]
assert set(RMAP) == set(GB["regions"]) and all(a in A for r_ in RMAP for a in RMAP[r_])
M = {g: {str(y): GB["regions"][g][str(y)] for y in (2026, 2027, 2028)} for g in RMAP}
for g in RMAP:
    for y in (2029, 2030):
        M[g][str(y)] = GB["ws19"]["regions"][g][str(y)]
Q = {"p10": 0, "p50": 1, "p90": 2}
def ours_gw(g, j, q):
    """Our data-center load at the summer peak, added since summer 2026, GW."""
    if j == 0:
        return 0.0
    y = YRS[j]; k = Q[q]
    return U * (0.5 * M[g]["2026"][k] + sum(M[g][str(t)][k] for t in range(2027, y)) + 0.5 * M[g][str(y)][k])

SH = {"PJM": NC["pjm_calibration"]["dc_share_of_nerc_growth"]}
for g in ("SERC", "WECC"):
    SH.update(NC["dc_part"][g]["shares"])
md = V["miso_dc"]; SH["MISO"] = min(1.0, (md["by_2030_mw"] - md["by_2027_mw"]) / (A["MISO"]["tid"][4] - A["MISO"]["tid"][1]))
SH.update(V["dc_share"]["fixed"]); BEAR = V["dc_share"]["bear"]
assert all(a in SH for g in RMAP if g != "ERCOT" for a in RMAP[g]), "every area outside ERCOT needs a data-center share"
def nerc_dc_gw(g, j, bear=False):
    return sum((BEAR if bear else SH[a]) * (A[a]["nid"][j] - A[a]["nid"][0]) for a in RMAP[g]) / 1000.0

# ---------- 4. ERCOT: large loads in NERC's table ----------
E = "Texas RE-ERCOT"; pe = pages[V["ercot"]["page"] - 1]
LL = {}
for m_ in re.finditer(r"(20\d\d) \(S\)\s+([\d.,]+)\s+([\d.,]+)", pe):
    LL[int(m_.group(1))] = (float(m_.group(2).replace(",", "")), float(m_.group(3).replace(",", "")))
assert all(y in LL for y in YRS), "ERCOT's large-load table did not parse"
dcl = re.search(r"Data Centers\s+([\d,]+)\s+([\d,]+)\s+([\d,]+)", pe); assert dcl, "ERCOT's data-center line did not parse"
DCE = dict(zip(V["ercot"]["dc_end_years"], [float(x.replace(",", "")) for x in dcl.groups()]))
other = {}
for lab in ("Cryptocurrency Mining Facilities", "Hydrogen Electrolysis", "Industrial Manufacturing Load"):
    m_ = re.search(re.escape(lab) + r"\s+([\d,]+)\s+([\d,]+)\s+([\d,]+)", pe); assert m_, lab
    other[lab] = dict(zip([str(y) for y in V["ercot"]["dc_end_years"]], [float(x.replace(",", "")) for x in m_.groups()]))
def dc_end(y):
    pts = sorted([(2025, 0.0)] + list(DCE.items()))
    for (y0, v0), (y1, v1) in zip(pts, pts[1:]):
        if y0 <= y <= y1:
            return v0 + (v1 - v0) * (y - y0) / (y1 - y0)
    raise ValueError(y)
DCS = {y: (dc_end(y - 1) + dc_end(y)) / 2.0 for y in YRS}                     # NERC's data-center load added by summer y, MW
cshare = {y: LL[y][1] / LL[y][0] for y in YRS}                                # curtailable share of the large loads at summer y
def ercot_extra_gw(j, q):
    y = YRS[j]
    return (1.0 - cshare[y]) * (ours_gw("ERCOT", j, q) - (DCS[y] - DCS[2026]) / 1000.0)
er = {}
for j, y in enumerate(YRS):
    d = A[E]; ar_ = d["ar"][j]; rml = d["rml"][j]; nid_noll = d["nid"][j] + LL[y][1]
    need = nid_noll - ar_ / (1.0 + rml)
    er[str(y)] = dict(large_load_mw=LL[y][0], curtailed_at_peak_mw=LL[y][1], curtailed_share=cshare[y],
                      margin_nerc=ar_ / d["nid"][j] - 1.0, margin_no_large_load_curtailment=ar_ / nid_noll - 1.0,
                      curtailment_to_hold_reference_mw=max(0.0, need), curtailment_to_hold_share_of_large_load=max(0.0, need) / LL[y][0],
                      nerc_dc_added_since_summer_2026_gw=(DCS[y] - DCS[2026]) / 1000.0,
                      ours_added_since_summer_2026_gw={q: ours_gw("ERCOT", j, q) for q in Q},
                      curtailment_to_hold_on_our_path_mw={q: max(0.0, need + (ours_gw("ERCOT", j, q) * 1000.0 - (DCS[y] - DCS[2026]))) for q in Q})
EG = J("gov/out/ercot_gen_forecast.json")["model_check"]
wp85 = {y: dict(room_at_13_75_mw=r(EG["room_at_reference_margins"][y]["reference_now"]["room_mw"], 0),
                room_at_22_mw=r(EG["room_at_reference_margins"][y]["reference_proposed"]["room_mw"], 0),
                our_new_load_mw=EG["our_new_load_by_summer_mw"][y]) for y in ("2027", "2028")}

# ---------- 3. room by region ----------
REG = {}
for g in RMAP:
    rows = {}
    for j, y in enumerate(YRS):
        nid = sum(A[a]["nid"][j] for a in RMAP[g]); ar0 = sum(A[a]["ar"][j] for a in RMAP[g]); rq = sum(area_room(a, j, "nerc")[2] for a in RMAP[g])
        row = dict(nid_mw=nid, resources_mw=ar0, margin=ar0 / nid - 1.0, reference_margin=rq / nid - 1.0)
        row["surplus_gw"] = {c: sum(area_room(a, j, c)[0] for a in RMAP[g]) / 1000.0 for c in CASES}
        H = {c: sum(area_room(a, j, c)[1] for a in RMAP[g]) / 1000.0 for c in CASES}
        row["load_room_gw"] = dict(H)
        row["ours_added_gw"] = {q: ours_gw(g, j, q) for q in Q}
        if g == "ERCOT":
            ex = {q: ercot_extra_gw(j, q) for q in Q}; ex_bear = ex
            row["nerc_dc_added_gw"] = (DCS[y] - DCS[2026]) / 1000.0
            row["basis"] = "NERC's basis: our data-center load is curtailable at the peak in the same share as NERC's large loads"
        else:
            nd = nerc_dc_gw(g, j); nb = nerc_dc_gw(g, j, bear=True)
            ex = {q: ours_gw(g, j, q) - nd for q in Q}; ex_bear = {q: ours_gw(g, j, q) - nb for q in Q}
            row["nerc_dc_added_gw"] = nd; row["nerc_dc_added_bear_gw"] = nb
        row["extra_load_gw"] = dict(ex)
        row["room_on_our_path_gw"] = {c: {q: H[c] - ex[q] for q in ("p50", "p90")} for c in CASES}
        row["room_on_our_path_bear_gw"] = {q: H["nerc"] - ex_bear[q] for q in ("p50", "p90")}
        rows[str(y)] = row
    first = {c: {q: next((y for y in YRS[1:] if rows[str(y)]["room_on_our_path_gw"][c][q] < 0), None) for q in ("p50", "p90")} for c in CASES}
    first["bear"] = {q: next((y for y in YRS[1:] if rows[str(y)]["room_on_our_path_bear_gw"][q] < 0), None) for q in ("p50", "p90")}
    REG[g] = dict(areas=RMAP[g], by_year=rows, first_summer_short=first)

areas_out = {}
for a, d in A.items():
    areas_out[a] = dict(page=d["page"], years=d["years"][:NY], season="winter" if "–" in d["years"][0] else "summer",
                        total_internal_demand_mw=d["tid"][:NY], demand_response_mw=d["dr"][:NY], net_internal_demand_mw=d["nid"][:NY],
                        existing_certain_and_transfers_mw=d["ec"][:NY], net_firm_transfers_mw=d["nft"][:NY], tier1_mw=d["t1"][:NY],
                        margin_area_table=d["arm"][:NY], margin_table2=T2[a]["arm"], margin_from_rows=[r(x, 6) for x in d["arm_rows"]],
                        reference_margin=d["rml"][:NY], resources_used_mw=[r(x, 0) for x in d["ar"]], resources_basis=d["ar_basis"],
                        surplus_mw={c: [r(area_room(a, j, c)[0], 0) for j in range(NY)] for c in CASES},
                        load_room_mw={c: [r(area_room(a, j, c)[1], 0) for j in range(NY)] for c in CASES},
                        lolh_hours=T2[a]["lolh_hours"], neue_ppm=T2[a]["neue_ppm"], data_center_share=SH.get(a))

# ---------- 5. PJM: NERC against the auctions ----------
B = GI["ws19_2029_2030"]["cross_checks"]["pjm_bra"]
pjm = dict(nerc_surplus_gw={str(y): REG["PJM"]["by_year"][str(y)]["surplus_gw"]["nerc"] for y in (2027, 2028, 2029)},
           auction_short_gw_ucap={"2027/28": r(B["2027_28_short_mw_ucap"] / 1000.0, 4), "2028/29": r(B["2028_29_short_mw_ucap"] / 1000.0, 4)},
           rri_tier1_gw=FV["pjm_rri_tier1"],
           basis="[I] NERC counts installed capacity plus Tier 1 (projects under construction or with signed agreements) against PJM's installed reserve requirement, on PJM's 2025 load forecast. "
                 "The auction counts accredited (unforced) capacity that was offered, against the reliability requirement set for each auction. "
                 "The auction is the binding test for PJM: it already clears short; NERC's numbers turn short in 2029. "
                 "PJM's expedited projects (8.3 GW of Tier 1 summer capacity over seven years, NERC) are not in NERC's table.")

# ---------- 6. hold case on the gap model's own draws ----------
G = J("model/results/gap_results_v4.json"); RC = J("recon/out/recon.json"); DB = J("recon/inputs/outside_reports.json")
R46 = {c["id"]: c for c in J("supply/grid/out/room_2029_2030.json")["auction"]["hold_cases"]}
MODEL = os.path.join(ROOT, "model", "gap_model_v4.py")
src = open(MODEL, encoding="utf-8").read().split("\n")
cutl = [i for i, l in enumerate(src) if l.startswith("for name, p in scen.items():")]
assert len(cutl) == 1, "gap_model_v4.py changed: find the scenario loop"
ns = {"__file__": MODEL, "__name__": "gap_model_head"}
exec(compile("\n".join(src[:cutl[0]]), MODEL, "exec"), ns)
simulate, summarize, variant, BASE = ns["simulate"], ns["summarize"], ns["variant"], ns["BASE"]
_rawv = lambda x, _r=ns["raw"], _s=ns["hset"]: _s(float(_r(x)), 6)   # WP111: a run share at six decimals, as the gap
#   model stores it for the reconciliation (raw6); weight these, then round once
assert ns["YEARS"][2] == 2028 and ns["YEARS"][3] == 2029 and ns["YEARS"][4] == 2030
CI = ns["CI"]; RPM = ns["RECON_PM"]; scen = ns["scen"]
_rm = {k: v for k, v in CI["recon_money"].items() if k != "basis"}
PW = {"sa_like": dict(grid=scen["sa_like_power"]["grid"], btm_np=scen["sa_like_power"]["btm_np"]), "ours": {}, "gov_pace": dict(grid=ns["GOV_GRID"]),
      "pace_25gw": dict(power_mult=RPM["recon_power_25gw_pace"]), "pace_17gw": dict(power_mult=RPM["recon_power_17gw_pace"])}
CW = {"low": dict(chip27=tuple(CI["low_2027"]["chip27"]), chip28=tuple(CI["low_2027"]["chip28"])), "ours": {},
      "money_x1_3": dict(chip27=tuple(_rm["x1_3"]["chip27"]), chip28=tuple(_rm["x1_3"]["chip28"])),
      "at_capacity": dict(chip27=ns["cap27"], growth=ns["g_cap"], chip28=None)}
assert list(PW) == ns["RECON_GRID"]["power_worlds"] and list(CW) == ns["RECON_GRID"]["chip_worlds"], "the worlds changed in the model"
W = {k: DB["weights"][k] for k in ("inside_view", "reconciled")}
HY = (2028, 2029, 2030); VIEWS = ("base_p", "inside_view", "reconciled")
# WP111: the reconciled baseline is the stored blend (rounded once from raw), not a sum of the four worlds' 3-decimal stores
stored = {str(y): dict(base_p=G["base"][y - 2026]["p_chips_bind"], inside_view=G["weighted"][str(y)],
                       reconciled=RC["blends"]["reconciled"]["p_chips_bind"][str(y)]) for y in HY}
grid_p50 = {y: G["base"][y - 2026]["grid"][1] for y in HY}
def kw_for(pk, mm):
    kw = dict(pk); v = list(kw.get("grid_mult", BASE["grid_mult"]))
    for t, k in mm.items():
        v[t] *= k
    kw["grid_mult"] = v
    return kw
def run(cut):
    mm = {y - 2026: 1.0 - g / grid_p50[y] for y, g in cut.items() if g > 0}
    cells = {}
    for p, pk in PW.items():
        for ch, ck in CW.items():
            cells[(p, ch)] = summarize(simulate(variant(**kw_for(pk, mm), **ck)))
    b = cells[("ours", "ours")]; res = {}
    for y in HY:
        t = y - 2026
        res[str(y)] = dict(cut_gw=r(cut.get(y, 0.0), 4), total_on=b[t]["total_on"], base_p=b[t]["p_chips_bind"],
                           **{wn: r(sum(wt["power"][p] * wt["chips"][ch] * _rawv(cells[(p, ch)][t]["p_chips_bind"]) for p in wt["power"] for ch in wt["chips"]), 4)
                              for wn, wt in W.items()})
    return res
base = run({})
for y in HY:
    assert all(abs(base[str(y)][k] - stored[str(y)][k]) < 0.0015 for k in VIEWS), ("the base run does not give the stored chances", y)
HV = V["hold"]
assert REG["PJM"]["first_summer_short"]["nerc"]["p50"] == 2029 and REG["MISO"]["first_summer_short"]["nerc"]["p50"] == HV["miso_from_july"], \
    "the first summers short moved: review the hold case in the input"
pj = GI["pjm"]; w19 = GI["ws19_2029_2030"]["pjm"]
inc = {2029: pj["inc_2029_mw"][1], 2030: w19["inc_2030_mw"][1], 2031: w19["inc_2031_mw"][1]}
cut_pjm = {2028: inc[2029] / 2.0 / U / 1000.0, 2029: (inc[2029] + inc[2030]) / 2.0 / U / 1000.0, 2030: (inc[2030] + inc[2031]) / 2.0 / U / 1000.0}
held_miso = {2030: 1000.0 * U * (0.5 * M["MISO"]["2029"][1] + 0.5 * M["MISO"]["2030"][1]), 2031: 1000.0 * U * M["MISO"]["2030"][1]}
cut_miso = {2029: held_miso[2030] / 2.0 / U / 1000.0, 2030: (held_miso[2030] + held_miso[2031]) / 2.0 / U / 1000.0}
res_pjm = run(cut_pjm)
s46 = R46[HV["pjm_case_id"]]
for y in HY:
    assert all(abs(res_pjm[str(y)][k] - s46[str(y)][k]) < 0.0015 for k in VIEWS), ("the PJM hold does not give WP46's stored case", y)
cut_both = {y: cut_pjm.get(y, 0.0) + cut_miso.get(y, 0.0) for y in HY}
res_both = run(cut_both)
print("holds", {y: (res_pjm[y]["reconciled"], res_both[y]["reconciled"]) for y in ("2028", "2029", "2030")}, f"{time.time() - t0:.0f}s")
sys.stdout.flush()

share_pm = {str(y): r((M["PJM"][str(y)][1] + M["MISO"][str(y)][1]) / sum(M[g][str(y)][1] for g in RMAP), 4) for y in (2029, 2030)}
outside = {str(y): sum(REG[g]["by_year"][str(y)]["room_on_our_path_gw"]["nerc"]["p50"] for g in RMAP if g not in ("PJM", "MISO", "ERCOT")) for y in YRS[1:]}
summary = dict(
    areas_parsed=len(A), margin_disagreements=len(disagree),
    disagreeing_areas=sorted({x["area"] for x in disagree}),
    first_summer_short={g: REG[g]["first_summer_short"] for g in RMAP},
    pjm_room_p50_gw={str(y): REG["PJM"]["by_year"][str(y)]["room_on_our_path_gw"]["nerc"]["p50"] for y in YRS[1:]},
    pjm_room_p90_gw={str(y): REG["PJM"]["by_year"][str(y)]["room_on_our_path_gw"]["nerc"]["p90"] for y in YRS[1:]},
    miso_room_p50_gw={str(y): REG["MISO"]["by_year"][str(y)]["room_on_our_path_gw"]["nerc"]["p50"] for y in YRS[1:]},
    miso_room_p90_gw={str(y): REG["MISO"]["by_year"][str(y)]["room_on_our_path_gw"]["nerc"]["p90"] for y in YRS[1:]},
    room_outside_pjm_miso_ercot_p50_gw=outside,
    pjm_miso_share_of_our_grid_adds=share_pm,
    ercot_margin_no_curtailment={y: er[y]["margin_no_large_load_curtailment"] for y in ("2027", "2028")},
    ercot_curtailment_to_hold_mw={y: er[y]["curtailment_to_hold_reference_mw"] for y in ("2027", "2028")},
    ercot_curtailment_to_hold_on_our_path_p50_mw={y: er[y]["curtailment_to_hold_on_our_path_mw"]["p50"] for y in ("2027", "2028")},
    late_rates=dict(tier1_late_share=r(LATE_T1, 4), retirements_late_share=r(LATE_RET, 4)),
    upside_not_in_table_gw=dict(pjm_expedited_tier1_seven_years=FV["pjm_rri_tier1"], miso_eras_summer_by_2030=FV["miso_eras_20gw"], miso_eras_winter_by_2028_29=FV["miso_eras_winter"]),
    hold=dict(pjm=res_pjm, pjm_and_miso=res_both, base=base, cut_pjm_gw={str(y): r(v, 4) for y, v in cut_pjm.items()},
              cut_miso_gw={str(y): r(v, 4) for y, v in cut_miso.items()}, miso_held_july_peak_mw={str(y): r(v, 0) for y, v in held_miso.items()}))

out = dict(
    about="Reserve-margin room by region, 2026-2030: NERC's 2025 LTRA (area tables and Table 2) against our data-center grid path (WP88). "
          "MW and GW of peak load or resources; our path in facility GW x peak use. Winter areas (WECC-Northwest in our map): the year y is the winter y/y+1.",
    label="F for NERC's numbers and text; E for the margin rule, the data-center shares, the timing and the late cases; I for the reading; S for the hold case",
    as_of=V["as_of"], source=V["source"], u_peak=U, region_map=RMAP, data_center_shares={a: r(v, 4) for a, v in SH.items()},
    margin_rule=V["_margin_rule"], margin_disagreements=disagree, cases={"nerc": "NERC as printed", "tier1_late": V["tier1_late"]["_note"],
    "retire_late": V["retire_late"]["_note"], "both": "Tier 1 late and retirements late together"}, dc_share_note=V["dc_share"]["_note"],
    regions=rnd(REG), areas=areas_out,
    ercot=dict(note=V["ercot"]["_note"], by_summer=rnd(er), data_center_added_mw={str(k): v for k, v in DCE.items()}, other_large_loads_mw=other, wp85=wp85),
    pjm=rnd(pjm), facts={f["id"]: {k: v for k, v in f.items() if k != "id"} for f in V["facts"]}, hold_note=V["hold"]["_note"], summary=rnd(summary),
    reading=[
        "[I] Outside PJM, MISO and ERCOT, NERC's resources carry our P50 data-center path to 2030 at the reference margins (SPP runs out at P90 in 2030). There, generation adequacy is not what limits our 2027-2028 hookups; the hookup work (substations, lines, queues) is. Two limits on that room: SERC-East plans to a winter target (22%) that the summer table does not show, and WECC-Basin and WECC-Northwest carry high loss-of-load hours in 2029 despite their margins.",
        "[I] PJM: NERC's room on our path shrinks to a few GW by summer 2028 and is gone in 2029; PJM's auctions are already short. PJM is where power binds first. PJM's expedited projects (8.3 GW of Tier 1 summer capacity over seven years, not in NERC's table) are about the size of the 2029 shortfall on our P50 path and half of 2030's.",
        "[I] MISO: thin room that rests on new plant that is mostly solar, with some batteries and wind (NERC), gone by 2030 (2029 at P90). NERC rates MISO high risk from 2028 and its winter is tighter than its summer. MISO's ERAS projects (over 20 GW of summer capacity by 2030, not in NERC's table) would close the gap if they arrive.",
        "[I] ERCOT: NERC's margin holds only because most new large load curtails at the summer peak; WP85 on ERCOT's newer lists is our ERCOT test.",
        "[I] No model change. The PJM hold case is already on the 2029-2030 risk list. A MISO hold beside it is a stress case: it assumes ERAS does not arrive and MISO holds new data-center load rather than curtails it."],
    signposts=["NERC's 2026 LTRA (about January 2027): PJM's and MISO's margins against their reference levels for 2027-2030; whether PJM's expedited projects and MISO's ERAS projects enter Tier 1; ERCOT's large-load curtailment line.",
               "PJM's 2029/30 auction (results of 22 December 2026) was a third short clear: %.1f GW below the requirement, with %.2f GW of new and uprated plants. It fits NERC's 2029 shortfall, and the WP46 rule stays shut (less than about 2 GW of new plants). Next: PJM's detailed report and the reliability backstop." % (hround(A30["short_mw"] / 1000.0, 1), hround(A30["new_gen_mw"] / 1000.0, 2)),
               "MISO's ERAS projects: NERC says ERAS adds over 20 GW of summer on-peak capacity by 2030 and about 8.6 GW of winter capacity by 2028-29; if they arrive, MISO's 2030 shortfall goes away."])
os.makedirs(os.path.dirname(OUT), exist_ok=True)
json.dump(out, open(OUT, "w", encoding="utf-8"), indent=1, ensure_ascii=False)

# ---------- markdown ----------
L = []
w = L.append
def gv(x, n=1):
    v, n = edge(x, n)
    return ("−" if v < 0 else "") + f"{abs(v):.{n}f}"
w("# Reserve-margin room by region, 2026–2030: NERC's 2025 LTRA against our data-center path (WP88)")
w("")
w("NERC's 2025 Long-Term Reliability Assessment (published 2026-01-29), every area table and the summary table (Table 2), against our data-center grid path by region (WS11, WS19).")
w("")
w("Labels: F for NERC's numbers and text; E for the margin rule, the data-center shares, the timing and the late cases; I for the reading; S for the hold case.")
w("")
w("## Checks [F]")
w("")
w(f"- {len(A)} area tables parse; net internal demand = total internal demand less demand response in every area and year.")
w(f"- NERC's margin identity (existing-certain + Tier 1 over net internal demand) holds to rounding in {len(A) - len({x['area'] for x in disagree})} of {len(A)} areas, 2026–2030.")
for x in disagree:
    w(f"- {x['area']} {x['year']}: margin from the rows {pc(x['margin_from_rows'], 1)}, area table {pc(x['area_table_margin'], 1)}, Table 2 {pc(x['table2_margin'], 1)}; we use {pc(x['used'], 1)} (" + ("resources as in the rows" if abs(x['resources_change_mw']) < 0.5 else f"resources {smw(x['resources_change_mw'])} MW against the rows") + ").")
w("")
w("## Room at the reference margin on our path, by region and summer (GW of peak load; NERC as printed) [E]")
w("")
w("| Region | Summer | NERC margin | Reference | Load room on NERC's forecast | Our new load since summer 2026 (P50) | NERC's data-center part | Room on our path P50 | P90 | Bear P50 |")
w("|---|---|---|---|---|---|---|---|---|---|")
for g in RMAP:
    for y in YRS[1:]:
        x = REG[g]["by_year"][str(y)]
        w(f"| {g} | {y} | {pc(x['margin'], 1)} | {pc(x['reference_margin'], 1)} | {gv(x['load_room_gw']['nerc'])} | {gv(x['ours_added_gw']['p50'])} | {gv(x['nerc_dc_added_gw'])} | "
          f"{gv(x['room_on_our_path_gw']['nerc']['p50'])} | {gv(x['room_on_our_path_gw']['nerc']['p90'])} | {gv(x['room_on_our_path_bear_gw']['p50'])} |")
w("")
w("ERCOT on NERC's basis: our data-center load curtails at the peak in the same share as NERC's large loads (see the ERCOT section).")
w("")
w("## First summer with no room on our path [E]")
w("")
w("| Region | NERC P50 | NERC P90 | Tier 1 late P50 / P90 | Retirements late P50 / P90 | Both P50 / P90 | Bear P50 / P90 |")
w("|---|---|---|---|---|---|---|")
def fy(v): return str(v) if v else "none to 2030"
for g in RMAP:
    f = REG[g]["first_summer_short"]
    w(f"| {g} | {fy(f['nerc']['p50'])} | {fy(f['nerc']['p90'])} | {fy(f['tier1_late']['p50'])} / {fy(f['tier1_late']['p90'])} | "
      f"{fy(f['retire_late']['p50'])} / {fy(f['retire_late']['p90'])} | {fy(f['both']['p50'])} / {fy(f['both']['p90'])} | {fy(f['bear']['p50'])} / {fy(f['bear']['p90'])} |")
w("")
w(f"Late rates from WP87 [F]: Tier 1 late share {pc(LATE_T1)} (not MISO: its Tier 1 already has a three-year delay ramp); retirements late share {pc(LATE_RET)}.")
w("")
w("## Areas in our regions (NERC as printed) [F]")
w("")
w("| Area | Season | Margin 2027 / 2028 / 2029 / 2030 | Reference 2027 / 2030 | Surplus 2027 / 2028 / 2029 / 2030 (GW) | Loss-of-load hours 2027 / 2029 |")
w("|---|---|---|---|---|---|")
for g in RMAP:
    for a in RMAP[g]:
        x = areas_out[a]; mm = [A[a]["ar"][j] / A[a]["nid"][j] - 1.0 for j in range(NY)]
        w(f"| {a} | {x['season']} | {' / '.join(pc(mm[j], 1) for j in range(1, NY))} | {pc(x['reference_margin'][1], 1)} / {pc(x['reference_margin'][4], 1)} | "
          f"{' / '.join(gv(area_room(a, j, 'nerc')[0] / 1000.0) for j in range(1, NY))} | {x['lolh_hours']['2027']:g} / {x['lolh_hours']['2029']:g} |")
w("")
w("## ERCOT: the margin rests on large loads that curtail at the summer peak [F] / [E]")
w("")
w("| Summer | Large load in NERC's forecast (GW) | Curtailed at peak (GW) | NERC margin | Margin with no large-load curtailment | Curtailment that holds 13.75% (GW): NERC's loads | Our path P50 | P90 |")
w("|---|---|---|---|---|---|---|---|")
for y in YRS:
    x = er[str(y)]
    w(f"| {y} | {gv(x['large_load_mw'] / 1000)} | {gv(x['curtailed_at_peak_mw'] / 1000)} | {pc(x['margin_nerc'], 1)} | {pc(x['margin_no_large_load_curtailment'], 1)} | "
      f"{gv(x['curtailment_to_hold_reference_mw'] / 1000)} | {gv(x['curtailment_to_hold_on_our_path_mw']['p50'] / 1000)} | {gv(x['curtailment_to_hold_on_our_path_mw']['p90'] / 1000)} |")
w("")
w(f"NERC's ERCOT data-center load added (cumulative from the end of 2025) [F]: {gv(DCE[2027] / 1000)} GW by the end of 2027, {gv(DCE[2030] / 1000)} GW by 2030, {gv(DCE[2035] / 1000)} GW by 2035; "
  f"since summer 2026, NERC {gv(er['2028']['nerc_dc_added_since_summer_2026_gw'])} GW by summer 2028 against our {gv(er['2028']['ours_added_since_summer_2026_gw']['p50'])} GW (P50) [E].")
w("")
w(f"WP85 on ERCOT's own newer lists (our actuals-based load path) [E]: room at 13.75% {gv(wp85['2027']['room_at_13_75_mw'] / 1000)} GW (2027) and {gv(wp85['2028']['room_at_13_75_mw'] / 1000)} GW (2028) "
  f"against our new load {gv(wp85['2027']['our_new_load_mw']['p50'] / 1000)} and {gv(wp85['2028']['our_new_load_mw']['p50'] / 1000)} GW (P50), {gv(wp85['2027']['our_new_load_mw']['p90'] / 1000)} and {gv(wp85['2028']['our_new_load_mw']['p90'] / 1000)} GW (P90).")
w("")
w("## PJM: NERC against the auctions [F] / [I]")
w("")
w(f"- NERC surplus at PJM's reference margin (installed basis): {gv(pjm['nerc_surplus_gw']['2027'])} GW (2027), {gv(pjm['nerc_surplus_gw']['2028'])} GW (2028), {gv(pjm['nerc_surplus_gw']['2029'])} GW (2029).")
w(f"- PJM's auctions (accredited basis): short {pjm['auction_short_gw_ucap']['2027/28']:.2f} GW (2027/28) and {pjm['auction_short_gw_ucap']['2028/29']:.2f} GW (2028/29).")
w("- " + pjm["basis"])
w("")
w("## Hold case on the gap model's own draws [S]")
w("")
w("| Case | Cut 2028 / 2029 / 2030 (GW) | 2028 base / inside / reconciled | 2029 | 2030 |")
w("|---|---|---|---|---|")
for nm, res in (("Base", base), ("PJM holds all data-center growth for July 2029-2031 (WP46)", res_pjm), ("PJM as above, and MISO holds July 2030-2031", res_both)):
    cuts = " / ".join(f"{res[str(y)]['cut_gw']:.2f}" for y in HY)
    views = " | ".join(f"{pc(res[str(y)]['base_p'])} / {pc(res[str(y)]['inside_view'])} / {pc(res[str(y)]['reconciled'])}" for y in HY)
    w(f"| {nm} | {cuts} | {views} |")
w("")
def mwv(x):
    v, n = edge(x, 0)
    return f"{v:,.{n}f}"
w(f"MISO held July peak (our path, MW): {mwv(held_miso[2030])} (2030), {mwv(held_miso[2031])} (2031 at the 2030 pace).")
w("")
w("## Facts from NERC's text [F]")
w("")
for f in V["facts"]:
    w(f"- p. {f['page']}: \"{f['quote']}\"")
w("")
w("## Reading")
w("")
for x in out["reading"]:
    w(f"- {x}")
w("")
w("## Signposts")
w("")
for x in out["signposts"]:
    w(f"- {x}")
open(OUT[:-5] + ".md", "w", encoding="utf-8").write("\n".join(L) + "\n")
print("areas", len(A), "disagreements", [(x["area"], x["year"]) for x in disagree])
for g in RMAP:
    print(g, {y: REG[g]["by_year"][str(y)]["room_on_our_path_gw"]["nerc"] for y in YRS[1:]}, REG[g]["first_summer_short"]["nerc"])
print("ercot", {y: (er[y]["margin_no_large_load_curtailment"], er[y]["curtailment_to_hold_reference_mw"], er[y]["curtailment_to_hold_on_our_path_mw"]["p50"]) for y in ("2027", "2028", "2029", "2030")})
print("wrote", OUT, f"{time.time() - t0:.0f}s")
