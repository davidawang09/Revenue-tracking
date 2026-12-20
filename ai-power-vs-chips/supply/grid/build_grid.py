"""WS11: grid-connected US data-center power by region, 2026-2028 (2026-12-12).

Question: how many facility GW of data centers on grid power start to run each year, 2026-2028? Gap model v4.2
assumes 17 / 25 / 27 GW (p50). The doc flagged this as "well above the record" (BNEF: ~10 GW in one year).

Unit: facility GW (IT x 1.2), the gap-model basis, of grid-supplied data-center capacity that starts to run in the
calendar year. On-site (behind-the-meter) power is not in this number; the gap model adds it separately.

Method (per Monte Carlo draw; inputs with sources in supply/grid/inputs/grid_inputs.json):
  2026, three estimators that use different data:
    A1 meters     EIA-861M commercial sales, change in the 12-month average to Sep 2026 (+7.0 GW), less the
                  non-data-center trend and the summer-2026 weather lift, plus data centers on industrial rates,
                  divided by load per GW of new capacity (u_avg). The average-to-average change reads about
                  calendar-2025 energization, so it is grown to 2026 with the PJM/Southern/ERCOT growth ratio.
    A2 PJM scaled PJM data-center July peaks (actual to 2025, utility actuals for 2026, utility filings for
                  2027-2029). Calendar-year energization = mean of the July increments of y and y+1 / u_peak.
                  Then divided by PJM's share of US adds.
    A3 regions    PJM (as above) + ERCOT, MISO, SERC, SPP, WECC, NY/NE from operator, utility and meter data,
                  correlated across regions (rho_regions) and years (rho_years).
    2026 result = an equal mixture of A1, A2 and A3 (we do not know which lens is right, so we keep the spread).
  2027-2028: A3 (regions), with A2 as a cross-check.
  Cross-checks (not in the result): BNEF record, Sightline, SemiAnalysis, Gerstner, EIA STEO, JLL.
  Consistency check for 2026: chips that land in the US (WS1, model) vs grid + on-site power that switched on.

WS19 (2026-12-13) adds 2029-2030 by region (block ws19_2029_2030 in the inputs): PJM from July increments as above
(2030 and 2031 increments added), other regions from operator and utility data. Its draws come after every WS11
draw, so the 2026-2028 results do not change. Output: gap_model_cases.grid_ws19 (2026-2028 = WS11) and cases.

Usage: python3 -I supply/grid/build_grid.py supply/grid/inputs/grid_inputs.json supply/grid/out/grid_balance.json
Reads: gov/out/eia861m_states.json, gov/out/gov_ledger.json, model/results/gap_results_v4.json (v4.2 base, for the
       comparison), supply/census_imports/out/arrivals_gw.json (WS1 arrivals).
"""
import json
import math
import os
import sys

import numpy as np
import os as _os, sys as _sys  # noqa: E401  WP109: one rounding rule for every script
_sys.path.insert(0, _os.path.join(_os.path.dirname(_os.path.abspath(__file__)), "..", "..", "lib"))
from hround import hround  # noqa: E402  (lib/hround.py: round half-up on a tie, as the doc does)


class KeepRaw(float):
    """WP109: a stored number that keeps its unrounded value: json writes the stored value, and a later step of
    this script reads the unrounded one with unr(), so each number is rounded once, from raw parts."""
    __slots__ = ("unr",)


def kr(x, nd):
    k = KeepRaw(hround(x, nd)); k.unr = float(x); return k


def unr(x):
    return getattr(x, "unr", x)

inp_path, out_path = sys.argv[1:3]
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, "..", "..")
P = json.load(open(inp_path))
METERS = json.load(open(os.path.join(ROOT, "gov", "out", "eia861m_states.json")))
LEDGER = json.load(open(os.path.join(ROOT, "gov", "out", "gov_ledger.json")))
WS1 = json.load(open(os.path.join(ROOT, "supply", "census_imports", "out", "arrivals_gw.json")))
GAP_PATH = os.path.join(ROOT, "model", "results", "gap_results_v4_2.json")
if not os.path.exists(GAP_PATH):  # before v4.3 is run, v4.2 results sit in gap_results_v4.json
    GAP_PATH = os.path.join(ROOT, "model", "results", "gap_results_v4.json")
