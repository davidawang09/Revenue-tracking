"""Chip-side inputs for gap model v4 (2026-12-10), built from the supply-chain workstreams.

2026: the WS2 count (Epoch units), plus half the gap to a units-consistent Nvidia revenue check, plus the
      share of the WS3 HBM residual that may sit in chips Epoch did not count.
2027: the WS2 vendor plan by vendor x an execution factor by vendor x a rare demand shock, capped by the
      WS3 HBM ceiling (part of the 8-high lever used), the WS2 CoWoS ceiling and the WS4 substrate and
      T-glass ceiling (2026 output x growth of AI-grade substrate supply / change in substrate load per GW).
Writes model/results/chip_inputs_v4.json: (p50, p10, p90) triples that gap_model_v4.py reads.

Usage: python3 -I model/chip_inputs_v4.py supply/accelerators/out/plan_2027.json \
           supply/hbm/out/hbm_balance.json model/inputs/chip_inputs_v4.json model/results/chip_inputs_v4.json
"""
import json, math, sys
import numpy as np

plan_path, hbm_path, inp_path, out_path = sys.argv[1:5]
plan = json.load(open(plan_path))
hbm = json.load(open(hbm_path))
P = json.load(open(inp_path))
N = int(P["draws"])
rng = np.random.default_rng(int(P["seed"]))
Z90 = 1.2816


def two_piece(z, p10, p50, p90):
    """Lognormal two-piece through p10, p50, p90 (as in the gap model)."""
    sl = math.log(p50 / p10) / Z90
    sh = math.log(p90 / p50) / Z90
    return p50 * np.exp(np.where(z < 0, z * sl, z * sh))


def tri_from_u(u, lo, mode, hi):
    """Inverse CDF of a triangular distribution."""
    lo, mode, hi = float(lo), float(mode), float(hi)
    c = (mode - lo) / (hi - lo)
    return np.where(u < c, lo + np.sqrt(u * (hi - lo) * (mode - lo)),
                    hi - np.sqrt((1 - u) * (hi - lo) * (hi - mode)))


def tri(lmh, n=N):
    return tri_from_u(rng.random(n), *lmh)


def norm_cdf(z):
    return 0.5 * (1 + np.vectorize(math.erf)(z / math.sqrt(2)))


def pct(x, nd=2):
    return [round(float(v), nd) for v in np.percentile(x, [10, 50, 90])]


def triple(x, nd=2):
    p10, p50, p90 = np.percentile(x, [10, 50, 90])
    return [round(float(p50), nd), round(float(p10), nd), round(float(p90), nd)]


# ---------------- 2026 ----------------
c = P["chip26"]
count = c["count_facility_gw"] * (1 + c["count_sd_share"] * rng.standard_normal(N))
nv_rev_cy = c["nvidia_fy27_dc_revenue_b"] * tri(c["cy_over_fy_factor"]) / tri(c["nvidia_rev_per_facility_gw_b"])
nv_uplift = 0.5 * (nv_rev_cy - c["nvidia_count_gw"])
r10, r50, r90 = c["hbm_residual_eb"]
zr = rng.standard_normal(N)
resid = np.clip(r50 + np.where(zr < 0, zr * (r50 - r10) / Z90, zr * (r90 - r50) / Z90), 0, None)
resid_left = np.clip(resid - np.clip(nv_uplift, 0, None) * c["nvidia_eb_per_facility_gw_2026"], 0, None)
resid_chips_gw = resid_left * tri(c["residual_share_in_uncounted_chips"]) / c["non_nvidia_eb_per_facility_gw_2026"]
chip26 = count + nv_uplift + resid_chips_gw

# ---------------- 2027 ----------------
k = P["chip27"]
vend = plan["plan_2027"]["by_vendor"]
rho = k["vendor_common_rho"]
z0 = rng.standard_normal(N)
e0 = rng.standard_normal(N)
plan_tot = np.zeros(N)
exec_tot = np.zeros(N)
by_vendor = {}
for v, x in vend.items():
    p10, p50, p90 = x["facility_gw_p10_p50_p90"]
    zv = math.sqrt(rho) * z0 + math.sqrt(1 - rho) * rng.standard_normal(N)
    gw = two_piece(zv, p10, p50, p90)
    # execution: Gaussian copula (rho 0.3 across vendors) onto a triangular marginal
    ue = norm_cdf(math.sqrt(0.3) * e0 + math.sqrt(0.7) * rng.standard_normal(N))
    ex = tri_from_u(ue, *k["execution"][v])
    plan_tot += gw
    exec_tot += gw * ex
    by_vendor[v] = {"plan_gw_p10_p50_p90": pct(gw), "execution_p10_p50_p90": pct(ex),
                    "after_execution_gw_p10_p50_p90": pct(gw * ex)}
shock = np.where(rng.random(N) < k["demand_shock_prob"], tri(k["demand_shock_mult"]), 1.0)
purchases = exec_tot * shock

