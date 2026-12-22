"""WP48 (2026-12-18): memory signals of 17-18 December 2026 against our memory path.
WP131 (2026-12-22) adds test 8: the quarter in which our standard DRAM and NAND price paths first fall,
against a broker view that has standard DRAM falling from 2Q27, and the 2027 average price and rent per bit
if our bear path turned two quarters earlier (an illustration; no model input moves).
WP52 (2026-12-18) adds test 7: 3Q26 smartphone production against our 2027 mobile DRAM bit demand, and how much
a deeper mobile fall adds to the 2027 standard DRAM surplus.
WP51 (2026-12-18) adds test 6: the NAND makers' capex discipline (no new Korean or Japanese NAND fab makes wafers
before 2029) against our 2028 NAND bit supply growth.
WP50 (2026-12-18) adds test 5: Micron's fab dates and capex mix against our Micron wafer adds, and the
November NAND contract fall against our NAND path (facts only; no model input moves).
WP49 (2026-12-18) adds a NAND part (test 4): Micron's view of industry NAND bit shipments and the
near-term NAND signals against our NAND path, and the 2028 NAND price at the WS24 rule.

Question: do the new signals move the memory path that the rent model and the street check use?
Three tests, all on outputs that exist (no model input moves):
  1. Bit growth: Micron's view of industry DRAM bit shipments ("low-20% range" in 2027 and 2028)
     against our total DRAM bit supply growth (WS24).
  2. The 2028 standard DRAM surplus if total bits grow at that pace, and the price fall that the
     WS24 rule (price elasticity of demand 0.3-0.5) then needs, against our base, bear and makers'
     cases; standard DRAM revenue in calendar 2028 against the base.
  3. Spot against contract: the 32 GB DDR5 RDIMM spot price against our server DRAM price per GB,
     and the spot price at which spot meets our 2027 contract price.
It also lists the contract cover (Micron's fiscal 2027-2028), the Chinese buyers' push to cut
long-term agreements and four items read with no effect on 2026-2030.

Usage (from ai-power-vs-chips/):
  python3 -I supply/dram/signals_check.py supply/dram/inputs/memory_signals.json supply/dram/out
Reads supply/dram/out/dram_balance.json, supply/dram/inputs/dram_inputs.json and
supply/dram/out/street_check.json. Writes signals_check.json and signals_check.md.
"""
import json
import math
import os
import sys
from decimal import Decimal, ROUND_HALF_UP
import os as _os, sys as _sys  # noqa: E401  WP109: one rounding rule for every script
_sys.path.insert(0, _os.path.join(_os.path.dirname(_os.path.abspath(__file__)), "..", "..", "lib"))
from hround import hround, hq  # noqa: E402  (lib/hround.py: round half-up on a tie, as the doc does)

HERE = os.getcwd()


def J(p):
    with open(os.path.join(HERE, p)) as f:
        return json.load(f)


def r(x, n=3):
    q = Decimal(1).scaleb(-n)
    return float(hq(Decimal(repr(x)), q))


def pct(x, n=1):
    return r(100 * x, n)


MS = json.load(open(sys.argv[1]))
OUT = sys.argv[2]
DB = J("supply/dram/out/dram_balance.json")
DI = J("supply/dram/inputs/dram_inputs.json")
SC = J("supply/dram/out/street_check.json")

bits = DB["bits"]
suff = DB["sufficiency"]["standard_dram"]
thr = DI["standard_dram"]["state_thresholds"]
P = DB["prices"]
low20 = MS["low_20s"]
EL = MS["elasticity"]


def state(s):
    if s < thr["binds_below"]:
        return "binds"
    if s > thr["loose_above"]:
        return "loose"
    return "tight"


def pctile(x, tri):
    """Where x sits in a P10/P50/P90 triple, by a normal fit (E)."""
    sd = (tri[2] - tri[0]) / (2 * 1.2815515655446004)
    z = (x - tri[1]) / sd
    return 0.5 * (1 + math.erf(z / math.sqrt(2)))


checks = []

# 1. Bit growth -----------------------------------------------------------------------------
bit_rows, pct_raw = {}, {}
for y in ("2027", "2028"):
    ours = bits["total_supply_growth"][y]
    pct_raw[y] = pctile(low20[1], ours)          # WP108: the text rounds once from this raw value, not from the store
    bit_rows[y] = {
        "ours_total_dram_bit_supply_growth": ours,
        "micron_industry_bit_shipment_growth": low20,
        "gap_p50_pts": r(100 * (ours[1] - low20[1]), 1),
        "micron_p50_percentile_in_ours": r(pct_raw[y], 3),
    }
tf27 = bits["checks"]["trendforce_total_bit_growth_2027"]

# 2. The 2028 surplus at the makers' pace -------------------------------------------------------
s27 = bits["hbm_share_of_bits"]["2027"][1]
gh28 = bits["hbm_bit_growth"]["2028"][1]
gs28 = bits["standard_supply_growth"]["2028"][1]
gt28 = bits["total_supply_growth"]["2028"][1]
suff28 = suff["2028"][1]


def g_std(g_tot):
    return (g_tot - s27 * gh28) / (1 - s27)


rec = g_std(gt28)
checks.append(["standard growth from total growth gives the model's own 2028 standard growth", abs(rec - gs28) < 0.01, r(rec, 4), gs28])
alt, alt_raw = [], []
for g in low20:
    gs = g_std(g)
    s = (1 + suff28) * (1 + gs) / (1 + gs28) - 1
    alt.append({"total_growth": g, "standard_growth": r(gs, 3), "surplus_2028": r(s, 4), "state": state(s)})
    alt_raw.append({"standard_growth": gs, "surplus_2028": s})   # WP108: the sums below use these, not the stores

