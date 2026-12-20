#!/usr/bin/env python3
"""WS3: HBM supply by maker vs the HBM that the WS2 accelerator plan needs.

Usage:
  python3 -I build_hbm.py PLAN_2027_JSON HBM_INPUTS_JSON OUT_JSON
    PLAN_2027_JSON   supply/accelerators/out/plan_2027.json (WS2 output)
    HBM_INPUTS_JSON  supply/hbm/inputs/hbm_inputs.json
    OUT_JSON         supply/hbm/out/hbm_balance.json

Steps:
  1. 2026 output of the three makers (EB) from two anchors: SemiAnalysis demand
     arithmetic and the TrendForce HBM share of DRAM bits.
  2. 2026 bridge: HBM inside the accelerators that WS2 counts -> maker shipments.
     The part we cannot explain is the residual.
  3. 2027 supply by maker = 2026 share x wafer growth x change in good bits per wafer.
  4. 2027 need on a shipment basis, the balance and P(short).
  5. Three responses to a shortfall: keep the spec (pro rata), move to 8-Hi stacks,
     serve Nvidia first.
  6. HBM per facility kW by product, prices, and HBM cost per facility GW.
  7. 2028: does HBM cap the build?

EB = exabyte = 1e9 GB. GB per kW = 1e3 x EB per GW. $B = EB x $/GB.
"""
import json
import math
import sys

import numpy as np
import os as _os, sys as _sys  # noqa: E401  WP109: one rounding rule for every script
_sys.path.insert(0, _os.path.join(_os.path.dirname(_os.path.abspath(__file__)), "..", "..", "lib"))
from hround import hround  # noqa: E402  (lib/hround.py: round half-up on a tie, as the doc does)

N = 20000
rng = np.random.default_rng(20261211)


def tri(r):
    lo, mode, hi = r
    if hi == lo:
        return np.full(N, float(lo))
    return rng.triangular(lo, mode, hi, N)


def pct(x, q=(10, 50, 90), nd=2):
    return [hround(float(v), nd) for v in np.percentile(x, q)]


def from_p10_p50_p90(p, z):
    """Normal draw that matches a p10/p50/p90 triple (uses the mean spread)."""
    lo, mid, hi = p
    sd = (hi - lo) / (2 * 1.2816)
    return mid + sd * z


