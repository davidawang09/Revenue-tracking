#!/usr/bin/env python3
"""WP31 (2026-12-18): the chip chain, wafers to tokens, 2025-2030.

One table per step, by year, on the model's basis (facility GW = chip TDP x 1.9; non-China vendors unless marked):
  1. wafers for logic, packaging and memory          5. how the outlooks reconcile with what buyers fund
  2. growth of those wafers by supplier              6. the GW those chips need
  3. chips and GB of HBM the wafers give             7. where and when US power is ready for them
  4. AI revenue by vendor                            8. the tokens the fleet can make
Steps 1-7 read the workstream outputs (no new draws). Step 8 draws only the token inputs and the fleet
(chip GW by year from the gap model's P10/P50/P90). 2025 and 2026 are for reference.

Run from ai-power-vs-chips/:  python3 -I chain/build_chain.py
Writes chain/out/chain.json and chain/out/chain_table.md. Changes no other output.
"""
import json
import math
import os
from decimal import ROUND_HALF_UP, Decimal

import numpy as np
import os as _os, sys as _sys  # noqa: E401  WP109: one rounding rule for every script
_sys.path.insert(0, _os.path.join(_os.path.dirname(_os.path.abspath(__file__)), "..", "lib"))
from hround import hround, hq  # noqa: E402  (lib/hround.py: round half-up on a tie, as the doc does)

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
YEARS = [2025, 2026, 2027, 2028, 2029, 2030]
SEED = 2026121831
N = 40000
BASIS = 1.9


def J(rel):
    with open(os.path.join(ROOT, rel), encoding="utf-8") as fh:
        return json.load(fh)


def r(x, nd=1):
    """Round half up (the doc's rule), from the shortest decimal form of the float."""
    if x is None:
        return None
    q = Decimal(1).scaleb(-nd)
    return float(hq(Decimal(repr(float(x))), q))


class KeepRaw(float):
    """WP109: a stored number that keeps its unrounded value: json writes the stored value, and a later step of
    this script reads the unrounded one with unr(), so each number is rounded once, from raw parts."""
    __slots__ = ("unr",)


def kr(x, nd):
    k = KeepRaw(r(x, nd)); k.unr = float(x); return k


def unr(x):
    return getattr(x, "unr", x)


def pc(x):
    """A share as a whole percent, rounded half up once (WP57). A share on a
    rounding edge (x.5%) shows one decimal, so it does not read one point high
    (WP105)."""
    d = Decimal(repr(float(x))) * 100
    nd = 1 if abs(d) % 1 == Decimal("0.5") else 0
    return "%s%%" % hq(d, Decimal(1).scaleb(-nd))


def trip(a, nd=2):
    """P10, P50, P90 of a sample, rounded."""
    q = np.percentile(a, [10, 50, 90])
    return [r(v, nd) for v in q]


def tri(rng, rg, n):
    lo, mo, hi = rg
    if hi <= lo:
        return np.full(n, float(mo))
    return rng.triangular(lo, mo, hi, n)


def tri_q(u, rg):
    """Triangular quantile at u (for draws that share a factor)."""
    lo, mo, hi = (float(v) for v in rg)
    if hi <= lo:
        return np.full_like(u, mo)
    c = (mo - lo) / (hi - lo)
    return np.where(u < c, lo + np.sqrt(u * (hi - lo) * (mo - lo)), hi - np.sqrt((1 - u) * (hi - lo) * (hi - mo)))


def ncdf(z):
    return 0.5 * (1.0 + np.vectorize(math.erf)(z / math.sqrt(2.0)))


def split_normal(z, p10, p50, p90):
    """Value at standard-normal score z for a split normal through P10, P50, P90."""
    k = 1.2815515655446004
    lo = (p50 - p10) / k
    hi = (p90 - p50) / k
    return np.where(z < 0, p50 + z * lo, p50 + z * hi)


IN = J("chain/inputs/chain_inputs.json")
LB = J("supply/logic_wafers/out/logic_balance.json")
LI = J("supply/logic_wafers/inputs/logic_inputs.json")
PL = J("supply/accelerators/inputs/plans_2027.json")
P27 = J("supply/accelerators/out/plan_2027.json")
EP = J("supply/accelerators/out/epoch_rollup.json")
HB = J("supply/hbm/out/hbm_balance.json")
DR = J("supply/dram/out/dram_balance.json")
FP = J("supply/facility_power/out/facility_power_balance.json")
MB = J("supply/money/out/money_balance.json")
MI = J("supply/money/inputs/money_inputs.json")
GR = J("model/results/gap_results_v4.json")
CI = J("model/results/chip_inputs_v4.json")
GB = J("supply/grid/out/grid_balance.json")
US = J("supply/us_share/out/us_share_balance.json")
OR = J("demand/out/openrouter_bridge.json")

BASE = {row["year"]: row for row in GR["base"]}            # gap model v4.11, triples are [P10, P50, P90]
CHIP_GLOBAL = {y: BASE[y]["chip_global"] for y in range(2026, 2031)}
CHINA = ("Huawei", "Cambricon")

# ------------------------------------------------------------------------------------------------------------------
# Products: vendor, platform, class, packages per logic wafer, node, HBM per package, TDP
# ------------------------------------------------------------------------------------------------------------------
FPP = FP["products"]
KEY_VENDOR = {"b300": "Nvidia", "b200": "Nvidia", "r200": "Nvidia", "vr300": "Nvidia", "h100": "Nvidia",
              "tpu7": "Google", "tpu6e": "Google", "tpu8i": "Google", "tpu8t": "Google",
              "trn2": "Amazon", "trn3": "Amazon", "trn4": "Amazon",
              "mi355": "AMD", "mi350": "AMD", "mi300": "AMD", "mi450": "AMD",
              "mtia": "Other ASICs", "maia": "Other ASICs", "openai_xpu": "Other ASICs", "other_2026": "Other ASICs"}
PLATFORM = {"Nvidia": "nvidia", "AMD": "amd", "Google": "custom", "Amazon": "custom", "Other ASICs": "custom"}

PPW_WS4B = LI["packages_per_logic_wafer"]
PPW_MAP = {"b200": "B200/B300", "b300": "B200/B300", "Nvidia B200": "B200/B300", "Nvidia B300": "B200/B300",
           "r200": "R200", "Nvidia R200": "R200", "vr300": "VR300 (Rubin Ultra)", "tpu7": "TPU v7", "Google TPU v7": "TPU v7",
           "tpu8t": "TPU 8t", "tpu8i": "TPU 8i", "Google TPU v8i": "TPU 8i", "trn3": "Trainium3", "Amazon Trainium3": "Trainium3",
           "trn4": "Trainium4", "mi355": "MI355X", "AMD MI355X": "MI355X", "mtia": "MTIA 400/500", "maia": "Maia 200/300",
           "openai_xpu": "OpenAI and other XPUs", "other_2026": "Other ASICs 2026"}
PPW_CHAIN = IN["logic_ppw"]
PPW_CHAIN_MAP = {"h100": "Nvidia H100/H200", "tpu6e": "Google TPU v6e", "trn2": "Amazon Trainium2",
                 "mi300": "AMD MI300X", "mi350": "AMD MI350X"}
YIELD_GAIN_N3 = float(LB["plan_2027"]["yield_gain_p10_p50_p90"][1])  # WS4b: more good N3 dies per wafer from 2027


def logic_wafers_per_unit(prod, year):
    """Dict node -> logic wafers per package (leading-edge dies only)."""
    if prod in ("mi450", "AMD Instinct MI450"):
        n3 = PPW_WS4B["MI450-series N3 part"]["range"][1]
        n2 = PPW_WS4B["MI450-series N2 part"]["range"][1]
        g = YIELD_GAIN_N3 if year >= 2027 else 1.0
        return {"N3": 1.0 / (n3 * g), "N2": 1.0 / n2}
    if prod in PPW_MAP:
        e = PPW_WS4B[PPW_MAP[prod]]
        ppw = e["range"][1]
        node = e.get("node", "N3")
        if prod == "trn4":
            p = float(LI.get("trainium4_on_n2_prob", 0.5))
            g = YIELD_GAIN_N3 if year >= 2027 else 1.0
            return {"N3": (1 - p) / (ppw * g), "N2": p / ppw}
        g = YIELD_GAIN_N3 if (year >= 2027 and node == "N3") else 1.0
        return {node: 1.0 / (ppw * g)}
    name = PPW_CHAIN_MAP.get(prod, prod)
    if name in PPW_CHAIN:
        e = PPW_CHAIN[name]
        g = YIELD_GAIN_N3 if (year >= 2027 and e["node"] == "N3") else 1.0
        return {e["node"]: 1.0 / (e["ppw"] * g)}
    return {}


HBM_WS3 = {row["product"]: row["hbm_gb"] for row in HB["intensity_and_cost"]["by_product"]}
HBM_WS3_MAP = {"r200": "R200", "b300": "B300", "tpu8i": "TPU 8i", "tpu8t": "TPU 8t", "trn3": "Trainium3", "mi450": "MI450-series",
               "mtia": "MTIA 400/500", "tpu7": "TPU v7 (tail)", "trn4": "Trainium4", "openai_xpu": "OpenAI and other XPUs",
               "maia": "Maia 200/300", "vr300": "VR300 (Rubin Ultra)", "mi355": "MI355X (tail)"}
HBM_IN = IN["hbm_gb_per_package"]
HBM_IN_MAP = {"b200": "Nvidia B200", "h100": "Nvidia H100/H200", "tpu6e": "Google TPU v6e", "trn2": "Amazon Trainium2",
              "mi300": "AMD MI300X", "mi350": "AMD MI350X", "other_2026": "other_2026"}


def hbm_gb(prod, year):
    if prod == "vr300" and year >= 2028:
        return float(HBM_IN["vr300_2028_on"])
    if prod in HBM_WS3_MAP:
        return float(HBM_WS3[HBM_WS3_MAP[prod]])
    name = HBM_IN_MAP.get(prod, prod)
    return float(HBM_IN.get(name, 0.0))


CLASS = {}
for cls, prods in IN["tokens"]["product_class"].items():
    if cls.startswith("_"):
        continue
    for p in prods:
        CLASS[p] = cls


def vendor_of_epoch(name):
    for v in ("Google", "Nvidia", "AMD", "Amazon", "Huawei", "Cambricon"):
        if name.startswith(v):
            return v
    return "Other ASICs"


# ------------------------------------------------------------------------------------------------------------------
# Step 3 first (units by product and year), since wafers and HBM follow from it
# ------------------------------------------------------------------------------------------------------------------
units = {}          # year -> product -> million units (non-China unless key is a China product)
gw_prod = {}        # year -> product -> facility GW
china_units = {}
china_gw = {}
for y in (2025, 2026):
    rows = EP["by_year_product"][str(y)]
    tot_nc = EP["totals"][str(y)]["Non-China vendors"]["facility_gw_ours"]
    k = 1.0 if y == 2025 else CHIP_GLOBAL[2026][1] / tot_nc     # 2026: scale Epoch's count to the model's 29.7 GW
    units[y], gw_prod[y], china_units[y], china_gw[y] = {}, {}, 0.0, 0.0
    for name, v in rows.items():
        if vendor_of_epoch(name) in CHINA:
            china_units[y] += v["units_m"]
            china_gw[y] += v["facility_gw_ours"]
            continue
        units[y][name] = v["units_m"] * k
        gw_prod[y][name] = v["facility_gw_ours"] * k
EPOCH_SCALE_2026 = CHIP_GLOBAL[2026][1] / EP["totals"]["2026"]["Non-China vendors"]["facility_gw_ours"]

# WP56: how much of Epoch's 2026 count is measured, and do our fills for the rest match the vendors' latest guides?
QQ = EP["quarterly_2026"]
FILLED = set(EP["filled_cells_2026"])
QCK = IN["vendor_revenue"]["q4_2026_check"]
M_VEND = ("Nvidia", "Google", "Amazon", "AMD")


def _q(v, qn, key):
    return QQ["Q%d" % qn].get(v, {}).get(key, 0.0)


def _is_fill(v, qn):
    return any(c.startswith("Q%d %s " % (qn, v)) for c in FILLED)


meas_by_v, m_tot, f_tot = {}, 0.0, 0.0
for v in M_VEND:
    m_ = sum(_q(v, qn, "chip_gw") for qn in (1, 2, 3, 4) if not _is_fill(v, qn))
    f_ = sum(_q(v, qn, "chip_gw") for qn in (1, 2, 3, 4) if _is_fill(v, qn))
    m_tot, f_tot = m_tot + m_, f_tot + f_
    meas_by_v[v] = {"measured_quarters": ["Q%d" % qn for qn in (1, 2, 3, 4) if not _is_fill(v, qn)],
                    "chip_gw_measured": r(m_, 3), "chip_gw_filled": r(f_, 3), "share_measured": r(m_ / (m_ + f_), 3),
                    "h2_over_h1_chip_gw": r((_q(v, 3, "chip_gw") + _q(v, 4, "chip_gw")) / (_q(v, 1, "chip_gw") + _q(v, 2, "chip_gw")), 2),
                    "q4_over_q3_chip_gw": r(_q(v, 4, "chip_gw") / _q(v, 3, "chip_gw"), 3)}
