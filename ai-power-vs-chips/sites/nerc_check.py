#!/usr/bin/env python3
"""Dated check of the model's regional grid numbers against NERC's area forecasts (WP27, WORKPLAN row 49; 2026-12-18).

The model's grid hookups by region (supply/grid/out/grid_balance.json, "regions") rest on utility documents with a date in PJM
and ERCOT, on named sites in MISO and NY/NE, and on documents with no year in SERC, WECC and SPP ("kind" and "kind_2028" in
sites/inputs/utility_evidence.json; in 2028 SERC is dated by Georgia Power). NERC's 2025 Long-Term Reliability Assessment
(January 2026) forecasts peak demand (all loads) for each year and each assessment area (sites/inputs/nerc_area_forecasts.json).
The script:

1. Turns NERC's growth in calendar 2027 and 2028 into capacity with the model's own conversion (the PJM method of
   sites/site_ledger.py): for a summer area, the mean of the two summer increases that bracket the year; for a winter area
   (WECC-Northwest), the winter that starts the next year less the winter that starts the year; divided by the model's peak use
   (0.75; 0.65 and 0.85 for the range).
2. Gives the share of that growth that the model's data-center number needs, by region (median, and P90).
3. Calibrates in PJM, where data-center load has a date: the data-center forecast behind NERC's PJM numbers (PJM's 2025 forecast)
   and the utilities' 2026 filings, each against NERC's all-load growth.
4. Estimates the data-center part of NERC's growth in SERC and WECC from NERC's own area text (shares [E] in the input).
5. Bear case: in the regions with no dated data-center document, data centers are only bear_dc_share (0.5) of NERC's growth;
   the model's median above that cap is cut. The cut runs on the gap model's own draws as a grid multiplier for 2027 and 2028
   (as sites/texas_freeze.py does) in the 20 worlds of the reconciliation. The base must give the stored chances.

Writes sites/out/nerc_check.json. It changes no model output. Run after the gap model and recon/build_recon.py.
Usage: python3 -I sites/nerc_check.py   (about 1 minute)
"""
import json, os, sys, time
import os as _os, sys as _sys  # noqa: E401  WP109: one rounding rule for every script
_sys.path.insert(0, _os.path.join(_os.path.dirname(_os.path.abspath(__file__)), "..", "lib"))
from hround import hround  # noqa: E402  (lib/hround.py: round half-up on a tie, as the doc does)


class KeepRaw(float):
    """WP109: a stored number that keeps its unrounded value: json writes the stored value, and a later step of
    this script reads the unrounded one with unr(), so each number is rounded once, from raw parts."""
    __slots__ = ("unr",)


def kr(x, nd):
    k = KeepRaw(hround(x, nd)); k.unr = float(x); return k


def unr(x):
    return getattr(x, "unr", x)

HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
def J(p): return json.load(open(os.path.join(ROOT, p), encoding="utf-8"))
N = J("sites/inputs/nerc_area_forecasts.json"); GI = J("supply/grid/inputs/grid_inputs.json"); UTIL = J("sites/inputs/utility_evidence.json")
GB = J("supply/grid/out/grid_balance.json")                                # the model's grid hookups by region, [p10, p50, p90] GW
G = J("model/results/gap_results_v4.json"); RC = J("recon/out/recon.json"); DB = J("recon/inputs/outside_reports.json")
OUT = os.path.join(HERE, "out", "nerc_check.json")
YEARS = (2027, 2028)
U = GI["pjm"]["u_peak"]                                                   # peak use [0.65, 0.75, 0.85], the model's conversion
LT = {k: v for k, v in N["ltra_total_internal_demand_mw"].items() if not k.startswith("_")}
RMAP = N["region_map"]; VAR = {"SERC": "SERC-Florida Peninsula", "WECC": "WECC-California"}
assert set(RMAP) == set(GB["regions"]) == set(UTIL["regions"]), "the region map must follow the model's regions"

def area_growth(a, y):
    v = LT[a]["values"]
    if LT[a]["season"] == "winter":                                       # the value under y is the winter y/y+1
        return float(v[str(y)] - v[str(y - 1)])
    return (v[str(y + 1)] - v[str(y - 1)]) / 2.0                          # mean of the two summer increases that bracket y
def region_growth(r, y, extra=()):
    return sum(area_growth(a, y) for a in list(RMAP[r]) + list(extra))
def kind(r, y): return UTIL["regions"][r]["kind"] if y == 2027 else UTIL["regions"][r]["kind_2028"]

