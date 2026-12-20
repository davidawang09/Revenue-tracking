#!/usr/bin/env python3
"""
WS24 (2026-12-13): the memory balance for 2026-2028, and what it does to the rent and to the money ceiling.

Question: memory is the largest rent pool of the AI build. Does the shortage last through 2027 and 2028?

Method
  1. Standard DRAM supply. Wafer capacity by maker (year-end levels and yearly adds), less the wafers that HBM
     takes (WS3 for 2026-2027; a 2028 growth range), times bits per wafer.
  2. Standard DRAM demand by use (server, mobile, PC, other): 2026 shares x growth by year.
  3. Sufficiency = supply / wanted demand - 1, chained from the 2026 shortfall. State by year: binds (short),
     tight (sold out), loose (buyers have a choice).
  4. Contract-price paths by quarter (3Q26 = 1) from TrendForce's guides: base, bear, and the makers' view.
     Rent per bit = price x (1 - normal margin) - unit cost.
  5. Memory inside one facility GW of AI (HBM, host DRAM, SSD) and its share of the AI IT bill.
  6. The memory bill for general-purpose servers at the five US hyperscalers, as a share of their capex, and
     the factors for a 'memory tax' case of the money model (supply/money/build_money.py).
  7. Bits sold by product, for the rent model.
  8. WS25 (2026-12-18): 2029-2030, fab by fab (inputs/dram_2030_inputs.json). Wafer adds by maker, slipped when
     the price fell the year before; HBM bits set by the gap model's chip count (not the makers' plan), so the
     front-end wafers that HBM does not use go to standard DRAM; demand by use at the year-before price; the
     price clears the market, with the makers holding back output as it falls and a long-term-agreement floor.
     Its own random stream, so the 2026-2028 results do not move. Base, makers' and bear cases on the same draws.

Reads: inputs/dram_inputs.json; inputs/dram_2030_inputs.json (WS25); supply/hbm/out/hbm_balance.json; supply/money/inputs/money_inputs.json;
supply/money/out/money_balance.json; model/results/gap_results_v4.json.
Run from ai-power-vs-chips/:
  python3 supply/dram/build_dram.py supply/dram/inputs/dram_inputs.json supply/dram/out/dram_balance.json
"""
import json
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
HBM = json.load(open(os.path.join(ROOT, "supply", "hbm", "out", "hbm_balance.json")))
MIN = json.load(open(os.path.join(ROOT, "supply", "money", "inputs", "money_inputs.json")))
MONEY = json.load(open(os.path.join(ROOT, "supply", "money", "out", "money_balance.json")))
GAP = json.load(open(os.path.join(ROOT, "model", "results", "gap_results_v4.json")))

N = int(P["draws"])
rng = np.random.default_rng(int(P["seed"]))
Z90 = 1.2816
YRS = [2026, 2027, 2028]


def tp(z, lo, med, hi):
    """Two-piece normal (linear) from (p10, p50, p90)."""
    return med + np.where(z < 0, z * (med - lo) / Z90, z * (hi - med) / Z90)


def d(trip):
    return tp(rng.standard_normal(N), *trip)


def q(x, nd=1):
    p10, p50, p90 = np.percentile(x, [10, 50, 90])
    return [hround(float(p10), nd), hround(float(p50), nd), hround(float(p90), nd)]


def med(x):
    return float(np.median(x))


# ---------- 1) wafers ----------
W = P["wafers"]
yld = np.clip(d(W["in_year_yield"]), 0.05, 0.6)
end, eff, makers_out = {y: np.zeros(N) for y in (2025, 2026, 2027, 2028)}, {y: np.zeros(N) for y in YRS}, {}
big3_eff = {y: np.zeros(N) for y in YRS}
ebm = {}                                         # year-end wafers by maker, kept for WS25
for m, s in W["makers"].items():
    e = {2025: d(s["end_2025"])}
    for y in YRS:
        e[y] = e[y - 1] + np.maximum(d(s["add_%d" % y]), 0.0)
    f = {y: e[y - 1] + yld * (e[y] - e[y - 1]) for y in YRS}
    ebm[m] = e
    for y in e:
        end[y] = end[y] + e[y]
    for y in YRS:
        eff[y] = eff[y] + f[y]
        if m in ("Samsung", "SK hynix", "Micron"):
            big3_eff[y] = big3_eff[y] + f[y]
    makers_out[m] = {"end_k_wpm_p50": {str(y): hround(med(e[y])) for y in e},
                     "effective_k_wpm_p50": {str(y): hround(med(f[y])) for y in YRS},
                     "label": s["label"], "basis": s["basis"]}

H = P["hbm"]
bm = HBM["supply_2027"]["by_maker"]
hw26 = sum(v["wafers_k_2026_p50"] for v in bm.values())
hw27 = sum(v["wafers_k_2027_p50"] for v in bm.values())
zr = d(H["wafer_range"])
g_hw28 = d(H["wafer_growth_2028"])
hbm_w = {2026: hw26 * zr, 2027: hw27 * zr}
hbm_w[2028] = hbm_w[2027] * g_hw28
std_w = {y: eff[y] - hbm_w[y] for y in YRS}

S = P["standard_dram"]
bpw = {2027: d(S["bits_per_wafer_growth"]), 2028: d(S["bits_per_wafer_growth"])}
sup = {2026: np.ones(N)}
for y in (2027, 2028):
    sup[y] = sup[y - 1] * (std_w[y] / std_w[y - 1]) * bpw[y]
h0 = H["share_of_dram_bits_2026"]
hb = {2026: np.full(N, h0 / (1 - h0))}
hb[2027] = hb[2026] * d(H["bit_growth_2027"])
hb[2028] = hb[2027] * g_hw28 * d(H["bits_per_wafer_growth_2028"])
tot = {y: sup[y] + hb[y] for y in YRS}

# how much of the 2028 wafer growth is already installed by the end of 2027
carry = (end[2027] - eff[2027]) / (eff[2028] - eff[2027])

# ---------- 2) demand by use ----------
sh = S["demand_share_2026"]
g27 = {k: d(v) for k, v in S["demand_growth_2027"].items()}
g28 = {k: d(v) for k, v in S["demand_growth_2028"].items()}
dem = {2026: np.ones(N)}
dem[2027] = sum(sh[k] * g27[k] for k in sh)
inv = d(S["inventory_rebuild_2028"])
dem[2028] = sum(sh[k] * g27[k] * g28[k] for k in sh) * (1 + inv)
seg_share_2028 = {k: med(sh[k] * g27[k] * g28[k] / sum(sh[j] * g27[j] * g28[j] for j in sh)) for k in sh}

# ---------- 3) sufficiency and state ----------
u26 = np.clip(d(S["undersupply_2026"]), 0.0, 0.2)
ratio = {2026: 1 - u26}
for y in (2027, 2028):
    ratio[y] = ratio[y - 1] * (sup[y] / sup[y - 1]) / (dem[y] / dem[y - 1])
T = S["state_thresholds"]
state_p = {}
for y in YRS:
    s_ = ratio[y] - 1
    state_p[str(y)] = {"binds": hround(float((s_ < T["binds_below"]).mean()), 3),
                       "tight": hround(float(((s_ >= T["binds_below"]) & (s_ < T["loose_above"])).mean()), 3),
                       "loose": hround(float((s_ >= T["loose_above"]).mean()), 3)}
state_mode = {y: max(state_p[y], key=state_p[y].get) for y in state_p}
# what would keep 2028 short: demand growth needed for a 3% shortfall, and the makers' lever (2028 adds delayed)
need_g28 = ratio[2027] * (sup[2028] / sup[2027]) / (1 + T["binds_below"])
sup28_no_adds = sup[2027] * ((end[2027] - hbm_w[2028]) / std_w[2027]) * bpw[2028]   # no 2028 adds at all
ratio28_no_adds = ratio[2027] * (sup28_no_adds / sup[2027]) / (dem[2028] / dem[2027])

# NAND side line
Nn = P["nand"]
nu = np.clip(d(Nn["undersupply_2026"]), 0, 0.2)
n_s27 = d(Nn["bit_supply_growth_2027"])      # same draw order as before (supply, then demand)
n_d27 = d(Nn["bit_demand_growth_2027"])
n_ratio27 = (1 - nu) * n_s27 / n_d27

# ---------- 4) price paths and rent per bit ----------
PR = P["prices"]
QS = ["4Q26", "1Q27", "2Q27", "3Q27", "4Q27", "1Q28", "2Q28", "3Q28", "4Q28"]


def path(qoq):
    z = rng.standard_normal(N)                # one draw per path: a path that runs high stays high
    idx, lvl = {}, np.ones(N)
    for k in QS:
        lvl = lvl * (1 + tp(z, *qoq[k]))
        idx[k] = lvl
    return idx