# price fall that clears the surplus, shaped like the base path
base = P["standard_dram_base"]
idx = base["index_by_quarter_p50"]
avg27 = base["avg_2027_vs_3q26"][1]
exit_fall_base = 1 - idx["4Q28"] / avg27
avg_fall_base = 1 - base["avg_2028_vs_avg_2027"][1]
shape = avg_fall_base / exit_fall_base
eps_base_implied = suff28 / exit_fall_base
checks.append(["the base path's 2028 exit fall implies an elasticity inside 0.3-0.5", 0.3 <= eps_base_implied <= 0.5, r(eps_base_implied, 3), [0.3, 0.5]])
checks.append(["shape (average fall / exit fall) between 0.4 and 0.8", 0.4 < shape < 0.8, r(shape, 3), [0.4, 0.8]])

s_mid = alt_raw[1]["surplus_2028"]
s_lo, s_hi = alt_raw[0]["surplus_2028"], alt_raw[2]["surplus_2028"]
price_rows = []
for e in EL:
    f = max(0.0, s_mid) / e
    price_rows.append({"elasticity": e, "exit_fall": r(f, 3), "avg_2028_over_avg_2027": r(1 - shape * f, 3)})
ratio_mid = 1 - shape * max(0.0, s_mid) / EL[1]
ratio_lo = 1 - shape * max(0.0, s_hi) / EL[0]   # widest fall: highest surplus, lowest elasticity
ratio_hi = 1 - shape * max(0.0, s_lo) / EL[2]   # smallest fall
cases = SC["dram_2028_over_2027_by_case"]
pos = (ratio_mid - cases["base"]) / (cases["makers"] - cases["base"])

# calendar-2028 standard DRAM revenue against the base (price x bits)
rev_base = cases["base"] * (1 + gs28)
rev_alt = ratio_mid * (1 + alt_raw[1]["standard_growth"])
rev_alt_lo = ratio_lo * (1 + alt_raw[2]["standard_growth"])
rev_alt_hi = ratio_hi * (1 + alt_raw[0]["standard_growth"])

eps = {c: SC["micron"]["cases"][c]["fiscal_years"]["FY2028"]["eps"] for c in ("base", "bear", "makers")}

# calendar-2028 standard DRAM operating profit against the base (price less cost, times bits).
# Cost per bit in 3Q26 price units = the base 2028 average price x (1 - the base 2028 operating margin).
p28_base = base["avg_2028_vs_3q26"][1]
cost28 = p28_base * (1 - base["operating_margin_2028_p50"])
op_base = (p28_base - cost28) * (1 + gs28)


def op_alt(ratio, g_std_growth):
    return (ratio * avg27 - cost28) * (1 + g_std_growth)


op_mid = op_alt(ratio_mid, alt_raw[1]["standard_growth"]) / op_base
op_lo = op_alt(ratio_lo, alt_raw[2]["standard_growth"]) / op_base
op_hi = op_alt(ratio_hi, alt_raw[0]["standard_growth"]) / op_base

# 3. Spot against contract ------------------------------------------------------------------
sp = MS["spot"]
gb = sp["gb_per_module"]
spot_now = sp["latest_usd"] / gb
spot_peak = sp["peak_usd"] / gb
c27 = DB["ai_content_per_facility_gw_b"]["server_dram_usd_gb"]["2027"]
k4q26 = idx["4Q26"] / avg27
c4q26 = [x * k4q26 for x in c27]
meet = [x * gb for x in c27]
spot_rows = {
    "spot_usd_per_gb": {"peak": r(spot_peak, 2), "latest": r(spot_now, 2)},
    "fall_from_peak": r(1 - sp["latest_usd"] / sp["peak_usd"], 3),
    "contract_usd_per_gb_4q26": [r(x, 1) for x in c4q26],
    "contract_usd_per_gb_2027_avg": c27,
    "spot_over_contract_4q26": {"peak": r(spot_peak / c4q26[1], 2), "latest": r(spot_now / c4q26[1], 2)},
    "spot_over_contract_2027_avg": {"peak": r(spot_peak / c27[1], 2), "latest": r(spot_now / c27[1], 2)},
    "module_spot_that_meets_2027_contract_usd": [hround(x) for x in meet],
    "further_fall_to_meet": r(1 - meet[1] / sp["latest_usd"], 3),
}

# Commitments and the Chinese push ------------------------------------------------------------
mc = MS["micron_fq1_call"]
commit = {
    "micron_fy2027_committed": mc["fy2027_volume_committed"],
    "micron_fy2028_committed": mc["fy2028_volume_committed"],
    "micron_scas": mc["sca_count"],
    "micron_scas_with_china": mc["sca_with_china_customers"],
    "model_hbm_share_of_excess_taken": DI["shipments_for_rent"]["hbm_share_of_excess_taken"],
    "lta_rows_in_model": len(DI["lta"]["rows"]),
    "fq1_dram_price_qoq": mc["fq1_dram"]["price_qoq"],
    "model_4q26_contract_qoq_p50": DI["prices"]["standard_dram_qoq"]["base"]["4Q26"][1],
}

