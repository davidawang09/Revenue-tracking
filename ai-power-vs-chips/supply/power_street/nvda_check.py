#!/usr/bin/env python3
"""
WP71 (2026-12-19): Nvidia. What the share price pays for, against our money path and the rent model's merchant-GPU
rent (the nvidia link). WP72 (2026-12-19): the rent model now counts volume from the run rate, so its own Nvidia
path is the money path; that path is gone from the table, and a check holds the two together.

Question: the rent model counts Nvidia's data-center operating margin above a normal margin as rent (P50 $122B a year
at the Q3 FY2027 run rate). On our path, money caps chips from 2028, so the rent falls to $92B in 2030 (P50; the
excess margin falls from 0.28 of revenue to 0.15). The price fell by half from its October record. Does today's price
pay for more or less than our path? How much of the 2030 rent does it pay for after 2030, and what return does a buyer
at today's price earn on each path?

Method
  1. Revenue paths for data-center revenue by calendar year, 2027-2030:
       money     = the money model's funded Nvidia revenue (P50; vendor lens for 2027, WS21 for 2028-2030);
       money_p10 / money_p90 = its P10 and P90 (the same margins);
       worlds    = the money path x (the world's Nvidia driver / the base driver), for the four worlds of the
                   reconciliation;
     (Until WP72 a 'rent' path, the Q3 FY2027 run rate x the driver's growth from the 2026 average, sat about 11% above
     the money path because it counted the 2026 ramp twice. The rent model now divides that growth by 1.113, the run
     rate over the funded 2026 revenue, so its path is the money path.)
       outlook   = Nvidia's own calendar-2027 outlook (vendor lens, P50) held flat, at the 2027 margin, for good (a
                   high bar, not a forecast).
  2. Operating margin = the normal margin (P50 0.39) + the excess margin; excess margin = the rent model's P50 rent /
     (the run rate x the driver / the run-rate factor) for each year (base and each world). After 2030: normal + k x the 2030 excess
     margin, on revenue that grows at g. Edge Computing revenue ($32.8B a year, growing at g) earns the normal margin.
  3. Owner cash flow = operating income x (1 - tax) x cash conversion. Value = 2027-2030 cash flow + the perpetuity
     from 2031 + net cash + the cash from 26 October to 31 December 2026 less the December dividend (E). Mid-year
     discounting from the valuation date.
  4. Readings: (a) the return (IRR) at today's price on each path, for k = 0 and k = 1; (b) the k that the price pays
     for at a 10% cost of equity, the steady margin after 2030 that it means, and the parts of the price (the normal
     business, the 2027-2030 rent, the rent after 2030); (c) the P/E on our 2027 EPS and on the Street's FY2028 EPS;
     (d) a grid over cost of equity, growth, normal margin, cash conversion and price; (e) a reading rule for the
     Q1 FY2028 revenue guide (late February 2027): the guide that our money path needs and the one that Nvidia's own
     outlook needs.

Labels: inputs carry their own labels in nvda_street.json (F2, E, S); every number computed here is E.
Reads: supply/power_street/inputs/nvda_street.json; supply/rent/inputs/rent_inputs.json;
supply/rent/out/rent_balance.json; supply/money/out/money_balance.json.
Writes: supply/power_street/out/nvda_check.json and supply/power_street/out/nvda_check.md.
Run from ai-power-vs-chips/:  python3 -I supply/power_street/nvda_check.py
"""
import itertools
import json
import os
import statistics
from datetime import date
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


def hu(x, n):
    """Half-up rounding to n places, as text, from the raw value: the markdown rounds once, from RAW, never from the
    rounded numbers kept in the JSON."""
    return str(hq(Decimal(repr(float(x))), Decimal(1).scaleb(-n)))


def pct(x, n=1):
    return hu(100 * x, n) + "%"


S = J("supply/power_street/inputs/nvda_street.json")
RI = J("supply/rent/inputs/rent_inputs.json")
RB = J("supply/rent/out/rent_balance.json")
MB = J("supply/money/out/money_balance.json")

VAL = date.fromisoformat(S["valuation_date"])
V = S["valuation"]
RATES, GROWTHS, TAX, CONVS, BAND = V["cost_of_equity"], V["growth"], V["tax_rate"], V["cash_conversion"], V["price_band"]
R_MID, G_MID, C_MID = RATES[1], GROWTHS[1], CONVS[1]
HURDLE = R_MID
CO = S["company"]
PRICE, SHARES = CO["price"]["central"], CO["shares_m"]["value"]
SHARE_RANGE = CO["shares_m"]["range"]
NET_CASH = CO["cash_b"]["value"] - CO["debt_b"]["value"]
EDGE0 = CO["edge"]["annual_b"]
YEARS = (2027, 2028, 2029, 2030)
YS = [str(y) for y in YEARS]

NV_IN = next(x for x in RI["links"] if x["id"] == "nvidia")
NV_OUT = next(x for x in RB["rent_links"] if x["id"] == "nvidia")
PART = NV_IN["parts"][0]
RUN_RATE = PART["revenue"][1]
RRF = float(PART.get("run_rate_over_2026", 1.0))         # WP72: the run rate over the funded 2026 revenue
DRV_NV = RB["checks"]["drivers_p50"]["nvidia_rev"]        # the money model's growth from the 2026 average (P50)
M_NOW = PART["margin_now"][1]
NORMALS = PART["margin_normal"]
NORMAL = NORMALS[1]
VOL = {y: DRV_NV[y] / RRF for y in YS}   # volume against the run rate, unrounded (the rent model rounds its index)
RENT = {y: NV_OUT["rent_path_b"][y][1] for y in YS}
RENT_NOW = NV_OUT["rent_now_b"][1]
MULT = {y: NV_OUT["reported_multiplier_p50"][y] for y in YS}
WORLDS = RB["worlds"]["worlds"]

# ------------------------------------------------------------------ the money model's funded Nvidia revenue
VL = MB["vendor_lens"]["years"]
W21F = MB["ws21_2029_2030"]["nvidia_revenue_funded_b_p10_p50_p90"]
FUNDED = {"2027": VL["2027"]["nvidia"]["funded_b_p10_p50_p90"]}
for y in ("2028", "2029", "2030"):
    FUNDED[y] = W21F[y]
