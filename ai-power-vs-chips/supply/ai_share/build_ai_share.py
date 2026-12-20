"""WS13: AI share of new US data-center power, the install-lag credit and reused MW (Monte Carlo).

Usage: python3 -I build_ai_share.py INPUTS_JSON GAP_RESULTS_JSON GOV_LEDGER_JSON OUT_JSON

Inputs
  INPUTS_JSON       inputs/ai_share_inputs.json (anchors, ranges, sources and labels)
  GAP_RESULTS_JSON  model/results/gap_results_v4_4.json (v4.4 base: P50 path of total power switched on, grid and on-site)
  GOV_LEDGER_JSON   gov/out/gov_ledger.json (Epoch frontier campuses by grid region: end-2026, +2027, +2028, total)

Method (all GW are facility GW, the gap model's basis)
  1. Non-AI new power a year = base + k x AI adds, so AI share = (1 - base / total) / (1 + k).
     base: US non-AI IT energy growth (conventional servers, storage, non-AI network, moves out of old rooms)
           x PUE / 8.76 / load factor. Anchors: LBNL 2025 Update, IEA Energy and AI, LBNL 2018-2024 actuals.
     k:    CPU and storage fleets for AI agents, RAG and RL beyond the chip model's 1.9x chip-TDP basis, per GW of
           AI adds. Anchor: IDC 2Q26 non-accelerated server units.
  2. Cross-checks: JLL 2026 tenant mix (leasing) with on-site power, Epoch frontier campuses (a floor), v4.4 shares.
  3. Install lag L (months, vendor ship to go-live) = rack build and test + transport + site bring-up.
     Credit (GW of total power) = L/12 x (add rate at the year's end - add rate at its start); a boundary rate is
     the geometric mean of the annual adds on either side. v4.4: total x ((total / previous)^(2/12) - 1).
  4. Reused MW = mines converted on power already on (named projects 2026-2027, a pool after) + GPU retirements
     + re-let halls + enterprise AI servers in existing rooms.
  5. Writes the lens table, the lag and reuse tables and the gap-model inputs (model v4.5).
"""
import json
import math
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

inp_path, gap_path, ledger_path, out_path = sys.argv[1:5]
I = json.load(open(inp_path))
GAP = json.load(open(gap_path))
LEDGER = json.load(open(ledger_path))

YEARS = I["years"]
N = int(I["draws"])
rng = np.random.default_rng(int(I["seed"]))


def tri(r, n=N):
    lo, mode, hi = (float(x) for x in r)
    if hi == lo:
        return np.full(n, lo)
    return rng.triangular(lo, mode, hi, n)


def pct(x, nd=2):
    return [hround(float(v), nd) for v in np.percentile(x, [10, 50, 90])]


def model_triple(x, nd=3):
    """(p50, p10, p90) as the gap model's two-piece draws take them."""
    p10, p50, p90 = np.percentile(x, [10, 50, 90])
    return [hround(float(p50), nd), hround(float(p10), nd), hround(float(p90), nd)]


# --- v4.4 path (P50) of total power switched on, grid and on-site load ----------------------------------------------
base_rows = {r["year"]: r for r in GAP["base"]}
TOT = [float(base_rows[y]["total_on"][1]) for y in YEARS]
GRID = [float(base_rows[y]["grid"][1]) for y in YEARS]
BTM = [float(base_rows[y]["btm_load"][1]) for y in YEARS]
LAG = I["install_lag"]
T_PREV = float(LAG["total_2025_gw"])
g_last = min(max(TOT[-1] / TOT[-2], 0.8), 2.5)
T_EXT = [T_PREV] + TOT + [TOT[-1] * g_last]  # 2025, 2026-2030, 2031 (2030 growth carried one year)

# --- 1. Non-AI new power: base + k x AI adds --------------------------------------------------------------------------
nb = I["nonai_base"]
base_twh = (tri(nb["conventional_twh_per_year"]) + tri(nb["storage_twh_per_year"])
            + tri(nb["network_nonai_twh_per_year"]) + tri(nb["moves_twh_per_year"]))
base_pue = tri(nb["pue"])
base_lf = tri(nb["load_factor"])
base_gw = base_twh * base_pue / 8.76 / base_lf

