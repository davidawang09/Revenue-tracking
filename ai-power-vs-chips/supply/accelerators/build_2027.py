"""WS2: accelerators by product, 2026 base and 2027 plan, with CoWoS, HBM and Nvidia-revenue checks.

Usage: python3 -I build_2027.py EPOCH_ROLLUP_JSON PLANS_JSON OUT_JSON

Inputs
  EPOCH_ROLLUP_JSON  out/epoch_rollup.json from epoch_units.py (2026 base by product, Epoch AI data, CC BY 4.0)
  PLANS_JSON         inputs/plans_2027.json (2027 vendor plans, product mix, TDP, HBM, packages per wafer)

Method (all GW are facility GW on the model's basis: chip TDP x multiplier ~1.9)
  1. 2026 base: Epoch units by product (+ an 'Other ASICs' estimate that Epoch does not cover).
  2. 2027: Monte Carlo over vendor units, product mix, TDP, multiplier.
  3. CoWoS check: wafers needed = units / (gross packages per wafer x yield), vs TSMC CoWoS + Intel EMIB-T supply.
  4. HBM check: exabytes of HBM needed (input to WS3).
  5. Nvidia revenue check: FY28 data-center revenue / Nvidia revenue per facility GW.
"""
import json
import math
import sys

import numpy as np
import os as _os, sys as _sys  # noqa: E401  WP109: one rounding rule for every script
_sys.path.insert(0, _os.path.join(_os.path.dirname(_os.path.abspath(__file__)), "..", "..", "lib"))
from hround import hround  # noqa: E402  (lib/hround.py: round half-up on a tie, as the doc does)

N = 20000
rng = np.random.default_rng(20261210)


def tri(r, n=N):
    lo, mode, hi = r
    if hi == lo:
        return np.full(n, float(lo))
    return rng.triangular(lo, mode, hi, n)


_erf = np.vectorize(math.erf)
RHO_UNITS = 0.6  # common demand/financing factor across vendors (E)
z_common = rng.standard_normal(N)


def tri_corr(r, rho=RHO_UNITS):
    """Triangular draw tied to the common factor through a Gaussian copula."""
    lo, mode, hi = r
    if hi == lo:
        return np.full(N, float(lo))
    z = rho * z_common + math.sqrt(1 - rho * rho) * rng.standard_normal(N)
    u = 0.5 * (1 + _erf(z / math.sqrt(2)))
    c = (mode - lo) / (hi - lo)
    left = lo + np.sqrt(u * (hi - lo) * (mode - lo))
    right = hi - np.sqrt((1 - u) * (hi - lo) * (hi - mode))
    return np.where(u < c, left, right)


def pct(x):
    return [hround(float(np.percentile(x, q)), 2) for q in (10, 50, 90)]


