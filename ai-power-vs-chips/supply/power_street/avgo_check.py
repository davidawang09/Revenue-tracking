#!/usr/bin/env python3
"""
WP73 (2026-12-19): Broadcom. What the share price pays for, against our money path for its AI revenue and the rent
model's custom-chip rent (the custom_asic link).

Question: Broadcom's AI revenue doubles in FY2027 on its own outlook ($125B), and its September view has $230B in
FY2028. Our money model's vendor lens says the 2027 outlook fits what the buyers it serves fund for custom chips, and
the 2028 view does not: it would take about 80% of their custom-chip spend, above the plausible 45-70%. What does
today's price pay for: our money path, Broadcom's own view, or more? How much of the 2030 AI rent does it pay for
after 2030, and what return does a buyer at today's price earn on each path?

Method
  1. AI revenue paths by calendar year, 2027-2030:
       money     = XPU revenue + networking. XPU revenue = the custom-chip spend of the buyers Broadcom serves (the
                   vendor lens; P50) x the XPU share of that spend held at its 2027 P50; networking = XPU revenue x
                   the vendor lens's networking-to-XPU ratio. 2029-2030 served spend = 2028's x the growth of all
                   buyers' custom spend (the rent model's custom_spend driver);
       money_p10 / money_p90 = the served spend at P10 and P90 (the same share and margins);
       rent_link = the rent model's own link path: the Q4 FY2026 run rate x the custom_spend driver / the run-rate
                   factor (Broadcom holding its 2026 share of all buyers' custom spend);
       worlds    = the money path x (the world's custom_spend driver / the base driver), for the four worlds;
       outlook   = the vendor lens's calendar-year view of Broadcom's outlook for 2027 and 2028 (P50), then the
                   growth of all buyers' custom spend (a high bar for 2028, not a forecast).
  2. AI operating margin = the normal margin (P50 0.25) + the excess margin; excess margin = the rent model's P50
     rent / (the run rate x the volume index) for each year (base and each world). After 2030: normal + k x the 2030
     excess margin. Other semiconductors ($16.9B a year) earn the margin that, with the AI margin, gives the reported
     61% segment margin; software ($35.6B, +5% a year to 2030) earns 83%. Both grow at g after 2030.
  3. After 2030 AI revenue growth fades in a straight line from the path's 2030 growth to g over five years (E), then
     a perpetuity at g. Owner cash flow = operating income x (1 - tax) x cash conversion. Value = 2027-2030 cash flow +
     the fade years + the perpetuity - net debt + the cash from 2 November to 31 December 2026 less the December
     dividend (E). Mid-year discounting from the valuation date.
  4. Readings: (a) the return (IRR) at today's price on each path, for k = 0 and k = 1; (b) the k that the price pays
     for at a 10% cost of equity, the steady AI margin after 2030 that it means, and the parts of the price; (c) the
     P/E on our calendar-2027 EPS and on the Street's FY2027 EPS; (d) a grid over cost of equity, growth, normal
     margin, cash conversion and price; (e) reading rules: the Q2 FY2027 AI revenue guide (early March 2027) that each
     2027 path needs, and the FY2028 AI view that our 2028 path means against the $230B of September.

  5. WP143 (2026-12-27): the FY2026 10-K, from search text (F2). The check reads the full-year segment figures (the
     AI margin that they give at this check's other-semiconductor margin, and the band that they allow), the terms
     of the residual-value guarantees (their caps against the market value; the cost at the estimated peak for a
     range of rack values), and the long-term supply commitments against the FY2028 AI revenue of each path. None of
     this enters the value: the returns, k and the levels do not read it.

Labels: inputs carry their own labels in avgo_street.json (F2, E, S); every number computed here is E.
Reads: supply/power_street/inputs/avgo_street.json; supply/rent/inputs/rent_inputs.json;
supply/rent/out/rent_balance.json; supply/money/out/money_balance.json.
Writes: supply/power_street/out/avgo_check.json and supply/power_street/out/avgo_check.md.
Run from ai-power-vs-chips/:  python3 -I supply/power_street/avgo_check.py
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


S = J("supply/power_street/inputs/avgo_street.json")
RI = J("supply/rent/inputs/rent_inputs.json")
RB = J("supply/rent/out/rent_balance.json")
MB = J("supply/money/out/money_balance.json")

VAL = date.fromisoformat(S["valuation_date"])
V = S["valuation"]
RATES, GROWTHS, TAX, CONVS, BAND = V["cost_of_equity"], V["growth"], V["tax_rate"], V["cash_conversion"], V["price_band"]
R_MID, G_MID, C_MID = RATES[1], GROWTHS[1], CONVS[1]
HURDLE = R_MID
FADE = int(V["fade_years"])
CO = S["company"]
PRICE, SHARES = CO["price"]["central"], CO["shares_m"]["value"]
SHARE_RANGE = CO["shares_m"]["range"]
NET_DEBT = CO["debt_b"]["value"] - CO["cash_b"]["value"]
NET_INT = CO["debt_b"]["principal_b"] * V["coupon_on_debt"] - CO["cash_b"]["value"] * V["yield_on_cash"]
YEARS = (2027, 2028, 2029, 2030)
YS = [str(y) for y in YEARS]

CU_IN = next(x for x in RI["links"] if x["id"] == "custom_asic")
CU_OUT = next(x for x in RB["rent_links"] if x["id"] == "custom_asic")
PART = CU_IN["parts"][0]
RUN_RATE = PART["revenue"][1]
RRF = float(PART.get("run_rate_over_2026", 1.0))         # WP72: the run rate over calendar-2026 AI revenue
DRV = RB["checks"]["drivers_p50"]["custom_spend"]         # all buyers' custom spend against the 2026 average (P50)
M_NOW = PART["margin_now"][1]
M_NOW_RANGE = [PART["margin_now"][0], PART["margin_now"][2]]
NORMALS = PART["margin_normal"]
NORMAL = NORMALS[1]
VOL = {y: DRV[y] / RRF for y in YS}   # volume against the run rate, unrounded (the rent model rounds its index)
RENT = {y: CU_OUT["rent_path_b"][y][1] for y in YS}
RENT_NOW = CU_OUT["rent_now_b"][1]
MULT = {y: CU_OUT["reported_multiplier_p50"][y] for y in YS}
WORLDS = RB["worlds"]["worlds"]

# ------------------------------------------------------------------ the rest of the company
Q4 = CO["q4_fy26"]
NAI_Q = Q4["semis_revenue_b"] - Q4["ai_revenue_b"]


def m_nai_for(m_ai):
    """Other-semiconductor operating margin that, with this AI margin, gives the reported segment margin."""
    return (Q4["semis_operating_margin"] * Q4["semis_revenue_b"] - m_ai * Q4["ai_revenue_b"]) / NAI_Q


def m_ai_for(m_nai):
    return (Q4["semis_operating_margin"] * Q4["semis_revenue_b"] - m_nai * NAI_Q) / Q4["ai_revenue_b"]


M_NAI = m_nai_for(M_NOW)
M_SW = Q4["software_operating_margin"]
NAI0 = CO["non_ai_semis"]["annual_b"]
SW0, SWG = CO["software"]["annual_b"], CO["software"]["growth_to_2030"]
NAI = {y: NAI0 for y in YS}
SW = {y: SW0 * (1 + SWG) ** (int(y) - 2027) for y in YS}
AI_BAND = [m_ai_for(0.80), m_ai_for(0.50)]   # the AI margin the segment allows for other semis at 80% and 50%

# ------------------------------------------------------------------ the money model's Broadcom view
VL = MB["vendor_lens"]["years"]
B27, B28 = VL["2027"]["broadcom"], VL["2028"]["broadcom"]
S27 = B27["xpu_share_of_served_custom_spend_p10_p50_p90"][1]
SHARE_BAND = B27["plausible_band"]
NETR = {"2027": B27["ai_revenue_cy_b_p10_p50_p90"][1] / B27["xpu_revenue_cy_b_p10_p50_p90"][1] - 1,
        "2028": B28["ai_revenue_cy_b_p10_p50_p90"][1] / B28["xpu_revenue_cy_b_p10_p50_p90"][1] - 1}
NETR["2029"] = NETR["2030"] = NETR["2028"]
SERVED = []
for i in range(3):
    s_ = {"2027": B27["custom_spend_of_buyers_served_b_p10_p50_p90"][i],
          "2028": B28["custom_spend_of_buyers_served_b_p10_p50_p90"][i]}
    for y in ("2029", "2030"):
        s_[y] = s_["2028"] * DRV[y] / DRV["2028"]
    SERVED.append(s_)
MONEY = [{y: SERVED[i][y] * S27 * (1 + NETR[y]) for y in YS} for i in range(3)]
VL_AI = {"2027": B27["ai_revenue_cy_b_p10_p50_p90"], "2028": B28["ai_revenue_cy_b_p10_p50_p90"]}
OUTLOOK = {"2027": VL_AI["2027"][1], "2028": VL_AI["2028"][1]}
for y in ("2029", "2030"):
    OUTLOOK[y] = OUTLOOK["2028"] * DRV[y] / DRV["2028"]
OUT_SHARE_2028 = B28["xpu_share_of_served_custom_spend_p10_p50_p90"][1]
P_ABOVE_2028 = B28["p_share_above_band"]
P_ABOVE_2027 = B27["p_share_above_band"]


def years_to(d):
    return (d - VAL).days / 365.25


T = {y: years_to(date(int(y), 7, 1)) for y in YS}

# the cash from 2 November to 31 December 2026 (60 of the 91 days of Q1 FY2027), less the December dividend (E)
QG = CO["q1_fy27_guide"]
Q1_START, Q1_END = date.fromisoformat(QG["start"]), date.fromisoformat(QG["end"])
Q1_DAYS = (Q1_END - Q1_START).days + 1
STUB_DAYS = (date(2026, 12, 31) - Q1_START).days + 1
CR = CO["capital_return"]
DIV_DEC = CR["dividend_q"] * CR["basic_shares_m"] / 1000.0


def stub_cash(conv):
    return QG["revenue_b"] * QG["operating_margin"] * (1 - TAX) * conv * STUB_DAYS / Q1_DAYS - DIV_DEC


# ------------------------------------------------------------------ paths
def excess_from(rent, idx):
    return {y: rent[y] / (RUN_RATE * idx[y]) for y in YS}


EXCESS_BASE = excess_from(RENT, VOL)
EXCESS_NOW = M_NOW - NORMAL


def path(revenue, excess, label):
    return {"revenue": dict(revenue), "excess": dict(excess), "label": label}


PATHS = {
    "money": path(MONEY[1], EXCESS_BASE, "our money path (served custom spend, P50)"),
    "money_p10": path(MONEY[0], EXCESS_BASE, "our money path, served custom spend at P10"),
    "money_p90": path(MONEY[2], EXCESS_BASE, "our money path, served custom spend at P90"),
    "rent_link": path({y: RUN_RATE * VOL[y] for y in YS}, EXCESS_BASE,
                      "the rent model's link path (Broadcom keeps its 2026 share of all custom spend)"),
}
for wid, w in WORLDS.items():
    widx = {y: w["drivers_p50"]["custom_spend"][y] for y in YS}
    wrent = {y: w["by_link_p50_b"]["custom_asic"][y] for y in YS}
    PATHS["w_" + wid] = path({y: MONEY[1][y] * widx[y] / DRV[y] for y in YS},
                             excess_from(wrent, {y: widx[y] / RRF for y in YS}),
                             "world: " + w["name"])
PATHS["outlook"] = path(OUTLOOK, EXCESS_BASE, "Broadcom's outlook for 2027-2028, then all buyers' custom spend")


def g30_of(p):
    return p["revenue"]["2030"] / p["revenue"]["2029"] - 1


def op_income(p, y, normal):
    return p["revenue"][y] * (normal + p["excess"][y]) + NAI[y] * M_NAI + SW[y] * M_SW


def value(pid, k, rate, g, normal=NORMAL, conv=C_MID, upto_norm=False, fade=FADE):
    """Value of the shares ($B). upto_norm: the normal AI margin in every year (no AI rent at all)."""
    p = PATHS[pid]
    f = (1 - TAX) * conv
    v = 0.0
    for y in YS:
        ex = 0.0 if upto_norm else p["excess"][y]
        oi = p["revenue"][y] * (normal + ex) + NAI[y] * M_NAI + SW[y] * M_SW
        v += oi * f / (1 + rate) ** T[y]
    ex30 = 0.0 if upto_norm else p["excess"]["2030"]
    m_after = normal + k * ex30
    g30 = g30_of(p)
    ai, nai, sw = p["revenue"]["2030"], NAI["2030"], SW["2030"]
    for i in range(1, fade + 1):
        ai *= 1 + g30 + (g - g30) * i / fade
        nai *= 1 + g
        sw *= 1 + g
        v += (ai * m_after + nai * M_NAI + sw * M_SW) * f / (1 + rate) ** (T["2030"] + i)
    oi_next = (ai * m_after + nai * M_NAI + sw * M_SW) * (1 + g)
    v += oi_next * f / (rate - g) / (1 + rate) ** (T["2030"] + fade)
    return v - NET_DEBT + stub_cash(conv)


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
        return "about none of the 2030 AI rent after 2030"
    if k < 0.75:
        return "part of the 2030 AI rent after 2030"
    if k <= 1.25:
        return "about the 2030 AI rent kept for good"
    return "more than the 2030 AI rent kept for good"


# ------------------------------------------------------------------ readings
M = mv()
RAW = {"market_value_b": M, "net_debt_b": NET_DEBT, "stub_cash_b": stub_cash(C_MID), "paths": {}}
for pid, p in PATHS.items():
    k_star, v0, v1 = solve_k(pid)
    vn = value(pid, 0.0, HURDLE, G_MID, upto_norm=True)
    k_nf = solve_k(pid, fade=0)[0]
    RAW["paths"][pid] = {
        "label": p["label"], "revenue": p["revenue"], "excess": p["excess"],
        "margin": {y: NORMAL + p["excess"][y] for y in YS},
        "rent_b": {y: p["revenue"][y] * p["excess"][y] for y in YS},
        "op_income_b": {y: op_income(p, y, NORMAL) for y in YS},
        "growth_2030": g30_of(p),
        "irr_k0": irr(pid, 0.0), "irr_k1": irr(pid, 1.0),
        "k_at_hurdle": k_star, "value_k0_b": v0, "value_k1_b": v1, "value_normal_b": vn,
        "steady_ai_margin": NORMAL + k_star * p["excess"]["2030"],
        "no_fade": {"k_at_hurdle": k_nf, "irr_k0": irr(pid, 0.0, fade=0), "irr_k1": irr(pid, 1.0, fade=0)},
    }
B = RAW["paths"]["money"]
PARTS = {"normal_business_b": B["value_normal_b"], "rent_2027_2030_b": B["value_k0_b"] - B["value_normal_b"],
         "rent_after_2030_priced_b": M - B["value_k0_b"]}


def eps(pid, y="2027"):
    return (RAW["paths"][pid]["op_income_b"][y] - NET_INT) * (1 - TAX) / SHARES * 1000.0


EPS = {pid: eps(pid) for pid in ("money", "money_p10", "money_p90", "outlook", "rent_link")}
EPS_2028 = {pid: eps(pid, "2028") for pid in ("money", "outlook")}
ST = S["street"]
ST_VALUES = [s_["value"] for s_ in ST["fy2027_eps"]]
CYF = ST["cy_factor_2027"]
ST_CY = [v_ * CYF for v_ in ST_VALUES]
EPS_GAP = [EPS["money"] / max(ST_CY) - 1, EPS["money"] / min(ST_CY) - 1]
PE = {"money_2027": PRICE / EPS["money"], "street_fy2027": [PRICE / max(ST_VALUES), PRICE / min(ST_VALUES)],
      "broadcom_fy2028_view": PRICE / ST["fy2028_eps"]["value"], "money_2028": PRICE / EPS_2028["money"],
      "outlook_2028": PRICE / EPS_2028["outlook"]}
MARGIN_2027_CO = B["op_income_b"]["2027"] / (B["revenue"]["2027"] + NAI["2027"] + SW["2027"])
REV_2027_CO = B["revenue"]["2027"] + NAI["2027"] + SW["2027"]

# grid on the money path: cost of equity x growth x normal margin x cash conversion x price
kpts, i0pts, i1pts = [], [], []
for rate, g, nm, cv, band in itertools.product(RATES, GROWTHS, NORMALS, CONVS, (-BAND, 0.0, BAND)):
    kpts.append(solve_k("money", rate, g, PRICE * (1 + band), normal=nm, conv=cv)[0])
for g, nm, cv, band in itertools.product(GROWTHS, NORMALS, CONVS, (-BAND, 0.0, BAND)):
    i0pts.append(irr("money", 0.0, g, PRICE * (1 + band), normal=nm, conv=cv))
    i1pts.append(irr("money", 1.0, g, PRICE * (1 + band), normal=nm, conv=cv))
i0v, i1v = [x for x in i0pts if x is not None], [x for x in i1pts if x is not None]
qs = statistics.quantiles(kpts, n=10)
GRID = {"points": len(kpts), "k_min": min(kpts), "k_p10": qs[0], "k_median": statistics.median(kpts), "k_p90": qs[-1],
        "k_max": max(kpts), "share_k_at_or_above_0": sum(1 for x in kpts if x >= 0) / len(kpts),
        "share_k_at_or_above_1": sum(1 for x in kpts if x >= 1) / len(kpts),
        "irr_points": len(i0pts), "irr_none": len(i0pts) - len(i0v) + len(i1pts) - len(i1v),
        "irr_k0": [min(i0v), max(i0v)], "irr_k1": [min(i1v), max(i1v)]}
SHARES_SENS = {str(int(s_)): {"k": solve_k("money", shares=s_)[0], "irr_k0": irr("money", 0.0, shares=s_)}
               for s_ in SHARE_RANGE}
NORMAL_SENS = {}
for nm in NORMALS:
    kn = solve_k("money", normal=nm)[0]
    NORMAL_SENS[str(nm)] = {"normal": nm, "k": kn, "steady_ai_margin": nm + kn * PATHS["money"]["excess"]["2030"],
                            "irr_k0": irr("money", 0.0, normal=nm), "irr_k1": irr("money", 1.0, normal=nm)}

# ------------------------------------------------------------------ reading rules
RR = S["reading_rule"]
JAN, NOVDEC = RR["jan_2027_share_of_q1"], RR["novdec_2027_share_of_q1_fy28"]
Q1AI = QG["ai_revenue_b"]


def cy2027(q, q1=Q1AI):
    return q1 * (JAN + q + q ** 2 + q ** 3 + NOVDEC * q ** 4)


def solve_q(target, q1=Q1AI):
    lo, hi = 0.5, 2.0
    for _ in range(200):
        mid = (lo + hi) / 2
        if cy2027(mid, q1) < target:
            lo = mid
        else:
            hi = mid
    return (lo + hi) / 2


RULE = {}
for name, tgt in (("money_p10", MONEY[0]["2027"]), ("money", MONEY[1]["2027"]), ("money_p90", MONEY[2]["2027"]),
                  ("outlook", OUTLOOK["2027"])):
    q = solve_q(tgt)
    RULE[name] = {"cy2027_ai_b": tgt, "q_growth": q, "q2_fy27_ai_b": Q1AI * q,
                  "fy2027_ai_b": Q1AI * (1 + q + q ** 2 + q ** 3)}
CYF28 = RR["cy_factor_2028"]
FY28 = {"money_p10": MONEY[0]["2028"] / CYF28, "money": MONEY[1]["2028"] / CYF28, "money_p90": MONEY[2]["2028"] / CYF28,
        "broadcom_view": CO["fy28_ai_view_b"]["value"]}

# ------------------------------------------------------------------ checks
checks = []


def check(name, ok, detail):
    checks.append({"check": name, "ok": bool(ok), "detail": detail})


check("the rent model's run rate is 4 x the Q4 FY2026 AI revenue", abs(RUN_RATE - 4 * Q4["ai_revenue_b"]) < 0.05,
      [RUN_RATE, Q4["ai_revenue_b"]])
check("WP73: the rent model's AI margin now (P10-P90) lies inside what the reported 61% segment margin allows "
      "for other semiconductors at 50-80%", AI_BAND[0] - 1e-9 <= M_NOW_RANGE[0] and M_NOW_RANGE[1] <= AI_BAND[1] + 1e-9,
      {"margin_now": PART["margin_now"], "allowed": [r(AI_BAND[0], 4), r(AI_BAND[1], 4)]})
check("the other-semiconductor margin implied at the P50 AI margin lies in 50-80%", 0.50 <= M_NAI <= 0.80, r(M_NAI, 4))
check("the money path's 2027 AI revenue is within 1% of the vendor lens's calendar-2027 P50",
      abs(MONEY[1]["2027"] / VL_AI["2027"][1] - 1) < 0.01, [r(MONEY[1]["2027"], 2), VL_AI["2027"][1]])
check("the money path holds the XPU share of served spend inside the plausible band",
      SHARE_BAND[0] <= S27 <= SHARE_BAND[1], [S27, SHARE_BAND])
check("the outlook's 2028 XPU share of served spend is above the band (vendor lens)", OUT_SHARE_2028 > SHARE_BAND[1],
      [OUT_SHARE_2028, SHARE_BAND, P_ABOVE_2028])
check("the money path's AI revenue grows every year", all(MONEY[1][a] < MONEY[1][b] for a, b in zip(YS, YS[1:])),
      {y: r(v, 1) for y, v in MONEY[1].items()})
check("the excess margin from the rent path is within 0.01 of (margin now - normal) x the multiplier",
      all(abs(EXCESS_BASE[y] - EXCESS_NOW * MULT[y]) < 0.01 for y in YS),
      {y: [r(EXCESS_BASE[y], 4), r(EXCESS_NOW * MULT[y], 4)] for y in YS})
check("the rent model's reported volume index is the driver / the run-rate factor",
      all(abs(CU_OUT["volume_index_p50"][y] - DRV[y] / RRF) < 0.011 for y in YS),
      {y: [CU_OUT["volume_index_p50"][y], r(DRV[y] / RRF, 3)] for y in YS})
check("our calendar-2027 operating margin on the money path is within 2 points of the Q1 FY2027 guide",
      abs(MARGIN_2027_CO - QG["operating_margin"]) < 0.02, [r(MARGIN_2027_CO, 4), QG["operating_margin"]])
check("value is linear in k", all(abs(value(pid, 0.5, HURDLE, G_MID) - (RAW["paths"][pid]["value_k0_b"] + RAW["paths"][pid]["value_k1_b"]) / 2) < 1e-6
                                 for pid in PATHS), "")
check("the value at the solved k equals the market value",
      all(abs(value(pid, RAW["paths"][pid]["k_at_hurdle"], HURDLE, G_MID) - M) < 1e-6 for pid in PATHS), "")
check("the return at the solved k equals the cost of equity used to solve it",
      abs(irr("money", RAW["paths"]["money"]["k_at_hurdle"]) - HURDLE) < 1e-6, "")
check("the return is higher at k = 1 than at k = 0 on every path",
      all(RAW["paths"][pid]["irr_k1"] is not None and RAW["paths"][pid]["irr_k0"] is not None
          and RAW["paths"][pid]["irr_k1"] > RAW["paths"][pid]["irr_k0"] for pid in PATHS), "")
check("the parts of the price add up to the market value", abs(sum(PARTS.values()) - M) < 1e-6, r(sum(PARTS.values()), 3))
check("growth below the cost of equity on the whole grid", max(GROWTHS) < min(RATES), [max(GROWTHS), min(RATES)])
def value_single(pid, k, rate, g, conv=C_MID):
    """The Nvidia check's form: 2027-2030, then one perpetuity at g from 2031 (no fade)."""
    p = PATHS[pid]
    f = (1 - TAX) * conv
    v = sum(op_income(p, y, NORMAL) * f / (1 + rate) ** T[y] for y in YS)
    oi31 = (p["revenue"]["2030"] * (NORMAL + k * p["excess"]["2030"]) + NAI["2030"] * M_NAI + SW["2030"] * M_SW) * (1 + g)
    return v + oi31 * f / (rate - g) / (1 + rate) ** T["2030"] - NET_DEBT + stub_cash(conv)