# Nvidia [E]: calendar Q3 = July (fiscal Q2) + August-September (fiscal Q3); calendar Q4 = October (fiscal Q3) + November-December (fiscal Q4)
g_nv = _q("Nvidia", 3, "cost_busd") / _q("Nvidia", 2, "cost_busd")
nv_implied = (1.0 / 3 + 2.0 / 3 * QCK["nvidia_fq4_over_fq3_guide"]) / ((1.0 / g_nv) / 3 + 2.0 / 3)
nv_fill_value = _q("Nvidia", 4, "cost_busd") / _q("Nvidia", 3, "cost_busd")
nv_gap = _q("Nvidia", 4, "chip_gw") * (nv_implied / nv_fill_value - 1)
# Google against Broadcom [E]: calendar H1 = January (fiscal Q1) + fiscal Q2 + May-June (fiscal Q3); H2 = July (fiscal Q3) + fiscal Q4 + November-December (fiscal Q1 FY2027)
bq, xs = QCK["broadcom_ai_b"], QCK["broadcom_xpu_share"]
mid_ = bq["fy26"] - bq["q1fy26"] - bq["q4fy26"]
rq_ = (bq["q4fy26"] / bq["q1fy26"]) ** (1 / 3.0)
x_mid = (xs["q2fy26"] + xs["q4fy26"]) / 2
bc_cases, bc_xpu = {}, {}
for k_, q2_ in (("even_split", mid_ / 2), ("steady_growth", mid_ * rq_ / (rq_ + rq_ ** 2))):
    q3_ = mid_ - q2_
    h1_ = bq["q1fy26"] / 3 + q2_ + q3_ * 2 / 3
    h2_ = q3_ / 3 + bq["q4fy26"] + bq["q1fy27_guide"] * 2 / 3
    x1_ = (bq["q1fy26"] / 3 + q2_) * xs["q2fy26"] + q3_ * 2 / 3 * x_mid
    x2_ = q3_ / 3 * x_mid + (bq["q4fy26"] + bq["q1fy27_guide"] * 2 / 3) * xs["q4fy26"]
    bc_xpu[k_] = x2_ / x1_
    bc_cases[k_] = {"fiscal_q2_ai_b": r(q2_, 2), "fiscal_q3_ai_b": r(q3_, 2), "ai_h2_over_h1": r(h2_ / h1_, 2), "xpu_h2_over_h1": r(x2_ / x1_, 2)}
go_fill_value = (_q("Google", 3, "cost_busd") + _q("Google", 4, "cost_busd")) / (_q("Google", 1, "cost_busd") + _q("Google", 2, "cost_busd"))
go_h2 = _q("Google", 3, "chip_gw") + _q("Google", 4, "chip_gw")
go_gap = sorted(go_h2 * (bc_xpu[k_] / go_fill_value - 1) for k_ in bc_xpu)
mi450 = EP["by_year_product"]["2026"].get("AMD Instinct MI450", {}).get("chip_gw", 0.0)
nc26 = EP["totals"]["2026"]["Non-China vendors"]
mult26 = nc26["facility_gw_ours"] / nc26["chip_gw"]
guided = [nc26["facility_gw_ours"] + (nv_gap + g_) * mult26 for g_ in go_gap]
epoch_measured_2026 = {
    "label": "F for measured quarters (Epoch); E for our fills and the guide test",
    "chip_gw_measured": r(m_tot, 2), "chip_gw_filled": r(f_tot, 2), "share_measured": r(m_tot / (m_tot + f_tot), 3),
    "by_vendor": meas_by_v,
    "nvidia_guide": {"fiscal_q4_over_q3_guide": QCK["nvidia_fq4_over_fq3_guide"], "calendar_q4_over_q3_implied": r(nv_implied, 3),
                     "fill_value_q4_over_q3": r(nv_fill_value, 3), "fill_chip_gw_q4_over_q3": meas_by_v["Nvidia"]["q4_over_q3_chip_gw"],
                     "chip_gw_short_of_guide": r(nv_gap, 2)},
    "google_vs_broadcom": {"cases": bc_cases, "fill_value_h2_over_h1": r(go_fill_value, 2), "fill_chip_gw_h2_over_h1": meas_by_v["Google"]["h2_over_h1_chip_gw"],
                           "chip_gw_short_of_xpu_growth": [r(go_gap[0], 2), r(go_gap[-1], 2)]},
    "amd_sensitivity": {"mi450_chip_gw_in_fill": r(mi450, 3), "chip_gw_if_mi450_units_higher": r(mi450 * QCK["amd_mi450_miss"], 2), "units_higher_by": QCK["amd_mi450_miss"]},
    "amazon": "no reported Trainium revenue in our sources; the fill stays as in WS2",
    "facility_gw": {"epoch_filled": nc26["facility_gw_ours"], "epoch_filled_at_guides": [r(g_, 1) for g_ in guided],
                    "model_p10_p50_p90": CHIP_GLOBAL[2026], "model_p50_over_guided": r(CHIP_GLOBAL[2026][1] / (sum(guided) / len(guided)), 3)},
    "note": "Epoch covers six chip makers; the model's 29.7 GW also holds chips outside that set (Meta, Microsoft, OpenAI and Intel accelerators), so the x1.097 scale is not all error.",
}

# Platform GW for 2027-2030 at the model's chip count
mg = MB["money_gw_by_platform"]
ws21p = MB["ws21_2029_2030"]["money_gw_by_platform"]
after_caps = MI["vendor_split_2027_after_caps_gw"]
plat_share = {}
m27 = {k: mg["2027"][k][1] for k in ("nvidia", "custom", "amd")}
s1 = sum(m27.values())
s2 = sum(after_caps.values())
plat_share[2027] = {k: 0.5 * (m27[k] / s1 + after_caps[k] / s2) for k in m27}   # money sets half the 2027 draws
for y, src in ((2028, mg["2028"]), (2029, ws21p["2029"]), (2030, ws21p["2030"])):
    m = {k: src[k][1] for k in ("nvidia", "custom", "amd")}
    s = sum(m.values())
    plat_share[y] = {k: m[k] / s for k in m}
plat_gw = {y: {k: plat_share[y][k] * CHIP_GLOBAL[y][1] for k in plat_share[y]} for y in range(2027, 2031)}

MIX = {int(y): w for y, w in FP["mix_p50_weights"].items()}
MIX[2029] = dict(MIX[2028])
MIX[2030] = dict(MIX[2028])
for y in range(2027, 2031):
    mix = MIX[y]
    by_plat = {}
    for p, w in mix.items():
        by_plat.setdefault(PLATFORM[KEY_VENDOR[p]], {})[p] = w
    units[y], gw_prod[y] = {}, {}
    for plat, ws in by_plat.items():
        s = sum(ws.values())
        for p, w in ws.items():
            g = plat_gw[y][plat] * w / s
            gw_prod[y][p] = g
            units[y][p] = g / (BASIS * FPP[p]["tdp_basis_w"] / 1000.0)      # GW / kW per unit = million units


def vendor_of(prod):
    return KEY_VENDOR.get(prod) or vendor_of_epoch(prod)


units_by_vendor = {}
units_by_vendor_6dp = {}
gw_by_vendor = {}
for y in YEARS:
    uv, gv = {}, {}
    for p, u in units[y].items():
        v = vendor_of(p)
        uv[v] = uv.get(v, 0.0) + u
        gv[v] = gv.get(v, 0.0) + gw_prod[y][p]
    units_by_vendor[y] = {k: r(v, 2) for k, v in sorted(uv.items(), key=lambda kv: -kv[1])}
    # WP108: the same units at six decimals, for display only, so a sum of vendors (the report's custom chips)
    # is rounded once when shown
    units_by_vendor_6dp[y] = {k: r(v, 6) for k, v in sorted(uv.items(), key=lambda kv: -kv[1])}
    gw_by_vendor[y] = {k: kr(v, 2) for k, v in sorted(gv.items(), key=lambda kv: -kv[1])}
units_total = {y: sum(units[y].values()) for y in YEARS}
gw_total = {y: sum(gw_prod[y].values()) for y in YEARS}

# HBM in the chips (content), EB = million units x GB / 1000
hbm_content = {}
for y in YEARS:
    hbm_content[y] = sum(u * hbm_gb(p, y) for p, u in units[y].items()) / 1000.0
hbm_ship_factor_2027 = HB["need_2027"]["shipment_basis_need_eb_p10_p50_p90"][1] / HB["need_2027"]["accelerator_content_eb_p10_p50_p90"][1]

# ------------------------------------------------------------------------------------------------------------------
# Step 1: wafers
# ------------------------------------------------------------------------------------------------------------------
logic_by_node = {}
for y in YEARS:
    nodes = {}
    for p, u in units[y].items():
        for node, wpu in logic_wafers_per_unit(p, y).items():
            nodes[node] = nodes.get(node, 0.0) + u * 1000.0 * wpu        # thousand wafers
    logic_by_node[y] = {k: r(v, 0) for k, v in sorted(nodes.items())}
logic_total = {y: sum(logic_by_node[y].values()) for y in YEARS}

sup = LB["supply"]
ai_starts = {}
ai_share_25 = LI["ai_share_n3_midyear"]["2025"]["range"][1]
ai_starts[2025] = {"N3": r(sup["n3_k_wafers_by_year_p10_p50_p90"]["2025"][1] * ai_share_25, 0), "N2": 0.0,
                   "label": "E: WS4b's 2025 AI share of N3 (15%) x 2025 N3 starts"}
for y in (2026, 2027, 2028):
    ai_starts[y] = {"N3": sup["ai_n3_k_wafers_for_year_shipments_p10_p50_p90"][str(y)][1],
                    "N2": sup["ai_n2_k_wafers_for_year_shipments_p10_p50_p90"][str(y)][1],
                    "label": "WS4b: AI starts on N3 and N2 for the year's chips, with host CPUs, switches and NICs"}
CAL = LB["calibration_2026"]
ATTACH = float(CAL["attach_share_of_need"])            # host CPUs, NVLink switches, NICs: share of the AI N3 need
KCAL = float(CAL["k_cal_used_p10_p50_p90"][1])        # WS4b: 2026 AI starts over the trackers' need
n3n2_dies = {y: logic_by_node[y].get("N3", 0.0) + logic_by_node[y].get("N2", 0.0) for y in YEARS}
logic_need_with_attach = {y: n3n2_dies[y] / (1.0 - ATTACH) for y in YEARS}
logic_need_cal = {y: logic_need_with_attach[y] * KCAL for y in YEARS}
p27 = LB["plan_2027"]
ai_supply = {2026: ai_starts[2026]["N3"] + ai_starts[2026]["N2"],
             2027: p27["ai_n3_supply_k_p10_p50_p90"][1] + p27["ai_n2_supply_k_p10_p50_p90"][1],
             2028: LB["ai_wafers_2028_k_p10_p50_p90"][1]}
n3_cap = {int(y): v for y, v in sup["n3_k_wafers_by_year_p10_p50_p90"].items()}
n2_cap = {int(y): v for y, v in sup["n2_k_wafers_by_year_p10_p50_p90"].items()}
n3_kwpm_dec = {int(y): v[1] for y, v in sup["n3_kwpm_dec_p10_p50_p90"].items()}
n2_kwpm_dec = {int(y): v[1] for y, v in sup["n2_kwpm_dec_p10_p50_p90"].items()}

# Packaging (CoWoS class), thousand wafers a year
cs = PL["cowos_supply"]
c28 = PL["check_2028"]
cowos_cap = {
    2025: {"tsmc": [v * 1000 for v in IN["ref_2025"]["cowos_tsmc_m_wafers"]["range"]], "emib": [0, 0, 0],
           "industry_p50": IN["ref_2025"]["cowos_industry_m_wafers"]["value"] * 1000, "label": "E from Fs"},
    2026: {"tsmc": [cs["tsmc_2026_m_wafers"] * 1000] * 3, "emib": [0, 0, 0], "industry_p50": 1313.0, "label": "Fs (Goldman; DigiTimes)"},
    2027: {"tsmc": [v * 1000 for v in cs["tsmc_2027_m_wafers"]], "emib": [v * 1000 for v in cs["emib_t_2027_m_wafers"]],
           "label": "Fs (TrendForce +60% low, Goldman 2.73M high; Intel EMIB-T)"},
    2028: {"tsmc": [v * 1000 for v in c28["tsmc_cowos_m_wafers"]], "emib": [v * 1000 for v in c28["emib_t_m_wafers"]],
           "label": "Fs (TrendForce path to Goldman 3.48M; EMIB-T 40-45k a month)"},
}
cowos_for_acc = {2026: P27["base_2026"]["total"]["cowos_supply_for_accelerators_k"],
                 2027: P27["plan_2027"]["total"]["cowos_supply_for_accelerators_k_p10_p50_p90"][1],
                 2028: P27["check_2028"]["cowos_plus_emib_wafers_for_accelerators_k_p10_p50_p90"][1]}
kw_per_cowos = {2026: P27["base_2026"]["total"]["facility_gw"] * 1000.0 / P27["base_2026"]["total"]["cowos_need_k_wafers"],
                2027: P27["plan_2027"]["total"]["facility_gw_p10_p50_p90"][1] * 1000.0 / P27["plan_2027"]["total"]["cowos_need_k_wafers_p10_p50_p90"][1],
                2028: float(c28["facility_kw_per_wafer"][1]), 2029: float(c28["facility_kw_per_wafer"][1]), 2030: float(c28["facility_kw_per_wafer"][1])}
