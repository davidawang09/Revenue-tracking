"""WS5: optics and networking, 2026-2028 (2026-12-11).

Question: do optical transceivers (and the lasers inside them) cap the GW of AI accelerators that can
be put to work in 2026-2028, or do chips (model v4.2) bind first?

Method (per Monte Carlo draw):
  ports[p]        = 800G-equivalent optical port-ends per accelerator of product p (triangular, with a
                    common network factor across products: tiers, front-end and storage upgrades)
  net[p, y]       = ports[p] x (1 - AEC share x NIC-side fraction - CPO share x switch-side fraction)
  intensity[y]    = sum_p GW share[p, y] x net[p, y] / facility kW per unit[p] x spares   (M 800G-eq per GW)
  need[y]         = chips[y] (model v4.2, global facility GW) x intensity[y]
  supply_ai[y]    = 800G+ module forecasts (800G-eq) x AI share - Chinese AI demand outside our chip count
  ceiling[y]      = supply_ai[y] / intensity[y]          (GW of accelerators that optics can serve)
Checks: 2026 spend against TrendForce's $26B AI optics market; 2027 200G EML lanes against laser supply;
2027 need at the 50 GW vendor plan; a case where US sites may use only non-Chinese modules.

Usage: python3 -I supply/optics/build_optics.py supply/optics/inputs/optics_inputs.json \
           model/results/chip_inputs_v4.json supply/money/out/money_balance.json supply/optics/out/optics_balance.json
"""
import json, math, sys
import numpy as np
import os as _os, sys as _sys  # noqa: E401  WP109: one rounding rule for every script
_sys.path.insert(0, _os.path.join(_os.path.dirname(_os.path.abspath(__file__)), "..", "..", "lib"))
from hround import hround  # noqa: E402  (lib/hround.py: round half-up on a tie, as the doc does)

inp_path, chip_path, money_path, out_path = sys.argv[1:5]
P = json.load(open(inp_path))
CI = json.load(open(chip_path))
MB = json.load(open(money_path))
N = int(P["draws"])
rng = np.random.default_rng(int(P["seed"]))
YEARS = ["2026", "2027", "2028"]
Z90 = 1.2816
_erf = np.vectorize(math.erf)


def norm_cdf(z):
    return 0.5 * (1 + _erf(z / math.sqrt(2)))


def tri_from_u(u, lo, mode, hi):
    lo, mode, hi = float(lo), float(mode), float(hi)
    if hi <= lo:
        return np.full(np.shape(u), lo)
    c = (mode - lo) / (hi - lo)
    return np.where(u < c, lo + np.sqrt(u * (hi - lo) * (mode - lo)),
                    hi - np.sqrt((1 - u) * (hi - lo) * (hi - mode)))


def tri(lmh, n=N):
    return tri_from_u(rng.random(n), *lmh)


def two_piece(z, p10, p50, p90):
    sl = math.log(p50 / p10) / Z90
    sh = math.log(p90 / p50) / Z90
    return p50 * np.exp(np.where(z < 0, z * sl, z * sh))


def pct(x, nd=1):
    return [hround(float(v), nd) for v in np.percentile(x, [10, 50, 90])]


# ---------------- chips (model v4.2, global facility GW) ----------------
z27 = rng.standard_normal(N)
z26 = 0.5 * z27 + math.sqrt(1 - 0.25) * rng.standard_normal(N)
r28 = float(CI.get("rho_chip27_chip28", 0.5))
z28 = r28 * z27 + math.sqrt(1 - r28**2) * rng.standard_normal(N)
chips = {}
for y, z in zip(YEARS, (z26, z27, z28)):
    p50, p10, p90 = CI["chip" + y[2:]]
    chips[y] = two_piece(z, p10, p50, p90)
pl = P["plan_2027_facility_gw_p10_p50_p90"]
plan27 = two_piece(rng.standard_normal(N), *pl)