check("with no fade the value equals one perpetuity from 2031 (the Nvidia check's form), and the fade adds value",
      all(abs(value(pid, k_, HURDLE, G_MID, fade=0) - value_single(pid, k_, HURDLE, G_MID)) < 1e-6
          for pid in PATHS for k_ in (0.0, 1.0))
      and all(value(pid, 0.0, HURDLE, G_MID, fade=0) < value(pid, 0.0, HURDLE, G_MID) for pid in PATHS), "")
check("the reading rule's growth solves calendar 2027 for each target",
      all(abs(cy2027(RULE[n_]["q_growth"]) - RULE[n_]["cy2027_ai_b"]) < 1e-6 for n_ in RULE), "")
check("the Q2 FY2027 AI guide rises from the money P10 to the money P90",
      RULE["money_p10"]["q2_fy27_ai_b"] < RULE["money"]["q2_fy27_ai_b"] < RULE["money_p90"]["q2_fy27_ai_b"], "")
check("Q1 FY2027 has 91 days and 60 of them fall in 2026", Q1_DAYS == 91 and STUB_DAYS == 60, [Q1_DAYS, STUB_DAYS])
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


# ------------------------------------------------------------------ WP143: the FY2026 10-K (search text, F2)
# Nothing below enters the value. The full-year segment figures test the AI margin (work-plan row 91 (c): it should
# stay inside the band that the Q4 figures allow); the guarantee terms and the supply commitments size two costs that
# Broadcom carries in the worlds where money caps chips.
TK, FY26, FIN = CO["fy26_10k"], CO["fy26"], S["financing"]
OCT, JUN = FIN["rvg"]["october_2026"], FIN["rvg"]["june_2026"]
FY_NAI = TK["semis_revenue_b"] - FY26["ai_revenue_b"]               # other semiconductors in FY2026
FY_SEMIS_M = TK["semis_operating_income_b"] / TK["semis_revenue_b"]
FY25_SEMIS_M = TK["fy25"]["semis_operating_income_b"] / TK["fy25"]["semis_revenue_b"]
FY_SW_OI = TK["non_gaap_operating_income_b"] - TK["semis_operating_income_b"]       # by difference (E)
FY_SW_M = FY_SW_OI / TK["software_revenue_b"]
FY25_SW_M = (TK["fy25"]["non_gaap_operating_income_b"] - TK["fy25"]["semis_operating_income_b"]) / TK["fy25"]["software_revenue_b"]
AI_SHARE = {"q4": Q4["ai_revenue_b"] / Q4["semis_revenue_b"], "fy26": FY26["ai_revenue_b"] / TK["semis_revenue_b"]}


