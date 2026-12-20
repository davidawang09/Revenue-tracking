"""WS9: electricians for the US AI data-center build, 2026-2028 (2026-12-11).

Question: does the supply of electricians cap the US AI power path in gap model v4.3 (v4.2 until 2026-12-12; re-run on the WS11 grid path)
(facility GW switched on 19.6 / 33.1 / 41.1 in 2026-2028, grid plus on-site load)?

Method (per Monte Carlo draw):
  Demand    electrician hours for a campus that powers on in year c = craft hours per facility MW x electrician
            share x (1 - prefab)^(c - 2026) x MW. The hours fall in year c (w0), c-1 (w1) and c-2 (w2), because
            electrical fit-out and commissioning come last. On-site gas plants add electrician hours per MW of
            nameplate (0.6 in the year they energize, 0.4 the year before). FTE = hours / hours per FTE-year.
  Supply    construction electricians = OEWS electricians at electrical contractors (NAICS 238210, May 2025)
            x (1 + self-employed uplift), growing g a year. Data-center sites can take at most a share s_max
            of that pool before work slips [S]; the sensitivity table shows other values.
  Fit       keep the draws where 2026 does not bind (2026 power-on is observed, so labor did not cut it).
  Slip      if a year's hours pass the cap, the missing hours carry into the next year (done first) and the
            same fraction of that year's power-on slips one year (recovered when the next year has room).
            After a year that binds, the cap share rises by a flex term (wages, overtime, travelers, prefab) [S].
  Also      named campuses by state (Epoch site list) vs a state electrician estimate (OEWS x EIA-861M share
            of residential customers); labor cost per MW vs the cost of a quarter of delay.

Usage: python3 -I supply/labor/build_labor.py supply/labor/inputs/labor_inputs.json supply/labor/out/labor_balance.json
Reads: model/results/gap_results_v4.json (base total_on), supply/turbines/out/turbines_balance.json (WS7 on-site
       nameplate), supply/labor/inputs/state_customers.json, sites/out/epoch_us_sites.tsv.
"""
import csv
import json
import math
import os
import sys

import numpy as np
import os as _os, sys as _sys  # noqa: E401  WP109: one rounding rule for every script
_sys.path.insert(0, _os.path.join(_os.path.dirname(_os.path.abspath(__file__)), "..", "..", "lib"))
from hround import hround  # noqa: E402  (lib/hround.py: round half-up on a tie, as the doc does)

inp_path, out_path = sys.argv[1:3]
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, "..", "..")
P = json.load(open(inp_path))
GAP = json.load(open(os.path.join(ROOT, "model", "results", "gap_results_v4.json")))
WS7 = json.load(open(os.path.join(ROOT, "supply", "turbines", "out", "turbines_balance.json")))
CUST = json.load(open(os.path.join(HERE, "inputs", "state_customers.json")))
SITES = os.path.join(ROOT, "sites", "out", "epoch_us_sites.tsv")
N = int(P["draws"])
rng = np.random.default_rng(int(P["seed"]))
Z90 = 1.2816
YRS = [2025, 2026, 2027, 2028, 2029, 2030]


def two_piece(z, med, p10, p90):
    """Log-space two-piece draw (same form as model/gap_model_v4.py)."""
    sl = math.log(med / p10) / Z90
    sh = math.log(p90 / med) / Z90
    return med * np.exp(np.where(z < 0, z * sl, z * sh))


def two_piece_lin(z, med, p10, p90):
    return med + np.where(z < 0, z * (med - p10) / Z90, z * (p90 - med) / Z90)


def pct(x, nd=1):
    return [hround(float(v), nd) for v in np.percentile(x, [10, 50, 90])]


def ar_years(rho, k):
    z = np.empty((k, N))
    z[0] = rng.standard_normal(N)
    for t in range(1, k):
        z[t] = rho * z[t - 1] + math.sqrt(1 - rho ** 2) * rng.standard_normal(N)
    return z


def rv(r3, lin=True, lo=None, hi=None):
    med, p10, p90 = r3
    z = rng.standard_normal(N)
    x = two_piece_lin(z, med, p10, p90) if lin else two_piece(z, med, p10, p90)
    if lo is not None or hi is not None:
        x = np.clip(x, lo, hi)
    return x