OUTLOOK_2027 = VL["2027"]["nvidia"]["outlook_cy_b_p10_p50_p90"][1]


def years_to(d):
    return (d - VAL).days / 365.25


T = {y: years_to(date(int(y), 7, 1)) for y in YS}

# the cash from 26 October to 31 December 2026 (67 of the 98 days of Q4 FY2027), less the December dividend (E)
Q4 = CO["q4_fy27_guide"]
Q4_MARGIN = (Q4["revenue_b"] * sum(Q4["gross_margin"]) / 2 - Q4["non_gaap_opex_b"]) / Q4["revenue_b"]
Q4_DAYS = 7 * Q4["weeks"]
STUB_DAYS = (date(2026, 12, 31) - date(2026, 10, 25)).days
DIV_Q = CO["q3_fy27"]["dividends_b"]


def stub_cash(conv):
    return Q4["revenue_b"] * Q4_MARGIN * (1 - TAX) * conv * STUB_DAYS / Q4_DAYS - DIV_Q


# ------------------------------------------------------------------ paths
def excess_from(rent, idx):
    return {y: rent[y] / (RUN_RATE * idx[y]) for y in YS}


EXCESS_BASE = excess_from(RENT, VOL)
EXCESS_NOW = M_NOW - NORMAL


def path(revenue, excess, label):
    return {"revenue": dict(revenue), "excess": dict(excess), "label": label}


PATHS = {
    "money": path({y: FUNDED[y][1] for y in YS}, EXCESS_BASE, "our money path (funded revenue, P50)"),
    "money_p10": path({y: FUNDED[y][0] for y in YS}, EXCESS_BASE, "our money path, funded revenue at P10"),
    "money_p90": path({y: FUNDED[y][2] for y in YS}, EXCESS_BASE, "our money path, funded revenue at P90"),
}
for wid, w in WORLDS.items():
    widx = {y: w["drivers_p50"]["nvidia_rev"][y] for y in YS}
    wrent = {y: w["by_link_p50_b"]["nvidia"][y] for y in YS}
    PATHS["w_" + wid] = path({y: FUNDED[y][1] * widx[y] / DRV_NV[y] for y in YS},
                             excess_from(wrent, {y: widx[y] / RRF for y in YS}),
                             "world: " + w["name"])
OUT_EXCESS_2027 = EXCESS_BASE["2027"]
PATHS["outlook"] = path({y: OUTLOOK_2027 for y in YS}, {y: OUT_EXCESS_2027 for y in YS},
                        "Nvidia's 2027 outlook held flat at the 2027 margin")


def edge(y, g):
    return EDGE0 * (1 + g) ** (int(y) - 2026)


def op_income(p, y, normal, g):
    return p["revenue"][y] * (normal + p["excess"][y]) + edge(y, g) * normal


def value(pid, k, rate, g, normal=NORMAL, conv=C_MID, upto_norm=False):
    """Value of the shares ($B). upto_norm: the normal margin in every year (no rent at all)."""
    p = PATHS[pid]
    v = 0.0
    for y in YS:
        ex = 0.0 if upto_norm else p["excess"][y]
        oi = p["revenue"][y] * (normal + ex) + edge(y, g) * normal
        v += oi * (1 - TAX) * conv / (1 + rate) ** T[y]
    ex30 = 0.0 if upto_norm else p["excess"]["2030"]
    oi31 = (p["revenue"]["2030"] * (normal + k * ex30) + edge("2030", g) * normal) * (1 + g)
    v += oi31 * (1 - TAX) * conv / (rate - g) / (1 + rate) ** T["2030"]
    return v + NET_CASH + stub_cash(conv)


def mv(price=None, shares=None):
    return (PRICE if price is None else price) * (SHARES if shares is None else shares) / 1000.0


def solve_k(pid, rate=HURDLE, g=G_MID, price=None, shares=None, **kw):
    v0, v1 = value(pid, 0.0, rate, g, **kw), value(pid, 1.0, rate, g, **kw)
    return (mv(price, shares) - v0) / (v1 - v0), v0, v1


def irr(pid, k, g=G_MID, price=None, shares=None, **kw):
    """The cost of equity at which the value equals the market value. Bisection; None if outside (g + 0.5 pt, 60%)."""
    target = mv(price, shares)
    lo, hi = g + 0.005, 0.60
    if value(pid, k, lo, g, **kw) - target < 0 or value(pid, k, hi, g, **kw) - target > 0:
        return None
    for _ in range(200):
        mid = (lo + hi) / 2
        if value(pid, k, mid, g, **kw) - target > 0:
            lo = mid
        else:
            hi = mid
    return (lo + hi) / 2


def k_reading(k):
    if k < -1.0:
        return "below the value with no rent after 2030; k is not a useful reading"
    if k < 0.25:
        return "about none of the 2030 rent after 2030"
    if k < 0.75:
        return "part of the 2030 rent after 2030"
    if k <= 1.25:
        return "about the 2030 rent kept for good"
    return "more than the 2030 rent kept for good"


# ------------------------------------------------------------------ readings
M = mv()
RAW = {"market_value_b": M, "net_cash_b": NET_CASH, "stub_cash_b": stub_cash(C_MID), "q4_margin": Q4_MARGIN,
       "paths": {}}
for pid, p in PATHS.items():
    k_star, v0, v1 = solve_k(pid)
    vn = value(pid, 0.0, HURDLE, G_MID, upto_norm=True)
    RAW["paths"][pid] = {
        "label": p["label"], "revenue": p["revenue"], "excess": p["excess"],
        "margin": {y: NORMAL + p["excess"][y] for y in YS},
        "rent_b": {y: p["revenue"][y] * p["excess"][y] for y in YS},
        "op_income_b": {y: op_income(p, y, NORMAL, G_MID) for y in YS},
        "irr_k0": irr(pid, 0.0), "irr_k1": irr(pid, 1.0),
        "k_at_hurdle": k_star, "value_k0_b": v0, "value_k1_b": v1, "value_normal_b": vn,
        "steady_margin": NORMAL + k_star * p["excess"]["2030"],
    }
B = RAW["paths"]["money"]
# parts of the price on our money path at the hurdle
PARTS = {"normal_business_b": B["value_normal_b"], "rent_2027_2030_b": B["value_k0_b"] - B["value_normal_b"],
         "rent_after_2030_priced_b": M - B["value_k0_b"]}