def fy_m_ai_for(m_nai):
    """AI operating margin that, with this other-semiconductor margin, gives the FY2026 segment operating income."""
    return (TK["semis_operating_income_b"] - m_nai * FY_NAI) / FY26["ai_revenue_b"]


FY_AI_AT_MNAI = fy_m_ai_for(M_NAI)
FY_AI_BAND = [fy_m_ai_for(0.80), fy_m_ai_for(0.50)]

RVG_CAPS = OCT["cap_b"] + JUN["cap_b"]
CREDIT_CEILING = RVG_CAPS + FIN["rvg"]["secured_loan_commitments_b"]
RVG_SHARE = {"october_cap": OCT["cap_b"] / M, "october_peak": OCT["peak_b"] / M, "two_caps": RVG_CAPS / M,
             "with_loans": CREDIT_CEILING / M}
OWED_AT_PEAK = OCT["peak_b"] / OCT["share_of_lease_owed"]            # lease amounts still owed when the liability peaks
RACK_VALUES = (0.0, 0.25, 0.5, OCT["share_of_lease_owed"])           # what the racks fetch, as a share of what is owed
RVG_COST = {"%g" % x: max(0.0, OCT["peak_b"] - x * OWED_AT_PEAK) for x in RACK_VALUES}

SC = TK["supply_commitments_b"]
SC_YEARS = SC["fy2027"] + SC["fy2028"] + SC["fy2029"]
SC_MOVE = {y_: SC[y_] - SC["at_2026_05_03"][y_] for y_ in ("fy2027", "fy2028")}
SEMIS_COST_SHARE = 1 - Q4["semis_gross_margin"]                       # the segment's cost of sales over revenue, Q4 (F2)
SC_OVER_AI = {n_: SC["fy2028"] / v_ for n_, v_ in FY28.items()}
SC_OVER_COST = {n_: SC["fy2028"] / (SEMIS_COST_SHARE * (v_ + NAI0)) for n_, v_ in FY28.items()}
SC_COST_SHARE = {n_: SC["fy2028"] / (v_ + NAI0) for n_, v_ in FY28.items()}
# If the FY2028 line is sized for Broadcom's own FY2028 view, the part of it that a lower path does not need:
SC_AHEAD = {n_: SC["fy2028"] * (1 - (FY28[n_] + NAI0) / (FY28["broadcom_view"] + NAI0))
            for n_ in ("money_p10", "money", "money_p90")}
