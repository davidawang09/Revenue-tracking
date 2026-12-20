"""WS9 outside check (WP39, 2026-12-18): SemiAnalysis's labor model against our electrician model.

Question: do SemiAnalysis's labor numbers (newsletter of 2026-12-12) change our labor answer for 2027-2028?

Method (no random draws; reads the committed WS9 output and does not re-run it):
  1. Intensity  SemiAnalysis's craft hours per MW of critical IT x the electricians' share of craft hours, divided
                by facility MW per IT MW -> electrician hours per facility MW. The low end pairs the low share with
                the high facility factor; the high end pairs the high share with the low factor.
  2. Demand     our electrician FTE in 2027 and 2028 x (SemiAnalysis's hours / our hours for that year's cohort).
                SemiAnalysis holds today's building practice fixed, so it is set against our cohort hours, which
                already include our prefab decline.
  3. Supply     SemiAnalysis's electricians in the busiest month less the seats it leaves empty at today's pay =
                the electricians sites can draw at today's pay (low, central and high travel response). Ours: the
                cap = the most the construction-electrician pool lets data-center sites take.
  4. Rent       SemiAnalysis's premium per IT MW / facility factor x our power switched on x the share of the
                premium that is rent [E] vs our wage-premium rent (rent-model part x the labor link's volume and
                spot index, P50 x P50).
  5. States     SemiAnalysis's state peaks against our state electrician estimates.

Usage: python3 -I supply/labor/outside_check.py supply/labor/inputs/outside_check_inputs.json supply/labor/out
Reads: supply/labor/out/labor_balance.json, model/results/gap_results_v4.json, supply/rent/out/rent_balance.json
Writes: <out_dir>/labor_outside_check.json and <out_dir>/labor_outside_check.md
"""
import json
import math
import os
import sys
from decimal import Decimal, ROUND_HALF_UP
import os as _os, sys as _sys  # noqa: E401  WP109: one rounding rule for every script
_sys.path.insert(0, _os.path.join(_os.path.dirname(_os.path.abspath(__file__)), "..", "..", "lib"))
from hround import hq  # noqa: E402  (lib/hround.py: round half-up on a tie, as the doc does)

inp_path, out_dir = sys.argv[1:3]
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, "..", "..")
P = json.load(open(inp_path))
LB = json.load(open(os.path.join(HERE, "out", "labor_balance.json")))
GAP = json.load(open(os.path.join(ROOT, "model", "results", "gap_results_v4.json")))
RENT = json.load(open(os.path.join(ROOT, "supply", "rent", "out", "rent_balance.json")))
SA = P["semianalysis"]


def rh(x, nd=0):
    """Round half up (the doc's rule)."""
    q = Decimal(1).scaleb(-nd)
    v = hq(Decimal(str(x)), q)
    return int(v) if nd == 0 else float(v)


def k(x):
    """Thousands, to the nearest thousand, as text."""
    return "{:,}".format(rh(x / 1000.0) * 1000)


f_lo, f_hi = P["it_to_facility"]
s_lo, s_hi = SA["electrician_share_of_craft_hours"]
craft = SA["craft_hours_per_it_mw"]
base = {r["year"]: r for r in GAP["base"]}
power_on = {y: base[y]["total_on"][1] for y in (2027, 2028)}

# 1. intensity
sa_e = [craft * s_lo / f_hi, craft * s_hi / f_lo]
sa_craft_fac = [craft / f_hi, craft / f_lo]
ours_e26 = LB["electrician_hours_per_facility_mw"]["electricians_2026"]
ours_e28 = LB["electrician_hours_per_facility_mw"]["electricians_2028"]
ours_craft26 = LB["electrician_hours_per_facility_mw"]["craft_all_trades_2026"]
ours_e27_p50 = math.sqrt(ours_e26[1] * ours_e28[1])  # 2027 cohort: geometric mid of the 2026 and 2028 cohorts [E]
intensity = {
    "semianalysis_electrician_hours_per_facility_mw": [rh(v) for v in sa_e],
    "semianalysis_craft_hours_per_facility_mw": [rh(v) for v in sa_craft_fac],
    "ours_electrician_hours_per_facility_mw_2026_p10_p50_p90": ours_e26,
    "ours_electrician_hours_per_facility_mw_2028_p10_p50_p90": ours_e28,
    "ours_craft_hours_per_facility_mw_2026_p10_p50_p90": ours_craft26,
    "ratio_to_ours_p50_2026_cohort": [rh(v / ours_e26[1], 2) for v in sa_e],
    "ratio_to_ours_p50_2028_cohort": [rh(v / ours_e28[1], 2) for v in sa_e],
    "semianalysis_inside_our_p10_p90_2026": bool(ours_e26[0] <= sa_e[0] and sa_e[1] <= ours_e26[2]),
    "craft_ratio_to_ours_p50": [rh(v / ours_craft26[1], 2) for v in sa_craft_fac],
    "_note": "Our electrician share (45%, ABC: electrical work is about half of all labor) counts the whole electrical trade; SemiAnalysis's 27-31% counts electricians only. Our all-trade hours are lower, our share higher; on electricians the two land close.",
}