# EPS for calendar 2027 (operating income after tax plus interest on net cash, per share)
INT = V["interest_on_net_cash"] * NET_CASH


def eps(pid, y="2027"):
    return (RAW["paths"][pid]["op_income_b"][y] + INT) * (1 - TAX) / SHARES * 1000.0


EPS = {pid: eps(pid) for pid in ("money", "money_p10", "money_p90", "outlook")}
STREET = S["street"]["fy2028_eps"]
ST_VALUES = [s_["value"] for s_ in STREET]
CYF = S["street"]["cy_factor_2027"]
PE = {"money_2027": PRICE / EPS["money"], "outlook_2027": PRICE / EPS["outlook"],
      "street_fy2028": [PRICE / max(ST_VALUES), PRICE / min(ST_VALUES)]}
ST_CY = [v_ * CYF for v_ in ST_VALUES]
EPS_GAP = [EPS["money"] / max(ST_CY) - 1, EPS["money"] / min(ST_CY) - 1]

# grid on the money path: cost of equity x growth x normal margin x cash conversion x price
kpts, i0pts, i1pts = [], [], []
for rate, g, nm, cv, band in itertools.product(RATES, GROWTHS, NORMALS, CONVS, (-BAND, 0.0, BAND)):
    price = PRICE * (1 + band)
    kpts.append(solve_k("money", rate, g, price, normal=nm, conv=cv)[0])
for g, nm, cv, band in itertools.product(GROWTHS, NORMALS, CONVS, (-BAND, 0.0, BAND)):
    price = PRICE * (1 + band)
    i0pts.append(irr("money", 0.0, g, price, normal=nm, conv=cv))
    i1pts.append(irr("money", 1.0, g, price, normal=nm, conv=cv))
qs = statistics.quantiles(kpts, n=10)
GRID = {"points": len(kpts), "k_min": min(kpts), "k_p10": qs[0], "k_median": statistics.median(kpts), "k_p90": qs[-1],
        "k_max": max(kpts), "share_k_at_or_above_0": sum(1 for x in kpts if x >= 0) / len(kpts),
        "share_k_at_or_above_1": sum(1 for x in kpts if x >= 1) / len(kpts),
        "irr_points": len(i0pts), "irr_k0": [min(i0pts), max(i0pts)], "irr_k1": [min(i1pts), max(i1pts)]}
# share-count sensitivity (no grid: one line)
SHARES_SENS = {str(int(s_)): {"k": solve_k("money", shares=s_)[0], "irr_k0": irr("money", 0.0, shares=s_)}
               for s_ in SHARE_RANGE}
# normal-margin sensitivity (k and the steady margin are redefined around each normal)
NORMAL_SENS = {}
for nm in NORMALS:
    kn, vn0, vn1 = solve_k("money", normal=nm)
    NORMAL_SENS[str(nm)] = {"normal": nm, "k": kn, "steady_margin": nm + kn * PATHS["money"]["excess"]["2030"],
                            "irr_k0": irr("money", 0.0, normal=nm), "irr_k1": irr("money", 1.0, normal=nm)}

# ------------------------------------------------------------------ reading rule: the Q1 FY2028 guide
RR = S["reading_rule"]
EDGE_Q = CO["q3_fy27"]["edge_revenue_b"]
Q4_DC = Q4["revenue_b"] - EDGE_Q * Q4["weeks"] / 13.0
W0 = Q4_DC / Q4["weeks"]
JAN, NOVDEC = RR["jan_2027_weeks"], RR["q4_fy28_weeks_in_2027"]


def cy2027(q, w=W0):
    return w * (JAN + 13.0 * (q + q ** 2 + q ** 3) + NOVDEC * q ** 4)


def solve_q(target, w=W0):
    lo, hi = 0.5, 2.0
    for _ in range(200):
        mid = (lo + hi) / 2
        if cy2027(mid, w) < target:
            lo = mid
        else:
            hi = mid
    return (lo + hi) / 2


RULE = {}
for name, tgt in (("money_p10", FUNDED["2027"][0]), ("money", FUNDED["2027"][1]), ("money_p90", FUNDED["2027"][2]),
                  ("outlook", OUTLOOK_2027)):
    q = solve_q(tgt)
    RULE[name] = {"cy2027_dc_b": tgt, "q_weekly_growth": q, "q1_fy28_dc_b": 13.0 * W0 * q,
                  "q1_fy28_revenue_b": 13.0 * W0 * q + EDGE_Q}
# the same with the Q4 guide's band (a Q4 beat raises the base)
RULE_BAND = {}
for side, b in (("low", -Q4["band"]), ("high", Q4["band"])):
    w = (Q4["revenue_b"] * (1 + b) - EDGE_Q * Q4["weeks"] / 13.0) / Q4["weeks"]
    RULE_BAND[side] = {"q4_revenue_b": Q4["revenue_b"] * (1 + b)}
    RULE_BAND[side].update({n_: 13.0 * w * solve_q(t_, w) + EDGE_Q
                            for n_, t_ in (("money", FUNDED["2027"][1]), ("outlook", OUTLOOK_2027))})

# ------------------------------------------------------------------ checks
checks = []


def check(name, ok, detail):
    checks.append({"check": name, "ok": bool(ok), "detail": detail})


check("the funded 2028 revenue is the same in the vendor lens and WS21",
      VL["2028"]["nvidia"]["funded_b_p10_p50_p90"] == W21F["2028"], [VL["2028"]["nvidia"]["funded_b_p10_p50_p90"], W21F["2028"]])
check("the rent model's run rate is 4 x the Q3 data-center revenue", abs(RUN_RATE - 4 * CO["q3_fy27"]["dc_revenue_b"]) < 0.05,
      [RUN_RATE, CO["q3_fy27"]["dc_revenue_b"]])
check("the rent model's margin now is the Q3 non-GAAP operating margin",
      abs(M_NOW - CO["q3_fy27"]["non_gaap_operating_income_b"] / CO["q3_fy27"]["revenue_b"]) < 0.001,
      [M_NOW, r(CO["q3_fy27"]["non_gaap_operating_income_b"] / CO["q3_fy27"]["revenue_b"], 4)])