ka = I["k_agentic"]
k_gw_2026 = (tri(ka["excess_units_m"]) * tri(ka["ai_driven_share"]) * tri(ka["us_share"])
             * tri(ka["kw_per_server"]) * tri(ka["pue"]))  # million servers x kW = GW
k0 = k_gw_2026 / float(ka["ai_adds_2026_gw"])
k_by_year = [k0 * tri(m) for m in ka["year_mult"]]

lens_a = []
share_a_draws = []
for t, y in enumerate(YEARS):
    T = TOT[t]
    a = np.clip((1 - base_gw / T) / (1 + k_by_year[t]), 0.7, 0.98)
    nonai = T * (1 - a)
    share_a_draws.append(a)
    lens_a.append({"year": y, "total_on_p50_v4_4": T, "nonai_base_gw": pct(base_gw), "k_agentic": pct(k_by_year[t], 4),
                   "nonai_gw_at_p50_total": pct(nonai), "ai_share": pct(a, 3)})

# LBNL-only path (reference case, no agentic CPU): an upper bound on the AI share
lb = I["lbnl_anchor"]["twh"]
lbnl_conv = (lb["conventional_servers"]["2030_ref"] - lb["conventional_servers"]["2024"]) / 6
lbnl_stor = (lb["storage"]["2030_ref"] - lb["storage"]["2024"]) / 6
lbnl_base_gw = (lbnl_conv + lbnl_stor + 0.3) * tri(nb["pue"]) / 8.76 / tri(nb["load_factor"])
# 2018-2024 pace: conventional + storage + the non-AI part of network (about a third of its growth then) [E]
hist_twh = ((lb["conventional_servers"]["2024"] - lb["conventional_servers"]["2018"])
            + (lb["storage"]["2024"] - lb["storage"]["2018"])
            + (lb["network"]["2024"] - lb["network"]["2018"]) / 3) / 6
hist_gw = hist_twh * 1.45 / 8.76 / 0.5  # 2018-2024 average PUE ~1.5 falling to 1.45; LBNL's 50% use

# --- 2. Cross-checks ------------------------------------------------------------------------------------------------
jm = I["jll_mix"]
w = jm["weights"]
lease_ai = sum(w[g] * tri(jm["ai_fraction"][g]) for g in w)
btm_ai = tri(jm["btm_ai_fraction"])
lens_b = []
for t, y in enumerate(YEARS):
    sh = (GRID[t] * lease_ai + BTM[t] * btm_ai) / (GRID[t] + BTM[t])
    lens_b.append({"year": y, "lease_ai_share": pct(lease_ai, 3), "with_onsite": pct(sh, 3),
                   "implied_nonai_gw_at_p50_total": hround(float(TOT[t] * (1 - np.median(sh))), 2)})

regions = LEDGER["regions"]
# WP109: the floor sums the regions' campus MW and rounds once (not the regions' 1-decimal GW stores)
campus = [sum(r["campus_mw"][i] for r in regions.values()) / 1000 for i in range(4)]
epoch = {"end_2026_gw": hround(campus[0], 1), "adds_2027_gw": hround(campus[1], 1), "adds_2028_gw": hround(campus[2], 1),
         "share_of_p50_total_2027": hround(campus[1] / TOT[1], 3), "share_of_p50_total_2028": hround(campus[2] / TOT[2], 3),
         "note": "Epoch frontier campuses only (the largest AI sites): a floor on AI power, not an estimate of it."}

v44_share = I["v4_4"]["ai_share"]
v44_nonai = [hround(TOT[t] * (1 - v44_share[t][0]), 2) for t in range(len(YEARS))]

# --- 3. Install lag and the credit ------------------------------------------------------------------------------------
L_by_year = []
for y in YEARS:
    rack = LAG["rack_build_test_months"]["2026" if y == 2026 else "2027plus"]
    L_by_year.append(tri(rack) + tri(LAG["transport_months"]) + tri(LAG["site_bringup_months"]))

