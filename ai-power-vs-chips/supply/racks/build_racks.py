"""WS6: rack integration (L10/L11) and liquid cooling, 2026-2028 (2026-12-11).

Question: do rack builders (Foxconn, Quanta, Wistron and the other ODMs/OEMs) or liquid-cooling parts cap
the GW of AI accelerators that can be put to work in 2026-2028, or do chips (model v4.2) bind first?

Method (per Monte Carlo draw):
  GW[p, y]        = chips[y] (model v4.2, global facility GW) x product share (WS2 mix)
  racks[p, y]     = GW x rack-scale share / (packages per rack x facility kW per package)
                    + GW x (1 - rack-scale share) / (packages per server rack x kW)
  slots[y]        = sum over Nvidia rack-scale racks of ODM slots per rack (GB300 rack = 1; VR200 more
                    burn-in power, but L10 trays from Nvidia and cableless trays; Kyber much more)
  odm_supply[y]   = exit-2026 slots per month x 12 x ramp (2027), x further ramp (2028)
  odm_ceiling[y]  = chips[y] - Nvidia rack-scale GW + Nvidia rack-scale GW x min(1, supply / slots)
  liquid GW[y]    = rack-scale GW + server GW x liquid share
  cooling short   = liquid GW[2027] - liquid GW[2026] x 2026 slack x CDU capacity growth (if > 0)
Cases: a VR200 ramp slip of 0-2 quarters (GW moved from 2027 to 2028, net of GB300/B300 backfill);
the 2027 vendor plan (50 GW) in place of v4.2 chips.

Usage: python3 -I supply/racks/build_racks.py supply/racks/inputs/racks_inputs.json \
           model/results/chip_inputs_v4.json supply/money/out/money_balance.json supply/racks/out/racks_balance.json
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


def med(x, nd=2):
    return hround(float(np.median(x)), nd)


# ---------------- chips (model v4.2, global facility GW) ----------------
z27 = rng.standard_normal(N)
z26 = 0.5 * z27 + math.sqrt(1 - 0.25) * rng.standard_normal(N)
r28 = float(CI.get("rho_chip27_chip28", 0.5))
z28 = r28 * z27 + math.sqrt(1 - r28**2) * rng.standard_normal(N)
chips = {}
for y, z in zip(YEARS, (z26, z27, z28)):
    p50, p10, p90 = CI["chip" + y[2:]]
    chips[y] = two_piece(z, p10, p50, p90)
plan27 = two_piece(rng.standard_normal(N), *P.get("plan_2027_facility_gw_p10_p50_p90", [45.99, 50.07, 54.58]))

prods = {k: v for k, v in P["products"].items() if not k.startswith("_")}
rs = {k: tri(v["rs"]) for k, v in prods.items()}
per_srv = {k: tri(v["per_rack_srv"]) for k, v in prods.items()}
liq = {k: tri(v["liq"]) for k, v in prods.items()}
kyber28 = tri(P["kyber_share_of_vr300_2028"])
O = P["odm"]
slot = {t: tri(O["slots_per_rack"][t]) for t in ("gb", "vr", "kyber")}
C = P["cooling"]
it_over_fac = tri(C["it_over_facility"])
liq_heat = tri(C["liquid_heat_fraction"])
cdu_margin = tri(C["cdu_margin"])
qd_per_rack = tri(C["qd_per_nvl72_rack"])
bom_other = tri(C["bom_per_liquid_package_usd_other"])
val = {t: tri(v) for t, v in P["rack_value_musd"].items() if not t.startswith("_")}


def build(y, total_gw):
    """Racks, slots, liquid GW and parts for year y at total facility GW (array)."""
    mix = P["gw_mix"][y]
    tot = sum(mix.values())
    out = {"nv_rs_gw": np.zeros(N), "slots": np.zeros(N), "racks_by_type": {}, "racks_other": np.zeros(N),
           "liquid_gw": np.zeros(N), "liquid_units_m": np.zeros(N), "units_m": np.zeros(N),
           "nv_value_b": np.zeros(N), "cool_bom_b": np.zeros(N), "qd_m": np.zeros(N), "cold_plates_m": np.zeros(N),
           "rack_it_mw_nv": np.zeros(N), "nv_racks": np.zeros(N), "gw_by_product": {}}
    for t in ("gb", "vr", "vr300", "kyber", "helios"):
        out["racks_by_type"][t] = np.zeros(N)
    for k, share in mix.items():
        v = prods[k]
        gw = total_gw * share / tot
        out["gw_by_product"][k] = gw
        kw = v["kw"]
        units_m = gw * 1e6 / kw / 1e6                       # million packages
        out["units_m"] += units_m
        gw_rs = gw * rs[k]
        gw_srv = gw - gw_rs
        racks_srv = gw_srv * 1e6 / (per_srv[k] * kw)
        out["racks_other"] += racks_srv
        liq_srv_gw = gw_srv * liq[k]
        out["liquid_gw"] += gw_rs + liq_srv_gw
        out["liquid_units_m"] += (gw_rs + liq_srv_gw) * 1e6 / kw / 1e6
        # rack-level cooling for liquid-cooled server racks (per package estimate)
        out["cool_bom_b"] += liq_srv_gw * 1e6 / kw * bom_other / 1e9
        out["cold_plates_m"] += liq_srv_gw * 1e6 / kw / 1e6 * 1.25     # accelerators + share of CPUs/switches (E)
        if v["rack_type"] == "helios":
            r = gw_rs * 1e6 / (v["per_rack_rs"] * kw)
            out["racks_by_type"]["helios"] += r
            out["cool_bom_b"] += r * 72 * bom_other / 1e9
            out["cold_plates_m"] += r * (72 + 18 + 12) / 1e6
            continue
        if v["pool"] != "nv" or v["rack_type"] == "asic":
            continue
        # Nvidia rack-scale
        if k == "vr300" and y == "2028":
            gw_k = gw_rs * kyber28
            gw_o = gw_rs - gw_k
            r_k = gw_k * 1e6 / (144 * kw)
            r_o = gw_o * 1e6 / (72 * kw)
            out["racks_by_type"]["kyber"] += r_k
            out["racks_by_type"]["vr300"] += r_o
            out["slots"] += r_k * slot["kyber"] + r_o * slot["vr"]
            out["nv_value_b"] += (r_k * val["kyber"] + r_o * val["vr300"]) / 1e3
            out["cool_bom_b"] += (r_k * 2 * C["rack_bom_usd"]["vr"] * 1.15 + r_o * C["rack_bom_usd"]["vr"] * 1.1) / 1e9
            out["qd_m"] += (r_k * 2 + r_o) * qd_per_rack / 1e6
            out["cold_plates_m"] += (r_k * (144 + 72 + 36) + r_o * (72 + 36 + 18)) / 1e6
            out["rack_it_mw_nv"] += (r_k * 144 + r_o * 72) * kw * it_over_fac / 1e3
            out["nv_racks"] += r_k + r_o
        else:
            r = gw_rs * 1e6 / (v["per_rack_rs"] * kw)
            t = v["rack_type"] if k != "vr300" else "vr300"
            out["racks_by_type"][t] += r
            out["slots"] += r * (slot["gb"] if v["rack_type"] == "gb" else slot["vr"] * (1.1 if k == "vr300" else 1.0))
            vt = "gb" if v["rack_type"] == "gb" else ("vr300" if k == "vr300" else "vr")
            out["nv_value_b"] += r * val[vt] / 1e3
            bom = C["rack_bom_usd"]["gb"] if v["rack_type"] == "gb" else C["rack_bom_usd"]["vr"] * (1.1 if k == "vr300" else 1.0)
            out["cool_bom_b"] += r * bom / 1e9
            out["qd_m"] += r * qd_per_rack / 1e6
            out["cold_plates_m"] += r * (72 + 36 + 18) / 1e6
            out["rack_it_mw_nv"] += r * 72 * kw * it_over_fac / 1e3
            out["nv_racks"] += r
        out["nv_rs_gw"] += gw_rs
    out["all_racks"] = out["nv_racks"] + out["racks_other"] + out["racks_by_type"]["helios"]
    return out


B = {y: build(y, chips[y]) for y in YEARS}
Bplan = build("2027", plan27)

# ---------------- ODM supply (Nvidia rack-scale pool) ----------------
exit26 = tri(O["exit2026_slots_per_month"])
sup = {"2027": exit26 * 12 * tri(O["avg2027_over_exit2026"])}
sup["2028"] = sup["2027"] * tri(O["avg2028_over_avg2027"])


def odm_test(b, s, total):
    fill = np.minimum(1.0, s / b["slots"])
    ceiling = total - b["nv_rs_gw"] + b["nv_rs_gw"] * np.minimum(s / b["slots"], 5.0)
    short_gw = b["nv_rs_gw"] * (1 - fill)
    return {
        "slots_needed_k_p10_p50_p90": pct(b["slots"] / 1e3),
        "slots_supply_k_p10_p50_p90": pct(s / 1e3),
        "supply_over_need_p10_p50_p90": pct(s / b["slots"], 2),
        "p_odm_short": hround(float((s < b["slots"]).mean()), 3),
        "gw_short_p50_p90": [hround(float(np.median(short_gw)), 2), hround(float(np.percentile(short_gw, 90)), 2)],
        "odm_ceiling_gw_p10_p50_p90": pct(ceiling),
        "slots_per_month_needed_k_p10_p50_p90": pct(b["slots"] / 12 / 1e3, 2),
    }


res = {"basis": {
    "draws": N, "seed": int(P["seed"]), "unit": P["unit"], "inputs": inp_path, "chips": chip_path + " (v4.2)",
    "method": "racks = GW x rack-scale share / (packages per rack x facility kW per package) + server racks; "
              "ODM slots (GB300 rack = 1) vs exit-2026 capacity x ramp; liquid GW = rack-scale GW + server GW x liquid share"}}

by_year = {}
for y in YEARS:
    b = B[y]
    d = {
        "chips_gw_p10_p50_p90": pct(chips[y]),
        "nvidia_rack_scale_gw_p10_p50_p90": pct(b["nv_rs_gw"]),
        "nvidia_rack_scale_racks_k_p10_p50_p90": pct(b["nv_racks"] / 1e3),
        "racks_by_type_k_p50": {t: hround(float(np.median(r)) / 1e3, 1) for t, r in b["racks_by_type"].items()},
        "other_racks_k_p10_p50_p90": pct(b["racks_other"] / 1e3),
        "all_ai_racks_k_p10_p50_p90": pct(b["all_racks"] / 1e3),
        "units_m_p50": med(b["units_m"]),
        "liquid_gw_p10_p50_p90": pct(b["liquid_gw"]),
        "liquid_share_of_gw_p50": med(b["liquid_gw"] / chips[y], 3),
        "liquid_share_of_units_p50": med(b["liquid_units_m"] / b["units_m"], 3),
        "nvl72_value_b_p10_p50_p90": pct(b["nv_value_b"], 0),
        "rack_cooling_bom_b_p10_p50_p90": pct(b["cool_bom_b"], 2),
        "quick_disconnects_m_p10_p50_p90": pct(b["qd_m"], 1),
        "cold_plates_m_p10_p50_p90": pct(b["cold_plates_m"], 1),
        "nv_rack_it_gw_p50": med(b["rack_it_mw_nv"] / 1e3, 1),
    }
    if y in sup:
        d["odm"] = odm_test(b, sup[y], chips[y])
    by_year[y] = d
res["by_year"] = by_year

# 2026 calibration: NVL72-class racks vs forecasts and TrendForce value
b26 = B["2026"]
res["check_2026"] = {
    "nvl72_racks_k_p10_p50_p90": pct(b26["nv_racks"] / 1e3),
    "forecasts_k": {"KeyBanc": 60, "Nomura": 60, "Morgan Stanley": [70, 80], "KGI (Aug 2025)": [50, 60]},
    "nvl72_value_b_p10_p50_p90": pct(b26["nv_value_b"], 0),
    "trendforce_value_b": P["trendforce_nvl72_value_b"]["2026"],
    "jun2026_run_rate_x12_k": hround(O["jun2026_racks_per_month"] * 12 / 1e3, 1),
}

# 2027 at the vendor plan
bp = Bplan
res["plan_2027"] = {
    "plan_gw_p10_p50_p90": pct(plan27),
    "nvl72_racks_k_p10_p50_p90": pct(bp["nv_racks"] / 1e3),
    "nvl72_value_b_p10_p50_p90": pct(bp["nv_value_b"], 0),
    "trendforce_value_b": P["trendforce_nvl72_value_b"]["2027"],
    "odm": odm_test(bp, sup["2027"], plan27),
    "racks_growth_vs_2026_p50": med(bp["nv_racks"] / b26["nv_racks"], 2),
    "trendforce_growth": "+50% y/y (NVL72 racks, GB+VR)",
}
tf27 = P["trendforce_nvl72_value_b"]["2027"]
val_per_gw27 = B["2027"]["nv_value_b"] / B["2027"]["nv_rs_gw"]
res["trendforce_2027_value_implies"] = {
    "value_b_per_nvidia_rack_scale_gw_p10_p50_p90": pct(val_per_gw27, 1),
    "nvidia_rack_scale_gw_at_our_prices_p10_p50_p90": pct(tf27 / val_per_gw27, 1),
    "v42_nvidia_rack_scale_gw_p50": med(B["2027"]["nv_rs_gw"], 1),
    "plan_nvidia_rack_scale_gw_p50": med(Bplan["nv_rs_gw"], 1),
    "price_uplift_needed_at_plan_volume_p50": med(tf27 / Bplan["nv_value_b"], 2),
    "note": "TrendForce's > $710B 2027 NVL72 value (F) at our rack prices; read as volume or price above v4.2",
}
res["v42_2027_rack_growth_vs_2026_p50"] = med(B["2027"]["nv_racks"] / b26["nv_racks"], 2)
res["v42_2027_value_growth_vs_2026_p50"] = med(B["2027"]["nv_value_b"] / b26["nv_value_b"], 2)

# racks, QDs and rack-level cooling per facility GW by rack type (deterministic, at mode inputs)
pt = {}
for nm, per, kw, bom in [("GB300 NVL72", 72, 2.61, C["rack_bom_usd"]["gb"]), ("VR200 NVL72", 72, 4.0, C["rack_bom_usd"]["vr"]),
                         ("Rubin Ultra NVL72 (Oberon)", 72, 5.33, C["rack_bom_usd"]["vr"] * 1.1),
                         ("Kyber NVL144", 144, 5.33, C["rack_bom_usd"]["vr"] * 2.3), ("MI450 Helios", 72, 4.22, 72 * 650),
                         ("TPU 8t rack (64)", 64, 2.05, 64 * 650), ("Trainium 3 rack (48)", 48, 1.37, 48 * 650),
                         ("HGX B300 (24 per rack)", 24, 2.61, 24 * 650)]:
    rpg = 1e6 / (per * kw)
    pt[nm] = {"racks_per_gw": hround(rpg), "rack_facility_kw": hround(per * kw), "rack_it_kw_at_0.73": hround(per * kw * 0.73),
              "rack_cooling_musd_per_gw": hround(rpg * bom / 1e6), "qd_m_per_gw_at_450": hround(rpg * 450 / 1e6, 2)}
res["per_gw_by_rack_type"] = pt

# ---------------- ODM burn-in power (2027) ----------------
td = tri(O["test_days"])
racks_month = B["2027"]["nv_racks"] / 12
it_kw_rack = B["2027"]["rack_it_mw_nv"] * 1e3 / np.maximum(B["2027"]["nv_racks"], 1)
res["odm_test_power_2027"] = {
    "racks_per_month_k_p10_p50_p90": pct(racks_month / 1e3, 2),
    "rack_it_kw_p50": med(it_kw_rack, 0),
    "mw_under_test_p10_p50_p90": pct(racks_month * td / 30 * it_kw_rack / 1e3, 0),
    "note": "E: racks in burn-in at any time x rack IT power; ODM sites need this much liquid-cooled test power",
}

# ---------------- liquid cooling ----------------
cdu_gw = {y: B[y]["liquid_gw"] * it_over_fac * liq_heat * cdu_margin for y in YEARS}
slack = tri(C["slack_2026"])
growth = tri(C["cdu_capacity_growth_2027"])
sup27 = B["2026"]["liquid_gw"] * slack * growth
need27 = B["2027"]["liquid_gw"]
short27 = np.maximum(need27 - sup27, 0)
us27 = P["us_share_of_global_chips_p50"]["2027"]
head27 = P["us_power_headroom_gw_p50"]["2027"]
dl = C["delloro_liquid_market_b"]
usd_per_liq_gw = dl["2026"] / B["2026"]["liquid_gw"]
res["liquid_cooling"] = {
    "liquid_gw_2026_2027_2028_p50": [med(B[y]["liquid_gw"], 1) for y in YEARS],
    "liquid_growth_2027_p10_p50_p90": pct(need27 / B["2026"]["liquid_gw"], 2),
    "liquid_growth_2028_p10_p50_p90": pct(B["2028"]["liquid_gw"] / need27, 2),
    "cdu_rated_gw_needed_p50": [med(cdu_gw[y], 1) for y in YEARS],
    "cooling_supply_2027_gw_p10_p50_p90": pct(sup27),
    "p_cooling_short_2027": hround(float((short27 > 0).mean()), 3),
    "short_2027_gw_p50_p90_if_short": [hround(float(np.median(short27[short27 > 0])), 2) if (short27 > 0).any() else 0.0,
                                        hround(float(np.percentile(short27[short27 > 0], 90)), 2) if (short27 > 0).any() else 0.0],
    "us_short_2027_gw_p90": hround(float(np.percentile(short27 * us27, 90)), 2),
    "p_us_short_above_power_headroom_2027": hround(float((short27 * us27 > head27).mean()), 3),
    "us_power_headroom_2027_gw_p50": head27,
    "delloro_2026_market_b": dl["2026"],
    "delloro_implied_usd_b_per_liquid_gw_2026_p10_p50_p90": pct(usd_per_liq_gw, 2),
    "liquid_market_2027_at_2026_usd_per_gw_b_p10_p50_p90": pct(need27 * usd_per_liq_gw, 1),
    "liquid_market_2027_growth_needed_p50": med(need27 / B["2026"]["liquid_gw"], 2),
    "delloro_cagr_path_2027_b": hround(dl["2026"] * (dl["2030"] / dl["2026"]) ** 0.25, 1),
    "trendforce_unit_share": C["liquid_share_trendforce"],
    "note": "a cooling squeeze delays halls (power side), not chip output: racks wait for CDUs. 2027 US power headroom (gap model median, input us_power_headroom_gw_p50; v4.7) is the buffer.",
}

# parts per GW, 2026 vs 2027 (why parts grow slower than GW)
pp = {}
for y in YEARS:
    pp[y] = {"nvl_racks_per_nvl_gw": med(B[y]["nv_racks"] / B[y]["nv_rs_gw"], 0),
             "qd_m_per_nvl_gw": med(B[y]["qd_m"] / B[y]["nv_rs_gw"], 2),
             "rack_cooling_bom_b_per_liquid_gw": med(B[y]["cool_bom_b"] / B[y]["liquid_gw"], 3)}
res["parts_per_gw"] = pp
res["parts_growth_2027_vs_2026_p50"] = {
    "facility_gw": med(chips["2027"] / chips["2026"], 2),
    "nvl72_racks": med(B["2027"]["nv_racks"] / B["2026"]["nv_racks"], 2),
    "quick_disconnects": med(B["2027"]["qd_m"] / B["2026"]["qd_m"], 2),
    "cold_plates": med(B["2027"]["cold_plates_m"] / B["2026"]["cold_plates_m"], 2),
    "liquid_gw": med(B["2027"]["liquid_gw"] / B["2026"]["liquid_gw"], 2),
}

# ---------------- dollars ----------------
blended = MB["blended_price_per_gw_b"]
vp = tri(P["infra_content"]["vertiv_power_thermal_musd_per_mw"])
dol = {}
for y in YEARS:
    b = B[y]
    dol[y] = {
        "nvl72_value_b_p10_p50_p90": pct(b["nv_value_b"], 0),
        "rack_cooling_bom_b_p10_p50_p90": pct(b["cool_bom_b"], 2),
        "rack_cooling_b_per_facility_gw_p50": med(b["cool_bom_b"] / chips[y], 3),
        "liquid_cooling_market_b_at_delloro_2026_usd_per_gw_p50": med(b["liquid_gw"] * usd_per_liq_gw, 1),
        "power_thermal_gear_b_per_facility_gw_p50": med(vp * it_over_fac, 2),
        "power_thermal_gear_b_global_p10_p50_p90": pct(vp * it_over_fac * chips[y], 0),
        "share_of_it_price_per_gw": hround(float(np.median(vp * it_over_fac)) / blended[y][1], 3),
    }
res["dollars"] = dol

# ---------------- VR200 ramp slip (2027) ----------------
S = P["vr_slip_case"]
qs = np.array(S["vr_2027_quarter_shares"], dtype=float)
qs = qs / qs.sum()
pq = S["p_quarters"]
u = rng.random(N)
q = np.where(u < pq["0"], 0, np.where(u < pq["0"] + pq["1"], 1, 2))
lost_frac = np.where(q == 0, 0.0, np.where(q == 1, qs[-1], qs[-1] + qs[-2]))
backfill = tri(S["backfill_share"])
# 2028 liquid-cooling supply (added 2026-12-13 for the 2027-2028 depth check). Drawn here, after every other
# draw of the script, so no earlier result moves.
g28c = tri(C["cdu_capacity_growth_2028"])
sup28 = sup27 * g28c
need28 = B["2028"]["liquid_gw"]
short28 = np.maximum(need28 - sup28, 0)
res["liquid_cooling"].update({
    "cooling_supply_2028_gw_p10_p50_p90": pct(sup28),
    "liquid_gw_needed_2028_p10_p50_p90": pct(need28),
    "p_cooling_short_2028": hround(float((short28 > 0).mean()), 3),
    "short_2028_gw_p50_p90_if_short": [hround(float(np.median(short28[short28 > 0])), 2) if (short28 > 0).any() else 0.0,
                                        hround(float(np.percentile(short28[short28 > 0], 90)), 2) if (short28 > 0).any() else 0.0],
    "note_2028": "E: 2027 supply x CDU capacity growth in 2028 (no maker gives a 2028 number); need follows the model's 2028 chips and product mix",
})
vr_gw = B["2027"]["gw_by_product"]["r200"] + B["2027"]["gw_by_product"]["vr300"]
moved = vr_gw * lost_frac * (1 - backfill)
plan_tot = sum(P["gw_mix"]["2027"].values())
vr_part_of_haircut = S["already_in_v42_execution_haircut_gw"] * (P["gw_mix"]["2027"]["r200"] + P["gw_mix"]["2027"]["vr300"]) / plan_tot
moved_net = np.maximum(moved - vr_part_of_haircut, 0)
res["vr_slip_2027"] = {
    "vr_gw_2027_p10_p50_p90": pct(vr_gw),
    "p_slip_quarters": pq,
    "gw_moved_to_2028_all_draws_p50_p90_mean": [med(moved, 2), hround(float(np.percentile(moved, 90)), 2), hround(float(moved.mean()), 2)],
    "gw_moved_if_1q_p10_p50_p90": pct(moved[q == 1], 2),
    "gw_moved_if_2q_p10_p50_p90": pct(moved[q == 2], 2),
    "vr_part_of_v42_execution_haircut_gw": hround(vr_part_of_haircut, 2),
    "gw_moved_beyond_v42_haircut_if_1q_p50": med(moved_net[q == 1], 2),
    "gw_moved_beyond_v42_haircut_if_2q_p50": med(moved_net[q == 2], 2),
    "us_gw_moved_if_2q_p50": hround(float(np.median(moved_net[q == 2])) * us27, 2),
    "note": "a slip lowers 2027 chips (more chip-bound) and moves GW into 2028, where v4.2 is money-bound in 93% of draws",
}

json.dump(res, open(out_path, "w"), indent=1)
for y in YEARS:
    b = by_year[y]
    print(y, "chips", b["chips_gw_p10_p50_p90"], "| NV rs GW", b["nvidia_rack_scale_gw_p10_p50_p90"],
          "| NV racks k", b["nvidia_rack_scale_racks_k_p10_p50_p90"], b["racks_by_type_k_p50"],
          "| liquid GW", b["liquid_gw_p10_p50_p90"], "share GW/units", b["liquid_share_of_gw_p50"], b["liquid_share_of_units_p50"],
          "| value $B", b["nvl72_value_b_p10_p50_p90"])
    if "odm" in b:
        print("   odm", b["odm"])
print("check26", res["check_2026"])
print("plan27", json.dumps(res["plan_2027"]))
print("growth v4.2 racks/value", res["v42_2027_rack_growth_vs_2026_p50"], res["v42_2027_value_growth_vs_2026_p50"])
print("test power", res["odm_test_power_2027"])
print("liquid", json.dumps(res["liquid_cooling"]))
print("parts", json.dumps(res["parts_per_gw"]), json.dumps(res["parts_growth_2027_vs_2026_p50"]))
print("dollars", json.dumps(res["dollars"]))
print("slip", json.dumps(res["vr_slip_2027"]))
print("per GW", json.dumps(res["per_gw_by_rack_type"]))