SC_TWO_YEARS = {"at_2026_05_03": SC["at_2026_05_03"]["fy2027"] + SC["at_2026_05_03"]["fy2028"],
                "at_2026_11_01": SC["fy2027"] + SC["fy2028"]}
FY27_AI = {"money": RULE["money"]["fy2027_ai_b"], "broadcom_outlook": CO["fy27_ai_outlook_b"]["value"]}
SC_FY27_OVER_AI = {"at_2026_05_03": {n_: SC["at_2026_05_03"]["fy2027"] / v_ for n_, v_ in FY27_AI.items()},
                   "at_2026_11_01": {n_: SC["fy2027"] / v_ for n_, v_ in FY27_AI.items()}}
# Sales that the whole of the commitments supports, at the Q4 cost share and at the share that fits Broadcom's view,
# against the contracted future sales (performance obligations), and the commitments against FY2026 free cash flow.
SC_SALES = {"q4_cost_share": SC["total"] / SEMIS_COST_SHARE, "fit_cost_share": SC["total"] / SC_COST_SHARE["broadcom_view"]}
SC_SALES_OVER_RPO = {k_: v_ / TK["performance_obligations_b"] for k_, v_ in SC_SALES.items()}
SC_OVER_FCF = {"total": SC["total"] / FY26["fcf_b"], "fy2028": SC["fy2028"] / FY26["fcf_b"]}

check("WP143: the FY2026 and FY2025 segment revenues add up to the company's revenue",
      abs(TK["semis_revenue_b"] + TK["software_revenue_b"] - FY26["revenue_b"]) < 0.002
      and abs(TK["fy25"]["semis_revenue_b"] + TK["fy25"]["software_revenue_b"] - TK["fy25"]["revenue_b"]) < 0.002,
      [r(TK["semis_revenue_b"] + TK["software_revenue_b"], 3), FY26["revenue_b"]])
check("WP143: the FY2026 segment margin is within 1 point of the Q4 margin that the check uses",
      abs(FY_SEMIS_M - Q4["semis_operating_margin"]) < 0.01, [r(FY_SEMIS_M, 4), Q4["semis_operating_margin"]])
check("WP143 (row 91 (c)): at this check's other-semiconductor margin the full-year figures give an AI margin inside "
      "the band that the Q4 figures allow", AI_BAND[0] <= FY_AI_AT_MNAI <= AI_BAND[1],
      {"ai_margin_fy26": r(FY_AI_AT_MNAI, 4), "q4_band": [r(AI_BAND[0], 4), r(AI_BAND[1], 4)]})
check("WP143: the rent model's AI margin now (P10-P90) lies inside what the FY2026 segment margin allows for other "
      "semiconductors at 50-80%", FY_AI_BAND[0] - 1e-9 <= M_NOW_RANGE[0] and M_NOW_RANGE[1] <= FY_AI_BAND[1] + 1e-9,
      {"margin_now": PART["margin_now"], "allowed_fy26": [r(FY_AI_BAND[0], 4), r(FY_AI_BAND[1], 4)]})
check("WP143: the software margin by difference rises from FY2025 to FY2026 and stays below the Q4 margin",
      FY25_SW_M < FY_SW_M < M_SW, [r(FY25_SW_M, 4), r(FY_SW_M, 4), M_SW])
check("WP143: the October guarantee's estimated peak is not above its cap, and the cap is not above the first-lien "
      "part that the press reported", OCT["peak_b"] <= OCT["cap_b"] <= FIN["first_lien_b"],
      [OCT["peak_b"], OCT["cap_b"], FIN["first_lien_b"]])
check("WP143: the two caps add to the combined ceiling that the press reported",
      abs(RVG_CAPS - FIN["rvg"]["combined_cap_b"]) < 0.05, [RVG_CAPS, FIN["rvg"]["combined_cap_b"]])
check("WP143: the supply-commitment year lines add to the total within $1B, and May's two lines to May's total",
      0 <= SC["total"] - SC_YEARS < 1.0
      and abs(SC["at_2026_05_03"]["fy2027"] + SC["at_2026_05_03"]["fy2028"] - SC["at_2026_05_03"]["total"]) < 0.05,
      [r(SC_YEARS, 3), SC["total"]])
check("WP143: our P10-P90 FY2028 paths lie below Broadcom's FY2028 view, so the supply ahead of need is positive on "
      "each and falls from P10 to P90", SC_AHEAD["money_p10"] > SC_AHEAD["money"] > SC_AHEAD["money_p90"] > 0,
      {k_: r(v_, 2) for k_, v_ in SC_AHEAD.items()})
check("WP143: the cost at the estimated peak falls to zero when the racks fetch the guaranteed share",
      abs(RVG_COST["%g" % OCT["share_of_lease_owed"]]) < 1e-9 and abs(RVG_COST["0"] - OCT["peak_b"]) < 1e-9,
      {k_: r(v_, 2) for k_, v_ in RVG_COST.items()})