lag_rows = []
for t, y in enumerate(YEARS):
    Tm, T0, Tp = T_EXT[t], T_EXT[t + 1], T_EXT[t + 2]
    r_start, r_end = math.sqrt(Tm * T0), math.sqrt(T0 * Tp)
    cred = L_by_year[t] / 12 * (r_end - r_start)
    g = min(max(T0 / Tm, 0.8), 2.5)
    cred_v44 = T0 * (g ** (LAG["v4_4_lag_months"] / 12) - 1)
    a_new = float(np.median(share_a_draws[t]))
    lag_rows.append({"year": y, "lag_months": pct(L_by_year[t], 2), "rate_start_gw_yr": hround(r_start, 2),
                     "rate_end_gw_yr": hround(r_end, 2), "credit_total_gw": pct(cred, 2),
                     "credit_ai_gw_p50": kr(float(np.median(cred)) * a_new, 2),
                     "credit_pct_of_total_p50": hround(float(np.median(cred)) / T0 * 100, 1),
                     "v4_4_credit_total_gw": hround(cred_v44, 2), "v4_4_credit_ai_gw": kr(cred_v44 * v44_share[t][0], 2),
                     "v4_4_credit_pct": hround(cred_v44 / T0 * 100, 1)})

# --- 4. Reused MW ---------------------------------------------------------------------------------------------------
ru = I["reuse"]
fpi = tri(ru["facility_per_it"])
reuse_rows = []
reuse_draws = []
for t, y in enumerate(YEARS):
    ys = str(y)
    comp = {}
    if ys in ru["named_it_mw"]:
        conv = np.zeros(N)
        for name, p in ru["named_it_mw"][ys].items():
            gw = tri(p["mw"]) * tri(p["existing"]) * fpi / 1000
            comp[name] = hround(float(np.median(gw)), 3)
            conv += gw
    else:
        conv = tri(ru["pool_gw"][ys])
        comp["mine_pool"] = hround(float(np.median(conv)), 3)
    ret = tri(ru["gpu_retirements_gw"][ys])
    rel = tri(ru["relet_halls_gw"])
    ent = tri(ru["enterprise_rooms_gw"])
    tot_r = conv + ret + rel + ent
    reuse_draws.append(tot_r)
    reuse_rows.append({"year": y, "mines_converted_gw": pct(conv), "gpu_retirements_gw": pct(ret),
                       "relet_halls_gw": pct(rel), "enterprise_rooms_gw": pct(ent), "total_gw": pct(tot_r),
                       "named_or_pool_p50_gw": comp, "v4_4_p50_gw": I["v4_4"]["reuse"][t][0]})

# --- 5. Effect on AI-usable power at the v4.4 P50 path (deterministic, medians) ----------------------------------------
effect = []
for t, y in enumerate(YEARS):
    a_new = float(np.median(share_a_draws[t]))
    a_old = v44_share[t][0]
    T0 = TOT[t]
    d_share = T0 * (a_new - a_old)
    d_lag = unr(lag_rows[t]["credit_ai_gw_p50"]) - unr(lag_rows[t]["v4_4_credit_ai_gw"])
    d_reuse = float(np.median(reuse_draws[t])) - I["v4_4"]["reuse"][t][0]
    effect.append({"year": y, "ai_share_gw": hround(d_share, 2), "lag_credit_gw": hround(d_lag, 2),
                   "reuse_gw": hround(d_reuse, 2), "total_gw": hround(d_share + d_lag + d_reuse, 2)})

# --- gap-model cases (model v4.5) -------------------------------------------------------------------------------------
cases = {
    "ws13": {
        "nonai_base": [model_triple(base_gw) for _ in YEARS],
        "k_agentic": [model_triple(k, 4) for k in k_by_year],
        "lag_months": [model_triple(L, 2) for L in L_by_year],
        "reuse": [model_triple(r) for r in reuse_draws],
        "basis": "AI share = clip((1 - base / total) / (1 + k), 0.7, 0.98) per draw; centered lag credit; reuse added",
    },
    "jll_mix": {"ai_share": [model_triple((GRID[t] * lease_ai + BTM[t] * btm_ai) / (GRID[t] + BTM[t])) for t in range(len(YEARS))],
                "basis": "cross-check lens as a share (v4.4 form), WS13 lag and reuse"},
    "lbnl_cpu_flat": {"nonai_base": [model_triple(lbnl_base_gw) for _ in YEARS], "k_agentic": [[0.0, 0.0, 0.0] for _ in YEARS],
                      "basis": "LBNL reference path, no agentic CPU fleets: upper bound on the AI share"},
    "nonai_at_2018_2024_pace": {"nonai_base": [[hround(hist_gw, 3), hround(0.8 * hist_gw, 3), hround(1.25 * hist_gw, 3)] for _ in YEARS],
                                "basis": "non-AI new power at LBNL's 2018-2024 pace (cloud boom), WS13 k, lag and reuse"},
}

