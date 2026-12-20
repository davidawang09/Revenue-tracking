"""WS9 mechanical crews check (WP40, 2026-12-18): do pipefitters, HVAC mechanics or sheet metal workers bind
before electricians on our build in 2027-2028?

WS9 (supply/labor/build_labor.py) models electricians only. SemiAnalysis's labor model (2026-12-12) gives the
mechanical trade about 23% of site hours against 40% for the electrical trade, and says fewer HVAC mechanics than
electricians can do data-center work. This check closes that gap with BLS counts and seeded draws.

Method (seeded draws; reads the committed WS9 output and does not re-run it):
  1. Electricians  need in each year = two-piece lognormal fitted to WS9's P10/P50/P90 (year-to-year correlation
                   0.8, as in WS9); cap = max share x construction-electrician pool (two-piece fits to WS9's
                   P10/P50/P90). This reduced form is checked against WS9's own P(bind).
  2. Mechanical    need = electrician need x [(1 - plant share) x campus ratio + plant share x plant ratio];
                   pool = BLS jobs x the share at plumbing/HVAC contractors plus the self-employed (plumbers and
                   pipefitters; HVAC mechanics) or the construction share (sheet metal), grown to the year;
                   cap = the same max-share draw x the relative capable share x the pool.
  3. Compare       P(each trade binds), P(either binds), P(mechanical binds first), and the capable share at which
                   both trades are equally tight (break-even).
  4. Scale         WS9's P(bind) x (P(either) / P(electricians)) in the reduced form = the lift from adding
                   mechanical crews.
  5. Texas         plumbers, pipefitters and HVAC mechanics per electrician, Texas against the US.

Usage: python3 -I supply/labor/mechanical_check.py supply/labor/inputs/mechanical_inputs.json supply/labor/out
Reads: supply/labor/out/labor_balance.json, supply/labor/out/labor_outside_check.json (Texas seats)
Writes: <out_dir>/mechanical_check.json and <out_dir>/mechanical_check.md
"""
import json
import math
import os
import sys
from decimal import Decimal, ROUND_HALF_UP

import numpy as np
import os as _os, sys as _sys  # noqa: E401  WP109: one rounding rule for every script
_sys.path.insert(0, _os.path.join(_os.path.dirname(_os.path.abspath(__file__)), "..", "..", "lib"))
from hround import hq  # noqa: E402  (lib/hround.py: round half-up on a tie, as the doc does)

inp_path, out_dir = sys.argv[1:3]
HERE = os.path.dirname(os.path.abspath(__file__))
P = json.load(open(inp_path))
LB = json.load(open(os.path.join(HERE, "out", "labor_balance.json")))
Z90 = 1.2815515655446004
YEARS = (2027, 2028)


def rh(x, nd=0):
    """Round half up (the doc's rule)."""
    q = Decimal(1).scaleb(-nd)
    v = hq(Decimal(str(float(x))), q)
    return int(v) if nd == 0 else float(v)


def two_piece(z, p10, p50, p90, log=False):
    """Two-piece normal (or lognormal) that hits the given P10, P50 and P90 exactly."""
    if log:
        lo, hi = math.log(p50 / p10) / Z90, math.log(p90 / p50) / Z90
        return p50 * np.exp(np.where(z < 0, lo * z, hi * z))
    lo, hi = (p50 - p10) / Z90, (p90 - p50) / Z90
    return p50 + np.where(z < 0, lo * z, hi * z)


def q3(a, nd=1):
    return [rh(v, nd) for v in np.percentile(a, [10, 50, 90])]


def pr(mask):
    """Share of the draws. Stored at 5 decimals, which is exact for 50,000 draws (WP102: was 4 decimals, so a percent
    shown at one decimal was rounded twice)."""
    return rh(float(np.mean(mask)), 5)


def pct(x, nd=0):
    """A share as a percent string, rounded half up once from the stored share. A value exactly on a rounding edge
    shows one more decimal (the WP93 rule), so 0.215 shows as 21.5%, not 22%."""
    v100 = Decimal(str(float(x))) * 100
    if (v100.scaleb(nd) % 1) == Decimal("0.5"):
        nd += 1
    v = rh(float(v100), nd)
    return ("{}%" if nd == 0 else "{:." + str(nd) + "f}%").format(v)