def yr_avg(idx, y):
    return sum(idx["%dQ%d" % (i, y - 2000)] for i in (1, 2, 3, 4)) / 4.0


cd = d(PR["cost_decline_per_year"])
price_out, rent_mult, cn = {}, {}, {}             # cn: cost share and normal margin by product, kept for WS25
price_out_6dp = {}                                # WP108: the same price block at six decimals, for display only
for prod, key, block in (("standard_dram", "standard_dram_qoq", PR["standard_dram_qoq"]), ("nand", "nand_qoq", PR["nand_qoq"])):
    c0 = d(PR["cost_share_of_price_now"][prod])
    n0 = d(PR["normal_margin"][prod])
    cn[prod] = (c0, n0)
    for name, qoq in block.items():
        idx = path(qoq)
        a27, a28 = yr_avg(idx, 2027), yr_avg(idx, 2028)
        r27 = (a27 * (1 - n0) - c0 * (1 - cd) ** 1.0) / ((1 - n0) - c0)
        r28 = (a28 * (1 - n0) - c0 * (1 - cd) ** 2.0) / ((1 - n0) - c0)
        def _pblock(n3, n2):
            return {
                "index_by_quarter_p50": {k: hround(med(idx[k]), n3) for k in QS},
                "avg_2027_vs_3q26": q(a27, n3), "avg_2028_vs_3q26": q(a28, n3),
                "exit_2027_vs_3q26": q(idx["4Q27"], n3), "exit_2028_vs_3q26": q(idx["4Q28"], n3),
                "avg_2028_vs_avg_2027": q(a28 / a27, n3),
                "rent_per_bit_2027_vs_now": q(r27, n2), "rent_per_bit_2028_vs_now": q(r28, n2),
                "operating_margin_2028_p50": hround(med(1 - c0 * (1 - cd) ** 2.0 / a28), n3),
            }
        price_out["%s_%s" % (prod, name)] = _pblock(3, 2)
        # WP108: the scripts that compute with these keep the block above; the doc generators show the
        # six-decimal twin, so each shown number is rounded once from the run (four decimals still
        # rounded twice where a run sat within 0.00005 of an edge, e.g. 1.124954 -> 1.1250 -> 1.13)
        price_out_6dp["%s_%s" % (prod, name)] = _pblock(6, 6)
        rent_mult["%s_%s" % (prod, name)] = (a27, a28, idx)
# HBM: yearly contracts
c0h, n0h = d(PR["cost_share_of_price_now"]["hbm"]), d(PR["normal_margin"]["hbm"])
asp27, asp28 = d(PR["hbm_asp_growth_2027"]), d(PR["hbm_asp_growth_2028"])
hbm_cost27 = d([1.0, 1.1, 1.25])              # HBM4 costs more per GB than HBM3E (larger die, foundry base die) (E)
hr27 = (asp27 * (1 - n0h) - c0h * hbm_cost27) / ((1 - n0h) - c0h)
hr28 = (asp27 * asp28 * (1 - n0h) - c0h * hbm_cost27 * (1 - cd)) / ((1 - n0h) - c0h)
price_out["hbm"] = {"asp_2027_vs_2026": q(asp27, 2), "asp_2028_vs_2026": q(asp27 * asp28, 2),
                    "rent_per_bit_2027_vs_now": q(hr27, 2), "rent_per_bit_2028_vs_now": q(hr28, 2),
                    "operating_margin_2027_p50": hround(med(1 - c0h * hbm_cost27 / asp27), 3)}

# ---------- 5) memory inside one facility GW of AI ----------
A = P["ai_content"]
gbkw = {2026: HBM["bridge_2026"]["inside_counted_accelerators_eb_p10_p50_p90"][1]
        / sum(MONEY["calibration_2026"]["ws2_2026_count_by_vendor_facility_gw"].values()) * 1000.0,
        2027: HBM["need_2027"]["accelerator_content_eb_p10_p50_p90"][1]
        / HBM["responses_2027_facility_gw"]["plan_ws2_p10_p50_p90"][1] * 1000.0}
gbkw_d = {2026: np.full(N, gbkw[2026]), 2027: np.full(N, gbkw[2027])}
gbkw_d[2028] = gbkw_d[2027] * d(A["hbm_gb_per_kw_factor_2028"])
hp = {2026: d(A["hbm_usd_gb_2026"])}
hp[2027] = hp[2026] * asp27
hp[2028] = hp[2027] * asp28
hbm_gw = {y: gbkw_d[y] * hp[y] / 1000.0 for y in YRS}                      # $B per facility GW

base_idx = rent_mult["standard_dram_base"][2]
a27b, a28b = rent_mult["standard_dram_base"][0], rent_mult["standard_dram_base"][1]
p_mid = d(A["server_dram_usd_gb_mid_2025"])
p_4q25 = p_mid * A["server_dram_rise_2h25"]
p_4q26 = p_4q25 * A["server_dram_rise_2026"]
sd = {2026: p_4q25 * d(A["server_dram_avg_2026_over_4q25"])}
sd[2027] = p_4q26 * a27b / base_idx["4Q26"]
sd[2028] = p_4q26 * a28b / base_idx["4Q26"]
hf = d(A["host_price_factor"])
zh = rng.standard_normal(N)
host_pb = {y: tp(zh, *A["host_dram_pb_per_gw"][str(y)]) for y in YRS}
host_gw = {y: host_pb[y] * sd[y] * hf / 1000.0 for y in YRS}

e_mid = d(A["essd_usd_gb_mid_2025"])
es = {2026: e_mid * A["essd_rise_2h25"] * d(A["essd_avg_2026_over_4q25"])}
es[2027] = es[2026] * d(A["essd_avg_2027_over_2026"])
es[2028] = es[2027] * d(A["essd_avg_2028_over_2027"])
ssd_eb = d(A["ssd_eb_per_gw"])
ssd_gw = {y: ssd_eb * es[y] for y in YRS}
mem_gw = {y: hbm_gw[y] + host_gw[y] + ssd_gw[y] for y in YRS}

gw_plat = {y: {k: MONEY["money_gw_by_platform"][str(y)][k][1] for k in ("nvidia", "custom", "amd")} for y in YRS}
price = {y: {k: MONEY["price_per_facility_gw_b"]["%s_%d" % (k, y)][1] for k in ("nvidia", "custom", "amd")} for y in YRS}
spend = {y: sum(gw_plat[y][k] * price[y][k] for k in gw_plat[y]) for y in YRS}
gw_all = {y: sum(gw_plat[y].values()) for y in YRS}
blended = {y: spend[y] / gw_all[y] for y in YRS}
mem_share = {y: mem_gw[y] / blended[y] for y in YRS}
mem_bill = {y: mem_gw[y] * gw_all[y] for y in YRS}

# ---------- 6) general-purpose server memory at the five hyperscalers; factors for the money case ----------
G = P["general_servers"]
bits26 = d(G["dram_bit_supply_2026_eb"]) * G["rdimm_share_of_dram_bits_2026"] * d(G["hyperscaler_share_of_rdimm_bits"])
disc = d(G["price_discount_to_contract"])
gb27, gb28 = d(G["bit_growth_2027"]), d(G["bit_growth_2028"])
dram_bill = {2026: bits26 * sd[2026] * disc}
dram_bill[2027] = bits26 * gb27 * sd[2027] * disc
dram_bill[2028] = bits26 * gb27 * gb28 * sd[2028] * disc
eb0, eg = d(G["essd_bill_2026_b"]), d(G["essd_bit_growth"])
essd_bill = {2026: eb0, 2027: eb0 * eg * es[2027] / es[2026], 2028: eb0 * eg ** 2 * es[2028] / es[2026]}
gen_bill = {y: dram_bill[y] + essd_bill[y] for y in YRS}
capex5 = {y: sum(MIN["buyers"][b]["capex_b"][str(y)][1] for b in G["buyers"]) for y in YRS}
ai_share5 = {y: sum(MIN["buyers"][b]["capex_b"][str(y)][1] * MIN["buyers"][b]["ai_it_share"][str(y)][1] for b in G["buyers"]) / capex5[y] for y in YRS}
gen_share = {y: gen_bill[y] / capex5[y] for y in YRS}
ca_share = {y: (gw_plat[y]["custom"] + gw_plat[y]["amd"]) / gw_all[y] for y in YRS}
assumed = MIN["price_per_facility_gw"]["custom"]["host_dram_delta_2027"][1]
f_ai, f_gen = {}, {}
for y in (2027, 2028):
    delta = (host_gw[y] - host_gw[2026]) + (ssd_gw[y] - ssd_gw[2026])
    f_ai[y] = 1 - ca_share[y] * (delta - assumed) / price[y]["custom"]
    f_gen[y] = 1 - (gen_share[y] - gen_share[2026]) / ai_share5[y]