cowos_need = {y: gw_total[y] * 1000.0 / kw_per_cowos[y] for y in range(2026, 2031)}  # GW*1e6 kW / kW per wafer / 1e3

# Memory: DRAM and HBM wafers
dw = DR["wafers"]
w25 = DR["ws25_2029_2030"]["wafers"]
dram_end = {int(y): v for y, v in dw["total_year_end_k_wpm"].items()}
dram_end.update({int(y): v for y, v in w25["total_year_end_k_wpm"].items()})
dram_eff = {int(y): v for y, v in dw["total_effective_k_wpm"].items()}
dram_eff.update({int(y): v for y, v in w25["total_effective_k_wpm"].items()})
dram_by_maker = {}
for m, v in dw["by_maker"].items():
    d = {int(y): x for y, x in v["end_k_wpm_p50"].items()}
    v2 = w25["by_maker"].get(m)
    if v2:
        d.update({int(y): x[1] for y, x in v2["end_k_wpm"].items()})
    dram_by_maker[m] = d
hbm_wpm = {int(y): v for y, v in dw["hbm_k_wpm"].items()}
hbm_wpm.update({int(y): v for y, v in w25["hbm_k_wpm"].items()})
sh25 = IN["ref_2025"]["hbm_share_of_dram_wafers_end_2025"]["value"]
hbm_wpm[2025] = [r(dram_end[2025][i] * sh25, 0) for i in range(3)]
hbm_by_maker = {}
for m, v in HB["supply_2027"]["by_maker"].items():
    hbm_by_maker[m] = {2026: v["wafers_k_2026_p50"], 2027: v["wafers_k_2027_p50"]}
hbm_by_maker["SK hynix"][2025] = 150.0
hbm_by_maker["Micron"][2025] = 45.0
hbm_by_maker["Samsung"][2025] = r(hbm_wpm[2025][1] - 150.0 - 45.0, 0)

# HBM made: 2025 E; 2026-2028 makers' plan (WS24 index x WS3 2026 supply); 2029-2030 sold after cuts (WS25 base)
hbm_sup26 = HB["anchors_2026"]["supply_2026_eb_p10_p50_p90"][1]
hidx = DR["bits"]["hbm_bits_index_2026_1"]
hbm_made = {2025: IN["ref_2025"]["hbm_supply_eb"]["range"],
            2026: HB["anchors_2026"]["supply_2026_eb_p10_p50_p90"],
            2027: [r(hbm_sup26 * v, 2) for v in hidx["2027"]],
            2028: [r(hbm_sup26 * v, 2) for v in hidx["2028"]],
            2029: DR["ws25_2029_2030"]["hbm"]["bits_sold_eb"]["2029"],
            2030: DR["ws25_2029_2030"]["hbm"]["bits_sold_eb"]["2030"]}
gb_per_hbm_wafer = {y: hbm_made[y][1] * 1e9 / (hbm_wpm[y][1] * 1000 * 12) for y in (2026, 2027, 2028, 2029, 2030)}
nand_index = {2026: 1.0, 2027: DR["for_ledger"]["nand"]["2027"]["supply"][1]}
nand_index[2028] = DR["for_ledger"]["nand"].get("2028", {}).get("supply", [None, None, None])[1]
nand_index[2029] = DR["ws25_2029_2030"]["nand"]["supply_index"]["2029"][1]
nand_index[2030] = DR["ws25_2029_2030"]["nand"]["supply_index"]["2030"][1]

# ------------------------------------------------------------------------------------------------------------------
# Step 2: growth by supplier (P50, y / y-1)
# ------------------------------------------------------------------------------------------------------------------
def growth(d):
    out = {}
    ys = sorted(d)
    for a, b in zip(ys[:-1], ys[1:]):
        if d[a] and d[b]:
            out[str(b)] = r(d[b] / d[a], 2)
    return out


growth_tab = {
    "TSMC N3 starts a month, December (k)": {"values": n3_kwpm_dec, "growth": growth(n3_kwpm_dec), "label": "WS4b (F/Fs anchors)"},
    "TSMC N2 starts a month, December (k)": {"values": n2_kwpm_dec, "growth": growth(n2_kwpm_dec), "label": "WS4b (F/Fs anchors)"},
    "TSMC N3 and N2 starts for AI chips (k)": {"values": {y: r(v, 0) for y, v in ai_supply.items()}, "growth": growth(ai_supply), "label": "WS4b"},
    "Accelerator dies at our chip count, all nodes (k)": {"values": {y: r(logic_total[y], 0) for y in YEARS}, "growth": growth(logic_total), "label": "E"},
    "TSMC CoWoS capacity (k)": {"values": {y: r(cowos_cap[y]["tsmc"][1], 0) for y in cowos_cap}, "growth": growth({y: cowos_cap[y]["tsmc"][1] for y in cowos_cap}), "label": "Fs and E"},
    "Intel EMIB-T, CoWoS-equivalent (k)": {"values": {y: r(cowos_cap[y]["emib"][1], 0) for y in cowos_cap},
                                           "growth": growth({y: cowos_cap[y]["emib"][1] for y in cowos_cap if cowos_cap[y]["emib"][1]}), "label": "Fs"},
    "CoWoS-class wafers needed at our chip count (k)": {"values": {y: r(cowos_need[y], 0) for y in cowos_need}, "growth": growth(cowos_need), "label": "E"},
    "DRAM wafers a month, year end, all makers (k)": {"values": {y: dram_end[y][1] for y in dram_end}, "growth": growth({y: dram_end[y][1] for y in dram_end}), "label": "WS24/WS25"},
    "HBM wafers a month (k)": {"values": {y: hbm_wpm[y][1] for y in hbm_wpm}, "growth": growth({y: hbm_wpm[y][1] for y in hbm_wpm}), "label": "WS3/WS24/WS25 (2025: E)"},
}
for m, d in dram_by_maker.items():
    growth_tab["DRAM wafers a month, year end: " + m + " (k)"] = {"values": d, "growth": growth(d), "label": "WS24/WS25"}
for m, d in hbm_by_maker.items():
    growth_tab["HBM wafers a month: " + m + " (k)"] = {"values": d, "growth": growth(d), "label": "WS3 (2025: Fs and E)"}

# ------------------------------------------------------------------------------------------------------------------
# Step 4 and 5: revenue and reconciliation (calendar years, $B)
# ------------------------------------------------------------------------------------------------------------------
VR = IN["vendor_revenue"]
nv = VR["nvidia"]
q4fy25 = nv["q4fy26_dc_b"] / (1 + nv["q4fy26_dc_yoy"])
nv_cy25 = nv["fy26_dc_b"] - nv["q4fy26_dc_b"] / 3.0 + q4fy25 / 3.0
bc = VR["broadcom"]
q1fy25 = 8.2 / bc["q1fy26_guide_yoy"]
bc_cy25 = bc["fy25_ai_b"] - 2.0 / 3.0 * q1fy25 + 2.0 / 3.0 * bc["q1fy26_ai_b"]
VL = MB["vendor_lens"]
vo = MI["vendor_outlooks"]
rev = {
    "Nvidia data center": {
        "2025": {"value": r(nv_cy25, 1), "kind": "reported (CY from FY26)", "label": "Fs and E"},
        "2026": {"value": vo["nvidia"]["cy2026_dc_revenue_b"], "kind": "reported and guided", "label": "F and E"},
        "2027": {"value": VL["years"]["2027"]["nvidia"]["outlook_cy_b_p10_p50_p90"], "kind": "outlook (FY28 on a CY basis)",
                 "funded": VL["years"]["2027"]["nvidia"]["funded_b_p10_p50_p90"], "label": "F/Fs and E"},
        "2028": {"value": VL["years"]["2028"]["nvidia"]["outlook_cy_b_p10_p50_p90"], "kind": "Street FY29 on a CY basis",
                 "funded": VL["years"]["2028"]["nvidia"]["funded_b_p10_p50_p90"], "label": "Fs and E"},
        "2029": {"value": None, "street_fy2030_total_b": 1089, "kind": "Street FY2030 total revenue (thin)",
                 "funded": MB["ws21_2029_2030"]["nvidia_revenue_funded_b_p10_p50_p90"]["2029"], "label": "Fs and E"},
        "2030": {"value": None, "funded": MB["ws21_2029_2030"]["nvidia_revenue_funded_b_p10_p50_p90"]["2030"], "label": "E"},
    },
    "Broadcom AI (XPUs and AI networking)": {
        "2025": {"value": r(bc_cy25, 1), "kind": "reported (CY from FY25)", "label": "Fs and E"},
        "2026": {"value": vo["broadcom"]["cy2026_ai_revenue_b"], "kind": "reported and guided", "label": "Fs and E"},
        "2027": {"value": VL["years"]["2027"]["broadcom"]["ai_revenue_cy_b_p10_p50_p90"], "kind": "outlook ($125B FY27 on a CY basis)", "label": "F and E"},
        "2028": {"value": VL["years"]["2028"]["broadcom"]["ai_revenue_cy_b_p10_p50_p90"], "kind": "projection (~$230B FY28 on a CY basis)", "label": "Fs and E"},
    },
    "AMD AI GPUs": {
        "2025": {"value": VR["amd"]["ai_gpu_2025_b"], "kind": "estimate (data center $16.6B reported)", "label": "E"},
        "2026": {"value": vo["amd"]["ai_gpu_revenue_b"]["2026"], "kind": "estimate", "label": "E"},
        "2027": {"value": VL["years"]["2027"]["amd"]["ai_gpu_revenue_b_p10_p50_p90"], "kind": "outlook ('low $40 billions')", "label": "Fs"},
    },
}
pp = MB["price_per_facility_gw_b"]
pp.update(MB["ws21_2029_2030"]["price_per_facility_gw_b"])
plat_money_gw = {2026: {k: mg["2026"][k][1] for k in ("nvidia", "custom", "amd")},
                 2027: m27,
                 2028: {k: mg["2028"][k][1] for k in ("nvidia", "custom", "amd")},
                 2029: {k: ws21p["2029"][k][1] for k in ("nvidia", "custom", "amd")},
                 2030: {k: ws21p["2030"][k][1] for k in ("nvidia", "custom", "amd")}}
cluster_spend = {y: {k: r(plat_money_gw[y][k] * pp[k + "_" + str(y)][1], 0) for k in ("nvidia", "custom", "amd")} for y in plat_money_gw}
ai_it_funded = {2026: MB["ai_it_spend_b"]["2026"]["calibrated"], 2027: MB["ai_it_spend_b"]["2027"]["calibrated"],
                2028: MB["ai_it_spend_b"]["2028"]["calibrated"],
                2029: MB["ws21_2029_2030"]["ai_it_spend_calibrated_b_p10_p50_p90"]["2029"],
                2030: MB["ws21_2029_2030"]["ai_it_spend_calibrated_b_p10_p50_p90"]["2030"]}
blended = {2026: MB["blended_price_per_gw_b"]["2026"][1], 2027: MB["blended_price_per_gw_b"]["2027"][1],
           2028: MB["blended_price_per_gw_b"]["2028"][1], 2029: MB["ws21_2029_2030"]["blended_price_per_gw_b"]["2029"][1],
           2030: MB["ws21_2029_2030"]["blended_price_per_gw_b"]["2030"][1]}
phys_gw = {2027: MB["y2027"]["lowest_physical_ceiling_p10_p50_p90"][1], 2028: CI["capacity_2028"]["ceiling_gw_p10_p50_p90"][1],
           2029: MB["ws21_2029_2030"]["capacity_check"]["capacity_gw_p10_p50_p90"]["2029"][1],
           2030: MB["ws21_2029_2030"]["capacity_check"]["capacity_gw_p10_p50_p90"]["2030"][1]}
money_gw = {2026: MB["money_gw"]["2026"][1], 2027: MB["money_gw"]["2027"][1], 2028: MB["money_gw"]["2028"][1],
            2029: MB["ws21_2029_2030"]["money_gw_p10_p50_p90"]["2029"][1], 2030: MB["ws21_2029_2030"]["money_gw_p10_p50_p90"]["2030"][1]}
recon = {}
for y in range(2026, 2031):
    row = {"ai_it_spend_funded_b": ai_it_funded[y], "money_gw_p50": money_gw[y], "chip_gw_p50": CHIP_GLOBAL[y][1],
           "cluster_spend_funded_p50_b": cluster_spend[y]}
    if y in phys_gw:
        row["physical_ceiling_gw_p50"] = phys_gw[y]
        row["spend_physical_ceiling_could_absorb_b"] = r(phys_gw[y] * blended[y], 0)
    recon[str(y)] = row
recon["2027"]["spend_physical_ceiling_could_absorb_b"] = MB["y2027"]["spend_needed_for_physical_ceiling_b_p10_p50_p90"][1]
recon["_note_physical_spend"] = ("2027: WS4c's spend at the lowest physical ceiling, at the vendors' plan mix. 2028-2030: the "
                                 "physical ceiling x the blended IT price per GW at the funded mix (E)")
