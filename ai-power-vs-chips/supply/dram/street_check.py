#!/usr/bin/env python3
"""
WP24 (2026-12-18): the memory makers. What the Street prices, against our memory path.

Question: do the Street's earnings estimates and the share price of the memory makers carry a
different memory cycle from ours (the WS24 memory balance and the rent model)?

Method
  1. Monthly paths, July 2026 to December 2028, for standard DRAM, HBM and NAND:
     - price index (3Q26 = 1): the quarterly contract-price index of WS24 for standard DRAM and NAND,
       a price fixed for each calendar year for HBM (yearly contracts);
     - bits sold against the 3Q26 run rate (the rent model's yearly volume, set at mid-year and joined
       geometrically);
     - cost per bit, set so that the base case gives the rent model's 2027 and 2028 rent per bit at
       Micron's margins. The same cost path is used in every case.
  2. Four cases. base: TrendForce's base direction (turn in 1Q28), our pace. bear: TrendForce's bear
     case (turn in 4Q27; HBM bits only as the chip count needs; 2028 HBM price cut). makers: the
     shortage lasts through 2030. half: the 2028 DRAM average is half the 2027 average (the size of
     the calls of GF Securities and Bernstein), NAND and HBM as in the bear case. Where the rent model
     gives a case only as rent per bit (NAND in all cases, HBM in 2028), the price is solved from it.
  3. Micron: revenue and operating profit by product, summed by fiscal quarter (September-November =
     FQ1). EPS = operating profit x f / diluted shares; f is set on FQ4 FY2026 (revenue $54.23B,
     EPS $33.42), so it carries tax and other income at that quarter's rate.
  4. Korea: SK hynix and Samsung memory operating profit by calendar year, in KRW at the rate that
     rent_inputs.json used, plus Samsung's non-memory profit (E), against the combined consensus.
  5. What the share price implies: the normalized EPS from fiscal 2029 at which the price equals the
     value of the rest of the FY2027 and the FY2028 consensus (after capex, by a cash conversion) plus
     a multiple on that EPS. Set against the Street's FY2030 EPS and the rent model's 2030 memory rent
     (the rule, not a memory balance).

Labels: inputs from memory_street.json are F2 (search results); everything computed here is E.
Reads: supply/dram/inputs/memory_street.json; supply/dram/out/dram_balance.json;
supply/rent/inputs/rent_inputs.json; supply/rent/out/rent_balance.json.
Writes: supply/dram/out/street_check.json and supply/dram/out/street_check.md.
Run from ai-power-vs-chips/:  python3 -I supply/dram/street_check.py
"""
import itertools
import json
import os
from decimal import Decimal, ROUND_HALF_UP

ROOT = os.getcwd()


def J(p):
    with open(os.path.join(ROOT, p), encoding="utf-8") as f:
        return json.load(f)


def r(x, n=3):
    return float(Decimal(str(x)).quantize(Decimal(1).scaleb(-n), rounding=ROUND_HALF_UP))


S = J("supply/dram/inputs/memory_street.json")
D = J("supply/dram/out/dram_balance.json")
RI = J("supply/rent/inputs/rent_inputs.json")
RB = J("supply/rent/out/rent_balance.json")

