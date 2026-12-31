#!/usr/bin/env python3
"""
WP24 (2026-12-18): the memory makers. What the Street prices, against our memory path.
WS25 (2026-12-18): extended to fiscal 2030 on the WS25 memory balance (2029-2030, fab by fab).

Question: do the Street's earnings estimates and the share price of the memory makers carry a
different memory cycle from ours (the WS24 memory balance and the rent model)?

Method
  1. Monthly paths, July 2026 to December 2030, for standard DRAM, HBM and NAND:
     - price index (3Q26 = 1): the quarterly contract-price index of WS24 for standard DRAM and NAND to
       4Q28, a price fixed for each calendar year for HBM (yearly contracts). 2029-2030 (WS25): the path
       runs geometrically from the 4Q28 value (mid-November 2028) to knots at mid-2029 and mid-2030 (flat
       after); the knots are solved so that each calendar year's average equals the WS25 yearly average
       (standard DRAM with the long-term-agreement floor);
     - bits sold against the 3Q26 run rate (the rent model's yearly volume, set at mid-year and joined
       geometrically; 2029-2030: WS25's yearly volume by case, joined from the December 2028 value);
     - cost per bit, set so that the base case gives the rent model's 2027 and 2028 rent per bit (WS25's
       2029 and 2030 rent per bit) at Micron's margins. The same cost path is used in every case.
  2. Four cases. base: TrendForce's base direction (turn in 1Q28), our pace. bear: TrendForce's bear
     case (turn in 4Q27; HBM bits only as the chip count needs; 2028 HBM price cut). makers: the
     shortage lasts through 2030. half: the 2028 DRAM average is half the 2027 average (the size of
     the calls of GF Securities and Bernstein), NAND and HBM as in the bear case. Where the rent model
     gives a case only as rent per bit (NAND in all cases, HBM in 2028), the price is solved from it.
     2029-2030: base, bear and makers are WS25's cases (standard DRAM and HBM price and volume); half
     takes the bear case's yearly averages from its own lower 4Q28 exit. WS25 has NAND for the base
     only, so NAND in the cases is the base path times the case's 2028 ratio to the base (E).
  3. Micron: revenue and operating profit by product, summed by fiscal quarter (September-November =
     FQ1), to FY2030 (September 2029 - August 2030). EPS = operating profit x f / diluted shares; f is
     set on FQ4 FY2026 (revenue $54.23B, EPS $33.42), so it carries tax and other income at that
     quarter's rate.
  4. Korea: SK hynix and Samsung memory operating profit by calendar year, in KRW at the rate that
     rent_inputs.json used, plus Samsung's non-memory profit (E), against the combined consensus.
  5. What the share price implies: the normalized EPS from fiscal 2029 at which the price equals the
     value of the rest of the FY2027 and the FY2028 consensus (after capex, by a cash conversion) plus
     a multiple on that EPS. Set against the Street's FY2030 EPS, our FY2029 and FY2030 EPS by case,
     the EPS at normal margins (no rent: the case's bits and cost, priced at the normal margin), the
     memory price that gives the implied EPS in FY2030, and the rent model's 2030 memory rent (WS25
     base; was the rule). Value per share from our cases: our EPS to FY2030 (times the cash
     conversion), then 10x either the EPS at normal margins or the FY2030 EPS, on the same grid.
  6. WP77 (2026-12-19): the buyer's return a year at the price (WP142: the central price that the input file's
     share_price.valuation_prices names, the latest close; before WP142 the 4 Dec close less the 7 Dec move): the discount
     rate at which the value from our case (central multiple and cash conversion) equals the price, with no
     rent after FY2030 (normal) or with the FY2030 EPS held (hold). It is the return to a buyer who holds to the
     end of FY2030 and then sells at 10x the EPS from FY2031; the other market checks use a perpetuity. By world:
     each of the rent model's four worlds carries a memory case (build_rent.py: the shortage to 2030 where money
     is ample and power arrives, the turn in 4Q27 where money caps chips and power is slow, the base elsewhere),
     which are the makers, bear and base cases here; the probability-weighted mean of the four returns, and the
     return on the probability-weighted value.

Labels: inputs from memory_street.json are F2 (search results); everything computed here is E.
Reads: supply/dram/inputs/memory_street.json; supply/dram/out/dram_balance.json (WS24 and ws25_2029_2030);
supply/rent/inputs/rent_inputs.json; supply/rent/out/rent_balance.json.
Writes: supply/dram/out/street_check.json and supply/dram/out/street_check.md.
Run from ai-power-vs-chips/:  python3 -I supply/dram/street_check.py
"""
import itertools
import json
import os
from decimal import Decimal, ROUND_HALF_UP
import os as _os, sys as _sys  # noqa: E401  WP109: one rounding rule for every script
_sys.path.insert(0, _os.path.join(_os.path.dirname(_os.path.abspath(__file__)), "..", "..", "lib"))
from hround import hq  # noqa: E402  (lib/hround.py: round half-up on a tie, as the doc does)

ROOT = os.getcwd()


def J(p):
    with open(os.path.join(ROOT, p), encoding="utf-8") as f:
        return json.load(f)


def r(x, n=3):
    return float(hq(Decimal(str(x)), Decimal(1).scaleb(-n)))


S = J("supply/dram/inputs/memory_street.json")
D = J("supply/dram/out/dram_balance.json")
RI = J("supply/rent/inputs/rent_inputs.json")
RB = J("supply/rent/out/rent_balance.json")