case_raw = {str(y): {"hyperscalers": med(f_ai[y] * f_gen[y]), "others": med(f_ai[y])} for y in (2027, 2028)}
case = {y: {k: hround(v, 3) for k, v in c.items()} for y, c in case_raw.items()}       # WP109: the first order below uses case_raw
m27 = MONEY["money_gw"]["2027"][1]
hyp_spend_share = {y: sum(MONEY["ai_it_spend_by_buyer_calibrated_p50_b"][str(y)][b] for b in G["buyers"])
                   / sum(MONEY["ai_it_spend_by_buyer_calibrated_p50_b"][str(y)].values()) for y in (2027, 2028)}
first_order = {str(y): hround(hyp_spend_share[y] * case_raw[str(y)]["hyperscalers"] + (1 - hyp_spend_share[y]) * case_raw[str(y)]["others"], 3)
               for y in (2027, 2028)}

# ---------- 7) bits sold, for the rent model ----------
# Every new draw sits here, after all the draws above, so the results above do not move.
base = {r["year"]: r for r in GAP["base"]}
SR = P["shipments_for_rent"]
zc = rng.standard_normal(N)                       # one draw for the chip count: a high-chip world stays high
chips = {y: tp(zc, *base[y]["chip_global"]) for y in YRS}
spc = d(SR["hbm_ship_per_content"])
ship26 = HBM["anchors_2026"]["supply_2026_eb_p10_p50_p90"][1]                     # EB shipped in 2026
content = {y: gbkw_d[y] * chips[y] / 1000.0 for y in (2027, 2028)}                  # EB inside the gap model's chip count
need_i = {y: content[y] * spc / ship26 for y in (2027, 2028)}                       # bits the chip count needs; 2026 shipments = 1
plan_i = {y: hb[y] / hb[2026] for y in (2027, 2028)}                                # bits the makers plan to ship
take = {y: np.clip(d(SR["hbm_share_of_excess_taken"][str(y)]), 0.0, 1.0) for y in (2027, 2028)}
hbm_ship = {y: np.minimum(plan_i[y], need_i[y] + take[y] * np.maximum(plan_i[y] - need_i[y], 0.0)) for y in (2027, 2028)}
excess_eb27 = np.maximum(plan_i[2027] - need_i[2027], 0.0) * ship26
upl = np.clip(d(SR["uplift_in_surplus"]), 0.0, 0.2)
want = {y: dem[y] / (1 - u26) for y in (2027, 2028)}                                # wanted bits; 2026 supply = 1
std_ship = {y: np.minimum(sup[y], want[y] * (1 + upl)) for y in (2027, 2028)}
n_s28, n_d28 = d(SR["nand_bit_supply_growth_2028"]), d(SR["nand_bit_demand_growth_2028"])
upl_n = np.clip(d(SR["uplift_in_surplus"]), 0.0, 0.2)
n_sup = {2027: n_s27, 2028: n_s27 * n_s28}
n_want = {2027: n_d27 / (1 - nu), 2028: n_d27 * n_d28 / (1 - nu)}
nand_ship = {y: np.minimum(n_sup[y], n_want[y] * (1 + upl_n)) for y in (2027, 2028)}
RR = SR["q3_2026_run_rate_vs_2026_average"]
ship_out = {"standard_dram": std_ship, "hbm": hbm_ship, "nand": nand_ship}

# rows for the bottleneck ledger (catalog/build_catalog.py)
scale = G["dram_bit_supply_2026_eb"][1] * (1 - h0)            # standard DRAM bits made in 2026, EB (P50; a fixed scale)
n_ratio = {2026: 1 - nu, 2027: n_ratio27, 2028: n_sup[2028] / n_want[2028]}
n_supi = {2026: np.ones(N), 2027: n_sup[2027], 2028: n_sup[2028]}


def state_of(r_):
    s_ = r_ - 1
    pr = {"binds": float((s_ < T["binds_below"]).mean()),
          "tight": float(((s_ >= T["binds_below"]) & (s_ < T["loose_above"])).mean()),
          "loose": float((s_ >= T["loose_above"]).mean())}
    return max(pr, key=pr.get)


for_ledger = {
    "_note": "Supply against wanted bits. Standard DRAM in EB (2026 scale fixed at the P50, so the range shows growth only); NAND as an index (2026 supply = 1). State by the thresholds in inputs (binds below -3%, loose above +2%). A short memory market raises price; it does not cap the chip count, because AI servers are served first.",
    "dram": {str(y): {"supply": q(sup[y] * scale, 1), "wanted_p50": hround(med(sup[y] / ratio[y]) * scale, 1),
                      "ratio_p50": hround(med(ratio[y]), 3), "p_short": hround(float((ratio[y] < 1).mean()), 3),
                      "state": state_mode[str(y)]} for y in YRS},
    "nand": {str(y): {"supply": q(n_supi[y], 2), "wanted_p50": hround(med(n_supi[y] / n_ratio[y]), 2),
                      "ratio_p50": hround(med(n_ratio[y]), 3), "p_short": hround(float((n_ratio[y] < 1).mean()), 3),
                      "state": state_of(n_ratio[y])} for y in YRS},
}

# ---------- 8) WS25 (2026-12-18): 2029-2030, fab by fab ----------
# Reads inputs/dram_2030_inputs.json. Its own random stream (seed, 2029), so every result above stays as it
# was. All WS25 draws are made first, in a fixed order; the base and the two cases then run on the same draws.
# Each year's demand curve goes through the year before (last price, last bits wanted x growth); the price is
# the one at which buyers take the bits on offer. The makers cut wafer starts as the price falls (discipline)
# and, as a hard floor, below a set operating margin.
X = json.load(open(os.path.join(HERE, "inputs", "dram_2030_inputs.json")))
r25 = np.random.default_rng([int(X["seed"]), 2029])
Y25 = (2029, 2030)
XW, XH, XS, XN, XC = X["wafers"], X["hbm"], X["standard_dram"], X["nand"], X["cases"]
MK = list(XW["makers"])


def d25(trip):
    return tp(r25.standard_normal(N), *trip)


add25 = {m: {y: np.maximum(d25(XW["makers"][m]["add_%d" % y]), 0.0) for y in Y25} for m in MK}
DRAWS = {
    "defer": np.clip(d25(XW["deferral"]), 0.0, 0.9),
    "gb29": d25(XH["gb_per_kw_vs_2027"]),
    "gb30": d25(XH["gb_per_kw_growth_2030"]),
    "spc": d25(XH["ship_per_content_change"]),
    "plan_g": d25(XH["plan_growth"]),
    "take29": np.clip(d25(XH["share_of_excess_taken"]["2029"]), 0.0, 1.0),
    "take30": np.clip(d25(XH["share_of_excess_taken"]["2030"]), 0.0, 1.0),
    "relh": np.clip(d25(XH["stock_release_share"]), 0.0, 1.0),
    "bpwh29": d25(XH["bits_per_wafer_growth"]),
    "bpwh30": d25(XH["bits_per_wafer_growth"]),
    "talks": d25(XH["talks_factor"]),
    "beta": d25(XH["pass_through"]),
    "gen": d25(XH["generation_premium"]),
    "bpws": d25(XS["bits_per_wafer_growth"]),
}
for k_, v_ in XS["demand_growth"].items():
    for y in Y25:
        DRAWS["g_%s_%d" % (k_, y)] = d25(v_[str(y)])
DRAWS.update({
    "bstock": d25(XS["buyer_stock_change_2029"]),
    "rels": np.clip(d25(XS["stock_release_2029"]), 0.0, 1.0),
    "eps": np.clip(d25(XS["elasticity"]), 0.2, 1.5),
    "kap": np.clip(d25(XS["discipline"]), 0.0, 0.8),
    "mcut": d25(XS["cut_margin"]),
    "flta": np.clip(d25(XS["lta_floor_share"]), 0.0, 1.0),
    "gmf": d25(XS["lta_floor_gross_margin"]),
    "dep": np.maximum(d25(XS["depreciation_drag"]), 0.0),
    "mk_g": d25(XC["makers"]["demand_growth"]),
    "n_sg": d25(XN["bit_supply_growth"]),
    "n_dg": d25(XN["bit_demand_growth"]),
    "n_rel": np.clip(d25(XN["stock_release_2029"]), 0.0, 1.0),
    "n_eps": np.clip(d25(XN["elasticity"]), 0.2, 2.0),
    "n_kap": np.clip(d25(XN["discipline"]), 0.0, 0.8),
    "n_mcut": d25(XN["cut_margin"]),
})
chips25 = {y: tp(zc, *base[y]["chip_global"]) for y in Y25}          # the WS24 chip draw: a high-chip world stays high
c0s, n0s = cn["standard_dram"]
c0n, n0n = cn["nand"]
FIX, COGS = XS["underuse_fixed_share"], XS["cogs_share_of_unit_cost"]
SEGS = ("ai_host_content", "general_server", "mobile", "pc", "other")