out = {
    "about": "WS13 (2026-12-12): AI share of new US data-center power, install-lag credit and reused MW. "
             "Inputs: supply/ai_share/inputs/ai_share_inputs.json. Labels: F fact, E estimate, I inference.",
    "draws": N, "seed": int(I["seed"]),
    "v4_4_path_p50": {"years": YEARS, "total_on": TOT, "grid": GRID, "btm_load": BTM, "total_2025": T_PREV},
    "anchors": {"lbnl_reference_nonai_gw_per_year": pct(lbnl_base_gw), "lbnl_2018_2024_nonai_gw_per_year": hround(hist_gw, 2),
                "lbnl_conventional_twh_per_year_2024_2030": hround(lbnl_conv, 2),
                "lbnl_conventional_twh_per_year_2018_2024": hround((lb["conventional_servers"]["2024"] - lb["conventional_servers"]["2018"]) / 6, 2),
                "k_gw_2026_us": pct(k_gw_2026, 3)},
    "lens_a_nonai": lens_a,
    "lens_b_jll": lens_b,
    "epoch_floor": epoch,
    "v4_4_share_and_implied_nonai_gw": [{"year": y, "ai_share": v44_share[t], "implied_nonai_gw": v44_nonai[t]} for t, y in enumerate(YEARS)],
    "install_lag": lag_rows,
    "reuse": reuse_rows,
    "effect_on_ai_power_at_v4_4_p50_path": effect,
    "gap_model_cases": cases,
}
with open(out_path, "w") as f:
    json.dump(out, f, indent=1)

print("Non-AI base GW/yr", pct(base_gw), "| LBNL ref", pct(lbnl_base_gw), "| 2018-2024 pace", hround(hist_gw, 2),
      "| k 2026", pct(k0, 4), "| k GW 2026", pct(k_gw_2026, 3))
print(f"{'year':<6}{'total':<7}{'AI share A':<22}{'non-AI GW':<20}{'JLL+onsite':<22}{'v4.4':<6}{'v4.4 non-AI':<12}")
for t, y in enumerate(YEARS):
    print(f"{y:<6}{TOT[t]:<7}{str(lens_a[t]['ai_share']):<22}{str(lens_a[t]['nonai_gw_at_p50_total']):<20}"
          f"{str(lens_b[t]['with_onsite']):<22}{v44_share[t][0]:<6}{v44_nonai[t]:<12}")
print("Epoch floor:", epoch)
for r in lag_rows:
    print("lag", r["year"], r["lag_months"], "credit total", r["credit_total_gw"], "AI", r["credit_ai_gw_p50"],
          f"({r['credit_pct_of_total_p50']}%)", "| v4.4", r["v4_4_credit_total_gw"], "AI", r["v4_4_credit_ai_gw"], f"({r['v4_4_credit_pct']}%)")
for r in reuse_rows:
    print("reuse", r["year"], r["total_gw"], "mines", r["mines_converted_gw"], "ret", r["gpu_retirements_gw"], "| v4.4", r["v4_4_p50_gw"], r["named_or_pool_p50_gw"])
for e in effect:
    print("effect", e)
print("cases:", json.dumps(cases["ws13"]["nonai_base"][0]), json.dumps(cases["ws13"]["k_agentic"]), json.dumps(cases["ws13"]["lag_months"]))
print("reuse case:", json.dumps(cases["ws13"]["reuse"]))
print("jll case:", json.dumps(cases["jll_mix"]["ai_share"]))
print("lbnl flat:", json.dumps(cases["lbnl_cpu_flat"]["nonai_base"][0]), "| 2018-2024 pace:", json.dumps(cases["nonai_at_2018_2024_pace"]["nonai_base"][0]))