# 4. NAND (WP49) ----------------------------------------------------------------------------------
# Micron's view of industry NAND bit shipments, read as the bits buyers take, against our NAND path.
NS = MS["nand"]
ND = DI["nand"]
SH = DI["shipments_for_rent"]
nu = ND["undersupply_2026"][1]
ns27 = ND["bit_supply_growth_2027"][1]            # supply index 2027 (2026 = 1)
nd27 = ND["bit_demand_growth_2027"][1]
ns28 = SH["nand_bit_supply_growth_2028"][1]
nd28 = SH["nand_bit_demand_growth_2028"][1]
sold = DB["for_rent_model"]["bits_sold_index_2026_average_1"]["nand"]
ledger = DB["for_ledger"]["nand"]
n_suff27 = DB["sufficiency"]["nand_2027"]
base_r27, base_r28 = ledger["2027"]["ratio_p50"], ledger["2028"]["ratio_p50"]
rec27 = (1 - nu) * ns27 / nd27
checks.append(["NAND: P50 inputs give the model's 2027 NAND ratio (within 0.01)", abs(rec27 - base_r27) < 0.01, r(rec27, 4), base_r27])
sup28 = ns27 * ns28
checks.append(["NAND: P50 inputs give the model's 2028 NAND supply index (within 0.01)", abs(sup28 - ledger["2028"]["supply"][1]) < 0.01, r(sup28, 4), ledger["2028"]["supply"][1]])
ours_g27 = [x - 1 for x in sold["2027"]]
ours_g28_p50 = sold["2028"][1] / sold["2027"][1] - 1
m27, m28 = NS["read_2027"], NS["read_2028"]
n_alt, ns_raw = [], []
for i in range(3):
    w27 = 1 + m27[i]
    w28 = w27 * (1 + m28[i])
    n_alt.append({"micron_2027": m27[i], "micron_2028": m28[i],
                  "surplus_2027": r(ns27 / w27 - 1, 4), "surplus_2028": r(sup28 / w28 - 1, 4)})
    ns_raw.append(sup28 / w28 - 1)
ns_mid = ns_raw[1]                           # WP108: the sums below use the raw surplus, not the store
# our NAND price path and what the WS24 rule (elasticity 0.3-0.5) gives
NB = P["nand_base"]
navg27 = NB["avg_2027_vs_3q26"][1]
nexit_fall = 1 - NB["index_by_quarter_p50"]["4Q28"] / navg27
navg_fall = 1 - NB["avg_2028_vs_avg_2027"][1]
nshape = navg_fall / nexit_fall
checks.append(["NAND: shape (average fall / exit fall) between 0.4 and 1.0", 0.4 < nshape < 1.0, r(nshape, 3), [0.4, 1.0]])
nb_surplus28 = base_r28 - 1
n_eps_implied = nb_surplus28 / nexit_fall


def n_ratio_at(surplus, e):
    return 1 - nshape * max(0.0, surplus) / e


rule_ours = [r(n_ratio_at(nb_surplus28, e), 3) for e in EL]           # at our own 2028 surplus
rule_micron = [r(n_ratio_at(ns_mid, e), 3) for e in EL]               # at Micron's pace
bits28_ours = sold["2028"][1] / sold["2027"][1]
rev_base_n = NB["avg_2028_vs_avg_2027"][1] * bits28_ours
rev_rule_ours = n_ratio_at(nb_surplus28, EL[1]) * bits28_ours / rev_base_n
rev_rule_micron = n_ratio_at(ns_mid, EL[1]) * (1 + m28[1]) / rev_base_n
nand_out = {
    "ours": {"bit_supply_growth_2027": ND["bit_supply_growth_2027"], "bit_demand_growth_2027": ND["bit_demand_growth_2027"],
             "undersupply_2026": ND["undersupply_2026"], "bit_supply_growth_2028": SH["nand_bit_supply_growth_2028"],
             "bit_demand_growth_2028": SH["nand_bit_demand_growth_2028"],
             "bits_sold_growth_2027": [r(x, 3) for x in ours_g27], "bits_sold_growth_2028_p50": r(ours_g28_p50, 3),
             "ratio_2027_p50": base_r27, "p_surplus_2027": n_suff27["p_surplus"], "ratio_2028_p50": base_r28,
             "price_avg_2027_vs_3q26": navg27, "price_avg_2028_over_avg_2027": NB["avg_2028_vs_avg_2027"]},
    "at_micron_pace": n_alt,
    "price_2028": {"base_exit_fall": r(nexit_fall, 3), "shape_avg_over_exit_fall": r(nshape, 3),
                   "base_implied_elasticity": r(n_eps_implied, 3), "dram_rule_elasticity": EL,
                   "avg_2028_over_avg_2027_rule_at_our_surplus": rule_ours,
                   "avg_2028_over_avg_2027_rule_at_micron_pace": rule_micron},
    "revenue_2028_nand_vs_base": {"rule_at_our_surplus": r(rev_rule_ours, 3), "rule_at_micron_pace": r(rev_rule_micron, 3)},
    "signals": {"micron_text": NS["micron_industry_bit_shipment_growth_text"], "near_term": NS["near_term"],
                "micron_fq1_nand": NS["micron_fq1_nand"], "japan_ssd": NS["japan_ssd"], "already_in_model": NS["already_in_model"]},
}