def clear(W, p_prev, sup_, rel_, eps_, kap_, p_ref, p_floor):
    """Price at which buyers take the bits on offer. Demand: W x (p_prev / p)^eps, W = bits wanted at last
    year's price. Offer: utilization x sup_ + rel_, utilization = 1 - kap x (fall of p below p_ref). Hard floor:
    p_floor (the makers cut wafer starts as far as needed). Returns price, bits sold, utilization."""
    lo, hi = 1e-3 * p_ref, 10.0 * p_ref
    for _ in range(70):
        m = np.sqrt(lo * hi)
        u = 1.0 - kap_ * np.clip(1.0 - m / p_ref, 0.0, 1.0)
        ex = W * (p_prev / m) ** eps_ - (u * sup_ + rel_)
        lo, hi = np.where(ex > 0, m, lo), np.where(ex > 0, hi, m)
    p = np.maximum(np.sqrt(lo * hi), p_floor)
    sold = np.minimum(W * (p_prev / p) ** eps_, sup_ + rel_)
    util = np.clip((sold - rel_) / sup_, 0.05, 1.0)
    return p, sold, util


def ws25(case="base", fix=None):
    """One pass for 2029-2030. case: base, makers or bear (inputs: cases). fix: {draw name: value} holds one
    driver at a set value in every run (sensitivities)."""
    cs = XC.get(case, {}) if case != "base" else {}
    D_ = dict(DRAWS)
    for k_, key in (("take29", "share_of_excess_taken"), ("take30", "share_of_excess_taken"), ("relh", "hbm_stock_release_share"),
                    ("defer", "deferral"), ("kap", "discipline"), ("bstock", "buyer_stock_change_2029"), ("talks", "talks_factor"),
                    ("rels", "std_stock_release")):
        if key in cs:
            D_[k_] = np.full(N, float(cs[key]))
    ch = dict(chips25)
    for k_, v_ in (fix or {}).items():
        if k_ == "chips_quantile":
            zq = {0.1: -Z90, 0.9: Z90}[v_]
            ch = {y: np.full(N, tp(np.array([zq]), *base[y]["chip_global"])[0]) for y in Y25}
        else:
            D_[k_] = np.full(N, float(v_))
    anc = cs.get("anchor", "base")
    pr = {2027: rent_mult["standard_dram_" + anc][0], 2028: rent_mult["standard_dram_" + anc][1]}
    kf = {2028: (1 - cd) ** 2.0}
    kf[2029] = (1 - cd) ** 3.0 * (1 + D_["dep"])
    kf[2030] = (1 - cd) ** 4.0 * (1 + 1.5 * D_["dep"])

    # HBM: bits sold = need - buyers' stock used + the share of the plan above need that buyers still take
    gb = {2029: gbkw_d[2027] * D_["gb29"]}
    gb[2030] = gb[2029] * D_["gb30"]
    plan, need, sold_h, hw, bpwh = {2028: plan_i[2028]}, {}, {}, {}, {2028: hb[2028] / hbm_w[2028]}
    stock = np.maximum(hbm_ship[2027] - need_i[2027], 0.0) + np.maximum(hbm_ship[2028] - need_i[2028], 0.0)
    stock0 = stock.copy()
    for y in Y25:
        plan[y] = plan[y - 1] * D_["plan_g"]
        need[y] = ch[y] * gb[y] / 1000.0 * spc * D_["spc"] / ship26
        exc = np.maximum(plan[y] - need[y], 0.0)
        tk = D_["take%d" % (y - 2000)]
        use = np.minimum(D_["relh"] * stock, XH["max_share_of_need_from_stock"] * need[y])
        sold_h[y] = np.clip(need[y] - use + tk * exc, 0.0, plan[y])
        stock = stock - use + tk * exc
        bpwh[y] = bpwh[y - 1] * D_["bpwh%d" % (y - 2000)]
        hw[y] = sold_h[y] * hb[2026] / bpwh[y]

    # demand by use at last year's price (want units: 2026 supply = 1)
    seg = {k: sh[k] * g27[k] * g28[k] / (1 - u26) for k in sh}
    ai28 = np.minimum(host_pb[2028] * chips[2028] / 1000.0 / scale, 0.6 * seg["server"])
    s28 = {"ai_host_content": ai28, "general_server": seg["server"] - ai28, "mobile": seg["mobile"], "pc": seg["pc"], "other": seg["other"]}
    s29 = {k: s28[k] * D_["g_%s_2029" % k] for k in SEGS}
    s29["ai_host_content"] = ai28 * (ch[2029] / chips[2028]) * D_["g_ai_host_content_2029"]

    # wafers by maker, year by year (2030 deferral reads the 2029 price)
    e_m = {m: ebm[m][2028] for m in MK}
    endy, effy, stdw, sup_, W, p, sold, util, rel, offer, inten = {2028: end[2028]}, {2028: eff[2028]}, {2028: std_w[2028]}, {2028: sup[2028]}, {}, dict(pr), {}, {}, {}, {}, {}
    adds_m, end_m = {m: {} for m in MK}, {m: {} for m in MK}
    stock_s = np.maximum(sup[2028] - std_ship[2028], 0.0) if case != "makers" else np.zeros(N)
    for y in Y25:
        fall = np.clip(1.0 - p[y - 1] / p[y - 2], 0.0, None)
        inten[y] = np.clip(fall / XW["deferral_full_at_price_fall"], 0.0, 1.0)
        tot_end, tot_eff = np.zeros(N), np.zeros(N)
        for m in MK:
            a = add25[m][y] * (1.0 - XW["deferral_weight"][m] * D_["defer"] * inten[y])
            tot_eff = tot_eff + e_m[m] + yld * a
            e_m[m] = e_m[m] + a
            tot_end = tot_end + e_m[m]
            adds_m[m][y], end_m[m][y] = a, e_m[m]
        endy[y], effy[y] = tot_end, tot_eff
        stdw[y] = np.maximum(effy[y] - hw[y], 0.3 * effy[y])
        sup_[y] = sup_[y - 1] * (stdw[y] / stdw[y - 1]) * D_["bpws"]
        if case == "makers":
            W[y] = (sup[2028] if y == 2029 else sold[2029]) * D_["mk_g"]
        elif y == 2029:
            W[y] = sum(s29[k] for k in SEGS) * (1 + upl) * (1 + D_["bstock"])
        else:
            sc = (pr[2028] / p[2029]) ** D_["eps"]                       # 2029 bits at the 2029 price, by use
            s30 = {k: s29[k] * sc * D_["g_%s_2030" % k] for k in SEGS}
            s30["ai_host_content"] = s29["ai_host_content"] * sc * (ch[2030] / ch[2029]) * D_["g_ai_host_content_2030"]
            W[y] = sum(s30[k] for k in SEGS) * (1 + upl)
        rel[y] = D_["rels"] * stock_s if y == 2029 else (1 - D_["rels"]) * stock_s
        offer[y] = sup_[y] + rel[y]
        pcut = c0s * kf[y] / (1 - D_["mcut"])
        p[y], sold[y], util[y] = clear(W[y], p[y - 1], sup_[y], rel[y], D_["eps"], D_["kap"], pr[2028], pcut)

    out_ = {"p": p, "sold": sold, "util": util, "W": W, "offer": offer, "sup": sup_, "rel": rel, "stdw": stdw, "endy": endy,
            "effy": effy, "hw": hw, "need": need, "plan": plan, "sold_h": sold_h, "stock_h0": stock0, "gb": gb, "kf": kf,
            "adds_m": adds_m, "end_m": end_m, "inten": inten, "chips": ch}
    # prices with the long-term-agreement floor, margins and rent per bit (vs now)
    pav, om, rpb, rpb_h, asp_h, cost_h, om_h = {}, {}, {}, {}, {2028: asp27 * asp28}, {2028: c0h * hbm_cost27 * (1 - cd)}, {}
    for y in Y25:
        floor = COGS * c0s * kf[y] / (1 - D_["gmf"])
        pav[y] = (1 - D_["flta"]) * p[y] + D_["flta"] * np.maximum(p[y], floor)
        cost = c0s * kf[y] * (1 + FIX * (1 / util[y] - 1))
        om[y] = 1 - cost / pav[y]
        rpb[y] = (pav[y] * (1 - n0s) - cost) / ((1 - n0s) - c0s)
        tk = np.where(plan[y] > need[y], D_["talks"], 1.0)
        asp_h[y] = asp_h[y - 1] * (p[y] / p[y - 1]) ** D_["beta"] * D_["gen"] * tk
        cost_h[y] = cost_h[y - 1] * D_["gen"] * kf[y] / kf[y - 1]       # one more year of cost decline and the depreciation drag
        om_h[y] = 1 - cost_h[y] / asp_h[y]
        rpb_h[y] = (asp_h[y] * (1 - n0h) - cost_h[y]) / ((1 - n0h) - c0h)
    out_.update({"pav": pav, "om": om, "rpb": rpb, "asp_h": asp_h, "cost_h": cost_h, "om_h": om_h, "rpb_h": rpb_h})

    if case == "base":                                                   # NAND: base only (the cases keep the rule)
        an28 = rent_mult["nand_base"][1]
        stock_n = np.maximum(n_sup[2028] - nand_ship[2028], 0.0)
        pn, soldn, utiln, Wn, supn, reln, rpbn, omn = {2028: an28}, {}, {}, {}, {2028: n_sup[2028]}, {}, {}, {}
        for y in Y25:
            supn[y] = supn[y - 1] * D_["n_sg"]
            reln[y] = D_["n_rel"] * stock_n if y == 2029 else (1 - D_["n_rel"]) * stock_n
            Wn[y] = (n_want[2028] * (1 + upl_n) if y == 2029 else Wn[2029] * (an28 / pn[2029]) ** D_["n_eps"]) * D_["n_dg"]
            pcut = c0n * kf[y] / (1 - D_["n_mcut"])
            pn[y], soldn[y], utiln[y] = clear(Wn[y], pn[y - 1], supn[y], reln[y], D_["n_eps"], D_["n_kap"], an28, pcut)
            cost = c0n * kf[y] * (1 + FIX * (1 / utiln[y] - 1))
            omn[y] = 1 - cost / pn[y]
            rpbn[y] = (pn[y] * (1 - n0n) - cost) / ((1 - n0n) - c0n)
        out_.update({"pn": pn, "soldn": soldn, "utiln": utiln, "Wn": Wn, "supn": supn, "reln": reln, "rpbn": rpbn, "omn": omn})
    return out_