recon["2026"]["vendor_ai_revenue_b_p50"] = VL["2026_check"]["vendor_ai_revenue_b_p50"]
recon["2026"]["nvidia_booked_over_funded"] = VL["2026_check"]["nvidia_booked_over_funded_p10_p50_p90"]
recon["2026"]["amd_share_of_funded_amd_cluster"] = VL["2026_check"]["amd_ai_gpu_share_of_funded_amd_cluster_p10_p50_p90"]
recon["2026"]["vendor_take_of_funded_spend"] = VL["2026_check"]["vendor_take_of_funded_ai_it_spend_p10_p50_p90"]
for y in ("2027", "2028"):
    t = VL["years"][y]
    recon[y]["nvidia_outlook_over_funded"] = t["nvidia"]["outlook_over_funded_p10_p50_p90"]
    recon[y]["p_nvidia_outlook_above_funded"] = t["nvidia"]["p_outlook_above_funded"]
    recon[y]["nvidia_gw_outlook_vs_funded"] = [t["nvidia"]["gw_outlook_p10_p50_p90"][1], t["nvidia"]["gw_funded_p10_p50_p90"][1]]
    recon[y]["broadcom_xpu_share_of_served_custom_spend"] = t["broadcom"]["xpu_share_of_served_custom_spend_p10_p50_p90"]
    recon[y]["broadcom_p_share_above_band"] = t["broadcom"]["p_share_above_band"]
    recon[y]["spend_needed_if_nvidia_outlook_met_b"] = t["total"]["needed_if_nvidia_outlook_met_b_p10_p50_p90"]
    recon[y]["money_gw_if_nvidia_outlook_met"] = t["total"]["money_gw_if_nvidia_outlook_met_p10_p50_p90"]
recon["2027"]["vendor_ai_revenue_b"] = VL["years"]["2027"]["total"]["vendor_ai_revenue_b_p10_p50_p90"]
recon["2027"]["vendor_take_of_funded_spend"] = VL["years"]["2027"]["total"]["vendor_take_of_funded_ai_it_spend_p10_p50_p90"]
recon["2027"]["amd_share_of_funded_amd_cluster"] = VL["years"]["2027"]["amd"]["ai_gpu_share_of_funded_amd_cluster_p10_p50_p90"]
recon["2027"]["amd_p_share_above_band"] = VL["years"]["2027"]["amd"]["p_share_above_band"]
recon["2028"]["vendor_ai_revenue_b_nvidia_broadcom"] = r(VL["years"]["2028"]["nvidia"]["outlook_cy_b_p10_p50_p90"][1]
                                                         + VL["years"]["2028"]["broadcom"]["ai_revenue_cy_b_p10_p50_p90"][1], 0)
NV_DC_SHARE = float(vo["nvidia"]["dc_share_of_revenue"])
recon["2029"]["nvidia_street_fy2030_dc_b"] = r(1089 * NV_DC_SHARE, 0)
recon["2029"]["nvidia_street_fy2030_dc_over_funded_2029"] = r(1089 * NV_DC_SHARE / MB["ws21_2029_2030"]["nvidia_revenue_funded_b_p10_p50_p90"]["2029"][1], 2)
recon["2026"]["nvidia_funded_b"] = r(vo["nvidia"]["cy2026_dc_revenue_b"] / VL["2026_check"]["nvidia_booked_over_funded_p10_p50_p90"][1], 0)
for y in ("2027", "2028"):
    recon[y]["capex_scale_to_fund_nvidia_outlook"] = VL["capex_scale_to_fund_nvidia_outlook"][y]["capex_scale_on_all_buyers"]

# Vendor by vendor: wafers booked (plan GW) against what the outlook needs, what buyers fund and what the model ships
pv = p27["by_vendor"]
by_vendor_2027 = {
    "Nvidia": {"plan_gw": pv["Nvidia"]["facility_gw_p10_p50_p90"][1],
               "outlook_needs_gw": VL["years"]["2027"]["nvidia"]["gw_outlook_p10_p50_p90"][1],
               "funded_gw": VL["years"]["2027"]["nvidia"]["gw_funded_p10_p50_p90"][1],
               "model_ships_gw": gw_by_vendor[2027]["Nvidia"],
               "outlook_b": VL["years"]["2027"]["nvidia"]["outlook_cy_b_p10_p50_p90"][1],
               "funded_b": VL["years"]["2027"]["nvidia"]["funded_b_p10_p50_p90"][1],
               "reads": "wafers and packaging booked cover the outlook; buyers fund about 86% of it"},
    "Custom chips (Google, Amazon, Meta, Microsoft, OpenAI)": {
               "plan_gw": r(pv["Google"]["facility_gw_p10_p50_p90"][1] + pv["Amazon"]["facility_gw_p10_p50_p90"][1]
                            + pv["Other ASICs"]["facility_gw_p10_p50_p90"][1], 2),
               "funded_gw": m27["custom"],
               "model_ships_gw": r(unr(gw_by_vendor[2027]["Google"]) + unr(gw_by_vendor[2027]["Amazon"]) + unr(gw_by_vendor[2027]["Other ASICs"]), 2),
               "broadcom_ai_b": VL["years"]["2027"]["broadcom"]["ai_revenue_cy_b_p10_p50_p90"][1],
               "broadcom_xpu_b": VL["years"]["2027"]["broadcom"]["xpu_revenue_cy_b_p10_p50_p90"][1],
               "custom_spend_of_buyers_broadcom_serves_b": VL["years"]["2027"]["broadcom"]["custom_spend_of_buyers_served_b_p10_p50_p90"][1],
               "xpu_share_of_served_spend": VL["years"]["2027"]["broadcom"]["xpu_share_of_served_custom_spend_p10_p50_p90"],
               "plausible_band": VL["years"]["2027"]["broadcom"]["plausible_band"],
               "reads": "Broadcom's outlook fits inside what its buyers fund"},
    "AMD": {"plan_gw": pv["AMD"]["facility_gw_p10_p50_p90"][1], "funded_gw": m27["amd"], "model_ships_gw": gw_by_vendor[2027]["AMD"],
            "outlook_b": VL["years"]["2027"]["amd"]["ai_gpu_revenue_b_p10_p50_p90"][1],
            "funded_cluster_b": VL["years"]["2027"]["amd"]["funded_amd_cluster_spend_b_p10_p50_p90"][1],
            "gpu_share_of_funded_cluster": VL["years"]["2027"]["amd"]["ai_gpu_share_of_funded_amd_cluster_p10_p50_p90"],
            "plausible_band": VL["years"]["2027"]["amd"]["plausible_band"],
            "reads": "AMD's 'low $40 billions' fits inside what its buyers fund"},
}
by_vendor_2028 = {
    "Nvidia": {"outlook_needs_gw": VL["years"]["2028"]["nvidia"]["gw_outlook_p10_p50_p90"][1],
               "funded_gw": VL["years"]["2028"]["nvidia"]["gw_funded_p10_p50_p90"][1],
               "model_ships_gw": gw_by_vendor[2028]["Nvidia"],
               "outlook_b": VL["years"]["2028"]["nvidia"]["outlook_cy_b_p10_p50_p90"][1],
               "funded_b": VL["years"]["2028"]["nvidia"]["funded_b_p10_p50_p90"][1]},
    "Broadcom": {"ai_b": VL["years"]["2028"]["broadcom"]["ai_revenue_cy_b_p10_p50_p90"][1],
                 "xpu_b": VL["years"]["2028"]["broadcom"]["xpu_revenue_cy_b_p10_p50_p90"][1],
                 "custom_spend_of_buyers_served_b": VL["years"]["2028"]["broadcom"]["custom_spend_of_buyers_served_b_p10_p50_p90"][1],
                 "xpu_share_of_served_spend": VL["years"]["2028"]["broadcom"]["xpu_share_of_served_custom_spend_p10_p50_p90"],
                 "p_share_above_band": VL["years"]["2028"]["broadcom"]["p_share_above_band"]},
}
recon["by_vendor_2027"] = by_vendor_2027
recon["by_vendor_2028"] = by_vendor_2028

# What else the AI bill pays inside the chip price: HBM makers (rent model, at the WS24/WS25 price path)
_rent = J("supply/rent/out/rent_balance.json")
hbm_rev = _rent["checks"]["memory_revenue_implied_b"]["memory_hbm"]
rev["HBM makers (inside the chip price)"] = {
    "2026": {"value": HB["intensity_and_cost"]["hbm_revenue_2026_busd_p10_p50_p90"], "kind": "WS3 (4.27 EB x $15/GB)", "label": "E"},
    "2027": {"value": hbm_rev["2027"], "kind": "rent model (3Q26 run rate x bits x price index)", "label": "E"},
    "2028": {"value": hbm_rev["2028"], "kind": "rent model", "label": "E"},
    "2029": {"value": hbm_rev["2029"], "kind": "rent model", "label": "E"},
    "2030": {"value": hbm_rev["2030"], "kind": "rent model", "label": "E"},
}
rev["Custom-chip clusters, AI IT spend buyers fund"] = {str(y): {"value": cluster_spend[y]["custom"], "label": "E"} for y in cluster_spend}
rev["AMD clusters, AI IT spend buyers fund"] = {str(y): {"value": cluster_spend[y]["amd"], "label": "E"} for y in cluster_spend}
rev["Nvidia clusters, AI IT spend buyers fund"] = {str(y): {"value": cluster_spend[y]["nvidia"], "label": "E"} for y in cluster_spend}

# Revenue per package (a check on step 3 against step 4)
nv_units = {y: units_by_vendor[y].get("Nvidia") for y in YEARS}
rev_per_pkg = {"nvidia_k_usd": {"2025": r(nv_cy25 / nv_units[2025], 0), "2026": r(vo["nvidia"]["cy2026_dc_revenue_b"] / nv_units[2026], 0),
                                "2027_funded": r(VL["years"]["2027"]["nvidia"]["funded_b_p10_p50_p90"][1] / nv_units[2027], 0),
                                "2028_funded": r(VL["years"]["2028"]["nvidia"]["funded_b_p10_p50_p90"][1] / nv_units[2028], 0)},
               "nvidia_b_per_gw": {"2025": r(nv_cy25 / unr(gw_by_vendor[2025]["Nvidia"]), 1),
                                   "2026": r(vo["nvidia"]["cy2026_dc_revenue_b"] / unr(gw_by_vendor[2026]["Nvidia"]), 1),
                                   "2027_funded": r(VL["years"]["2027"]["nvidia"]["funded_b_p10_p50_p90"][1] / VL["years"]["2027"]["nvidia"]["gw_funded_p10_p50_p90"][1], 1)},
               "note": "Nvidia data-center revenue (with networking and systems) over Nvidia packages shipped (k$), and over facility GW ($B)"}

# ------------------------------------------------------------------------------------------------------------------
# Step 6 and 7: GW and power (gap model v4.11; grid regions WS11/WS19)
# ------------------------------------------------------------------------------------------------------------------
gw_tab = {}
for y in range(2026, 2031):
    b = BASE[y]
    gw_tab[str(y)] = {"chip_global": b["chip_global"], "chip_us": b["chip_us"],
                      "non_us_p50": r(b["chip_global"][1] - b["chip_us"][1], 1),
                      "us_share": US["us_share"][str(y)] if y <= 2028 else US["ws22_2029_2030"]["us_share"][str(y)],
                      "by_platform_p50": {k: r(v, 1) for k, v in (plat_gw.get(y) or {}).items()},
                      "kw_per_accelerator": r(gw_total[y] / units_total[y], 2)}
m25 = US["measured"]["2025"]
gw_tab["2025"] = {"chip_global_epoch": r(EP["totals"]["2025"]["Non-China vendors"]["facility_gw_ours"], 2),
                  "china_domestic": r(china_gw[2025], 2),
                  "chip_us": r(m25["us_chip_gw"] * BASIS, 1),
                  "non_us_p50": r(EP["totals"]["2025"]["Non-China vendors"]["facility_gw_ours"] - m25["us_chip_gw"] * BASIS, 1),
                  "us_share_power_ex_china_domestic": r(m25["us_share_power_ex_china_domestic"], 3),
                  "by_platform_p50": {"nvidia": gw_by_vendor[2025]["Nvidia"], "amd": gw_by_vendor[2025]["AMD"],
                                      "custom": r(unr(gw_by_vendor[2025]["Google"]) + unr(gw_by_vendor[2025]["Amazon"]), 2)},
                  "kw_per_accelerator": r(gw_total[2025] / units_total[2025], 2),
                  "note": "2025 uses Epoch's shipment count (13.3 GW) and WS12's measured US arrivals (8.6 GW); on WS12's own world count the US share is 72% (ex China domestic)"}
gw_tab["2026"]["by_platform_p50"] = {"nvidia": gw_by_vendor[2026]["Nvidia"], "amd": gw_by_vendor[2026]["AMD"],
                                     "custom": r(unr(gw_by_vendor[2026]["Google"]) + unr(gw_by_vendor[2026]["Amazon"]) + unr(gw_by_vendor[2026].get("Other ASICs", 0.0)), 2)}
gw_tab["2026"]["china_domestic_epoch"] = r(china_gw[2026], 2)

regions = {}
for reg, v in GB["regions"].items():
    regions[reg] = {str(y): v[str(y)] for y in (2026, 2027, 2028)}
    v2 = GB["ws19"]["regions"].get(reg)
    if v2:
        for y in (2029, 2030):
            regions[reg][str(y)] = v2[str(y)]
