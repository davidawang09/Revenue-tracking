#!/usr/bin/env python3
"""How new US data-center power is supplied in 2027 and 2028: grid only, hybrid and on-site only (WP30; 2026-12-18).

Rystad Energy's outlook of 9 December 2026 says that about 85% of the data centers due in 2027 rely on the public grid, and
that on-site generation is about a quarter of new installations [F, secondary]. Our model splits 2027 power into grid hookups
and on-site load. The script puts both on one basis and finds where they differ. All values are P50s unless a key says
otherwise; a share is a ratio of P50s [I].

1. Our split by year: grid hookups and on-site load (model/results/gap_results_v4.json, "base"). The bridge part of each
   year's new on-site load (supply/bridge_to_grid/out/bridge_balance.json, "bridge_share_by_cohort_p50") is the hybrid part:
   sites that run on on-site power first and later join the grid. Shares are of grid + on-site, so they add to 100%.
2. Rystad's 2027 figures on our basis: the total with the factors of datapoint rystad_2027 (recon/inputs/outside_reports.json),
   times each share. [I] 85% + 25% = 110%: the two fit only if hybrid sites are in both, so grid only 75%, hybrid 10% and
   on-site only 15%.
3. PJM: Rystad's about 10 GW against our PJM hookups (supply/grid/out/grid_balance.json) and against what PJM's own preview
   of 2026-12-18 implies with the model's conversion: the CRA hybrid path (supply/grid/inputs/grid_inputs.json) from the
   2026 level of PJM's 2026 forecast (gov/out/pjm_b9b.json); calendar year = mean of the July steps of y and y+1, divided by
   peak use (0.85, 0.75, 0.65 give low, mid, high).
4. Combinations against the 2027 break-even (sites/out/site_ledger.json): the lower of each part, the higher of each part,
   and a strict reading in which Rystad's 15% that does not rely on the grid is all of the on-site power. With them, the
   2027 on-site power that our dated documents cover (permits with a tenant and a date, and owner dates; nameplate in the
   ledger, turned into load with the 2027 overbuild ratio of the bridge balance).
5. A ladder of outside on-site shares ("mix_2027" in recon/inputs/outside_reports.json) next to ours.

Writes recon/out/mix_check.json. It changes no model output. Run after recon/build_recon.py.
Usage: python3 -I recon/mix_check.py
"""
import json, os
import os as _os, sys as _sys  # noqa: E401  WP109: one rounding rule for every script
_sys.path.insert(0, _os.path.join(_os.path.dirname(_os.path.abspath(__file__)), "..", "lib"))
from hround import hround  # noqa: E402  (lib/hround.py: round half-up on a tie, as the doc does)

HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
def J(p): return json.load(open(os.path.join(ROOT, p), encoding="utf-8"))
DB = J("recon/inputs/outside_reports.json"); G = J("model/results/gap_results_v4.json")
BB = J("supply/bridge_to_grid/out/bridge_balance.json"); GB = J("supply/grid/out/grid_balance.json")
GI = J("supply/grid/inputs/grid_inputs.json"); B9 = J("gov/out/pjm_b9b.json"); SL = J("sites/out/site_ledger.json")
OUT = os.path.join(HERE, "out", "mix_check.json")
MIX = DB["mix_2027"]; RY = MIX["rystad_2027"]
DP = {d["id"]: d for d in DB["datapoints"]}; SRC = {s["id"]: s for s in DB["sources"]}
BASE = {r["year"]: r for r in G["base"]}; SUMS = G["recon_sums"]


def r2(x): return hround(float(x), 2)
def r3(x): return hround(float(x), 3)