# 5. Micron fabs, capex mix and the NAND contract turn (WP50) ---------------------------------------
MF = MS["micron_fabs"]
MW = DI["wafers"]["makers"]["Micron"]
mu_end26 = MW["end_2025"][1] + MW["add_2026"][1]
mu_g27 = MW["add_2027"][1] / mu_end26
mu_g28 = MW["add_2028"][1] / (mu_end26 + MW["add_2027"][1])
checks.append(["Micron: our wafer adds are positive in 2027 and larger in 2028 (fabs online mid-2027 and mid-2028)",
               0 < MW["add_2027"][1] < MW["add_2028"][1], [MW["add_2027"][1], MW["add_2028"][1]], "0 < add_2027 < add_2028"])
NCT = NS["contract_turn"]
fabs_out = {"facts": {k: MF[k] for k in ("dram_fabs", "nand_fab", "capex_mix", "capex_level", "why_low_20", "hbm")},
            "ours": MF["ours"],
            "micron_wafers_k_per_month": {"end_2026_p50": mu_end26, "add_2027": MW["add_2027"], "add_2028": MW["add_2028"]},
            "micron_wafer_growth_p50": {"2027": r(mu_g27, 3), "2028": r(mu_g28, 3)},
            "nand_contract_turn": NCT}

# 6. NAND makers' capex discipline (WP51) ------------------------------------------------------------
NMC = NS["makers_capex"]
first_new_fab = min(NMC["new_fab_output_year"].values())
ns27_g = ND["bit_supply_growth_2027"][1] - 1
ns28_g = SH["nand_bit_supply_growth_2028"][1] - 1
checks.append(["NAND capex: no new Korean or Japanese NAND fab makes wafers before 2029, and our 2028 NAND bit supply growth (P50) is below 2027's",
               first_new_fab >= 2029 and ns28_g < ns27_g, [first_new_fab, r(ns27_g, 3), r(ns28_g, 3)], "first new fab >= 2029; 2028 growth < 2027 growth"])
capex_out = {"facts": NMC["what"], "new_fab_output_year": NMC["new_fab_output_year"], "first_new_fab_output_year": first_new_fab,
             "ours_nand_bit_supply_growth_p50": {"2027": r(ns27_g, 3), "2028": r(ns28_g, 3)},
             "ours_nand_bit_supply_growth_2028_p10_p50_p90": [r(x - 1, 3) for x in SH["nand_bit_supply_growth_2028"]]}

# 7. Phones (WP52) ------------------------------------------------------------------------------------
PH = MS["phones"]
mob27 = DI["standard_dram"]["demand_growth_2027"]["mobile"]
mob_share = DI["standard_dram"]["demand_share_2026"]["mobile"]
checks.append(["Phones: our 2027 mobile DRAM bit demand falls at P50 (production fell 19.9% YoY in 3Q26)", mob27[1] < 1, mob27, "P50 < 1"])
# what a deeper mobile fall does to the 2027 standard DRAM balance at P50 (WS24: balance = supply / demand - 1)
bal27 = suff["2027"][1]
dem27_p50 = 1 + DB["demand"]["standard_demand_growth"]["2027"][1]
cut5 = mob_share * 0.05                 # 5 points of deeper mobile fall, in points of 2026 standard demand
cut10 = mob_share * (mob27[1] - 0.90)   # mobile bits fall 10% in 2027, not our P50


def bal_after(cut):
    return (1 + bal27) * dem27_p50 / (dem27_p50 - cut) - 1


phone_sens = {"mobile_share_2026": mob_share, "ours_mobile_2027_p10_p50_p90": mob27,
              "demand_cut_pts_of_2026_per_5pt_deeper_mobile_fall": r(100 * cut5, 2),
              "standard_balance_2027_p50": bal27,
              "standard_balance_2027_if_5pt_deeper": r(bal_after(cut5), 3),
              "standard_balance_2027_if_mobile_minus_10pct": r(bal_after(cut10), 3),
              "state_if_mobile_minus_10pct": state(bal_after(cut10))}
checks.append(["Phones: a 10% fall in 2027 mobile DRAM bits still leaves the 2027 standard DRAM balance short at P50",
               bal_after(cut10) < 0, r(bal_after(cut10), 3), "< 0"])
phones_out = {"facts": PH["what"], "q3_2026_units_m": PH["q3_2026_units_m"], "q3_2026_yoy": PH["q3_2026_yoy"],
              "fy2026_units_bn": PH["fy2026_units_bn"], "sensitivity": phone_sens}