GAP = json.load(open(GAP_PATH))

N = int(P["draws"])
rng = np.random.default_rng(int(P["seed"]))
Z90 = 1.2816
YEARS = [2026, 2027, 2028]


def tp(z, lo, med, hi):
    """Log-space two-piece draw from (p10, p50, p90): same shape as two_piece in model/gap_model_v4.py."""
    sl = math.log(med / lo) / Z90
    sh = math.log(hi / med) / Z90
    return med * np.exp(np.where(z < 0, z * sl, z * sh))


def tp_lin(z, lo, med, hi):
    return med + np.where(z < 0, z * (med - lo) / Z90, z * (hi - med) / Z90)


def pct(x, q=(10, 50, 90), nd=1):
    return [kr(float(v), nd) for v in np.percentile(x, q)]


def ar1(n_years, rho):
    z = np.empty((N, n_years))
    z[:, 0] = rng.standard_normal(N)
    for t in range(1, n_years):
        z[:, t] = rho * z[:, t - 1] + math.sqrt(1 - rho ** 2) * rng.standard_normal(N)
    return z


# ---------- correlated shocks: a national factor plus a regional part, each AR(1) over the years ----------
RHO_R, RHO_Y = float(P["rho_regions"]), float(P["rho_years"])
REGIONS = list(P["regions"].keys())
z_nat = ar1(4, RHO_Y)  # 2026..2029 (2029 only for the PJM July-2029 increment)


def regional_z():
    return math.sqrt(RHO_R) * z_nat + math.sqrt(1 - RHO_R) * ar1(4, RHO_Y)


# ---------- PJM: July data-center peaks -> calendar-year energization ----------
pj = P["pjm"]
z_pjm = regional_z()
peak25 = pj["actual_mw"]["2025"] / 1000.0
peak26 = tp(z_pjm[:, 0], *[v / 1000.0 for v in pj["peak_2026_mw"]])
inc = {2026: peak26 - peak25,
       2027: tp(z_pjm[:, 1], *[v / 1000.0 for v in pj["inc_2027_mw"]]),
       2028: tp(z_pjm[:, 2], *[v / 1000.0 for v in pj["inc_2028_mw"]]),
       2029: tp(z_pjm[:, 3], *[v / 1000.0 for v in pj["inc_2029_mw"]])}
u_peak = tp(rng.standard_normal(N), *pj["u_peak"])
E = {"PJM": np.column_stack([(inc[y] + inc[y + 1]) / 2.0 / u_peak for y in YEARS])}
pjm_peaks = {"2025": hround(peak25, 2), "2026": pct(peak26, nd=2), "2027": pct(peak26 + inc[2027], nd=2),
             "2028": pct(peak26 + inc[2027] + inc[2028], nd=2),
             "2029": pct(peak26 + inc[2027] + inc[2028] + inc[2029], nd=2)}

# ---------- other regions ----------
ZR = {}
for r in REGIONS:
    zr = regional_z()
    ZR[r] = zr                       # kept for the WS19 years (no new draws here)
    E[r] = np.column_stack([tp(zr[:, t], *P["regions"][r][str(y)]) for t, y in enumerate(YEARS)])
ORDER = ["PJM"] + REGIONS
A3 = sum(E[r] for r in ORDER)

# ---------- A1: meters (2026 only) ----------
m = P["meters_2026"]
com = METERS["us_com_avg_mw"]          # [TTM-2, TTM-1, TTM] average MW
ind = METERS["us_ind_avg_mw"]
d_com = (com[2] - com[1]) / 1000.0     # GW, 12 months to Sep 2026 vs 12 months to Sep 2025
d_com_prev = (com[1] - com[0]) / 1000.0
k = lambda: rng.standard_normal(N)
dc_load = (d_com - tp_lin(k(), *m["non_dc_commercial_trend_gw"]) - tp_lin(k(), *m["weather_gw"])
           + tp_lin(k(), *m["dc_on_industrial_rates_gw"]))