D, L, S, C = P["drivers"], P["labor_per_mw"], P["supply"], P["cost"]
rho = D["year_to_year_correlation"]

# ---------------- drivers: facility MW switched on (A) and on-site nameplate energized (Nn) ----------------
base = {r["year"]: r for r in GAP["base"]}
za = ar_years(rho, len(YRS))
A = {2025: two_piece(za[0], *D["completions_2025_gw"]) * 1000.0}
for i, y in enumerate(YRS[1:], start=1):
    p10, p50, p90 = base[y]["total_on"]
    A[y] = two_piece(za[i], p50, p10, p90) * 1000.0
A[2031] = A[2030] * np.clip(A[2030] / A[2029], 0.8, 1.5)  # only for the w2 term of 2029

blend = WS7["comparison"]
zb = ar_years(rho, 5)
Nn = {2025: two_piece(zb[0], *D["btm_nameplate_gw"]["2025"]) * 1000.0}
for i, y in enumerate((2026, 2027, 2028), start=1):
    p10, p50, p90 = blend[str(y)]["ws7_blend_p10_p50_p90"]
    Nn[y] = two_piece(zb[i], p50, p10, p90) * 1000.0
Nn[2029] = two_piece(zb[4], *D["btm_nameplate_gw"]["2029"]) * 1000.0
Nn[2030] = Nn[2029]

# ---------------- labor ratios (one draw per path) ----------------
craft = rv(L["craft_hours_per_mw_all_trades"], lin=False)
s_e = rv(L["electrician_share_of_craft_hours"], lo=0.25, hi=0.65)
prefab = rv(L["prefab_decline_per_year_from_2026"], lo=0.0, hi=0.12)
H = rv(L["hours_per_fte_year"], lo=1900, hi=2800)
w0 = rv(L["timing_share_in_power_on_year"], lo=0.40, hi=0.70)
w2 = float(L["timing_share_two_years_before"])
w1 = 1.0 - w0 - w2
h_plant = rv(L["plant_electrician_hours_per_mw_nameplate"], lin=False)
pw0 = float(L["plant_timing_share_in_energize_year"])


def h_e(c):
    """Electrician hours per facility MW for the campuses that power on in year c."""
    return craft * s_e * (1.0 - prefab) ** max(0, c - 2026)


def hours_new(t):
    """Electrician hours worked in year t on campuses (power-on t, t+1, t+2) and on-site plants (t, t+1)."""
    dc = w0 * h_e(t) * A[t] + w1 * h_e(t + 1) * A[t + 1] + w2 * h_e(t + 2) * A[t + 2]
    plant = h_plant * (pw0 * Nn[t] + (1 - pw0) * Nn[t + 1])
    return dc, plant


# ---------------- supply ----------------
self_up = rv(S["self_employed_uplift"], lo=0.0, hi=0.2)
g = rv(S["pool_growth_per_year"], lo=0.0, hi=0.07)
smax = rv(S["dc_max_share_of_pool"], lo=0.10, hi=0.40)
flex = rv(S["flex_after_bind_year"], lo=0.0, hi=0.10)
pool = {t: S["oews_electricians_at_electrical_contractors_2025"] * (1 + self_up) * (1 + g) ** (t - 2025)
        for t in range(2025, 2030)}

fte, fte_dc, fte_plant, hrs = {}, {}, {}, {}
for t in range(2025, 2030):
    dc, pl = hours_new(t)
    hrs[t] = dc + pl
    fte_dc[t], fte_plant[t] = dc / H, pl / H
    fte[t] = hrs[t] / H
share = {t: fte[t] / pool[t] for t in fte}

# fit on 2026: 2026 power-on is observed, so the 2026 hours fit under the cap
ok = share[2026] <= smax
fit_rate = float(ok.mean())