power_tab = {}
for y in range(2026, 2031):
    b = BASE[y]
    power_tab[str(y)] = {"us_power_on": b["total_on"], "grid": b["grid"], "on_site": b["btm_load"], "power_for_ai": b["power_ai"],
                         "us_chips": b["chip_us"], "gap_chips_less_power": b["gap"], "p_chips_bind": b["p_chips_bind"],
                         "idle_chips_end": b["idle_chips_end"], "idle_power_end": b["idle_power_end"],
                         "on_site_share_of_new": b["btm_share_of_new"]}
power_tab["2025"] = {"us_power_on_p50": IN["ref_2025"]["us_power_added_gw"]["value"], "us_chips_p50": gw_tab["2025"]["chip_us"]}
dest = US["top_destinations_2026H1"]

# ------------------------------------------------------------------------------------------------------------------
# Step 8: tokens
# ------------------------------------------------------------------------------------------------------------------
T = IN["tokens"]
TP = T["tokens_per_s_per_mw_m"]
rng = np.random.default_rng(SEED)
hop = tri(rng, TP["hopper"]["range"], N)
bwl = tri(rng, TP["blackwell"]["range"], N)
rub = tri(rng, TP["rubin"]["range"], N)
gain = tri(rng, TP["annual_gain_after_2028"]["range"], N)
pre_gw = tri(rng, IN["ref_2025"]["pre_2024_fleet_gw"]["range"], N)
pre_rate = TP["pre_2024_vs_hopper"]["value"]
load = tri(rng, T["use"]["average_load"]["range"], N)
work = tri(rng, T["use"]["workload_factor"]["range"], N)
u_inf = rng.uniform(0, 1, N)                                  # one inference-share quantile per draw, all years
inf = {y: tri_q(u_inf, T["use"]["inference_share"][str(y)]["range"]) for y in YEARS}
zc = rng.standard_normal(N)
fleet_gw = {}
for y in range(2026, 2031):
    z = math.sqrt(0.5) * zc + math.sqrt(0.5) * rng.standard_normal(N)
    p10, p50, p90 = CHIP_GLOBAL[y]
    fleet_gw[y] = np.maximum(split_normal(z, p10, p50, p90), 0.0)
fleet_gw[2024] = np.full(N, EP["totals"]["2024"]["Non-China vendors"]["facility_gw_ours"])
fleet_gw[2025] = np.full(N, EP["totals"]["2025"]["Non-China vendors"]["facility_gw_ours"])


def class_shares(y):
    """GW share of each token class for chips shipped in year y (vintage)."""
    if y == 2024:
        rows = EP["by_year_product"]["2024"]
        g = {n: v["facility_gw_ours"] for n, v in rows.items() if vendor_of_epoch(n) not in CHINA}
    else:
        g = gw_prod[y]
    s = sum(g.values())
    out = {}
    for p, v in g.items():
        c = CLASS.get(p, "hopper")
        out[c] = out.get(c, 0.0) + v / s
    return out


SHARES = {y: class_shares(y) for y in [2024] + YEARS}


def tp_vintage(y):
    """Tokens/s per all-in MW (millions) of the chips shipped in year y, per draw."""
    sh = SHARES[y]
    step = gain ** max(0, y - 2028)
    v = (sh.get("hopper", 0) * hop + sh.get("blackwell", 0) * bwl + sh.get("rubin", 0) * rub
         + sh.get("rubin_next", 0) * rub * gain)
    return v * step


TPV = {y: tp_vintage(y) for y in [2024] + YEARS}
LIFE = int(T["service_life_years"]["value"])
HALF = float(T["in_year_share"]["value"])
idle_end = {2025: 0.0}
for y in range(2026, 2031):
    idle_end[y] = BASE[y]["idle_chips_end"][1]
idle_avg = {y: 0.5 * (idle_end.get(y - 1, 0.0) + idle_end[y]) for y in range(2026, 2031)}
idle_avg[2025] = 0.0

SEC_MONTH = 30.44 * 86400.0
SEC_YEAR = 365.25 * 86400.0
cap_tps, real_tps, fleet_mw, tpmw = {}, {}, {}, {}
for y in YEARS:
    mw = np.zeros(N)
    tps = np.zeros(N)
    w_pre = 1.0 if y <= 2027 else (0.5 if y == 2028 else 0.0)
    mw += pre_gw * w_pre * 1000.0
    tps += pre_gw * w_pre * 1000.0 * hop * pre_rate * 1e6
    for v in range(2024, y + 1):
        if v < y - (LIFE - 1):
            continue
        w = HALF if v == y else 1.0
        g = fleet_gw[v] * w
        if v == y and y >= 2026:
            g = np.maximum(g - idle_avg[y], 0.0)                 # chips that wait for US power make no tokens yet
        mw += g * 1000.0
        tps += g * 1000.0 * TPV[v] * 1e6
    fleet_mw[y] = mw
    cap_tps[y] = tps
    tpmw[y] = tps / mw / 1e6
    real_tps[y] = tps * inf[y] * load * work


def q_month(tps):
    return tps * SEC_MONTH / 1e15                              # quadrillion tokens a month


tokens = {"fleet_in_service_gw": {}, "tokens_per_s_per_mw_fleet_m": {}, "capacity_quadrillion_per_month": {},
          "realized_quadrillion_per_month": {}, "realized_quadrillion_per_year": {}, "growth_realized": {},
          "growth_capacity": {}, "growth_parts_p50": {}, "vintage_tokens_per_s_per_mw_m": {}, "vintage_class_shares": {},
          "growth_realized_6dp": {}}
for y in YEARS:
    tokens["fleet_in_service_gw"][str(y)] = trip(fleet_mw[y] / 1000.0, 1)
    tokens["tokens_per_s_per_mw_fleet_m"][str(y)] = trip(tpmw[y], 2)
    tokens["capacity_quadrillion_per_month"][str(y)] = trip(q_month(cap_tps[y]), 0)
    tokens["realized_quadrillion_per_month"][str(y)] = trip(q_month(real_tps[y]), 1)
    tokens["realized_quadrillion_per_year"][str(y)] = trip(real_tps[y] * SEC_YEAR / 1e15, 0)
for y in [2024] + YEARS:
    tokens["vintage_tokens_per_s_per_mw_m"][str(y)] = trip(TPV[y], 2)
    tokens["vintage_class_shares"][str(y)] = {k: r(v, 3) for k, v in sorted(SHARES[y].items())}
for y in YEARS[1:]:
    gr_r = real_tps[y] / real_tps[y - 1]
    gr_c = cap_tps[y] / cap_tps[y - 1]
    tokens["growth_realized"][str(y)] = trip(gr_r, 2)
    # WP108: the same growth at six decimals, for display only; the report shows it at one decimal, rounded once
    tokens["growth_realized_6dp"][str(y)] = trip(gr_r, 6)
    tokens["growth_capacity"][str(y)] = trip(gr_c, 2)
    tokens["growth_parts_p50"][str(y)] = {"fleet_mw": r(np.median(fleet_mw[y] / fleet_mw[y - 1]), 2),
                                          "tokens_per_mw": r(np.median(tpmw[y] / tpmw[y - 1]), 2),
                                          "inference_share": r(np.median(inf[y] / inf[y - 1]), 2)}
tokens["growth_2026_to_2028_realized"] = trip(real_tps[2028] / real_tps[2026], 1)
tokens["growth_2026_to_2030_realized"] = trip(real_tps[2030] / real_tps[2026], 0)

# Google check: Google's own token count against its TPU fleet on the same benchmark
gc = T["google_check"]
q26 = EP["quarterly_2026"]
g_gw = {"pre": tri(rng, gc["pre_2024_tpu_gw"]["range"], N),
        2024: EP["by_year_vendor"]["2024"]["Google"]["facility_gw_ours"],
        2025: EP["by_year_vendor"]["2025"]["Google"]["facility_gw_ours"],
        "2026h1": q26["Q1"]["Google"]["facility_gw_ours"] + 0.5 * q26["Q2"]["Google"]["facility_gw_ours"]}
g_sh = {}
for y in (2024, 2025):
    rows = {n: v["facility_gw_ours"] for n, v in EP["by_year_product"][str(y)].items() if n.startswith("Google")}
    s = sum(rows.values())
    g_sh[y] = {}
    for n, v in rows.items():
        c = CLASS.get(n, "hopper")
        g_sh[y][c] = g_sh[y].get(c, 0.0) + v / s
g_bench = (g_gw["pre"] * 1000 * hop * pre_rate
           + g_gw[2024] * 1000 * (g_sh[2024].get("hopper", 0) * hop + g_sh[2024].get("blackwell", 0) * bwl)
           + g_gw[2025] * 1000 * (g_sh[2025].get("hopper", 0) * hop + g_sh[2025].get("blackwell", 0) * bwl)
           + g_gw["2026h1"] * 1000 * bwl) * 1e6                  # tokens/s; H1 2026 TPUs are mostly TPU v7 (Blackwell class)
g_used = tri(rng, gc["share_used_for_google_tokens"]["range"], N)
g_actual = gc["tokens_per_month"] / SEC_MONTH
g_real = g_actual / (g_bench * g_used)
ours_2026 = inf[2026] * load * work
google_check = {
    "google_tpu_fleet_gw_p50": r(np.median(g_gw["pre"]) + g_gw[2024] + g_gw[2025] + g_gw["2026h1"], 2),
    "google_actual_tokens_per_s": r(g_actual / 1e9, 2),
    "google_benchmark_tokens_per_s_bn": trip(g_bench / 1e9, 1),
    "google_tokens_per_installed_mw_m": r(g_actual / ((np.median(g_gw["pre"]) + g_gw[2024] + g_gw[2025] + g_gw["2026h1"]) * 1000) / 1e6, 3),
    "google_implied_use_factor": trip(g_real, 3),
    "our_2026_use_factor": trip(ours_2026, 3),
    "ratio_google_over_ours_p50": r(np.median(g_real) / np.median(ours_2026), 2),
    "note": "use factor = inference share x average load x workload factor. Google's is its token count over its TPU fleet's benchmark capacity (the part not rented out)."
}

# WP53: token balance. Demand starts at what the fleet serves in 2026 (today's use) and grows g a year; the fleet's
# most is its benchmark capacity at the larger of our use factor that year and Google's 2026 use factor (per draw).
# No new draws, so the other outputs do not move.
use_y = {y: inf[y] * load * work for y in YEARS}
max_tps = {y: cap_tps[y] * np.maximum(use_y[y], g_real) for y in YEARS}
TB_YEARS = [2027, 2028, 2029, 2030]
TB_G = [2.0, 3.0, 4.0, 5.0, 6.0]
token_balance = {
    "note": "WP53. Demand = tokens served in 2026 at today's use x g^(year - 2026). Most the fleet can serve = capacity at benchmark x max(our use factor that year, Google's 2026 use factor). Short when demand > most. Break-even growth = (most / 2026 tokens)^(1 / (year - 2026)).",
    "google_use_factor_p50": r(np.median(g_real), 3),
    "our_use_factor_p50": {str(y): r(np.median(use_y[y]), 3) for y in YEARS},
    "breakeven_growth_x_a_year": {str(y): trip((max_tps[y] / real_tps[2026]) ** (1.0 / (y - 2026)), 2) for y in TB_YEARS},
    "breakeven_growth_at_todays_use_x_a_year": {str(y): trip((real_tps[y] / real_tps[2026]) ** (1.0 / (y - 2026)), 2) for y in TB_YEARS},
    "p_short": {}, "demand_over_most_p50": {}, "use_factor_needed_p50": {}, "first_short_year_p50": {}}
for g in TB_G:
    k = "%.0fx" % g
    token_balance["p_short"][k], token_balance["demand_over_most_p50"][k], token_balance["use_factor_needed_p50"][k] = {}, {}, {}
    first = None
    for y in TB_YEARS:
        dem = real_tps[2026] * g ** (y - 2026)
        token_balance["p_short"][k][str(y)] = r(float((dem > max_tps[y]).mean()), 3)
        ratio = float(np.median(dem / max_tps[y]))
        token_balance["demand_over_most_p50"][k][str(y)] = r(ratio, 2)
        token_balance["use_factor_needed_p50"][k][str(y)] = r(np.median(dem / cap_tps[y]), 3)
        if first is None and ratio > 1:
            first = y
    token_balance["first_short_year_p50"][k] = first

# WP55: outside check of the fleet's capacity growth against Epoch AI's inference capacity of chips sold to date
# (IPI, GB300 equivalents). Epoch's quarterly additions are carried forward at a fitted growth a year from Q2 2026;
# the cumulative growth to Q2 2027 and Q2 2028 then replaces our growth from 2026 (our 2026 base kept).
EP = T["epoch_inference_capacity"]
cum = EP["cum_capacity_gb300e_m"]
qs = sorted(cum)
last_add = cum[qs[-1]] - cum[qs[-2]]


def epoch_growth(g_year, years=2):
    q, c, a, out = g_year ** 0.25, cum[qs[-1]], last_add, []
    for _ in range(years):
        s = 0.0
        for _ in range(4):
            a *= q
            s += a
        out.append((c + s) / c)
        c += s
    return out


