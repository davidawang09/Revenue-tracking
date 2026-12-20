"""WP26 (2026-12-18): on-site plant beside a grid hookup that already covers the load (the parallel double count).

Usage: python3 -I supply/bridge_to_grid/check_hybrid_ercot.py <hybrid_check_inputs.json> <grid_balance.json>
       <bridge_balance.json> <out.json>

WS16 counts the bridge double count: on-site plant first, a grid hookup later. ERCOT's survey of 429 data-center sites
(10 Dec 2026) shows a second pattern: most on-site plant at grid sites is backup or runs in parallel with a grid hookup
sized for the whole load (gross peak 184.3 GW against 177.4 GW of requested grid demand by 2032, with about 60 GW of
on-site primary nameplate). Where our grid line counts such a hookup and our on-site line counts the plant beside it,
the same load is counted twice from the first day.

Upper side: every GW of our ERCOT grid adds (WS11 2026-2028, WS19 2029-2030) sits at a site like the survey average.
The yearly flow is: grid adds of year s x gas primary nameplate per GW of gross peak (g) x share of that plant running
(c, by the end of year s and a year later) x share our on-site line counts (incl) x redundant share (rho) / ob.
Outputs: the flow by year, its sum to 2030, the comparison with WS16 (base and bridge_fast), and three gap-model cases
(hybrid_ercot; hybrid_us_x2 = twice the ERCOT flow; hybrid_us_flat = ERCOT's rate on every US grid GW, an extreme bound,
with the same grid draw) that add the flow to WS16's base double count. One draw per run, so the percentiles of the flow
add to WS16's percentiles under the model's single Z["dc"]. The extreme bound uses no new random numbers, so the first
two cases do not change when it is added.
"""
import json, sys
import numpy as np
import os as _os, sys as _sys  # noqa: E401  WP109: one rounding rule for every script
_sys.path.insert(0, _os.path.join(_os.path.dirname(_os.path.abspath(__file__)), "..", "..", "lib"))
from hround import hround  # noqa: E402  (lib/hround.py: round half-up on a tie, as the doc does)

inp, grid_path, bridge_path, out_path = sys.argv[1], sys.argv[2], sys.argv[3], sys.argv[4]
I = json.load(open(inp))
GB = json.load(open(grid_path))
BB = json.load(open(bridge_path))
N = int(I["draws"])
rng = np.random.default_rng(int(I["seed"]))
YEARS = I["years"]
R = I["ercot_rfi_20261210"]
A = I["assumptions"]


def tri(lmh):
    lo, mode, hi = lmh
    return rng.triangular(lo, mode, hi, N) if hi > lo else np.full(N, float(mode))


def two_piece(z, p10, p50, p90):
    sl = np.log(p50 / p10) / 1.2816
    sh = np.log(p90 / p50) / 1.2816
    return p50 * np.exp(np.where(z < 0, z * sl, z * sh))


def pct(x, nd=2):
    return [hround(float(np.percentile(x, q)), nd) for q in (10, 50, 90)]


# ERCOT grid adds, facility GW starting to run each year [p10, p50, p90]: WS11 (2026-2028) and WS19 (2029-2030)
ercot = dict(GB["regions"]["ERCOT"])
ercot.update(GB["ws19"]["regions"]["ERCOT"])
G = {y: tuple(ercot[str(y)]) for y in YEARS}
z = rng.standard_normal(N)                      # one grid draw per run, all years (an upper side for the sum)
g_add = {y: two_piece(z, *G[y]) for y in YEARS}
# US grid adds, same draw (extreme bound): WS11 national result (2026 mixture; 2027-2028 region sum) and WS19 national
US = {2026: tuple(GB["national"]["2026"]["result_mixture"]), 2027: tuple(GB["national"]["2027"]["result"]),
      2028: tuple(GB["national"]["2028"]["result"])}
US.update({int(y): tuple(v) for y, v in GB["ws19"]["national"].items()})
us_add = {y: two_piece(z, *US[y]) for y in YEARS}

# survey ratios
sw_prim = tri(A["solar_wind_primary_share"]) * R["by_fuel_gw"]["solar_and_wind"]
batt_prim = tri(A["batteries_in_primary_gw"])
gas_prim = np.clip(R["onsite_primary_gw"] - sw_prim - batt_prim, 0.0, R["by_fuel_gw"]["natural_gas"])
g = gas_prim / R["gross_peak_2032_gw"]            # gas primary nameplate per GW of gross peak
served_on_site = R["gross_peak_2032_gw"] - R["requested_grid_gw"]
ob_y = {y: np.full(N, float(BB["ob_by_year_p10_p50_p90"][str(y)][1])) for y in YEARS}
ob_u = rng.random(N)                              # one ob draw per run, inside WS16's fleet range for the year
for y in YEARS:
    lo, mid, hi = BB["ob_by_year_p10_p50_p90"][str(y)]
    ob_y[y] = np.where(ob_u < 0.5, lo + (mid - lo) * ob_u / 0.5, mid + (hi - mid) * (ob_u - 0.5) / 0.5)
gas_served = served_on_site * tri(A["gas_share_of_onsite_served_peak"])
rho = np.clip(1.0 - gas_served / (gas_prim / ob_y[2028]), 0.0, 1.0)   # redundant share, load terms
c_same = tri(A["running_by_end_of_energization_year"])
c_next = np.maximum(tri(A["running_a_year_later"]), c_same)
incl = tri(A["share_counted_in_our_onsite_line"])