PRODUCTS = ("dram", "hbm", "nand")
N_MONTHS = 30                                     # t = 0 is July 2026; t = 29 is December 2028
MONTHS = [(2026 + (6 + t) // 12, (6 + t) % 12 + 1) for t in range(N_MONTHS)]
T_MID_3Q26, T_MID_2027, T_MID_2028 = 1.0, 11.5, 23.5


def qlab(y, m):
    return "%dQ%02d" % ((m - 1) // 3 + 1, y % 100)


def t_of(y, m):
    return (y - 2026) * 12 + (m - 7)


def months(y0, m0, y1, m1):
    return list(range(t_of(y0, m0), t_of(y1, m1) + 1))


FQ = {"FQ1_FY27": months(2026, 9, 2026, 11), "FQ2_FY27": months(2026, 12, 2027, 2),
      "FQ3_FY27": months(2027, 3, 2027, 5), "FQ4_FY27": months(2027, 6, 2027, 8)}
FY = {"FY2027": months(2026, 9, 2027, 8), "FY2028": months(2027, 9, 2028, 8)}
CY = {"2027": months(2027, 1, 2027, 12), "2028": months(2028, 1, 2028, 12)}
assert len(FY["FY2027"]) == 12 and len(FY["FY2028"]) == 12 and len(CY["2028"]) == 12

# ------------------------------------------------------------------ model inputs (from WS24 and the rent model)
PX = D["prices"]
FR = D["for_rent_model"]
P_AVG = FR["price_index_year_average_vs_3q26_p50"]          # yearly average price, 3Q26 = 1 (base)
RPB = FR["rent_per_bit_vs_now"]                              # rent per bit, base and cases (DRAM)
VOL = FR["volume_vs_3q26_run_rate"]                          # bits sold against the 3Q26 run rate
CASES_RI = RI["cases"]


def mid(tr):
    return tr[1] if isinstance(tr, list) else tr


LINK = {l["id"]: l for l in RI["links"]}


def part(link_id, who):
    for p in LINK[link_id]["parts"]:
        if p["who"] == who:
            return {"rev": mid(p["revenue"]), "m0": mid(p["margin_now"]), "n": mid(p["margin_normal"])}
    raise KeyError((link_id, who))


MAKERS = {
    "micron": {"dram": part("memory_dram", "Micron"), "hbm": part("memory_hbm", "Micron HBM (not measured)"),
               "nand": part("memory_nand", "Micron NAND")},
    "sk_hynix": {"dram": part("memory_dram", "SK hynix"), "hbm": part("memory_hbm", "SK hynix HBM (not measured)"),
                 "nand": part("memory_nand", "SK hynix NAND (with Solidigm)")},
    "samsung_memory": {"dram": part("memory_dram", "Samsung memory"), "hbm": part("memory_hbm", "Samsung HBM (not measured)"),
                       "nand": part("memory_nand", "Samsung NAND")},
}
# Micron's parts scaled so that the run rate equals FQ4 FY2026 revenue x 4 (the parts are P50s of a split)
MU = S["micron"]
mu_run = 4 * MU["fq4_fy2026"]["revenue_b"]
mu_parts = sum(v["rev"] for v in MAKERS["micron"].values())
for v in MAKERS["micron"].values():
    v["rev"] *= mu_run / mu_parts

# ------------------------------------------------------------------ cost per bit, set on the base case at Micron's margins
#   rent per bit (3Q26 = 1):  m = ((1 - n) p - k (1 - M0)) / (M0 - n)   ->   k = ((1 - n) p - m (M0 - n)) / (1 - M0)
BASE_M = {"dram": {y: mid(RPB["standard_dram"]["base"][y]) for y in ("2027", "2028")},
          "nand": {y: mid(RPB["nand"]["base"][y]) for y in ("2027", "2028")},
          "hbm": {y: mid(RPB["hbm"]["base"][y]) for y in ("2027", "2028")}}
BASE_P = {"dram": P_AVG["standard_dram"], "nand": P_AVG["nand"], "hbm": P_AVG["hbm"]}
K = {}
for p in PRODUCTS:
    mp = MAKERS["micron"][p]
    K[p] = {y: ((1 - mp["n"]) * BASE_P[p][y] - BASE_M[p][y] * (mp["m0"] - mp["n"])) / (1 - mp["m0"]) for y in ("2027", "2028")}


def price_from_rent(p, y, m_case):
    """Yearly average price index that gives rent per bit m_case at Micron's margins and the base cost path."""
    mp = MAKERS["micron"][p]
    return (m_case * (mp["m0"] - mp["n"]) + K[p][y] * (1 - mp["m0"])) / (1 - mp["n"])


def geo_path(v27, v28, v0=1.0):
    """Monthly index: v0 at mid-3Q26, v27 at mid-2027, v28 at mid-2028; geometric in between and after."""
    out = []
    for t in range(N_MONTHS):
        if t <= T_MID_2027:
            out.append(v0 * (v27 / v0) ** ((t - T_MID_3Q26) / (T_MID_2027 - T_MID_3Q26)))
        else:
            out.append(v27 * (v28 / v27) ** ((t - T_MID_2027) / (T_MID_2028 - T_MID_2027)))
    return out


def quarterly(path):
    return [1.0 if (y, m) <= (2026, 9) else path[qlab(y, m)] for (y, m) in MONTHS]


def yearly(px):
    return [px.get(str(y), 1.0) for (y, m) in MONTHS]


def year_avg(series, y):
    ts = CY[str(y)]
    return sum(series[t] for t in ts) / len(ts)


# ------------------------------------------------------------------ the four cases
OV_MAK = CASES_RI["memory_shortage_to_2030"]["over"]
OV_BEAR = CASES_RI["memory_turns_in_4q27"]["over"]
DR_BASE = quarterly(PX["standard_dram_base"]["index_by_quarter_p50"])
DR_BEAR = quarterly(PX["standard_dram_bear"]["index_by_quarter_p50"])
DR_MAK = quarterly(PX["standard_dram_makers"]["index_by_quarter_p50"])
NAND_BASE = quarterly(PX["nand_base"]["index_by_quarter_p50"])


def nand_case(over):
    """Base NAND quarterly shape, scaled each year so that the yearly rent per bit is the case's."""
    phi = {}
    for y in ("2027", "2028"):
        p_case = price_from_rent("nand", y, mid(over["memory_nand"]["mult_override"][y]))
        phi[y] = p_case / year_avg(NAND_BASE, y)
    return [v * phi.get(str(MONTHS[t][0]), 1.0) for t, v in enumerate(NAND_BASE)], phi


NAND_BEAR, PHI_BEAR = nand_case(OV_BEAR)
NAND_MAK, PHI_MAK = nand_case(OV_MAK)
HBM_P = {
    "base": {"2027": BASE_P["hbm"]["2027"], "2028": BASE_P["hbm"]["2028"]},
    "bear": {y: price_from_rent("hbm", y, mid(OV_BEAR["memory_hbm"]["mult_override"][y])) for y in ("2027", "2028")},
    "makers": {y: price_from_rent("hbm", y, mid(OV_MAK["memory_hbm"]["mult_override"][y])) for y in ("2027", "2028")},
}
# half: 2027 as the bear case; 2028 the bear's 2028 shape scaled to half the 2027 average
avg27_bear = year_avg(DR_BEAR, 2027)
s_half = 0.5 * avg27_bear / year_avg(DR_BEAR, 2028)
DR_HALF = [v * (s_half if MONTHS[t][0] == 2028 else 1.0) for t, v in enumerate(DR_BEAR)]

V = {p: {y: mid(VOL[{"dram": "standard_dram", "hbm": "hbm", "nand": "nand"}[p]][y]) for y in ("2027", "2028")} for p in PRODUCTS}
V_MAK = {"dram": {"2027": V["dram"]["2027"], "2028": mid(OV_MAK["memory_dram"]["vol_path"]["2028"])},
         "hbm": {y: mid(OV_MAK["memory_hbm"]["vol_path"][y]) for y in ("2027", "2028")}, "nand": V["nand"]}
V_BEAR = {"dram": V["dram"], "hbm": {y: mid(OV_BEAR["memory_hbm"]["vol_path"][y]) for y in ("2027", "2028")}, "nand": V["nand"]}


def case_paths(dram, nand, hbm_px, vols):
    return {
        "price": {"dram": dram, "nand": nand, "hbm": yearly(hbm_px)},
        "vol": {p: geo_path(vols[p]["2027"], vols[p]["2028"]) for p in PRODUCTS},
    }


CASES = {
    "base": case_paths(DR_BASE, NAND_BASE, HBM_P["base"], V),
    "bear": case_paths(DR_BEAR, NAND_BEAR, HBM_P["bear"], V_BEAR),
    "makers": case_paths(DR_MAK, NAND_MAK, HBM_P["makers"], V_MAK),
    "half": case_paths(DR_HALF, NAND_BEAR, HBM_P["bear"], V_BEAR),
}
COST = {p: geo_path(K[p]["2027"], K[p]["2028"]) for p in PRODUCTS}


def maker_months(maker, case):
    c = CASES[case]
    rev, op = [0.0] * N_MONTHS, [0.0] * N_MONTHS
    by_p = {}
    for p in PRODUCTS:
        mp = MAKERS[maker][p]
        rp = [mp["rev"] / 12 * c["price"][p][t] * c["vol"][p][t] for t in range(N_MONTHS)]
        cp = [mp["rev"] / 12 * (1 - mp["m0"]) * c["vol"][p][t] * COST[p][t] for t in range(N_MONTHS)]
        by_p[p] = rp
        for t in range(N_MONTHS):
            rev[t] += rp[t]
            op[t] += rp[t] - cp[t]
    return rev, op, by_p


def total(series, ts):
    return sum(series[t] for t in ts)


# ------------------------------------------------------------------ Micron
SHARES = MU["fy2026"]["net_income_non_gaap_b"] / MU["fy2026"]["eps_non_gaap"]
op_run_q = sum(v["rev"] * v["m0"] for v in MAKERS["micron"].values()) / 4
F_EPS = MU["fq4_fy2026"]["eps_non_gaap"] * SHARES / op_run_q           # net income per $ of operating profit
fq1 = MU["fq1_fy2027"]
street = {e["id"]: e for e in MU["street_eps"]}
cons = street[S["valuation"]["eps_basis"]]

mu = {"shares_b": r(SHARES, 4), "f_net_income_per_op": r(F_EPS, 4),
      "run_rate_fq4_fy2026": {"revenue_b": r(mu_run / 4, 2), "op_b": r(op_run_q, 2),
                              "op_margin": r(op_run_q / (mu_run / 4), 3)},
      "mix_3q26": {p: r(MAKERS["micron"][p]["rev"] / mu_run, 3) for p in PRODUCTS},
      "cases": {}}
for case in CASES:
    rev, op, by_p = maker_months("micron", case)
    q = {k: {"revenue_b": r(total(rev, ts), 1), "eps": r(total(op, ts) * F_EPS / SHARES, 2)} for k, ts in FQ.items()}
    fy = {k: {"revenue_b": r(total(rev, ts), 1), "op_b": r(total(op, ts), 1), "eps": r(total(op, ts) * F_EPS / SHARES, 2)}
          for k, ts in FY.items()}
    eps27_mixed = fq1["eps_non_gaap"] + sum(total(op, FQ[k]) for k in ("FQ2_FY27", "FQ3_FY27", "FQ4_FY27")) * F_EPS / SHARES
    mix_fy28 = {p: r(total(by_p[p], FY["FY2028"]) / total(rev, FY["FY2028"]), 3) for p in PRODUCTS}
    mu["cases"][case] = {
        "fiscal_quarters": q, "fiscal_years": fy,
        "eps_fy2027_with_actual_fq1": r(eps27_mixed, 2),
        "eps_fy2028_over_fy2027": r(fy["FY2028"]["eps"] / eps27_mixed, 3),
        "eps_fy2028_if_street_fy2027": r(cons["fy2027"] * fy["FY2028"]["eps"] / eps27_mixed, 1),
        "revenue_mix_fy2028": mix_fy28,
        "exit_4q28_dram_vs_fy2028_avg": r(CASES[case]["price"]["dram"][t_of(2028, 12)] /
                                          (total(CASES[case]["price"]["dram"], FY["FY2028"]) / 12), 3),
    }
b = mu["cases"]["base"]
mu["checks_against_reported"] = {
    "fq1_fy2027_revenue_model_b": b["fiscal_quarters"]["FQ1_FY27"]["revenue_b"], "fq1_fy2027_revenue_reported_b": fq1["revenue_b"],
    "fq1_fy2027_eps_model": b["fiscal_quarters"]["FQ1_FY27"]["eps"], "fq1_fy2027_eps_reported": fq1["eps_non_gaap"],
    "fq2_fy2027_revenue_model_b": b["fiscal_quarters"]["FQ2_FY27"]["revenue_b"],
    "fq2_fy2027_guide_b": [MU["fq2_fy2027_guide"]["revenue_b"] - MU["fq2_fy2027_guide"]["range_b"],
                           MU["fq2_fy2027_guide"]["revenue_b"], MU["fq2_fy2027_guide"]["revenue_b"] + MU["fq2_fy2027_guide"]["range_b"]],
}
mu["street"] = [{"who": e["who"], **{k: e[k] for k in ("fy2027", "fy2028", "fy2030") if k in e},
                 **({"fy2028_over_fy2027": r(e["fy2028"] / e["fy2027"], 3)} if "fy2027" in e and "fy2028" in e else {})}
                for e in MU["street_eps"]]
st28 = [e["fy2028"] for e in MU["street_eps"] if "fy2028" in e]
st27 = [e["fy2027"] for e in MU["street_eps"] if "fy2027" in e]
mu["street_range"] = {"fy2027": [min(st27), max(st27)], "fy2028": [min(st28), max(st28)]}

# ------------------------------------------------------------------ Korea
KR = S["korea"]
fx = S["fx_krw_per_usd"] / 1000.0                                      # $B -> KRW trillion
nonmem = KR["samsung_non_memory_op_krw_t_year"]
run_rate = 4 * (KR["run_rate_3q26_krw_t"]["sk_hynix_op_quarter"] + KR["run_rate_3q26_krw_t"]["samsung_ds_op_quarter"]) + nonmem["value"]
kr = {"fx_krw_per_usd": S["fx_krw_per_usd"], "run_rate_3q26_combined_krw_t": r(run_rate, 1),
      "consensus_2027_krw_t": KR["combined_op_2027_krw_t"]["value"],
      "consensus_2027_over_run_rate": r(KR["combined_op_2027_krw_t"]["value"] / run_rate, 3), "cases": {}}
for case in CASES:
    out = {}
    for y, ts in CY.items():
        hy = total(maker_months("sk_hynix", case)[1], ts) * fx
        sm = total(maker_months("samsung_memory", case)[1], ts) * fx
        out[y] = {"sk_hynix_krw_t": r(hy, 1), "samsung_memory_krw_t": r(sm, 1),
                  "combined_with_non_memory_krw_t": [r(hy + sm + nonmem["range"][0], 1), r(hy + sm + nonmem["value"], 1),
                                                     r(hy + sm + nonmem["range"][1], 1)]}
    out["2027_over_consensus"] = r(out["2027"]["combined_with_non_memory_krw_t"][1] / KR["combined_op_2027_krw_t"]["value"], 3)
    out["2028_over_2027"] = r(out["2028"]["combined_with_non_memory_krw_t"][1] / out["2027"]["combined_with_non_memory_krw_t"][1], 3)
    kr["cases"][case] = out

# ------------------------------------------------------------------ price views against our cases (DRAM, calendar averages)
views = []
ours = {case: r(year_avg(CASES[case]["price"]["dram"], 2028) / year_avg(CASES[case]["price"]["dram"], 2027), 3) for case in CASES}
for v in S["price_views"]:
    views.append({"who": v["who"], "date": v["date"], "dram": v["dram"], "dram_2028_over_2027": v["dram_2028_over_2027"],
                  "our_case": v["our_case"], "our_case_dram_2028_over_2027": ours[v["our_case"]]})

# ------------------------------------------------------------------ what the share price implies
VAL = S["valuation"]
px = MU["share_price"]
p_after = px["close_2026_12_04"] * (1 + px["move_2026_12_07"])
prices = [px["range_after_downgrade"][0], p_after, px["close_2026_12_04"]]
rest27 = cons["fy2027"] - fq1["eps_non_gaap"]


def implied_eps(price, rate, pe, conv):
    near = conv * (rest27 / (1 + rate) ** VAL["years_to_fy2027_rest_mid"] + cons["fy2028"] / (1 + rate) ** VAL["years_to_fy2028_mid"])
    return (price - near) * (1 + rate) ** VAL["years_to_fy2028_end"] / pe


grid = [implied_eps(p, d, pe, c) for p, d, pe, c in itertools.product(prices, VAL["discount_rate"], VAL["terminal_pe"], VAL["cash_conversion"])]
central = implied_eps(p_after, VAL["discount_rate"][1], VAL["terminal_pe"][1], VAL["cash_conversion"][1])
rent_ratio = {}
w = mu["mix_3q26"]
for k, link in (("dram", "memory_dram"), ("hbm", "memory_hbm"), ("nand", "memory_nand")):
    o = next(x for x in RB["rent_links"] if x["id"] == link)
    rent_ratio[k] = {"p10": o["rent_path_b"]["2030"][0] / o["rent_path_b"]["2028"][1],
                     "p50": o["rent_path_b"]["2030"][1] / o["rent_path_b"]["2028"][1],
                     "p90": o["rent_path_b"]["2030"][2] / o["rent_path_b"]["2028"][1]}
mu_rent_2030 = {q: r(sum(w[k] * rent_ratio[k][q] for k in PRODUCTS), 3) for q in ("p10", "p50", "p90")}
gaap = street["consensus_gaap"]
valuation = {
    "prices": [r(x, 2) for x in prices], "pe_on_fy2028_consensus": [r(x / cons["fy2028"], 2) for x in prices],
    "pe_on_fy2028_street_range": [r(prices[0] / max(st28), 2), r(prices[-1] / min(st28), 2)],
    "implied_normalized_eps_from_fy2029": {"central": r(central, 1), "low": r(min(grid), 1), "high": r(max(grid), 1),
                                           "central_basis": "price %.2f (4 Dec close less the 7 Dec move), 10%% a year, 10x, cash conversion 0.875" % p_after},
    "implied_fall_from_fy2028_consensus": {"central": r(central / cons["fy2028"] - 1, 3), "low": r(min(grid) / cons["fy2028"] - 1, 3),
                                           "high": r(max(grid) / cons["fy2028"] - 1, 3)},
    "street_fy2030_vs_fy2028": {"normalized": r(cons["fy2030"] / cons["fy2028"] - 1, 3), "gaap": r(gaap["fy2030"] / gaap["fy2028"] - 1, 3)},
    "our_rule_memory_rent_2030_vs_2028_micron_mix": {q: r(v - 1, 3) for q, v in mu_rent_2030.items()},
    "note": "Our 2029-2030 memory rent comes from the rent model's rule (state loose, commodity), not from a memory balance; WS24 stops at 2028.",
}

# ------------------------------------------------------------------ checks
checks = {}
checks["fq2_model_inside_guide_plus_minus_5pct"] = abs(b["fiscal_quarters"]["FQ2_FY27"]["revenue_b"] / MU["fq2_fy2027_guide"]["revenue_b"] - 1) <= 0.05
checks["fq1_model_within_10pct_of_reported"] = abs(b["fiscal_quarters"]["FQ1_FY27"]["revenue_b"] / fq1["revenue_b"] - 1) <= 0.10
checks["base_case_reproduces_rent_per_bit"] = all(
    abs(((1 - MAKERS["micron"][p]["n"]) * BASE_P[p][y] - K[p][y] * (1 - MAKERS["micron"][p]["m0"]))
        / (MAKERS["micron"][p]["m0"] - MAKERS["micron"][p]["n"]) - BASE_M[p][y]) < 1e-9 for p in PRODUCTS for y in ("2027", "2028"))
checks["cases_ordered_fy2028_eps"] = (mu["cases"]["half"]["fiscal_years"]["FY2028"]["eps"] < mu["cases"]["bear"]["fiscal_years"]["FY2028"]["eps"]
                                      < mu["cases"]["base"]["fiscal_years"]["FY2028"]["eps"] < mu["cases"]["makers"]["fiscal_years"]["FY2028"]["eps"])
used = set()
for blk in (MU["street_eps"], MU["targets"], S["price_views"]):
    for e in blk:
        used.update(e.get("src", []))
for blk in (MU["fq4_fy2026"], MU["fy2026"], MU["fq1_fy2027"], MU["fq2_fy2027_guide"], MU["share_price"],
            KR["combined_op_2027_krw_t"], KR["sk_hynix_op_2027_krw_t_brokers"], KR["run_rate_3q26_krw_t"]):
    used.update(blk.get("src", []))
checks["sources_all_known"] = used <= set(S["sources"])
checks["sources_all_used"] = set(S["sources"]) <= used
checks["sources_https_or_repo"] = all(u.startswith("https://") or u.startswith("repo:") for u in S["sources"].values())
failed = [k for k, v in checks.items() if not v]

OUT = {
    "_about": "WP24 (2026-12-18): memory makers, what the Street prices against our memory path. See street_check.py. Inputs F2; everything computed E.",
    "as_of": S["as_of"],
    "cost_per_bit_index": {p: {y: r(K[p][y], 3) for y in ("2027", "2028")} for p in PRODUCTS},
    "case_prices": {"hbm_2027_2028": {c: {y: r(v, 3) for y, v in HBM_P[c].items()} for c in HBM_P},
                    "nand_scale_bear": {y: r(v, 3) for y, v in PHI_BEAR.items()}, "nand_scale_makers": {y: r(v, 3) for y, v in PHI_MAK.items()},
                    "dram_half_scale_2028": r(s_half, 3)},
    "dram_2028_over_2027_by_case": ours,
    "micron": mu, "korea": kr, "price_views": views, "valuation": valuation,
    "checks": checks, "checks_failed": failed,
}
os.makedirs(os.path.join(ROOT, "supply/dram/out"), exist_ok=True)
with open(os.path.join(ROOT, "supply/dram/out/street_check.json"), "w", encoding="utf-8") as f:
    json.dump(OUT, f, indent=1, ensure_ascii=False)

# ------------------------------------------------------------------ markdown summary
L = ["# Memory makers: what the Street prices, against our path (as of %s)" % S["as_of"], "",
     "Inputs are F2 (search results); every number computed here is E. Source: supply/dram/street_check.py.", "",
     "## Micron, by case (EPS, non-GAAP basis)", "",
     "| Case | DRAM 2028 avg / 2027 avg | FY2027 EPS (actual FQ1 + model) | FY2028 EPS | FY2028 / FY2027 | FY2028 at the Street's FY2027 |",
     "|---|---|---|---|---|---|"]
for c, v in mu["cases"].items():
    L.append("| %s | %.3f | %.1f | %.1f | %.3f | %.1f |" % (c, ours[c], v["eps_fy2027_with_actual_fq1"], v["fiscal_years"]["FY2028"]["eps"],
                                                       v["eps_fy2028_over_fy2027"], v["eps_fy2028_if_street_fy2027"]))
L += ["", "Street: FY2027 %s-%s; FY2028 %s-%s." % (mu["street_range"]["fy2027"][0], mu["street_range"]["fy2027"][1],
                                                  mu["street_range"]["fy2028"][0], mu["street_range"]["fy2028"][1]),
      "Checks: FQ1 FY2027 model revenue $%sB against $%sB reported; FQ2 model $%sB against the guide $%s-%sB." % (
          mu["checks_against_reported"]["fq1_fy2027_revenue_model_b"], fq1["revenue_b"], mu["checks_against_reported"]["fq2_fy2027_revenue_model_b"],
          mu["checks_against_reported"]["fq2_fy2027_guide_b"][0], mu["checks_against_reported"]["fq2_fy2027_guide_b"][2]), "",
      "## Samsung and SK hynix (KRW trillion, operating profit)", "",
      "| Case | 2027 combined | 2027 / consensus | 2028 / 2027 |", "|---|---|---|---|"]
for c, v in kr["cases"].items():
    L.append("| %s | %s | %.3f | %.3f |" % (c, v["2027"]["combined_with_non_memory_krw_t"][1], v["2027_over_consensus"], v["2028_over_2027"]))
L += ["", "Consensus 2027: %s (3Q26 run rate %s)." % (kr["consensus_2027_krw_t"], kr["run_rate_3q26_combined_krw_t"]), "",
      "## What Micron's share price implies", "",
      "- P/E on FY2028 consensus: %s." % ", ".join("%.2fx" % x for x in valuation["pe_on_fy2028_consensus"]),
      "- Normalized EPS from FY2029 implied by the price: %s (range %s-%s), %.1f%% from the FY2028 consensus (range %.1f%% to %.1f%%)." % (
          valuation["implied_normalized_eps_from_fy2029"]["central"], valuation["implied_normalized_eps_from_fy2029"]["low"],
          valuation["implied_normalized_eps_from_fy2029"]["high"], 100 * valuation["implied_fall_from_fy2028_consensus"]["central"],
          100 * valuation["implied_fall_from_fy2028_consensus"]["low"], 100 * valuation["implied_fall_from_fy2028_consensus"]["high"]),
      "- Street FY2030 against FY2028: %.1f%% (normalized), %.1f%% (GAAP)." % (100 * valuation["street_fy2030_vs_fy2028"]["normalized"],
                                                                            100 * valuation["street_fy2030_vs_fy2028"]["gaap"]),
      "- Our rule, memory rent 2030 against 2028 (Micron's mix): P10 %.1f%%, P50 %.1f%%, P90 %.1f%%." % tuple(
          100 * valuation["our_rule_memory_rent_2030_vs_2028_micron_mix"][q] for q in ("p10", "p50", "p90")),
      "", "Checks failed: %d" % len(failed)]
with open(os.path.join(ROOT, "supply/dram/out/street_check.md"), "w", encoding="utf-8") as f:
    f.write("\n".join(L) + "\n")

print("micron FY2028 EPS by case:", {c: v["fiscal_years"]["FY2028"]["eps"] for c, v in mu["cases"].items()},
      "| FY28/FY27:", {c: v["eps_fy2028_over_fy2027"] for c, v in mu["cases"].items()})
print("checks failed %d" % len(failed), failed)