verdict = [
    "Bit growth [E]: Micron's 'low-20%' view of industry DRAM bit shipments fits our 2027 ({:.1f}% P50) but sits below our 2028 range ({:.1f}% P50; P10 {:.1f}%); only about {:.0f}% of our 2028 draws are that low.".format(
        100 * bits["total_supply_growth"]["2027"][1], 100 * gt28, 100 * bits["total_supply_growth"]["2028"][0], 100 * pct_raw["2028"]),
    "2028 at the makers' pace [E]: the standard DRAM surplus falls from {:+.1f}% to {:+.1f}% ({:+.1f}% to {:+.1f}%), at the line between tight and loose ({}); the price that clears falls about {:.0f}% on the 2027 average, not {:.0f}% (base), near the makers' case ({:.3f} against {:.3f}).".format(
        100 * suff28, 100 * s_mid, 100 * s_lo, 100 * s_hi, alt[1]["state"], 100 * (1 - ratio_mid), 100 * (1 - cases["base"]), ratio_mid, cases["makers"]),
    "Revenue and profit [E]: standard DRAM revenue in calendar 2028 is {:.0f}% above our base at that pace (range {:+.0f}% to {:+.0f}%) and operating profit {:.0f}% above ({:+.0f}% to {:+.0f}%): fewer bits, much higher price.".format(
        100 * (rev_alt / rev_base - 1), 100 * (rev_alt_lo / rev_base - 1), 100 * (rev_alt_hi / rev_base - 1), 100 * (op_mid - 1), 100 * (op_lo - 1), 100 * (op_hi - 1)),
    "Spot [E]: server module spot fell {:.0f}% but is still {:.2f}x our 4Q26 contract price per GB; it meets our 2027 contract price near ${:,} a module, {:.0f}% below 7 December.".format(
        100 * spot_rows["fall_from_peak"], spot_rows["spot_over_contract_4q26"]["latest"], spot_rows["module_spot_that_meets_2027_contract_usd"][1], 100 * spot_rows["further_fall_to_meet"]),
    "NAND near term [E]: Micron's NAND risk flags, high NAND stock at Chinese consumer customers, a 20% fall in TLC wafer spot and Japan SSD price cuts of up to 60% fit our 2027 NAND surplus ({:+.1f}% at P50; a surplus in {:.0f}% of runs; contract prices fall from 1Q27).".format(
        100 * (base_r27 - 1), 100 * n_suff27["p_surplus"]),
    "NAND bit growth [E]: Micron's shape (2027 slower than 2028; read as {:.1f}% and {:.1f}%) is the reverse of ours (bits sold +{:.0f}% in 2027, +{:.0f}% in 2028). At Micron's pace 2027 is looser ({:+.1f}%) and 2028 near balance ({:+.1f}%, not {:+.1f}%).".format(
        100 * m27[1], 100 * m28[1], 100 * ours_g27[1], 100 * ours_g28_p50, 100 * n_alt[1]["surplus_2027"], 100 * ns_mid, 100 * nb_surplus28),
    "NAND price [E]: our 2028 NAND path (2028 average {:.2f} of 2027) is a set pace, not tied to our NAND balance: it implies a price elasticity of {:.2f}, against 0.3-0.5 in the DRAM rule. At the rule the 2028 average is {:.2f} of 2027 at our own surplus ({:.2f}-{:.2f}) and {:.2f} at Micron's pace; NAND revenue in calendar 2028 is then {:.0f}% or {:.0f}% above our base.".format(
        NB["avg_2028_vs_avg_2027"][1], n_eps_implied, rule_ours[1], rule_ours[0], rule_ours[2], rule_micron[1], 100 * (rev_rule_ours - 1), 100 * (rev_rule_micron - 1)),
    "NAND contract [E]: the November contract price of mainstream 128Gb MLC NAND fell 8.0% on the month, the first fall since late 2024, and TrendForce sees NAND contract prices turn down in 1Q27, with falls that may deepen through 2027. That fits our 2027 NAND path; it is also the main bear case for the 2028 NAND upside above.",
    "Micron fabs [E]: Micron's dates (ID1 and Tongluo in mid-2027; Japan and ID2 in mid-2028) are the same fabs as our Micron adds (+{:.0f}k wafers a month in 2027 and +{:.0f}k in 2028, or {:.0f}% and {:.0f}% on the year before) and within about a quarter of our timing. Construction nears half of FY2027 capex (about one-third in FY2026), so capex growth overstates near-term tool adds; this supports reading Micron's low-20% bit view as a capacity limit, not only as discipline [I].".format(
        MW["add_2027"][1], MW["add_2028"][1], 100 * mu_g27, 100 * mu_g28),
    "Phones [E]: smartphone production fell 19.9% YoY in 3Q26 (263 million) and TrendForce sees more pressure in 2027. Our 2027 mobile DRAM bit demand already falls {:.0f}% at P50 ({:+.0f}% to {:+.0f}%), so the signal fits our base. Mobile is {:.0f}% of 2026 standard DRAM bits, so each 5 points of deeper mobile fall cuts 2027 standard DRAM demand by about {:.2f} points of 2026 demand and moves our 2027 P50 balance from {:+.1f}% to {:+.1f}%; a 10% mobile fall moves it to {:+.1f}%. Both stay below zero, so phones soften the 2027 DRAM shortage but do not end it [I].".format(
        100 * (1 - mob27[1]), 100 * (mob27[0] - 1), 100 * (mob27[2] - 1), 100 * mob_share, 100 * cut5, 100 * bal27, 100 * bal_after(cut5), 100 * bal_after(cut10)),
    "NAND capex [E]: Samsung and SK hynix add little NAND wafer capacity before 2029 (Samsung limited for 18-24 months; SK hynix's M17 runs from 1H29; Kioxia and SanDisk's Kitakami from FY2029), so 2028 NAND bits come mostly from process migration. Our 2028 NAND bit supply growth ({:.0f}% at P50; {:.0f}-{:.0f}%) is already below 2027 ({:.1f}%), so this fits our supply side; with the makers holding wafers flat, it supports the WP49 read that our 2028 NAND price path ({:.2f} of 2027) is low. The November contract fall stays the bear case.".format(
        100 * ns28_g, 100 * (SH["nand_bit_supply_growth_2028"][0] - 1), 100 * (SH["nand_bit_supply_growth_2028"][2] - 1), 100 * ns27_g, NB["avg_2028_vs_avg_2027"][1]),
]