# ---------------- slip and recovery ----------------
mult, slip_mw, rec_mw, bind = {}, {}, {}, {}
carry = np.zeros(N)
s_prev = np.zeros(N)
cap_share = smax.copy()
for t in (2026, 2027, 2028, 2029):
    K = cap_share * pool[t] * H
    done_carry = np.minimum(carry, K)
    frac_c = np.where(carry > 0, done_carry / np.maximum(carry, 1e-9), 1.0)
    rec = s_prev * frac_c
    k_rem = K - done_carry
    x_new = np.maximum(0.0, hrs[t] - k_rem)
    f = x_new / hrs[t]
    s_t = f * A[t]
    bind[t] = x_new > 0
    slip_mw[t], rec_mw[t] = s_t, rec
    mult[t] = (A[t] - s_t + rec) / A[t]
    carry = (carry - done_carry) + x_new
    s_prev = s_t + (s_prev - rec)
    cap_share = cap_share + flex * bind[t]  # wages, overtime, travelers and prefab respond after a year that binds

okn = ok.sum()


def cp(mask):
    return hround(float((mask & ok).sum() / okn), 3)


out = {"_about": __doc__.strip().splitlines()[0],
       "draws": N, "seed": int(P["seed"]),
       "fit_2026_kept_share": hround(fit_rate, 3)}

out["electrician_hours_per_facility_mw"] = {
    "_note": "p10/p50/p90 over the fitted draws. All-trade craft hours x electrician share; prefab lowers later cohorts.",
    "craft_all_trades_2026": pct(craft[ok], 0),
    "electricians_2026": pct(h_e(2026)[ok], 0),
    "electricians_2028": pct(h_e(2028)[ok], 0),
    "electrician_fte_years_per_mw_2026": pct((h_e(2026) / H)[ok], 2),
}

out["demand_fte"] = {
    str(t): dict(total=pct(fte[t][ok] / 1000, 1), campuses=pct(fte_dc[t][ok] / 1000, 1),
                 onsite_plants=pct(fte_plant[t][ok] / 1000, 1),
                 share_of_pool_pct=pct(100 * share[t][ok], 1),
                 pool_thousand=pct(pool[t][ok] / 1000, 0),
                 cap_thousand=pct(smax[ok] * pool[t][ok] / 1000, 1))
    for t in range(2025, 2029)}
out["demand_fte"]["_note"] = ("Thousand electrician FTE working on US data-center campuses and on-site gas plants, "
                              "before any slip; pool = construction electricians (OEWS at contractors + self-employed).")
out["need_growth_thousand_fte"] = {
    str(t): dict(change=pct((fte[t] - fte[t - 1])[ok] / 1000, 1),
                 pct_change=pct(100 * (fte[t] / fte[t - 1] - 1)[ok], 0),
                 pool_change=pct((pool[t] - pool[t - 1])[ok] / 1000, 1))
    for t in (2026, 2027, 2028)}

bind_any = bind[2027] | bind[2028]
out["balance"] = {
    "_note": "Probabilities over the fitted draws. Slip = facility GW of power-on moved out of the year (before "
             "recovery); net = power-on change in the year after recovery of last year's slip.",
    "p_bind": {"2027": cp(bind[2027]), "2028": cp(bind[2028]), "2027_or_2028": cp(bind_any)},
    "slip_gw_if_binds": {str(t): pct(slip_mw[t][ok & bind[t]] / 1000, 2) for t in (2027, 2028)},
    "net_power_on_change_gw_mean": {str(t): hround(float(((mult[t] - 1) * A[t])[ok].mean() / 1000), 2)
                                    for t in (2027, 2028, 2029)},
    "net_power_on_change_gw_p10": {str(t): hround(float(np.percentile(((mult[t] - 1) * A[t])[ok], 10) / 1000), 2)
                                   for t in (2027, 2028, 2029)},
}

# gap model cases (power_mult on grid and on-site load, 2026-2030)
med_if = {t: float(np.median(mult[t][ok & bind_any])) for t in (2027, 2028, 2029)}
mean_all = {t: float(mult[t][ok].mean()) for t in (2027, 2028, 2029)}
out["gap_model_cases"] = dict(
    _note="power_mult for gap model v4.3 (2026-2030), draws fitted on 2026. labor_binds: the world where data-center "
          "electrician hours pass the max share of the construction-electrician pool in 2027 or 2028 (probability "
          "below); power-on cut by the median share lost in those draws, with 2029 recovery. labor_mean: mean over "
          "all draws.",
    p_binds_2027_or_2028=cp(bind_any),
    labor_binds=dict(power_mult=[1.0, hround(med_if[2027], 3), hround(med_if[2028], 3), hround(med_if[2029], 3), 1.0]),
    labor_mean=dict(power_mult=[1.0, hround(mean_all[2027], 3), hround(mean_all[2028], 3), hround(mean_all[2029], 3), 1.0]),
)

