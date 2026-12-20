"""Chip-side inputs for gap model v4 (2026-12-10), built from the supply-chain workstreams.

2026: the WS2 count (Epoch units), plus half the gap to a units-consistent Nvidia revenue check, plus the
      share of the WS3 HBM residual that may sit in chips Epoch did not count.
2027: the WS2 vendor plan by vendor x an execution factor by vendor x a rare demand shock, capped by the
      WS3 HBM ceiling (part of the 8-high lever used), the WS2 CoWoS ceiling, the WS4 substrate and
      T-glass ceiling (2026 output x growth of AI-grade substrate supply / change in substrate load per GW)
      and (v4.1, 2026-12-11) the WS4b TSMC N3/N2 logic ceiling (supply/logic_wafers/build_logic.py).
      (v4.2, 2026-12-11) the WS4c money ceiling: the facility GW buyers can pay for (supply/money/build_money.py).
2028 capacity: the lower of the 2028 substrate and logic ceilings.
2028 chips (v4.2): the lower of 2028 capacity and the 2028 money ceiling, per draw; the 2028 growth written out is
      chips 2028 / chips 2027. The v4.1 growth (1.05) stays in the inputs as growth.2028_v41.
Writes model/results/chip_inputs_v4.json: (p50, p10, p90) triples that gap_model_v4.py reads.

Usage: python3 -I model/chip_inputs_v4.py supply/accelerators/out/plan_2027.json \
           supply/hbm/out/hbm_balance.json model/inputs/chip_inputs_v4.json model/results/chip_inputs_v4.json
"""
import json, math, sys
import numpy as np
import os as _os, sys as _sys  # noqa: E401  WP109: one rounding rule for every script
_sys.path.insert(0, _os.path.join(_os.path.dirname(_os.path.abspath(__file__)), "..", "lib"))
from hround import hround  # noqa: E402  (lib/hround.py: round half-up on a tie, as the doc does)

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
    return [hround(float(v), nd) for v in np.percentile(x, [10, 50, 90])]


def triple(x, nd=2):
    p10, p50, p90 = np.percentile(x, [10, 50, 90])
    return [hround(float(p50), nd), hround(float(p10), nd), hround(float(p90), nd)]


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

# ---------------- TSMC N3/N2 front-end logic (WS4b, v4.1) ----------------
lg = P["logic"]
rl = lg["rho_with_plan"]
zl = rl * z0 + math.sqrt(1 - rl**2) * rng.standard_normal(N)
logic_cap = two_piece(zl, *lg["ceiling_2027"])
r28 = lg["rho_2027_2028"]
zl28 = r28 * zl + math.sqrt(1 - r28**2) * rng.standard_normal(N)
logic_cap28 = two_piece(zl28, *lg["ceiling_2028"])
cap28 = np.minimum(sub_cap28, logic_cap28)

# ---------------- money: what buyers can pay for (WS4c, v4.2) ----------------
mo = P.get("money")
if mo:
    rm = mo["rho_with_plan"]
    zm = rm * z0 + math.sqrt(1 - rm**2) * rng.standard_normal(N)
    money27 = two_piece(zm, *mo["ceiling_2027"])
    r2 = mo["rho_2027_2028"]
    money28 = two_piece(r2 * zm + math.sqrt(1 - r2**2) * rng.standard_normal(N), *mo["ceiling_2028"])
else:
    money27 = np.full(N, np.inf)
    money28 = np.full(N, np.inf)

chip27 = np.minimum.reduce([purchases, hbm_cap, cowos_cap, sub_cap, logic_cap, money27])
chip27_no_money = np.minimum.reduce([purchases, hbm_cap, cowos_cap, sub_cap, logic_cap])
chip27_no_logic = np.minimum.reduce([purchases, hbm_cap, cowos_cap, sub_cap, money27])
chip27_no_sub = np.minimum.reduce([purchases, hbm_cap, cowos_cap, logic_cap, money27])
chip27_no_sub_no_logic = np.minimum.reduce([purchases, hbm_cap, cowos_cap, money27])
chip28 = np.minimum(cap28, money28)
# WS24 case (supply/dram): the memory tax lowers the money ceiling; no new draws, so the base does not change
mt = (mo or {}).get("memory_tax_factor")
if mt:
    chip27_mt = np.minimum.reduce([purchases, hbm_cap, cowos_cap, sub_cap, logic_cap, money27 * mt["2027"]])
    chip28_mt = np.minimum(cap28, money28 * mt["2028"])