R25 = {c: ws25(c) for c in ("base", "makers", "bear")}


# ---------- 8b) WS25 summaries ----------
B25 = R25["base"]
RR25 = SR["q3_2026_run_rate_vs_2026_average"]


def yy(dct, nd=3, ys=Y25):
    return {str(y): q(dct[y], nd) for y in ys}


hbm_rev = {c: {y: R25[c]["sold_h"][y] * ship26 * hp[2026] * R25[c]["asp_h"][y] for y in Y25} for c in R25}   # $B
hbm_rev28 = hbm_ship[2028] * ship26 * hp[2028]
sd25 = {y: p_4q26 * B25["p"][y] / base_idx["4Q26"] for y in Y25}          # server DRAM $ per GB (WS24's basis)
peak = np.maximum.reduce([base_idx[k] for k in ("1Q27", "2Q27", "3Q27", "4Q27")])
made28 = sup[2028] + hbm_ship[2028] * hb[2026]                             # 2028 bits made (standard at full use; HBM sold)
made = {y: B25["util"][y] * B25["sup"][y] + B25["sold_h"][y] * hb[2026] for y in Y25}
cap_bits = {y: B25["sup"][y] + B25["sold_h"][y] * hb[2026] for y in Y25}
hw28_sold = hbm_ship[2028] * hb[2026] / (hb[2028] / hbm_w[2028])           # 2028 HBM wafers if set by bits sold
ratio28_alt = ratio[2028] * (eff[2028] - hw28_sold) / std_w[2028]


def rent_idx(c, y, prod):
    o = R25[c]
    if prod == "standard_dram":
        return o["sold"][y] / RR25["standard_dram"] * o["rpb"][y]
    if prod == "hbm":
        return o["sold_h"][y] / RR25["hbm"] * o["rpb_h"][y]
    return o["soldn"][y] / RR25["nand"] * o["rpbn"][y]


def state25(r_):
    return state_of(r_)


SENS = [("chips: gap model P10 / P90", {"chips_quantile": 0.1}, {"chips_quantile": 0.9}),
        ("HBM GB per kW: P10 / P90", {"gb29": XH["gb_per_kw_vs_2027"][0], "gb30": XH["gb_per_kw_growth_2030"][0]},
         {"gb29": XH["gb_per_kw_vs_2027"][2], "gb30": XH["gb_per_kw_growth_2030"][2]}),
        ("HBM above need taken by buyers: P10 / P90", {"take29": XH["share_of_excess_taken"]["2029"][0], "take30": XH["share_of_excess_taken"]["2030"][0]},
         {"take29": XH["share_of_excess_taken"]["2029"][2], "take30": XH["share_of_excess_taken"]["2030"][2]}),
        ("fab adds deferred: P10 / P90", {"defer": XW["deferral"][0]}, {"defer": XW["deferral"][2]}),
        ("makers hold back output: P10 / P90", {"kap": XS["discipline"][0]}, {"kap": XS["discipline"][2]}),
        ("price elasticity of demand: P10 / P90", {"eps": XS["elasticity"][0]}, {"eps": XS["elasticity"][2]}),
        ("standard bits per wafer growth: P10 / P90", {"bpws": XS["bits_per_wafer_growth"][0]}, {"bpws": XS["bits_per_wafer_growth"][2]}),
        ("general server demand growth: P10 / P90", {"g_general_server_2029": XS["demand_growth"]["general_server"]["2029"][0], "g_general_server_2030": XS["demand_growth"]["general_server"]["2030"][0]},
         {"g_general_server_2029": XS["demand_growth"]["general_server"]["2029"][2], "g_general_server_2030": XS["demand_growth"]["general_server"]["2030"][2]})]
sens_out = []
for lab, lo_, hi_ in SENS:
    row = {"driver": lab}
    for tag, fx in (("low", lo_), ("high", hi_)):
        o = ws25("base", fx)
        row[tag] = {"price_2029": hround(med(o["p"][2029]), 3), "price_2030": hround(med(o["p"][2030]), 3),
                    "dram_rent_vs_now_2030": hround(med(o["sold"][2030] / RR25["standard_dram"] * o["rpb"][2030]), 2),
                    "hbm_wafers_2029_k": hround(med(o["hw"][2029]))}
    sens_out.append(row)

# WP100 (2026-12-19): the chip-count response of each case, for the guide-to-book reading
# (supply/power_street/guide_book.py). Each case runs again with the chip count held at the gap model's P10 and then its
# P90 (every other draw as in the case). For each series that the memory check reads for 2029-2030 (standard DRAM:
# average price with the long-term-agreement floor and bits sold; HBM: bits sold and price), the median at each chip
# count and the arc elasticity: ln(median at P90 / median at P10) / ln(chips at P90 / chips at P10). Extra passes on the
# same draws: no result above moves.
CHIP_SERIES = (("dram_price", "pav"), ("dram_bits_sold", "sold"), ("hbm_bits_sold", "sold_h"), ("hbm_price", "asp_h"))
CHIP_RESP = {"_note": "WP100 (2026-12-19). For each case, 2029-2030: the median of each series with the chip count held at "
                      "the gap model's P10 and P90, and the arc elasticity to the chip count (4 decimals, from the raw "
                      "medians). dram_price is the yearly average with the long-term-agreement floor (against 3Q26); "
                      "hbm_price against 2026; bits sold as indexes. Read by supply/power_street/guide_book.py. E.",
             "chips_global_gw": {}, "cases": {}}
for c_ in ("base", "makers", "bear"):
    lo_r, hi_r = ws25(c_, {"chips_quantile": 0.1}), ws25(c_, {"chips_quantile": 0.9})
    CHIP_RESP["cases"][c_] = {}
    for y in Y25:
        c_lo, c_hi = med(lo_r["chips"][y]), med(hi_r["chips"][y])
        CHIP_RESP["chips_global_gw"][str(y)] = [hround(c_lo, 4), hround(c_hi, 4)]
        CHIP_RESP["cases"][c_][str(y)] = {
            nm_: {"at_p10": hround(med(lo_r[k_][y]), 4), "at_p90": hround(med(hi_r[k_][y]), 4),
                  "elasticity": hround(float(np.log(med(hi_r[k_][y]) / med(lo_r[k_][y])) / np.log(c_hi / c_lo)), 4)}
            for nm_, k_ in CHIP_SERIES}