h10, h50, h90 = k["hbm_ceiling_12hi"]
zh = rng.standard_normal(N)
c12 = two_piece(zh, h10, h50, h90)
e10, e50, e90 = k["hbm_ceiling_8hi"]
c8 = two_piece(zh, e10, e50, e90)
hbm_cap = c12 + tri(k["eight_hi_lever_used"]) * (c8 - c12)
w10, w50, w90 = k["cowos_ceiling"]
cowos_cap = two_piece(rng.standard_normal(N), w10, w50, w90)

# ---------------- substrates and T-glass (WS4) ----------------
s = P["substrate"]
rs = s["rho_with_plan"]
zs = rs * z0 + math.sqrt(1 - rs**2) * rng.standard_normal(N)
zt = 0.5 * zs + math.sqrt(0.75) * rng.standard_normal(N)
sap27 = tri_from_u(norm_cdf(zs), *s["sap_growth_2027"])
tg27 = tri_from_u(norm_cdf(zt), *s["tglass_growth_2027"])
load27 = tri(s["load_per_gw_2027"])
slack26 = tri(s["slack_2026"])
sub_cap = chip26 * slack26 * np.minimum(sap27, tg27) / load27
sap28 = tri(s["sap_growth_2028"])
tg28 = tri(s["tglass_growth_2028"])
load28 = tri(s["load_per_gw_2028"])
sub_cap28 = sub_cap * np.minimum(sap28, tg28) / load28

chip27 = np.minimum.reduce([purchases, hbm_cap, cowos_cap, sub_cap])
chip27_no_sub = np.minimum.reduce([purchases, hbm_cap, cowos_cap])
plan_capped = np.minimum.reduce([plan_tot, hbm_cap, cowos_cap, sub_cap])
plan_no_sub = np.minimum.reduce([plan_tot, hbm_cap, cowos_cap])

binding = np.select([chip27 == purchases, chip27 == sub_cap, chip27 == hbm_cap], ["purchases", "substrates", "hbm"], "cowos")
out = {
    "basis": {"draws": N, "seed": P["seed"], "unit": "global facility GW of new accelerators (chip TDP x 1.9)",
              "inputs": inp_path, "plan": plan_path, "hbm": hbm_path},
    "chip26": triple(chip26),
    "chip26_parts": {
        "count_p10_p50_p90": pct(count),
        "nvidia_revenue_check_cy2026_gw_p10_p50_p90": pct(nv_rev_cy),
        "nvidia_uplift_gw_p10_p50_p90": pct(nv_uplift),
        "hbm_residual_in_chips_gw_p10_p50_p90": pct(resid_chips_gw),
    },
    "chip27": triple(chip27),
    "chip27_parts": {
        "vendor_plan_gw_p10_p50_p90": pct(plan_tot),
        "after_execution_gw_p10_p50_p90": pct(exec_tot),
        "purchases_after_demand_shock_gw_p10_p50_p90": pct(purchases),
        "hbm_ceiling_with_part_of_8hi_lever_gw_p10_p50_p90": pct(hbm_cap),
        "cowos_ceiling_gw_p10_p50_p90": pct(cowos_cap),
        "substrate_ceiling_gw_p10_p50_p90": pct(sub_cap),
        "substrate_parts": {
            "sap_growth_p10_p50_p90": pct(sap27), "tglass_growth_p10_p50_p90": pct(tg27),
            "tglass_is_tighter_share": round(float((tg27 < sap27).mean()), 3),
            "load_per_gw_p10_p50_p90": pct(load27), "slack_2026_p10_p50_p90": pct(slack26),
        },
        "p_substrate_below_purchases": round(float((sub_cap < purchases).mean()), 3),
        "p_substrate_below_plan": round(float((sub_cap < plan_tot).mean()), 3),
        "p_substrate_below_hbm_ceiling": round(float((sub_cap < hbm_cap).mean()), 3),
        "chip27_without_substrate_cap_p10_p50_p90": pct(chip27_no_sub),
        "share_binding": {b: round(float((binding == b).mean()), 3) for b in ("purchases", "substrates", "hbm", "cowos")},
        "by_vendor": by_vendor,
    },
    "substrate_2028": {
        "ceiling_gw_p10_p50_p90": pct(sub_cap28),
        "basis": "2027 substrate ceiling x min(substrate, T-glass growth in 2028) / change in load per GW",
    },
    "chip27_plan_capped": triple(plan_capped),
    "chip27_plan_without_substrate_cap": triple(plan_no_sub),
    "growth": {y: P["growth"][y] for y in ("2028", "2029", "2030")},
}
with open(out_path, "w") as f:
    json.dump(out, f, indent=1)
print("chip26 (p50, p10, p90):", out["chip26"], out["chip26_parts"])
print("chip27 (p50, p10, p90):", out["chip27"])
for kk, vv in out["chip27_parts"].items():
    print(" ", kk, vv)
print("chip27 at full plan, capped:", out["chip27_plan_capped"], "| without substrate cap:", out["chip27_plan_without_substrate_cap"])
print("substrate ceiling 2028:", out["substrate_2028"]["ceiling_gw_p10_p50_p90"])