check("the 2027 margin on our path is within 1 point of the Q4 FY2027 guide's operating margin",
      abs(NORMAL + EXCESS_BASE["2027"] - Q4_MARGIN) < 0.01, [r(NORMAL + EXCESS_BASE["2027"], 4), r(Q4_MARGIN, 4)])
check("the excess margin falls every year on our path", all(EXCESS_BASE[a] > EXCESS_BASE[b] for a, b in zip(YS, YS[1:])),
      {y: r(v, 4) for y, v in EXCESS_BASE.items()})
check("the excess margin from the rent path is within 0.01 of (margin now - normal) x the multiplier",
      all(abs(EXCESS_BASE[y] - EXCESS_NOW * MULT[y]) < 0.01 for y in YS),
      {y: [r(EXCESS_BASE[y], 4), r(EXCESS_NOW * MULT[y], 4)] for y in YS})
check("value is linear in k", all(abs(value(pid, 0.5, HURDLE, G_MID) - (RAW["paths"][pid]["value_k0_b"] + RAW["paths"][pid]["value_k1_b"]) / 2) < 1e-6
                                 for pid in PATHS), "")
check("the value at the solved k equals the market value",
      all(abs(value(pid, RAW["paths"][pid]["k_at_hurdle"], HURDLE, G_MID) - M) < 1e-6 for pid in PATHS), "")
check("the return at the solved k equals the cost of equity used to solve it",
      abs(irr("money", RAW["paths"]["money"]["k_at_hurdle"]) - HURDLE) < 1e-6, "")
check("the return is higher at k = 1 than at k = 0 on every path",
      all(RAW["paths"][pid]["irr_k1"] > RAW["paths"][pid]["irr_k0"] for pid in PATHS), "")
check("the parts of the price add up to the market value", abs(sum(PARTS.values()) - M) < 1e-6, r(sum(PARTS.values()), 3))
check("growth below the cost of equity on the whole grid", max(GROWTHS) < min(RATES), [max(GROWTHS), min(RATES)])
check("the reading rule's weekly growth solves calendar 2027 for each target",
      all(abs(cy2027(RULE[n_]["q_weekly_growth"]) - RULE[n_]["cy2027_dc_b"]) < 1e-6 for n_ in RULE), "")
check("the Q1 FY2028 guide rises from the money P10 to Nvidia's outlook",
      RULE["money_p10"]["q1_fy28_revenue_b"] < RULE["money"]["q1_fy28_revenue_b"] < RULE["money_p90"]["q1_fy28_revenue_b"]
      and RULE["money"]["q1_fy28_revenue_b"] < RULE["outlook"]["q1_fy28_revenue_b"], "")
check("Q4 FY2027 has 98 days and 67 of them fall in 2026", Q4_DAYS == 98 and STUB_DAYS == 67, [Q4_DAYS, STUB_DAYS])
check("WP72: the rent model's Nvidia path (run rate x volume against the run rate) is within 1.5% of the money path",
      all(abs(RUN_RATE * VOL[y] / FUNDED[y][1] - 1) < 0.015 for y in YS),
      {y: [r(RUN_RATE * VOL[y], 1), FUNDED[y][1]] for y in YS})
check("WP72: the rent model's reported volume index is the driver / the run-rate factor",
      all(abs(NV_OUT["volume_index_p50"][y] - DRV_NV[y] / RRF) < 0.011 for y in YS),
      {y: [NV_OUT["volume_index_p50"][y], r(DRV_NV[y] / RRF, 3)] for y in YS})
check("the worlds' probabilities sum to 1", abs(sum(w["p_world"] for w in WORLDS.values()) - 1) < 1e-9,
      sum(w["p_world"] for w in WORLDS.values()))
# WP78: entry levels. The value per share at the hurdle (10% a year) on each path, from the values at the hurdle above:
# k = 0 (no rent after 2030) and k = 1 (the 2030 rent kept for good). A buyer at or below the k = 0 level earns at least
# 10% a year on the path with no rent after it; above the k = 1 level, less than 10% even with the rent kept. The levels
# do not depend on the share price.
LEVELS = {pid: {k_: RAW["paths"][pid]["value_%s_b" % k_] * 1000.0 / SHARES for k_ in ("k0", "k1")} for pid in PATHS}
LEVEL_W = {k_: sum(w["p_world"] * LEVELS["w_" + wid][k_] for wid, w in WORLDS.items()) for k_ in ("k0", "k1")}
LEVEL_WORST = min(WORLDS, key=lambda wid: LEVELS["w_" + wid]["k0"])
check("WP78: the price is at or below a path's level exactly when the return on that path is at or above the hurdle",
      all((PRICE <= LEVELS[pid][k_]) == (RAW["paths"][pid]["irr_" + k_] is not None and RAW["paths"][pid]["irr_" + k_] >= HURDLE)
          for pid in PATHS for k_ in ("k0", "k1")),
      {pid: [r(LEVELS[pid]["k0"], 2), r(LEVELS[pid]["k1"], 2)] for pid in PATHS})
# WP79: the hurdle band. The value per share on our money path (P50) at hurdles of 8-12% a year, with k = 0 and
# k = 1, the same construction as the levels at 10% above. The price is at or below the level at hurdle h exactly
# when the return is at or above h, so the group at each hurdle follows from the two returns. The levels fall as the
# hurdle rises.
HBAND = (0.08, 0.09, 0.10, 0.11, 0.12)
HB_PATH = "money"
HB_LEVELS = {"%.2f" % h: {k_: value(HB_PATH, kk, h, G_MID) * 1000.0 / SHARES for k_, kk in (("k0", 0.0), ("k1", 1.0))}
             for h in HBAND}
check("WP79: at the 10% hurdle the band's levels equal the entry levels",
      all(abs(HB_LEVELS["%.2f" % HURDLE][k_] - LEVELS[HB_PATH][k_]) < 1e-6 for k_ in ("k0", "k1")), "")
check("WP79: on each hurdle of the band the price is at or below the level exactly when the return is at or above it",
      all((PRICE <= HB_LEVELS["%.2f" % h][k_]) == (RAW["paths"][HB_PATH]["irr_" + k_] is not None and
                                                   RAW["paths"][HB_PATH]["irr_" + k_] >= h) for h in HBAND for k_ in ("k0", "k1")),
      {h_: [r(v_["k0"], 2), r(v_["k1"], 2)] for h_, v_ in HB_LEVELS.items()})