# sensitivity: fixed max share (fit redone for each)
sens = {}
for s_fixed in (0.15, 0.20, 0.25, 0.30):
    ok_s = share[2026] <= s_fixed
    row = {"kept_2026": hround(float(ok_s.mean()), 3)}
    for t in (2027, 2028):
        row[str(t)] = hround(float(((share[t] > s_fixed) & ok_s).sum() / max(ok_s.sum(), 1)), 3)
    sens["max_share_%.2f" % s_fixed] = row
out["sensitivity_p_bind_at_fixed_max_share"] = sens
sens2 = {}
for lo, hi, name in ((0.0, 0.02, "growth_0_2pct"), (0.02, 0.035, "growth_2_3.5pct"), (0.035, 0.07, "growth_3.5_7pct")):
    m = ok & (g >= lo) & (g < hi)
    sens2[name] = dict(share=hround(float(m.sum() / okn), 3),
                       p_bind_2027_or_2028=hround(float((bind_any & m).sum() / max(m.sum(), 1)), 3))
out["sensitivity_by_pool_growth"] = sens2
m_hi = ok & (craft * s_e > np.percentile((craft * s_e)[ok], 67))
m_lo = ok & (craft * s_e < np.percentile((craft * s_e)[ok], 33))
out["sensitivity_by_hours_per_mw"] = dict(
    top_third=hround(float((bind_any & m_hi).sum() / m_hi.sum()), 3),
    bottom_third=hround(float((bind_any & m_lo).sum() / m_lo.sum()), 3))

# ---------------- cross-check: 2026 FTE from Census dollars ----------------
CC = P["census_check"]
vip = rv(CC["vip_2026_busd"], lo=60, hi=110) * 1e9
el_sh = rv(CC["electrical_share_of_vip"], lo=0.2, hi=0.7)
lab_sh = rv(CC["field_labor_share_of_electrical"], lo=0.12, hi=0.5)
cost_h = rv(C["loaded_cost_per_electrician_hour_usd"], lo=70, hi=220)
fte_census = vip * el_sh * lab_sh / (cost_h * H)
out["census_check_2026"] = dict(
    _note=CC["_note"] + " Floor, since C30 may miss part of the build.",
    fte_thousand=pct(fte_census / 1000, 1),
    model_fte_thousand=out["demand_fte"]["2026"]["total"])
cc_sens = {}
for k in (1.0, 1.5, 2.0):
    m = ok & (fte[2026] <= k * fte_census)
    cc_sens["census_x%.1f" % k] = dict(kept=hround(float(m.sum() / okn), 3),
                                       p_bind_2027_or_2028=hround(float((bind_any & m).sum() / max(m.sum(), 1)), 3))
out["census_check_2026"]["p_bind_if_2026_fte_at_most_census_x"] = cc_sens

# ---------------- cost: labor per MW vs a quarter of delay ----------------
lab_cost = h_e(2027) * cost_h / 1e6  # $M per MW
shell = float(C["shell_core_cost_per_mw_musd_2026"])
out["cost"] = {
    "_note": "E. Electrician labor per facility MW (2027 cohort) at a loaded hourly cost; share of JLL's 2026 shell "
             "and core cost; extra cost of a 30% data-center pay premium. Compare: one quarter of delay on ~$20-25M "
             "of IT per MW at a 25-35% annual carry (depreciation plus cost of capital) is ~$1.3-2.2M per MW.",
    "electrician_labor_musd_per_mw": pct(lab_cost[ok], 2),
    "share_of_shell_core_pct": pct(100 * lab_cost[ok] / shell, 1),
    "premium_30pct_musd_per_mw": pct(0.3 * lab_cost[ok], 2),
    "quarter_delay_cost_musd_per_mw": [hround(20 * 0.25 / 4, 2), hround(22.5 * 0.30 / 4, 2), hround(25 * 0.35 / 4, 2)],
}