ours_cap_growth = {y: cap_tps[y] / cap_tps[y - 1] for y in (2026, 2027, 2028)}
epoch_check = {
    "note": "WP55. Epoch: agentic inference capacity of AI chips sold to date, Q2 2025 to Q2 2026; our capacity at benchmark, year average. Cases carry Epoch's Q2 2026 additions forward at its fitted growth a year (inference 3.2x; compute trend 2.5x as a low case) and replace our capacity growth after 2026; the use factors and the 2026 tokens stay ours.",
    "epoch_growth_q2_2025_to_q2_2026": EP["growth_q2_2025_to_q2_2026"], "epoch_growth_ui90": EP["growth_ui90"],
    "epoch_additions_growth_q2_2025_to_q2_2026": EP["additions_growth_q2_2025_to_q2_2026"],
    "epoch_last_quarter_additions_gb300e_m": r(last_add, 3),
    "ours_capacity_growth_x": {str(y): trip(v, 2) for y, v in ours_cap_growth.items()},
    "ours_two_year_growth_2026_to_2028_p50": r(np.median(cap_tps[2028] / cap_tps[2026]), 2),
    "cases": {}}
for name, gy in (("inference_trend", EP["fitted_additions_growth_inference"]), ("compute_trend", EP["fitted_additions_growth_compute_trend"])):
    g27, g28 = epoch_growth(gy)
    most27 = cap_tps[2026] * g27 * np.maximum(use_y[2027], g_real)
    most28 = cap_tps[2026] * g27 * g28 * np.maximum(use_y[2028], g_real)
    case = {"additions_growth_x_a_year": gy, "capacity_growth_2027": r(g27, 2), "capacity_growth_2028": r(g28, 2),
            "two_year_growth_2026_to_2028": r(g27 * g28, 2),
            "breakeven_growth_x_a_year": {"2027": trip(most27 / real_tps[2026], 2), "2028": trip((most28 / real_tps[2026]) ** 0.5, 2)},
            "p_short": {}}
    for g in (4.0, 5.0, 6.0):
        case["p_short"]["%.0fx" % g] = {"2027": r(float((real_tps[2026] * g > most27).mean()), 3),
                                        "2028": r(float((real_tps[2026] * g ** 2 > most28).mean()), 3)}
    epoch_check["cases"][name] = case

# WP57: tokens and the money side of the call. The reconciliation (recon/out/recon.json) weights five power paths and
# four chip paths. Group the chip paths by the money side (money caps chips: low, ours; money is ample: money x 1.3,
# at capacity), keep the power weights and the weights inside each side, and give the chance that chips are the limit
# on each side, plus the money-ample weight at which that chance is one half. Scarce tokens (WP53, WP55) are how the
# money-ample worlds would come about: evidence for them, not their weight. No new draws.
RC = J("recon/out/recon.json")
RW = RC["blends"]["reconciled"]["weights"]
MX = RC["p_chips_bind_by_world"]
MX6 = RC.get("p_chips_bind_by_world_6dp") or MX      # WP111: weight the six-decimal run shares, then round once
SIDES = {"money_caps_chips": ["low", "ours"], "money_ample": ["money_x1_3", "at_capacity"]}
w_ample = sum(RW["chips"][k] for k in SIDES["money_ample"])
money_link = {
    "note": "WP57. Reconciled chance that chips are the limit, by money side (power weights and the weights inside each side kept); break-even = the money-ample weight at which that chance is one half. Base model = our power path. US chips = P50 of each chip path. Token rows: WP53 and WP55.",
    "weights": {"chips": RW["chips"], "money_ample": r(w_ample, 2)},
    "by_year": {}}
for y in ("2027", "2028", "2029", "2030"):
    side_p = {}
    for side, ks in SIDES.items():
        ws = sum(RW["chips"][k] for k in ks)
        side_p[side] = sum(RW["chips"][k] / ws * sum(RW["power"][pk] * MX6[y][pk][k] for pk in RW["power"]) for k in ks)
    blend = (1 - w_ample) * side_p["money_caps_chips"] + w_ample * side_p["money_ample"]
    d = side_p["money_caps_chips"] - side_p["money_ample"]
    money_link["by_year"][y] = {
        "p_chips_limit_reconciled": r(blend, 3),
        "p_chips_limit_reconciled_check": RC["blends"]["reconciled"]["p_chips_bind"][y],
        "p_chips_limit_money_caps_chips": r(side_p["money_caps_chips"], 3),
        "p_chips_limit_money_ample": r(side_p["money_ample"], 3),
        "money_ample_weight_for_one_half": (r((side_p["money_caps_chips"] - 0.5) / d, 2)
                                            if d > 0 and side_p["money_ample"] < 0.5 < side_p["money_caps_chips"] else None),
        "p_chips_limit_base_model_by_chip_path": {k: MX[y]["ours"][k] for k in RW["chips"]},
        "us_chips_gw_p50_by_chip_path": {k: RC["worlds"]["paths"]["chip_us_p50"][k][int(y) - 2026] for k in RW["chips"]}}
money_link["tokens_2028"] = {
    "breakeven_growth_x_a_year_p50": token_balance["breakeven_growth_x_a_year"]["2028"][1],
    "p_short_base": {k: token_balance["p_short"][k]["2028"] for k in ("4x", "5x", "6x")},
    "p_short_at_4x_epoch_trends": [epoch_check["cases"]["compute_trend"]["p_short"]["4x"]["2028"],
                                   epoch_check["cases"]["inference_trend"]["p_short"]["4x"]["2028"]]}
money_link["money_vs_physical_2028"] = {
    "money_ceiling_global_gw_p50": CI["money_2028"]["ceiling_gw_p10_p50_p90"][1],
    "physical_ceiling_global_gw_p50": CI["capacity_2028"]["ceiling_gw_p10_p50_p90"][1],
    "p_money_below_physical": CI["money_2028"]["p_money_below_capacity"]}
money_link["nvidia_rent_2028_b_by_world"] = {w: v["by_link_p50_b"]["nvidia"]["2028"] for w, v in _rent["worlds"]["worlds"].items()}
assert abs(money_link["by_year"]["2028"]["p_chips_limit_reconciled"] - RC["blends"]["reconciled"]["p_chips_bind"]["2028"]) < 0.002

# Demand growth checks (annualized)
D = T["demand"]
ga = D["google_all_surfaces_per_month"]
oa = D["openai_api_per_minute"]
demand = {
    "google_all_surfaces_2025_05_to_2026_05": r(ga[2]["tokens"] / ga[1]["tokens"], 1),
    "google_all_surfaces_2024_06_to_2025_05": r(ga[1]["tokens"] / ga[0]["tokens"], 0),
    "google_all_surfaces_latest_quadrillion_per_month": r(ga[2]["tokens"] / 1e15, 1),
    "google_api_yoy_2026_10": D["google_api_per_minute"][1]["yoy"],
    "google_api_qoq_annualized": r(D["google_api_per_minute"][1]["qoq"] ** 4, 1),
    "google_api_quadrillion_per_month_2026_10": r(D["google_api_per_minute"][1]["tokens"] * 60 * 24 * 30.44 / 1e15, 2),
    "openai_api_annualized_2025_10_to_2026_03": r((oa[1]["tokens"] / oa[0]["tokens"]) ** (12.0 / 5.0), 1),
    "openai_api_quadrillion_per_month_2026_03": r(oa[1]["tokens"] * 60 * 24 * 30.44 / 1e15, 2),
    "microsoft_qoq_annualized": r(D["microsoft_token_volume_qoq"]["value"] ** 4, 1),
    "openrouter_paid_tokens_jan_to_nov_2026": OR["growth_jan5_to_nov23"]["paid_tokens"],
    # WP52: ByteDance (China, outside our basis), a check on the growth rate only
    "bytedance_doubao_yoy_2026_12": D["bytedance_doubao_per_day"]["yoy"],
    "bytedance_doubao_quadrillion_per_month_2026_12": r(D["bytedance_doubao_per_day"]["tokens"] * 30.44 / 1e15, 1),
}

# ------------------------------------------------------------------------------------------------------------------
# Checks: the chain, scaled to the vendors' 2027 plan, against the workstreams that count at the plan
# ------------------------------------------------------------------------------------------------------------------
PLAN27 = P27["plan_2027"]["total"]["facility_gw_p10_p50_p90"][1]
k27 = PLAN27 / gw_total[2027]
n3_2026_yield = logic_by_node[2027].get("N3", 0.0) * YIELD_GAIN_N3 + logic_by_node[2027].get("N2", 0.0)
checks = {
    "scale_to_plan_2027": r(k27, 3),
    "units_m": {"chain_at_plan": kr(units_total[2027] * k27, 2), "ws2_plan": P27["plan_2027"]["total"]["units_m_p10_p50_p90"][1]},
    "hbm_content_eb": {"chain_at_plan": kr(hbm_content[2027] * k27, 2), "ws3_plan": HB["need_2027"]["accelerator_content_eb_p10_p50_p90"][1]},
    "logic_n3_n2_need_k_at_2026_yields_calibrated": {"chain_at_plan": kr(n3_2026_yield / (1 - ATTACH) * KCAL * k27, 0),
                                                      "ws4b_plan": r(LB["plan_2027"]["n3_need_calibrated_k_p10_p50_p90"][1] + LB["plan_2027"]["n2_need_trackers_k_p10_p50_p90"][1], 0)},
    "cowos_need_k": {"chain_at_plan": r(cowos_need[2027] * k27, 0), "ws2_plan": P27["plan_2027"]["total"]["cowos_need_k_wafers_p10_p50_p90"][1],
                     "note": "same kW per wafer by construction"},
    "gw_by_vendor_sums_to_chip_count": {str(y): [r(sum(unr(v) for v in gw_by_vendor[y].values()), 1), r(gw_total[y], 1)] for y in YEARS},
}
for k in ("units_m", "hbm_content_eb", "logic_n3_n2_need_k_at_2026_yields_calibrated"):
    a_, b_ = list(checks[k].values())[:2]
    checks[k]["chain_over_workstream"] = r(unr(a_) / b_, 3)
checks["epoch_measured_2026"] = epoch_measured_2026

# ------------------------------------------------------------------------------------------------------------------
# Output
# ------------------------------------------------------------------------------------------------------------------
wafers = {}
for y in YEARS:
    row = {"accelerator_logic_dies_k": r(logic_total[y], 0), "by_node_k": logic_by_node[y]}
    row["n3_n2_need_with_hosts_switches_nics_k"] = r(logic_need_with_attach[y], 0)
    row["n3_n2_need_calibrated_ws4b_k"] = r(logic_need_cal[y], 0)
    if y in ai_supply:
        row["tsmc_ai_n3_n2_supply_k"] = r(ai_supply[y], 0)
        row["logic_use_of_ai_supply"] = r(logic_need_cal[y] / ai_supply[y], 2)
    if y == 2025:
        row["tsmc_ai_n3_starts_2025_k"] = r(ai_starts[2025]["N3"], 0)
        row["_note_2025"] = "2025 AI starts on N3 (15% of N3) were mostly for 2026 chips; 2025's accelerators were on N4 and N5"
    if y in n3_cap:
        row["tsmc_n3_all_k"] = n3_cap[y][1]
        row["tsmc_n2_all_k"] = n2_cap[y][1]
    if y in cowos_cap:
        c = cowos_cap[y]
        row["cowos_capacity_k"] = {"tsmc": [r(v, 0) for v in c["tsmc"]], "emib": [r(v, 0) for v in c["emib"]], "label": c["label"]}
        if "industry_p50" in c:
            row["cowos_capacity_k"]["industry_p50"] = r(c["industry_p50"], 0)
    if y in cowos_for_acc:
        row["cowos_for_accelerators_k"] = r(cowos_for_acc[y], 0)
    if y in cowos_need:
        row["cowos_needed_at_chip_count_k"] = r(cowos_need[y], 0)
        row["kw_per_cowos_wafer"] = r(kw_per_cowos[y], 1)
    row["dram_k_wpm_year_end"] = dram_end[y]
    if y in dram_eff:
        row["dram_wafers_m_per_year"] = r(dram_eff[y][1] * 12 / 1000.0, 1)
    row["hbm_k_wpm"] = hbm_wpm[y]
    row["hbm_wafers_m_per_year"] = r(hbm_wpm[y][1] * 12 / 1000.0, 2)
    row["hbm_share_of_dram_wafers"] = r(hbm_wpm[y][1] / dram_end[y][1], 3)
    if nand_index.get(y) is not None:
        row["nand_bit_supply_index_2026_1"] = nand_index[y]
    wafers[str(y)] = row

chips = {}
for y in YEARS:
    row = {"units_m": r(units_total[y], 2), "units_by_vendor_m": units_by_vendor[y],
           "units_by_vendor_m_6dp": units_by_vendor_6dp[y], "gw_by_vendor": gw_by_vendor[y],
           "facility_gw": r(gw_total[y], 1), "hbm_in_chips_eb": r(hbm_content[y], 2), "hbm_made_eb": hbm_made[y],
           "chips_per_logic_wafer": r(units_total[y] * 1000.0 / logic_total[y], 1),
           "hbm_gb_per_chip": r(hbm_content[y] * 1000.0 / units_total[y], 0)}
    if y in cowos_need:
        row["chips_per_cowos_wafer"] = r(units_total[y] * 1000.0 / cowos_need[y], 1)
    if y in gb_per_hbm_wafer:
        row["gb_per_hbm_wafer"] = r(gb_per_hbm_wafer[y], 0)
    if y >= 2027:
        row["hbm_shipment_basis_eb"] = r(hbm_content[y] * hbm_ship_factor_2027, 2)
    chips[str(y)] = row
chips["2025"]["china_units_m"] = r(china_units[2025], 2)
chips["2026"]["china_units_m"] = r(china_units[2026], 2)
chips["2026"]["epoch_count_scale"] = r(EPOCH_SCALE_2026, 3)