u_avg = tp(k(), *m["u_avg"])
A1_2025 = dc_load / u_avg
A1 = A1_2025 * tp(k(), *m["growth_2026_vs_2025"])

# ---------- A2: PJM scaled by its share of US adds ----------
A2 = np.column_stack([E["PJM"][:, t] / tp(k(), *pj["share_of_us_adds"][str(y)]) for t, y in enumerate(YEARS)])

# ---------- 2026 = equal mixture of A1, A2, A3; 2027-2028 = A3 ----------
pick = rng.integers(0, 3, N)
blend26 = np.where(pick == 0, A1, np.where(pick == 1, A2[:, 0], A3[:, 0]))
result = {2026: blend26, 2027: A3[:, 1], 2028: A3[:, 2]}

# ---------- cross-checks on the same basis where we can ----------
T = P["trackers"]
steo = T["eia_steo_commercial_gw"][0]
nd_trend, w26, dci, u_c = 0.6, 0.7, 0.5, 0.67   # central values from meters_2026
steo_e25 = (steo["2026"] - steo["2025"] - nd_trend - w26 + dci) / u_c   # weather lift in 2026, gone in 2027
steo_e26 = (steo["2027"] - steo["2026"] - nd_trend + w26 + dci) / u_c
cross = {
    "eia_steo_implied_gw": {"2025": hround(steo_e25, 1), "2026": hround(steo_e26, 1),
                            "basis": "[E] STEO commercial average GW, same non-DC, weather, industrial and u_avg "
                                     "central values as A1; average-to-average change reads the year before"},
    "bnef_record_gw": T["bnef_record_grid_gw_per_year"][0],
    "bnef_avg_2026_2030_all_sources_gw": hround((T["bnef_us_capacity_gw"][0]["2030"] - T["bnef_us_capacity_gw"][0]["2025"]) / 5, 1),
    "sightline_2026_expected_gw": T["sightline_us_2026_gw"][0],
    "sightline_2026_if_30_50pct_delayed_gw": [hround(T["sightline_us_2026_gw"][0] * 0.5, 1), hround(T["sightline_us_2026_gw"][0] * 0.7, 1)],
    "semianalysis_all_sources_gw": T["semianalysis_us_adds_gw"][0],
    "gerstner_2027_all_sources_gw": T["gerstner_2027_gw"][0],
    "meters_reads_2025_gw": pct(A1_2025),
}

# ---------- comparison with the gap model v4.2 grid input and the government-pace case ----------
mg = P["model_v4_2_grid"]
gov = P["gov_pace_mult"]
vs = {}
for t, y in enumerate(YEARS):
    p50, p10, p90 = mg[str(y)]
    r = pct(result[y])
    vs[str(y)] = {"ws11_p10_p50_p90": r, "model_v4_2_p10_p50_p90": [p10, p50, p90],
                  "gov_pace_p50": hround(p50 * gov[t], 2), "ratio_p50": hround(unr(r[1]) / p50, 3),
                  "p_ws11_below_model_p10": hround(float((result[y] < p10).mean()), 3),
                  "p_ws11_above_model_p50": hround(float((result[y] > p50).mean()), 3)}