AR_OUT = {
    "_about": "WP143: the FY2026 10-K, from search text (inputs F2 in avgo_street.json: company.fy26_10k and "
              "financing.rvg). Every ratio here is E. Nothing here enters the value, the returns, k or the levels.",
    "segment": {"semis_margin": {"fy25": r(FY25_SEMIS_M, 4), "fy26": r(FY_SEMIS_M, 4), "q4_fy26": Q4["semis_operating_margin"]},
                "software_operating_income_by_difference_b": r(FY_SW_OI, 3),
                "software_margin_by_difference": {"fy25": r(FY25_SW_M, 4), "fy26": r(FY_SW_M, 4), "q4_fy26": M_SW},
                "other_semis_b": r(FY_NAI, 3), "ai_share_of_semis": {k_: r(v_, 4) for k_, v_ in AI_SHARE.items()},
                "ai_margin_at_other_semis_margin": r(FY_AI_AT_MNAI, 4), "other_semis_margin_used": r(M_NAI, 4),
                "ai_margin_allowed_fy26": [r(FY_AI_BAND[0], 4), r(FY_AI_BAND[1], 4)],
                "ai_margin_allowed_q4": [r(AI_BAND[0], 4), r(AI_BAND[1], 4)]},
    "guarantees": {"caps_b": r(RVG_CAPS, 1), "credit_ceiling_b": r(CREDIT_CEILING, 1),
                   "share_of_market_value": {k_: r(v_, 4) for k_, v_ in RVG_SHARE.items()},
                   "owed_at_peak_b": r(OWED_AT_PEAK, 2),
                   "cost_at_peak_b_by_rack_value": {k_: r(v_, 2) for k_, v_ in RVG_COST.items()},
                   "cost_at_peak_over_market_value": {k_: r(v_ / M, 4) for k_, v_ in RVG_COST.items()},
                   "basis": "Cost at the estimated peak of the October guarantee = the peak less the rack value, where "
                            "the rack value is a share of the lease amounts still owed (the peak / 72.5%). It is owed "
                            "only if the lessee defaults."},
    "supply_commitments": {"years_sum_b": r(SC_YEARS, 3), "move_since_2026_05_03_b": {k_: r(v_, 1) for k_, v_ in SC_MOVE.items()},
                           "fy2028_ai_revenue_b": {n_: r(v_, 1) for n_, v_ in FY28.items()},
                           "fy2028_over_ai_revenue": {n_: r(v_, 4) for n_, v_ in SC_OVER_AI.items()},
                           "semis_cost_share_q4": r(SEMIS_COST_SHARE, 4),
                           "fy2028_over_segment_cost_of_sales": {n_: r(v_, 4) for n_, v_ in SC_OVER_COST.items()},
                           "cost_share_at_which_equal": {n_: r(v_, 4) for n_, v_ in SC_COST_SHARE.items()},
                           "ahead_of_need_if_sized_for_the_view_b": {n_: r(v_, 2) for n_, v_ in SC_AHEAD.items()},
                           "two_years_b": {k_: r(v_, 3) for k_, v_ in SC_TWO_YEARS.items()},
                           "fy2027_ai_revenue_b": {n_: r(v_, 1) for n_, v_ in FY27_AI.items()},
                           "fy2027_over_ai_revenue": {d_: {n_: r(v_, 4) for n_, v_ in x_.items()} for d_, x_ in SC_FY27_OVER_AI.items()},
                           "sales_supported_b": {k_: r(v_, 1) for k_, v_ in SC_SALES.items()},
                           "sales_supported_over_performance_obligations": {k_: r(v_, 3) for k_, v_ in SC_SALES_OVER_RPO.items()},
                           "over_fy2026_free_cash_flow": {k_: r(v_, 3) for k_, v_ in SC_OVER_FCF.items()},
                           "basis": "The FY2028 line of the long-term supply commitments over the FY2028 AI revenue of "
                                    "each path, and over the segment's cost of sales (AI + other semiconductors, at the "
                                    "Q4 FY2026 cost share). The search text does not say what the commitments buy."},
}
AR_DISPLAY = {
    "semis_margin_pct": {"fy25": r(100 * FY25_SEMIS_M, 1), "fy26": r(100 * FY_SEMIS_M, 1)},
    "software_margin_pct": {"fy25": r(100 * FY25_SW_M, 1), "fy26": r(100 * FY_SW_M, 1)},
    "ai_share_of_semis_pct": {k_: r(100 * v_, 0) for k_, v_ in AI_SHARE.items()},
    "ai_margin_at_other_semis_margin_pct": r(100 * FY_AI_AT_MNAI, 1),
    "ai_margin_allowed_fy26_pct": [r(100 * FY_AI_BAND[0], 1), r(100 * FY_AI_BAND[1], 1)],
    "rvg_caps_b": r(RVG_CAPS, 0), "credit_ceiling_b": r(CREDIT_CEILING, 1),
    "rvg_share_of_market_value_pct": {k_: r(100 * v_, 1) for k_, v_ in RVG_SHARE.items()},
    "owed_at_peak_b": r(OWED_AT_PEAK, 1),
    "rvg_cost_at_peak_b": {k_: r(v_, 1) for k_, v_ in RVG_COST.items()},
    "rvg_cost_at_peak_pct_of_market_value": {k_: r(100 * v_ / M, 1) for k_, v_ in RVG_COST.items()},
    "commitments_move_b": {k_: r(v_, 1) for k_, v_ in SC_MOVE.items()},
    "commitments_fy2028_over_ai_pct": {n_: r(100 * v_, 0) for n_, v_ in SC_OVER_AI.items()},
    "semis_cost_share_pct": r(100 * SEMIS_COST_SHARE, 0),
    "commitments_fy2028_over_cost_pct": {n_: r(100 * v_, 0) for n_, v_ in SC_OVER_COST.items()},
    "cost_share_at_which_equal_pct": {n_: r(100 * v_, 0) for n_, v_ in SC_COST_SHARE.items()},
    "commitments_ahead_of_need_b": {n_: r(v_, 0) for n_, v_ in SC_AHEAD.items()},
    "commitments_two_years_b": {k_: r(v_, 1) for k_, v_ in SC_TWO_YEARS.items()},
    "commitments_fy2027_over_ai_pct": {d_: {n_: r(100 * v_, 0) for n_, v_ in x_.items()} for d_, x_ in SC_FY27_OVER_AI.items()},
    "sales_supported_b": {k_: r(v_, 0) for k_, v_ in SC_SALES.items()},
    "sales_supported_over_performance_obligations_x": {k_: r(v_, 1) for k_, v_ in SC_SALES_OVER_RPO.items()},
    "commitments_over_fcf_x": {k_: r(v_, 1) for k_, v_ in SC_OVER_FCF.items()},
}


def annual_report_md():
    """The markdown lines of the 10-K block (called after the formatters are defined)."""
    sm = lambda x: ("+" if x >= 0 else "-") + "$" + hu(abs(x), 1) + "B"
    return [
        "## The FY2026 10-K (WP143; inputs from search text, F2; the ratios are E)", "",
        "| Segment | FY2025 revenue | FY2025 operating margin | FY2026 revenue | FY2026 operating margin |",
        "|---|---|---|---|---|",
        "| Semiconductor solutions | %s | %s | %s | %s |" % (
            b(TK["fy25"]["semis_revenue_b"], 1), pct(FY25_SEMIS_M, 1), b(TK["semis_revenue_b"], 1), pct(FY_SEMIS_M, 1)),
        "| Infrastructure software (operating income by difference, E) | %s | %s | %s | %s |" % (
            b(TK["fy25"]["software_revenue_b"], 1), pct(FY25_SW_M, 1), b(TK["software_revenue_b"], 1), pct(FY_SW_M, 1)),
        "",
        "- AI was %s of the segment in FY2026 and %s in Q4. At the other-semiconductor margin of this check (%s) the "
        "full-year figures give an AI margin of %s, inside the %s-%s that the Q4 figures allow. For other "
        "semiconductors at 50-80%% the full-year figures allow %s-%s." % (
            pct(AI_SHARE["fy26"], 0), pct(AI_SHARE["q4"], 0), pct(M_NAI, 0), pct(FY_AI_AT_MNAI, 1), pct(AI_BAND[0], 0),
            pct(AI_BAND[1], 0), pct(FY_AI_BAND[0], 1), pct(FY_AI_BAND[1], 1)),
        "- Long-term supply commitments: %s at 1 November 2026: %s for FY2027 (%s since 3 May), %s for FY2028 (%s) and "
        "%s for FY2029. The FY2028 line is %s of Broadcom's FY2028 AI view (%s) and %s of our money path (%s; %s at "
        "P10 and %s at P90)." % (
            b(SC["total"], 1), b(SC["fy2027"], 1), sm(SC_MOVE["fy2027"]), b(SC["fy2028"], 1), sm(SC_MOVE["fy2028"]),
            b(SC["fy2029"], 1), pct(SC_OVER_AI["broadcom_view"], 0), b(FY28["broadcom_view"]), pct(SC_OVER_AI["money"], 0),
            b(FY28["money"]), pct(SC_OVER_AI["money_p10"], 0), pct(SC_OVER_AI["money_p90"], 0)),
        "- At the segment's Q4 cost share (%s of revenue) the FY2028 line is %s of the segment's cost of sales on "
        "Broadcom's view and %s on our money path. It equals the cost of sales at a cost share of %s (the view) or %s "
        "(our path)." % (
            pct(SEMIS_COST_SHARE, 0), pct(SC_OVER_COST["broadcom_view"], 0), pct(SC_OVER_COST["money"], 0),
            pct(SC_COST_SHARE["broadcom_view"], 0), pct(SC_COST_SHARE["money"], 0)),
        "- If the FY2028 line is sized for Broadcom's view, then on our money path %s of it is ahead of need (%s at "
        "P90, %s at P10). The FY2027 and FY2028 lines together were %s at 3 May and %s at 1 November; the FY2027 line "
        "went from %s to %s of the FY2027 AI revenue on our money path (%s). The whole of the commitments is %sx the "
        "FY2026 free cash flow (%s). It supports %s of sales at a cost share of %s and %s at %s: %sx and %sx the "
        "performance obligations." % (
            b(SC_AHEAD["money"]), b(SC_AHEAD["money_p90"]), b(SC_AHEAD["money_p10"]),
            b(SC_TWO_YEARS["at_2026_05_03"], 1), b(SC_TWO_YEARS["at_2026_11_01"], 1),
            pct(SC_FY27_OVER_AI["at_2026_05_03"]["money"], 0), pct(SC_FY27_OVER_AI["at_2026_11_01"]["money"], 0),
            b(FY27_AI["money"], 1), hu(SC_OVER_FCF["total"], 1), b(FY26["fcf_b"], 1), b(SC_SALES["q4_cost_share"]),
            pct(SEMIS_COST_SHARE, 0), b(SC_SALES["fit_cost_share"]), pct(SC_COST_SHARE["broadcom_view"], 0),
            hu(SC_SALES_OVER_RPO["q4_cost_share"], 1), hu(SC_SALES_OVER_RPO["fit_cost_share"], 1)),
        "- Performance obligations (contracted future sales): %s. One distributor: %s of revenue (%s in FY2025); the "
        "top five end customers: about %s (about %s)." % (
            b(TK["performance_obligations_b"], 1), pct(TK["concentration"]["one_distributor_share"], 0),
            pct(TK["concentration"]["one_distributor_share_fy25"], 0),
            pct(TK["concentration"]["top_five_end_customers_share"], 0),
            pct(TK["concentration"]["top_five_end_customers_share_fy25"], 0)),
        ""]