ws25_out = {
    "_about": "WS25 (2026-12-18): the memory balance for 2029-2030, fab by fab, after WS24's 2026-2028. Triples are [P10, P50, P90]. Prices are against the 3Q26 contract price (= 1) for standard DRAM and NAND and against the 2026 average for HBM. Bits are against 2026 (standard DRAM and NAND: 2026 supply = 1; HBM: 2026 shipments = 1). 'Wanted' bits are at the year-before price. Inputs: inputs/dram_2030_inputs.json.",
    "basis": {"draws": N, "seed": int(X["seed"]), "stream": "numpy default_rng([seed, 2029]); WS24 draws are reused for 2026-2028 and the chip count"},
    "wafers": {
        "by_maker": {m: {"end_2028_k_wpm_p50": hround(med(ebm[m][2028])),
                         "adds_after_deferral_k_wpm": {str(y): q(B25["adds_m"][m][y], 0) for y in Y25},
                         "end_k_wpm": {str(y): q(B25["end_m"][m][y], 0) for y in Y25},
                         "label": XW["makers"][m]["label"], "fabs": XW["makers"][m]["fabs"], "check": XW["makers"][m]["check"]} for m in MK},
        "total_year_end_k_wpm": yy(B25["endy"], 0), "total_effective_k_wpm": yy(B25["effy"], 0),
        "effective_growth": {str(y): q(B25["effy"][y] / B25["effy"][y - 1] - 1, 3) for y in Y25},
        "deferral_intensity": yy(B25["inten"], 2),
        "hbm_k_wpm": yy(B25["hw"], 0), "hbm_share_of_wafers": {str(y): q(B25["hw"][y] / B25["effy"][y], 3) for y in Y25},
        "standard_k_wpm": yy(B25["stdw"], 0),
        "standard_growth": {str(y): q(B25["stdw"][y] / B25["stdw"][y - 1] - 1, 3) for y in Y25},
        "standard_change_2029_bridge_k_wpm_p50": {
            "2028_adds_that_produce_from_2029": hround(med(end[2028] - eff[2028])),
            "2029_adds_in_year": hround(med(B25["effy"][2029] - end[2028])),
            "hbm_wafers_freed": hround(med(hbm_w[2028] - B25["hw"][2029])),
            "total": hround(med(B25["stdw"][2029] - std_w[2028]))},
    },
    "hbm": {
        "gb_per_facility_kw": yy(B25["gb"], 1),
        "chips_global_gw": yy(B25["chips"], 1),
        "needed_bits_index": yy(B25["need"], 2), "planned_bits_index": yy(B25["plan"], 2),
        "planned_over_needed": {str(y): q(B25["plan"][y] / B25["need"][y] - 1, 3) for y in Y25},
        "buyer_stock_end_2028_index": q(B25["stock_h0"], 2),
        "bits_sold_index": {c: yy(R25[c]["sold_h"], 2) for c in R25},
        "bits_sold_eb": yy({y: B25["sold_h"][y] * ship26 for y in Y25}, 2),
        "bits_sold_growth": {str(y): q(B25["sold_h"][y] / (B25["sold_h"][y - 1] if y > 2029 else hbm_ship[2028]) - 1, 3) for y in Y25},
        "asp_vs_2026": {c: yy(R25[c]["asp_h"], 2) for c in R25},
        "usd_per_gb": yy({y: hp[2026] * B25["asp_h"][y] for y in Y25}, 1),
        "revenue_b": {c: yy(hbm_rev[c], 0) for c in hbm_rev}, "revenue_2028_b_ws24": q(hbm_rev28, 0),
        "operating_margin": {c: yy(R25[c]["om_h"], 3) for c in R25},
        "rent_per_bit_vs_2026": {c: yy(R25[c]["rpb_h"], 2) for c in R25},
    },
    "standard_dram": {
        "supply_full_use_index": yy(B25["sup"], 3),
        "supply_full_use_growth": {str(y): q(B25["sup"][y] / B25["sup"][y - 1] - 1, 3) for y in Y25},
        "on_offer_over_wanted_at_last_price": {str(y): q(B25["offer"][y] / B25["W"][y] - 1, 3) for y in Y25},
        "wanted_growth_at_last_price": {"2029": q(B25["W"][2029] / (std_ship[2028]) - 1, 3), "2030": q(B25["W"][2030] / B25["sold"][2029] - 1, 3)},
        # WP108: six-decimal twins for the rent tab, which shows these growths at whole percents (a 3-decimal store on an
        # edge, such as 0.025 for 0.0245, would read one point high)
        "supply_full_use_growth_6dp": {str(y): q(B25["sup"][y] / B25["sup"][y - 1] - 1, 6) for y in Y25},
        "wanted_growth_at_last_price_6dp": {"2029": q(B25["W"][2029] / (std_ship[2028]) - 1, 6),
                                            "2030": q(B25["W"][2030] / B25["sold"][2029] - 1, 6)},
        "price_vs_3q26": {c: yy(R25[c]["p"], 3) for c in R25},
        "price_change_vs_year_before": {c: {str(y): q(R25[c]["p"][y] / R25[c]["p"][y - 1] - 1, 3) for y in Y25} for c in R25},
        "average_price_with_lta_floor": {c: yy(R25[c]["pav"], 3) for c in R25},
        "utilization": {c: yy(R25[c]["util"], 3) for c in R25},
        "bits_sold_index": {c: yy(R25[c]["sold"], 3) for c in R25},
        "bits_sold_eb": yy({y: B25["sold"][y] * scale for y in Y25}, 1),
        "operating_margin": {c: yy(R25[c]["om"], 3) for c in R25},
        "rent_per_bit_vs_now": {c: yy(R25[c]["rpb"], 2) for c in R25},
        "server_dram_usd_per_gb": yy(sd25, 1), "server_dram_2026_usd_per_gb": q(sd[2026], 1),
        "server_dram_2030_over_2026": q(sd25[2030] / sd[2026], 2),
        "peak_quarter_2027_to_2030_average": q(B25["p"][2030] / peak - 1, 3),
        "p_price_2029_below_half_of_2028": hround(float((B25["p"][2029] < 0.5 * a28b).mean()), 3),
    },
    "nand": {
        "supply_index": yy(B25["supn"], 3), "price_vs_3q26": yy(B25["pn"], 3),
        "price_change_vs_year_before": {str(y): q(B25["pn"][y] / B25["pn"][y - 1] - 1, 3) for y in Y25},
        "utilization": yy(B25["utiln"], 3), "bits_sold_index": yy(B25["soldn"], 3),
        "operating_margin": yy(B25["omn"], 3), "rent_per_bit_vs_now": yy(B25["rpbn"], 2),
        "on_offer_over_wanted_at_last_price": {str(y): q((B25["supn"][y] + B25["reln"][y]) / B25["Wn"][y] - 1, 3) for y in Y25},
    },
    "rent_vs_now_joint": {
        "_note": "Bits sold against the 3Q26 run rate x rent per bit, drawn together in each run (so price and volume offset). The rent model draws them apart; this is the check on its spread.",
        **{prod: {c: yy({y: rent_idx(c, y, prod) for y in Y25}, 2) for c in (R25 if prod != "nand" else ["base"])} for prod in ("standard_dram", "hbm", "nand")}},
    "checks": {
        "omdia_dram_price_2029_vs_2028": X["outside_views"]["omdia_dec_2026"]["dram_price"]["2029"],
        "ours_dram_price_2029_vs_2028": q(B25["p"][2029] / a28b - 1, 3),
        "omdia_dram_output_growth_2029": X["outside_views"]["omdia_dec_2026"]["dram_output_growth"]["2029"],
        "ours_dram_bits_made_growth_2029_after_cuts": q(made[2029] / made28 - 1, 3),
        "ours_dram_bits_capacity_growth_2029": q(cap_bits[2029] / made28 - 1, 3),
        "delloro_server_dram_2030_over_2026": 0.5,
        "ours_server_dram_2030_over_2026": q(sd25[2030] / sd[2026], 2),
        "citrini_2030_general_dram_eb": {"demand": 120, "supply": 91},
        "ours_2030_standard_dram_eb": {"sold": q(B25["sold"][2030] * scale, 1), "full_use_supply": q(B25["sup"][2030] * scale, 1)},
        "sk_hynix_hbm_growth_a_year": 0.30,
        "ours_hbm_bits_sold_growth": {str(y): q(B25["sold_h"][y] / (B25["sold_h"][y - 1] if y > 2029 else hbm_ship[2028]) - 1, 3) for y in Y25},
        "yole_hbm_revenue_2030_b": 98, "ours_hbm_revenue_2030_b": q(hbm_rev["base"][2030], 0),
        "if_2028_hbm_wafers_had_followed_bits_sold": {
            "_note": "WS24 kept 2028 HBM wafers at the makers' plan. If the makers had moved the HBM wafers that buyers did not take to standard DRAM in 2028, the 2028 balance would be:",
            "hbm_k_wpm_2028": q(hw28_sold, 0), "standard_dram_sufficiency_2028": q(ratio28_alt - 1, 3),
            "ws24_sufficiency_2028": q(ratio[2028] - 1, 3)},
    },
    "sensitivity_p50": sens_out,
    "chip_response_by_case": CHIP_RESP,
    "cases": X["cases"],
    "outside_views": X["outside_views"], "history": X["history"],
}