# ---------- 2026 consistency: chips that land vs power that switched on ----------
b26 = GAP["base"][0]
btm26 = b26["btm_load"]          # v4.2 on-site load p10/p50/p90 (unchanged in v4.3)
ws1 = WS1["bridge_gw"]["2026"]
rr = WS1["run_rates"]
q4_rate = rr["2026-10"]["central_gw_per_year"]
consistency = {
    "chips_landing_2026_gw": {"ws1_census_low_central_high": [ws1["low"]["gw"], ws1["central"]["gw"], ws1["high"]["gw"]],
                              "model_chip_us_p10_p50_p90": b26["chip_us"]},
    "power_switched_on_2026_gw": {"grid_ws11": pct(result[2026]), "onsite_load_v4_2": btm26,
                                  "total_p50": hround(unr(pct(result[2026])[1]) + btm26[1], 1)},
    "arrival_rate_oct_2026_gw_per_year": q4_rate,
    "install_pipeline_at_oct_rate_gw": [hround(q4_rate * 2 / 12, 1), hround(q4_rate * 3 / 12, 1)],
    "note": "[I] At the October arrival rate, 2-3 months from delivery to switch-on hold 5-7 GW of chips in the "
            "pipeline at any time. The 2026 gap between chips landing (~20-22 GW) and power switched on "
            "(~14-15 GW) is mostly that pipeline, plus some chips waiting for power.",
}

# ---------- region table and shares ----------
regions_out = {}
tot_p50 = {y: float(np.median(result[y])) for y in YEARS}
for r in ORDER:
    regions_out[r] = {str(y): pct(E[r][:, t]) for t, y in enumerate(YEARS)}
    regions_out[r]["share_of_regional_sum_p50"] = {str(y): hround(float(np.median(E[r][:, t] / A3[:, t])), 3)
                                                  for t, y in enumerate(YEARS)}
    regions_out[r]["meters_ttm_gw"] = LEDGER["regions"].get(r, {}).get("meters_gw", {}).get("ttm") if r != "PJM" else LEDGER["regions"]["PJM"]["meters_gw"]["ttm"]

# PJM forecast accuracy (actual / forecast) by vintage, for the doc
acc = {}
for vint, fc in pj["forecast_vintages_mw"].items():
    for y, f in fc.items():
        if y in pj["actual_mw"]:
            acc.setdefault(vint, {})[y] = hround(pj["actual_mw"][y] / f, 3)
acc_2026_est = {v: hround(pj["peak_2026_mw"][1] / fc["2026"], 3) for v, fc in pj["forecast_vintages_mw"].items() if "2026" in fc}

# ---------- gap model cases ----------
grid_ws11 = []
for t, y in enumerate([2026, 2027, 2028, 2029, 2030]):
    if y in result:
        lo, med, hi = pct(result[y])
        grid_ws11.append([med, lo, hi])
    else:
        grid_ws11.append(mg[str(y)])     # 2029-2030 unchanged (outside WS11)