check("WP79: the levels fall as the hurdle rises",
      all(HB_LEVELS["%.2f" % a][k_] > HB_LEVELS["%.2f" % b][k_] for a, b in zip(HBAND, HBAND[1:]) for k_ in ("k0", "k1")), "")


def usd(x):
    return "$" + hu(x, 0)


failed = [c_["check"] for c_ in checks if not c_["ok"]]


# ------------------------------------------------------------------ outputs
def pr_path(pid):
    rp = RAW["paths"][pid]
    return {"label": rp["label"], "revenue_b": {y: r(v, 1) for y, v in rp["revenue"].items()},
            "excess_margin": {y: r(v, 4) for y, v in rp["excess"].items()},
            "margin": {y: r(v, 4) for y, v in rp["margin"].items()},
            "rent_b": {y: r(v, 1) for y, v in rp["rent_b"].items()},
            "op_income_b": {y: r(v, 1) for y, v in rp["op_income_b"].items()},
            "irr_k0": None if rp["irr_k0"] is None else r(rp["irr_k0"], 4),
            "irr_k1": None if rp["irr_k1"] is None else r(rp["irr_k1"], 4),
            "k_at_hurdle": r(rp["k_at_hurdle"], 3), "k_reading": k_reading(rp["k_at_hurdle"]),
            "value_k0_b": r(rp["value_k0_b"], 1), "value_k1_b": r(rp["value_k1_b"], 1),
            "value_normal_b": r(rp["value_normal_b"], 1), "steady_margin": r(rp["steady_margin"], 4)}


WORLD_IRR = {wid: {"p_world": w["p_world"], "irr_k0": RAW["paths"]["w_" + wid]["irr_k0"],
                   "irr_k1": RAW["paths"]["w_" + wid]["irr_k1"]} for wid, w in WORLDS.items()}
W_MEAN = {"irr_k0": sum(v_["p_world"] * v_["irr_k0"] for v_ in WORLD_IRR.values()),
          "irr_k1": sum(v_["p_world"] * v_["irr_k1"] for v_ in WORLD_IRR.values())}


def show():
    """The numbers that the doc and the summary report show, rounded half-up once from the raw values to the places
    shown. Readers format these and never round the JSON numbers again."""
    P_ = RAW["paths"]
    return {
        "price": PRICE, "market_value_b": r(M, 0), "net_cash_b": r(NET_CASH, 1), "stub_cash_b": r(RAW["stub_cash_b"], 1),
        "irr_pct": {pid: {"k0": None if P_[pid]["irr_k0"] is None else r(100 * P_[pid]["irr_k0"], 1),
                          "k1": None if P_[pid]["irr_k1"] is None else r(100 * P_[pid]["irr_k1"], 1)} for pid in PATHS},
        "worlds_weighted_irr_pct": {"k0": r(100 * W_MEAN["irr_k0"], 1), "k1": r(100 * W_MEAN["irr_k1"], 1)},
        "k_at_10pct": {pid: r(P_[pid]["k_at_hurdle"], 2) for pid in PATHS},
        "levels": {pid: {k_: r(v_, 0) for k_, v_ in LEVELS[pid].items()} for pid in PATHS},
        "levels_worlds_weighted": {k_: r(v_, 0) for k_, v_ in LEVEL_W.items()},
        "levels_by_hurdle": {h_: {k_: r(v_, 0) for k_, v_ in d_.items()} for h_, d_ in HB_LEVELS.items()},
        "k_reading_money": k_reading(P_["money"]["k_at_hurdle"]),
        "steady_margin_pct": {pid: r(100 * P_[pid]["steady_margin"], 0) for pid in ("money",)},
        "margin_pct_money": {y: r(100 * P_["money"]["margin"][y], 0) for y in YS},
        "excess_pct_money": {y: r(100 * P_["money"]["excess"][y], 1) for y in YS},
        "excess_now_pct": r(100 * EXCESS_NOW, 1),
        "paths_table": {pid: {"label": P_[pid]["label"], "rev_2027_b": r(P_[pid]["revenue"]["2027"], 0),
                              "rev_2028_b": r(P_[pid]["revenue"]["2028"], 0),
                              "rev_2030_b": r(P_[pid]["revenue"]["2030"], 0),
                              "margin_2027_pct": r(100 * P_[pid]["margin"]["2027"], 0),
                              "margin_2030_pct": r(100 * P_[pid]["margin"]["2030"], 0)} for pid in PATHS},
        "revenue_money_b": {y: r(P_["money"]["revenue"][y], 0) for y in YS},
        "rent_model_revenue_b": {y: r(RUN_RATE * VOL[y], 0) for y in YS},
        "rent_money_b": {y: r(P_["money"]["rent_b"][y], 0) for y in YS},
        "parts_b": {k_: r(v_, 0) for k_, v_ in PARTS.items()},
        "parts_pct": {k_: r(100 * v_ / M, 0) for k_, v_ in PARTS.items()},
        "eps_2027": {pid: r(v_, 2) for pid, v_ in EPS.items()},
        "street_fy2028_eps": [min(ST_VALUES), max(ST_VALUES)],
        "street_cy2027_eps": [r(min(ST_CY), 2), r(max(ST_CY), 2)],
        "eps_gap_money_vs_street_pct": [r(100 * EPS_GAP[0], 0), r(100 * EPS_GAP[1], 0)],
        "pe": {"money_2027": r(PE["money_2027"], 1),
               "outlook_2027": r(PE["outlook_2027"], 1), "street_fy2028": [r(PE["street_fy2028"][0], 1), r(PE["street_fy2028"][1], 1)]},
        "grid_k": [r(GRID["k_min"], 2), r(GRID["k_max"], 2)], "grid_k_median": r(GRID["k_median"], 2),
        "grid_share_k_ge_0_pct": r(100 * GRID["share_k_at_or_above_0"], 0),
        "grid_share_k_ge_1_pct": r(100 * GRID["share_k_at_or_above_1"], 0),
        "grid_irr_k0_pct": [r(100 * GRID["irr_k0"][0], 1), r(100 * GRID["irr_k0"][1], 1)],
        "grid_irr_k1_pct": [r(100 * GRID["irr_k1"][0], 1), r(100 * GRID["irr_k1"][1], 1)],
        "normal_k": {n_: r(v_["k"], 2) for n_, v_ in NORMAL_SENS.items()},
        "normal_irr_k0_pct": {n_: r(100 * v_["irr_k0"], 1) for n_, v_ in NORMAL_SENS.items()},
        "rule_q1_guide_b": {n_: r(v_["q1_fy28_revenue_b"], 0) for n_, v_ in RULE.items()},
        "rule_q1_weekly_growth_pct": {n_: r(100 * (v_["q_weekly_growth"] - 1), 1) for n_, v_ in RULE.items()},
        "rule_band_b": {b_: {n_: r(v_, 1 if n_ == "q4_revenue_b" else 0) for n_, v_ in row.items()}
                        for b_, row in RULE_BAND.items()},
        "q4_margin_pct": r(100 * Q4_MARGIN, 1), "q4_dc_b": r(Q4_DC, 1),
        "q4_weekly_vs_q3_pct": r(100 * ((Q4["revenue_b"] / Q4["weeks"]) / (CO["q3_fy27"]["revenue_b"] / 13.0) - 1), 1),
        "funded_2027_b": FUNDED["2027"], "outlook_2027_b": OUTLOOK_2027,
    }