# ---------------- ports per unit (common network factor) ----------------
prods = {k: v for k, v in P["products"].items() if not k.startswith("_")}
rho = P["network_factor_rho"]
znet = rng.standard_normal(N)
U_ports = {}
ports = {}
for k, v in prods.items():
    zp = math.sqrt(rho) * znet + math.sqrt(1 - rho) * rng.standard_normal(N)
    U_ports[k] = norm_cdf(zp)
    ports[k] = tri_from_u(U_ports[k], *v["ports"])

aec_frac = tri(P["aec_port_fraction"])
cpo_frac = tri(P["cpo_port_fraction"])
spares = tri(P["spares"])
growth28 = tri(P["port_growth_2028"])
aec = {y: tri(P["aec_link_share"][y]) for y in YEARS}
cpo = {y: tri(P["cpo_switch_share"][y]) for y in YEARS}


def intensity(y, ports_override=None, no_sub=False):
    mix = P["gw_mix"][y]
    tot = sum(mix.values())
    out = np.zeros(N)
    for k, gw in mix.items():
        v = prods[k]
        pr = ports[k] if ports_override is None else ports_override[k]
        red = 0.0
        if not no_sub:
            if v["aec"]:
                red = red + aec[y] * aec_frac
            if v["cpo"]:
                red = red + cpo[y] * cpo_frac
        out = out + (gw / tot) * pr * (1 - red) / v["kw"]
    if y == "2028":
        out = out * growth28
    return out * spares


inten = {y: intensity(y) for y in YEARS}
need = {y: chips[y] * inten[y] for y in YEARS}

# ---------------- supply ----------------
sup_tot = {y: tri(P["supply_800geq_m"][y]) for y in YEARS}
ai_share = tri(P["ai_share_of_supply"])
china = {y: tri(P["china_ai_demand_800geq_m"][y]) for y in YEARS}
sup_ai = {y: np.maximum(sup_tot[y] * ai_share - china[y], 1.0) for y in YEARS}
ceiling = {y: sup_ai[y] / inten[y] for y in YEARS}

res = {"basis": {
    "draws": N, "seed": int(P["seed"]), "unit": P["unit"],
    "inputs": inp_path, "chips": chip_path + " (v4.2)",
    "method": "need = chips x 800G-eq per facility GW (product mix, ports per unit, AEC/CPO netted, spares); "
              "ceiling = (800G+ module forecasts x AI share - Chinese AI demand) / 800G-eq per GW"}}

by_year = {}
for y in YEARS:
    by_year[y] = {
        "chips_gw_p10_p50_p90": pct(chips[y]),
        "intensity_m_800geq_per_gw_p10_p50_p90": pct(inten[y], 2),
        "need_m_800geq_p10_p50_p90": pct(need[y]),
        "supply_total_m_800geq_p10_p50_p90": pct(sup_tot[y]),
        "supply_for_our_chips_m_800geq_p10_p50_p90": pct(sup_ai[y]),
        "optics_ceiling_gw_p10_p50_p90": pct(ceiling[y]),
        "supply_over_need_p10_p50_p90": pct(sup_ai[y] / need[y], 2),
        "p_optics_below_chips": hround(float((ceiling[y] < chips[y]).mean()), 3),
    }
res["by_year"] = by_year

# per-product intensity at the median ports (for the table)
res["intensity_by_product_m_per_gw_p50"] = {
    k: hround(float(np.median(ports[k])) / prods[k]["kw"], 2) for k in prods}
res["ports_per_unit_p10_p50_p90"] = {k: pct(ports[k], 1) for k in prods}

# ---------------- 2027 at the vendor plan (50 GW) ----------------
need_plan = plan27 * inten["2027"]
res["plan_2027"] = {
    "plan_gw_p10_p50_p90": pct(plan27),
    "need_m_800geq_p10_p50_p90": pct(need_plan),
    "supply_over_need_p10_p50_p90": pct(sup_ai["2027"] / need_plan, 2),
    "p_supply_below_plan_need": hround(float((sup_ai["2027"] < need_plan).mean()), 3),
    "need_over_chip_need_p50": hround(float(np.median(need_plan / need["2027"])), 3),
}