# 2. demand on our build
demand = {}
for y, coh in ((2027, ours_e27_p50), (2028, ours_e28[1])):
    ours = LB["demand_fte"][str(y)]["total"]
    sa_on_ours = [ours[1] * v / coh for v in sa_e]
    demand[str(y)] = {
        "ours_thousand_fte_p10_p50_p90": ours,
        "semianalysis_intensity_on_our_build_thousand": [rh(v, 1) for v in sa_on_ours],
        "inside_our_p10_p90": bool(ours[0] <= sa_on_ours[0] and sa_on_ours[1] <= ours[2]),
        "our_power_on_gw_p50": power_on[y],
    }
demand["semianalysis_own_build_busiest_month"] = {"electricians": SA["peak_month_electricians_nov_2028"],
                                                  "craft_workers": SA["peak_month_craft_workers_dec_2028"],
                                                  "craft_workers_stick_built": SA["peak_month_craft_workers_stick_built"]}

# 3. supply: what sites can draw at today's pay
peak = SA["peak_month_electricians_nov_2028"]
empty = SA["empty_seats_at_todays_pay_busiest_month"]
draw = {c: (peak - empty[c]) / 1000.0 for c in ("low_travel", "central", "high_travel")}
cap28 = LB["demand_fte"]["2028"]["cap_thousand"]
pool28 = LB["demand_fte"]["2028"]["pool_thousand"]
supply = {
    "semianalysis_draw_at_todays_pay_thousand": {c: rh(v, 1) for c, v in draw.items()},
    "semianalysis_high_travel_note": "No seat is empty, so sites can draw at least 160,000.",
    "semianalysis_deployable_pool_thousand": {kk: rh(v / 1000.0, 1) for kk, v in SA["deployable_electricians"].items()},
    "ours_cap_2028_thousand_p10_p50_p90": cap28,
    "ours_pool_2028_thousand_p10_p50_p90": pool28,
    "semianalysis_deployable_share_of_our_pool_p50": rh(SA["deployable_electricians"]["nov_2028"] / 1000.0 / pool28[1], 2),
    "draw_inside_our_cap_p10_p90": bool(cap28[0] <= draw["low_travel"] and draw["high_travel"] <= cap28[2]),
}

# balance: need / draw
d28 = demand["2028"]["semianalysis_intensity_on_our_build_thousand"]
balance = {
    "ours_need_over_cap_2028_p50": rh(LB["demand_fte"]["2028"]["total"][1] / cap28[1], 2),
    "semianalysis_on_our_build_need_over_draw_2028": [rh(d28[0] / draw["high_travel"], 2), rh(d28[1] / draw["low_travel"], 2)],
    "semianalysis_on_our_build_need_over_draw_2028_central": [rh(d28[0] / draw["central"], 2), rh(d28[1] / draw["central"], 2)],
    "semianalysis_own_build_need_over_draw_central": rh(peak / 1000.0 / draw["central"], 2),
    "ours_p_bind": LB["balance"]["p_bind"],
    "ours_mean_power_on_change_gw": LB["balance"]["net_power_on_change_gw_mean"],
}