N, seed = P["draws"], P["seed"]
rng = np.random.default_rng(seed)
z = {k: rng.standard_normal(N) for k in ("need27", "need28_ind", "share", "epool", "growth", "sm", "r", "rp", "c",
                                         "share_m")}
rho = 0.8
z["need28"] = rho * z["need27"] + math.sqrt(1 - rho * rho) * z["need28_ind"]
zneed = {2027: z["need27"], 2028: z["need28"]}

max_share = np.clip(two_piece(z["share"], *P["max_share"]), 0.08, 0.40)
growth = np.clip(two_piece(z["growth"], *P["pool_growth_per_year"]), 0.0, 0.03)
sm_share = np.clip(two_piece(z["sm"], *P["occupations"]["sheet_metal_workers"]["construction_share"]), 0.3, 0.9)
r_dc = np.clip(two_piece(z["r"], *P["need_ratio_mech_to_elec"]), 0.35, 1.0)
r_pl = np.clip(two_piece(z["rp"], *P["plant_need_ratio_mech_to_elec"]), 0.6, 3.0)
cap_f = np.clip(two_piece(z["c"], *P["capable_factor_mech_to_elec"]), 0.25, 1.25)

occ = P["occupations"]
pl, hv, sm = occ["plumbers_pipefitters_steamfitters"], occ["hvacr_mechanics_installers"], occ["sheet_metal_workers"]
base_pl = pl["jobs"] * (pl["contractor_share"] + pl["self_employed_share"]) / 1000.0
base_hv = hv["jobs"] * (hv["contractor_share"] + hv["self_employed_share"]) / 1000.0

res = {}
for y in YEARS:
    d = LB["demand_fte"][str(y)]
    need_e = two_piece(zneed[y], *d["total"], log=True)
    pool_e = two_piece(z["epool"], *d["pool_thousand"])
    cap_e = max_share * pool_e
    plant_share = d["onsite_plants"][1] / d["total"][1]
    r_eff = (1 - plant_share) * r_dc + plant_share * r_pl
    need_m = need_e * r_eff
    pool_m = (base_pl * (1 + growth) ** (y - pl["jobs_year"]) + base_hv * (1 + growth) ** (y - hv["jobs_year"])
              + sm["jobs"] / 1000.0 * sm_share * (1 + growth) ** (y - sm["jobs_year"]))
    cap_m = max_share * cap_f * pool_m
    e, m = need_e > cap_e, need_m > cap_m
    ratio_e, ratio_m = need_e / cap_e, need_m / cap_m
    c_star = r_eff * pool_e / pool_m
    res[y] = dict(need_e=need_e, cap_e=cap_e, pool_e=pool_e, need_m=need_m, pool_m=pool_m, cap_m=cap_m, e=e, m=m,
                  ratio_e=ratio_e, ratio_m=ratio_m, c_star=c_star, r_eff=r_eff, plant_share=plant_share)