out = {
    "_about": "WP31 (2026-12-18): the chip chain, wafers to tokens, 2025-2030, on the model's basis (facility GW = chip TDP x 1.9; non-China vendors unless marked). Triples are [P10, P50, P90]. Steps 1-7 read the workstream outputs; step 8 draws the token inputs and the fleet. See chain/build_chain.py.",
    "basis": {"seed": SEED, "draws": N, "inputs": "chain/inputs/chain_inputs.json", "gap_model": "model/results/gap_results_v4.json (v4.11)",
              "units_2026": "Epoch's 2026 count by product scaled to the model's 29.7 GW (x%.3f)" % EPOCH_SCALE_2026,
              "units_2027_2030": "platform GW (2027: mean of the money split and the after-caps split; 2028-2030: money split) x WS15 product mix / (1.9 x TDP)",
              "platform_share": {str(y): {k: r(v, 3) for k, v in plat_share[y].items()} for y in plat_share}},
    "step1_wafers": wafers,
    "step2_growth_by_supplier": {k: {"values": {str(a): b for a, b in v["values"].items()}, "growth": v["growth"], "label": v["label"]} for k, v in growth_tab.items()},
    "step3_chips_and_hbm": chips,
    "step4_revenue_b": rev,
    "step5_reconciliation": recon,
    "step4_check_revenue_per_package": rev_per_pkg,
    "step6_gw": gw_tab,
    "step7_power": {"by_year": power_tab, "grid_by_region": regions, "non_us_destinations_2026h1": dest},
    "step8_tokens": {"reference": T["_note"], "results": tokens, "google_check": google_check, "demand_checks": demand,
                     "token_balance": token_balance, "epoch_check": epoch_check, "money_link": money_link},
    "checks": checks,
}
os.makedirs(os.path.join(ROOT, "chain", "out"), exist_ok=True)
with open(os.path.join(ROOT, "chain", "out", "chain.json"), "w", encoding="utf-8") as fh:
    json.dump(out, fh, indent=1)
    fh.write("\n")


# Markdown summary
def fm(x, nd=1):
    if x is None:
        return "-"
    if isinstance(x, (list, tuple)):
        return "%s (%s-%s)" % (fm(x[1], nd), fm(x[0], nd), fm(x[2], nd))
    x = r(x, nd)
    if nd == 0:
        return "{:,.0f}".format(x)
    return "{:,.{}f}".format(x, nd)


def pct(x):
    return "-" if x is None else pc(x)


def pcs(raw, store):
    """WP110: a share shown from its raw value. When its three-decimal store sits
    on a rounding edge (0.245), it shows one decimal (24.5%), as the doc's rule says."""
    nd = 1 if abs(Decimal(repr(float(store))) * 100) % 1 == Decimal("0.5") else 0
    return "%s%%" % hq(Decimal(repr(float(raw))) * 100, Decimal(1).scaleb(-nd))


L = ["# Chip chain, wafers to tokens, 2025-2030 (WP31)", "",
     "Model basis: facility GW = chip TDP x 1.9 (WS15); non-China vendors unless marked; P50 unless marked, ranges are P10-P90.",
     "2025 and 2026 are for reference. Written by chain/build_chain.py; the numbers in the doc section come from here.", ""]
hdr = "| | " + " | ".join(str(y) for y in YEARS) + " |"
sep = "|---|" + "---:|" * len(YEARS)


def row(label, vals):
    return "| " + label + " | " + " | ".join(vals) + " |"


def by_year(fn):
    return [fn(y) for y in YEARS]


# Step 1
L += ["## 1. Wafers (thousand 300 mm wafers in the year, unless marked)", "", hdr, sep]
L.append(row("Logic: accelerator dies, all nodes", by_year(lambda y: fm(logic_total[y], 0))))
L.append(row("... on N4 and N5", by_year(lambda y: fm(logic_by_node[y].get("N4", 0) + logic_by_node[y].get("N5", 0), 0))))
L.append(row("... on N3 and N2", by_year(lambda y: fm(n3n2_dies[y], 0))))
L.append(row("Logic: N3/N2 need with host CPUs, switches and NICs, calibrated to 2026 starts (WS4b)",
             by_year(lambda y: fm(logic_need_cal[y], 0) if y >= 2026 else "-")))
L.append(row("Logic: TSMC N3/N2 starts for AI chips (supply)", by_year(lambda y: fm(ai_supply[y], 0) if y in ai_supply else "-")))
L.append(row("Logic: share of that supply used", by_year(lambda y: pct(logic_need_cal[y] / ai_supply[y]) if y in ai_supply else "-")))
L.append(row("Packaging: CoWoS-class wafers needed", by_year(lambda y: fm(cowos_need[y], 0) if y in cowos_need else "-")))
L.append(row("Packaging: TSMC CoWoS capacity", by_year(lambda y: fm(cowos_cap[y]["tsmc"][1], 0) if y in cowos_cap else "-")))
L.append(row("Packaging: Intel EMIB-T (CoWoS-equivalent)", by_year(lambda y: fm(cowos_cap[y]["emib"][1], 0) if (y in cowos_cap and cowos_cap[y]["emib"][1]) else "-")))
L.append(row("Packaging: share of the capacity for accelerators used", by_year(lambda y: pct(cowos_need[y] / cowos_for_acc[y]) if y in cowos_for_acc else "-")))
L.append(row("Memory: DRAM wafers a month at year end (k)", by_year(lambda y: fm(dram_end[y][1], 0))))
L.append(row("Memory: HBM wafers a month (k)", by_year(lambda y: fm(hbm_wpm[y][1], 0))))
L.append(row("Memory: HBM wafers in the year (millions)", by_year(lambda y: fm(hbm_wpm[y][1] * 12 / 1000.0, 1))))
L.append(row("Memory: HBM share of DRAM wafers", by_year(lambda y: pcs(hbm_wpm[y][1] / dram_end[y][1], wafers[str(y)]["hbm_share_of_dram_wafers"]))))
L.append(row("Memory: NAND bit supply (2026 = 1)", by_year(lambda y: fm(nand_index.get(y), 2) if nand_index.get(y) else "-")))

# Step 2
L += ["", "## 2. Growth by supplier (x the year before, P50)", "", "| | " + " | ".join(str(y) for y in YEARS[1:]) + " |",
      "|---|" + "---:|" * (len(YEARS) - 1)]
for k, v in growth_tab.items():
    L.append(row(k, [fm(v["growth"].get(str(y)), 2) if v["growth"].get(str(y)) else "-" for y in YEARS[1:]]))

# Step 3
L += ["", "## 3. Chips and HBM", "", hdr, sep]
L.append(row("Accelerator packages (millions)", by_year(lambda y: fm(units_total[y], 1))))
for v in ("Nvidia", "Google", "Amazon", "Other ASICs", "AMD"):
    L.append(row("... " + v, by_year(lambda y: fm(units_by_vendor[y].get(v), 2) if units_by_vendor[y].get(v) else "-")))
L.append(row("China domestic chips, not in the totals (millions)", by_year(lambda y: fm(chips[str(y)].get("china_units_m"), 2) if chips[str(y)].get("china_units_m") else "-")))
L.append(row("Facility kW per package", by_year(lambda y: fm(gw_total[y] / units_total[y], 2))))
L.append(row("Packages per logic wafer", by_year(lambda y: fm(units_total[y] * 1000.0 / logic_total[y], 1))))
L.append(row("Packages per CoWoS-class wafer", by_year(lambda y: fm(units_total[y] * 1000.0 / cowos_need[y], 1) if y in cowos_need else "-")))
L.append(row("HBM per package (GB)", by_year(lambda y: fm(hbm_content[y] * 1000.0 / units_total[y], 0))))
L.append(row("HBM in the chips shipped (EB)", by_year(lambda y: fm(hbm_content[y], 2))))
L.append(row("HBM need with yield, spares and channel stock (EB)", by_year(lambda y: fm(hbm_content[y] * hbm_ship_factor_2027, 2) if y >= 2027 else "-")))
L.append(row("HBM made, 2029-2030 sold (EB)", by_year(lambda y: fm(hbm_made[y][1], 2))))
L.append(row("GB of HBM per HBM wafer", by_year(lambda y: fm(gb_per_hbm_wafer[y], 0) if y in gb_per_hbm_wafer else "-")))

# Step 4
L += ["", "## 4. AI revenue by vendor ($B, calendar years)", "", hdr, sep]
for name, d in rev.items():
    L.append(row(name, by_year(lambda y: fm(d.get(str(y), {}).get("value"), 0) if d.get(str(y), {}).get("value") is not None else "-")))
L.append(row("Nvidia: what buyers fund", by_year(lambda y: fm(recon["2026"]["nvidia_funded_b"], 0) if y == 2026 else
                                            (fm(rev["Nvidia data center"][str(y)]["funded"][1], 0) if (str(y) in rev["Nvidia data center"] and rev["Nvidia data center"][str(y)].get("funded")) else "-"))))
L.append(row("All AI IT spend buyers fund", by_year(lambda y: fm(ai_it_funded[y][1], 0) if y in ai_it_funded else "-")))
L.append(row("Nvidia revenue per package (k$)", ["%s" % fm(rev_per_pkg["nvidia_k_usd"]["2025"], 0), fm(rev_per_pkg["nvidia_k_usd"]["2026"], 0),
                                                 fm(rev_per_pkg["nvidia_k_usd"]["2027_funded"], 0), fm(rev_per_pkg["nvidia_k_usd"]["2028_funded"], 0), "-", "-"]))

# Step 5
L += ["", "## 5. Reconciliation ($B and GW)", "", "| | " + " | ".join(str(y) for y in YEARS[1:]) + " |", "|---|" + "---:|" * (len(YEARS) - 1)]
L.append(row("AI IT spend buyers fund ($B)", [fm(ai_it_funded[y][1], 0) for y in YEARS[1:]]))
L.append(row("AI IT spend the vendor outlooks need ($B)", ["-", fm(recon["2027"]["spend_needed_if_nvidia_outlook_met_b"][1], 0),
                                                         fm(recon["2028"]["spend_needed_if_nvidia_outlook_met_b"][1], 0), "-", "-"]))
L.append(row("AI IT spend the tightest physical link could take ($B)", ["-"] + [fm(recon[str(y)].get("spend_physical_ceiling_could_absorb_b"), 0) for y in YEARS[2:]]))
L.append(row("Nvidia outlook / what buyers fund", [fm(recon["2026"]["nvidia_booked_over_funded"][1], 2) + " (booked)",
                                                  fm(recon["2027"]["nvidia_outlook_over_funded"][1], 2), fm(recon["2028"]["nvidia_outlook_over_funded"][1], 2),
                                                  fm(recon["2029"]["nvidia_street_fy2030_dc_over_funded_2029"], 2) + " (thin)", "-"]))
L.append(row("GW the model ships", [fm(CHIP_GLOBAL[y][1], 1) for y in YEARS[1:]]))
L.append(row("GW buyers fund (money ceiling)", [fm(money_gw[y], 1) for y in YEARS[1:]]))
L.append(row("GW the tightest physical link allows", ["-"] + [fm(phys_gw[y], 1) for y in YEARS[2:]]))
L.append(row("GW if Nvidia's outlook is met", ["-", fm(recon["2027"]["money_gw_if_nvidia_outlook_met"][1], 1), fm(recon["2028"]["money_gw_if_nvidia_outlook_met"][1], 1), "-", "-"]))
L += ["", "2027 by vendor:", "", "| Vendor | GW booked in wafers and packaging | GW the outlook needs | GW buyers fund | GW the model ships | Outlook $B | Funded $B |",
      "|---|---:|---:|---:|---:|---:|---:|"]
b7 = by_vendor_2027
L.append("| Nvidia | %s | %s | %s | %s | %s | %s |" % (fm(b7["Nvidia"]["plan_gw"], 1), fm(b7["Nvidia"]["outlook_needs_gw"], 1), fm(b7["Nvidia"]["funded_gw"], 1),
                                                     fm(b7["Nvidia"]["model_ships_gw"], 1), fm(b7["Nvidia"]["outlook_b"], 0), fm(b7["Nvidia"]["funded_b"], 0)))
c7 = b7["Custom chips (Google, Amazon, Meta, Microsoft, OpenAI)"]
L.append("| Custom chips | %s | - | %s | %s | Broadcom %s (XPUs %s) | %s of custom spend at Broadcom's buyers (XPU share %s) |"
         % (fm(c7["plan_gw"], 1), fm(c7["funded_gw"], 1), fm(c7["model_ships_gw"], 1), fm(c7["broadcom_ai_b"], 0), fm(c7["broadcom_xpu_b"], 0),
            fm(c7["custom_spend_of_buyers_broadcom_serves_b"], 0), pct(c7["xpu_share_of_served_spend"][1])))
a7 = b7["AMD"]
L.append("| AMD | %s | - | %s | %s | %s | %s AMD cluster spend (GPU share %s) |" % (fm(a7["plan_gw"], 1), fm(a7["funded_gw"], 1), fm(a7["model_ships_gw"], 1),
                                                                                    fm(a7["outlook_b"], 0), fm(a7["funded_cluster_b"], 0), pct(a7["gpu_share_of_funded_cluster"][1])))