# WP131, test 8: when the standard DRAM price turns. Our paths against the lower of two broker views.
PQ = DB["prices_6dp"]
QS = ["4Q26", "1Q27", "2Q27", "3Q27", "4Q27", "1Q28", "2Q28", "3Q28", "4Q28"]
Y27 = ["1Q27", "2Q27", "3Q27", "4Q27"]


def first_fall(path, tol=0.005):
    for a, b in zip(QS, QS[1:]):
        if path[b] < path[a] * (1 - tol):
            return b
    return None


pq_base = PQ["standard_dram_base"]["index_by_quarter_p50"]
pq_bear = PQ["standard_dram_bear"]["index_by_quarter_p50"]
pq_nand = PQ["nand_base"]["index_by_quarter_p50"]
avg27_base = sum(pq_base[q] for q in Y27) / 4
avg27_bear = sum(pq_bear[q] for q in Y27) / 4
# The bear path with its turn two quarters earlier: its 4Q27, 1Q28 and 2Q28 values in 2Q27, 3Q27 and 4Q27.
early27 = [pq_bear["1Q27"], pq_bear["4Q27"], pq_bear["1Q28"], pq_bear["2Q28"]]
avg27_early = sum(early27) / 4
RPB27 = DB["for_rent_model"]["rent_per_bit_vs_now"]["standard_dram"]
rpb_base, rpb_bear = RPB27["base"]["2027"][1], RPB27["bear"]["2027"][1]
# Rent per bit on the line through our base and bear cases (P50), read at the early-turn average price.
rpb_early = rpb_bear + (avg27_early - avg27_bear) * (rpb_base - rpb_bear) / (avg27_base - avg27_bear)
assert r(avg27_base, 3) == DB["for_rent_model"]["price_index_year_average_vs_3q26_p50"]["standard_dram"]["2027"]
turn_out = {
    "_note": "Test 8 (WP131) [E]: an illustration on stored paths; no model input moves. The early-turn path is our bear path with its fall two quarters earlier. Rent per bit is read on the line through our base and bear cases.",
    "first_falling_quarter_p50": {"standard_dram_base": first_fall(pq_base), "standard_dram_bear": first_fall(pq_bear), "nand_base": first_fall(pq_nand)},
    "broker_low_view_first_falling_quarter": {"standard_dram": "2Q27", "nand": "1Q27"},
    "price_index_2027_average_vs_3q26_p50": {"base": r(avg27_base, 3), "bear": r(avg27_bear, 3), "bear_turn_two_quarters_earlier": r(avg27_early, 3)},
    "early_turn_path_2027_vs_3q26": [r(x, 3) for x in early27],
    "early_turn_2027_average_vs_base": r(avg27_early / avg27_base, 3),
    "rent_per_bit_2027_vs_now_p50": {"base": rpb_base, "bear": rpb_bear, "bear_turn_two_quarters_earlier": r(rpb_early, 2)},
    "label": "E",
}

out = {
    "about": "WP48: memory signals of 17-18 December 2026 against the WS24/WS25 memory path and the WP24 street check. No model input moves.",
    "as_of": MS["as_of"],
    "bit_growth": bit_rows,
    "trendforce_total_bit_growth_2027": tf27,
    "surplus_2028": {"base": suff28, "base_state": state(suff28), "at_makers_pace": alt,
                     "hbm_share_2027": s27, "hbm_growth_2028": gh28, "standard_growth_2028_base": gs28},
    "price_2028": {"shape_avg_over_exit_fall": r(shape, 3), "base_exit_fall": r(exit_fall_base, 3),
                   "base_implied_elasticity": r(eps_base_implied, 3), "by_elasticity": price_rows,
                   "avg_2028_over_avg_2027": {"at_makers_pace": [r(ratio_lo, 3), r(ratio_mid, 3), r(ratio_hi, 3)],
                                               "cases": cases},
                   "position_base_to_makers": r(pos, 3)},
    "revenue_2028_standard_dram_vs_base": [r(rev_alt_lo / rev_base, 3), r(rev_alt / rev_base, 3), r(rev_alt_hi / rev_base, 3)],
    "operating_profit_2028_standard_dram_vs_base": [r(op_lo, 3), r(op_mid, 3), r(op_hi, 3)],
    "cost_per_bit_2028_in_3q26_price_units": r(cost28, 3),
    "micron_fy2028_eps_by_case": eps,
    "micron_fy2028_street_range": SC["micron"]["street_range"]["fy2028"],
    "spot_vs_contract": spot_rows,
    "commitments": commit,
    "nand": nand_out,
    "micron_fabs": fabs_out,
    "nand_makers_capex": capex_out,
    "phones": phones_out,
    "price_turn": turn_out,
    "china_lta": MS["china_lta"],
    "also_read_no_change": MS["also_read_no_change"],
    "verdict": verdict,
    "checks": checks,
    "checks_failed": sum(1 for c in checks if not c[1]),
}
os.makedirs(OUT, exist_ok=True)
with open(os.path.join(OUT, "signals_check.json"), "w") as f:
    json.dump(out, f, indent=1)

L = ["# Memory signals of 17-18 December 2026 against our path (WP48, as of {})".format(MS["as_of"]), "",
     "Inputs: supply/dram/inputs/memory_signals.json (F, pages opened in full); every number computed here is E. No model input moves.", "",
     "## Bit growth: Micron's view against ours", "",
     "| Year | Ours: total DRAM bit supply growth, P10 / P50 / P90 | Micron: industry DRAM bit shipments | Gap at P50, points | Micron's 22% in our draws |",
     "|---|---|---|---|---|"]