# ---------- 1-2. NERC's growth as capacity, and the share the model needs ----------
regions = {}
for r in RMAP:
    rr = {}
    for y in YEARS:
        g = region_growth(r, y); m = GB["regions"][r][str(y)]
        d = dict(kind=kind(r, y), model_gw=m, nerc_growth_mw=hround(g), areas_mw={a: hround(area_growth(a, y)) for a in RMAP[r]},
                 nerc_as_capacity_gw=hround(g / 1000.0 / U[1], 3), nerc_as_capacity_range_gw=[hround(g / 1000.0 / U[2], 3), hround(g / 1000.0 / U[0], 3)],
                 share_needed=hround(m[1] * U[1] * 1000.0 / g, 4), share_needed_range=[hround(m[1] * U[0] * 1000.0 / g, 4), hround(m[1] * U[2] * 1000.0 / g, 4)],
                 share_needed_p90=hround(m[2] * U[1] * 1000.0 / g, 4))
        if r in VAR:
            g2 = region_growth(r, y, (VAR[r],))
            d["with_" + VAR[r]] = dict(nerc_growth_mw=hround(g2), share_needed=hround(m[1] * U[1] * 1000.0 / g2, 4))
        rr[str(y)] = d
    regions[r] = rr
tot = {}
for y in YEARS:
    # WP109: the totals sum each region's raw growth (not its whole-MW store) and round once
    g = sum(region_growth(r, y) for r in RMAP); m = sum(GB["regions"][r][str(y)][1] for r in RMAP)
    und = [r for r in RMAP if kind(r, y) == "undated"]
    gu = sum(region_growth(r, y) for r in und); mu = sum(GB["regions"][r][str(y)][1] for r in und)
    tot[str(y)] = dict(all_regions=dict(nerc_growth_mw=hround(g), nerc_as_capacity_gw=hround(g / 1000.0 / U[1], 2), model_p50_sum_gw=hround(m, 2), share_needed=hround(m * U[1] * 1000.0 / g, 4)),
                       undated_regions=dict(regions=und, nerc_growth_mw=hround(gu), nerc_as_capacity_gw=hround(gu / 1000.0 / U[1], 2), model_p50_sum_gw=hround(mu, 2),
                                            share_needed=hround(mu * U[1] * 1000.0 / gu, 4)))

# ---------- 3. PJM: data centers as a share of NERC's growth ----------
VG = GI["pjm"]["forecast_vintages_mw"]["2025"]                           # PJM's 2025 forecast of the data-center July peak
dc25 = (VG["2028"] - VG["2026"]) / 2.0; pg = region_growth("PJM", 2027)
pu = UTIL["regions"]["PJM"]["utilities"]
f27 = sum(u["y2027"] - u["y2026"] for u in pu if u["exact_2027"]); f27 = [f27, f27 + sum(u["y2027"] for u in pu if not u["exact_2027"])]
f28 = sum(u["y2028"] - u["y2027"] for u in pu); filed = [(f + f28) / 2.0 for f in f27]
calib = dict(nerc_pjm_growth_2027_mw=hround(pg), pjm_2025_forecast_dc_growth_2027_mw=hround(dc25), dc_share_of_nerc_growth=hround(dc25 / pg, 4),
             utility_filings_2026_growth_2027_mw=[hround(x) for x in filed], filings_as_share_of_nerc_growth=[hround(x / pg, 4) for x in filed],
             model_share_needed=regions["PJM"]["2027"]["share_needed"],
             basis="[E] NERC's PJM numbers rest on PJM's 2025 load forecast. Its data-center July peak (grid_inputs.json, forecast_vintages_mw 2025) grows by about as much as NERC's PJM total. The utilities' filings of 2026-09-29 (utility_evidence.json) grow faster than NERC's total, thus NERC's forecast is a low bar where data centers grow fast.")

# ---------- 4. Data-center part of NERC's growth in SERC and WECC [E] ----------
DE = N["dc_share_estimates"]; TX = {t["area"]: t for t in N["area_text"]}
ve = LT["SERC-East"]["values"]
sh_serc = {"SERC-Southeast": DE["SERC"]["parts"]["SERC-Southeast"], "SERC-Central": DE["SERC"]["parts"]["SERC-Central"],
           "SERC-East": kr(TX["SERC-East"]["large_load_mw"] / (ve["2034"] - ve["2026"]), 3)}
sh_wecc = {a: kr(min(1.0, TX[a]["large_load_mw"] / (LT[a]["values"]["2035"] - LT[a]["values"]["2026"])) * DE["WECC"]["large_load_dc_share"], 3) for a in RMAP["WECC"]}
dc_part = {}
for r, sh in (("SERC", sh_serc), ("WECC", sh_wecc)):
    assert set(sh) == set(RMAP[r])
    rr = dict(shares=sh)
    for y in YEARS:
        dmw = sum(unr(sh[a]) * area_growth(a, y) for a in sh); m = GB["regions"][r][str(y)][1]
        rr[str(y)] = dict(dc_growth_mw=hround(dmw), dc_share_of_growth=hround(dmw / region_growth(r, y), 4), as_capacity_gw=hround(dmw / 1000.0 / U[1], 3),
                          model_as_share=hround(m / (dmw / 1000.0 / U[1]), 4))
    dc_part[r] = rr