# ---------------- 2027 lasers: 200G lanes ----------------
L = P["lasers"]
lanes_share = tri(L["share_of_2027_800geq_on_200g_lanes"])
eml_share = tri(L["eml_share_of_200g_lanes_2027"])
cw_per_lane = tri(L["cw_per_200g_lane_siph"])
eml_sup = tri(L["eml200_supply_m"]["2027"])
cw_sup = tri(L["cw_supply_m"]["2027"])


def lasers(need_ports):
    lanes = need_ports * lanes_share * L["lanes_200g_per_800geq"]
    return lanes, lanes * eml_share, lanes * (1 - eml_share) * cw_per_lane


lanes27, eml27, cw27 = lasers(need["2027"])
lanesP, emlP, cwP = lasers(need_plan)
# EML share that the 200G EML supply allows at our chips (the rest must go to silicon photonics with CW lasers)
eml_share_max = np.clip(eml_sup / lanes27, 0, 1)
res["lasers_2027"] = {
    "lanes_200g_m_p10_p50_p90": pct(lanes27, 0),
    "eml200_need_m_p10_p50_p90": pct(eml27, 0),
    "eml200_supply_m_p10_p50_p90": pct(eml_sup, 0),
    "p_eml200_short_at_our_chips": hround(float((eml27 > eml_sup).mean()), 3),
    "p_eml200_short_at_plan": hround(float((emlP > eml_sup).mean()), 3),
    "eml_share_supply_allows_p10_p50_p90": pct(eml_share_max, 2),
    "cw_need_m_p10_p50_p90": pct(cw27, 0),
    "cw_need_if_all_non_eml_lanes_siph_m_p50": hround(float(np.median(lanes27 * (1 - eml_share_max) * cw_per_lane)), 0),
    "cw_supply_m_p10_p50_p90": pct(cw_sup, 0),
    "note": "Nomura 2026: 50M 200G EMLs, 171M CW lasers; 2028 200G EMLs 271M. 2027 supply interpolated [E].",
}

# ---------------- dollars ----------------
blended = MB["blended_price_per_gw_b"]
dollars = {}
for y in YEARS:
    price = tri(P["prices_usd_per_800geq"][y])
    spend = need[y] * price / 1000.0          # $B (M ports x $ / 1000)
    per_gw = inten[y] * price / 1000.0        # $B per facility GW
    dollars[y] = {
        "ai_optics_spend_for_our_chips_b_p10_p50_p90": pct(spend),
        "optics_b_per_facility_gw_p10_p50_p90": pct(per_gw, 2),
        "share_of_it_price_per_gw_p50": hround(float(np.median(per_gw)) / blended[y][1], 3),
    }
dollars["2026"]["trendforce_ai_optics_market_b"] = P["trendforce_ai_optics_market_b"]["2026"]
for y in YEARS:
    dollars[y]["goldman_all_optics_market_b"] = P["goldman_optics_market_b"][y]
res["dollars"] = dollars

# ---------------- cases ----------------
cases = {}
# a) every product at the top of its port range (three tiers, rich front-end), no AEC/CPO netting
hi_ports = {k: np.full(N, float(v["ports"][2])) for k, v in prods.items()}
for nm, kw in [("ports_at_top_no_substitution", dict(ports_override=hi_ports, no_sub=True)),
               ("no_aec_no_cpo", dict(no_sub=True))]:
    c = {}
    for y in YEARS:
        it = intensity(y, **kw)
        ce = sup_ai[y] / it
        c[y] = {"intensity_p50": hround(float(np.median(it)), 2), "ceiling_gw_p10_p50_p90": pct(ce),
                "p_optics_below_chips": hround(float((ce < chips[y]).mean()), 3)}
    cases[nm] = c