# Step 6
L += ["", "## 6. GW to power the chips (facility GW)", "", hdr, sep]
L.append(row("Global AI chips shipped", [fm(gw_tab["2025"]["chip_global_epoch"], 1)] + [fm(CHIP_GLOBAL[y], 1) for y in YEARS[1:]]))
for k, lab in (("nvidia", "... Nvidia"), ("custom", "... custom chips"), ("amd", "... AMD")):
    L.append(row(lab, by_year(lambda y: fm(gw_tab[str(y)]["by_platform_p50"].get(k), 1))))
L.append(row("US share", [pct(gw_tab["2025"]["us_share_power_ex_china_domestic"])] + [pct(gw_tab[str(y)]["us_share"][1]) for y in YEARS[1:]]))
L.append(row("US chips", [fm(gw_tab["2025"]["chip_us"], 1)] + [fm(BASE[y]["chip_us"][1], 1) for y in YEARS[1:]]))
L.append(row("Chips outside the US", by_year(lambda y: fm(gw_tab[str(y)]["non_us_p50"], 1))))
L.append(row("China domestic chips (not above)", [fm(china_gw[2025], 1), fm(china_gw[2026], 1), "-", "-", "-", "-"]))

# Step 7
L += ["", "## 7. Where and when the US power is ready (facility GW switched on in the year)", "", hdr, sep]
L.append(row("US data-center power switched on", [fm(IN["ref_2025"]["us_power_added_gw"]["value"], 1)] + [fm(BASE[y]["total_on"][1], 1) for y in YEARS[1:]]))
L.append(row("... grid", ["-"] + [fm(BASE[y]["grid"][1], 1) for y in YEARS[1:]]))
L.append(row("... on site", ["-"] + [fm(BASE[y]["btm_load"][1], 1) for y in YEARS[1:]]))
for reg in regions:
    L.append(row("... grid: " + reg, ["-"] + [fm(regions[reg][str(y)][1], 1) for y in YEARS[1:]]))
L.append(row("Power ready for AI chips (with reused halls)", ["-"] + [fm(BASE[y]["power_ai"][1], 1) for y in YEARS[1:]]))
L.append(row("US chips that need power", [fm(gw_tab["2025"]["chip_us"], 1)] + [fm(BASE[y]["chip_us"][1], 1) for y in YEARS[1:]]))
L.append(row("Chips less power", ["-"] + [fm(BASE[y]["gap"][1], 1) for y in YEARS[1:]]))
L.append(row("P(chips are the limit)", ["-"] + [fm(BASE[y]["p_chips_bind"], 2) for y in YEARS[1:]]))
L.append(row("Chips waiting for power, year end", ["-"] + [fm(BASE[y]["idle_chips_end"][1], 1) for y in YEARS[1:]]))
L.append(row("Power waiting for chips, year end", ["-"] + [fm(BASE[y]["idle_power_end"][1], 1) for y in YEARS[1:]]))

# Step 8
L += ["", "## 8. Tokens the fleet can make", "", hdr, sep]
L.append(row("AI chips in service, facility GW (year average)", by_year(lambda y: fm(tokens["fleet_in_service_gw"][str(y)][1], 1))))
L.append(row("Tokens a second per MW, fleet average (millions)", by_year(lambda y: fm(tokens["tokens_per_s_per_mw_fleet_m"][str(y)][1], 2))))
L.append(row("Tokens a second per MW, the year's new chips (millions)", by_year(lambda y: fm(tokens["vintage_tokens_per_s_per_mw_m"][str(y)][1], 1))))
L.append(row("Capacity at benchmark, quadrillion a month", by_year(lambda y: fm(tokens["capacity_quadrillion_per_month"][str(y)], 0))))
L.append(row("At today's use, quadrillion a month", by_year(lambda y: fm(tokens["realized_quadrillion_per_month"][str(y)], 1 if y <= 2026 else 0))))
L.append(row("Growth at today's use (x a year)", ["-"] + [fm(tokens["growth_realized"][str(y)], 2) for y in YEARS[1:]]))
for k, lab in (("fleet_mw", "... from more MW"), ("tokens_per_mw", "... from more tokens per MW"), ("inference_share", "... from a higher inference share")):
    L.append(row(lab, ["-"] + [fm(tokens["growth_parts_p50"][str(y)][k], 2) for y in YEARS[1:]]))
L += ["", "Google check: Google's 3.2 quadrillion tokens a month (May 2026) over its own TPU fleet gives a use factor of %s; our 2026 draw is %s (Google / ours = %s)."
      % (fm(google_check["google_implied_use_factor"], 3), fm(google_check["our_2026_use_factor"], 3), google_check["ratio_google_over_ours_p50"]),
      "Demand growth (x a year): Google all surfaces %s (May 2025 to May 2026); Google API %s (Oct 2026, year on year); OpenAI API about %s (annualized, Oct 2025 to Mar 2026); Microsoft about %s (annualized); OpenRouter paid tokens %sx (Jan to Nov 2026); ByteDance Doubao about %s (Dec 2026, year on year; about %s quadrillion a month; China, outside our basis)."
      % (demand["google_all_surfaces_2025_05_to_2026_05"], demand["google_api_yoy_2026_10"], demand["openai_api_annualized_2025_10_to_2026_03"],
         demand["microsoft_qoq_annualized"], demand["openrouter_paid_tokens_jan_to_nov_2026"],
         demand["bytedance_doubao_yoy_2026_12"], demand["bytedance_doubao_quadrillion_per_month_2026_12"]),
      "Token balance (WP53): demand growth the fleet can absorb even at Google's use factor (%s), x a year from 2026, P50 (P10-P90): to 2027 %s (%s-%s), to 2028 %s (%s-%s), to 2029 %s (%s-%s), to 2030 %s (%s-%s). First year demand passes that most, at P50: %s."
      % (token_balance["google_use_factor_p50"],
         *[v for y in TB_YEARS for v in (token_balance["breakeven_growth_x_a_year"][str(y)][1], token_balance["breakeven_growth_x_a_year"][str(y)][0], token_balance["breakeven_growth_x_a_year"][str(y)][2])],
         "; ".join("%s a year: %s (P(short) that year %s)" % (k, v if v else "not by 2030", token_balance["p_short"][k][str(v)] if v else "-")
                   for k, v in token_balance["first_short_year_p50"].items())),
      "Outside check (WP55, Epoch AI): inference capacity of chips sold to date grew %s (%s-%s) from Q2 2025 to Q2 2026; ours grows %s (%s-%s) from 2025 to 2026 and %s from 2026 to 2028. With Epoch's additions carried forward at 3.2x a year, capacity grows %s to 2027 and %s to 2028 (two years %s); break-even growth to 2027 %s, to 2028 %s. At 2.5x a year (compute trend): two years %s; break-even to 2027 %s, to 2028 %s; P(short) in 2028 at 4x a year %s."
      % (epoch_check["epoch_growth_q2_2025_to_q2_2026"], epoch_check["epoch_growth_ui90"][0], epoch_check["epoch_growth_ui90"][1],
         epoch_check["ours_capacity_growth_x"]["2026"][1], epoch_check["ours_capacity_growth_x"]["2026"][0], epoch_check["ours_capacity_growth_x"]["2026"][2],
         epoch_check["ours_two_year_growth_2026_to_2028_p50"],
         epoch_check["cases"]["inference_trend"]["capacity_growth_2027"], epoch_check["cases"]["inference_trend"]["capacity_growth_2028"],
         epoch_check["cases"]["inference_trend"]["two_year_growth_2026_to_2028"],
         epoch_check["cases"]["inference_trend"]["breakeven_growth_x_a_year"]["2027"][1], epoch_check["cases"]["inference_trend"]["breakeven_growth_x_a_year"]["2028"][1],
         epoch_check["cases"]["compute_trend"]["two_year_growth_2026_to_2028"],
         epoch_check["cases"]["compute_trend"]["breakeven_growth_x_a_year"]["2027"][1], epoch_check["cases"]["compute_trend"]["breakeven_growth_x_a_year"]["2028"][1],
         epoch_check["cases"]["compute_trend"]["p_short"]["4x"]["2028"]),
      "Measured share (WP56, Epoch AI chip sales): %s of Epoch's 2026 count of non-China chip power is measured (%s of %s GW); the rest is our fill. Nvidia, Q1-Q3 measured: our Q4 fill adds %s in chip value on Q3, against about %s implied by the fiscal Q4 guide (short by %s GW of chip power). Google, Q1-Q2 measured: our H2 TPU value is %sx H1, against %s-%sx for Broadcom's XPU revenue (short by %s-%s GW). AMD: MI450 units 50%% above our fill add %s GW. At the guides, Epoch's count gives %s-%s GW of facility power; ours is %s (%s-%s)."
      % ("%d%%" % hround(epoch_measured_2026["share_measured"] * 100), epoch_measured_2026["chip_gw_measured"],
         r(epoch_measured_2026["chip_gw_measured"] + epoch_measured_2026["chip_gw_filled"], 2),
         "%+d%%" % hround((epoch_measured_2026["nvidia_guide"]["fill_value_q4_over_q3"] - 1) * 100),
         "%+d%%" % hround((epoch_measured_2026["nvidia_guide"]["calendar_q4_over_q3_implied"] - 1) * 100),
         epoch_measured_2026["nvidia_guide"]["chip_gw_short_of_guide"],
         epoch_measured_2026["google_vs_broadcom"]["fill_value_h2_over_h1"],
         epoch_measured_2026["google_vs_broadcom"]["cases"]["even_split"]["xpu_h2_over_h1"],
         epoch_measured_2026["google_vs_broadcom"]["cases"]["steady_growth"]["xpu_h2_over_h1"],
         *epoch_measured_2026["google_vs_broadcom"]["chip_gw_short_of_xpu_growth"],
         epoch_measured_2026["amd_sensitivity"]["chip_gw_if_mi450_units_higher"],
         *epoch_measured_2026["facility_gw"]["epoch_filled_at_guides"],
         CHIP_GLOBAL[2026][1], CHIP_GLOBAL[2026][0], CHIP_GLOBAL[2026][2]),
      "Tokens and money (WP57, reconciliation weights): chips are the limit in 2028 in %s of reconciled runs; %s if money caps chips, %s if money is ample (US chips %s GW at our money, %s-%s GW when ample). The money-ample weight (%s now) must pass %s for power to be the likelier 2028 limit (2029: %s; 2030: %s). 2027: %s if money caps chips, %s if ample. Base model, 2028: chips the limit in %s at our money, %s at money x 1.3, %s at capacity. Token demand outgrows the fleet in 2028 above %sx a year (P50); P(short) in 2028 at 4x, 5x and 6x a year: %s, %s, %s (4x on Epoch's trends: %s-%s)."
      % tuple([pc(money_link["by_year"]["2028"][k]) for k in ("p_chips_limit_reconciled", "p_chips_limit_money_caps_chips", "p_chips_limit_money_ample")]
              + [money_link["by_year"]["2028"]["us_chips_gw_p50_by_chip_path"][k] for k in ("ours", "money_x1_3", "at_capacity")]
              + [pc(money_link["weights"]["money_ample"])]
              + [pc(money_link["by_year"][y]["money_ample_weight_for_one_half"]) if money_link["by_year"][y]["money_ample_weight_for_one_half"] is not None else "none in 0-100%" for y in ("2028", "2029", "2030")]
              + [pc(money_link["by_year"]["2027"][k]) for k in ("p_chips_limit_money_caps_chips", "p_chips_limit_money_ample")]
              + ["%.1f%%" % (money_link["by_year"]["2028"]["p_chips_limit_base_model_by_chip_path"][k] * 100) for k in ("ours", "money_x1_3", "at_capacity")]
              + [money_link["tokens_2028"]["breakeven_growth_x_a_year_p50"]]
              + [pc(money_link["tokens_2028"]["p_short_base"][k]) for k in ("4x", "5x", "6x")]
              + [pc(v) for v in sorted(money_link["tokens_2028"]["p_short_at_4x_epoch_trends"])]),
      "Money against the physical ceiling, 2028 (WP57): the money ceiling is %s GW of global chips (P50) against a physical ceiling of %s GW, and below it in %s of draws. Nvidia's 2028 rent by world ($B, P50): %s."
      % (money_link["money_vs_physical_2028"]["money_ceiling_global_gw_p50"], money_link["money_vs_physical_2028"]["physical_ceiling_global_gw_p50"],
         pc(money_link["money_vs_physical_2028"]["p_money_below_physical"]),
         "; ".join("%s %s" % (w, v) for w, v in money_link["nvidia_rent_2028_b_by_world"].items())), ""]
with open(os.path.join(ROOT, "chain", "out", "chain_table.md"), "w", encoding="utf-8") as fh:
    fh.write("\n".join(L) + "\n")

print("units (M):", {y: r(units_total[y], 2) for y in YEARS})
print("facility GW:", {y: r(gw_total[y], 1) for y in YEARS})
print("logic dies (k):", {y: r(logic_total[y], 0) for y in YEARS})
print("CoWoS need (k):", {y: r(v, 0) for y, v in cowos_need.items()})
print("HBM in chips (EB):", {y: r(hbm_content[y], 2) for y in YEARS})
print("tokens realized (Q/month):", tokens["realized_quadrillion_per_month"])
print("growth realized:", tokens["growth_realized"])
print("google check:", google_check)
print("checks:", json.dumps(checks))