# ---------------------------------------------------------------- 1. our split
def split(y):
    b = BASE[y]
    grid, onsite = b["grid"][1], b["btm_load"][1]
    bsh = BB["bridge_share_by_cohort_p50"][str(y)]
    hybrid = onsite * bsh
    parts = grid + onsite
    return {"grid_hookups_gw": grid, "onsite_load_gw": onsite, "bridge_share_of_new_onsite": bsh,
            "hybrid_gw": r2(hybrid), "onsite_only_gw": r2(onsite - hybrid), "grid_reliant_gw": r2(grid + hybrid),
            "grid_plus_onsite_gw": r2(parts), "total_on_p50_gw": b["total_on"][1],
            "ranges_p10_p50_p90": {"grid_hookups_gw": b["grid"], "onsite_load_gw": b["btm_load"], "total_on_gw": b["total_on"]},
            "shares": {"grid_only": r3(grid / parts), "hybrid": r3(hybrid / parts), "onsite_only": r3((onsite - hybrid) / parts),
                       "onsite_all": r3(onsite / parts), "grid_reliant": r3((grid + hybrid) / parts)}}


OURS = {str(y): split(y) for y in (2027, 2028)}
s5 = {k: SUMS[k]["2026_2030"][1] for k in ("grid", "btm")}
OURS["2026_2030"] = {"grid_hookups_gw": s5["grid"], "onsite_load_gw": s5["btm"],
                     "shares": {"onsite_all": r3(s5["btm"] / (s5["grid"] + s5["btm"]))}}

# ---------------------------------------------------------------- 2. Rystad's 2027 figures on our basis
d = DP[RY["datapoint"]]
tot = [d["lo"] * d["factor_lo"], d["hi"] * d["factor_hi"]]
g_rel, on_all = RY["grid_reliant_share"], RY["onsite_share"]
sh = {"grid_reliant": g_rel, "onsite_all": on_all, "onsite_only": r3(1 - g_rel), "hybrid": r3(on_all - (1 - g_rel)),
      "grid_only": r3(1 - on_all)}
assert sh["hybrid"] >= 0, "the two shares do not overlap: no hybrid reading"
RYB = {"total_gw": [r2(x) for x in tot], "shares": sh}
for k, v in sh.items():
    RYB[k + "_gw"] = [r2(v * x) for x in tot]
RYB["pjm_gw"] = [r2(RY["pjm_gw"] * d["factor_lo"]), r2(RY["pjm_gw"] * d["factor_hi"])]
RYB["grid_reliant_outside_pjm_gw"] = [r2(a - b) for a, b in zip(RYB["grid_reliant_gw"], RYB["pjm_gw"])]


def place(v, rng):
    lo, hi = rng
    if v < lo:
        return {"position": "below", "gap_gw": r2(v - lo)}
    if v > hi:
        return {"position": "above", "gap_gw": r2(v - hi)}
    return {"position": "inside", "gap_gw": 0.0}


o7 = OURS["2027"]
pjm_ours = GB["regions"]["PJM"]["2027"]
COMPARE = {
    "total": dict(ours=o7["total_on_p50_gw"], rystad=RYB["total_gw"], **place(o7["total_on_p50_gw"], RYB["total_gw"])),
    "grid_reliant": dict(ours=o7["grid_reliant_gw"], rystad=RYB["grid_reliant_gw"], **place(o7["grid_reliant_gw"], RYB["grid_reliant_gw"])),
    "grid_only": dict(ours=o7["grid_hookups_gw"], rystad=RYB["grid_only_gw"], **place(o7["grid_hookups_gw"], RYB["grid_only_gw"])),
    "hybrid": dict(ours=o7["hybrid_gw"], rystad=RYB["hybrid_gw"], **place(o7["hybrid_gw"], RYB["hybrid_gw"])),
    "onsite_all": dict(ours=o7["onsite_load_gw"], rystad=RYB["onsite_all_gw"], **place(o7["onsite_load_gw"], RYB["onsite_all_gw"])),
    "onsite_only": dict(ours=o7["onsite_only_gw"], rystad=RYB["onsite_only_gw"], **place(o7["onsite_only_gw"], RYB["onsite_only_gw"])),
    "pjm": dict(ours=pjm_ours[1], ours_p10_p90=[pjm_ours[0], pjm_ours[2]], rystad=RYB["pjm_gw"], **place(pjm_ours[1], RYB["pjm_gw"])),
}
outside_pjm = r2(o7["grid_reliant_gw"] - pjm_ours[1])
COMPARE["grid_reliant_outside_pjm"] = dict(ours=outside_pjm, rystad=RYB["grid_reliant_outside_pjm_gw"],
                                           note="Ours: grid-reliant power less our PJM hookups; the bridge power in PJM is small and left in [I].",
                                           **place(outside_pjm, RYB["grid_reliant_outside_pjm_gw"]))