def flows(adds):
    """Yearly flow and stock of the parallel double count for grid adds by year (arrays of N)."""
    fl, sk = {}, {}
    for t in YEARS:
        f = np.zeros(N)
        st = np.zeros(N)
        for s in YEARS:
            if s > t:
                continue
            unit = adds[s] * g * incl * rho / ob_y[t]
            if s == t:
                f += unit * c_same
                st += unit * c_same
            else:
                if s == t - 1:
                    f += unit * (c_next - c_same)
                st += unit * c_next
        fl[t] = f
        sk[t] = st
    return fl, sk


flow, stock = flows(g_add)
cum = sum(flow[t] for t in YEARS)
flow_us, stock_us = flows(us_add)
cum_us = sum(flow_us[t] for t in YEARS)

# comparison with WS16 (the model's bridge double count) and its bridge_fast case
ws16 = {str(t): BB["double_count_gw"][str(t)]["p10_p50_p90"] for t in YEARS}
fast = BB["cases"]["bridge_fast"]["dc_gw_p10_p50_p90"]
fast_extra_p50 = {str(t): hround(fast[str(t)][1] - ws16[str(t)][1], 2) for t in YEARS}
mult = float(A["us_multiplier_upper_side"])


def case(m, fl=None):
    """WS16 base phi with the flow (x m) added to base_dc, as (p50, p10, p90) per year."""
    fl = flow if fl is None else fl
    base = BB["gap_model_cases"]["ws16"]
    bdc = []
    for i, t in enumerate(YEARS):
        b50, b10, b90 = base["base_dc"][i]
        h10, h50, h90 = pct(fl[t] * m, nd=3)
        bdc.append([hround(b50 + h50, 3), hround(b10 + h10, 3), hround(b90 + h90, 3)])
    return {"phi": base["phi"], "base_dc": bdc}


out = {
    "_about": "WP26 check: the parallel on-site double count implied by ERCOT's survey, on the upper side. Facility GW, [p10, p50, p90]. Built by supply/bridge_to_grid/check_hybrid_ercot.py.",
    "draws": N, "seed": I["seed"],
    "survey": {"gas_primary_gw": pct(gas_prim, 1), "gas_primary_per_gw_gross_peak": pct(g, 3),
               "peak_served_on_site_2032_gw": hround(served_on_site, 1),
               "share_of_primary_nameplate_that_serves_peak_beyond_grid": hround(served_on_site / R["onsite_primary_gw"], 3),
               "redundant_share_rho": pct(rho, 3)},
    "ercot_grid_adds_gw": {str(y): list(G[y]) for y in YEARS},
    "flow_gw": {str(t): pct(flow[t]) for t in YEARS},
    "stock_gw": {str(t): pct(stock[t]) for t in YEARS},
    "cum_2026_2030_gw": pct(cum),
    "us_upper_side_x2": {"flow_gw": {str(t): pct(flow[t] * mult) for t in YEARS}, "cum_2026_2030_gw": pct(cum * mult)},
    "us_flat_rate_extreme": {"_note": "Extreme bound: ERCOT's survey rate on every GW of US grid adds (WS11 national result 2026-2028, WS19 national 2029-2030), same grid draw as ERCOT. Outside Texas the large on-site plants in our list are mostly islands or bridges, so this overstates.",
                             "us_grid_adds_gw": {str(y): list(US[y]) for y in YEARS},
                             "flow_gw": {str(t): pct(flow_us[t]) for t in YEARS},
                             "stock_gw": {str(t): pct(stock_us[t]) for t in YEARS},
                             "cum_2026_2030_gw": pct(cum_us),
                             "ratio_to_ercot_flow_p50": {str(t): hround(float(np.median(flow_us[t])) / float(np.median(flow[t])), 2) for t in YEARS}},
    "ws16_double_count_gw": ws16,
    "ws16_bridge_fast_extra_p50_gw": fast_extra_p50,
    "covered_by_bridge_fast_p50": {str(t): bool(float(np.median(flow[t])) <= fast_extra_p50[str(t)]) for t in YEARS},
    "gap_model_cases": {"_note": "hybrid_ercot: WS16 base double count plus the ERCOT parallel flow; hybrid_us_x2: plus twice that flow; hybrid_us_flat: plus the flow at ERCOT's rate on every US grid GW (extreme bound). Same form as bridge_balance.json gap_model_cases (phi by cohort-year; base_dc as (p50, p10, p90) GW by year).",
                        "hybrid_ercot": case(1.0), "hybrid_us_x2": case(mult), "hybrid_us_flat": case(1.0, flow_us)},
    "inputs": "supply/bridge_to_grid/inputs/hybrid_check_inputs.json",
    "source": R["source"],
}
json.dump(out, open(out_path, "w"), indent=1)
print("gas primary GW", out["survey"]["gas_primary_gw"], "| g", out["survey"]["gas_primary_per_gw_gross_peak"],
      "| rho", out["survey"]["redundant_share_rho"])
print("flow GW:", out["flow_gw"])
print("cum 2026-2030:", out["cum_2026_2030_gw"], "| x2:", out["us_upper_side_x2"]["cum_2026_2030_gw"])
print("US flat rate (extreme) flow GW:", out["us_flat_rate_extreme"]["flow_gw"], "| cum:", out["us_flat_rate_extreme"]["cum_2026_2030_gw"],
      "| ratio:", out["us_flat_rate_extreme"]["ratio_to_ercot_flow_p50"])
print("WS16 base:", ws16)
print("bridge_fast extra p50:", fast_extra_p50, "| covered:", out["covered_by_bridge_fast_p50"])