ws9_p = LB["balance"]["p_bind"]
out = {
    "_about": ("WP40 (2026-12-18): mechanical crews (plumbers and pipefitters, HVAC mechanics, sheet metal workers) "
               "against electricians on our build. Reduced form over {:,} seeded draws (seed {}); reads "
               "supply/labor/out/labor_balance.json (WS9) and does not re-run it. Thousand FTE; P10/P50/P90.").format(N, seed),
    "pools_2025_thousand": {
        "plumbers_pipefitters_at_contractors_and_self_employed": rh(base_pl, 1),
        "hvacr_at_contractors_and_self_employed": rh(base_hv, 1),
        "sheet_metal_in_construction_2024": q3(sm["jobs"] / 1000.0 * sm_share),
        "electricians_ws9_2025": LB["demand_fte"]["2025"]["pool_thousand"],
    },
    "years": {},
}
for y in YEARS:
    r = res[y]
    both_binds = r["e"] & r["m"]
    out["years"][str(y)] = {
        "electricians": {
            "need": q3(r["need_e"]), "cap": q3(r["cap_e"]), "cap_ws9": LB["demand_fte"][str(y)]["cap_thousand"],
            "need_over_cap": q3(r["ratio_e"], 2), "p_bind_reduced_form": pr(r["e"]), "p_bind_ws9": ws9_p[str(y)],
        },
        "mechanical": {
            "plant_share_of_need": rh(r["plant_share"], 3), "need_ratio_to_electricians": q3(r["r_eff"], 3),
            "need": q3(r["need_m"]), "pool": q3(r["pool_m"]), "cap": q3(r["cap_m"]),
            "need_over_cap": q3(r["ratio_m"], 2), "p_bind": pr(r["m"]),
        },
        "p_either_binds": pr(r["e"] | r["m"]),
        "p_both_bind": pr(both_binds),
        "p_mechanical_only": pr(r["m"] & ~r["e"]),
        "p_mechanical_tighter_than_electricians": pr(r["ratio_m"] > r["ratio_e"]),
        "break_even_capable_factor": q3(r["c_star"], 2),
        "lift_either_over_electricians": rh(float(np.mean(r["e"] | r["m"]) / np.mean(r["e"])), 3),
        "ws9_p_bind_with_mechanical": rh(ws9_p[str(y)] * float(np.mean(r["e"] | r["m"]) / np.mean(r["e"])), 4),
    }
e_any = res[2027]["e"] | res[2028]["e"]
m_any = res[2027]["m"] | res[2028]["m"]
lift_any = float(np.mean(e_any | m_any) / np.mean(e_any))
out["either_year"] = {
    "p_electricians_reduced_form": pr(e_any), "p_mechanical": pr(m_any), "p_either_trade": pr(e_any | m_any),
    "p_electricians_ws9": ws9_p["2027_or_2028"], "ws9_with_mechanical": rh(ws9_p["2027_or_2028"] * lift_any, 4),
}

# sensitivities (2028; the same draws with one input held fixed)
r28 = res[2028]
sens = {"capable_factor": {}, "campus_need_ratio": {}, "max_share_both_trades": {}}
for c in (0.4, 0.5, 0.6, 0.75, 1.0):
    cap_m = max_share * c * r28["pool_m"]
    sens["capable_factor"]["{:.2f}".format(c)] = {"p_mechanical": pr(r28["need_m"] > cap_m),
                                                  "p_either": pr(r28["e"] | (r28["need_m"] > cap_m))}
d28 = LB["demand_fte"]["2028"]
ps28 = r28["plant_share"]
for rr in (0.5, 0.575, 0.75):
    need_m = r28["need_e"] * ((1 - ps28) * rr + ps28 * r_pl)
    sens["campus_need_ratio"]["{:.3f}".format(rr)] = {"p_mechanical": pr(need_m > r28["cap_m"]),
                                                      "p_either": pr(r28["e"] | (need_m > r28["cap_m"]))}
for ms in (0.15, 0.20, 0.25, 0.30):
    ce, cm = ms * r28["pool_e"], ms * cap_f * r28["pool_m"]
    sens["max_share_both_trades"]["{:.2f}".format(ms)] = {
        "p_electricians": pr(r28["need_e"] > ce), "p_mechanical": pr(r28["need_m"] > cm),
        "p_either": pr((r28["need_e"] > ce) | (r28["need_m"] > cm))}
# bear case: low capable share and heavy liquid cooling together
need_m = r28["need_e"] * ((1 - ps28) * 0.75 + ps28 * r_pl)
cap_m = max_share * 0.5 * r28["pool_m"]
m_st = need_m > cap_m
sens["stress_capable_0.50_campus_ratio_0.75"] = {
    "p_mechanical": pr(m_st), "p_either": pr(r28["e"] | m_st),
    "ws9_p_bind_with_mechanical": rh(ws9_p["2028"] * float(np.mean(r28["e"] | m_st) / np.mean(r28["e"])), 4)}