# ---------------------------------------------------------------- 3. PJM: Rystad, ours, and PJM's own preview
cra = GI["ws19_2029_2030"]["cross_checks"]["cra_pjm_dc_hybrid_20261218_gw"]["hybrid"]
lvl26 = B9["rto"]["2026"] / 1000.0
step27, step28 = cra["2027"] - lvl26, cra["2028"] - cra["2027"]
u = GI["pjm"]["u_peak"]                                    # [0.65, 0.75, 0.85]
mean_step = (step27 + step28) / 2.0
preview = [r2(mean_step / u[2]), r2(mean_step / u[1]), r2(mean_step / u[0])]
PJM = {"ours_hookups_2027_gw": pjm_ours, "rystad_2027_gw": RYB["pjm_gw"],
       "preview": {"cra_hybrid_july_peak_gw": {"2027": cra["2027"], "2028": cra["2028"]}, "pjm_2026_forecast_level_2026_gw": lvl26,
                   "july_steps_gw": {"2027": r2(step27), "2028": r2(step28)}, "u_peak": u,
                   "implied_hookups_2027_gw_low_mid_high": preview},
       "model_july_steps_gw": {"2027": GI["pjm"]["inc_2027_mw"][1] / 1000.0, "2028": GI["pjm"]["inc_2028_mw"][1] / 1000.0},
       "rystad_minus_ours_gw": [r2(x - pjm_ours[1]) for x in RYB["pjm_gw"]],
       "preview_mid_minus_ours_gw": r2(preview[1] - pjm_ours[1]),
       "rystad_minus_preview_mid_gw": [r2(x - preview[1]) for x in RYB["pjm_gw"]],
       "rystad_minus_preview_high_gw": [r2(x - preview[2]) for x in RYB["pjm_gw"]]}

# ---------------------------------------------------------------- 4. combinations against the 2027 break-even
be = SL["breakeven_2027"]["power_switched_on_gw"]
ev = SL["evidence_2027"]["breakeven"]
OB27 = BB["ob_by_year_p10_p50_p90"]["2027"][1]               # nameplate / facility load, 2027 fleet
lower = o7["grid_reliant_gw"] if o7["grid_reliant_gw"] < RYB["grid_reliant_gw"][0] else RYB["grid_reliant_gw"][0]
lower_on = min(o7["onsite_only_gw"], RYB["onsite_only_gw"][0])
upper = max(o7["grid_reliant_gw"], RYB["grid_reliant_gw"][1]) + max(o7["onsite_only_gw"], RYB["onsite_only_gw"][1])
strict = [o7["grid_hookups_gw"] + x for x in RYB["onsite_only_gw"]]
COMBOS = {
    "breakeven_2027_gw": be,
    "lower_of_each_part": {"gw": r2(lower + lower_on), "vs_breakeven_gw": r2(lower + lower_on - be),
                           "parts": {"grid_reliant_gw": r2(lower), "onsite_only_gw": r2(lower_on)}},
    "higher_of_each_part": {"gw": r2(upper), "vs_breakeven_gw": r2(upper - be)},
    "strict_reading": {"gw": [r2(x) for x in strict], "vs_breakeven_gw": [r2(x - be) for x in strict],
                       "note": "Our grid hookups plus Rystad's 15% (low and high basis), with no hybrid power: the bridge power is not counted."},
    "evidence_2027_onsite": dict({k: ev[k] for k in ("grid_median_gw", "onsite_load_needed_gw", "onsite_nameplate_needed_gw",
                                                      "permits_issued_with_tenant_and_date_gw", "owner_dated_gw", "pending_permits_gw")},
                                 note="The permit and owner figures are nameplate. Load = nameplate / the 2027 overbuild ratio (P50).",
                                 ob_2027_p50=OB27,
                                 documented_nameplate_gw=[r2(x + ev["owner_dated_gw"]) for x in ev["permits_issued_with_tenant_and_date_gw"]],
                                 documented_load_gw=[r2((x + ev["owner_dated_gw"]) / OB27) for x in ev["permits_issued_with_tenant_and_date_gw"]]),
}