def main(epoch_path, plans_path, out_path):
    ep = json.load(open(epoch_path))
    pl = json.load(open(plans_path))
    mult_c = pl["multiplier_chip_to_facility"]["range"][1]

    # ---------- 2026 base (Epoch) ----------
    prod26 = ep["by_year_product"]["2026"]
    hbm26 = pl["hbm_gb_2026_by_product"]
    ppw26 = pl["ppw_2026_by_product"]
    china = ("Huawei", "Cambricon")
    base26 = {}
    for name, r in prod26.items():
        vendor = name.split(" ")[0]
        if vendor in china or r["units_m"] <= 0:
            continue
        v = base26.setdefault(vendor, {"units_m": 0.0, "chip_gw": 0.0, "hbm_eb": 0.0, "gross_kwafers": 0.0})
        v["units_m"] += r["units_m"]
        v["chip_gw"] += r["chip_gw"]
        v["hbm_eb"] += r["units_m"] * hbm26.get(name, 192) / 1e3  # M units x GB = PB; /1e3 -> EB
        v["gross_kwafers"] += r["units_m"] * 1e3 / ppw26.get(name, 14)
    o = pl["others_2026"]
    o_units = o["units_m"][1]
    base26["Other ASICs"] = {"units_m": o_units, "chip_gw": o_units * o["tdp_w"][1] / 1e3,
                             "hbm_eb": o_units * o["hbm_gb"] / 1e3, "gross_kwafers": o_units * 1e3 / o["ppw"][1]}
    for v in base26.values():
        v["facility_gw"] = hround(v["chip_gw"] * mult_c, 2)

    # Calibrate yield: Nvidia 2026 gross wafers vs ~595k allocated
    alloc = pl["cowos_supply"]["alloc_2026_k_wafers"]
    nv_gross = base26["Nvidia"]["gross_kwafers"]
    implied_yield_nv = nv_gross / alloc["Nvidia"]
    calib = {
        "nvidia_units_m": hround(base26["Nvidia"]["units_m"], 2),
        "nvidia_alloc_k_wafers": alloc["Nvidia"],
        "nvidia_good_packages_per_wafer": hround(base26["Nvidia"]["units_m"] * 1e3 / alloc["Nvidia"], 1),
        "nvidia_implied_yield": hround(implied_yield_nv, 3),
        "amd_units_m": hround(base26["AMD"]["units_m"], 2),
        "amd_alloc_k_wafers": alloc["AMD"],
        "amd_good_packages_per_wafer": hround(base26["AMD"]["units_m"] * 1e3 / alloc["AMD"], 1),
        "google_units_m": hround(base26["Google"]["units_m"], 2),
        "broadcom_alloc_k_wafers": alloc["Broadcom"],
        "google_units_per_broadcom_wafer": hround(base26["Google"]["units_m"] * 1e3 / alloc["Broadcom"], 1),
        "kw_chip_per_nvidia_wafer": hround(base26["Nvidia"]["chip_gw"] * 1e6 / (alloc["Nvidia"] * 1e3), 1),
    }
    y_mode = pl["yield_factor"]["range"][1]
    need26_k = sum(v["gross_kwafers"] for v in base26.values()) / y_mode
    sup = pl["cowos_supply"]
    supply26_k = sup["tsmc_2026_m_wafers"] * 1e3 * (1 - sup["non_accelerator_share"][1])
    tot26 = {
        "units_m": hround(sum(v["units_m"] for v in base26.values()), 2),
        "chip_gw": hround(sum(v["chip_gw"] for v in base26.values()), 2),
        "facility_gw": hround(sum(v["chip_gw"] for v in base26.values()) * mult_c, 2),
        "hbm_eb": hround(sum(v["hbm_eb"] for v in base26.values()), 2),
        "cowos_need_k_wafers": hround(need26_k),
        "cowos_supply_for_accelerators_k": hround(supply26_k),
        "cowos_utilization": hround(need26_k / supply26_k, 2),
    }

    # ---------- 2027 Monte Carlo ----------
    mult = tri(pl["multiplier_chip_to_facility"]["range"])
    yld = tri(pl["yield_factor"]["range"])
    res = {}
    tot_fac = np.zeros(N)
    tot_units = np.zeros(N)
    tot_hbm = np.zeros(N)
    tot_wafers = np.zeros(N)
    for vname, v in pl["vendors"].items():
        units = tri_corr(v["units_m"])
        shares = {}
        rest_key = None
        for pname, p in v["products"].items():
            if p["share"] == "rest":
                rest_key = pname
            else:
                shares[pname] = tri(p["share"])
        shares[rest_key] = 1.0 - sum(shares.values())
        chip = np.zeros(N)
        hbm = np.zeros(N)
        gross_w = np.zeros(N)
        prod_out = {}
        for pname, p in v["products"].items():
            u = units * shares[pname]
            tdp = tri(p["tdp_w"]) / 1e3
            ppw = tri(p["ppw"])
            chip += u * tdp
            hbm += u * p["hbm_gb"] / 1e3
            gross_w += u * 1e3 / ppw
            prod_out[pname] = {"units_m_p50": hround(float(np.median(u)), 2),
                               "facility_gw_p10_p50_p90": pct(u * tdp * mult),
                               "hbm_gb": p["hbm_gb"]}
        fac = chip * mult
        wafers = gross_w / yld
        res[vname] = {
            "units_m_p10_p50_p90": pct(units),
            "chip_gw_p10_p50_p90": pct(chip),
            "facility_gw_p10_p50_p90": pct(fac),
            "hbm_eb_p10_p50_p90": pct(hbm),
            "cowos_k_wafers_p10_p50_p90": pct(wafers),
            "products": prod_out,
            "label": v["label"],
        }
        tot_fac += fac
        tot_units += units
        tot_hbm += hbm
        tot_wafers += wafers

    tsmc27 = tri(sup["tsmc_2027_m_wafers"]) * 1e3
    emib27 = tri(sup["emib_t_2027_m_wafers"]) * 1e3
    nonacc = tri(sup["non_accelerator_share"])
    supply27 = tsmc27 * (1 - nonacc) + emib27
    util27 = tot_wafers / supply27
    # GW that the CoWoS supply could carry at the 2027 plan's GW per wafer
    gw_per_kwafer = tot_fac / tot_wafers
    cowos_cap_gw = supply27 * gw_per_kwafer

    # ---------- Nvidia revenue check ----------
    nd = pl["nvidia_dollar_check"]
    q = nd["fy27_dc_revenue_b"]
    fy27_dc = q["Q1"] + q["Q2"] + q["Q3"] + q["Q4_guide_total"] * q["dc_share"]
    fy27_total_est = fy27_dc / q["dc_share"]
    fy28_dc = fy27_total_est * (1 + tri(nd["fy28_growth"])) * q["dc_share"]
    nv_fy27_gw = fy27_dc / tri(nd["nvidia_rev_per_facility_gw_b"]["fy27"])
    nv_fy28_gw = fy28_dc / tri(nd["nvidia_rev_per_facility_gw_b"]["fy28"])

    # ---------- 2028 check: packaging capacity vs plans vs demand forecasts ----------
    c8 = pl["check_2028"]
    sup28 = tri(c8["tsmc_cowos_m_wafers"]) * 1e3 * (1 - tri(c8["non_accelerator_share"])) + tri(c8["emib_t_m_wafers"]) * 1e3
    cap28_gw = sup28 * tri(c8["facility_kw_per_wafer"]) / 1e3
    p28 = c8["plans_2028"]
    others = ("Amazon", "AMD", "Other ASICs")
    lo28 = (sum(p28[k]["units_m"][0] * p28[k]["avg_tdp_kw"] for k in ("Nvidia",) + others)
            + p28["Google (TrendForce path)"]["units_m"][0] * p28["Google (TrendForce path)"]["avg_tdp_kw"]) * mult_c
    hi28 = (sum(p28[k]["units_m"][1] * p28[k]["avg_tdp_kw"] for k in ("Nvidia",) + others)
            + p28["Google (Fubon path)"]["units_m"][1] * p28["Google (Fubon path)"]["avg_tdp_kw"]) * mult_c
    plan28 = {"low (Nvidia dies counted, TPU 7M)": hround(lo28, 1), "high (Nvidia packages, TPU 13.5M)": hround(hi28, 1),
              "by_vendor_low_high": {k: [hround(v["units_m"][0] * v["avg_tdp_kw"] * mult_c, 1),
                                         hround(v["units_m"][1] * v["avg_tdp_kw"] * mult_c, 1)] for k, v in p28.items()}}
    check28 = {
        "cowos_plus_emib_wafers_for_accelerators_k_p10_p50_p90": pct(sup28),
        "packaging_capacity_facility_gw_p10_p50_p90": pct(cap28_gw),
        "vendor_plans_facility_gw": plan28,
        "model_v3_chip_global_2028": c8["model_v3_chip_global_2028"],
        "semianalysis_2028_post_cut_facility": c8["semianalysis_2028_post_cut_facility"],
        "capacity_to_model_p50": hround(float(np.median(cap28_gw)) / c8["model_v3_chip_global_2028"][1], 2),
    }

    model = pl["model_v3_chip_global"]
    out = {
        "basis": "Facility GW = chip TDP x multiplier (mode 1.9, as in the model). Non-China vendors only. Vendor units share a common factor (Gaussian copula, rho 0.6).",
        "base_2026": {"by_vendor": {k: {kk: hround(vv, 2) for kk, vv in v.items()} for k, v in base26.items()},
                      "total": tot26, "calibration": calib},
        "plan_2027": {
            "by_vendor": res,
            "total": {
                "units_m_p10_p50_p90": pct(tot_units),
                "facility_gw_p10_p50_p90": pct(tot_fac),
                "hbm_eb_p10_p50_p90": pct(tot_hbm),
                "cowos_need_k_wafers_p10_p50_p90": pct(tot_wafers),
                "cowos_supply_for_accelerators_k_p10_p50_p90": pct(supply27),
                "cowos_utilization_p10_p50_p90": pct(util27),
                "p_cowos_binds": hround(float(np.mean(util27 > 1.0)), 3),
                "cowos_capacity_gw_p10_p50_p90": pct(cowos_cap_gw),
                "growth_vs_2026_facility": hround(float(np.median(tot_fac)) / tot26["facility_gw"], 2),
                "hbm_growth_vs_2026": hround(float(np.median(tot_hbm)) / tot26["hbm_eb"], 2),
            },
        },
        "nvidia_revenue_check": {
            "fy27_dc_revenue_b": hround(fy27_dc, 1),
            "fy27_facility_gw_p10_p50_p90": pct(nv_fy27_gw),
            "fy28_dc_revenue_b_p10_p50_p90": pct(fy28_dc),
            "fy28_facility_gw_p10_p50_p90": pct(nv_fy28_gw),
            "units_based_2027_facility_gw_p10_p50_p90": res["Nvidia"]["facility_gw_p10_p50_p90"],
        },
        "check_2028": check28,
        "model_v3_chip_global": model,
        "p_plan_above_model_p50_2027": hround(float(np.mean(tot_fac > model["2027"][1])), 3),
    }
    json.dump(out, open(out_path, "w"), indent=1)

    print("2026 base (non-China):", tot26)
    print("calibration:", calib)
    for k, v in res.items():
        print(f"2027 {k:12s} units {v['units_m_p10_p50_p90']} M  facility GW {v['facility_gw_p10_p50_p90']}  "
              f"HBM EB {v['hbm_eb_p10_p50_p90']}  CoWoS kwafers {v['cowos_k_wafers_p10_p50_p90']}")
    t = out["plan_2027"]["total"]
    for k, v in t.items():
        print(f"2027 total {k}: {v}")
    print("nvidia revenue check:", out["nvidia_revenue_check"])
    print("P(plan > model p50 44 GW):", out["p_plan_above_model_p50_2027"])
    print("2028 check:", check28)


if __name__ == "__main__":
    if len(sys.argv) != 4:
        sys.exit(__doc__)
    main(*sys.argv[1:])