# b) supply at the bottom of the forecast range
c = {}
for y in YEARS:
    lo = P["supply_800geq_m"][y][0]
    s = np.maximum(lo * ai_share - china[y], 1.0)
    ce = s / inten[y]
    c[y] = {"ceiling_gw_p10_p50_p90": pct(ce), "p_optics_below_chips": hround(float((ce < chips[y]).mean()), 3)}
cases["supply_at_bottom_of_forecasts"] = c
# c) US sites limited to non-Chinese modules (a US ban on Chinese transceivers)
c = {}
for y in ["2027", "2028"]:
    ncs = tri(P["ban_case"]["non_chinese_share_of_supply"][y])
    us_share = P["us_share_of_global_chips_p50"][y]
    us_chips = chips[y] * us_share
    us_need = us_chips * inten[y]
    us_sup = sup_tot[y] * ai_share * ncs
    us_ceiling = us_sup / inten[y]
    short = np.maximum(us_chips - us_ceiling, 0)
    c[y] = {"us_chips_gw_p10_p50_p90": pct(us_chips), "us_need_m_800geq_p10_p50_p90": pct(us_need),
            "non_chinese_ai_supply_m_800geq_p10_p50_p90": pct(us_sup),
            "us_optics_ceiling_gw_p10_p50_p90": pct(us_ceiling),
            "p_optics_bind_us": hround(float((us_ceiling < us_chips).mean()), 3),
            "us_gw_without_optics_p10_p50_p90": pct(short)}
cases["us_ban_on_chinese_modules"] = c
res["cases"] = cases

# ---------------- what the module forecasts imply ----------------
imp = {}
for y in YEARS:
    imp[y] = {"chip_gw_that_forecast_supply_would_serve_p50": hround(float(np.median(ceiling[y])), 1),
              "model_chips_p50": hround(float(np.median(chips[y])), 1),
              "forecast_over_need_p50": hround(float(np.median(sup_ai[y] / need[y])), 2)}
res["forecast_implies"] = imp

# ---------------- module, DSP and switch-chip counts (2027) ----------------
# of the 800G-eq on 200G lanes, about a quarter is NIC-side 800G DR4 (one module each) and the rest 1.6T
# (half a module per 800G-eq); the 100G-lane remainder is 800G modules. One DSP per pluggable (LPO aside).
dr4 = tri([0.15, 0.25, 0.35])
mod_per_800 = 1 - lanes_share * (1 - dr4) * 0.5
mods27 = need["2027"] * mod_per_800
switch_side = tri(P["cpo_port_fraction"])  # switch-side share of port-ends (same range as the CPO input)
asics27 = need["2027"] * switch_side / 128.0  # 102.4T switch chip = 128 x 800G ports
res["counts_2027"] = {
    "modules_m_p10_p50_p90": pct(mods27),
    "forecast_800g_plus_modules_m": [100, 144],
    "forecast_over_our_modules_p50": [hround(100 / float(np.median(mods27)), 2), hround(144 / float(np.median(mods27)), 2)],
    "switch_chips_102t_equiv_m_p10_p50_p90": pct(asics27, 2),
    "note": "forecasts: ToAlpha 100-144M 800G+ modules for 2027, Goldman Sachs (Sep 2026) 144M [F, secondary]",
}

json.dump(res, open(out_path, "w"), indent=1)
for y in YEARS:
    b = by_year[y]
    print(y, "chips", b["chips_gw_p10_p50_p90"], "| int", b["intensity_m_800geq_per_gw_p10_p50_p90"],
          "| need", b["need_m_800geq_p10_p50_p90"], "| supply", b["supply_for_our_chips_m_800geq_p10_p50_p90"],
          "| ceiling", b["optics_ceiling_gw_p10_p50_p90"], "| P(opt<chips)", b["p_optics_below_chips"])
print("plan27", res["plan_2027"])
print("lasers27", res["lasers_2027"])
print("dollars", json.dumps(res["dollars"]))
print("cases", json.dumps(res["cases"], indent=0)[:3000])
print("by product", res["intensity_by_product_m_per_gw_p50"])