# ---------------------------------------------------------------- 5. ladder of on-site shares
LADDER = [dict(r, publisher=SRC[r["source"]]["publisher"], date=SRC[r["source"]]["date"]) for r in MIX["share_ladder"]]
LADDER += [{"id": "ours_2027", "period": "2027", "share": OURS["2027"]["shares"]["onsite_all"], "measure": "our on-site load, share of new power",
            "comparable": True, "publisher": "ours"},
           {"id": "ours_2028", "period": "2028", "share": OURS["2028"]["shares"]["onsite_all"], "measure": "our on-site load, share of new power",
            "comparable": True, "publisher": "ours"},
           {"id": "ours_2026_2030", "period": "2026-2030", "share": OURS["2026_2030"]["shares"]["onsite_all"],
            "measure": "our on-site load, share of new power", "comparable": True, "publisher": "ours"}]
LADDER.sort(key=lambda r: r["share"])

out = {"_about": "WP30 (2026-12-18): our 2027 and 2028 split of new US data-center power into grid only, hybrid (bridge power at sites "
                 "that later join the grid) and on-site only, against Rystad Energy's 2027 shares on our basis, PJM's own preview, the "
                 "2027 break-even and a ladder of outside on-site shares. P50s; a share is a ratio of P50s [I]. Built by recon/mix_check.py.",
       "ours": OURS, "rystad_2027_on_our_basis": RYB, "rystad_as_published": RY["as_published"], "rystad_reading": RY["reading"],
       "compare_2027": COMPARE, "pjm_2027": PJM, "combos_2027": COMBOS, "onsite_share_ladder": LADDER,
       "sources": {"rystad": RY["links"], "pjm_preview": "https://www.pjm.com/-/media/DotCom/committees-groups/subcommittees/las/2026/20261218/20261218-item-04---pjm-large-load-adjustments-2027-load-forecast-presentation.pdf"}}
json.dump(out, open(OUT, "w", encoding="utf-8"), indent=1, ensure_ascii=False)

print("ours 2027:", {k: o7[k] for k in ("grid_hookups_gw", "hybrid_gw", "onsite_only_gw", "grid_reliant_gw", "onsite_load_gw")}, o7["shares"])
print("ours 2028:", OURS["2028"]["shares"], "2026-2030 on-site share:", OURS["2026_2030"]["shares"]["onsite_all"])
print("rystad 2027 on our basis:", {k: v for k, v in RYB.items() if k.endswith("_gw")})
for k, v in COMPARE.items():
    print("  %-26s ours %-6s rystad %-14s %s %s" % (k, v["ours"], v["rystad"], v["position"], v["gap_gw"]))
print("pjm:", {k: PJM[k] for k in ("rystad_minus_ours_gw", "preview_mid_minus_ours_gw", "rystad_minus_preview_mid_gw", "rystad_minus_preview_high_gw")},
      "preview implied:", preview, "steps:", PJM["preview"]["july_steps_gw"])
print("combos:", json.dumps({k: v for k, v in COMBOS.items() if k != "evidence_2027_onsite"}))
print("evidence:", COMBOS["evidence_2027_onsite"])
print("ladder:", [(r["id"], r["period"], r["share"]) for r in LADDER])