# Reconciliation cases (recon/, 2026-12-16): the money ceilings x a stress factor in 2027 and 2028; the physical ceilings
# stay. No new draws, so the base does not change.
rmf = (mo or {}).get("recon_money_factors", {}).get("factors")
recon_money = {}
if rmf:
    for _k, _f in rmf.items():
        _c27 = np.minimum.reduce([purchases, hbm_cap, cowos_cap, sub_cap, logic_cap, money27 * _f])
        _c28 = np.minimum(cap28, money28 * _f)
        recon_money[_k] = {"factor": _f, "chip27": triple(_c27), "chip28": triple(_c28),
                           "p_money_sets_2027": hround(float((_c27 == money27 * _f).mean()), 3),
                           "p_money_sets_2028": hround(float((_c28 == money28 * _f).mean()), 3),
                           "money_ceiling_2027_gw_p10_p50_p90": pct(money27 * _f),
                           "money_ceiling_2028_gw_p10_p50_p90": pct(money28 * _f)}
# WS4 cross-check case (2026-12-13): a named maker says critical substrate materials could be 20% short in 2027.
# The 2027 substrate ceiling is scaled so that its P50 = that share of the P50 plan; no new draws, so the base does not change.
sgc = s.get("materials_gap_case")
if sgc:
    f_sg = sgc["share_of_plan_2027"] * float(np.median(plan_tot)) / float(np.median(sub_cap))
    chip27_sg = np.minimum.reduce([purchases, hbm_cap, cowos_cap, sub_cap * f_sg, logic_cap, money27])
growth28 = chip28 / chip27


def gauss_rho(a, b):
    ra = np.argsort(np.argsort(a))
    rb = np.argsort(np.argsort(b))
    return 2 * math.sin(math.pi * float(np.corrcoef(ra, rb)[0, 1]) / 6)
plan_capped = np.minimum.reduce([plan_tot, hbm_cap, cowos_cap, sub_cap, logic_cap])
plan_no_sub = np.minimum.reduce([plan_tot, hbm_cap, cowos_cap, logic_cap])
plan_no_sub_no_logic = np.minimum.reduce([plan_tot, hbm_cap, cowos_cap])

binding = np.select([chip27 == purchases, chip27 == money27, chip27 == sub_cap, chip27 == logic_cap, chip27 == hbm_cap],
                    ["purchases", "money", "substrates", "logic", "hbm"], "cowos")
phys = np.minimum.reduce([hbm_cap, cowos_cap, sub_cap, logic_cap])
# WS0 (2026-12-11, outputs only, no new draws): which link sets the chip level, by rank bin of that level, so the gap
# model can join it to its own chip draws by rank (its chip27 and chip28 are fitted to these draws, so ranks match)
binding28 = np.select([chip28 == money28, chip28 == logic_cap28], ["money", "logic"], "substrates")