PRODUCTS = ("dram", "hbm", "nand")
N_MONTHS = 54                                     # t = 0 is July 2026; t = 29 is December 2028; t = 53 is December 2030
MONTHS = [(2026 + (6 + t) // 12, (6 + t) % 12 + 1) for t in range(N_MONTHS)]
T_MID_3Q26, T_MID_2027, T_MID_2028 = 1.0, 11.5, 23.5
T_MID_4Q28, T_END_WS24, T_MID_2029, T_MID_2030 = 28.0, 29, 35.5, 47.5   # WS25 knots; months to t = 29 stay on WS24
N24 = T_END_WS24 + 1
Y25 = ("2029", "2030")
YEARS = ("2027", "2028") + Y25


def qlab(y, m):
    return "%dQ%02d" % ((m - 1) // 3 + 1, y % 100)


def t_of(y, m):
    return (y - 2026) * 12 + (m - 7)


def months(y0, m0, y1, m1):
    return list(range(t_of(y0, m0), t_of(y1, m1) + 1))


FQ = {"FQ1_FY27": months(2026, 9, 2026, 11), "FQ2_FY27": months(2026, 12, 2027, 2),
      "FQ3_FY27": months(2027, 3, 2027, 5), "FQ4_FY27": months(2027, 6, 2027, 8)}
FY = {"FY2027": months(2026, 9, 2027, 8), "FY2028": months(2027, 9, 2028, 8),
      "FY2029": months(2028, 9, 2029, 8), "FY2030": months(2029, 9, 2030, 8)}
CY = {"2027": months(2027, 1, 2027, 12), "2028": months(2028, 1, 2028, 12),
      "2029": months(2029, 1, 2029, 12), "2030": months(2030, 1, 2030, 12)}
assert all(len(v) == 12 for v in FY.values()) and all(len(v) == 12 for v in CY.values()) and CY["2030"][-1] == N_MONTHS - 1

# ------------------------------------------------------------------ model inputs (from WS24 and the rent model)
PX = D["prices"]
FR = D["for_rent_model"]
P_AVG = FR["price_index_year_average_vs_3q26_p50"]          # yearly average price, 3Q26 = 1 (base)
RPB = FR["rent_per_bit_vs_now"]                              # rent per bit, base and cases (DRAM)
VOL = FR["volume_vs_3q26_run_rate"]                          # bits sold against the 3Q26 run rate
CASES_RI = RI["cases"]
W25 = D["ws25_2029_2030"]                                    # WS25: the memory balance for 2029-2030
FR25 = FR["ws25"]
LONG = {"dram": "standard_dram", "hbm": "hbm", "nand": "nand"}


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
#   2029-2030: WS25's base rent per bit and yearly average price (standard DRAM with the long-term-agreement floor;
#   HBM against 2026; NAND base only)
BASE_M = {p: {**{y: mid(RPB[LONG[p]]["base"][y]) for y in ("2027", "2028")},
              **{y: mid(FR25["rent_per_bit_vs_now"][LONG[p]]["base"][y]) for y in Y25}} for p in PRODUCTS}
P25 = {"dram": {c: {y: mid(W25["standard_dram"]["average_price_with_lta_floor"][c][y]) for y in Y25} for c in ("base", "bear", "makers")},
       "hbm": {c: {y: mid(W25["hbm"]["asp_vs_2026"][c][y]) for y in Y25} for c in ("base", "bear", "makers")},
       "nand": {"base": {y: mid(W25["nand"]["price_vs_3q26"][y]) for y in Y25}}}
BASE_P = {p: {**{y: P_AVG[LONG[p]][y] for y in ("2027", "2028")}, **P25[p]["base"]} for p in PRODUCTS}
K = {}
for p in PRODUCTS:
    mp = MAKERS["micron"][p]
    K[p] = {y: ((1 - mp["n"]) * BASE_P[p][y] - BASE_M[p][y] * (mp["m0"] - mp["n"])) / (1 - mp["m0"]) for y in YEARS}


def price_from_rent(p, y, m_case):
    """Yearly average price index that gives rent per bit m_case at Micron's margins and the base cost path."""
    mp = MAKERS["micron"][p]
    return (m_case * (mp["m0"] - mp["n"]) + K[p][y] * (1 - mp["m0"])) / (1 - mp["n"])


def geo_path(v27, v28, v29, v30, v0=1.0):
    """Monthly index: v0 at mid-3Q26, v27 at mid-2027, v28 at mid-2028, geometric in between and after, to
    December 2028 (as in WP24). From January 2029: geometric from the December 2028 value to v29 at mid-2029
    and v30 at mid-2030, and on at the 2029-2030 rate after mid-2030."""
    out = []
    for t in range(N_MONTHS):
        if t <= T_MID_2027:
            out.append(v0 * (v27 / v0) ** ((t - T_MID_3Q26) / (T_MID_2027 - T_MID_3Q26)))
        elif t <= T_END_WS24:
            out.append(v27 * (v28 / v27) ** ((t - T_MID_2027) / (T_MID_2028 - T_MID_2027)))
        elif t <= T_MID_2029:
            out.append(out[T_END_WS24] * (v29 / out[T_END_WS24]) ** ((t - T_END_WS24) / (T_MID_2029 - T_END_WS24)))
        else:
            out.append(v29 * (v30 / v29) ** ((t - T_MID_2029) / (T_MID_2030 - T_MID_2029)))
    return out


def quarterly(path):
    """WS24's quarterly price index, July 2026 to December 2028 (the head of a monthly path)."""
    return [1.0 if (y, m) <= (2026, 9) else path[qlab(y, m)] for (y, m) in MONTHS[:N24]]


def avg_path(head, targets):
    """Adds 2029-2030 to a WS24 monthly price path (head, to December 2028): geometric from the 4Q28 value at
    mid-4Q28 to knots at mid-2029 and mid-2030, flat after; the knots are solved so that each calendar year's
    average equals the WS25 yearly average (targets). Returns the path and the knots."""
    v0 = head[int(T_MID_4Q28)]

    def tail(k):
        out = []
        for t in range(N24, N_MONTHS):
            if t <= T_MID_2029:
                out.append(v0 * (k["2029"] / v0) ** ((t - T_MID_4Q28) / (T_MID_2029 - T_MID_4Q28)))
            elif t <= T_MID_2030:
                out.append(k["2029"] * (k["2030"] / k["2029"]) ** ((t - T_MID_2029) / (T_MID_2030 - T_MID_2029)))
            else:
                out.append(k["2030"])
        return out
    k = dict(targets)
    for _ in range(1000):
        path = list(head[:N24]) + tail(k)
        err = {y: targets[y] / year_avg(path, y) for y in Y25}
        if max(abs(e - 1) for e in err.values()) < 1e-13:
            break
        k = {y: k[y] * err[y] for y in Y25}
    assert max(abs(e - 1) for e in err.values()) < 1e-12
    return path, k


def yearly(px):
    return [px.get(str(y), 1.0) for (y, m) in MONTHS]


def year_avg(series, y):
    ts = CY[str(y)]
    return sum(series[t] for t in ts) / len(ts)


# ------------------------------------------------------------------ the four cases
OV_MAK = CASES_RI["memory_shortage_to_2030"]["over"]
OV_BEAR = CASES_RI["memory_turns_in_4q27"]["over"]
DR_BASE_H = quarterly(PX["standard_dram_base"]["index_by_quarter_p50"])
DR_BEAR_H = quarterly(PX["standard_dram_bear"]["index_by_quarter_p50"])
DR_MAK_H = quarterly(PX["standard_dram_makers"]["index_by_quarter_p50"])
NAND_BASE_H = quarterly(PX["nand_base"]["index_by_quarter_p50"])
KNOTS = {}
DR_BASE, KNOTS["dram_base"] = avg_path(DR_BASE_H, P25["dram"]["base"])
DR_BEAR, KNOTS["dram_bear"] = avg_path(DR_BEAR_H, P25["dram"]["bear"])
DR_MAK, KNOTS["dram_makers"] = avg_path(DR_MAK_H, P25["dram"]["makers"])
NAND_BASE, KNOTS["nand_base"] = avg_path(NAND_BASE_H, P25["nand"]["base"])


def nand_case(over):
    """Base NAND shape, scaled each year so that the yearly rent per bit is the case's (2027-2028, the rent
    model's case); 2029-2030 keep the 2028 scale (WS25 has NAND for the base only; E)."""
    phi = {}
    for y in ("2027", "2028"):
        p_case = price_from_rent("nand", y, mid(over["memory_nand"]["mult_override"][y]))
        phi[y] = p_case / year_avg(NAND_BASE, y)
    for y in Y25:
        phi[y] = phi["2028"]
    return [v * phi.get(str(MONTHS[t][0]), 1.0) for t, v in enumerate(NAND_BASE)], phi


NAND_BEAR, PHI_BEAR = nand_case(OV_BEAR)
NAND_MAK, PHI_MAK = nand_case(OV_MAK)
HBM_P = {
    "base": {"2027": BASE_P["hbm"]["2027"], "2028": BASE_P["hbm"]["2028"]},
    "bear": {y: price_from_rent("hbm", y, mid(OV_BEAR["memory_hbm"]["mult_override"][y])) for y in ("2027", "2028")},
    "makers": {y: price_from_rent("hbm", y, mid(OV_MAK["memory_hbm"]["mult_override"][y])) for y in ("2027", "2028")},
}
for c_ in HBM_P:                                   # 2029-2030: WS25's HBM price by case (against 2026)
    HBM_P[c_].update(P25["hbm"][c_])
# half: 2027 as the bear case; 2028 the bear's 2028 shape scaled to half the 2027 average
avg27_bear = year_avg(DR_BEAR, 2027)
s_half = 0.5 * avg27_bear / year_avg(DR_BEAR, 2028)
DR_HALF_H = [v * (s_half if MONTHS[t][0] == 2028 else 1.0) for t, v in enumerate(DR_BEAR_H)]
DR_HALF, KNOTS["dram_half"] = avg_path(DR_HALF_H, P25["dram"]["bear"])     # 2029-2030: the bear case's yearly averages

VOL25 = FR25["volume_vs_3q26_run_rate"]                       # WS25: bits sold against the 3Q26 run rate, by case
V = {p: {**{y: mid(VOL[LONG[p]][y]) for y in ("2027", "2028")}, **{y: mid(VOL25[LONG[p]]["base"][y]) for y in Y25}} for p in PRODUCTS}
V_MAK = {"dram": {"2027": V["dram"]["2027"], "2028": mid(OV_MAK["memory_dram"]["vol_path"]["2028"]),
                  **{y: mid(VOL25["standard_dram"]["makers"][y]) for y in Y25}},
         "hbm": {**{y: mid(OV_MAK["memory_hbm"]["vol_path"][y]) for y in ("2027", "2028")},
                 **{y: mid(VOL25["hbm"]["makers"][y]) for y in Y25}},
         "nand": V["nand"]}
V_BEAR = {"dram": {**{y: V["dram"][y] for y in ("2027", "2028")}, **{y: mid(VOL25["standard_dram"]["bear"][y]) for y in Y25}},
          "hbm": {**{y: mid(OV_BEAR["memory_hbm"]["vol_path"][y]) for y in ("2027", "2028")},
                  **{y: mid(VOL25["hbm"]["bear"][y]) for y in Y25}},
          "nand": V["nand"]}


def case_paths(dram, nand, hbm_px, vols):
    return {
        "price": {"dram": dram, "nand": nand, "hbm": yearly(hbm_px)},
        "vol": {p: geo_path(vols[p]["2027"], vols[p]["2028"], vols[p]["2029"], vols[p]["2030"]) for p in PRODUCTS},
    }


CASES = {
    "base": case_paths(DR_BASE, NAND_BASE, HBM_P["base"], V),
    "bear": case_paths(DR_BEAR, NAND_BEAR, HBM_P["bear"], V_BEAR),
    "makers": case_paths(DR_MAK, NAND_MAK, HBM_P["makers"], V_MAK),
    "half": case_paths(DR_HALF, NAND_BEAR, HBM_P["bear"], V_BEAR),
}
COST = {p: geo_path(K[p]["2027"], K[p]["2028"], K[p]["2029"], K[p]["2030"]) for p in PRODUCTS}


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


def normal_op(maker, case, ts):
    """Operating profit if every product earned its normal margin on the case's bits and the cost path
    (rent per bit = 0): cost x n / (1 - n)."""
    c, op = CASES[case], 0.0
    for p in PRODUCTS:
        mp = MAKERS[maker][p]
        op += sum(mp["rev"] / 12 * (1 - mp["m0"]) * c["vol"][p][t] * COST[p][t] for t in ts) * mp["n"] / (1 - mp["n"])
    return op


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
RAW, NORMAL = {}, {}                                  # unrounded EPS by fiscal year; EPS at normal margins
for case in CASES:
    rev, op, by_p = maker_months("micron", case)
    q = {k: {"revenue_b": r(total(rev, ts), 1), "eps": r(total(op, ts) * F_EPS / SHARES, 2)} for k, ts in FQ.items()}
    fy = {k: {"revenue_b": r(total(rev, ts), 1), "op_b": r(total(op, ts), 1), "eps": r(total(op, ts) * F_EPS / SHARES, 2)}
          for k, ts in FY.items()}
    eps27_mixed = fq1["eps_non_gaap"] + sum(total(op, FQ[k]) for k in ("FQ2_FY27", "FQ3_FY27", "FQ4_FY27")) * F_EPS / SHARES
    mix_fy28 = {p: r(total(by_p[p], FY["FY2028"]) / total(rev, FY["FY2028"]), 3) for p in PRODUCTS}
    RAW[case] = {k: total(op, ts) * F_EPS / SHARES for k, ts in FY.items()}
    RAW[case]["FY2027_rest"] = eps27_mixed - fq1["eps_non_gaap"]
    NORMAL[case] = {k: normal_op("micron", case, FY[k]) * F_EPS / SHARES for k in ("FY2029", "FY2030")}
    mu["cases"][case] = {
        "fiscal_quarters": q, "fiscal_years": fy,
        "eps_fy2027_with_actual_fq1": r(eps27_mixed, 2),
        "eps_fy2028_over_fy2027": r(fy["FY2028"]["eps"] / eps27_mixed, 3),
        "eps_fy2028_if_street_fy2027": r(cons["fy2027"] * fy["FY2028"]["eps"] / eps27_mixed, 1),
        "revenue_mix_fy2028": mix_fy28,
        "eps_fy2030_over_fy2028": r(RAW[case]["FY2030"] / RAW[case]["FY2028"], 3),
        "op_margin_by_fiscal_year": {k: r(total(op, ts) / total(rev, ts), 3) for k, ts in FY.items()},
        "revenue_mix_fy2030": {p: r(total(by_p[p], FY["FY2030"]) / total(rev, FY["FY2030"]), 3) for p in PRODUCTS},
        "eps_at_normal_margins": {k: r(v, 2) for k, v in NORMAL[case].items()},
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
    # WP142: the EPS guide for FQ2 (search text of 27 December)
    "fq2_fy2027_eps_model": b["fiscal_quarters"]["FQ2_FY27"]["eps"], "fq2_fy2027_eps_guide": MU["fq2_fy2027_guide"]["eps_non_gaap_range"],
    "fq2_fy2027_eps_model_inside_guide": (MU["fq2_fy2027_guide"]["eps_non_gaap_range"][0] <= b["fiscal_quarters"]["FQ2_FY27"]["eps"]
                                          <= MU["fq2_fy2027_guide"]["eps_non_gaap_range"][1]),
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
    out["2030_over_2028"] = r(out["2030"]["combined_with_non_memory_krw_t"][1] / out["2028"]["combined_with_non_memory_krw_t"][1], 3)
    kr["cases"][case] = out

# ------------------------------------------------------------------ price views against our cases (DRAM, calendar averages)
views = []
ours = {case: r(year_avg(CASES[case]["price"]["dram"], 2028) / year_avg(CASES[case]["price"]["dram"], 2027), 3) for case in CASES}
# WP108: the same ratio at six decimals, for display only; the report shows it at two decimals, rounded once
ours_6dp = {case: r(year_avg(CASES[case]["price"]["dram"], 2028) / year_avg(CASES[case]["price"]["dram"], 2027), 6) for case in CASES}
for v in S["price_views"]:
    views.append({"who": v["who"], "date": v["date"], "dram": v["dram"], "dram_2028_over_2027": v["dram_2028_over_2027"],
                  "our_case": v["our_case"], "our_case_dram_2028_over_2027": ours[v["our_case"]]})

# ------------------------------------------------------------------ what the share price implies
VAL = S["valuation"]
px = MU["share_price"]
# WP142: the three prices come through the keys of share_price.valuation_prices (low, central = the latest close, high),
# so that a new price is an input change only. p_after keeps its name: the tool checks and the guide book read it.
VP = px["valuation_prices"]
p_after = px[VP["central_key"]]
prices = [px[VP["low_key"]][VP["low_index"]], p_after, px[VP["high_key"]]]
assert prices[0] < p_after < prices[2], prices
p_before_wp142 = px["close_2026_12_04"] * (1 + px["move_2026_12_07"])   # the price of the check before WP142 (678.07)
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
                                           "central_basis": "price %.2f (%s), 10%% a year, 10x, cash conversion 0.875" % (p_after, VP["central_text"])},
    "implied_fall_from_fy2028_consensus": {"central": r(central / cons["fy2028"] - 1, 3), "low": r(min(grid) / cons["fy2028"] - 1, 3),
                                           "high": r(max(grid) / cons["fy2028"] - 1, 3)},
    "street_fy2030_vs_fy2028": {"normalized": r(cons["fy2030"] / cons["fy2028"] - 1, 3), "gaap": r(gaap["fy2030"] / gaap["fy2028"] - 1, 3)},
    "our_memory_rent_2030_vs_2028_micron_mix": {q: r(v - 1, 3) for q, v in mu_rent_2030.items()},
    "our_memory_rent_2030_vs_2028_was_rule": {"p10": -0.743, "p50": -0.342, "p90": 0.322},
    "note": "Our 2029-2030 memory rent comes from the WS25 memory balance (base case, through the rent model); before WS25 it came from the rent model's rule (state loose, commodity): the 'was_rule' values.",
}

# ------------------------------------------------------------------ WP142: after the 17 December results
# The price moves (from the hand-kept closes) and a mechanical bridge for the FY2027 consensus (E): no compiled
# consensus dated after the results was found. Bridge = the FY2027 consensus before the results + the FQ1 beat + the
# FQ2 guide mid-point less the FQ2 consensus before it (mid-points); FQ3-FQ4 and FY2028 unchanged.
G2 = MU["fq2_fy2027_guide"]
CB1 = fq1["consensus_before"]["eps_non_gaap"]
beat1 = [fq1["eps_non_gaap"] - CB1[1], fq1["eps_non_gaap"] - CB1[0]]
g2_mid = sum(G2["eps_non_gaap_range"]) / 2
excess2 = [g2_mid - G2["eps_consensus_before"][1], g2_mid - G2["eps_consensus_before"][0]]
bridge27 = cons["fy2027"] + sum(beat1) / 2 + sum(excess2) / 2


def implied_eps_rest(price, rate, pe, conv, rest):
    """implied_eps with the rest-of-FY2027 EPS given (the bridge)."""
    near = conv * (rest / (1 + rate) ** VAL["years_to_fy2027_rest_mid"] + cons["fy2028"] / (1 + rate) ** VAL["years_to_fy2028_mid"])
    return (price - near) * (1 + rate) ** VAL["years_to_fy2028_end"] / pe


central_bridge = implied_eps_rest(p_after, VAL["discount_rate"][1], VAL["terminal_pe"][1], VAL["cash_conversion"][1],
                                  bridge27 - fq1["eps_non_gaap"])
central_before = implied_eps(p_before_wp142, VAL["discount_rate"][1], VAL["terminal_pe"][1], VAL["cash_conversion"][1])
assert abs(implied_eps_rest(p_after, VAL["discount_rate"][1], VAL["terminal_pe"][1], VAL["cash_conversion"][1], rest27) - central) < 1e-9
valuation["after_results"] = {
    "_note": "WP142 (2026-12-27). Prices are F2 (search text); every ratio here is E. No compiled FY2027-FY2028 consensus dated "
             "after the 17 December results was found: fy2027_consensus_bridge is a mechanical bridge (the consensus before the "
             "results plus the FQ1 beat and the FQ2 guide mid-point less its consensus, at their mid-points; FQ3-FQ4 and "
             "FY2028 unchanged).",
    "price": r(p_after, 2), "price_date": VP["central_date"], "price_before_wp142": r(p_before_wp142, 2),
    "price_over_before_wp142": r(p_after / p_before_wp142 - 1, 4),
    "close_before_results": px["close_2026_12_17"],
    "run_up_7_to_17_dec": r(px["close_2026_12_17"] / p_before_wp142 - 1, 4),
    "first_day_after_results": px["move_2026_12_18"],
    "close_18_dec_e": r(px["close_2026_12_17"] * (1 + px["move_2026_12_18"]), 1),
    "since_close_before_results": r(p_after / px["close_2026_12_17"] - 1, 4),
    "share_of_run_up_given_back": r((px["close_2026_12_17"] - p_after) / (px["close_2026_12_17"] - p_before_wp142), 3),
    "below_2026_closing_high": r(p_after / px["closing_high_2026"] - 1, 4),
    "market_value_b": r(p_after * SHARES, 1),
    "buyback_added_b": fq1["buyback_added_b"], "buyback_added_over_market_value": r(fq1["buyback_added_b"] / (p_after * SHARES), 4),
    "fq1_eps_beat": [r(x, 2) for x in beat1], "fq1_eps_beat_pct": [r(x / c, 4) for x, c in zip(beat1, (CB1[1], CB1[0]))],
    "fq2_eps_guide_mid": r(g2_mid, 2), "fq2_guide_mid_over_consensus_before": [r(x, 2) for x in excess2],
    "fq2_guide_mid_over_consensus_before_pct": [r(x / c, 4) for x, c in zip(excess2, (G2["eps_consensus_before"][1], G2["eps_consensus_before"][0]))],
    "fy2027_consensus_before": cons["fy2027"], "fy2027_consensus_bridge": r(bridge27, 2),
    "fy2027_consensus_bridge_over_before": r(bridge27 / cons["fy2027"] - 1, 4),
    "our_fy2027_eps_base_over_bridge": r(mu["cases"]["base"]["eps_fy2027_with_actual_fq1"] / bridge27 - 1, 4),
    "implied_normalized_eps_from_fy2029": {"at_price_before_wp142": r(central_before, 1), "at_price": r(central, 1),
                                           "at_price_and_bridge": r(central_bridge, 1),
                                           "bridge_effect": r(central_bridge - central, 2)},
    "implied_fall_from_fy2028_consensus": {"at_price_before_wp142": r(central_before / cons["fy2028"] - 1, 3),
                                           "at_price": r(central / cons["fy2028"] - 1, 3),
                                           "at_price_and_bridge": r(central_bridge / cons["fy2028"] - 1, 3)},
}

# ------------------------------------------------------------------ fiscal 2029-2030 (WS25): our cases against the price and the Street
T28 = VAL["years_to_fy2028_mid"]
T_END30 = VAL["years_to_fy2028_end"] + 2


def near_ours(case, rate):
    """Our EPS for the rest of FY2027 and for FY2028-FY2030, discounted to the valuation date."""
    e = RAW[case]
    return (e["FY2027_rest"] / (1 + rate) ** VAL["years_to_fy2027_rest_mid"] + e["FY2028"] / (1 + rate) ** T28
            + e["FY2029"] / (1 + rate) ** (T28 + 1) + e["FY2030"] / (1 + rate) ** (T28 + 2))


def value_ours(case, rate, pe, conv, after):
    """Value per share from our case: near_ours x cash conversion, plus pe x the EPS from FY2031, discounted from the
    end of FY2030. after = 'normal': the EPS at normal margins on the case's FY2030 bits (no rent after FY2030);
    'hold': the FY2030 EPS holds."""
    term = NORMAL[case]["FY2030"] if after == "normal" else RAW[case]["FY2030"]
    return conv * near_ours(case, rate) + pe * term / (1 + rate) ** T_END30


def terminal_eps_at(case, price, rate, pe, conv):
    """The EPS from FY2031 at which value_ours equals the share price."""
    return (price - conv * near_ours(case, rate)) * (1 + rate) ** T_END30 / pe


def price_scale_for_eps(case, fy_key, eps_target):
    """One scale on all three memory prices in a fiscal year that gives eps_target (bits and cost per bit unchanged)."""
    c, mm = CASES[case], MAKERS["micron"]
    rv = sum(mm[p]["rev"] / 12 * c["price"][p][t] * c["vol"][p][t] for p in PRODUCTS for t in FY[fy_key])
    cs = sum(mm[p]["rev"] / 12 * (1 - mm[p]["m0"]) * c["vol"][p][t] * COST[p][t] for p in PRODUCTS for t in FY[fy_key])
    return (eps_target * SHARES / F_EPS + cs) / rv


CEN = (VAL["discount_rate"][1], VAL["terminal_pe"][1], VAL["cash_conversion"][1])
GRID3 = list(itertools.product(VAL["discount_rate"], VAL["terminal_pe"], VAL["cash_conversion"]))
sc_c = price_scale_for_eps("base", "FY2030", central)
dr30 = total(CASES["base"]["price"]["dram"], FY["FY2030"]) / 12
TERM = {c: terminal_eps_at(c, p_after, *CEN) for c in CASES}


def irr_ours(case, after, price=None):
    """WP77: the discount rate at which value_ours (central multiple and cash conversion) equals the share price: the
    buyer's return a year at that price. Bisection between -50% and 200%; None outside."""
    price = p_after if price is None else price
    lo, hi = -0.50, 2.00

    def f(rate):
        return value_ours(case, rate, CEN[1], CEN[2], after) - price
    if f(lo) < 0 or f(hi) > 0:
        return None
    for _ in range(200):
        m = (lo + hi) / 2
        if f(m) > 0:
            lo = m
        else:
            hi = m
    return (lo + hi) / 2


IRR = {c: {a: irr_ours(c, a) for a in ("normal", "hold")} for c in CASES}
IRR_RANGE = {c: {a: [irr_ours(c, a, prices[-1]), irr_ours(c, a, prices[0])] for a in ("normal", "hold")} for c in CASES}
# WP77: the memory case of each world (build_rent.py MEM_CASE); makers and bear here are built from these two rent-model
# cases (OV_MAK, OV_BEAR above).
CASE_OF_RENT_CASE = {"base": "base", "memory_shortage_to_2030": "makers", "memory_turns_in_4q27": "bear"}
WORLD_CASE = {w: CASE_OF_RENT_CASE[v["memory_case"]] for w, v in RB["worlds"]["worlds"].items()}
P_WORLD = {w: v["p_world"] for w, v in RB["worlds"]["worlds"].items()}


def irr_of_weighted_value(after):
    """WP77: the discount rate at which the probability-weighted value over the four worlds equals the price."""
    lo, hi = -0.50, 2.00

    def f(rate):
        return sum(P_WORLD[w] * value_ours(WORLD_CASE[w], rate, CEN[1], CEN[2], after) for w in WORLD_CASE) - p_after
    if f(lo) < 0 or f(hi) > 0:
        return None
    for _ in range(200):
        m = (lo + hi) / 2
        if f(m) > 0:
            lo = m
        else:
            hi = m
    return (lo + hi) / 2


IRR_W = {a: {"weighted_mean": sum(P_WORLD[w] * IRR[WORLD_CASE[w]][a] for w in WORLD_CASE),
             "of_weighted_value": irr_of_weighted_value(a)} for a in ("normal", "hold")}
# WP78: entry levels. The value per share at the central rate (10% a year, the hurdle of the book check) in each case,
# with no rent after FY2030 (normal) and with the FY2030 EPS held (hold): the price at or below which a buyer earns at
# least 10% a year in that case. It does not depend on the price.
LEVELS = {c: {a: value_ours(c, *CEN, a) for a in ("normal", "hold")} for c in CASES}
LEVEL_W = {a: sum(P_WORLD[w] * LEVELS[WORLD_CASE[w]][a] for w in WORLD_CASE) for a in ("normal", "hold")}
# WP79: the hurdle band. The value per share in the base case at hurdles of 8-12% a year (the central multiple and
# cash conversion), with no rent after FY2030 (normal) and with the FY2030 EPS held (hold).
HBAND = (0.08, 0.09, 0.10, 0.11, 0.12)
HB_LEVELS = {"%.2f" % h: {a: value_ours("base", h, CEN[1], CEN[2], a) for a in ("normal", "hold")} for h in HBAND}
fiscal_2029_2030 = {
    "_note": "WS25 (2026-12-18). Our Micron EPS for FY2029 (September 2028 - August 2029) and FY2030 from the WS25 memory balance, "
             "against the Street's FY2030 and the normalized EPS that the share price implies. E.",
    "our_eps": {c: {k: r(RAW[c][k], 1) for k in ("FY2028", "FY2029", "FY2030")} for c in CASES},
    "our_fy2030_vs_fy2028": {c: r(RAW[c]["FY2030"] / RAW[c]["FY2028"] - 1, 3) for c in CASES},
    "eps_at_normal_margins": {c: {k: r(NORMAL[c][k], 1) for k in ("FY2029", "FY2030")} for c in CASES},
    "street_fy2030": {"normalized": cons["fy2030"], "gaap": gaap["fy2030"]},
    "our_fy2030_over_street_normalized": {c: r(RAW[c]["FY2030"] / cons["fy2030"], 3) for c in CASES},
    "our_fy2030_over_implied_eps": {c: r(RAW[c]["FY2030"] / central, 2) for c in CASES},
    "price_scale_fy2030_for_implied_eps": {"central": r(sc_c, 3), "low": r(price_scale_for_eps("base", "FY2030", min(grid)), 3),
                                           "high": r(price_scale_for_eps("base", "FY2030", max(grid)), 3),
                                           "basis": "one scale on the base case's FY2030 prices of all three products, bits and cost per bit unchanged"},
    "dram_price_fy2030": {"base_avg_vs_3q26": r(dr30, 3), "at_implied_eps_vs_3q26": r(sc_c * dr30, 3),
                          "at_implied_eps_vs_2027_avg": r(sc_c * dr30 / year_avg(CASES["base"]["price"]["dram"], 2027) - 1, 3),
                          # WP108: a six-decimal twin for displays at fewer places (0.285 here is 0.2849 raw: 0.28, not 0.29)
                          "at_implied_eps_vs_3q26_6dp": r(sc_c * dr30, 6)},
    "value_per_share": {after: {c: {"central": r(value_ours(c, *CEN, after), 0),
                                    "low": r(min(value_ours(c, *g, after) for g in GRID3), 0),
                                    "high": r(max(value_ours(c, *g, after) for g in GRID3), 0)} for c in CASES}
                        for after in ("normal", "hold")},
    "value_basis": "Our EPS for the rest of FY2027 and FY2028-FY2030 times the cash conversion, discounted, plus the multiple on the EPS "
                   "from FY2031, discounted from the end of FY2030 (%.1f years). normal: the EPS at normal margins on the case's FY2030 bits "
                   "(no rent after FY2030). hold: the FY2030 EPS holds. Central: 10%%, 10x, 0.875; range over 9-12%%, 8-12x, 0.75-1.0. "
                   "Net cash left out." % T_END30,
    "share_prices": [r(x, 2) for x in prices],
    "terminal_eps_at_price": {c: {"eps_from_fy2031": r(TERM[c], 1),
                                  "share_of_fy2030_rent_kept": r((TERM[c] - NORMAL[c]["FY2030"]) / (RAW[c]["FY2030"] - NORMAL[c]["FY2030"]), 3)}
                              for c in CASES},
    "terminal_basis": "the EPS from FY2031 at which the case to FY2030 equals the price %.2f (10%%, 10x, 0.875); share kept = (that EPS - EPS at "
                      "normal margins) / (FY2030 EPS - EPS at normal margins)" % p_after,
    "lowest_fy2030_op_margin": {"case": min(CASES, key=lambda c: mu["cases"][c]["op_margin_by_fiscal_year"]["FY2030"]),
                                "margin": min(mu["cases"][c]["op_margin_by_fiscal_year"]["FY2030"] for c in CASES)},
}
# implied rent per bit by case (Micron's margins, the base cost path) against WS25's case rent per bit
rpb_case = {}
for p in ("dram", "hbm"):
    mp = MAKERS["micron"][p]
    for c in ("bear", "makers"):
        for y in Y25:
            pr_ = P25[p][c][y]
            rpb_case["%s_%s_%s" % (p, c, y)] = {
                "ours": r(((1 - mp["n"]) * pr_ - K[p][y] * (1 - mp["m0"])) / (mp["m0"] - mp["n"]), 2),
                "ws25": mid(FR25["rent_per_bit_vs_now"][LONG[p]][c][y])}
fiscal_2029_2030["case_rent_per_bit_against_ws25"] = rpb_case
fiscal_2029_2030["buyer_return_at_price"] = {
    "_note": "WP77 (2026-12-19). The buyer's return a year at the price %.2f: the discount rate at which the value from our case "
             "(10x, cash conversion 0.875) equals the price. normal = no rent after FY2030 (k = 0); hold = the FY2030 EPS holds "
             "(k = 1). The buyer holds to the end of FY2030 and sells at 10x the EPS from FY2031. at_price_range: the same at "
             "%s (%.2f; lower return) and at %s (%.2f; higher return). E." % (
                 p_after, VP["high_text"], prices[-1], VP["low_text"], prices[0]),
    "by_case": {c: {a: r(IRR[c][a], 4) for a in ("normal", "hold")} for c in CASES},
    "at_price_range": {c: {a: [r(x, 4) for x in IRR_RANGE[c][a]] for a in ("normal", "hold")} for c in CASES},
    "price": r(p_after, 2), "price_date": VP["central_date"],
    "price_basis": "%s (%s; the check is as of %s)" % (VP["central_text"], VP.get("central_wp", "WP142"), S["as_of"]),
    "by_world": {w: {"p_world": P_WORLD[w], "case": WORLD_CASE[w], "normal": r(IRR[WORLD_CASE[w]]["normal"], 4),
                     "hold": r(IRR[WORLD_CASE[w]]["hold"], 4)} for w in WORLD_CASE},
    "worlds_weighted": {a: {k: r(v, 4) for k, v in d.items()} for a, d in IRR_W.items()},
    "k_at_10pct": {c: r((TERM[c] - NORMAL[c]["FY2030"]) / (RAW[c]["FY2030"] - NORMAL[c]["FY2030"]), 4) for c in CASES},
    "display_pct": {"_about": "Rounded half-up once from the raw values, to the places that the book check, the doc and the report show.",
                    "by_case": {c: {a: r(100 * IRR[c][a], 1) for a in ("normal", "hold")} for c in CASES},
                    "by_world": {w: {a: r(100 * IRR[WORLD_CASE[w]][a], 1) for a in ("normal", "hold")} for w in WORLD_CASE},
                    "worlds_weighted": {a: {k: r(100 * v, 1) for k, v in d.items()} for a, d in IRR_W.items()},
                    "k_at_10pct": {c: r((TERM[c] - NORMAL[c]["FY2030"]) / (RAW[c]["FY2030"] - NORMAL[c]["FY2030"]), 2) for c in CASES}},
    "levels_at_hurdle": {"_about": "WP78: the value per share at 10% (the central rate) in each case and world, and its "
                                   "probability-weighted mean over the worlds: the price at or below which a buyer earns at "
                                   "least 10% a year there. It does not depend on the price. E.",
                         "by_case": {c: {a: r(v, 4) for a, v in d.items()} for c, d in LEVELS.items()},
                         "by_world": {w: {a: r(LEVELS[WORLD_CASE[w]][a], 4) for a in ("normal", "hold")} for w in WORLD_CASE},
                         "worlds_weighted": {a: r(v, 4) for a, v in LEVEL_W.items()},
                         "display": {"by_case": {c: {a: r(v, 0) for a, v in d.items()} for c, d in LEVELS.items()},
                                     "by_world": {w: {a: r(LEVELS[WORLD_CASE[w]][a], 0) for a in ("normal", "hold")}
                                                  for w in WORLD_CASE},
                                     "worlds_weighted": {a: r(v, 0) for a, v in LEVEL_W.items()}}},
    "levels_by_hurdle": {"_about": "WP79: the value per share in the base case at hurdles of 8-12% a year (the central "
                                   "multiple and cash conversion), with no rent after FY2030 (normal) and with the FY2030 "
                                   "EPS held (hold). It does not depend on the price. E.",
                         "base": {h_: {a: r(v, 4) for a, v in d_.items()} for h_, d_ in HB_LEVELS.items()},
                         "display": {h_: {a: r(v, 0) for a, v in d_.items()} for h_, d_ in HB_LEVELS.items()}},
    "worlds_note": "by_world: the rent model's memory case in each world (base; the shortage to 2030 = makers; the turn in "
                   "4Q27 = bear). weighted_mean: the probability-weighted mean of the four returns, as the Nvidia, Broadcom "
                   "and Vertiv checks show it; of_weighted_value: the rate at which the probability-weighted value equals "
                   "the price.",
}

# ------------------------------------------------------------------ checks
# WP142: the valuation date and the three year-settings stay as of 18 December, while the central price is the close of
# 24 December. This block measures what moving the settings to the price date would change. Nothing else uses it.
import datetime as _dt  # noqa: E402

VD_DAYS = (_dt.date(*map(int, VP["central_date"].split("-"))) - _dt.date(*map(int, VAL["valuation_date"].split("-")))).days
VD_SHIFT = VD_DAYS / 365.0
_VD_KEYS = ("years_to_fy2027_rest_mid", "years_to_fy2028_mid", "years_to_fy2028_end")


def at_price_date(fn):
    """Run fn with the three year-settings less VD_SHIFT, then put them back."""
    global T28, T_END30
    keep = [VAL[k] for k in _VD_KEYS] + [T28, T_END30]
    try:
        for k in _VD_KEYS:
            VAL[k] = VAL[k] - VD_SHIFT
        T28, T_END30 = VAL["years_to_fy2028_mid"], VAL["years_to_fy2028_end"] + 2
        return fn()
    finally:
        for k, v in zip(_VD_KEYS, keep[:3]):
            VAL[k] = v
        T28, T_END30 = keep[3], keep[4]


def _vd_run():
    lev = {c: {a: value_ours(c, *CEN, a) for a in ("normal", "hold")} for c in CASES}
    irr = {c: {a: irr_ours(c, a) for a in ("normal", "hold")} for c in CASES}
    wm = {a: sum(P_WORLD[w] * irr[WORLD_CASE[w]][a] for w in WORLD_CASE) for a in ("normal", "hold")}
    return lev, irr, wm, implied_eps(p_after, *CEN), terminal_eps_at("base", p_after, *CEN)


_vl, _vi, _vw, _vimp, _vterm = at_price_date(_vd_run)
assert abs(value_ours("base", *CEN, "normal") - LEVELS["base"]["normal"]) < 1e-9, "the year-settings are back"
assert abs(implied_eps(p_after, *CEN) - central) < 1e-9
# WP150: when the valuation date is the price date there is no shift to measure, and the note says so
if VD_DAYS == 0:
    _VD_NOTE = ("WP150. The valuation date and the three year-settings are those of the price date (%s), so there is no shift "
                "to measure: the two values of each pair are the same. (WP142 measured the shift while the settings stayed "
                "behind the price.) E." % VAL["valuation_date"])
else:
    _VD_NOTE = ("WP142. The valuation date and the three year-settings stay as of %s; the central price is of %s, %d days "
                "later. Each pair is [as stored, with the three settings less %d/365 of a year]. Nothing else in this file "
                "uses the second value. E." % (VAL["valuation_date"], VP["central_date"], VD_DAYS, VD_DAYS))
VD = {
    "_note": _VD_NOTE,
    "valuation_date": VAL["valuation_date"], "price_date": VP["central_date"],
    "days": VD_DAYS, "years": r(VD_SHIFT, 4),
    "level_change": r(_vl["base"]["normal"] / LEVELS["base"]["normal"] - 1, 5),
    "level_base_normal": [r(LEVELS["base"]["normal"], 2), r(_vl["base"]["normal"], 2)],
    "level_base_hold": [r(LEVELS["base"]["hold"], 2), r(_vl["base"]["hold"], 2)],
    "return_by_case": {c: {a: [r(IRR[c][a], 4), r(_vi[c][a], 4)] for a in ("normal", "hold")} for c in CASES},
    "return_worlds_weighted_mean": {a: [r(IRR_W[a]["weighted_mean"], 4), r(_vw[a], 4)] for a in ("normal", "hold")},
    "max_abs_return_move": {a: r(max(abs(_vi[c][a] - IRR[c][a]) for c in CASES), 4) for a in ("normal", "hold")},
    "implied_normalized_eps_from_fy2029": [r(central, 1), r(_vimp, 1)],
    "terminal_eps_at_price_base": [r(TERM["base"], 1), r(_vterm, 1)],
}
valuation["after_results"]["if_valuation_date_moved_to_price_date"] = VD

checks = {}
checks["wp142_valuation_date_effect_is_small"] = (0 <= VD_DAYS <= 14 and abs(VD["level_change"]) < 0.005
                                                  and VD["max_abs_return_move"]["normal"] < 0.005
                                                  and VD["max_abs_return_move"]["hold"] < 0.01)
checks["fq2_model_inside_guide_plus_minus_5pct"] = abs(b["fiscal_quarters"]["FQ2_FY27"]["revenue_b"] / MU["fq2_fy2027_guide"]["revenue_b"] - 1) <= 0.05
checks["wp142_fq2_model_eps_within_5pct_of_guide_mid"] = abs(b["fiscal_quarters"]["FQ2_FY27"]["eps"] / g2_mid - 1) <= 0.05
checks["wp142_price_order_and_date"] = prices[0] < p_after < prices[2] and VP["central_date"] <= S["as_of"]
checks["fq1_model_within_10pct_of_reported"] = abs(b["fiscal_quarters"]["FQ1_FY27"]["revenue_b"] / fq1["revenue_b"] - 1) <= 0.10
checks["base_case_reproduces_rent_per_bit"] = all(
    abs(((1 - MAKERS["micron"][p]["n"]) * BASE_P[p][y] - K[p][y] * (1 - MAKERS["micron"][p]["m0"]))
        / (MAKERS["micron"][p]["m0"] - MAKERS["micron"][p]["n"]) - BASE_M[p][y]) < 1e-9 for p in PRODUCTS for y in YEARS)
checks["cases_ordered_fy2028_eps"] = (mu["cases"]["half"]["fiscal_years"]["FY2028"]["eps"] < mu["cases"]["bear"]["fiscal_years"]["FY2028"]["eps"]
                                      < mu["cases"]["base"]["fiscal_years"]["FY2028"]["eps"] < mu["cases"]["makers"]["fiscal_years"]["FY2028"]["eps"])
checks["cases_ordered_fy2029_eps"] = RAW["half"]["FY2029"] < RAW["bear"]["FY2029"] < RAW["base"]["FY2029"] < RAW["makers"]["FY2029"]
checks["cases_ordered_fy2030_eps"] = RAW["bear"]["FY2030"] < RAW["base"]["FY2030"] < RAW["makers"]["FY2030"]
checks["price_paths_match_ws25_year_averages"] = all(
    abs(year_avg(path, y) - tgt[y]) < 1e-9 for path, tgt in ((DR_BASE, P25["dram"]["base"]), (DR_BEAR, P25["dram"]["bear"]),
                                                            (DR_MAK, P25["dram"]["makers"]), (DR_HALF, P25["dram"]["bear"]),
                                                            (NAND_BASE, P25["nand"]["base"])) for y in Y25)
checks["case_rent_per_bit_within_10pct_of_ws25"] = all(abs(v["ours"] / v["ws25"] - 1) <= 0.10 for v in rpb_case.values())
checks["normal_margin_eps_below_case_eps"] = all(NORMAL[c][k] < RAW[c][k] for c in CASES for k in ("FY2029", "FY2030"))
checks["buyer_return_hold_above_normal_and_matches_value"] = all(
    IRR[c]["normal"] is not None and IRR[c]["hold"] is not None and IRR[c]["hold"] > IRR[c]["normal"]
    and all((IRR[c][a] > CEN[0]) == (value_ours(c, *CEN, a) > p_after) for a in ("normal", "hold"))
    and all(None not in IRR_RANGE[c][a] and IRR_RANGE[c][a][0] <= IRR[c][a] <= IRR_RANGE[c][a][1] for a in ("normal", "hold"))
    for c in CASES)
checks["wp78_levels_at_the_10pct_hurdle_match_the_returns"] = abs(CEN[0] - 0.10) < 1e-12 and all(
    (p_after <= LEVELS[c][a]) == (IRR[c][a] >= CEN[0]) for c in CASES for a in ("normal", "hold")) and all(
    min(LEVELS[WORLD_CASE[w]][a] for w in WORLD_CASE) <= LEVEL_W[a] <= max(LEVELS[WORLD_CASE[w]][a] for w in WORLD_CASE)
    for a in ("normal", "hold"))
checks["buyer_return_worlds_cover_the_rent_model"] = (abs(sum(P_WORLD.values()) - 1) < 1e-9 and set(WORLD_CASE.values()) <= set(CASES)
    and all(IRR_W[a]["of_weighted_value"] is not None
            and min(IRR[WORLD_CASE[w]][a] for w in WORLD_CASE) <= IRR_W[a]["of_weighted_value"] <= max(IRR[WORLD_CASE[w]][a] for w in WORLD_CASE)
            for a in ("normal", "hold")))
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
checks["wp79_hurdle_band_levels_match_the_returns"] = (
    all(abs(HB_LEVELS["%.2f" % CEN[0]][a] - LEVELS["base"][a]) < 1e-9 for a in ("normal", "hold"))
    and all((p_after <= HB_LEVELS["%.2f" % h][a]) == (IRR["base"][a] >= h) for h in HBAND for a in ("normal", "hold"))
    and all(HB_LEVELS["%.2f" % x][a] > HB_LEVELS["%.2f" % y][a] for x, y in zip(HBAND, HBAND[1:]) for a in ("normal", "hold")))
failed = [k for k, v in checks.items() if not v]

OUT = {
    "_about": "WP24 (2026-12-18): memory makers, what the Street prices against our memory path; WS25 (2026-12-18) extends it to FY2030 "
              "on the WS25 memory balance. See street_check.py. Inputs F2; everything computed E.",
    "as_of": S["as_of"],
    "cost_per_bit_index": {p: {y: r(K[p][y], 3) for y in YEARS} for p in PRODUCTS},
    "case_prices": {"hbm_by_year": {c: {y: r(v, 3) for y, v in HBM_P[c].items()} for c in HBM_P},
                    "nand_scale_bear": {y: r(v, 3) for y, v in PHI_BEAR.items()}, "nand_scale_makers": {y: r(v, 3) for y, v in PHI_MAK.items()},
                    "dram_half_scale_2028": r(s_half, 3),
                    "price_knots_2029_2030": {k: {y: r(v, 3) for y, v in kn.items()} for k, kn in KNOTS.items()},
                    "dram_year_avg_by_case": {c: {str(y): r(year_avg(CASES[c]["price"]["dram"], y), 3) for y in range(2027, 2031)} for c in CASES}},
    "dram_2028_over_2027_by_case": ours,
    "dram_2028_over_2027_by_case_6dp": ours_6dp,
    "micron": mu, "korea": kr, "price_views": views, "valuation": valuation, "fiscal_2029_2030": fiscal_2029_2030,
    "checks": checks, "checks_failed": failed,
}
os.makedirs(os.path.join(ROOT, "supply/dram/out"), exist_ok=True)
with open(os.path.join(ROOT, "supply/dram/out/street_check.json"), "w", encoding="utf-8") as f:
    json.dump(OUT, f, indent=1, ensure_ascii=False)

# ------------------------------------------------------------------ markdown summary
L = ["# Memory makers: what the Street prices, against our path (as of %s)" % S["as_of"], "",
     "Inputs are F2 (search results); every number computed here is E. Source: supply/dram/street_check.py.", "",
     "## Micron, by case (EPS, non-GAAP basis)", "",
     "| Case | DRAM 2028 avg / 2027 avg | FY2027 EPS (actual FQ1 + model) | FY2028 EPS | FY2028 / FY2027 | FY2028 at the Street's FY2027 | FY2029 EPS | FY2030 EPS | FY2030 / FY2028 |",
     "|---|---|---|---|---|---|---|---|---|"]
for c, v in mu["cases"].items():
    L.append("| %s | %.3f | %.1f | %.1f | %.3f | %.1f | %.1f | %.1f | %.3f |" % (
        c, ours[c], r(v["eps_fy2027_with_actual_fq1"], 1), r(v["fiscal_years"]["FY2028"]["eps"], 1), v["eps_fy2028_over_fy2027"],
        r(v["eps_fy2028_if_street_fy2027"], 1), r(v["fiscal_years"]["FY2029"]["eps"], 1), r(v["fiscal_years"]["FY2030"]["eps"], 1),
        v["eps_fy2030_over_fy2028"]))
L += ["", "Street: FY2027 %s-%s; FY2028 %s-%s." % (mu["street_range"]["fy2027"][0], mu["street_range"]["fy2027"][1],
                                                  mu["street_range"]["fy2028"][0], mu["street_range"]["fy2028"][1]),
      "Checks: FQ1 FY2027 model revenue $%sB against $%sB reported; FQ2 model $%sB against the guide $%s-%sB." % (
          mu["checks_against_reported"]["fq1_fy2027_revenue_model_b"], fq1["revenue_b"], mu["checks_against_reported"]["fq2_fy2027_revenue_model_b"],
          mu["checks_against_reported"]["fq2_fy2027_guide_b"][0], mu["checks_against_reported"]["fq2_fy2027_guide_b"][2]), "",
      "## Samsung and SK hynix (KRW trillion, operating profit)", "",
      "| Case | 2027 combined | 2027 / consensus | 2028 / 2027 | 2029 combined | 2030 combined | 2030 / 2028 |", "|---|---|---|---|---|---|---|"]
for c, v in kr["cases"].items():
    L.append("| %s | %s | %.3f | %.3f | %s | %s | %.3f |" % (c, v["2027"]["combined_with_non_memory_krw_t"][1], v["2027_over_consensus"], v["2028_over_2027"],
                                                        v["2029"]["combined_with_non_memory_krw_t"][1], v["2030"]["combined_with_non_memory_krw_t"][1], v["2030_over_2028"]))
L += ["", "Consensus 2027: %s (3Q26 run rate %s)." % (kr["consensus_2027_krw_t"], kr["run_rate_3q26_combined_krw_t"]), "",
      "## What Micron's share price implies", "",
      "- Prices: %.2f (%s); range %.2f (%s) to %.2f (%s)." % (p_after, VP["central_text"], prices[0], VP["low_text"], prices[2], VP["high_text"]),
      "- P/E on FY2028 consensus: %s." % ", ".join("%.2fx" % x for x in valuation["pe_on_fy2028_consensus"]),
      "- Normalized EPS from FY2029 implied by the price: %s (range %s-%s), %.1f%% from the FY2028 consensus (range %.1f%% to %.1f%%)." % (
          valuation["implied_normalized_eps_from_fy2029"]["central"], valuation["implied_normalized_eps_from_fy2029"]["low"],
          valuation["implied_normalized_eps_from_fy2029"]["high"], 100 * valuation["implied_fall_from_fy2028_consensus"]["central"],
          100 * valuation["implied_fall_from_fy2028_consensus"]["low"], 100 * valuation["implied_fall_from_fy2028_consensus"]["high"]),
      "- Street FY2030 against FY2028: %.1f%% (normalized), %.1f%% (GAAP)." % (100 * valuation["street_fy2030_vs_fy2028"]["normalized"],
                                                                            100 * valuation["street_fy2030_vs_fy2028"]["gaap"]),
      "- Our memory rent 2030 against 2028 (Micron's mix; WS25 base through the rent model): P10 %.1f%%, P50 %.1f%%, P90 %.1f%% "
      "(was the rule: P10 -74.3%%, P50 -34.2%%, P90 +32.2%%)." % tuple(
          100 * valuation["our_memory_rent_2030_vs_2028_micron_mix"][q] for q in ("p10", "p50", "p90")),
      ""]
AR = valuation["after_results"]
L += ["## After the 17 December results (WP142)", "",
      "- Price: %.2f on %s, %.1f%% from the price of the check before (%.2f); %.1f%% from the close before the results (%.2f); "
      "the first day %.1f%%; %.1f%% from the 2026 closing high." % (
          AR["price"], AR["price_date"], 100 * AR["price_over_before_wp142"], AR["price_before_wp142"], 100 * AR["since_close_before_results"],
          AR["close_before_results"], 100 * AR["first_day_after_results"], 100 * AR["below_2026_closing_high"]),
      "- The stock rose %.1f%% from the price of the check before to the close before the results and gave back %.1f%% of that rise." % (
          100 * AR["run_up_7_to_17_dec"], 100 * AR["share_of_run_up_given_back"]),
      "- FQ1 EPS beat: %.2f-%.2f; FQ2 EPS guide mid-point %.2f, %.2f-%.2f above the consensus before it; the model's FQ2 EPS %.2f "
      "against the guide %.2f-%.2f." % (
          AR["fq1_eps_beat"][0], AR["fq1_eps_beat"][1], AR["fq2_eps_guide_mid"], AR["fq2_guide_mid_over_consensus_before"][0],
          AR["fq2_guide_mid_over_consensus_before"][1], mu["checks_against_reported"]["fq2_fy2027_eps_model"],
          mu["checks_against_reported"]["fq2_fy2027_eps_guide"][0], mu["checks_against_reported"]["fq2_fy2027_eps_guide"][1]),
      "- FY2027 consensus bridge (E; no compiled consensus after the results was found): %.2f against %.2f before (%.1f%%)." % (
          AR["fy2027_consensus_bridge"], AR["fy2027_consensus_before"], 100 * AR["fy2027_consensus_bridge_over_before"]),
      "- Implied normalized EPS from FY2029: %.1f at the price of the check before, %.1f at the price, %.1f at the price and the bridge." % (
          AR["implied_normalized_eps_from_fy2029"]["at_price_before_wp142"], AR["implied_normalized_eps_from_fy2029"]["at_price"],
          AR["implied_normalized_eps_from_fy2029"]["at_price_and_bridge"]),
      "- Share repurchases added: $%.0fB, %.1f%% of the market value at the price ($%.1fB)." % (
          AR["buyback_added_b"], 100 * AR["buyback_added_over_market_value"], AR["market_value_b"]),
      ("- The valuation date and the three year-settings are those of the price date (%s): there is no shift to measure "
       "(WP150)." % VAL["valuation_date"]) if VD["days"] == 0 else
      "- The valuation date and the three year-settings stay as of %s; the price is of %s, %d days later. Moving the "
      "settings to the price date would lift each level by %.2f%% (the base buy level from %.2f to %.2f) and move the "
      "buyer's return by %.2f point or less with no rent after FY2030 (base %.2f%% to %.2f%%) and by %.2f point or less "
      "with the FY2030 EPS held." % (
          VAL["valuation_date"], VP["central_date"], VD["days"], 100 * VD["level_change"], VD["level_base_normal"][0],
          VD["level_base_normal"][1], 100 * VD["max_abs_return_move"]["normal"], 100 * VD["return_by_case"]["base"]["normal"][0],
          100 * VD["return_by_case"]["base"]["normal"][1], 100 * VD["max_abs_return_move"]["hold"]),
      ""]
F2930 = fiscal_2029_2030
VPS = F2930["value_per_share"]
L += ["## Fiscal 2029-2030 on the WS25 memory balance", "",
      "- Our FY2030 EPS: %s; Street FY2030 %s (normalized), %s (GAAP)." % (
          ", ".join("%s %.1f" % (c, F2930["our_eps"][c]["FY2030"]) for c in CASES), cons["fy2030"], gaap["fy2030"]),
      "- FY2030 against FY2028, ours: %s; the Street's: %.1f%% (normalized), %.1f%% (GAAP)." % (
          ", ".join("%s %.1f%%" % (c, 100 * F2930["our_fy2030_vs_fy2028"][c]) for c in CASES),
          100 * valuation["street_fy2030_vs_fy2028"]["normalized"], 100 * valuation["street_fy2030_vs_fy2028"]["gaap"]),
      "- EPS at normal margins (no rent), FY2030: %s." % ", ".join("%s %.1f" % (c, F2930["eps_at_normal_margins"][c]["FY2030"]) for c in CASES),
      "- The implied normalized EPS (%.1f) needs FY2030 memory prices at %.3f of our base (range %.3f-%.3f): standard DRAM about %.3f of 3Q26, %.1f%% from the 2027 average." % (
          central, F2930["price_scale_fy2030_for_implied_eps"]["central"], F2930["price_scale_fy2030_for_implied_eps"]["low"],
          F2930["price_scale_fy2030_for_implied_eps"]["high"], F2930["dram_price_fy2030"]["at_implied_eps_vs_3q26"],
          100 * F2930["dram_price_fy2030"]["at_implied_eps_vs_2027_avg"]),
      "- Value per share, no rent after FY2030: %s." % ", ".join("%s %.0f (%.0f-%.0f)" % (c, VPS["normal"][c]["central"], VPS["normal"][c]["low"], VPS["normal"][c]["high"]) for c in CASES),
      "- Value per share, FY2030 EPS holds: %s." % ", ".join("%s %.0f (%.0f-%.0f)" % (c, VPS["hold"][c]["central"], VPS["hold"][c]["low"], VPS["hold"][c]["high"]) for c in CASES),
      "- At %.2f the price pays for this EPS from FY2031 (share of the case's FY2030 rent kept): %s." % (
          p_after, ", ".join("%s %.1f (%.1f%%)" % (c, F2930["terminal_eps_at_price"][c]["eps_from_fy2031"],
                                                  100 * F2930["terminal_eps_at_price"][c]["share_of_fy2030_rent_kept"]) for c in CASES)),
      "- Buyer's return a year at %.2f (WP77; 10x and 0.875; sold at 10x the EPS from FY2031 at the end of FY2030), "
      "no rent after FY2030 / FY2030 EPS holds: %s." % (
          p_after, ", ".join("%s %.1f%% / %.1f%%" % (c, r(100 * IRR[c]["normal"], 1), r(100 * IRR[c]["hold"], 1)) for c in CASES)),
      "- The same by world (the rent model's memory case in each): %s; probability-weighted mean %.1f%% / %.1f%%; "
      "the return on the probability-weighted value %.1f%% / %.1f%%." % (
          ", ".join("%s (%s, %.1f%%) %.1f%% / %.1f%%" % (w, WORLD_CASE[w], r(100 * P_WORLD[w], 1), r(100 * IRR[WORLD_CASE[w]]["normal"], 1),
                                                      r(100 * IRR[WORLD_CASE[w]]["hold"], 1)) for w in WORLD_CASE),
          r(100 * IRR_W["normal"]["weighted_mean"], 1), r(100 * IRR_W["hold"]["weighted_mean"], 1),
          r(100 * IRR_W["normal"]["of_weighted_value"], 1), r(100 * IRR_W["hold"]["of_weighted_value"], 1)),
      "- Entry levels at 10%% (WP78; the value per share at the hurdle, which does not depend on the price), no rent "
      "after FY2030 / FY2030 EPS holds: %s; by world %s; probability-weighted %.0f / %.0f." % (
          ", ".join("%s %.0f / %.0f" % (c, r(LEVELS[c]["normal"], 0), r(LEVELS[c]["hold"], 0)) for c in CASES),
          ", ".join("%s %.0f / %.0f" % (w, r(LEVELS[WORLD_CASE[w]]["normal"], 0), r(LEVELS[WORLD_CASE[w]]["hold"], 0))
                    for w in WORLD_CASE), r(LEVEL_W["normal"], 0), r(LEVEL_W["hold"], 0)),
      "- Entry levels by hurdle (WP79; base case, no rent after FY2030 / FY2030 EPS holds): %s." % "; ".join(
          "%.0f%% %.0f / %.0f" % (100 * float(h_), r(d_["normal"], 0), r(d_["hold"], 0)) for h_, d_ in HB_LEVELS.items()),
      "- Lowest FY2030 operating margin across the cases: %.1f%% (%s)." % (100 * F2930["lowest_fy2030_op_margin"]["margin"],
                                                                         F2930["lowest_fy2030_op_margin"]["case"]),
      "", "Checks failed: %d" % len(failed)]
with open(os.path.join(ROOT, "supply/dram/out/street_check.md"), "w", encoding="utf-8") as f:
    f.write("\n".join(L) + "\n")

print("micron FY2028 EPS by case:", {c: v["fiscal_years"]["FY2028"]["eps"] for c, v in mu["cases"].items()},
      "| FY28/FY27:", {c: v["eps_fy2028_over_fy2027"] for c, v in mu["cases"].items()})
print("micron FY2029 / FY2030 EPS by case:", {c: (F2930["our_eps"][c]["FY2029"], F2930["our_eps"][c]["FY2030"]) for c in CASES},
      "| normal-margin FY2030:", {c: F2930["eps_at_normal_margins"][c]["FY2030"] for c in CASES})
print("price scale for implied EPS:", F2930["price_scale_fy2030_for_implied_eps"], "| value per share:", VPS,
      "| terminal at price:", F2930["terminal_eps_at_price"])
print("buyer's return normal/hold:", {c: (r(IRR[c]["normal"], 4), r(IRR[c]["hold"], 4)) for c in CASES},
      "| worlds:", {a: {k: r(v, 4) for k, v in d.items()} for a, d in IRR_W.items()})
print("checks failed %d" % len(failed), failed)