dc_part["basis"] = DE["SERC"]["basis"] + " " + DE["WECC"]["basis"] + " SPP: " + DE["SPP"]["basis"]

# ---------- freshness: NERC's later reports against the January forecast ----------
SRA = {k: v for k, v in N["sra_2026_summer_mw"].items() if not k.startswith("_")}; WRA = {k: v for k, v in N["wra_winter_mw"].items() if not k.startswith("_")}
fresh = {}
for r in RMAP:
    summer = [a for a in RMAP[r] if LT[a]["season"] == "summer"]
    fresh[r] = dict(summer_2026_sra_less_ltra_mw=sum(SRA[a][1] - LT[a]["values"]["2026"] for a in summer), summer_areas=summer,
                    winter_change_mw=sum(WRA[a][1] - WRA[a][0] for a in RMAP[r]),
                    winter_change_share=hround(sum(WRA[a][1] - WRA[a][0] for a in RMAP[r]) / sum(WRA[a][0] for a in RMAP[r]), 4),
                    by_area={a: dict(winter=[WRA[a][0], WRA[a][1]], winter_change_share=hround((WRA[a][1] - WRA[a][0]) / WRA[a][0], 4),
                                     summer_2026_sra_less_ltra_mw=(SRA[a][1] - LT[a]["values"]["2026"]) if a in summer else None) for a in RMAP[r]})

# ---------- 5. Bear case on the gap model's draws ----------
bear = N["bear_dc_share"]; cuts = {}; cut_raw = {}
for y in YEARS:
    c = {}; cr = {}
    for r in RMAP:
        d = regions[r][str(y)]
        if d["kind"] != "undated": continue
        capgw = bear * region_growth(r, y) / 1000.0 / U[1]   # WP109: from the raw growth, not the 3-decimal store
        c[r] = dict(cap_gw=hround(capgw, 3), model_p50_gw=d["model_gw"][1], cut_gw=hround(max(0.0, d["model_gw"][1] - capgw), 3))
        cr[r] = max(0.0, d["model_gw"][1] - capgw)
    cuts[str(y)] = dict(regions=c, cut_gw=hround(sum(cr.values()), 3)); cut_raw[y] = sum(cr.values())
grid_p50 = {y: G["base"][y - 2026]["grid"][1] for y in YEARS}
mult = {y: 1.0 - cut_raw[y] / grid_p50[y] for y in YEARS}   # WP109: the raw cut, not its 3-decimal store

MODEL = os.path.join(ROOT, "model", "gap_model_v4.py")
src = open(MODEL, encoding="utf-8").read().split("\n")
cutl = [i for i, l in enumerate(src) if l.startswith("for name, p in scen.items():")]
assert len(cutl) == 1, "gap_model_v4.py changed: find the scenario loop"
ns = {"__file__": MODEL, "__name__": "gap_model_head"}
t0 = time.time()
exec(compile("\n".join(src[:cutl[0]]), MODEL, "exec"), ns)
simulate, summarize, variant, BASE = ns["simulate"], ns["summarize"], ns["variant"], ns["BASE"]
_rawv = lambda x, _r=ns["raw"], _s=ns["hset"]: _s(float(_r(x)), 6)   # WP111: a run share at six decimals, as the gap
#   model stores it for the reconciliation (raw6); weight these, then round once
assert ns["YEARS"][1] == 2027 and ns["YEARS"][2] == 2028
CI = ns["CI"]; RPM = ns["RECON_PM"]; scen = ns["scen"]
_rm = {k: v for k, v in CI["recon_money"].items() if k != "basis"}
PW = {"sa_like": dict(grid=scen["sa_like_power"]["grid"], btm_np=scen["sa_like_power"]["btm_np"]), "ours": {}, "gov_pace": dict(grid=ns["GOV_GRID"]),
      "pace_25gw": dict(power_mult=RPM["recon_power_25gw_pace"]), "pace_17gw": dict(power_mult=RPM["recon_power_17gw_pace"])}
CW = {"low": dict(chip27=tuple(CI["low_2027"]["chip27"]), chip28=tuple(CI["low_2027"]["chip28"])), "ours": {},
      "money_x1_3": dict(chip27=tuple(_rm["x1_3"]["chip27"]), chip28=tuple(_rm["x1_3"]["chip28"])),
      "at_capacity": dict(chip27=ns["cap27"], growth=ns["g_cap"], chip28=None)}