DISPLAY = show()
DISPLAY["_about"] = "Rounded half-up once from the raw values, to the places that the doc and the summary report show."
OUT = {
    "_about": "WP71: what Nvidia's share price pays for, against our money path and the rent model's merchant-GPU rent. "
              "Every number here is E (computed); inputs carry their own labels in nvda_street.json.",
    "as_of": S["as_of"], "valuation_date": S["valuation_date"],
    "valuation": {"cost_of_equity": RATES, "growth": GROWTHS, "tax_rate": TAX, "cash_conversion": CONVS, "hurdle": HURDLE,
                  "price_band": BAND, "basis": V["basis"]},
    "company": {"price": PRICE, "price_date": CO["price"]["date"], "shares_m": SHARES, "market_value_b": r(M, 1),
                "net_cash_b": r(NET_CASH, 2), "stub_cash_b": r(RAW["stub_cash_b"], 2), "q4_margin": r(Q4_MARGIN, 4)},
    "rent_model": {"run_rate_b": RUN_RATE, "margin_now": M_NOW, "normal": NORMALS, "rent_now_b": RENT_NOW,
                   "rent_path_p50_b": RENT, "volume_index_p50": VOL, "reported_multiplier_p50": MULT,
                   "excess_now": r(EXCESS_NOW, 4), "state_used": NV_OUT["state_used"]},
    "funded_revenue_b": FUNDED, "outlook_2027_b": OUTLOOK_2027,
    "paths": {pid: pr_path(pid) for pid in PATHS},
    "worlds_irr": {wid: {"p_world": v_["p_world"], "irr_k0": r(v_["irr_k0"], 4), "irr_k1": r(v_["irr_k1"], 4)}
                   for wid, v_ in WORLD_IRR.items()},
    "worlds_weighted_irr": {k_: r(v_, 4) for k_, v_ in W_MEAN.items()},
    "levels_at_hurdle": {"_about": "WP78: the value per share at the hurdle (10%) on each path, with k = 0 and k = 1, and its "
                                   "probability-weighted mean over the worlds: the price at or below which a buyer earns at "
                                   "least 10% a year on that path. It does not depend on the price. E.",
                         "per_share": {pid: {k_: r(v_, 4) for k_, v_ in LEVELS[pid].items()} for pid in PATHS},
                         "worlds_weighted": {k_: r(v_, 4) for k_, v_ in LEVEL_W.items()}, "worst_world_k0": LEVEL_WORST},
    "levels_by_hurdle": {"_about": "WP79: the value per share on our money path (P50) at hurdles of 8-12% a year, with k = 0 "
                                   "and k = 1: the price at or below which a buyer earns at least that hurdle a year on "
                                   "it. It does not depend on the price. E.",
                         "path": HB_PATH,
                         "per_share": {h_: {k_: r(v_, 4) for k_, v_ in d_.items()} for h_, d_ in HB_LEVELS.items()}},
    "parts_of_price_b": {k_: r(v_, 1) for k_, v_ in PARTS.items()},
    "eps_2027": {pid: r(v_, 3) for pid, v_ in EPS.items()}, "street": S["street"],
    "eps_gap_money_vs_street_cy": [r(x, 4) for x in EPS_GAP], "pe": {k_: (r(v_, 2) if not isinstance(v_, list) else [r(x, 2) for x in v_]) for k_, v_ in PE.items()},
    "grid_money": {k_: (r(v_, 4) if isinstance(v_, float) else (v_ if not isinstance(v_, list) else [r(x, 4) for x in v_]))
                   for k_, v_ in GRID.items()},
    "shares_sensitivity": {s_: {k_: r(v_, 4) for k_, v_ in row.items()} for s_, row in SHARES_SENS.items()},
    "normal_sensitivity": {n_: {k_: r(v_, 4) for k_, v_ in row.items()} for n_, row in NORMAL_SENS.items()},
    "reading_rule_q1_fy28": {"q4_dc_b": r(Q4_DC, 2), "weekly_rate_b": r(W0, 3), "targets": {
        n_: {k_: r(v_, 4) for k_, v_ in row.items()} for n_, row in RULE.items()},
        "q4_band": {b_: {n_: r(v_, 2) for n_, v_ in row.items()} for b_, row in RULE_BAND.items()}, "basis": RR["basis"]},
    "china": S["china"], "signals": S["signals"], "display": DISPLAY, "checks": checks, "checks_failed": failed,
}
os.makedirs(os.path.join(ROOT, "supply/power_street/out"), exist_ok=True)
with open(os.path.join(ROOT, "supply/power_street/out/nvda_check.json"), "w", encoding="utf-8") as f:
    json.dump(OUT, f, indent=1, ensure_ascii=False)


# ------------------------------------------------------------------ markdown summary
def ip(x, n=1):
    return "n/a" if x is None else pct(x, n)


def b(x, n=0):
    return "$" + "{:,}".format(Decimal(hu(x, n))) + "B"