# 4. rent
link = [r for r in RENT["rent_links"] if r["id"] == "labor_contractors"][0]
wage = [p for p in link["parts"] if p["who"].startswith("Wage premium")][0]
prem_fac = [SA["labor_in_capex_rise_musd_per_it_mw"]["premium"] / f_hi, SA["labor_in_capex_rise_musd_per_it_mw"]["premium"] / f_lo]
labor_fac = [SA["labor_in_capex_rise_musd_per_it_mw"]["total"] / f_hi, SA["labor_in_capex_rise_musd_per_it_mw"]["total"] / f_lo]
rs = P["rent_share_of_premium"]
rent = {"semianalysis_premium_musd_per_facility_mw": [rh(v, 2) for v in prem_fac],
        "semianalysis_labor_in_capex_rise_musd_per_facility_mw": [rh(v, 2) for v in labor_fac]}
for y in (2027, 2028):
    gw = power_on[y]
    cost = [gw * v for v in prem_fac]                      # $B a year: GW x $M per MW = $B
    sa_rent = [cost[0] * rs[0], cost[1] * rs[1]]
    vol = link["volume_index_p50"][str(y)]
    spot = link["spot_index_p50"][str(y)]
    ours_w = [v * vol * spot for v in wage["rent_b"]]
    rent[str(y)] = {
        "semianalysis_premium_cost_on_our_build_b": [rh(v, 1) for v in cost],
        "semianalysis_labor_cost_rise_on_our_build_b": [rh(gw * v, 1) for v in labor_fac],
        "semianalysis_rent_on_our_build_b": [rh(v, 2) for v in sa_rent],
        "ours_wage_premium_rent_b_p10_p50_p90": [rh(v, 1) for v in ours_w],
        "ours_labor_link_rent_b_p10_p50_p90": link["rent_path_b"][str(y)],
        "ours_p50_inside_semianalysis_rent": bool(sa_rent[0] <= ours_w[1] <= sa_rent[1]),
    }

# SemiAnalysis's build against ours: 2027 additions of critical IT x facility factor / our 2027 power switched on
build_ratio_2027 = [SA["us_critical_it_gw"]["adds_2027"] * f / power_on[2027] for f in (f_lo, f_hi)]
demand["semianalysis_build_2027_over_ours"] = [rh(v, 2) for v in build_ratio_2027]

# 5. states
st = {s["state"]: s for s in LB["hot_spots"]["states"]}
states = []
for s in SA["state_peaks"]:
    o = st.get(s["state"], {})
    row = {"state": s["state"], "semianalysis_electrician_seats": s["electrician_seats"], "month": s["month"],
           "our_state_electricians_est": o.get("state_electricians_est"),
           "share_of_state_electricians_pct": rh(100.0 * s["electrician_seats"] / o["state_electricians_est"], 0) if o else None,
           "our_named_site_fte_2027": o.get("named_site_fte_2027"), "our_named_site_fte_2028": o.get("named_site_fte_2028")}
    if "deployable_local" in s:
        row["semianalysis_deployable_local"] = s["deployable_local"]
    states.append(row)

agree = (intensity["semianalysis_inside_our_p10_p90_2026"] and demand["2028"]["inside_our_p10_p90"]
         and supply["draw_inside_our_cap_p10_p90"] and rent["2027"]["ours_p50_inside_semianalysis_rent"]
         and rent["2028"]["ours_p50_inside_semianalysis_rent"])
out = {
    "_about": "WS9 outside check (WP39, 2026-12-18): SemiAnalysis's labor model (2026-12-12) against our electrician model, power path and labor rent. E unless marked.",
    "source": P["source"],
    "intensity": intensity,
    "demand": demand,
    "supply": supply,
    "balance": balance,
    "rent": rent,
    "states": states,
    "semianalysis_other": {kk: SA[kk] for kk in ("premium_today_pct", "premium_pay_alone_busiest_month_pct", "premium_full_toolbox_pct",
                                                 "capex_per_it_mw_musd", "labor_in_capex_rise_musd_per_it_mw", "acceleration_case",
                                                 "contractors", "slip_example", "local_example", "conclusion")},
    "all_inside_our_ranges": bool(agree),
    "caveat": ("All trades: SemiAnalysis's craft hours are {:,}-{:,} per facility MW, {:.2f}-{:.2f}x our median of {:,} (our P90 {:,}). "
               "WS9 models electricians only, so a squeeze on mechanical crews (about 23% of SemiAnalysis's hours) is not tested.").format(
        intensity["semianalysis_craft_hours_per_facility_mw"][0], intensity["semianalysis_craft_hours_per_facility_mw"][1],
        intensity["craft_ratio_to_ours_p50"][0], intensity["craft_ratio_to_ours_p50"][1],
        int(intensity["ours_craft_hours_per_facility_mw_2026_p10_p50_p90"][1]), int(intensity["ours_craft_hours_per_facility_mw_2026_p10_p50_p90"][2])),
    "verdict": ("Agree: SemiAnalysis's numbers, put on our build, fall inside our ranges for intensity, need, the draw at today's pay and the wage rent. "
                "Labor stays a cost and a local delay risk in 2027-2028, not a GW limit. No model change.") if agree else
               "Differ: see the rows outside our ranges.",
}
os.makedirs(out_dir, exist_ok=True)
json.dump(out, open(os.path.join(out_dir, "labor_outside_check.json"), "w"), indent=1)