for y in ("2027", "2028"):
    b = bit_rows[y]
    o = b["ours_total_dram_bit_supply_growth"]
    L.append("| {} | {:.1f}% / {:.1f}% / {:.1f}% | low-20% range (20-24%) | {:+.1f} | {:.0f}% of our draws are this low or lower |".format(
        y, 100 * o[0], 100 * o[1], 100 * o[2], b["gap_p50_pts"], 100 * pct_raw[y]))
L += ["", "TrendForce sees +{:.0f}% for 2027.".format(100 * tf27), "",
      "## 2028 at the makers' pace", "",
      "| Total DRAM bit growth 2028 | Standard DRAM bit growth | Standard DRAM surplus 2028 | State |",
      "|---|---|---|---|",
      "| Ours (P50) {:.1f}% | {:.1f}% | {:+.1f}% | {} |".format(100 * gt28, 100 * gs28, 100 * suff28, state(suff28))]
for a in alt:
    L.append("| {:.0f}% | {:.1f}% | {:+.1f}% | {} |".format(100 * a["total_growth"], 100 * a["standard_growth"], 100 * a["surplus_2028"], a["state"]))
L += ["", "Price fall that clears the 2028 surplus at 22% growth (WS24 rule; the base path's own shape, average fall / exit fall = {:.2f}):".format(shape), "",
      "| Price elasticity of demand | Exit fall, 4Q28 on the 2027 average | 2028 average / 2027 average |", "|---|---|---|"]
for p in price_rows:
    L.append("| {:.1f} | {:.1f}% | {:.3f} |".format(p["elasticity"], 100 * p["exit_fall"], p["avg_2028_over_avg_2027"]))
L += ["", "Our cases, 2028 average / 2027 average: base {:.3f}, bear {:.3f}, makers {:.3f}; at the makers' pace {:.3f} ({:.3f}-{:.3f}), {:.0f}% of the way from the base to the makers' case.".format(
    cases["base"], cases["bear"], cases["makers"], ratio_mid, ratio_lo, ratio_hi, 100 * pos),
      "Standard DRAM revenue in calendar 2028 against the base: {:.3f} ({:.3f}-{:.3f}).".format(rev_alt / rev_base, rev_alt_lo / rev_base, rev_alt_hi / rev_base),
      "Standard DRAM operating profit in calendar 2028 against the base: {:.3f} ({:.3f}-{:.3f}); cost per bit {:.3f} of the 3Q26 price (from the base 2028 margin).".format(op_mid, op_lo, op_hi, cost28),
      "Micron FY2028 EPS in the street check: base {:.1f}, bear {:.1f}, makers {:.1f}; the Street {:.1f}-{:.2f}.".format(eps["base"], eps["bear"], eps["makers"], *SC["micron"]["street_range"]["fy2028"]),
      "", "## Spot against contract", "",
      "| Measure | Value |", "|---|---|",
      "| 32 GB DDR5 RDIMM spot, $ per GB: autumn peak / 7 December | {:.2f} / {:.2f} |".format(hround(spot_peak, 2), hround(spot_now, 2)),
      "| Our server DRAM contract, $ per GB: 4Q26 / 2027 average (P50) | {:.1f} / {:.1f} |".format(c4q26[1], c27[1]),
      "| Spot over our 4Q26 contract: peak / now | {:.2f}x / {:.2f}x |".format(spot_rows["spot_over_contract_4q26"]["peak"], spot_rows["spot_over_contract_4q26"]["latest"]),
      "| Module spot that meets our 2027 contract price, $ (P10-P90) | {:,} ({:,}-{:,}) |".format(meet_p50 := spot_rows["module_spot_that_meets_2027_contract_usd"][1], spot_rows["module_spot_that_meets_2027_contract_usd"][0], spot_rows["module_spot_that_meets_2027_contract_usd"][2]),
      "| Further fall from 7 December to meet it | {:.0f}% |".format(100 * spot_rows["further_fall_to_meet"]),
      "", "## Contract cover", "",
      "- Micron: {:.0f}% of fiscal 2027 volume and about {:.0f}% of fiscal 2028 committed; {} SCAs, {} with China-based customers. FQ1 DRAM price about +{:.0f}% on the quarter (our 4Q26 contract path: +{:.1f}%).".format(
          100 * commit["micron_fy2027_committed"], 100 * commit["micron_fy2028_committed"], commit["micron_scas"], commit["micron_scas_with_china"], 100 * commit["fq1_dram_price_qoq"], 100 * commit["model_4q26_contract_qoq_p50"]),
      "- Chinese clouds (Alibaba, ByteDance, Tencent): {}; {}".format(MS["china_lta"]["what"], MS["china_lta"]["status"]),
      "", "## Also read, no change in 2026-2030", ""]
for a in MS["also_read_no_change"]:
    L.append("- {}: {}.".format(a["what"], a["effect"]))