out = {
    "about": "WS11: grid-connected US data-center facility GW that starts to run each calendar year (IT x 1.2). "
             "p10 / p50 / p90 lists. On-site power is separate (gap model btm_np).",
    "draws": N, "seed": int(P["seed"]),
    "national": {
        "2026": {"A1_meters": pct(A1), "A2_pjm_scaled": pct(A2[:, 0]), "A3_regions": pct(A3[:, 0]),
                 "result_mixture": pct(result[2026])},
        "2027": {"A2_pjm_scaled": pct(A2[:, 1]), "A3_regions": pct(A3[:, 1]), "result": pct(result[2027])},
        "2028": {"A2_pjm_scaled": pct(A2[:, 2]), "A3_regions": pct(A3[:, 2]), "result": pct(result[2028])},
        "meters_inputs": {"d_com_ttm_gw": hround(d_com, 2), "d_com_prev_ttm_gw": hround(d_com_prev, 2),
                          "d_ind_ttm_gw": hround((ind[2] - ind[1]) / 1000.0, 2)},
    },
    "regions": regions_out,
    "pjm": {"july_dc_peak_gw": pjm_peaks, "u_peak": pct(u_peak, nd=2),
            "accuracy_actual_over_forecast": acc, "accuracy_2026_estimate": acc_2026_est,
            "energized_gw": {str(y): pct(E["PJM"][:, t]) for t, y in enumerate(YEARS)}},
    "vs_model_v4_2": vs,
    "cross_checks": cross,
    "consistency_2026": consistency,
    "gap_model_cases": {
        "_note": "grid = (p50, p10, p90) facility GW for gap model v4.3, 2026-2030. 2026-2028 from WS11; "
                 "2029-2030 unchanged from v4.2. grid_mult_vs_v4_2 = WS11 p50 / v4.2 p50.",
        "grid_ws11": {"grid": grid_ws11},
        "grid_mult_vs_v4_2": [hround(unr(grid_ws11[t][0]) / mg[str(y)][0], 3) for t, y in enumerate([2026, 2027, 2028, 2029, 2030])],
        "ercot_p50": {str(y): hround(float(np.median(E["ERCOT"][:, t])), 2) for t, y in enumerate(YEARS)},
    },
}
# ---------- WS19 (2026-12-13): 2029-2030 by region. Every draw below comes after the WS11 draws above. ----------
W = P.get("ws19_2029_2030")
if W:
    SR, SR1 = math.sqrt(RHO_R), math.sqrt(1 - RHO_R)
    zn = np.column_stack([z_nat, np.empty((N, 2))])          # national factor, 2026..2031
    for t in (4, 5):
        zn[:, t] = RHO_Y * zn[:, t - 1] + math.sqrt(1 - RHO_Y ** 2) * rng.standard_normal(N)

    def extend(zr, upto):
        """Continue a regional score past 2029 (index 3): same national factor, same AR(1) for the regional part."""
        w = (zr - SR * z_nat) / SR1
        ww = np.column_stack([w, np.empty((N, upto - 3))])
        for t in range(4, upto + 1):
            ww[:, t] = RHO_Y * ww[:, t - 1] + math.sqrt(1 - RHO_Y ** 2) * rng.standard_normal(N)
        return SR * zn[:, :upto + 1] + SR1 * ww

    wp = W["pjm"]
    zp = extend(z_pjm, 5)
    trip = {2029: [v / 1000.0 for v in pj["inc_2029_mw"]], 2030: [v / 1000.0 for v in wp["inc_2030_mw"]],
            2031: [v / 1000.0 for v in wp["inc_2031_mw"]]}
    idx = {2029: 3, 2030: 4, 2031: 5}

    def pjm_inc(centres=None):
        """PJM July increments 2029-2031; centres (GW) move the p50 and scale the spread with it."""
        res = {}
        for y in (2029, 2030, 2031):
            lo, med, hi = trip[y]
            if centres:
                k_ = centres[y] / med
                lo, med, hi = lo * k_, med * k_, hi * k_
            res[y] = tp(zp[:, idx[y]], lo, med, hi) if y != 2029 or centres else inc[2029]
        return res

    def pjm_energized(ic):
        return {2029: (ic[2029] + ic[2030]) / 2.0 / u_peak, 2030: (ic[2030] + ic[2031]) / 2.0 / u_peak}

    Z19 = {r: extend(ZR[r], 4) for r in REGIONS}
    WR = W["regions"]

    def regions_sum(at=None):
        tot = {2029: 0.0, 2030: 0.0}
        per = {}
        for r in REGIONS:
            per[r] = {}
            for t, y in ((3, 2029), (4, 2030)):
                lo, med, hi = WR[r][str(y)]
                x = np.full(N, hi) if at == "p90" else tp(Z19[r][:, t], lo, med, hi)
                per[r][y] = x
                tot[y] = tot[y] + x
        return tot, per

    def build(pjm_centres=None, regions_at=None):
        ic = pjm_inc(pjm_centres)
        ep = pjm_energized(ic)
        tot, per = regions_sum(regions_at)
        return {y: ep[y] + tot[y] for y in (2029, 2030)}, ep, per, ic

    res19, ep19, per19, ic19 = build()
    C = W["cases"]
    cases19 = {}
    for name, c in C.items():
        cen = {int(y): v / 1000.0 for y, v in c["pjm_inc_mw"].items()}
        r_, _, _, _ = build(cen, c.get("regions_at"))
        cases19[name] = {str(y): pct(r_[y]) for y in (2029, 2030)}

    def path(r29, r30):
        g = [list(x) for x in grid_ws11[:3]]
        for x in (r29, r30):
            lo, med, hi = pct(x)
            g.append([med, lo, hi])
        return g

    reg19 = {"PJM": {str(y): pct(ep19[y]) for y in (2029, 2030)}}
    for r in REGIONS:
        reg19[r] = {str(y): pct(per19[r][y]) for y in (2029, 2030)}
    for r in reg19:
        num = {2029: ep19[2029] if r == "PJM" else per19[r][2029], 2030: ep19[2030] if r == "PJM" else per19[r][2030]}
        reg19[r]["share_of_sum_p50"] = {str(y): hround(float(np.median(num[y] / res19[y])), 3) for y in (2029, 2030)}
    pk28 = peak26 + inc[2027] + inc[2028]
    pjm_peaks19 = {"2029": pct(pk28 + ic19[2029], nd=2), "2030": pct(pk28 + ic19[2029] + ic19[2030], nd=2),
                   "2031": pct(pk28 + ic19[2029] + ic19[2030] + ic19[2031], nd=2)}
    mg = P["model_v4_2_grid"]
    out["ws19"] = {
        "about": "WS19 (2026-12-13): 2029-2030 grid hookups by region, facility GW (IT x 1.2), p10/p50/p90.",
        "national": {str(y): pct(res19[y]) for y in (2029, 2030)},
        "regions": reg19,
        "pjm_july_dc_peak_gw": pjm_peaks19,
        "vs_v4_2_placeholder": {str(y): {"ws19": pct(res19[y]), "v4_2_p10_p50_p90": [mg[str(y)][1], mg[str(y)][0], mg[str(y)][2]],
                                         "ratio_p50": hround(float(np.median(res19[y])) / mg[str(y)][0], 3)} for y in (2029, 2030)},
        "cases": cases19,
        "cross_checks": W["cross_checks"],
        "sum_2026_2030_p50_gw": hround(sum(float(np.median(result[y])) for y in YEARS) + sum(float(np.median(res19[y])) for y in (2029, 2030)), 1),
    }
    out["gap_model_cases"]["grid_ws19"] = {"grid": path(res19[2029], res19[2030]),
                                           "_note": "2026-2028 = WS11; 2029-2030 = WS19 (p50, p10, p90)"}
    for name in C:
        r_, _, _, _ = build({int(y): v / 1000.0 for y, v in C[name]["pjm_inc_mw"].items()}, C[name].get("regions_at"))
        out["gap_model_cases"]["grid_ws19_" + name] = {"grid": path(r_[2029], r_[2030])}