for_rent_25 = {
    "_note": "WS25 values for the rent model's memory links, 2029-2030 (copied by hand into supply/rent/inputs/rent_inputs.json). Rent per bit: standard DRAM and NAND against 3Q26, HBM against 2026. Volume: bits sold against the 3Q26 run rate. NAND is given for the base only; in the cases it stays on the rule.",
    "rent_per_bit_vs_now": {"standard_dram": {c: yy(R25[c]["rpb"], 2) for c in R25},
                            "hbm": {c: yy(R25[c]["rpb_h"], 2) for c in R25},
                            "nand": {"base": yy(B25["rpbn"], 2)}},
    "volume_vs_3q26_run_rate": {"standard_dram": {c: yy({y: R25[c]["sold"][y] / RR25["standard_dram"] for y in Y25}, 2) for c in R25},
                                "hbm": {c: yy({y: R25[c]["sold_h"][y] / RR25["hbm"] for y in Y25}, 2) for c in R25},
                                "nand": {"base": yy({y: B25["soldn"][y] / RR25["nand"] for y in Y25}, 2)}},
    "state": {"standard_dram": {str(y): state_of(B25["offer"][y] / B25["W"][y]) for y in Y25},
              "nand": {str(y): state_of((B25["supn"][y] + B25["reln"][y]) / B25["Wn"][y]) for y in Y25},
              "hbm": {str(y): state_of(B25["plan"][y] / B25["need"][y]) for y in Y25}},
}

for y in Y25:                                    # bottleneck ledger rows for 2029-2030 (base case)
    rr_ = B25["offer"][y] / B25["W"][y]
    for_ledger["dram"][str(y)] = {"supply": q(B25["offer"][y] * scale, 1), "wanted_p50": hround(med(B25["W"][y]) * scale, 1),
                                  "ratio_p50": hround(med(rr_), 3), "p_short": hround(float((rr_ < 1).mean()), 3), "state": state_of(rr_)}
    rn_ = (B25["supn"][y] + B25["reln"][y]) / B25["Wn"][y]
    for_ledger["nand"][str(y)] = {"supply": q(B25["supn"][y] + B25["reln"][y], 2), "wanted_p50": hround(med(B25["Wn"][y]), 2),
                                  "ratio_p50": hround(med(rn_), 3), "p_short": hround(float((rn_ < 1).mean()), 3), "state": state_of(rn_)}
for_ledger["_note_2029_2030"] = "2029-2030 rows (WS25, base case): bits on offer (full use of the wafers, with the 2028 stock) against bits wanted at the year-before price. The price then falls until buyers take what the makers offer after they hold some back; see ws25_2029_2030."

# ---------- output ----------
out = {
    "_about": "WS24 memory balance 2026-2028 (see build_dram.py). Triples are [P10, P50, P90]. Sufficiency = supply / wanted demand - 1; negative = short.",
    "basis": {"draws": N, "seed": int(P["seed"]), "hbm_wafers_from": "supply/hbm/out/hbm_balance.json",
              "money_from": "supply/money/out/money_balance.json"},
    "wafers": {
        "total_year_end_k_wpm": {str(y): q(end[y], 0) for y in end},
        "total_effective_k_wpm": {str(y): q(eff[y], 0) for y in YRS},
        "effective_growth": {str(y): q(eff[y] / eff[y - 1] - 1, 3) for y in (2027, 2028)},
        "hbm_k_wpm": {str(y): q(hbm_w[y], 0) for y in YRS},
        "hbm_share_of_all_wafers": {str(y): q(hbm_w[y] / eff[y], 3) for y in YRS},
        "hbm_share_of_big3_wafers": {str(y): q(hbm_w[y] / big3_eff[y], 3) for y in YRS},
        "standard_k_wpm": {str(y): q(std_w[y], 0) for y in YRS},
        "standard_growth": {str(y): q(std_w[y] / std_w[y - 1] - 1, 3) for y in (2027, 2028)},
        "share_of_2028_growth_installed_by_end_2027": q(carry, 2),
        "by_maker": makers_out,
    },
    "bits": {
        "standard_supply_growth": {str(y): q(sup[y] / sup[y - 1] - 1, 3) for y in (2027, 2028)},
        "hbm_bit_growth": {str(y): q(hb[y] / hb[y - 1] - 1, 3) for y in (2027, 2028)},
        "total_supply_growth": {str(y): q(tot[y] / tot[y - 1] - 1, 3) for y in (2027, 2028)},
        "hbm_share_of_bits": {str(y): q(hb[y] / tot[y], 3) for y in YRS},
        "standard_supply_index_2026_1": {str(y): q(sup[y], 3) for y in YRS},
        "hbm_bits_index_2026_1": {str(y): q(hb[y] / hb[2026], 3) for y in YRS},
        "checks": {"trendforce_total_bit_growth_2027": P["outside_views"]["bit_supply_growth_2027"]["TrendForce total DRAM"],
                   "apacer_non_hbm_bit_growth": P["outside_views"]["bit_supply_growth_2027"]["Apacer CEO, non-HBM"],
                   "p_total_growth_2027_at_or_above_trendforce": hround(float((tot[2027] / tot[2026] - 1 >= 0.24).mean()), 3)},
    },
    "demand": {
        "standard_demand_growth": {str(y): q(dem[y] / dem[y - 1] - 1, 3) for y in (2027, 2028)},
        "share_2026": sh, "share_2028_p50": {k: hround(v, 3) for k, v in seg_share_2028.items()},
        "growth_inputs": {"2027": S["demand_growth_2027"], "2028": S["demand_growth_2028"]},
    },
    "sufficiency": {
        "standard_dram": {str(y): q(ratio[y] - 1, 3) for y in YRS},
        "p_short": {str(y): hround(float((ratio[y] < 1).mean()), 3) for y in YRS},
        "state_probability": state_p, "state_mode": state_mode,
        "demand_growth_2028_that_keeps_a_3pct_shortfall": q(need_g28 - 1, 3),
        "if_no_2028_adds": {"sufficiency_2028": q(ratio28_no_adds - 1, 3), "p_short": hround(float((ratio28_no_adds < 1).mean()), 3)},
        "nand_2027": {"sufficiency": q(n_ratio27 - 1, 3), "p_surplus": hround(float((n_ratio27 > 1).mean()), 3)},
        "outside_views": P["outside_views"]["dram_sufficiency"],
    },
    "prices": price_out,
    "prices_6dp": price_out_6dp,
    "ai_content_per_facility_gw_b": {
        "hbm_gb_per_facility_kw": {str(y): hround(med(gbkw_d[y]), 1) for y in YRS},
        "hbm_usd_gb": {str(y): q(hp[y], 1) for y in YRS},
        "server_dram_usd_gb": {str(y): q(sd[y], 1) for y in YRS},
        "essd_usd_gb": {str(y): q(es[y], 2) for y in YRS},
        "hbm": {str(y): q(hbm_gw[y], 2) for y in YRS},
        "host_dram": {str(y): q(host_gw[y], 2) for y in YRS},
        "ssd": {str(y): q(ssd_gw[y], 2) for y in YRS},
        "total": {str(y): q(mem_gw[y], 2) for y in YRS},
        "blended_ai_it_price_per_gw_p50": {str(y): hround(blended[y], 1) for y in YRS},
        "memory_share_of_ai_it_bill": {str(y): q(mem_share[y], 3) for y in YRS},
        "memory_in_ai_bill_b": {str(y): q(mem_bill[y], 0) for y in YRS},
        "ai_it_spend_p50_b": {str(y): hround(spend[y], 0) for y in YRS},
    },
    "general_servers_five_hyperscalers": {
        "memory_bill_b": {str(y): q(gen_bill[y], 0) for y in YRS},
        "capex_p50_b": {str(y): hround(capex5[y], 0) for y in YRS},
        "share_of_capex": {str(y): q(gen_share[y], 3) for y in YRS},
        "change_in_share_vs_2026_pts": {str(y): q((gen_share[y] - gen_share[2026]) * 100, 1) for y in (2027, 2028)},
        "ai_it_share_of_capex_in_money_model": {str(y): hround(ai_share5[y], 3) for y in YRS},
        "outside_check": G["outside_check"],
    },
    "for_money_case": {
        "_note": "Factors on capex for the case 'memory_tax' in supply/money/build_money.py. Hyperscalers: the general-server memory bill takes more of capex than in 2026, and host DRAM and SSD in custom-chip clusters cost more than WS4c assumed. Others: the second effect only.",
        "scale": case, "first_order_factor_on_money_gw": first_order,
        "money_2027_gw_p50_base": m27,
        "parts_p50": {str(y): {"ai_content_factor": hround(med(f_ai[y]), 3), "general_server_factor": hround(med(f_gen[y]), 3)} for y in (2027, 2028)},
        "custom_host_dram_delta_assumed_in_ws4c_b": assumed,
        "host_and_ssd_delta_vs_2026_b": {str(y): q((host_gw[y] - host_gw[2026]) + (ssd_gw[y] - ssd_gw[2026]), 2) for y in (2027, 2028)},
    },
    "for_rent_model": {
        "_note": "Copied by hand into supply/rent/inputs/rent_inputs.json (memory links).",
        "standard_dram_state": state_mode,
        "standard_dram_volume_index": {str(y): q(sup[y], 2) for y in (2027, 2028)},
        "hbm_volume_index": {str(y): q(hb[y] / hb[2026], 2) for y in (2027, 2028)},
        "hbm_rent_per_bit_2027_vs_now": q(hr27, 2),
        "nand_rent_per_bit_2027_vs_now": price_out["nand_base"]["rent_per_bit_2027_vs_now"],
        "standard_dram_rent_per_bit_2027_vs_now_base": price_out["standard_dram_base"]["rent_per_bit_2027_vs_now"],
        "standard_dram_rent_per_bit_2028_vs_now": {k: price_out["standard_dram_" + k]["rent_per_bit_2028_vs_now"] for k in ("base", "bear", "makers")},
        "memory_share_of_ai_it_bill": {str(y): q(mem_share[y], 3) for y in YRS},
        "bits_sold_index_2026_average_1": {k: {str(y): q(v[y], 2) for y in (2027, 2028)} for k, v in ship_out.items()},
        "volume_vs_3q26_run_rate": {k: {str(y): q(v[y] / RR[k], 2) for y in (2027, 2028)} for k, v in ship_out.items()},
        "q3_2026_run_rate_vs_2026_average": RR,
        "rent_per_bit_vs_now": {
            "standard_dram": {n_: {"2027": price_out["standard_dram_" + n_]["rent_per_bit_2027_vs_now"],
                                   "2028": price_out["standard_dram_" + n_]["rent_per_bit_2028_vs_now"]} for n_ in ("base", "bear", "makers")},
            "nand": {n_: {"2027": price_out["nand_" + n_]["rent_per_bit_2027_vs_now"],
                          "2028": price_out["nand_" + n_]["rent_per_bit_2028_vs_now"]} for n_ in PR["nand_qoq"]},
            "hbm": {"base": {"2027": price_out["hbm"]["rent_per_bit_2027_vs_now"], "2028": price_out["hbm"]["rent_per_bit_2028_vs_now"]}},
        },
        "price_index_year_average_vs_3q26_p50": {
            "standard_dram": {"2027": price_out["standard_dram_base"]["avg_2027_vs_3q26"][1], "2028": price_out["standard_dram_base"]["avg_2028_vs_3q26"][1]},
            "nand": {"2027": price_out["nand_base"]["avg_2027_vs_3q26"][1], "2028": price_out["nand_base"]["avg_2028_vs_3q26"][1]},
            "hbm": {"2027": price_out["hbm"]["asp_2027_vs_2026"][1], "2028": price_out["hbm"]["asp_2028_vs_2026"][1]},
        },
        "outside_revenue_2027": P["outside_views"]["revenue"],
        "hbm_contract_against_need": {
            "_note": "The makers' HBM bits against the bits that the gap model's chip count needs (2026 shipments = 1).",
            "planned_bits_index": {str(y): q(plan_i[y], 2) for y in (2027, 2028)},
            "needed_bits_index": {str(y): q(need_i[y], 2) for y in (2027, 2028)},
            "planned_over_needed": {str(y): q(plan_i[y] / need_i[y] - 1, 3) for y in (2027, 2028)},
            "p_plan_above_need": {str(y): hround(float((plan_i[y] > need_i[y]).mean()), 3) for y in (2027, 2028)},
            "excess_2027_eb": q(excess_eb27, 2),
            "excess_2027_value_b": q(excess_eb27 * hp[2027], 0),
            "chips_global_gw_used": {str(y): q(chips[y], 1) for y in (2027, 2028)},
        },
        "ws25": for_rent_25,
    },
    "for_ledger": for_ledger,
    "ws25_2029_2030": ws25_out,
    "lta": P["lta"],
    "context": {"chips_global_gw_p50": {str(y): base[y]["chip_global"][1] for y in YRS},
                "gap_us_gw_p50": {str(y): base[y]["gap"][1] for y in YRS}},
}
os.makedirs(os.path.dirname(out_path), exist_ok=True)
json.dump(out, open(out_path, "w"), indent=1)