P_ = RAW["paths"]
ORDER = ["money_p10", "money", "money_p90", "w_caps_slow", "w_caps_arrives", "w_ample_slow", "w_ample_arrives", "outlook"]
L = ["# Nvidia: what the share price pays for, against our money path (as of %s)" % S["as_of"], "",
     "Inputs: supply/power_street/inputs/nvda_street.json (labels F2, E, S there); every number computed here is E. "
     "Source: supply/power_street/nvda_check.py. Numbers here are rounded half-up once, from the raw values.", "",
     "Price $%s (close of %s), %s million shares (E): market value %s; net cash %s; the cash from 26 October to 31 "
     "December 2026 less the December dividend %s (E). k = the share of the 2030 excess margin (the rent) that lasts after "
     "2030; k = 0: the margin returns to normal (%s); k = 1: the 2030 margin (%s) is kept for good. Central: cost of "
     "equity %s, growth %s, tax %s, cash conversion %s." % (
         hu(PRICE, 2), CO["price"]["date"], "{:,}".format(int(SHARES)), b(M), b(NET_CASH, 1), b(RAW["stub_cash_b"], 1),
         pct(NORMAL, 0), pct(P_["money"]["margin"]["2030"], 0), pct(R_MID, 0), pct(G_MID, 0), pct(TAX, 0), hu(C_MID, 2)), "",
     "## Result (E)", "",
     "- What the price pays for at a %s cost of equity, on our money path: k = %s (%s); a steady operating margin after "
     "2030 of %s, against the normal %s and %s in 2030 on our path." % (
         pct(HURDLE, 0), hu(P_["money"]["k_at_hurdle"], 2), k_reading(P_["money"]["k_at_hurdle"]),
         pct(P_["money"]["steady_margin"], 0), pct(NORMAL, 0), pct(P_["money"]["margin"]["2030"], 0)),
     "- The return at today's price on our money path: %s if the margin returns to normal after 2030; %s if the 2030 "
     "rent is kept for good. Weighted over the four worlds: %s and %s. (The rent model's own path is now the money "
     "path: %s in 2027 against %s, WP72.)" % (ip(P_["money"]["irr_k0"]), ip(P_["money"]["irr_k1"]),
                     ip(W_MEAN["irr_k0"]), ip(W_MEAN["irr_k1"]), b(RUN_RATE * VOL["2027"]), b(FUNDED["2027"][1])),
     "- Entry levels at %s (WP78; the value per share at the hurdle, which does not depend on the price): %s with no "
     "rent after 2030 on our money path (%s weighted over the four worlds; %s in the worst world) and %s with the "
     "2030 rent kept for good. A buyer at or below a level earns at least %s a year on it." % (
         pct(HURDLE, 0), usd(LEVELS["money"]["k0"]), usd(LEVEL_W["k0"]), usd(LEVELS["w_" + LEVEL_WORST]["k0"]),
         usd(LEVELS["money"]["k1"]), pct(HURDLE, 0)),
     "- Entry levels by hurdle (WP79; our money path, k = 0 / k = 1): %s." % "; ".join(
         "%s %s / %s" % (pct(float(h_), 0), usd(d_["k0"]), usd(d_["k1"])) for h_, d_ in HB_LEVELS.items()),
     "- Parts of the %s price on our money path at %s: the normal business (normal margin in every year) %s (%s); the "
     "rent of 2027-2030 %s (%s); the rent after 2030 that the price pays for %s (%s)." % (
         b(M), pct(HURDLE, 0), b(PARTS["normal_business_b"]), pct(PARTS["normal_business_b"] / M, 0),
         b(PARTS["rent_2027_2030_b"]), pct(PARTS["rent_2027_2030_b"] / M, 0), b(PARTS["rent_after_2030_priced_b"]),
         pct(PARTS["rent_after_2030_priced_b"] / M, 0)),
     "- P/E at $%s: %sx our 2027 EPS on the money path ($%s); %sx on Nvidia's outlook ($%s); %s-%sx the Street's "
     "FY2028 EPS ($%s-%s, before the fall). Our 2027 EPS is %s to %s below the Street's put on a calendar basis "
     "($%s-%s)." % (
         hu(PRICE, 2), hu(PE["money_2027"], 1), hu(EPS["money"], 2), hu(PE["outlook_2027"], 1), hu(EPS["outlook"], 2),
         hu(PE["street_fy2028"][0], 1), hu(PE["street_fy2028"][1], 1), hu(min(ST_VALUES), 2), hu(max(ST_VALUES), 2),
         pct(-EPS_GAP[1], 0), pct(-EPS_GAP[0], 0), hu(min(ST_CY), 2), hu(max(ST_CY), 2)),
     "- Reading rule for the Q1 FY2028 revenue guide (late February 2027): about %s tracks our money path; about %s "
     "tracks Nvidia's own 2027 outlook (%s and %s of calendar-2027 data-center revenue)." % (
         b(RULE["money"]["q1_fy28_revenue_b"]), b(RULE["outlook"]["q1_fy28_revenue_b"]), b(FUNDED["2027"][1]),
         b(OUTLOOK_2027)), "",
     "## Paths (data-center revenue $B and operating margin)", "",
     "| Path | 2027 | 2028 | 2029 | 2030 | Return k = 0 | Return k = 1 | k at %s |" % pct(HURDLE, 0), "|---|---|---|---|---|---|---|---|"]
for pid in ORDER:
    rp = P_[pid]
    L.append("| %s | %s | %s | %s | %s | %s | %s | %s |" % (
        rp["label"], *["%s (%s)" % (hu(rp["revenue"][y], 0), pct(rp["margin"][y], 0)) for y in YS],
        ip(rp["irr_k0"]), ip(rp["irr_k1"]), hu(rp["k_at_hurdle"], 2)))