# table
r27, r28 = rent["2027"], rent["2028"]
dm = demand["2028"]["semianalysis_intensity_on_our_build_thousand"]
od = LB["demand_fte"]["2028"]["total"]
rows = [
    ("Electrician hours per facility MW",
     "22,400 craft hours per MW of IT; electricians 27-31% of them",
     "{:,}-{:,}".format(*intensity["semianalysis_electrician_hours_per_facility_mw"]),
     "{:,} ({:,}-{:,}) for 2026 builds; {:,} for 2028".format(int(ours_e26[1]), int(ours_e26[0]), int(ours_e26[2]), int(ours_e28[1]))),
    ("Electricians needed in 2028",
     "160,000 in November 2028, its busiest month, on its own build (its 2027 additions are {:.1f}-{:.1f}x ours)".format(*build_ratio_2027),
     "{}-{}".format(k(dm[0] * 1000), k(dm[1] * 1000)),
     "{} ({}-{})".format(k(od[1] * 1000), k(od[0] * 1000), k(od[2] * 1000))),
    ("Electricians sites can draw at today's pay",
     "128,000 (low travel), 146,000 (central), 160,000 or more (high travel)",
     "same",
     "{} ({}-{}), the cap".format(k(cap28[1] * 1000), k(cap28[0] * 1000), k(cap28[2] * 1000))),
    ("Need over draw, 2028",
     "1.10 (central): 14,000 seats empty at today's pay",
     "{:.2f}-{:.2f}".format(*balance["semianalysis_on_our_build_need_over_draw_2028"]),
     "{:.2f} at P50; labor binds in {:.0f}% of 2028 runs".format(balance["ours_need_over_cap_2028_p50"], 100 * LB["balance"]["p_bind"]["2028"])),
    ("Wage-premium rent, 2027 / 2028 ($B a year)",
     "+142% over the state median now; $0.78M per MW of IT for electrical and mechanical crews",
     "{}-{} / {}-{} (40-60% of the premium as rent)".format(*[rh(v) for v in r27["semianalysis_rent_on_our_build_b"] + r28["semianalysis_rent_on_our_build_b"]]),
     "{} / {} at P50 (whole labor link: {} / {})".format(*[rh(v) for v in (r27["ours_wage_premium_rent_b_p10_p50_p90"][1], r28["ours_wage_premium_rent_b_p10_p50_p90"][1],
                                                                         r27["ours_labor_link_rent_b_p10_p50_p90"][1], r28["ours_labor_link_rent_b_p10_p50_p90"][1])])),
]
md = ["# WS9 outside check: SemiAnalysis's labor model (2026-12-12) vs ours", "",
      "| Measure | SemiAnalysis | SemiAnalysis's numbers on our build | Ours (WS9) |", "| --- | --- | --- | --- |"]
md += ["| %s | %s | %s | %s |" % r for r in rows]
md += ["", "Verdict: " + out["verdict"], "", "Caveat: " + out["caveat"], ""]
open(os.path.join(out_dir, "labor_outside_check.md"), "w").write("\n".join(md))
print("\n".join(md))
print(json.dumps({"intensity": intensity["ratio_to_ours_p50_2026_cohort"], "demand_2027": demand["2027"], "states": states}, indent=0)[:2000])