def guarantees_md():
    rv = ["%g" % x for x in RACK_VALUES]
    return [
        "- The October guarantee's cap (%s) is %s of the market value; the two caps (%s) are %s; with the loan "
        "commitments (%s) %s." % (
            b(OCT["cap_b"]), pct(RVG_SHARE["october_cap"], 1), b(RVG_CAPS), pct(RVG_SHARE["two_caps"], 1),
            b(CREDIT_CEILING, 1), pct(RVG_SHARE["with_loans"], 1)),
        "- At the estimated peak (%s) the lease amounts still owed are about %s (the peak / %s). On a default "
        "Broadcom pays %s if the racks fetch nothing, %s if they fetch 25%% of what is owed, %s at 50%%, and nothing at "
        "%s or more (%s, %s, %s and 0%% of the market value)." % (
            b(OCT["peak_b"]), b(OWED_AT_PEAK, 1), pct(OCT["share_of_lease_owed"], 1), b(RVG_COST[rv[0]], 1),
            b(RVG_COST[rv[1]], 1), b(RVG_COST[rv[2]], 1), pct(OCT["share_of_lease_owed"], 1),
            pct(RVG_COST[rv[0]] / M, 1), pct(RVG_COST[rv[1]] / M, 1), pct(RVG_COST[rv[2]] / M, 1)),
        ""]


failed = [c_["check"] for c_ in checks if not c_["ok"]]


# ------------------------------------------------------------------ outputs
def opt(x, n):
    return None if x is None else r(x, n)


def pr_path(pid):
    rp = RAW["paths"][pid]
    return {"label": rp["label"], "revenue_b": {y: r(v, 1) for y, v in rp["revenue"].items()},
            "excess_margin": {y: r(v, 4) for y, v in rp["excess"].items()},
            "ai_margin": {y: r(v, 4) for y, v in rp["margin"].items()},
            "ai_rent_b": {y: r(v, 1) for y, v in rp["rent_b"].items()},
            "op_income_b": {y: r(v, 1) for y, v in rp["op_income_b"].items()},
            "ai_growth_2030": r(rp["growth_2030"], 4),
            "irr_k0": opt(rp["irr_k0"], 4), "irr_k1": opt(rp["irr_k1"], 4),
            "k_at_hurdle": r(rp["k_at_hurdle"], 3), "k_reading": k_reading(rp["k_at_hurdle"]),
            "value_k0_b": r(rp["value_k0_b"], 1), "value_k1_b": r(rp["value_k1_b"], 1),
            "value_normal_b": r(rp["value_normal_b"], 1), "steady_ai_margin": r(rp["steady_ai_margin"], 4),
            "no_fade": {k_: opt(v_, 4) for k_, v_ in rp["no_fade"].items()}}


WORLD_IRR = {wid: {"p_world": w["p_world"], "irr_k0": RAW["paths"]["w_" + wid]["irr_k0"],
                   "irr_k1": RAW["paths"]["w_" + wid]["irr_k1"]} for wid, w in WORLDS.items()}
W_MEAN = {"irr_k0": sum(v_["p_world"] * v_["irr_k0"] for v_ in WORLD_IRR.values()),
          "irr_k1": sum(v_["p_world"] * v_["irr_k1"] for v_ in WORLD_IRR.values())}
ORDER = ["money_p10", "money", "money_p90", "rent_link", "w_caps_slow", "w_caps_arrives", "w_ample_slow",
         "w_ample_arrives", "outlook"]


def show():
    """The numbers that the doc and the summary report show, rounded half-up once from the raw values to the places
    shown. Readers format these and never round the JSON numbers again."""
    P_ = RAW["paths"]
    return {
        "price": PRICE, "market_value_b": r(M, 0), "net_debt_b": r(NET_DEBT, 1), "stub_cash_b": r(RAW["stub_cash_b"], 1),
        "irr_pct": {pid: {"k0": None if P_[pid]["irr_k0"] is None else r(100 * P_[pid]["irr_k0"], 1),
                          "k1": None if P_[pid]["irr_k1"] is None else r(100 * P_[pid]["irr_k1"], 1)} for pid in PATHS},
        "irr_no_fade_pct": {pid: {"k0": None if P_[pid]["no_fade"]["irr_k0"] is None else r(100 * P_[pid]["no_fade"]["irr_k0"], 1),
                                  "k1": None if P_[pid]["no_fade"]["irr_k1"] is None else r(100 * P_[pid]["no_fade"]["irr_k1"], 1)}
                            for pid in ("money", "outlook")},
        "k_no_fade": {pid: r(P_[pid]["no_fade"]["k_at_hurdle"], 2) for pid in ("money", "outlook")},
        "worlds_weighted_irr_pct": {"k0": r(100 * W_MEAN["irr_k0"], 1), "k1": r(100 * W_MEAN["irr_k1"], 1)},
        "k_at_10pct": {pid: r(P_[pid]["k_at_hurdle"], 2) for pid in PATHS},
        "levels": {pid: {k_: r(v_, 0) for k_, v_ in LEVELS[pid].items()} for pid in PATHS},
        "levels_worlds_weighted": {k_: r(v_, 0) for k_, v_ in LEVEL_W.items()},
        "levels_by_hurdle": {h_: {k_: r(v_, 0) for k_, v_ in d_.items()} for h_, d_ in HB_LEVELS.items()},
        "k_reading_money": k_reading(P_["money"]["k_at_hurdle"]),
        "steady_ai_margin_pct": {pid: r(100 * P_[pid]["steady_ai_margin"], 0) for pid in ("money", "outlook")},
        "ai_margin_pct_money": {y: r(100 * P_["money"]["margin"][y], 0) for y in YS},
        "excess_pct_money": {y: r(100 * P_["money"]["excess"][y], 1) for y in YS},
        "excess_now_pct": r(100 * EXCESS_NOW, 1), "margin_now_pct": r(100 * M_NOW, 0), "normal_pct": r(100 * NORMAL, 0),
        "m_nai_pct": r(100 * M_NAI, 0), "ai_margin_allowed_pct": [r(100 * AI_BAND[0], 0), r(100 * AI_BAND[1], 0)],
        "paths_table": {pid: {"label": P_[pid]["label"], **{"rev_%s_b" % y: r(P_[pid]["revenue"][y], 0) for y in YS},
                              "margin_2027_pct": r(100 * P_[pid]["margin"]["2027"], 0),
                              "margin_2030_pct": r(100 * P_[pid]["margin"]["2030"], 0),
                              "growth_2030_pct": r(100 * P_[pid]["growth_2030"], 0)} for pid in PATHS},
        "revenue_money_b": {y: r(P_["money"]["revenue"][y], 0) for y in YS},
        "revenue_rent_link_b": {y: r(P_["rent_link"]["revenue"][y], 0) for y in YS},
        "revenue_outlook_b": {y: r(P_["outlook"]["revenue"][y], 0) for y in YS},
        "rent_money_b": {y: r(P_["money"]["rent_b"][y], 0) for y in YS},
        "parts_b": {k_: r(v_, 0) for k_, v_ in PARTS.items()},
        "parts_pct": {k_: r(100 * v_ / M, 0) for k_, v_ in PARTS.items()},
        "eps_2027": {pid: r(v_, 2) for pid, v_ in EPS.items()},
        "eps_2028": {pid: r(v_, 2) for pid, v_ in EPS_2028.items()},
        "street_fy2027_eps": [min(ST_VALUES), max(ST_VALUES)],
        "street_cy2027_eps": [r(min(ST_CY), 2), r(max(ST_CY), 2)],
        "eps_gap_money_vs_street_pct": [r(100 * EPS_GAP[0], 0), r(100 * EPS_GAP[1], 0)],
        "pe": {"money_2027": r(PE["money_2027"], 1), "street_fy2027": [r(PE["street_fy2027"][0], 1), r(PE["street_fy2027"][1], 1)],
               "broadcom_fy2028_view": r(PE["broadcom_fy2028_view"], 1), "money_2028": r(PE["money_2028"], 1),
               "outlook_2028": r(PE["outlook_2028"], 1)},
        "company_2027": {"revenue_b": r(REV_2027_CO, 0), "op_margin_pct": r(100 * MARGIN_2027_CO, 0)},
        "grid_k": [r(GRID["k_min"], 2), r(GRID["k_max"], 2)], "grid_k_median": r(GRID["k_median"], 2),
        "grid_share_k_ge_0_pct": r(100 * GRID["share_k_at_or_above_0"], 0),
        "grid_share_k_ge_1_pct": r(100 * GRID["share_k_at_or_above_1"], 0),
        "grid_irr_k0_pct": [r(100 * GRID["irr_k0"][0], 1), r(100 * GRID["irr_k0"][1], 1)],
        "grid_irr_k1_pct": [r(100 * GRID["irr_k1"][0], 1), r(100 * GRID["irr_k1"][1], 1)],
        "normal_k": {n_: r(v_["k"], 2) for n_, v_ in NORMAL_SENS.items()},
        "normal_irr_k0_pct": {n_: r(100 * v_["irr_k0"], 1) for n_, v_ in NORMAL_SENS.items()},
        "rule_q2_ai_guide_b": {n_: r(v_["q2_fy27_ai_b"], 1) for n_, v_ in RULE.items()},
        "rule_q_growth_pct": {n_: r(100 * (v_["q_growth"] - 1), 1) for n_, v_ in RULE.items()},
        "rule_fy2028_ai_b": {n_: r(v_, 0) for n_, v_ in FY28.items()},
        "xpu_share_2027": S27, "xpu_share_2028_outlook": OUT_SHARE_2028, "p_above_band_2028": P_ABOVE_2028,
        "p_above_band_2027": P_ABOVE_2027, "share_band": SHARE_BAND,
    }