print("wafers eff k wpm:", {y: hround(med(eff[y])) for y in YRS}, "| HBM:", {y: hround(med(hbm_w[y])) for y in YRS},
      "| HBM share of big3:", {y: hround(med(hbm_w[y] / big3_eff[y]), 3) for y in YRS})
print("standard wafers growth:", out["wafers"]["standard_growth"], "| carry:", out["wafers"]["share_of_2028_growth_installed_by_end_2027"])
print("standard bit supply growth:", out["bits"]["standard_supply_growth"], "| total:", out["bits"]["total_supply_growth"])
print("standard demand growth:", out["demand"]["standard_demand_growth"])
print("sufficiency:", out["sufficiency"]["standard_dram"], "| states:", state_p)
print("2028 demand growth that keeps a 3% shortfall:", out["sufficiency"]["demand_growth_2028_that_keeps_a_3pct_shortfall"],
      "| no 2028 adds:", out["sufficiency"]["if_no_2028_adds"])
print("NAND 2027:", out["sufficiency"]["nand_2027"])
for k, v in price_out.items():
    print("price", k, {kk: vv for kk, vv in v.items() if kk != "index_by_quarter_p50"})
print("memory per facility GW ($B):", out["ai_content_per_facility_gw_b"]["total"], "| share of AI IT bill:",
      out["ai_content_per_facility_gw_b"]["memory_share_of_ai_it_bill"], "| $B:", out["ai_content_per_facility_gw_b"]["memory_in_ai_bill_b"])
print("  hbm", out["ai_content_per_facility_gw_b"]["hbm"], "host", out["ai_content_per_facility_gw_b"]["host_dram"], "ssd", out["ai_content_per_facility_gw_b"]["ssd"])
print("general servers, five hyperscalers ($B):", out["general_servers_five_hyperscalers"]["memory_bill_b"],
      "| share of capex:", out["general_servers_five_hyperscalers"]["share_of_capex"])
print("money case:", out["for_money_case"]["scale"], "| first order:", first_order, "| parts:", out["for_money_case"]["parts_p50"])
o25 = out["ws25_2029_2030"]
print("WS25 wafers end k wpm:", o25["wafers"]["total_year_end_k_wpm"], "| HBM:", o25["wafers"]["hbm_k_wpm"], "| standard growth:", o25["wafers"]["standard_growth"])
print("WS25 2029 standard wafer bridge:", o25["wafers"]["standard_change_2029_bridge_k_wpm_p50"])
print("WS25 HBM need/plan/sold:", o25["hbm"]["needed_bits_index"], o25["hbm"]["planned_bits_index"], o25["hbm"]["bits_sold_index"]["base"], "| revenue $B:", o25["hbm"]["revenue_b"]["base"])
for c_ in ("base", "makers", "bear"):
    print("WS25", c_, "DRAM price:", o25["standard_dram"]["price_vs_3q26"][c_], "| rent/bit:", o25["standard_dram"]["rent_per_bit_vs_now"][c_],
          "| HBM rent/bit:", o25["hbm"]["rent_per_bit_vs_2026"][c_])
print("WS25 NAND price:", o25["nand"]["price_vs_3q26"], "| rent/bit:", o25["nand"]["rent_per_bit_vs_now"])
print("WS25 checks:", {k: v for k, v in o25["checks"].items() if k.startswith("ours_dram") or k.startswith("omdia")})
print("WS25 2028 check:", o25["checks"]["if_2028_hbm_wafers_had_followed_bits_sold"]["standard_dram_sufficiency_2028"])
