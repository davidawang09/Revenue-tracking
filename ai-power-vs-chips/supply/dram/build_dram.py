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

Reads: inputs/dram_inputs.json; supply/hbm/out/hbm_balance.json; supply/money/inputs/money_inputs.json;
supply/money/out/money_balance.json; model/results/gap_results_v4.json.
Run from ai-power-vs-chips/:
  python3 supply/dram/build_dram.py supply/dram/inputs/dram_inputs.json supply/dram/out/dram_balance.json
"""
import json
import os
import sys

import numpy as np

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
    return [round(float(p10), nd), round(float(p50), nd), round(float(p90), nd)]


def med(x):
    return float(np.median(x))


# ---------- 1) wafers ----------
W = P["wafers"]
yld = np.clip(d(W["in_year_yield"]), 0.05, 0.6)
end, eff, makers_out = {y: np.zeros(N) for y in (2025, 2026, 2027, 2028)}, {y: np.zeros(N) for y in YRS}, {}
big3_eff = {y: np.zeros(N) for y in YRS}
for m, s in W["makers"].items():
    e = {2025: d(s["end_2025"])}
    for y in YRS:
        e[y] = e[y - 1] + np.maximum(d(s["add_%d" % y]), 0.0)
    f = {y: e[y - 1] + yld * (e[y] - e[y - 1]) for y in YRS}
    for y in e:
        end[y] = end[y] + e[y]
    for y in YRS:
        eff[y] = eff[y] + f[y]
        if m in ("Samsung", "SK hynix", "Micron"):
            big3_eff[y] = big3_eff[y] + f[y]
    makers_out[m] = {"end_k_wpm_p50": {str(y): round(med(e[y])) for y in e},
                     "effective_k_wpm_p50": {str(y): round(med(f[y])) for y in YRS},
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
    state_p[str(y)] = {"binds": round(float((s_ < T["binds_below"]).mean()), 3),
                       "tight": round(float(((s_ >= T["binds_below"]) & (s_ < T["loose_above"])).mean()), 3),
                       "loose": round(float((s_ >= T["loose_above"]).mean()), 3)}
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
price_out, rent_mult = {}, {}
for prod, key, block in (("standard_dram", "standard_dram_qoq", PR["standard_dram_qoq"]), ("nand", "nand_qoq", PR["nand_qoq"])):
    c0 = d(PR["cost_share_of_price_now"][prod])
    n0 = d(PR["normal_margin"][prod])
    for name, qoq in block.items():
        idx = path(qoq)
        a27, a28 = yr_avg(idx, 2027), yr_avg(idx, 2028)
        r27 = (a27 * (1 - n0) - c0 * (1 - cd) ** 1.0) / ((1 - n0) - c0)
        r28 = (a28 * (1 - n0) - c0 * (1 - cd) ** 2.0) / ((1 - n0) - c0)
        price_out["%s_%s" % (prod, name)] = {
            "index_by_quarter_p50": {k: round(med(idx[k]), 3) for k in QS},
            "avg_2027_vs_3q26": q(a27, 3), "avg_2028_vs_3q26": q(a28, 3),
            "exit_2027_vs_3q26": q(idx["4Q27"], 3), "exit_2028_vs_3q26": q(idx["4Q28"], 3),
            "avg_2028_vs_avg_2027": q(a28 / a27, 3),
            "rent_per_bit_2027_vs_now": q(r27, 2), "rent_per_bit_2028_vs_now": q(r28, 2),
            "operating_margin_2028_p50": round(med(1 - c0 * (1 - cd) ** 2.0 / a28), 3),
        }
        rent_mult["%s_%s" % (prod, name)] = (a27, a28, idx)
# HBM: yearly contracts
c0h, n0h = d(PR["cost_share_of_price_now"]["hbm"]), d(PR["normal_margin"]["hbm"])
asp27, asp28 = d(PR["hbm_asp_growth_2027"]), d(PR["hbm_asp_growth_2028"])
hbm_cost27 = d([1.0, 1.1, 1.25])              # HBM4 costs more per GB than HBM3E (larger die, foundry base die) (E)
hr27 = (asp27 * (1 - n0h) - c0h * hbm_cost27) / ((1 - n0h) - c0h)
hr28 = (asp27 * asp28 * (1 - n0h) - c0h * hbm_cost27 * (1 - cd)) / ((1 - n0h) - c0h)
price_out["hbm"] = {"asp_2027_vs_2026": q(asp27, 2), "asp_2028_vs_2026": q(asp27 * asp28, 2),
                    "rent_per_bit_2027_vs_now": q(hr27, 2), "rent_per_bit_2028_vs_now": q(hr28, 2),
                    "operating_margin_2027_p50": round(med(1 - c0h * hbm_cost27 / asp27), 3)}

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
case = {str(y): {"hyperscalers": round(med(f_ai[y] * f_gen[y]), 3), "others": round(med(f_ai[y]), 3)} for y in (2027, 2028)}
m27 = MONEY["money_gw"]["2027"][1]
hyp_spend_share = {y: sum(MONEY["ai_it_spend_by_buyer_calibrated_p50_b"][str(y)][b] for b in G["buyers"])
                   / sum(MONEY["ai_it_spend_by_buyer_calibrated_p50_b"][str(y)].values()) for y in (2027, 2028)}
first_order = {str(y): round(hyp_spend_share[y] * case[str(y)]["hyperscalers"] + (1 - hyp_spend_share[y]) * case[str(y)]["others"], 3)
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
    "dram": {str(y): {"supply": q(sup[y] * scale, 1), "wanted_p50": round(med(sup[y] / ratio[y]) * scale, 1),
                      "ratio_p50": round(med(ratio[y]), 3), "p_short": round(float((ratio[y] < 1).mean()), 3),
                      "state": state_mode[str(y)]} for y in YRS},
    "nand": {str(y): {"supply": q(n_supi[y], 2), "wanted_p50": round(med(n_supi[y] / n_ratio[y]), 2),
                      "ratio_p50": round(med(n_ratio[y]), 3), "p_short": round(float((n_ratio[y] < 1).mean()), 3),
                      "state": state_of(n_ratio[y])} for y in YRS},
}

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
                   "p_total_growth_2027_at_or_above_trendforce": round(float((tot[2027] / tot[2026] - 1 >= 0.24).mean()), 3)},
    },
    "demand": {
        "standard_demand_growth": {str(y): q(dem[y] / dem[y - 1] - 1, 3) for y in (2027, 2028)},
        "share_2026": sh, "share_2028_p50": {k: round(v, 3) for k, v in seg_share_2028.items()},
        "growth_inputs": {"2027": S["demand_growth_2027"], "2028": S["demand_growth_2028"]},
    },
    "sufficiency": {
        "standard_dram": {str(y): q(ratio[y] - 1, 3) for y in YRS},
        "p_short": {str(y): round(float((ratio[y] < 1).mean()), 3) for y in YRS},
        "state_probability": state_p, "state_mode": state_mode,
        "demand_growth_2028_that_keeps_a_3pct_shortfall": q(need_g28 - 1, 3),
        "if_no_2028_adds": {"sufficiency_2028": q(ratio28_no_adds - 1, 3), "p_short": round(float((ratio28_no_adds < 1).mean()), 3)},
        "nand_2027": {"sufficiency": q(n_ratio27 - 1, 3), "p_surplus": round(float((n_ratio27 > 1).mean()), 3)},
        "outside_views": P["outside_views"]["dram_sufficiency"],
    },
    "prices": price_out,
    "ai_content_per_facility_gw_b": {
        "hbm_gb_per_facility_kw": {str(y): round(med(gbkw_d[y]), 1) for y in YRS},
        "hbm_usd_gb": {str(y): q(hp[y], 1) for y in YRS},
        "server_dram_usd_gb": {str(y): q(sd[y], 1) for y in YRS},
        "essd_usd_gb": {str(y): q(es[y], 2) for y in YRS},
        "hbm": {str(y): q(hbm_gw[y], 2) for y in YRS},
        "host_dram": {str(y): q(host_gw[y], 2) for y in YRS},
        "ssd": {str(y): q(ssd_gw[y], 2) for y in YRS},
        "total": {str(y): q(mem_gw[y], 2) for y in YRS},
        "blended_ai_it_price_per_gw_p50": {str(y): round(blended[y], 1) for y in YRS},
        "memory_share_of_ai_it_bill": {str(y): q(mem_share[y], 3) for y in YRS},
        "memory_in_ai_bill_b": {str(y): q(mem_bill[y], 0) for y in YRS},
        "ai_it_spend_p50_b": {str(y): round(spend[y], 0) for y in YRS},
    },
    "general_servers_five_hyperscalers": {
        "memory_bill_b": {str(y): q(gen_bill[y], 0) for y in YRS},
        "capex_p50_b": {str(y): round(capex5[y], 0) for y in YRS},
        "share_of_capex": {str(y): q(gen_share[y], 3) for y in YRS},
        "change_in_share_vs_2026_pts": {str(y): q((gen_share[y] - gen_share[2026]) * 100, 1) for y in (2027, 2028)},
        "ai_it_share_of_capex_in_money_model": {str(y): round(ai_share5[y], 3) for y in YRS},
        "outside_check": G["outside_check"],
    },
    "for_money_case": {
        "_note": "Factors on capex for the case 'memory_tax' in supply/money/build_money.py. Hyperscalers: the general-server memory bill takes more of capex than in 2026, and host DRAM and SSD in custom-chip clusters cost more than WS4c assumed. Others: the second effect only.",
        "scale": case, "first_order_factor_on_money_gw": first_order,
        "money_2027_gw_p50_base": m27,
        "parts_p50": {str(y): {"ai_content_factor": round(med(f_ai[y]), 3), "general_server_factor": round(med(f_gen[y]), 3)} for y in (2027, 2028)},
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
            "p_plan_above_need": {str(y): round(float((plan_i[y] > need_i[y]).mean()), 3) for y in (2027, 2028)},
            "excess_2027_eb": q(excess_eb27, 2),
            "excess_2027_value_b": q(excess_eb27 * hp[2027], 0),
            "chips_global_gw_used": {str(y): q(chips[y], 1) for y in (2027, 2028)},
        },
    },
    "for_ledger": for_ledger,
    "lta": P["lta"],
    "context": {"chips_global_gw_p50": {str(y): base[y]["chip_global"][1] for y in YRS},
                "gap_us_gw_p50": {str(y): base[y]["gap"][1] for y in YRS}},
}
os.makedirs(os.path.dirname(out_path), exist_ok=True)
json.dump(out, open(out_path, "w"), indent=1)

print("wafers eff k wpm:", {y: round(med(eff[y])) for y in YRS}, "| HBM:", {y: round(med(hbm_w[y])) for y in YRS},
      "| HBM share of big3:", {y: round(med(hbm_w[y] / big3_eff[y]), 3) for y in YRS})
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