DISPLAY = show()
DISPLAY["annual_report"] = AR_DISPLAY          # WP143
DISPLAY["_about"] = "Rounded half-up once from the raw values, to the places that the doc and the summary report show."
OUT = {
    "_about": "WP73: what Broadcom's share price pays for, against our money path for its AI revenue and the rent "
              "model's custom-chip rent. Every number here is E (computed); inputs carry their own labels in "
              "avgo_street.json.",
    "as_of": S["as_of"], "valuation_date": S["valuation_date"],
    "valuation": {"cost_of_equity": RATES, "growth": GROWTHS, "tax_rate": TAX, "cash_conversion": CONVS, "hurdle": HURDLE,
                  "price_band": BAND, "fade_years": FADE, "basis": V["basis"]},
    "company": {"price": PRICE, "price_date": CO["price"]["date"], "shares_m": SHARES, "market_value_b": r(M, 1),
                "net_debt_b": r(NET_DEBT, 2), "net_interest_b": r(NET_INT, 3), "stub_cash_b": r(RAW["stub_cash_b"], 2),
                "other_semis_b": NAI0, "other_semis_margin": r(M_NAI, 4), "software_b": {y: r(v, 2) for y, v in SW.items()},
                "software_margin": M_SW, "ai_margin_allowed_by_segment": [r(AI_BAND[0], 4), r(AI_BAND[1], 4)]},
    "rent_model": {"run_rate_b": RUN_RATE, "run_rate_over_2026": RRF, "margin_now": PART["margin_now"],
                   "normal": NORMALS, "rent_now_b": RENT_NOW, "rent_path_p50_b": RENT, "volume_index_p50": VOL,
                   "reported_multiplier_p50": MULT, "excess_now": r(EXCESS_NOW, 4), "state_used": CU_OUT["state_used"]},
    "money_view": {"xpu_share_held": S27, "networking_ratio": {y: r(v, 4) for y, v in NETR.items()},
                   "served_spend_b": [{y: r(v, 1) for y, v in s_.items()} for s_ in SERVED],
                   "vendor_lens_ai_b": VL_AI, "outlook_xpu_share_2028": OUT_SHARE_2028,
                   "p_share_above_band": {"2027": P_ABOVE_2027, "2028": P_ABOVE_2028}, "band": SHARE_BAND,
                   "basis": S["money_path"]["basis"]},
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
    "eps_2027": {pid: r(v_, 3) for pid, v_ in EPS.items()}, "eps_2028": {pid: r(v_, 3) for pid, v_ in EPS_2028.items()},
    "street": S["street"], "eps_gap_money_vs_street_cy": [r(x, 4) for x in EPS_GAP],
    "pe": {k_: (r(v_, 2) if not isinstance(v_, list) else [r(x, 2) for x in v_]) for k_, v_ in PE.items()},
    "grid_money": {k_: (r(v_, 4) if isinstance(v_, float) else (v_ if not isinstance(v_, list) else [r(x, 4) for x in v_]))
                   for k_, v_ in GRID.items()},
    "shares_sensitivity": {s_: {k_: r(v_, 4) for k_, v_ in row.items()} for s_, row in SHARES_SENS.items()},
    "normal_sensitivity": {n_: {k_: r(v_, 4) for k_, v_ in row.items()} for n_, row in NORMAL_SENS.items()},
    "reading_rule": {"q2_fy27": {n_: {k_: r(v_, 4) for k_, v_ in row.items()} for n_, row in RULE.items()},
                     "fy2028_ai_b": {n_: r(v_, 1) for n_, v_ in FY28.items()}, "basis": RR["basis"]},
    "annual_report": AR_OUT,
    "financing": S["financing"], "signals": S["signals"], "display": DISPLAY, "checks": checks, "checks_failed": failed,
}
os.makedirs(os.path.join(ROOT, "supply/power_street/out"), exist_ok=True)
with open(os.path.join(ROOT, "supply/power_street/out/avgo_check.json"), "w", encoding="utf-8") as f:
    json.dump(OUT, f, indent=1, ensure_ascii=False)


# ------------------------------------------------------------------ markdown summary
def ip(x, n=1):
    return "n/a" if x is None else pct(x, n)


def b(x, n=0):
    return "$" + "{:,}".format(Decimal(hu(x, n))) + "B"


P_ = RAW["paths"]
L = ["# Broadcom: what the share price pays for, against our money path (inputs as of %s; price of %s)" % (
         S["as_of"], CO["price"]["date"]), "",
     "Inputs: supply/power_street/inputs/avgo_street.json (labels F2, E, S there); every number computed here is E. "
     "Source: supply/power_street/avgo_check.py. Numbers here are rounded half-up once, from the raw values.", "",
     "Price $%s (close of %s), %s million shares (E): market value %s; net debt %s; the cash from 2 November to 31 "
     "December 2026 less the December dividend %s (E). k = the share of the 2030 AI excess margin (the rent) that "
     "lasts after 2030; k = 0: the AI margin returns to normal (%s); k = 1: the 2030 AI margin (%s) is kept for good. "
     "After 2030 AI growth fades to g over %d years. Central: cost of equity %s, growth %s, tax %s, cash conversion %s." % (
         hu(PRICE, 2), CO["price"]["date"], "{:,}".format(int(SHARES)), b(M), b(NET_DEBT, 1), b(RAW["stub_cash_b"], 1),
         pct(NORMAL, 0), pct(P_["money"]["margin"]["2030"], 0), FADE, pct(R_MID, 0), pct(G_MID, 0), pct(TAX, 0),
         hu(C_MID, 2)), "",
     "## Result (E)", "",
     "- What the price pays for at a %s cost of equity, on our money path: k = %s (%s); a steady AI operating margin "
     "after 2030 of %s, against the normal %s and %s in 2030 on our path. On Broadcom's own outlook path: k = %s." % (
         pct(HURDLE, 0), hu(P_["money"]["k_at_hurdle"], 2), k_reading(P_["money"]["k_at_hurdle"]),
         pct(P_["money"]["steady_ai_margin"], 0), pct(NORMAL, 0), pct(P_["money"]["margin"]["2030"], 0),
         hu(P_["outlook"]["k_at_hurdle"], 2)),
     "- The return at today's price on our money path: %s if the AI margin returns to normal after 2030; %s if the "
     "2030 AI rent is kept for good. On the outlook path: %s and %s. Weighted over the four worlds: %s and %s. With no "
     "fade after 2030 (a perpetuity at g from 2031): %s and %s on our money path." % (
         ip(P_["money"]["irr_k0"]), ip(P_["money"]["irr_k1"]), ip(P_["outlook"]["irr_k0"]), ip(P_["outlook"]["irr_k1"]),
         ip(W_MEAN["irr_k0"]), ip(W_MEAN["irr_k1"]), ip(P_["money"]["no_fade"]["irr_k0"]),
         ip(P_["money"]["no_fade"]["irr_k1"])),
     "- Entry levels at %s (WP78; the value per share at the hurdle, which does not depend on the price): %s with no "
     "AI rent after 2030 on our money path (%s weighted over the four worlds; %s in the worst world) and %s with "
     "the 2030 AI rent kept for good. A buyer at or below a level earns at least %s a year on it." % (
         pct(HURDLE, 0), usd(LEVELS["money"]["k0"]), usd(LEVEL_W["k0"]), usd(LEVELS["w_" + LEVEL_WORST]["k0"]),
         usd(LEVELS["money"]["k1"]), pct(HURDLE, 0)),
     "- Entry levels by hurdle (WP79; our money path, k = 0 / k = 1): %s." % "; ".join(
         "%s %s / %s" % (pct(float(h_), 0), usd(d_["k0"]), usd(d_["k1"])) for h_, d_ in HB_LEVELS.items()),
     "- Parts of the %s price on our money path at %s: the normal business (the normal AI margin in every year; other "
     "semiconductors and software at their margins) %s (%s); the AI rent of 2027-2030 %s (%s); the AI rent after 2030 "
     "that the price pays for %s (%s)." % (
         b(M), pct(HURDLE, 0), b(PARTS["normal_business_b"]), pct(PARTS["normal_business_b"] / M, 0),
         b(PARTS["rent_2027_2030_b"]), pct(PARTS["rent_2027_2030_b"] / M, 0), b(PARTS["rent_after_2030_priced_b"]),
         pct(PARTS["rent_after_2030_priced_b"] / M, 0)),
     "- P/E at $%s: %sx our calendar-2027 EPS on the money path ($%s); %s-%sx the Street's FY2027 EPS ($%s-%s); %sx "
     "Broadcom's FY2028 view of EPS above $%s; %sx our calendar-2028 EPS ($%s) and %sx on the outlook path ($%s). Our "
     "2027 EPS is %s to %s against the Street's put on a calendar basis ($%s-%s)." % (
         hu(PRICE, 2), hu(PE["money_2027"], 1), hu(EPS["money"], 2), hu(PE["street_fy2027"][0], 1),
         hu(PE["street_fy2027"][1], 1), hu(min(ST_VALUES), 2), hu(max(ST_VALUES), 2), hu(PE["broadcom_fy2028_view"], 1),
         hu(ST["fy2028_eps"]["value"], 0), hu(PE["money_2028"], 1), hu(EPS_2028["money"], 2), hu(PE["outlook_2028"], 1),
         hu(EPS_2028["outlook"], 2), pct(EPS_GAP[1], 0), pct(EPS_GAP[0], 0), hu(min(ST_CY), 2), hu(max(ST_CY), 2)),
     "- The AI margin: the rent model's %s now (P50) lies inside the %s-%s that the reported 61%% segment margin "
     "allows for other semiconductors at 50-80%%; the other semiconductors then earn %s." % (
         pct(M_NOW, 0), pct(AI_BAND[0], 0), pct(AI_BAND[1], 0), pct(M_NAI, 0)),
     "- Reading rules: a Q2 FY2027 AI revenue guide (early March 2027) of about %s tracks our 2027 path and Broadcom's "
     "own outlook (they agree in 2027); about %s points to our P10 and %s to our P90. For 2028 our money path means "
     "about %s of FY2028 AI revenue, against Broadcom's September view of %s." % (
         b(RULE["money"]["q2_fy27_ai_b"], 1), b(RULE["money_p10"]["q2_fy27_ai_b"], 1),
         b(RULE["money_p90"]["q2_fy27_ai_b"], 1), b(FY28["money"]), b(FY28["broadcom_view"])), "",
     "## Paths (AI revenue $B and AI operating margin)", "",
     "| Path | 2027 | 2028 | 2029 | 2030 | AI growth 2030 | Return k = 0 | Return k = 1 | k at %s |" % pct(HURDLE, 0),
     "|---|---|---|---|---|---|---|---|---|"]