# ---------------- hot spots: named campuses by state ----------------
smap = {k: v for k, v in P["state_mapping_for_sites_without_state"].items() if not k.startswith("_")}
adds = {}
covered = {2027: 0.0, 2028: 0.0}
for r in csv.DictReader(open(SITES), delimiter="\t"):
    st = r["state"] if r["state"] not in ("?", "") else smap.get(r["name"], "?")
    f = lambda k: float(r[k] or 0)
    a27 = max(0.0, f("mw_e27") - f("mw_e26"))
    a28 = max(0.0, f("mw_e28") - f("mw_e27"))
    a29 = max(0.0, (f("mw_e30") - f("mw_e28")) / 2.0)
    d = adds.setdefault(st, [0.0, 0.0, 0.0, 0])
    d[0] += a27
    d[1] += a28
    d[2] += a29
    d[3] += 1
    covered[2027] += a27
    covered[2028] += a28
med = {k: float(np.median(v[ok])) for k, v in (("craft", craft), ("s_e", s_e), ("prefab", prefab), ("H", H),
                                                 ("w0", w0))}
he = lambda c: med["craft"] * med["s_e"] * (1 - med["prefab"]) ** max(0, c - 2026)
mw1 = 1 - med["w0"] - w2
oews = S["oews_electricians_2025"]
hot = []
for st, (a27, a28, a29, n) in adds.items():
    if st == "?" or (a27 + a28) < 250:
        continue
    f27 = (med["w0"] * he(2027) * a27 + mw1 * he(2028) * a28 + w2 * he(2029) * a29) / med["H"]
    f28 = (med["w0"] * he(2028) * a28 + mw1 * he(2029) * a29) / med["H"]
    est = oews * CUST["share"].get(st, 0.0)
    hot.append(dict(state=st, sites=n, adds_mw_2027=hround(a27), adds_mw_2028=hround(a28),
                    named_site_fte_2027=hround(f27), named_site_fte_2028=hround(f28),
                    state_electricians_est=hround(est),
                    share_2027_pct=hround(100 * f27 / est, 1) if est else None,
                    share_2028_pct=hround(100 * f28 / est, 1) if est else None))
hot.sort(key=lambda d: -max(d["share_2027_pct"] or 0, d["share_2028_pct"] or 0))
model_on = {y: base[y]["total_on"][1] * 1000 for y in (2027, 2028)}
out["hot_spots"] = dict(
    _note="Named campuses only (Epoch site list, power-on adds by year; 2029 = half of 2028-2030 adds), at median "
          "parameters. State electricians = OEWS May 2025 (749,545) x the state's share of US residential "
          "electricity customers (EIA-861M) [E]; check: Texas 66.7k vs 71k reported. Named sites cover only part of "
          "the national build, so state shares are lower bounds.",
    named_site_share_of_model_power_on={str(y): hround(covered[y] / model_on[y], 2) for y in (2027, 2028)},
    texas_check=dict(est=hround(oews * CUST["share"]["TX"]), reported=P["texas_check"]["electricians"]),
    states=hot)

out["median_parameters"] = {k: hround(v, 3) for k, v in med.items()}
json.dump(out, open(out_path, "w"), indent=1)

print("fit kept", hround(fit_rate, 3))
for t in range(2025, 2029):
    print(t, "FTE k", out["demand_fte"][str(t)]["total"], "share %", out["demand_fte"][str(t)]["share_of_pool_pct"])
print("need growth", out["need_growth_thousand_fte"])
print("balance", json.dumps(out["balance"]))
print("cases", json.dumps(out["gap_model_cases"]))
print("sens", json.dumps(out["sensitivity_p_bind_at_fixed_max_share"]))
print("sens growth", json.dumps(sens2), "hours", out["sensitivity_by_hours_per_mw"])
print("hours/MW", json.dumps(out["electrician_hours_per_facility_mw"]))
print("cost", json.dumps(out["cost"]))
print("census check", json.dumps(out["census_check_2026"]))
print("hot", json.dumps(out["hot_spots"], indent=0)[:2500])