def by_rank_bin(level, lab, names, nb=20):
    rb = np.argsort(np.argsort(level)) * nb // len(level)
    return [{n: hround(float((lab[rb == b] == n).mean()), 4) for n in names} for b in range(nb)]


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
            "tglass_is_tighter_share": hround(float((tg27 < sap27).mean()), 3),
            "load_per_gw_p10_p50_p90": pct(load27), "slack_2026_p10_p50_p90": pct(slack26),
        },
        "p_substrate_below_purchases": hround(float((sub_cap < purchases).mean()), 3),
        "p_substrate_below_plan": hround(float((sub_cap < plan_tot).mean()), 3),
        "p_substrate_below_hbm_ceiling": hround(float((sub_cap < hbm_cap).mean()), 3),
        "logic_ceiling_gw_p10_p50_p90": pct(logic_cap),
        "p_logic_below_purchases": hround(float((logic_cap < purchases).mean()), 3),
        "p_logic_below_plan": hround(float((logic_cap < plan_tot).mean()), 3),
        "p_logic_below_substrates": hround(float((logic_cap < sub_cap).mean()), 3),
        "lowest_physical_ceiling_gw_p10_p50_p90": pct(phys),
        "p_physical_below_purchases": hround(float((phys < purchases).mean()), 3),
        "chip27_without_logic_cap_p10_p50_p90": pct(chip27_no_logic),
        "chip27_without_substrate_cap_p10_p50_p90": pct(chip27_no_sub),
        "chip27_without_substrate_or_logic_cap_p10_p50_p90": pct(chip27_no_sub_no_logic),
        "money_ceiling_gw_p10_p50_p90": pct(money27),
        "p_money_below_physical": hround(float((money27 < phys).mean()), 3),
        "p_money_below_purchases": hround(float((money27 < purchases).mean()), 3),
        "chip27_without_money_cap_p10_p50_p90": pct(chip27_no_money),
        "share_binding": {b: hround(float((binding == b).mean()), 3) for b in ("purchases", "money", "substrates", "logic", "hbm", "cowos")},
        "by_vendor": by_vendor,
    },
    "substrate_2028": {
        "ceiling_gw_p10_p50_p90": pct(sub_cap28),
        "basis": "2027 substrate ceiling x min(substrate, T-glass growth in 2028) / change in load per GW",
    },
    "logic_2028": {
        "ceiling_gw_p10_p50_p90": pct(logic_cap28),
        "basis": "WS4b: AI N3 + N2 starts for 2028 shipments x facility kW per wafer (2027 mix, x change in 2028) + Blackwell on 4nm",
    },
    "capacity_2028": {
        "ceiling_gw_p10_p50_p90": pct(cap28),
        "p_logic_tighter": hround(float((logic_cap28 < sub_cap28).mean()), 3),
        "basis": "lower of the 2028 substrate and logic ceilings, per draw",
    },
    "money_2028": {
        "ceiling_gw_p10_p50_p90": pct(money28),
        "p_money_below_capacity": hround(float((money28 < cap28).mean()), 3),
        "basis": "WS4c money ceiling for 2028 (supply/money/out/money_balance.json), joint with 2027 (rho from WS4c)",
    },
    "chip28": triple(chip28),
    "binding_by_rank_bin": {
        "bins": 20, "basis": "share of draws in each 5% rank bin of the chip level (lowest first) where each link sets it",
        "2027": by_rank_bin(chip27, binding, ("purchases", "money", "substrates", "logic", "hbm", "cowos")),
        "2028": by_rank_bin(chip28, binding28, ("money", "logic", "substrates")),
    },
    "chip28_basis": "lower of the 2028 capacity ceiling and the 2028 money ceiling, per draw (v4.2)",
    "rho_chip27_chip28": hround(gauss_rho(chip27, chip28), 3),
    "growth28_p50_p10_p90": triple(growth28, 3),
    "chip27_without_money_cap": triple(chip27_no_money),
    "chip27_plan_capped": triple(plan_capped),
    "chip27_plan_without_substrate_cap": triple(plan_no_sub),
    "chip27_plan_without_substrate_or_logic_cap": triple(plan_no_sub_no_logic),
    "growth": {"2028": triple(growth28, 3), "2029": P["growth"]["2029"], "2030": P["growth"]["2030"],
               "2028_v41": P["growth"].get("2028_v41", P["growth"]["2028"])},
}
if mt:
    out["memory_tax"] = {"chip27": triple(chip27_mt), "chip28": triple(chip28_mt), "factor": {"2027": mt["2027"], "2028": mt["2028"]},
                         "p_money_sets_2027": hround(float((chip27_mt == money27 * mt["2027"]).mean()), 3),
                         "p_money_sets_2028": hround(float((chip28_mt == money28 * mt["2028"]).mean()), 3),
                         "basis": "WS24 memory-tax case: money ceilings x the factors, other ceilings unchanged (p50, p10, p90)"}
if recon_money:
    out["recon_money"] = {**recon_money, "basis": "Reconciliation cases: money ceilings x the factor in 2027 and 2028, other ceilings unchanged (p50, p10, p90)"}
if sgc and mt:
    chip27_low = np.minimum.reduce([purchases, hbm_cap, cowos_cap, sub_cap * f_sg, logic_cap, money27 * mt["2027"]])
    out["low_2027"] = {"chip27": triple(chip27_low), "chip28": triple(chip28_mt),
                       "basis": "Both downside cases together: the memory tax on the money ceiling and the 2027 substrate ceiling at 0.8 x the plan (p50, p10, p90)"}
if sgc:
    out["substrates_materials_gap"] = {"chip27": triple(chip27_sg), "chip28": triple(chip28), "factor_on_2027_ceiling": hround(f_sg, 3),
                                       "substrate_ceiling_2027_gw_p10_p50_p90": pct(sub_cap * f_sg),
                                       "p_substrates_set_2027": hround(float((chip27_sg == sub_cap * f_sg).mean()), 3),
                                       "basis": "Case: 2027 substrate ceiling at 0.8 x the plan at P50 (a maker's statement); 2028 unchanged (p50, p10, p90)"}
with open(out_path, "w") as f:
    json.dump(out, f, indent=1)
print("chip26 (p50, p10, p90):", out["chip26"], out["chip26_parts"])
print("chip27 (p50, p10, p90):", out["chip27"])
for kk, vv in out["chip27_parts"].items():
    print(" ", kk, vv)
print("chip27 at full plan, capped:", out["chip27_plan_capped"], "| without substrate cap:", out["chip27_plan_without_substrate_cap"],
      "| without substrate or logic cap:", out["chip27_plan_without_substrate_or_logic_cap"])
print("money 2027:", pct(money27), "| 2028:", pct(money28), "| chip28:", triple(chip28), "| growth28:", triple(growth28, 3),
      "| rho chip27-chip28:", hround(gauss_rho(chip27, chip28), 3))
print("substrate ceiling 2028:", out["substrate_2028"]["ceiling_gw_p10_p50_p90"], "| logic 2028:", out["logic_2028"]["ceiling_gw_p10_p50_p90"],
      "| capacity 2028:", out["capacity_2028"])