L += ["", "## NAND (WP49)", "",
      "| Test | Ours [E] | At Micron's pace [E] |", "|---|---|---|",
      "| Bit growth 2027 (bits sold) | {:.0f}% ({:.0f}-{:.0f}%) | {:.1f}% ({:.0f}-{:.0f}%) |".format(100 * ours_g27[1], 100 * ours_g27[0], 100 * ours_g27[2], 100 * m27[1], 100 * m27[0], 100 * m27[2]),
      "| Bit growth 2028 (bits sold, P50) | {:.0f}% | {:.1f}% ({:.0f}-{:.0f}%) |".format(100 * ours_g28_p50, 100 * m28[1], 100 * m28[0], 100 * m28[2]),
      "| NAND surplus 2027 | {:+.1f}% (surplus in {:.0f}% of runs) | {:+.1f}% ({:+.1f}% to {:+.1f}%) |".format(hround(100 * (base_r27 - 1), 1), hround(100 * n_suff27["p_surplus"], 0), hround(100 * n_alt[1]["surplus_2027"], 1), hround(100 * n_alt[2]["surplus_2027"], 1), hround(100 * n_alt[0]["surplus_2027"], 1)),
      "| NAND surplus 2028 | {:+.1f}% | {:+.1f}% ({:+.1f}% to {:+.1f}%) |".format(100 * nb_surplus28, 100 * ns_mid, 100 * n_alt[2]["surplus_2028"], 100 * n_alt[0]["surplus_2028"]),
      "| 2028 average NAND price / 2027 average | {:.2f} (our set pace; implied elasticity {:.2f}) | {:.2f} at the WS24 rule ({:.2f} at our own surplus) |".format(NB["avg_2028_vs_avg_2027"][1], n_eps_implied, rule_micron[1], rule_ours[1]),
      "| NAND revenue, calendar 2028, against the base | 1.00 | {:.2f} ({:.2f} at our own surplus) |".format(rev_rule_micron, rev_rule_ours),
      "", "Signals [F]: " + NS["near_term"] + ". Japan: " + NS["japan_ssd"]["what"] + "; " + NS["japan_ssd"]["context"] + ".",
      "Already in the model: " + NS["already_in_model"] + ".",
      "Contract turn [F]: " + NCT["what"] + "; TrendForce: " + NCT["trendforce"] + "."]
L += ["", "## Micron fabs and capex mix (WP50)", "",
      "| Item | Micron [F] | Ours [E] |", "|---|---|---|",
      "| DRAM fabs | {} | {} |".format(MF["dram_fabs"], MF["ours"]),
      "| Micron wafer growth on the year before (P50) | - | 2027 {:.0f}%, 2028 {:.0f}% (end-2026 base {:.0f}k wafers a month) |".format(100 * mu_g27, 100 * mu_g28, mu_end26),
      "| NAND fab | {} | in the 2028 NAND supply range |".format(MF["nand_fab"]),
      "| Capex mix | {}; {} | not modeled (wafer adds are set by fab) |".format(MF["capex_mix"], MF["capex_level"]),
      "| Why low-20% bit growth | {} | our 2028 DRAM bit growth is higher (see the bit-growth table) |".format(MF["why_low_20"]),
      "| HBM | {} | fits our 2027 HBM path |".format(MF["hbm"])]
L += ["", "## NAND makers' capex (WP51)", "",
      "Facts [F]: " + NMC["what"], "",
      "First new Korean or Japanese NAND fab output: {}. Our NAND bit supply growth at P50 [E]: 2027 {:.1f}%, 2028 {:.1f}%.".format(first_new_fab, 100 * ns27_g, 100 * ns28_g)]
L += ["", "## Phones (WP52)", "",
      "Facts [F]: " + PH["what"], "",
      "Our 2027 mobile DRAM bit demand [E]: {:.2f} / {:.2f} / {:.2f} of 2026 (P10 / P50 / P90); mobile is {:.0f}% of 2026 standard DRAM bits. 2027 standard DRAM balance at P50 [E]: {:+.1f}% in our base, {:+.1f}% if mobile falls 5 points more, {:+.1f}% if mobile falls 10%.".format(
          mob27[0], mob27[1], mob27[2], 100 * mob_share, 100 * bal27, 100 * bal_after(cut5), 100 * bal_after(cut10))]
L += ["", "## When the standard DRAM price turns (WP131)", "",
      "A broker view (via Yonhap and TrendForce, 22 December 2026) [F, secondary] has NAND prices falling from 1Q27 and standard DRAM prices from 2Q27. Ours [E]: the first falling quarter at P50 is {} for NAND, {} for standard DRAM in the base case and {} in the bear case.".format(
          turn_out["first_falling_quarter_p50"]["nand_base"], turn_out["first_falling_quarter_p50"]["standard_dram_base"], turn_out["first_falling_quarter_p50"]["standard_dram_bear"]), "",
      "| Standard DRAM, 2027 (P50) | Base | Bear | Bear path, turn two quarters earlier |", "|---|---|---|---|",
      "| Average price against 3Q26 | {:.3f} | {:.3f} | {:.3f} |".format(r(avg27_base, 3), r(avg27_bear, 3), r(avg27_early, 3)),
      "| Rent per bit against now | {:.2f} | {:.2f} | {:.2f} |".format(rpb_base, rpb_bear, r(rpb_early, 2)), "",
      "The early-turn path is an illustration [E]: our bear path with its fall two quarters earlier ({}); its 2027 average is {:.3f} of the base average. No model input moves.".format(
          " / ".join("{:.3f}".format(r(x, 3)) for x in early27), r(avg27_early / avg27_base, 3))]
L += ["", "## Verdict", ""] + ["- " + v for v in verdict]
L += ["", "Checks: {} of {} pass.".format(len(checks) - out["checks_failed"], len(checks))]
with open(os.path.join(OUT, "signals_check.md"), "w") as f:
    f.write("\n".join(L) + "\n")
print("checks failed", out["checks_failed"])
for v in verdict:
    print(v)