for pid in ORDER:
    rp = P_[pid]
    L.append("| %s | %s | %s | %s | %s | %s | %s | %s | %s |" % (
        rp["label"], *["%s (%s)" % (hu(rp["revenue"][y], 0), pct(rp["margin"][y], 0)) for y in YS],
        pct(rp["growth_2030"], 0), ip(rp["irr_k0"]), ip(rp["irr_k1"]), hu(rp["k_at_hurdle"], 2)))
L += ["", "Rent model (P50): rent now %s; path %s; excess margin now %s, then %s." % (
    b(RENT_NOW, 1), ", ".join("%s %s" % (y, b(RENT[y], 1)) for y in YS), pct(EXCESS_NOW, 1),
    ", ".join("%s %s" % (y, pct(EXCESS_BASE[y], 1)) for y in YS)),
      "", "Money view: the XPUs take %s of the served buyers' custom-chip spend in 2027 (band %s-%s; P(above) %s); "
      "Broadcom's 2028 view needs %s (P(above) %s). Served spend P50: %s." % (
          pct(S27, 0), pct(SHARE_BAND[0], 0), pct(SHARE_BAND[1], 0), pct(P_ABOVE_2027, 1), pct(OUT_SHARE_2028, 0),
          pct(P_ABOVE_2028, 1), ", ".join("%s %s" % (y, b(SERVED[1][y])) for y in YS)),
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
      "Normal margin: %s." % "; ".join("%s: k %s, steady AI margin %s, return %s (k = 0) to %s (k = 1)" % (
          pct(row["normal"], 0), hu(row["k"], 2), pct(row["steady_ai_margin"], 0), ip(row["irr_k0"]), ip(row["irr_k1"]))
          for row in NORMAL_SENS.values()),
      "", "Share count: %s." % "; ".join("%s million: k %s, return at k = 0 %s" % (
          "{:,}".format(int(s_)), hu(row["k"], 2), ip(row["irr_k0"])) for s_, row in SHARES_SENS.items()), "",
      "## Reading rules", "", RR["basis"], "",
      "| Calendar-2027 AI revenue | Growth a quarter | Q2 FY2027 AI guide | FY2027 AI revenue |", "|---|---|---|---|"]
for n_, row in RULE.items():
    L.append("| %s (%s) | %s | %s | %s |" % (b(row["cy2027_ai_b"]), n_, pct(row["q_growth"] - 1, 1),
                                         b(row["q2_fy27_ai_b"], 1), b(row["fy2027_ai_b"])))
L += ["", "FY2028 AI revenue: %s." % "; ".join("%s %s" % (n_, b(v_)) for n_, v_ in FY28.items()), "",
      *annual_report_md(),
      "## Vendor financing", "", "%s [F2] %s" % (S["financing"]["what"], S["financing"]["reading"]), "",
      *guarantees_md(),
      "## Signals", "", "| Signal | Label | Reading |", "|---|---|---|"]
for sg in S["signals"]:
    L.append("| %s | %s | %s |" % (sg["what"], sg["label"], sg["reading"]))
L += ["", "## Limits", "",
      "- AI revenue is calendar-year; Broadcom's fiscal year ends in early November. The Street's FY2027 EPS is put on "
      "a calendar basis with one factor (E).",
      "- The rent model's margin path is P50 only and holds the AI margin while the link is tight; a shift to rack "
      "systems with more pass-through memory would lower it. The spread comes from the served spend (P10-P90), the "
      "worlds and the normal-margin grid.",
      "- The fade after 2030 is ours (E): on every path AI revenue still grows in 2030. The check shows the value with no "
      "fade beside it.",
      "- The residual-value guarantees (caps of %s and about %s) and the long-term supply commitments (%s) are not in "
      "the value; they are tail costs in the money caps chips worlds." % (b(OCT["cap_b"]), b(JUN["cap_b"]), b(SC["total"], 1)),
      "- Other semiconductors and software are held simple: flat and +5% a year to 2030, then g (E).", "",
      "Checks failed: %d" % len(failed)]
with open(os.path.join(ROOT, "supply/power_street/out/avgo_check.md"), "w", encoding="utf-8") as f:
    f.write("\n".join(L) + "\n")

print("mv", r(M, 1), "| net debt", r(NET_DEBT, 2), "| stub", r(RAW["stub_cash_b"], 2), "| net int", r(NET_INT, 3),
      "| m_nai", r(M_NAI, 4), "| ai band", [r(x, 4) for x in AI_BAND], "| 2027 co margin", r(MARGIN_2027_CO, 4))
for pid in ORDER:
    rp = P_[pid]
    print(pid, "| rev", {y: r(v, 1) for y, v in rp["revenue"].items()}, "| margin", {y: r(v, 3) for y, v in rp["margin"].items()},
          "| g30", r(rp["growth_2030"], 3))
    print("   irr k0", opt(rp["irr_k0"], 4), "k1", opt(rp["irr_k1"], 4), "| k*", r(rp["k_at_hurdle"], 3),
          "| v0", r(rp["value_k0_b"], 1), "v1", r(rp["value_k1_b"], 1), "vnorm", r(rp["value_normal_b"], 1),
          "| steady", r(rp["steady_ai_margin"], 4), "| no fade", {k_: opt(v_, 4) for k_, v_ in rp["no_fade"].items()})
print("parts", {k_: r(v_, 1) for k_, v_ in PARTS.items()})
print("eps", {k_: r(v_, 2) for k_, v_ in EPS.items()}, "| eps28", {k_: r(v_, 2) for k_, v_ in EPS_2028.items()},
      "| pe", {k_: (r(v_, 2) if not isinstance(v_, list) else [r(x, 2) for x in v_]) for k_, v_ in PE.items()},
      "| gap", [r(x, 4) for x in EPS_GAP])
print("grid", {k_: (r(v_, 4) if isinstance(v_, float) else v_) for k_, v_ in GRID.items()})
print("normal", {n_: {k_: r(v_, 4) for k_, v_ in row.items()} for n_, row in NORMAL_SENS.items()})
print("shares", SHARES_SENS)
print("worlds", {wid: (r(v_["irr_k0"], 4), r(v_["irr_k1"], 4)) for wid, v_ in WORLD_IRR.items()}, "| mean", {k_: r(v_, 4) for k_, v_ in W_MEAN.items()})
print("rule", {n_: {k_: r(v_, 3) for k_, v_ in row.items()} for n_, row in RULE.items()}, "| fy28", {n_: r(v_, 1) for n_, v_ in FY28.items()})
print("checks failed %d" % len(failed), failed)