# robustness: a separate max-share draw for the mechanical trades (less correlation between the two binds)
ms_m = np.clip(two_piece(z["share_m"], *P["max_share"]), 0.08, 0.40)
m_ind = r28["need_m"] > ms_m * cap_f * r28["pool_m"]
sens["max_share_drawn_separately"] = {
    "p_mechanical": pr(m_ind), "p_either": pr(r28["e"] | m_ind),
    "ws9_p_bind_with_mechanical": rh(ws9_p["2028"] * float(np.mean(r28["e"] | m_ind) / np.mean(r28["e"])), 4)}
out["sensitivity_2028"] = sens

# Texas: plumbers, pipefitters and HVAC mechanics per electrician, Texas against the US (wage-and-salary counts)
tx = P["texas"]
us_e = 749.545
us_m = pl["jobs"] / 1000.0 * (1 - pl["self_employed_share"]) + hv["jobs"] / 1000.0 * (1 - hv["self_employed_share"])
tx_ratio = (tx["plumbers_pipefitters"] + tx["hvacr"]) / tx["electricians"]
us_ratio = us_m / us_e
OC = json.load(open(os.path.join(HERE, "out", "labor_outside_check.json")))
sa_tx = [r for r in OC["states"] if r["state"] == "TX"][0]["semianalysis_electrician_seats"]
tx_mech_seats = sa_tx * float(np.median(res[2027]["r_eff"]))
out["texas"] = {
    "mechanical_per_electrician_tx": rh(tx_ratio, 2), "mechanical_per_electrician_us": rh(us_ratio, 2),
    "tx_mechanical_tightness_vs_us": rh(us_ratio / tx_ratio, 2),
    "semianalysis_tx_electrician_seats_dec_2027": sa_tx,
    "implied_tx_mechanical_seats": int(rh(tx_mech_seats, -3)),
    "share_of_tx_electricians_pct": rh(100.0 * sa_tx / tx["electricians"]),
    "share_of_tx_plumbers_pipefitters_hvac_pct": rh(100.0 * tx_mech_seats / (tx["plumbers_pipefitters"] + tx["hvacr"])),
    "note": ("Plumbers, pipefitters and HVAC mechanics per electrician (sheet metal left out: no Texas count). "
             "Texas has fewer mechanical workers per electrician than the US, so a Texas campus finds mechanical "
             "crews about {:.0%} tighter, relative to electricians, than the national figures show. The Texas "
             "plumber count is uncertain (F2).").format(us_ratio / tx_ratio - 1),
}

y27, y28 = out["years"]["2027"], out["years"]["2028"]
out["verdict"] = (
    "Mechanical crews bind less often than electricians on our build: P(bind) {m27} in 2027 and {m28} in 2028 "
    "against {e27} and {e28} for electricians in the same draws (WS9: {w27} and {w28}). The mechanical "
    "pool is larger ({pm}k against {pe}k in 2028 at P50) and the need is smaller ({nm}k against {ne}k). "
    "Mechanical crews are the tighter trade in {first} of 2028 draws: only when fewer than about {cs} as many of "
    "their workers as electricians can do data-center work (P50 break-even). Both trades bind in the same high-build "
    "draws, so adding mechanical crews lifts WS9's P(bind) from {w28} to {w28m} in 2028 (either year: "
    "{wa} to {wam}). The base case does not change."
).format(m27=pct(y27["mechanical"]["p_bind"]), m28=pct(y28["mechanical"]["p_bind"]),
         e27=pct(y27["electricians"]["p_bind_reduced_form"]), e28=pct(y28["electricians"]["p_bind_reduced_form"]),
         w27=pct(ws9_p["2027"]), w28=pct(ws9_p["2028"]), pm=rh(y28["mechanical"]["pool"][1]),
         pe=rh(LB["demand_fte"]["2028"]["pool_thousand"][1]), nm=rh(y28["mechanical"]["need"][1]),
         ne=rh(y28["electricians"]["need"][1]), first=pct(y28["p_mechanical_tighter_than_electricians"]),
         cs=pct(y28["break_even_capable_factor"][1]), w28m=pct(y28["ws9_p_bind_with_mechanical"]),
         wa=pct(out["either_year"]["p_electricians_ws9"]), wam=pct(out["either_year"]["ws9_with_mechanical"]))