assert list(PW) == ns["RECON_GRID"]["power_worlds"] and list(CW) == ns["RECON_GRID"]["chip_worlds"], "the worlds changed in the model"
W = {k: DB["weights"][k] for k in ("inside_view", "reconciled")}
# WP111: the reconciled baseline is the stored blend (rounded once from raw), not a sum of the four worlds' 3-decimal stores
stored = {str(y): dict(base_p=G["base"][y - 2026]["p_chips_bind"], inside_view=G["weighted"][str(y)],
                       reconciled=RC["blends"]["reconciled"]["p_chips_bind"][str(y)]) for y in YEARS}

def kw_for(pk, mm):
    kw = dict(pk); v = list(kw.get("grid_mult", BASE["grid_mult"]))
    for t, k in mm.items(): v[t] *= k
    kw["grid_mult"] = v
    return kw
runs = []
for cid, mm in (("base", {}), ("nerc_dc_half", {1: mult[2027], 2: mult[2028]})):
    cells = {}
    for p, pk in PW.items():
        for ch, ck in CW.items():
            cells[(p, ch)] = summarize(simulate(variant(**kw_for(pk, mm), **ck)))
    b = cells[("ours", "ours")]; row = dict(id=cid, grid_mult={str(2026 + t): hround(k, 4) for t, k in mm.items()})
    for y in YEARS:
        t = y - 2026
        row[str(y)] = dict(grid=b[t]["grid"], total_on=b[t]["total_on"], power_ai=b[t]["power_ai"], chip_us=b[t]["chip_us"], gap=b[t]["gap"], base_p=b[t]["p_chips_bind"],
                           **{wn: hround(sum(wt["power"][p] * wt["chips"][ch] * _rawv(cells[(p, ch)][t]["p_chips_bind"]) for p in wt["power"] for ch in wt["chips"]), 4) for wn, wt in W.items()})
    runs.append(row)
    print(cid, {y: (row[str(y)]["total_on"][1], row[str(y)]["base_p"], row[str(y)]["inside_view"], row[str(y)]["reconciled"]) for y in ("2027", "2028")}, f"{time.time() - t0:.0f}s")
    sys.stdout.flush()
rb = runs[0]
for y in ("2027", "2028"):
    assert abs(rb[y]["base_p"] - stored[y]["base_p"]) < 0.0015 and abs(rb[y]["inside_view"] - stored[y]["inside_view"]) < 0.0015 \
        and abs(rb[y]["reconciled"] - stored[y]["reconciled"]) < 0.0015, ("the base run does not give the stored chances", y, rb[y], stored[y])

out = dict(
    about="Dated check of the model's grid hookups by region against NERC's forecasts of peak demand (all loads) by assessment area. "
          "GW of facility capacity at the model's peak use; MW of peak. Labels: NERC values [F]; the region map, the data-center shares and the bear case [E].",
    as_of=N["as_of"], sources=N["sources"], u_peak=U, region_map=RMAP, region_map_note=N["region_map_note"],
    method="Growth in calendar y: for a summer area, (peak y+1 less peak y-1) / 2, the mean of the two summer increases that bracket y; for WECC-Northwest "
           "(winter), the winter y/y+1 less the winter y-1/y. Capacity = growth / peak use (0.75; range 0.65-0.85), the model's own conversion of PJM's filings. "
           "Share needed = the model's median times 0.75 / NERC's growth.",
    regions=regions, totals=tot, pjm_calibration=calib, dc_part=dc_part, freshness=fresh,
    bear=dict(dc_share=bear, basis=N["bear_basis"], cuts=cuts, grid_p50_gw={str(y): grid_p50[y] for y in YEARS},
              grid_mult={str(y): hround(mult[y], 4) for y in YEARS}, runs=runs, stored=stored,
              note="The cut is a grid multiplier for 2027 and 2028 on the model's own draws (all 20 worlds of the reconciliation; a world with its own power path has that path cut). "
                   "Break-even power for 2027 and the slip that makes power the limit: sites/out/site_ledger.json, evidence_2027.breakeven."))
os.makedirs(os.path.dirname(OUT), exist_ok=True)
json.dump(out, open(OUT, "w", encoding="utf-8"), indent=1, ensure_ascii=False)
for y in ("2027", "2028"):
    print(y, {r: (regions[r][y]["model_gw"][1], regions[r][y]["nerc_as_capacity_gw"], regions[r][y]["share_needed"], regions[r][y]["kind"]) for r in RMAP})
    print("  totals", tot[y])
    print("  dc part", {r: dc_part[r][y] for r in ("SERC", "WECC")})
    print("  bear cut", cuts[y])
print("pjm", calib["dc_share_of_nerc_growth"], calib["filings_as_share_of_nerc_growth"], "model needs", calib["model_share_needed"])
print("fresh", {r: (fresh[r]["summer_2026_sra_less_ltra_mw"], fresh[r]["winter_change_mw"], fresh[r]["winter_change_share"]) for r in RMAP})
print("wrote", OUT)