L += ["", "Rent model (P50): rent now %s; path %s; excess margin now %s, then %s." % (
    b(RENT_NOW, 1), ", ".join("%s %s" % (y, b(RENT[y], 1)) for y in YS), pct(EXCESS_NOW, 1),
    ", ".join("%s %s" % (y, pct(EXCESS_BASE[y], 1)) for y in YS)),
      "", "Worlds (probability; return at k = 0 / k = 1): %s." % "; ".join(
          "%s (%s): %s / %s" % (WORLDS[wid]["name"], pct(v_["p_world"], 1), ip(v_["irr_k0"]), ip(v_["irr_k1"]))
          for wid, v_ in WORLD_IRR.items()), "",
      "## Grid (money path)", "",
      "%d points (cost of equity %s; growth %s; normal margin %s; cash conversion %s; price +/-%s): k from %s to %s "
      "(median %s); share of points with k >= 0: %s; with k >= 1: %s. Returns (%d points, no cost of equity): k = 0 %s "
      "to %s; k = 1 %s to %s." % (
          GRID["points"], " / ".join(pct(x, 0) for x in RATES), " / ".join(pct(x, 0) for x in GROWTHS),
          " / ".join(pct(x, 0) for x in NORMALS), " / ".join(hu(x, 2) for x in CONVS), pct(BAND, 0),
          hu(GRID["k_min"], 2), hu(GRID["k_max"], 2), hu(GRID["k_median"], 2), pct(GRID["share_k_at_or_above_0"], 0),
          pct(GRID["share_k_at_or_above_1"], 0), GRID["irr_points"], ip(GRID["irr_k0"][0]), ip(GRID["irr_k0"][1]),
          ip(GRID["irr_k1"][0]), ip(GRID["irr_k1"][1])), "",
      "Normal margin: %s." % "; ".join("%s: k %s, steady margin %s, return %s (k = 0) to %s (k = 1)" % (
          pct(row["normal"], 0), hu(row["k"], 2), pct(row["steady_margin"], 0), ip(row["irr_k0"]), ip(row["irr_k1"]))
          for row in NORMAL_SENS.values()),
      "", "Share count: %s." % "; ".join("%s million: k %s, return at k = 0 %s" % (
          "{:,}".format(int(s_)), hu(row["k"], 2), ip(row["irr_k0"])) for s_, row in SHARES_SENS.items()), "",
      "## Reading rule for the Q1 FY2028 guide", "",
      "Q4 FY2027 data-center revenue on the guide: %s over 14 weeks (%s a week; per week the guide is %s above Q3). "
      "%s" % (b(Q4_DC, 1), b(W0, 2), pct((Q4["revenue_b"] / Q4["weeks"]) / (CO["q3_fy27"]["revenue_b"] / 13.0) - 1, 1),
              RR["basis"]), "",
      "| Calendar-2027 data-center revenue | Weekly growth a quarter | Q1 FY2028 revenue guide (13 weeks) |", "|---|---|---|"]
for n_, row in RULE.items():
    L.append("| %s (%s) | %s | %s |" % (b(row["cy2027_dc_b"]), n_, pct(row["q_weekly_growth"] - 1, 1), b(row["q1_fy28_revenue_b"])))
L += ["", "If Q4 FY2027 revenue comes in at the edges of the guide's band: %s." % "; ".join(
    "at %s (%s end): money path %s, outlook %s" % (b(row["q4_revenue_b"], 1), b_, b(row["money"]), b(row["outlook"]))
    for b_, row in RULE_BAND.items()), "",
      "## China", "", "%s [F2] %s" % (S["china"]["what"], S["china"]["reading"]), "",
      "## Signals", "", "| Signal | Label | Reading |", "|---|---|---|"]
for sg in S["signals"]:
    L.append("| %s | %s | %s |" % (sg["what"], sg["label"], sg["reading"]))
L += ["", "## Limits", "",
      "- The check values the whole company on data-center revenue (our paths) plus Edge Computing at the normal margin; "
      "it has no line for new businesses that our model does not count.",
      "- The rent model's margin path is P50 only; the spread comes from the funded revenue (P10-P90) and the four worlds.",
      "- Cash conversion carries stock pay, capital spending and working capital; the supply commitments ($390B) would "
      "cut it further if demand falls below our path.",
      "- The price is the close of %s (F2); the Street's FY2028 EPS figures are from before the fall."
      % (lambda d_: "%d %s %d" % (d_.day, d_.strftime("%B"), d_.year))(date.fromisoformat(CO["price"]["date"])),
      "- China is outside the basis of the money path and the rent model.", "",
      "Checks failed: %d" % len(failed)]
with open(os.path.join(ROOT, "supply/power_street/out/nvda_check.md"), "w", encoding="utf-8") as f:
    f.write("\n".join(L) + "\n")

print("mv", r(M, 1), "| net cash", r(NET_CASH, 2), "| stub", r(RAW["stub_cash_b"], 2), "| q4 margin", r(Q4_MARGIN, 4))
for pid in ORDER:
    rp = P_[pid]
    print(pid, "| rev", {y: r(v, 1) for y, v in rp["revenue"].items()}, "| margin", {y: r(v, 3) for y, v in rp["margin"].items()})
    print("   irr k0", None if rp["irr_k0"] is None else r(rp["irr_k0"], 4), "k1", None if rp["irr_k1"] is None else r(rp["irr_k1"], 4),
          "| k*", r(rp["k_at_hurdle"], 3), "| v0", r(rp["value_k0_b"], 1), "v1", r(rp["value_k1_b"], 1), "vnorm", r(rp["value_normal_b"], 1),
          "| steady", r(rp["steady_margin"], 4))
print("parts", {k_: r(v_, 1) for k_, v_ in PARTS.items()})
print("eps", {k_: r(v_, 2) for k_, v_ in EPS.items()}, "| pe", {k_: (r(v_, 2) if not isinstance(v_, list) else [r(x, 2) for x in v_]) for k_, v_ in PE.items()})
print("grid", {k_: (r(v_, 4) if isinstance(v_, float) else v_) for k_, v_ in GRID.items()})
print("normal", {n_: {k_: r(v_, 4) for k_, v_ in row.items()} for n_, row in NORMAL_SENS.items()})
print("shares", SHARES_SENS)
print("worlds", {wid: (r(v_["irr_k0"], 4), r(v_["irr_k1"], 4)) for wid, v_ in WORLD_IRR.items()}, "| mean", {k_: r(v_, 4) for k_, v_ in W_MEAN.items()})
print("rule", {n_: {k_: r(v_, 3) for k_, v_ in row.items()} for n_, row in RULE.items()}, "| band", RULE_BAND)
print("checks failed %d" % len(failed), failed)