out["caveats"] = [
    "The relative capable share (0.50-1.00, P50 0.75) is our judgment (S): no public figure. It drives the answer.",
    "BLS counts lump residential plumbers with industrial pipefitters; data-center and gas-plant piping uses the second group.",
    "Liquid cooling moves work from sheet metal (ducts) to pipefitters (coolant loops); the campus need ratio goes up to 0.75 in the draws.",
    "Commissioning, test and balance at the end of a build need a few skilled HVAC technicians; a shortage there is a local delay risk that a national count does not show.",
]
os.makedirs(out_dir, exist_ok=True)
json.dump(out, open(os.path.join(out_dir, "mechanical_check.json"), "w"), indent=1)

md = ["# Mechanical crews against electricians (WP40, 2026-12-18)", "",
      "Reduced form over {:,} seeded draws on WS9's need and cap. Thousand FTE, P50 (P10-P90).".format(N), "",
      "| Year | Trade | Need | Cap | Need / cap | P(bind) |", "|---|---|---|---|---|---|"]
for y in YEARS:
    yy = out["years"][str(y)]
    for name, key, p in (("Electricians", "electricians", yy["electricians"]["p_bind_reduced_form"]),
                         ("Mechanical", "mechanical", yy["mechanical"]["p_bind"])):
        t = yy[key]
        md.append("| {} | {} | {} ({}-{}) | {} ({}-{}) | {} ({}-{}) | {} |".format(
            y, name, t["need"][1], t["need"][0], t["need"][2], t["cap"][1], t["cap"][0], t["cap"][2],
            t["need_over_cap"][1], t["need_over_cap"][0], t["need_over_cap"][2], pct(p, 1)))
md += ["", "| Measure | 2027 | 2028 |", "|---|---|---|"]
for lab, key in (("P(either trade binds)", "p_either_binds"), ("P(mechanical binds, electricians do not)", "p_mechanical_only"),
                 ("P(mechanical is the tighter trade)", "p_mechanical_tighter_than_electricians"),
                 ("WS9 P(bind) with mechanical added", "ws9_p_bind_with_mechanical")):
    md.append("| {} | {} | {} |".format(lab, pct(y27[key], 1), pct(y28[key], 1)))
md.append("| Break-even capable factor, P50 (P10-P90) | {:.2f} ({:.2f}-{:.2f}) | {:.2f} ({:.2f}-{:.2f}) |".format(
    *(y27["break_even_capable_factor"][i] for i in (1, 0, 2)), *(y28["break_even_capable_factor"][i] for i in (1, 0, 2))))
md += ["", "2028 sensitivity, P(mechanical binds) by relative capable share: " + ", ".join(
    "{} -> {}".format(k, pct(v["p_mechanical"], 1)) for k, v in sens["capable_factor"].items()), "",
       "Bear case (capable share 0.50 and campus need ratio 0.75 together): P(mechanical binds) {} in 2028; "
       "WS9 P(bind) with mechanical {}.".format(pct(sens["stress_capable_0.50_campus_ratio_0.75"]["p_mechanical"], 1),
                                               pct(sens["stress_capable_0.50_campus_ratio_0.75"]["ws9_p_bind_with_mechanical"], 1)), "",
       "Texas: {:.2f} plumbers, pipefitters and HVAC mechanics per electrician against {:.2f} in the US. SemiAnalysis's "
       "Texas peak of {:,} electrician seats implies about {:,} mechanical seats: {}% of Texas plumbers, pipefitters and "
       "HVAC mechanics against {}% of Texas electricians.".format(
           out["texas"]["mechanical_per_electrician_tx"], out["texas"]["mechanical_per_electrician_us"], sa_tx,
           out["texas"]["implied_tx_mechanical_seats"], out["texas"]["share_of_tx_plumbers_pipefitters_hvac_pct"],
           out["texas"]["share_of_tx_electricians_pct"]), "",
       "Verdict: " + out["verdict"], ""] + ["Caveat: " + c for c in out["caveats"]] + [""]
open(os.path.join(out_dir, "mechanical_check.md"), "w").write("\n".join(md))
print(json.dumps({"2027": y27, "2028": y28, "either_year": out["either_year"], "texas": out["texas"],
                  "sens": sens}, indent=0)[:6000])
print(out["verdict"])