os.makedirs(os.path.dirname(out_path), exist_ok=True)
with open(out_path, "w") as f:
    json.dump(out, f, indent=1)

print("2026 estimators (p10/p50/p90 GW):", json.dumps(out["national"]["2026"]))
print("2027:", json.dumps(out["national"]["2027"]), "\n2028:", json.dumps(out["national"]["2028"]))
print("meters inputs:", out["national"]["meters_inputs"], "| meters read 2025:", cross["meters_reads_2025_gw"])
print(f"{'region':<8}" + "".join(f"{y:>20}" for y in YEARS) + "   share p50")
for r in ORDER:
    print(f"{r:<8}" + "".join(f"{str(regions_out[r][str(y)]):>20}" for y in YEARS), regions_out[r]["share_of_regional_sum_p50"])
print("PJM peaks:", json.dumps(pjm_peaks), "u_peak", out["pjm"]["u_peak"])
print("PJM accuracy:", json.dumps(acc), "2026 est:", acc_2026_est)
print("vs model v4.2:", json.dumps(vs, indent=0))
print("cross:", json.dumps(cross))
print("consistency:", json.dumps(consistency))
print("gap model:", json.dumps(out["gap_model_cases"]))
if "ws19" in out:
    print("WS19:", json.dumps({k: out["ws19"][k] for k in ("national", "vs_v4_2_placeholder", "cases", "pjm_july_dc_peak_gw", "sum_2026_2030_p50_gw")}))
    for r, v in out["ws19"]["regions"].items():
        print(f"  {r:<6}", v)
    print("grid_ws19:", out["gap_model_cases"]["grid_ws19"]["grid"])