def main(plan_path, inp_path, out_path):
    plan = json.load(open(plan_path))
    inp = json.load(open(inp_path))

    # ---- WS2 inputs -------------------------------------------------------
    base26 = plan["base_2026"]
    c26_point = base26["total"]["hbm_eb"]            # 2.89 EB inside 2026 accelerators
    gw26 = base26["total"]["facility_gw"]            # 27.93 facility GW
    tot27 = plan["plan_2027"]["total"]
    z = rng.standard_normal(N)
    z2 = rng.standard_normal(N)
    content27_ws2 = from_p10_p50_p90(tot27["hbm_eb_p10_p50_p90"], z)
    gw27 = from_p10_p50_p90(tot27["facility_gw_p10_p50_p90"], 0.85 * z + math.sqrt(1 - 0.85 ** 2) * z2)

    # product table at p50 (units, facility GW, GB per unit)
    prods = {}
    for vendor, v in plan["plan_2027"]["by_vendor"].items():
        for name, p in v["products"].items():
            prods[name] = {"vendor": vendor, "units_m": p["units_m_p50"],
                           "facility_gw": p["facility_gw_p10_p50_p90"][1], "hbm_gb": p["hbm_gb"]}
    need_in = inp["need_2027"]
    vr = prods.get("VR300 (Rubin Ultra)")
    vr_cut_eb = 0.0
    if vr:
        vr_cut_eb = vr["units_m"] * (vr["hbm_gb"] - need_in["vr300_hbm_gb_override"]) / 1e3
        vr["hbm_gb_ws2"] = vr["hbm_gb"]
        vr["hbm_gb"] = need_in["vr300_hbm_gb_override"]
    for p in prods.values():
        p["content_eb"] = p["units_m"] * p["hbm_gb"] / 1e3
        p["gb_per_kw"] = p["units_m"] * p["hbm_gb"] / p["facility_gw"]
    content_p50_sum = sum(p["content_eb"] for p in prods.values())
    gw_p50_sum = sum(p["facility_gw"] for p in prods.values())
    # scale the WS2 distribution down by the Rubin Ultra spec cut (pro rata with volume)
    content27 = content27_ws2 * (1 - vr_cut_eb / (content_p50_sum + vr_cut_eb))

    # ---- 1. 2026 anchors ---------------------------------------------------
    a = inp["anchors_2026"]
    freed_eb = a["sa_freed_gb_25pct_cut_million_gb"] * 1e6 / 8 / 1e9      # million Gb -> EB
    sa_hbm_demand26 = freed_eb / tri(a["sa_freed_share_of_hbm_demand"])
    dram_demand26 = freed_eb / a["sa_freed_share_of_dram_demand"]
    dram_supply26 = dram_demand26 * (1 - tri(a["sa_dram_undersupply_2026"]))
    tf_hbm_supply26 = dram_supply26 * a["tf_hbm_share_of_dram_bits_2026"]
    w = rng.uniform(0, 1, N)
    supply26 = w * tf_hbm_supply26 + (1 - w) * sa_hbm_demand26

    ws = a["tf_hbm_share_of_dram_wafers_end"]
    trade26 = (ws["2026"] / (1 - ws["2026"])) / (a["tf_hbm_share_of_dram_bits_2026"] / (1 - a["tf_hbm_share_of_dram_bits_2026"]))
    trade27 = (ws["2027"] / (1 - ws["2027"])) / (a["tf_hbm_share_of_dram_bits_2027"] / (1 - a["tf_hbm_share_of_dram_bits_2027"]))

    # ---- 2. 2026 bridge -----------------------------------------------------
    r = inp["reconcile_2026"]
    c26 = c26_point * tri([0.9, 1.0, 1.1])
    lead_years = tri(r["lead_years"])
    g27 = content27 / c26
    lead26 = g27 ** lead_years
    loss26 = tri(r["assembly_loss"])
    china26 = tri(r["china_and_other_eb"])
    inv26 = tri(r["inventory_build_eb"])
    inside26 = c26
    pipe_loss26 = c26 / (1 - loss26) * lead26 - c26
    explained26 = inside26 + pipe_loss26 + china26 + inv26
    residual26 = supply26 - explained26

    # ---- 3. 2027 supply by maker -------------------------------------------
    mk = inp["makers"]
    s_skh = tri(mk["SK hynix"]["share_2026"])
    s_sam = tri(mk["Samsung"]["share_2026"])
    s_mu = np.clip(1 - s_skh - s_sam, 0.10, None)
    tot_s = s_skh + s_sam + s_mu
    shares26 = {"SK hynix": s_skh / tot_s, "Samsung": s_sam / tot_s, "Micron": s_mu / tot_s}
    maker = {}
    supply27 = np.zeros(N)
    for m in ("SK hynix", "Samsung", "Micron"):
        w26 = tri(mk[m]["wafers_k_2026"])
        w27 = tri(mk[m]["wafers_k_2027"])
        bpw = tri(mk[m]["bpw_2027"])
        growth = w27 / w26 * bpw
        eb26 = supply26 * shares26[m]
        eb27 = eb26 * growth
        supply27 += eb27
        maker[m] = {"w26": w26, "w27": w27, "bpw": bpw, "growth": growth, "eb26": eb26, "eb27": eb27}
    supply_growth = supply27 / supply26

    # ---- 4. 2027 need (shipment basis) and balance ---------------------------
    g28 = tri(need_in["content_growth_2028"])
    lead27 = g28 ** lead_years
    loss27 = tri(need_in["assembly_loss"])
    china27 = tri(need_in["china_and_other_eb"])
    inv27 = tri(need_in["inventory_change_eb"])
    rr = tri(need_in["residual_recur_share"])
    resid27 = rr * residual26 * (content27 / c26)
    need27 = content27 / (1 - loss27) * lead27 + china27 + inv27 + resid27
    gap27 = need27 - supply27
    short_share = gap27 / need27
    need_growth = need27 / supply26

    # HBM left for 2027 accelerator content after the non-accelerator claims
    avail_content27 = (supply27 - china27 - inv27 - resid27) * (1 - loss27) / lead27
    content_ratio = np.minimum(1.0, avail_content27 / content27)
    shortfall_content = np.maximum(0.0, content27 - avail_content27)

    # ---- 5. Responses --------------------------------------------------------
    # (a) keep spec, pro rata
    gw_keep = gw27 * content_ratio
    # (b) move part of the 12-Hi output to 8-Hi
    e8 = inp["eight_hi"]
    sw_names = [n for n in e8["switchable_products"] if n in prods]
    sw_share = sum(prods[n]["content_eb"] for n in sw_names) / content_p50_sum
    sw_content = content27 * sw_share
    s_max = tri(e8["max_share_switched_2027"])
    ygain = tri(e8["stack_yield_gain"])
    save_per_share = sw_content * (1 / 3 + (2 / 3) * ygain)     # EB saved if 100% switched
    s_needed = np.where(shortfall_content > 0, shortfall_content / save_per_share, 0.0)
    covered = s_needed <= s_max
    remaining = np.maximum(0.0, shortfall_content - s_max * save_per_share)
    content_after_8hi = content27 - np.minimum(s_needed, s_max) * sw_content / 3
    gw_8hi = gw27 * np.minimum(1.0, 1 - remaining / content_after_8hi)
    # (c) Nvidia served first: the shortfall falls on the other vendors' products
    nv = [n for n, p in prods.items() if p["vendor"] == "Nvidia"]
    other = [n for n in prods if n not in nv]
    nv_content = sum(prods[n]["content_eb"] for n in nv)
    oth_content = sum(prods[n]["content_eb"] for n in other)
    oth_gw = sum(prods[n]["facility_gw"] for n in other)
    oth_gb_per_kw = oth_content * 1e3 / oth_gw
    gw_nvfirst = gw27 - np.minimum(shortfall_content * 1e3 / oth_gb_per_kw, oth_gw * gw27 / gw_p50_sum)
    oth_cut_share = np.minimum(1.0, shortfall_content / (content27 * oth_content / content_p50_sum))
    # Ceilings: facility GW that the HBM supply could carry at the plan's mix
    gw_ceiling_12hi = gw27 * avail_content27 / content27
    save_frac_max = s_max * sw_share * (1 / 3 + (2 / 3) * ygain)
    gw_ceiling_8hi = gw27 * avail_content27 / (content27 * (1 - save_frac_max))
    zc = rng.standard_normal(N)
    gw_cowos = from_p10_p50_p90(tot27["cowos_capacity_gw_p10_p50_p90"], zc)
    p_hbm_below_cowos = float(np.mean(gw_ceiling_12hi < gw_cowos))
    p_hbm8_below_cowos = float(np.mean(gw_ceiling_8hi < gw_cowos))
    p_hbm_below_plan = float(np.mean(gw_ceiling_12hi < gw27))
    # need by buyer (p50 content split) for the chart/table
    buyers = {}
    for n, p in prods.items():
        buyers[p["vendor"]] = buyers.get(p["vendor"], 0.0) + p["content_eb"]

    # ---- 6. HBM per kW, prices, cost per GW ---------------------------------
    pr = inp["prices"]
    p26 = tri(pr["blended_2026_usd_gb"])
    p27 = p26 * tri(pr["mult_2027"])
    rev26 = supply26 * p26
    rev27 = supply27 * p27
    cost_gw26 = c26 / gw26 * p26
    cost_gw27 = content27 / gw27 * p27
    extra_spend27 = content27 * (p27 - p26)
    nv_gbkw = nv_content * 1e3 / sum(prods[n]["facility_gw"] for n in nv)
    rubin_gbkw = prods["R200"]["gb_per_kw"] if "R200" in prods else nv_gbkw
    p_nv = tri(pr["nvidia_2027_usd_gb"])
    p_asic = tri(pr["asic_2027_usd_gb"])
    itc = pr["it_cost_busd_per_facility_gw"]
    it_rubin = tri(itc["Vera Rubin"])
    it_asic = tri(itc["Custom ASIC"])
    asic_names = [n for n in other if prods[n]["vendor"] != "AMD"]
    asic_gbkw = sum(prods[n]["content_eb"] for n in asic_names) * 1e3 / sum(prods[n]["facility_gw"] for n in asic_names)
    rubin_cost_gw27 = rubin_gbkw * p_nv / 1e3
    asic_cost_gw27 = asic_gbkw * p_asic / 1e3
    rubin_cost_gw26 = rubin_gbkw * p26 / 1e3
    asic_cost_gw26 = asic_gbkw * p26 / 1e3

    # ---- 7. 2028 test --------------------------------------------------------
    o = inp["outlook_2028"]
    supply28 = supply27 * tri(o["supply_growth_2028"])
    content_share = np.clip(avail_content27 / supply27, 0.5, 1.0)
    gbkw27 = content27 * 1e3 / gw27
    gw28_12hi = supply28 * content_share * 1e3 / (gbkw27 * tri(o["gb_per_kw_factor_12hi_kept"]))
    gw28_8hi = supply28 * content_share * 1e3 / (gbkw27 * tri(o["gb_per_kw_factor_8hi_standard"]))
    c28 = plan["check_2028"]

    # ---- Output ----------------------------------------------------------------
    by_product = []
    for n, p in sorted(prods.items(), key=lambda kv: -kv[1]["content_eb"]):
        row = {"product": n, "vendor": p["vendor"], "units_m": p["units_m"], "hbm_gb": p["hbm_gb"],
               "content_eb": hround(p["content_eb"], 3), "facility_gw": p["facility_gw"],
               "gb_per_facility_kw": hround(p["gb_per_kw"], 1), "switchable_to_8hi": n in sw_names}
        if "hbm_gb_ws2" in p:
            row["hbm_gb_ws2"] = p["hbm_gb_ws2"]
        by_product.append(row)

    by_maker = {}
    for m, d in maker.items():
        by_maker[m] = {
            "share_2026_p50": hround(float(np.median(shares26[m])), 3),
            "eb_2026_p10_p50_p90": pct(d["eb26"]),
            "wafers_k_2026_p50": hround(float(np.median(d["w26"])), 0),
            "wafers_k_2027_p50": hround(float(np.median(d["w27"])), 0),
            "bits_per_wafer_change_p50": hround(float(np.median(d["bpw"])), 3),
            "bit_growth_p10_p50_p90": pct(d["growth"]),
            "eb_2027_p10_p50_p90": pct(d["eb27"]),
            "share_2027_p50": hround(float(np.median(d["eb27"] / supply27)), 3),
        }

    out = {
        "basis": {"draws": N, "seed": 20261211, "eb": "1e9 GB",
                  "ws2_plan": "supply/accelerators/out/plan_2027.json",
                  "vr300_spec_change_eb_removed_p50": hround(vr_cut_eb, 3)},
        "anchors_2026": {
            "sa_hbm_demand_eb_p10_p50_p90": pct(sa_hbm_demand26),
            "dram_demand_eb_2026": hround(dram_demand26, 1),
            "tf_hbm_supply_eb_p10_p50_p90": pct(tf_hbm_supply26),
            "supply_2026_eb_p10_p50_p90": pct(supply26),
            "trade_ratio_wafer_per_bit_vs_dram_2026": hround(trade26, 2),
            "trade_ratio_wafer_per_bit_vs_dram_2027": hround(trade27, 2),
        },
        "bridge_2026": {
            "inside_counted_accelerators_eb_p10_p50_p90": pct(inside26),
            "pipeline_and_assembly_loss_eb_p10_p50_p90": pct(pipe_loss26),
            "china_and_other_eb_p10_p50_p90": pct(china26),
            "inventory_build_eb_p10_p50_p90": pct(inv26),
            "residual_eb_p10_p50_p90": pct(residual26),
            "residual_as_share_of_counted_p10_p50_p90": pct(residual26 / c26),
            "counted_share_of_shipments_p50": hround(float(np.median(inside26 / supply26)), 3),
        },
        "supply_2027": {
            "by_maker": by_maker,
            "total_eb_p10_p50_p90": pct(supply27),
            "growth_p10_p50_p90": pct(supply_growth),
            "trendforce_check_growth": inp["check_tf_growth_2027"],
            "p_growth_within_trendforce_range": hround(float(np.mean((supply_growth >= 1.5) & (supply_growth <= 1.6))), 3),
            "implied_dram_bit_growth_from_tf_shares_p50": hround(float(np.median(supply_growth)) / (a["tf_hbm_share_of_dram_bits_2027"] / a["tf_hbm_share_of_dram_bits_2026"]) - 1, 3),
        },
        "need_2027": {
            "accelerator_content_eb_p10_p50_p90": pct(content27),
            "shipment_basis_need_eb_p10_p50_p90": pct(need27),
            "need_growth_vs_2026_shipments_p10_p50_p90": pct(need_growth),
            "content_growth_vs_2026_count_p10_p50_p90": pct(g27),
        },
        "balance_2027": {
            "gap_eb_p10_p50_p90": pct(gap27),
            "short_share_of_need_p10_p50_p90": pct(short_share, nd=3),
            "p_short": hround(float(np.mean(gap27 > 0)), 3),
            "p_short_over_5pct": hround(float(np.mean(short_share > 0.05)), 3),
            "p_short_over_10pct": hround(float(np.mean(short_share > 0.10)), 3),
            "content_met_share_p10_p50_p90": pct(content_ratio, nd=3),
            "shortfall_content_eb_p10_p50_p90": pct(shortfall_content),
        },
        "responses_2027_facility_gw": {
            "plan_ws2_p10_p50_p90": pct(gw27),
            "keep_spec_pro_rata_p10_p50_p90": pct(gw_keep),
            "move_to_8hi_p10_p50_p90": pct(gw_8hi),
            "nvidia_first_p10_p50_p90": pct(gw_nvfirst),
            "switchable_share_of_content": hround(sw_share, 3),
            "share_of_switchable_moved_to_8hi_p50_p90": [hround(float(np.median(np.minimum(s_needed, s_max))), 3),
                                                         hround(float(np.percentile(np.minimum(s_needed, s_max), 90)), 3)],
            "p_8hi_covers_gap": hround(float(np.mean(covered)), 3),
            "non_nvidia_content_cut_share_if_nvidia_first_p50_p90": [hround(float(np.median(oth_cut_share)), 3),
                                                                      hround(float(np.percentile(oth_cut_share, 90)), 3)],
            "model_v3_chip_global_2027": plan["model_v3_chip_global"]["2027"] if isinstance(plan.get("model_v3_chip_global"), dict) and "2027" in plan["model_v3_chip_global"] else plan.get("model_v3_chip_global"),
        },
        "ceilings_2027_facility_gw": {
            "plan_ws2_p10_p50_p90": pct(gw27),
            "hbm_at_plan_specs_p10_p50_p90": pct(gw_ceiling_12hi),
            "hbm_with_8hi_switch_p10_p50_p90": pct(gw_ceiling_8hi),
            "cowos_p10_p50_p90": pct(gw_cowos),
            "p_hbm_ceiling_below_plan": hround(p_hbm_below_plan, 3),
            "p_hbm_ceiling_below_cowos": hround(p_hbm_below_cowos, 3),
            "p_hbm_8hi_ceiling_below_cowos": hround(p_hbm8_below_cowos, 3),
            "max_8hi_saving_share_of_content_p50": hround(float(np.median(save_frac_max)), 3),
        },
        "need_by_buyer_2027_eb_p50": {k: hround(v, 3) for k, v in sorted(buyers.items(), key=lambda kv: -kv[1])},
        "intensity_and_cost": {
            "by_product": by_product,
            "nvidia_gb_per_kw": hround(nv_gbkw, 1),
            "rubin_gb_per_kw": hround(rubin_gbkw, 1),
            "custom_asic_gb_per_kw": hround(asic_gbkw, 1),
            "non_nvidia_gb_per_kw": hround(oth_gb_per_kw, 1),
            "plan_avg_gb_per_kw_2027_p50": hround(float(np.median(gbkw27)), 1),
            "avg_gb_per_kw_2026": hround(c26_point * 1e3 / gw26, 1),
            "price_2026_usd_gb_p10_p50_p90": pct(p26),
            "price_2027_usd_gb_p10_p50_p90": pct(p27),
            "hbm_revenue_2026_busd_p10_p50_p90": pct(rev26, nd=0),
            "hbm_revenue_2027_busd_p10_p50_p90": pct(rev27, nd=0),
            "hbm_cost_per_facility_gw_2026_busd_p10_p50_p90": pct(cost_gw26),
            "hbm_cost_per_facility_gw_2027_busd_p10_p50_p90": pct(cost_gw27),
            "extra_2027_spend_from_price_busd_p10_p50_p90": pct(extra_spend27, nd=0),
            "rubin_hbm_cost_per_gw_2026_2027_busd_p50": [hround(float(np.median(rubin_cost_gw26)), 2), hround(float(np.median(rubin_cost_gw27)), 2)],
            "asic_hbm_cost_per_gw_2026_2027_busd_p50": [hround(float(np.median(asic_cost_gw26)), 2), hround(float(np.median(asic_cost_gw27)), 2)],
            "rubin_hbm_share_of_it_cost_2027_p50": hround(float(np.median(rubin_cost_gw27 / it_rubin)), 3),
            "asic_hbm_share_of_it_cost_2027_p50": hround(float(np.median(asic_cost_gw27 / it_asic)), 3),
            "asic_it_cost_rise_from_hbm_price_p50": hround(float(np.median((asic_cost_gw27 - asic_cost_gw26) / it_asic)), 3),
            "rubin_it_cost_rise_from_hbm_price_p50": hround(float(np.median((rubin_cost_gw27 - rubin_cost_gw26) / it_rubin)), 3),
        },
        "check_2028": {
            "supply_2028_eb_p10_p50_p90": pct(supply28),
            "gw_cap_if_12hi_kept_p10_p50_p90": pct(gw28_12hi),
            "gw_cap_if_8hi_standard_p10_p50_p90": pct(gw28_8hi),
            "packaging_capacity_gw_p10_p50_p90": c28["packaging_capacity_facility_gw_p10_p50_p90"],
            "vendor_plans_gw_low_high": [c28["vendor_plans_facility_gw"]["low (Nvidia dies counted, TPU 7M)"],
                                         c28["vendor_plans_facility_gw"]["high (Nvidia packages, TPU 13.5M)"]],
            "model_v3_chip_global_2028": c28["model_v3_chip_global_2028"],
        },
    }
    json.dump(out, open(out_path, "w"), indent=1)

    # ---- Print -----------------------------------------------------------------
    A, B, S, D = out["anchors_2026"], out["bridge_2026"], out["supply_2027"], out["need_2027"]
    print("2026 anchors (EB): SemiAnalysis demand", A["sa_hbm_demand_eb_p10_p50_p90"],
          "| TrendForce share x DRAM supply", A["tf_hbm_supply_eb_p10_p50_p90"],
          "| used", A["supply_2026_eb_p10_p50_p90"])
    print("trade ratio (HBM wafer per bit vs DRAM): 2026", A["trade_ratio_wafer_per_bit_vs_dram_2026"],
          "2027", A["trade_ratio_wafer_per_bit_vs_dram_2027"])
    print("2026 bridge (EB): inside", B["inside_counted_accelerators_eb_p10_p50_p90"],
          "pipeline+loss", B["pipeline_and_assembly_loss_eb_p10_p50_p90"],
          "China/other", B["china_and_other_eb_p10_p50_p90"], "stock", B["inventory_build_eb_p10_p50_p90"],
          "residual", B["residual_eb_p10_p50_p90"], "= share of count", B["residual_as_share_of_counted_p10_p50_p90"])
    for m, d in by_maker.items():
        print(f"  {m:9s} share26 {d['share_2026_p50']:.2f}  EB26 {d['eb_2026_p10_p50_p90']}  wafers {d['wafers_k_2026_p50']:.0f}k->{d['wafers_k_2027_p50']:.0f}k"
              f"  bpw x{d['bits_per_wafer_change_p50']}  growth {d['bit_growth_p10_p50_p90']}  EB27 {d['eb_2027_p10_p50_p90']}  share27 {d['share_2027_p50']:.2f}")
    print("2027 supply EB", S["total_eb_p10_p50_p90"], "growth", S["growth_p10_p50_p90"],
          "P(in TrendForce 50-60%)", S["p_growth_within_trendforce_range"],
          "implied DRAM bit growth", S["implied_dram_bit_growth_from_tf_shares_p50"])
    print("2027 need: content", D["accelerator_content_eb_p10_p50_p90"], "shipment basis", D["shipment_basis_need_eb_p10_p50_p90"],
          "growth vs 2026 shipments", D["need_growth_vs_2026_shipments_p10_p50_p90"])
    print("balance:", out["balance_2027"])
    print("responses (facility GW):", out["responses_2027_facility_gw"])
    print("ceilings (facility GW):", out["ceilings_2027_facility_gw"])
    print("need by buyer (EB, p50):", out["need_by_buyer_2027_eb_p50"])
    ic = out["intensity_and_cost"]
    print("GB per facility kW: Nvidia", ic["nvidia_gb_per_kw"], "Rubin", ic["rubin_gb_per_kw"],
          "custom ASIC", ic["custom_asic_gb_per_kw"], "non-Nvidia", ic["non_nvidia_gb_per_kw"],
          "plan avg 2027", ic["plan_avg_gb_per_kw_2027_p50"], "avg 2026", ic["avg_gb_per_kw_2026"])
    for row in by_product:
        print(f"   {row['product']:24s} {row['units_m']:.2f}M x {row['hbm_gb']}GB = {row['content_eb']:.3f} EB  {row['gb_per_facility_kw']:.0f} GB/kW  8-Hi:{row['switchable_to_8hi']}")
    for k in ("price_2026_usd_gb_p10_p50_p90", "price_2027_usd_gb_p10_p50_p90", "hbm_revenue_2026_busd_p10_p50_p90",
              "hbm_revenue_2027_busd_p10_p50_p90", "hbm_cost_per_facility_gw_2026_busd_p10_p50_p90",
              "hbm_cost_per_facility_gw_2027_busd_p10_p50_p90", "extra_2027_spend_from_price_busd_p10_p50_p90",
              "rubin_hbm_cost_per_gw_2026_2027_busd_p50", "asic_hbm_cost_per_gw_2026_2027_busd_p50",
              "rubin_hbm_share_of_it_cost_2027_p50", "asic_hbm_share_of_it_cost_2027_p50",
              "asic_it_cost_rise_from_hbm_price_p50", "rubin_it_cost_rise_from_hbm_price_p50"):
        print(f"   {k}: {ic[k]}")
    print("2028:", out["check_2028"])


if __name__ == "__main__":
    if len(sys.argv) != 4:
        sys.exit(__doc__)
    main(*sys.argv[1:])
