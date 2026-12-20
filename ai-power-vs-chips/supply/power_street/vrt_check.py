#!/usr/bin/env python3
"""
WP75 (2026-12-19): Vertiv. What the share price pays for, against the rent model's cooling-gear link
(cooling_electrical, with the half-year lead of WP74) and Vertiv's own long-range frame.

Question: Vertiv's shares fell about half from their 12-month high. The rent model has Vertiv's sales follow the US
power build half a year ahead (WP74), at a margin that holds at 25.2% in 2027-2028 and falls from 2029, when idle power
slows new orders. Vertiv's own frame (May 2026) has organic growth of 20-22% a year to 2030 and a margin of 27% or more
in 2030. What does today's price pay for: the rent model's path, Vertiv's frame, or more? How much of the 2030 excess
margin does it pay for after 2030, and what return does a buyer at today's price earn on each path?

Method
  1. Sales paths by calendar year, 2027-2030, from the 2026 guide midpoint (the 2026 average, R26):
       lead        = R26 x (1 + a x (D(y) - 1)): the rent model's link path. D = the US power build half a year on,
                     over the same for 2026 (WP74); a = the link's AI share (P50 0.60). lead_ai_p10 / lead_ai_p90:
                     a = 0.45 / 0.75 (the link's range);
       same_year   = the same with D = the power build of the same year (the rule before WP74), a sensitivity;
       w_arrives / w_slow = the lead path on the power path of the reconciliation's worlds (the two money worlds of
                     each power case share one power path and one cooling rent, so there are two paths);
       frame_rate  = Vertiv's frame rate: +21% a year from R26;
       frame_end   = the frame's 2030 level from 2025 (2025 x 1.21^5), in equal steps from R26.
  2. Adjusted operating margin. Rent-model paths: normal + (margin now - normal) x the link's reported multiplier
     (P50) in each year; in the worlds, the multiplier x the world's link rent per unit of volume against the base's.
     Frame paths: from 24.0% (the 2026 guide midpoint) in a straight line to 27% in 2030. After 2030: normal + k x the
     2030 excess margin (the margin less normal).
  3. After 2030 sales growth fades in a straight line from the path's 2030 growth to g over five years (E), then a
     perpetuity at g. Owner cash flow = operating income x (1 - tax) x cash conversion. Value = the 2027-2030 cash
     flow + the fade years + the perpetuity + net cash at 30 September 2026 + the cash of Q4 2026 (E). Mid-year
     discounting from the valuation date.
  4. Readings: (a) the return (IRR) at today's price on each path, for k = 0 and k = 1; (b) the k that the price pays
     for at a 10% cost of equity, the steady margin after 2030 that it means, and the parts of the price on the lead
     path; (c) the sales growth a year to 2030 that the price needs at k = 1, on Vertiv's margin frame and on the rent
     model's margin path; (d) EPS and P/E; (e) a grid over cost of equity, growth, normal margin, cash conversion and
     price; (f) a reading rule for Vertiv's 2027 sales guide (February 2027).

Labels: inputs carry their own labels in vrt_street.json (F2, E); every number computed here is E.
Reads: supply/power_street/inputs/vrt_street.json; supply/rent/inputs/rent_inputs.json;
supply/rent/out/rent_balance.json; model/results/gap_results_v4.json.
Writes: supply/power_street/out/vrt_check.json and supply/power_street/out/vrt_check.md.
Run from ai-power-vs-chips/:  python3 -I supply/power_street/vrt_check.py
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


S = J("supply/power_street/inputs/vrt_street.json")
RI = J("supply/rent/inputs/rent_inputs.json")
RB = J("supply/rent/out/rent_balance.json")
GAP = J("model/results/gap_results_v4.json")

VAL = date.fromisoformat(S["valuation_date"])
V = S["valuation"]
RATES, GROWTHS, TAX, CONVS, BAND = V["cost_of_equity"], V["growth"], V["tax_rate"], V["cash_conversion"], V["price_band"]
R_MID, G_MID, C_MID = RATES[1], GROWTHS[1], CONVS[1]
HURDLE = R_MID
FADE = int(V["fade_years"])
CO = S["company"]
PRICE, SHARES = CO["price"]["central"], CO["shares_m"]["value"]
SHARE_RANGE = CO["shares_m"]["range"]
NET_CASH = CO["cash_b"]["value"] - CO["debt_b"]["value"]
NET_INT = CO["debt_b"]["principal_b"] * V["coupon_on_debt"] - CO["cash_b"]["value"] * V["yield_on_cash"]
YEARS = (2027, 2028, 2029, 2030)
YS = [str(y) for y in YEARS]

# ------------------------------------------------------------------ the rent model's cooling-gear link
L_IN = next(x for x in RI["links"] if x["id"] == "cooling_electrical")
L_OUT = next(x for x in RB["rent_links"] if x["id"] == "cooling_electrical")
PART = next(p for p in L_IN["parts"] if p["who"] == "Vertiv")
RUN_RATE = PART["revenue"][1]
RRF = float(PART["run_rate_over_2026"])
M_NOW = PART["margin_now"][1]
NORMALS = PART["margin_normal"]
NORMAL = NORMALS[1]
AIS = L_IN["ai_share"]
AI = AIS[1]
FWD = L_IN["forward"]
LEAD = float(FWD.get("lead_years", 0.0))
MULT = {y: L_OUT["reported_multiplier_p50"][y] for y in YS}
RENT_B = {y: L_OUT["rent_path_b"][y][1] for y in YS}
VOLIDX = {y: L_OUT["volume_index_p50"][y] for y in YS}
G26 = CO["fy2026_guide"]
R26 = sum(G26["sales_b"]) / 2.0
M26 = sum(G26["adj_operating_margin"]) / 2.0
EPS26 = sum(G26["adj_eps"]) / 2.0
Q4G = CO["q4_2026_guide"]
S4 = sum(Q4G["sales_b"]) / 2.0

# the US power build (the gap model's base P50, as the rent model reads it), against 2026
BASE = {rw["year"]: rw for rw in GAP["base"]}
PW = {y: BASE[y]["power_ai"][1] for y in range(2026, 2031)}
P_BASE = {y: PW[y] / PW[2026] for y in PW}


def ext(p):
    """P(2031) carries the 2029-2030 growth, as in the rent model (E)."""
    q = dict(p)
    q[2031] = q[2030] * q[2030] / q[2029]
    return q


def d_lead(p, y, f=LEAD, base=None):
    """The rent model's driver (build_rent.drv_at): the build f of a year on, over the base path's same for 2026."""
    base = P_BASE if base is None else base
    p = ext(p)
    return ((1.0 - f) * p[y] + f * p[y + 1]) / ((1.0 - f) * base[2026] + f * base[2027])


def sales(p, a, f=LEAD, base=None):
    return {str(y): R26 * (1.0 + a * (d_lead(p, y, f, base) - 1.0)) for y in YEARS}


def vol(p, a=AI, f=LEAD):
    return {str(y): 1.0 + a * (d_lead(p, y, f) - 1.0) for y in YEARS}


# the global (non-China) AI chip build in facility GW, against 2026: a proxy for Vertiv's sales outside the US (E)
CG = {y: BASE[y]["chip_global"][1] for y in range(2026, 2031)}
P_CG = {y: CG[y] / CG[2026] for y in CG}

# ------------------------------------------------------------------ the worlds: two power paths
WORLDS = RB["worlds"]["worlds"]
GROUPS = {}
for wid, w in WORLDS.items():
    key = "w_slow" if wid.endswith("_slow") else "w_arrives"
    GROUPS.setdefault(key, []).append(wid)
W_P = {}
W_RENT = {}
W_PROB = {}
for key, ids in GROUPS.items():
    w0 = WORLDS[ids[0]]
    W_P[key] = {int(y): v / PW[2026] for y, v in w0["power_ai_p50_gw"].items()}
    W_RENT[key] = {y: w0["by_link_p50_b"]["cooling_electrical"][y] for y in YS}
    W_PROB[key] = sum(WORLDS[i]["p_world"] for i in ids)
VOL_BASE = vol(P_BASE)
W_RATIO = {key: {y: (W_RENT[key][y] / vol(W_P[key])[y]) / (RENT_B[y] / VOL_BASE[y]) for y in YS} for key in W_P}

# ------------------------------------------------------------------ Vertiv's frame
FR = S["frame"]
FG = FR["growth"]
R25 = CO["sales_2025_b"]["value"]
END_2030 = R25 * (1.0 + FG) ** 5
STEP_END = (END_2030 / R26) ** 0.25
F_M26, F_M30 = FR["margin_2026"], FR["margin_2030"]
FRAME_M = {str(y): F_M26 + (F_M30 - F_M26) * (y - 2026) / 4.0 for y in YEARS}


def path(revenue, label, kind, mult=None, margin=None):
    return {"revenue": dict(revenue), "label": label, "kind": kind, "mult": mult, "margin": margin}


PATHS = {
    "lead_ai_p10": path(sales(P_BASE, AIS[0]), "the rent model's link path, AI share 45%", "rent", MULT),
    "lead": path(sales(P_BASE, AI), "the rent model's link path (half-year lead, AI share 60%)", "rent", MULT),
    "lead_ai_p90": path(sales(P_BASE, AIS[2]), "the rent model's link path, AI share 75%", "rent", MULT),
    "same_year": path(sales(P_BASE, AI, 0.0), "the link path counted in the same year (the rule before WP74)", "rent",
                      MULT),
    "w_slow": path(sales(W_P["w_slow"], AI), "world: power is slow (both money worlds)", "rent",
                   {y: MULT[y] * W_RATIO["w_slow"][y] for y in YS}),
    "w_arrives": path(sales(W_P["w_arrives"], AI), "world: power arrives (both money worlds)", "rent",
                      {y: MULT[y] * W_RATIO["w_arrives"][y] for y in YS}),
    "global_chips": path(sales(P_CG, AI, base=P_CG), "the link path on the global AI chip build (non-China), not US power",
                         "rent", MULT),
    "lead_frame_margin": path(sales(P_BASE, AI), "the link path's sales at Vertiv's margin frame (to 27% in 2030)",
                              "frame", margin=FRAME_M),
    "frame_end": path({str(y): R26 * STEP_END ** (y - 2026) for y in YEARS},
                      "Vertiv's frame, end point: its 2030 level from 2025 at 21% a year", "frame", margin=FRAME_M),
    "frame_rate": path({str(y): R26 * (1.0 + FG) ** (y - 2026) for y in YEARS},
                       "Vertiv's frame, rate: 21% a year from 2026", "frame", margin=FRAME_M),
}
ORDER = ["lead_ai_p10", "lead", "lead_ai_p90", "same_year", "w_slow", "w_arrives", "global_chips", "lead_frame_margin",
         "frame_end", "frame_rate"]


def margin(p, y, normal=NORMAL):
    if p["kind"] == "rent":
        return normal + (M_NOW - normal) * p["mult"][y]
    return p["margin"][y]


def g30_of(p):
    return p["revenue"]["2030"] / p["revenue"]["2029"] - 1


def years_to(d):
    return (d - VAL).days / 365.25


T = {y: years_to(date(int(y), 7, 1)) for y in YS}


def stub_cash(conv):
    """The cash of Q4 2026 (E): the Q4 guide midpoint x the margin now x (1 - tax) x cash conversion."""
    return S4 * M_NOW * (1 - TAX) * conv


def value_p(p, k, rate, g, normal=NORMAL, conv=C_MID, upto_norm=False, fade=FADE):
    """Value of the shares ($B). upto_norm: the normal margin in every year (no rent at all)."""
    f = (1 - TAX) * conv
    v = 0.0
    for y in YS:
        m = normal if upto_norm else margin(p, y, normal)
        v += p["revenue"][y] * m * f / (1 + rate) ** T[y]
    m_after = normal if upto_norm else normal + k * (margin(p, "2030", normal) - normal)
    g30 = g30_of(p)
    s = p["revenue"]["2030"]
    for i in range(1, fade + 1):
        s *= 1 + g30 + (g - g30) * i / fade
        v += s * m_after * f / (1 + rate) ** (T["2030"] + i)
    v += s * (1 + g) * m_after * f / (rate - g) / (1 + rate) ** (T["2030"] + fade)
    return v + NET_CASH + stub_cash(conv)


def value(pid, k, rate, g, **kw):
    return value_p(PATHS[pid], k, rate, g, **kw)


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
        return "below the value with no excess margin after 2030; k is not a useful reading"
    if k < 0.25:
        return "about none of the 2030 excess margin after 2030"
    if k < 0.75:
        return "part of the 2030 excess margin after 2030"
    if k <= 1.25:
        return "about the 2030 excess margin kept for good"
    if k <= 2.0:
        return "more than the 2030 excess margin kept for good"
    return "far more than the 2030 excess margin kept for good: the price needs more sales than this path"


# ------------------------------------------------------------------ readings
M = mv()
RAW = {"market_value_b": M, "net_cash_b": NET_CASH, "stub_cash_b": stub_cash(C_MID), "paths": {}}
for pid, p in PATHS.items():
    k_star, v0, v1 = solve_k(pid)
    vn = value(pid, 0.0, HURDLE, G_MID, upto_norm=True)
    m30 = margin(p, "2030")
    RAW["paths"][pid] = {
        "label": p["label"], "revenue": p["revenue"], "margin": {y: margin(p, y) for y in YS},
        "excess": {y: margin(p, y) - NORMAL for y in YS},
        "rent_b": {y: p["revenue"][y] * (margin(p, y) - NORMAL) for y in YS},
        "op_income_b": {y: p["revenue"][y] * margin(p, y) for y in YS},
        "growth_2030": g30_of(p), "growth_2027": p["revenue"]["2027"] / R26 - 1,
        "irr_k0": irr(pid, 0.0), "irr_k1": irr(pid, 1.0),
        "k_at_hurdle": k_star, "value_k0_b": v0, "value_k1_b": v1, "value_normal_b": vn,
        "value_k0_per_share": v0 / SHARES * 1000.0, "value_k1_per_share": v1 / SHARES * 1000.0,
        "steady_margin": NORMAL + k_star * (m30 - NORMAL),
    }
B = RAW["paths"]["lead"]
PARTS = {"normal_business_b": B["value_normal_b"], "rent_2027_2030_b": B["value_k0_b"] - B["value_normal_b"],
         "rent_after_2030_priced_b": M - B["value_k0_b"]}


# bridge at k = 1 and the central cost of equity: the link path -> its sales at Vertiv's margin frame -> the frame's end point
BRIDGE = {"link_path": RAW["paths"]["lead"]["value_k1_b"], "margin_to_frame": RAW["paths"]["lead_frame_margin"]["value_k1_b"],
          "sales_to_frame_end": RAW["paths"]["frame_end"]["value_k1_b"], "price": M}
BRIDGE_PS = {k_: v_ / SHARES * 1000.0 for k_, v_ in BRIDGE.items()}


# the sales growth a year, 2027-2030, that the price needs at k = 1 (E)
def growth_needed(kind, rate=HURDLE, g=G_MID, price=None):
    target = mv(price)

    def val(gr):
        p = path({str(y): R26 * (1.0 + gr) ** (y - 2026) for y in YEARS}, "", kind,
                 MULT if kind == "rent" else None, FRAME_M if kind == "frame" else None)
        return value_p(p, 1.0, rate, g)
    lo, hi = -0.20, 0.80
    if val(lo) > target or val(hi) < target:
        return None
    for _ in range(200):
        mid = (lo + hi) / 2
        if val(mid) < target:
            lo = mid
        else:
            hi = mid
    return (lo + hi) / 2


NEED = {"frame_margin": growth_needed("frame"), "rent_margin": growth_needed("rent")}
NEED_2030 = {k_: R26 * (1 + v_) ** 4 for k_, v_ in NEED.items()}
NEED_GRID = {"%s_%s" % (kind, hu(rate, 2)): growth_needed(kind, rate) for kind in ("frame", "rent") for rate in RATES}


def eps(pid, y="2027"):
    return (RAW["paths"][pid]["op_income_b"][y] - NET_INT) * (1 - TAX) / SHARES * 1000.0


EPS = {pid: {y: eps(pid, y) for y in YS} for pid in PATHS}
EPS_GUIDE_CHECK = (R26 * M26 - NET_INT) * (1 - TAX) / SHARES * 1000.0
PE = {"guide_2026": PRICE / EPS26, "lead_2027": PRICE / EPS["lead"]["2027"], "lead_2028": PRICE / EPS["lead"]["2028"],
      "frame_rate_2027": PRICE / EPS["frame_rate"]["2027"], "frame_rate_2028": PRICE / EPS["frame_rate"]["2028"],
      "same_year_2027": PRICE / EPS["same_year"]["2027"]}
ST = S["street"]

# grid on the lead path: cost of equity x growth x normal margin x cash conversion x price
kpts, i0pts, i1pts = [], [], []
for rate, g, nm, cv, band in itertools.product(RATES, GROWTHS, NORMALS, CONVS, (-BAND, 0.0, BAND)):
    kpts.append(solve_k("lead", rate, g, PRICE * (1 + band), normal=nm, conv=cv)[0])
for g, nm, cv, band in itertools.product(GROWTHS, NORMALS, CONVS, (-BAND, 0.0, BAND)):
    i0pts.append(irr("lead", 0.0, g, PRICE * (1 + band), normal=nm, conv=cv))
    i1pts.append(irr("lead", 1.0, g, PRICE * (1 + band), normal=nm, conv=cv))
i0v, i1v = [x for x in i0pts if x is not None], [x for x in i1pts if x is not None]
qs = statistics.quantiles(kpts, n=10)
GRID = {"points": len(kpts), "k_min": min(kpts), "k_p10": qs[0], "k_median": statistics.median(kpts), "k_p90": qs[-1],
        "k_max": max(kpts), "share_k_at_or_below_1": sum(1 for x in kpts if x <= 1) / len(kpts),
        "share_k_at_or_below_2": sum(1 for x in kpts if x <= 2) / len(kpts),
        "irr_points": len(i0pts), "irr_none": len(i0pts) - len(i0v) + len(i1pts) - len(i1v),
        "irr_k0": [min(i0v), max(i0v)] if i0v else None, "irr_k1": [min(i1v), max(i1v)] if i1v else None}
SHARES_SENS = {str(int(s_)): {"k": solve_k("lead", shares=s_)[0], "irr_k1": irr("lead", 1.0, shares=s_)}
               for s_ in SHARE_RANGE}
NORMAL_SENS = {}
for nm in NORMALS:
    kn = solve_k("lead", normal=nm)[0]
    NORMAL_SENS[str(nm)] = {"normal": nm, "k": kn,
                            "steady_margin": nm + kn * (margin(PATHS["lead"], "2030", nm) - nm),
                            "irr_k0": irr("lead", 0.0, normal=nm), "irr_k1": irr("lead", 1.0, normal=nm)}
WORLD_IRR = {key: {"p_world": W_PROB[key], "irr_k0": RAW["paths"][key]["irr_k0"], "irr_k1": RAW["paths"][key]["irr_k1"]}
             for key in ("w_arrives", "w_slow")}
W_MEAN = {"irr_k0": sum(v_["p_world"] * v_["irr_k0"] for v_ in WORLD_IRR.values()),
          "irr_k1": sum(v_["p_world"] * v_["irr_k1"] for v_ in WORLD_IRR.values())}


# ------------------------------------------------------------------ reading rule: the 2027 sales guide (February 2027)
def cy2027(q):
    return S4 * (q + q ** 2 + q ** 3 + q ** 4)


def solve_q(target):
    lo, hi = 0.5, 2.0
    for _ in range(200):
        mid = (lo + hi) / 2
        if cy2027(mid) < target:
            lo = mid
        else:
            hi = mid
    return (lo + hi) / 2


TARGETS = [("q4_run_rate_flat", 4.0 * S4), ("frame_end", PATHS["frame_end"]["revenue"]["2027"]),
           ("frame_rate", PATHS["frame_rate"]["revenue"]["2027"]), ("lead_ai_p10", PATHS["lead_ai_p10"]["revenue"]["2027"]),
           ("lead", PATHS["lead"]["revenue"]["2027"]), ("lead_ai_p90", PATHS["lead_ai_p90"]["revenue"]["2027"]),
           ("same_year", PATHS["same_year"]["revenue"]["2027"])]
RULE = {}
for name, tgt in TARGETS:
    q = solve_q(tgt)
    RULE[name] = {"cy2027_sales_b": tgt, "q_growth": q, "over_2026": tgt / R26}

# ------------------------------------------------------------------ checks
checks = []


def check(name, ok, detail):
    checks.append({"check": name, "ok": bool(ok), "detail": detail})


Q3 = CO["q3_2026"]
check("the rent model's Vertiv run rate is 4 x the Q3 2026 sales", abs(RUN_RATE - 4 * Q3["sales_b"]) < 0.01,
      [RUN_RATE, Q3["sales_b"]])
check("the run rate / the run-rate factor is the 2026 guide midpoint", abs(RUN_RATE / RRF - R26) < 0.02,
      [r(RUN_RATE / RRF, 3), R26])
check("the rent model's margin now (P50) is the Q3 2026 adjusted operating margin", abs(M_NOW - Q3["adj_operating_margin"]) < 1e-9,
      [M_NOW, Q3["adj_operating_margin"]])
check("WP74: the cooling link leads the power build by half a year", abs(LEAD - 0.5) < 1e-9, LEAD)
RATIO_VOL = {y: VOLIDX[y] / VOL_BASE[y] for y in YS}
check("the link's reported volume index / (1 + a x (D - 1)) is the same in every year (the WP72 restatement), "
      "so the driver recomputed here is the rent model's", max(RATIO_VOL.values()) - min(RATIO_VOL.values()) < 0.01,
      {y: r(v_, 4) for y, v_ in RATIO_VOL.items()})
check("WP74 numbers: the lead path's 2027 sales are 1.31x the 2026 average and the same-year path's 1.59x",
      abs(PATHS["lead"]["revenue"]["2027"] / R26 - 1.31) < 0.01 and abs(PATHS["same_year"]["revenue"]["2027"] / R26 - 1.59) < 0.01,
      [r(PATHS["lead"]["revenue"]["2027"] / R26, 4), r(PATHS["same_year"]["revenue"]["2027"] / R26, 4)])
check("the Q4 2026 guide midpoint x4 is about 1.2x the 2026 average", abs(4 * S4 / R26 - 1.2) < 0.01, r(4 * S4 / R26, 4))
same_p = all(WORLDS[i]["power_ai_p50_gw"] == WORLDS[ids[0]]["power_ai_p50_gw"] and
             WORLDS[i]["by_link_p50_b"]["cooling_electrical"] == WORLDS[ids[0]]["by_link_p50_b"]["cooling_electrical"]
             for ids in GROUPS.values() for i in ids)
check("the two money worlds of each power case share one power path and one cooling rent path", same_p,
      {k_: v_ for k_, v_ in GROUPS.items()})
check("the worlds' probabilities sum to 1", abs(sum(W_PROB.values()) - 1) < 1e-9, r(sum(W_PROB.values()), 6))
check("our EPS formula on the FY2026 guide midpoint is within 3% of the guide's adjusted EPS midpoint",
      abs(EPS_GUIDE_CHECK / EPS26 - 1) < 0.03, [r(EPS_GUIDE_CHECK, 3), EPS26])
check("the frame's 2030 end point is 2025 sales x 1.21^5", abs(PATHS["frame_end"]["revenue"]["2030"] - END_2030) < 1e-9,
      r(END_2030, 3))
check("value is linear in k", all(abs(value(pid, 0.5, HURDLE, G_MID) - (RAW["paths"][pid]["value_k0_b"] + RAW["paths"][pid]["value_k1_b"]) / 2) < 1e-6
                                 for pid in PATHS), "")
check("the value at the solved k equals the market value",
      all(abs(value(pid, RAW["paths"][pid]["k_at_hurdle"], HURDLE, G_MID) - M) < 1e-6 for pid in PATHS), "")
check("the return at the solved k equals the cost of equity used to solve it",
      abs(irr("lead", RAW["paths"]["lead"]["k_at_hurdle"]) - HURDLE) < 1e-6, "")
check("the return is higher at k = 1 than at k = 0 on every path (the 2030 excess margin is positive)",
      all(RAW["paths"][pid]["irr_k1"] is not None and RAW["paths"][pid]["irr_k0"] is not None
          and RAW["paths"][pid]["irr_k1"] > RAW["paths"][pid]["irr_k0"] for pid in PATHS), "")
check("the parts of the price add up to the market value", abs(sum(PARTS.values()) - M) < 1e-6, r(sum(PARTS.values()), 3))
check("growth below the cost of equity on the whole grid", max(GROWTHS) < min(RATES), [max(GROWTHS), min(RATES)])
check("the reading rule's growth solves calendar 2027 for each target",
      all(abs(cy2027(RULE[n_]["q_growth"]) - RULE[n_]["cy2027_sales_b"]) < 1e-6 for n_ in RULE), "")
check("the growth the price needs solves the market value at k = 1",
      all(v_ is None or abs(value_p(path({str(y): R26 * (1.0 + v_) ** (y - 2026) for y in YEARS}, "", kind,
                                         MULT if kind == "rent" else None, FRAME_M if kind == "frame" else None),
                                    1.0, HURDLE, G_MID) - M) < 1e-6
          for kind, v_ in (("frame", NEED["frame_margin"]), ("rent", NEED["rent_margin"]))), "")
check("the bridge ends at the frame's end point, whose k at 10% is about 1 (the price)",
      abs(RAW["paths"]["frame_end"]["k_at_hurdle"] - 1.0) < 0.25, r(RAW["paths"]["frame_end"]["k_at_hurdle"], 3))
check("the global chip build grows less than the US power build from 2026 to 2030 (so it does not lift the link path)",
      P_CG[2030] < P_BASE[2030], [r(P_CG[2030], 4), r(P_BASE[2030], 4)])
check("in a world where power is slow the link stays tighter, so its multiplier is at least the base's from 2029",
      all(PATHS["w_slow"]["mult"][y] >= MULT[y] - 0.02 for y in ("2029", "2030")),
      {y: r(PATHS["w_slow"]["mult"][y], 3) for y in YS})
# WP78: entry levels. The value per share at the hurdle (10% a year) on each path, from the values at the hurdle above:
# k = 0 (no rent after 2030) and k = 1 (the 2030 rent kept for good). A buyer at or below the k = 0 level earns at least
# 10% a year on the path with no rent after it; above the k = 1 level, less than 10% even with the rent kept. The levels
# do not depend on the share price.
LEVELS = {pid: {k_: RAW["paths"][pid]["value_%s_b" % k_] * 1000.0 / SHARES for k_ in ("k0", "k1")} for pid in PATHS}
LEVEL_W = {k_: sum(W_PROB[key] * LEVELS[key][k_] for key in W_PROB) for k_ in ("k0", "k1")}
LEVEL_WORST = min(W_PROB, key=lambda key: LEVELS[key]["k0"])
check("WP78: the price is at or below a path's level exactly when the return on that path is at or above the hurdle",
      all((PRICE <= LEVELS[pid][k_]) == (RAW["paths"][pid]["irr_" + k_] is not None and RAW["paths"][pid]["irr_" + k_] >= HURDLE)
          for pid in PATHS for k_ in ("k0", "k1")),
      {pid: [r(LEVELS[pid]["k0"], 2), r(LEVELS[pid]["k1"], 2)] for pid in PATHS})
# WP79: the hurdle band. The value per share on the link path (P50) at hurdles of 8-12% a year, with k = 0 and
# k = 1, the same construction as the levels at 10% above. The price is at or below the level at hurdle h exactly
# when the return is at or above h, so the group at each hurdle follows from the two returns. The levels fall as the
# hurdle rises.
HBAND = (0.08, 0.09, 0.10, 0.11, 0.12)
HB_PATH = "lead"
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
def opt(x, n):
    return None if x is None else r(x, n)


def pr_path(pid):
    rp = RAW["paths"][pid]
    return {"label": rp["label"], "revenue_b": {y: r(v, 2) for y, v in rp["revenue"].items()},
            "margin": {y: r(v, 4) for y, v in rp["margin"].items()},
            "excess_margin": {y: r(v, 4) for y, v in rp["excess"].items()},
            "rent_b": {y: r(v, 2) for y, v in rp["rent_b"].items()},
            "op_income_b": {y: r(v, 2) for y, v in rp["op_income_b"].items()},
            "growth_2027": r(rp["growth_2027"], 4), "growth_2030": r(rp["growth_2030"], 4),
            "irr_k0": opt(rp["irr_k0"], 4), "irr_k1": opt(rp["irr_k1"], 4),
            "k_at_hurdle": r(rp["k_at_hurdle"], 3), "k_reading": k_reading(rp["k_at_hurdle"]),
            "value_k0_b": r(rp["value_k0_b"], 1), "value_k1_b": r(rp["value_k1_b"], 1),
            "value_normal_b": r(rp["value_normal_b"], 1), "value_k0_per_share": r(rp["value_k0_per_share"], 1),
            "value_k1_per_share": r(rp["value_k1_per_share"], 1), "steady_margin": r(rp["steady_margin"], 4),
            "eps": {y: r(v, 3) for y, v in EPS[pid].items()}}


def show():
    """The numbers that the doc and the summary report show, rounded half-up once from the raw values to the places
    shown. Readers format these and never round the JSON numbers again."""
    P_ = RAW["paths"]
    return {
        "price": PRICE, "market_value_b": r(M, 0), "net_cash_b": r(NET_CASH, 2), "stub_cash_b": r(RAW["stub_cash_b"], 2),
        "r26_b": r(R26, 2), "high_close": CO["high_close_12m"]["value"], "fall_from_high_pct": r(100 * (1 - PRICE / CO["high_close_12m"]["value"]), 0),
        "irr_pct": {pid: {"k0": None if P_[pid]["irr_k0"] is None else r(100 * P_[pid]["irr_k0"], 1),
                          "k1": None if P_[pid]["irr_k1"] is None else r(100 * P_[pid]["irr_k1"], 1)} for pid in PATHS},
        "worlds_weighted_irr_pct": {"k0": r(100 * W_MEAN["irr_k0"], 1), "k1": r(100 * W_MEAN["irr_k1"], 1)},
        "k_at_10pct": {pid: r(P_[pid]["k_at_hurdle"], 2) for pid in PATHS},
        "levels": {pid: {k_: r(v_, 0) for k_, v_ in LEVELS[pid].items()} for pid in PATHS},
        "levels_worlds_weighted": {k_: r(v_, 0) for k_, v_ in LEVEL_W.items()},
        "levels_by_hurdle": {h_: {k_: r(v_, 0) for k_, v_ in d_.items()} for h_, d_ in HB_LEVELS.items()},
        "k_reading": {pid: k_reading(P_[pid]["k_at_hurdle"]) for pid in PATHS},
        "steady_margin_pct": {pid: r(100 * P_[pid]["steady_margin"], 0) for pid in PATHS},
        "margin_pct": {pid: {y: r(100 * P_[pid]["margin"][y], 1) for y in YS} for pid in PATHS},
        "revenue_b": {pid: {y: r(P_[pid]["revenue"][y], 1) for y in YS} for pid in PATHS},
        "revenue_b0": {pid: {y: r(P_[pid]["revenue"][y], 0) for y in YS} for pid in PATHS},
        "growth_2027_pct": {pid: r(100 * P_[pid]["growth_2027"], 0) for pid in PATHS},
        "growth_2030_pct": {pid: r(100 * P_[pid]["growth_2030"], 0) for pid in PATHS},
        "value_per_share": {pid: {"k0": r(P_[pid]["value_k0_per_share"], 0), "k1": r(P_[pid]["value_k1_per_share"], 0)} for pid in PATHS},
        "parts_b": {k_: r(v_, 0) for k_, v_ in PARTS.items()},
        "bridge_per_share": {k_: r(v_, 0) for k_, v_ in BRIDGE_PS.items()},
        "parts_pct": {k_: r(100 * v_ / M, 0) for k_, v_ in PARTS.items()},
        "need_growth_pct": {k_: (None if v_ is None else r(100 * v_, 1)) for k_, v_ in NEED.items()},
        "need_2030_sales_b": {k_: r(v_, 1) for k_, v_ in NEED_2030.items()},
        "need_growth_by_rate_pct": {k_: (None if v_ is None else r(100 * v_, 1)) for k_, v_ in NEED_GRID.items()},
        "eps": {pid: {y: r(EPS[pid][y], 2) for y in YS} for pid in ("lead", "same_year", "frame_rate", "frame_end", "lead_ai_p10", "lead_ai_p90")},
        "eps_2026_guide": EPS26, "eps_2026_formula": r(EPS_GUIDE_CHECK, 2),
        "pe": {k_: r(v_, 1) for k_, v_ in PE.items()},
        "street_avg_target": ST["avg_target"], "street_n": ST["n"],
        "grid_k": [r(GRID["k_min"], 2), r(GRID["k_max"], 2)], "grid_k_median": r(GRID["k_median"], 2),
        "grid_share_k_le_1_pct": r(100 * GRID["share_k_at_or_below_1"], 0),
        "grid_share_k_le_2_pct": r(100 * GRID["share_k_at_or_below_2"], 0),
        "grid_irr_k0_pct": None if GRID["irr_k0"] is None else [r(100 * GRID["irr_k0"][0], 1), r(100 * GRID["irr_k0"][1], 1)],
        "grid_irr_k1_pct": None if GRID["irr_k1"] is None else [r(100 * GRID["irr_k1"][0], 1), r(100 * GRID["irr_k1"][1], 1)],
        "normal_k": {n_: r(v_["k"], 2) for n_, v_ in NORMAL_SENS.items()},
        "rule_2027_sales_b": {n_: r(v_["cy2027_sales_b"], 1) for n_, v_ in RULE.items()},
        "rule_q_growth_pct": {n_: r(100 * (v_["q_growth"] - 1), 1) for n_, v_ in RULE.items()},
        "rule_over_2026": {n_: r(v_["over_2026"], 2) for n_, v_ in RULE.items()},
        "world_prob_pct": {k_: r(100 * v_, 1) for k_, v_ in W_PROB.items()},
        "m_now_pct": r(100 * M_NOW, 1), "normal_pct": r(100 * NORMAL, 0),
        "frame_end_2030_b": r(END_2030, 1),
    }


DISPLAY = show()
DISPLAY["_about"] = "Rounded half-up once from the raw values, to the places that the doc and the summary report show."
OUT = {
    "_about": "WP75: what Vertiv's share price pays for, against the rent model's cooling-gear link (with the half-year "
              "lead of WP74) and Vertiv's own long-range frame. Every number here is E (computed); inputs carry their own "
              "labels in vrt_street.json.",
    "as_of": S["as_of"], "valuation_date": S["valuation_date"],
    "valuation": {"cost_of_equity": RATES, "growth": GROWTHS, "tax_rate": TAX, "cash_conversion": CONVS, "hurdle": HURDLE,
                  "price_band": BAND, "fade_years": FADE, "basis": V["basis"]},
    "company": {"price": PRICE, "price_date": CO["price"]["date"], "shares_m": SHARES, "market_value_b": r(M, 1),
                "net_cash_b": r(NET_CASH, 2), "net_interest_b": r(NET_INT, 4), "stub_cash_b": r(RAW["stub_cash_b"], 3),
                "sales_2026_guide_mid_b": R26, "margin_2026_guide_mid": M26, "eps_2026_guide_mid": EPS26,
                "q4_2026_guide_mid_b": S4},
    "rent_model": {"run_rate_b": RUN_RATE, "run_rate_over_2026": RRF, "margin_now": PART["margin_now"],
                   "normal": NORMALS, "ai_share": AIS, "lead_years": LEAD, "reported_multiplier_p50": MULT,
                   "rent_path_p50_b": RENT_B, "volume_index_p50": VOLIDX, "state_used": L_OUT["state_used"],
                   "power_build_base": {str(y): r(v_, 5) for y, v_ in P_BASE.items()},
                   "driver_lead_base": {str(y): r(d_lead(P_BASE, y), 5) for y in YEARS},
                   "driver_same_year_base": {str(y): r(P_BASE[y], 5) for y in YEARS},
                   "world_power_build": {k_: {str(y): r(v_, 4) for y, v_ in p_.items()} for k_, p_ in W_P.items()},
                   "world_multiplier_ratio": {k_: {y: r(v_, 4) for y, v_ in p_.items()} for k_, p_ in W_RATIO.items()},
                   "world_groups": GROUPS, "world_prob": {k_: r(v_, 4) for k_, v_ in W_PROB.items()}},
    "frame": {"growth": FG, "sales_2025_b": R25, "end_2030_b": r(END_2030, 3), "step_end": r(STEP_END, 5),
              "margin": {y: r(v_, 4) for y, v_ in FRAME_M.items()}, "basis": FR["basis"]},
    "paths": {pid: pr_path(pid) for pid in PATHS},
    "worlds_irr": {key: {"p_world": r(v_["p_world"], 4), "irr_k0": r(v_["irr_k0"], 4), "irr_k1": r(v_["irr_k1"], 4)}
                   for key, v_ in WORLD_IRR.items()},
    "worlds_weighted_irr": {k_: r(v_, 4) for k_, v_ in W_MEAN.items()},
    "levels_at_hurdle": {"_about": "WP78: the value per share at the hurdle (10%) on each path, with k = 0 and k = 1, and its "
                                   "probability-weighted mean over the worlds: the price at or below which a buyer earns at "
                                   "least 10% a year on that path. It does not depend on the price. E.",
                         "per_share": {pid: {k_: r(v_, 4) for k_, v_ in LEVELS[pid].items()} for pid in PATHS},
                         "worlds_weighted": {k_: r(v_, 4) for k_, v_ in LEVEL_W.items()}, "worst_world_k0": LEVEL_WORST},
    "levels_by_hurdle": {"_about": "WP79: the value per share on the link path (P50) at hurdles of 8-12% a year, with k = 0 "
                                   "and k = 1: the price at or below which a buyer earns at least that hurdle a year on "
                                   "it. It does not depend on the price. E.",
                         "path": HB_PATH,
                         "per_share": {h_: {k_: r(v_, 4) for k_, v_ in d_.items()} for h_, d_ in HB_LEVELS.items()}},
    "parts_of_price_b": {k_: r(v_, 1) for k_, v_ in PARTS.items()},
    "bridge_k1_b": {k_: r(v_, 1) for k_, v_ in BRIDGE.items()},
    "bridge_k1_per_share": {k_: r(v_, 1) for k_, v_ in BRIDGE_PS.items()},
    "growth_needed_k1": {k_: opt(v_, 4) for k_, v_ in NEED.items()},
    "growth_needed_k1_2030_sales_b": {k_: r(v_, 2) for k_, v_ in NEED_2030.items()},
    "growth_needed_k1_by_rate": {k_: opt(v_, 4) for k_, v_ in NEED_GRID.items()},
    "eps_2026_formula_check": r(EPS_GUIDE_CHECK, 3),
    "pe": {k_: r(v_, 2) for k_, v_ in PE.items()},
    "street": ST,
    "grid_lead": {k_: (r(v_, 4) if isinstance(v_, float) else (v_ if not isinstance(v_, list) else [r(x, 4) for x in v_]))
                  for k_, v_ in GRID.items()},
    "shares_sensitivity": {s_: {k_: opt(v_, 4) for k_, v_ in row.items()} for s_, row in SHARES_SENS.items()},
    "normal_sensitivity": {n_: {k_: opt(v_, 4) for k_, v_ in row.items()} for n_, row in NORMAL_SENS.items()},
    "reading_rule": {"rows": {n_: {k_: r(v_, 4) for k_, v_ in row.items()} for n_, row in RULE.items()},
                     "q4_2026_guide_mid_b": S4, "basis": S["reading_rule"]["basis"]},
    "signals": S["signals"], "display": DISPLAY, "checks": checks, "checks_failed": failed,
}
os.makedirs(os.path.join(ROOT, "supply/power_street/out"), exist_ok=True)
with open(os.path.join(ROOT, "supply/power_street/out/vrt_check.json"), "w", encoding="utf-8") as f:
    json.dump(OUT, f, indent=1, ensure_ascii=False)


# ------------------------------------------------------------------ markdown summary
def ip(x, n=1):
    return "n/a" if x is None else pct(x, n)


def b(x, n=0):
    return "$" + "{:,}".format(Decimal(hu(x, n))) + "B"


P_ = RAW["paths"]
L = ["# Vertiv: what the share price pays for, against the rent model's cooling-gear link (as of %s)" % S["as_of"], "",
     "Inputs: supply/power_street/inputs/vrt_street.json (labels F2, E there); every number computed here is E. "
     "Source: supply/power_street/vrt_check.py. Numbers here are rounded half-up once, from the raw values.", "",
     "Price $%s (%s), %s million shares (E): market value %s; net cash %s at 30 September 2026; the cash of Q4 2026 %s "
     "(E). k = the share of the 2030 excess margin (margin less the normal %s) that lasts after 2030; k = 0: the margin "
     "returns to normal; k = 1: the 2030 margin is kept for good. After 2030 sales growth fades to g over %d years. "
     "Central: cost of equity %s, growth %s, tax %s, cash conversion %s." % (
         hu(PRICE, 2), CO["price"]["date"], "{:,}".format(int(SHARES)), b(M), b(NET_CASH, 2), b(RAW["stub_cash_b"], 2),
         pct(NORMAL, 0), FADE, pct(R_MID, 0), pct(G_MID, 0), pct(TAX, 0), hu(C_MID, 2)), "",
     "## Result (E)", "",
     "- On the rent model's link path (half-year lead) the price pays for k = %s at a %s cost of equity (%s): a steady "
     "margin after 2030 of %s, against %s in 2030 on the path. The return at today's price: %s if the margin returns "
     "to normal after 2030, %s if the 2030 margin is kept for good." % (
         hu(P_["lead"]["k_at_hurdle"], 2), pct(HURDLE, 0), k_reading(P_["lead"]["k_at_hurdle"]),
         pct(P_["lead"]["steady_margin"], 0), pct(P_["lead"]["margin"]["2030"], 0), ip(P_["lead"]["irr_k0"]),
         ip(P_["lead"]["irr_k1"])),
     "- On Vertiv's frame (21%% a year from 2026, margin to 27%% in 2030): k = %s; returns %s and %s. On the frame's "
     "end point ($%sB in 2030): k = %s; returns %s and %s." % (
         hu(P_["frame_rate"]["k_at_hurdle"], 2), ip(P_["frame_rate"]["irr_k0"]), ip(P_["frame_rate"]["irr_k1"]),
         hu(END_2030, 1), hu(P_["frame_end"]["k_at_hurdle"], 2), ip(P_["frame_end"]["irr_k0"]), ip(P_["frame_end"]["irr_k1"])),
     "- The growth the price needs at k = 1 (cost of equity %s): %s a year from 2026 on Vertiv's margin frame (2030 "
     "sales %s), %s on the rent model's margin path (2030 sales %s)." % (
         pct(HURDLE, 0), ip(NEED["frame_margin"]), b(NEED_2030["frame_margin"], 1), ip(NEED["rent_margin"]),
         b(NEED_2030["rent_margin"], 1)),
     "- Entry levels at %s (WP78; the value per share at the hurdle, which does not depend on the price): %s with no "
     "rent after 2030 on the link path (%s weighted over the two power paths; %s on the lower one) and %s with the "
     "2030 margin kept for good. A buyer at or below a level earns at least %s a year on it." % (
         pct(HURDLE, 0), usd(LEVELS["lead"]["k0"]), usd(LEVEL_W["k0"]), usd(LEVELS[LEVEL_WORST]["k0"]),
         usd(LEVELS["lead"]["k1"]), pct(HURDLE, 0)),
     "- Entry levels by hurdle (WP79; the link path, k = 0 / k = 1): %s." % "; ".join(
         "%s %s / %s" % (pct(float(h_), 0), usd(d_["k0"]), usd(d_["k1"])) for h_, d_ in HB_LEVELS.items()),
     "- Parts of the %s price on the link path at %s: the normal business (a %s margin in every year) %s (%s); the "
     "excess margin of 2027-2030 %s (%s); the excess margin after 2030 that the price pays for %s (%s)." % (
         b(M), pct(HURDLE, 0), pct(NORMAL, 0), b(PARTS["normal_business_b"]), pct(PARTS["normal_business_b"] / M, 0),
         b(PARTS["rent_2027_2030_b"]), pct(PARTS["rent_2027_2030_b"] / M, 0), b(PARTS["rent_after_2030_priced_b"]),
         pct(PARTS["rent_after_2030_priced_b"] / M, 0)),
     "- Bridge at k = 1 (a share): the link path $%s; with Vertiv's margin frame on the same sales $%s; with the frame's "
     "end-point sales $%s; the price $%s." % (hu(BRIDGE_PS["link_path"], 0), hu(BRIDGE_PS["margin_to_frame"], 0),
                                             hu(BRIDGE_PS["sales_to_frame_end"], 0), hu(BRIDGE_PS["price"], 0)),
     "- EPS and P/E at $%s: %sx the FY2026 guide's adjusted EPS ($%s); %sx our 2027 EPS on the link path ($%s) and %sx "
     "in 2028 ($%s); %sx the frame's 2027 EPS ($%s)." % (
         hu(PRICE, 2), hu(PE["guide_2026"], 1), hu(EPS26, 2), hu(PE["lead_2027"], 1), hu(EPS["lead"]["2027"], 2),
         hu(PE["lead_2028"], 1), hu(EPS["lead"]["2028"], 2), hu(PE["frame_rate_2027"], 1), hu(EPS["frame_rate"]["2027"], 2)),
     "- Weighted over the worlds (power arrives %s, power is slow %s): %s (k = 0) and %s (k = 1)." % (
         pct(W_PROB["w_arrives"], 1), pct(W_PROB["w_slow"], 1), ip(W_MEAN["irr_k0"]), ip(W_MEAN["irr_k1"])),
     "- Reading rule: a 2027 sales guide (February 2027) of about %s tracks the link path (%s growth a quarter from "
     "Q4 2026); about %s (the Q4 run rate held flat, which is also the frame's 21%%) is below it; %s or more points to "
     "the same-year path, which WP74 replaced." % (
         b(RULE["lead"]["cy2027_sales_b"], 1), pct(RULE["lead"]["q_growth"] - 1, 1),
         b(RULE["q4_run_rate_flat"]["cy2027_sales_b"], 1), b(RULE["same_year"]["cy2027_sales_b"], 1)), "",
     "## Paths (sales $B and adjusted operating margin)", "",
     "| Path | 2027 | 2028 | 2029 | 2030 | Growth 2030 | Return k = 0 | Return k = 1 | k at %s | Value a share, k = 0 / 1 |" % pct(HURDLE, 0),
     "|---|---|---|---|---|---|---|---|---|---|"]
for pid in ORDER:
    rp = P_[pid]
    L.append("| %s | %s | %s | %s | %s | %s | %s | %s | %s | $%s / $%s |" % (
        rp["label"], *["%s (%s)" % (hu(rp["revenue"][y], 1), pct(rp["margin"][y], 1)) for y in YS],
        pct(rp["growth_2030"], 0), ip(rp["irr_k0"]), ip(rp["irr_k1"]), hu(rp["k_at_hurdle"], 2),
        hu(rp["value_k0_per_share"], 0), hu(rp["value_k1_per_share"], 0)))
L += ["", "Rent model (P50): margin now %s, normal %s (%s-%s); reported multiplier %s; lead %s years; AI share %s." % (
    pct(M_NOW, 1), pct(NORMAL, 0), pct(NORMALS[0], 0), pct(NORMALS[2], 0),
    ", ".join("%s %s" % (y, MULT[y]) for y in YS), LEAD, " / ".join(pct(a, 0) for a in AIS)),
      "", "Worlds: the power build against the base's 2026: %s. Multiplier against the base: %s." % (
          "; ".join("%s %s" % (k_, ", ".join("%d %s" % (y, hu(v_, 2)) for y, v_ in sorted(p_.items()))) for k_, p_ in W_P.items()),
          "; ".join("%s %s" % (k_, ", ".join("%s %s" % (y, hu(v_, 2)) for y, v_ in p_.items())) for k_, p_ in W_RATIO.items())), "",
      "## Grid (link path)", "",
      "%d points (cost of equity %s; growth %s; normal margin %s; cash conversion %s; price +/-%s): k from %s to %s "
      "(median %s); share of points with k <= 1: %s; with k <= 2: %s. Returns (%d points, no cost of equity): k = 0 %s; "
      "k = 1 %s." % (
          GRID["points"], " / ".join(pct(x, 0) for x in RATES), " / ".join(pct(x, 0) for x in GROWTHS),
          " / ".join(pct(x, 0) for x in NORMALS), " / ".join(hu(x, 2) for x in CONVS), pct(BAND, 0),
          hu(GRID["k_min"], 2), hu(GRID["k_max"], 2), hu(GRID["k_median"], 2), pct(GRID["share_k_at_or_below_1"], 0),
          pct(GRID["share_k_at_or_below_2"], 0), GRID["irr_points"],
          "n/a" if GRID["irr_k0"] is None else "%s to %s" % (ip(GRID["irr_k0"][0]), ip(GRID["irr_k0"][1])),
          "n/a" if GRID["irr_k1"] is None else "%s to %s" % (ip(GRID["irr_k1"][0]), ip(GRID["irr_k1"][1]))), "",
      "Normal margin: %s." % "; ".join("%s: k %s, steady margin %s, return %s (k = 0) to %s (k = 1)" % (
          pct(row["normal"], 0), hu(row["k"], 2), pct(row["steady_margin"], 0), ip(row["irr_k0"]), ip(row["irr_k1"]))
          for row in NORMAL_SENS.values()),
      "", "Share count: %s." % "; ".join("%s million: k %s, return at k = 1 %s" % (
          "{:,}".format(int(s_)), hu(row["k"], 2), ip(row["irr_k1"])) for s_, row in SHARES_SENS.items()),
      "", "Growth the price needs at k = 1, by cost of equity: %s." % "; ".join(
          "%s margin at %s: %s" % (k_.split("_")[0], pct(float(k_.split("_")[1]), 0), ip(v_)) for k_, v_ in NEED_GRID.items()), "",
      "## Reading rule: the 2027 sales guide (February 2027)", "", S["reading_rule"]["basis"], "",
      "| Path | Calendar-2027 sales | Over the 2026 average | Growth a quarter from Q4 2026 |", "|---|---|---|---|"]
for n_, row in RULE.items():
    L.append("| %s | %s | %sx | %s |" % (n_, b(row["cy2027_sales_b"], 1), hu(row["over_2026"], 2), pct(row["q_growth"] - 1, 1)))
L += ["", "## Signals", "", "| Signal | Label | Reading |", "|---|---|---|"]
for sg in S["signals"]:
    L.append("| %s | %s | %s |" % (sg["what"], sg["label"], sg["reading"]))
L += ["", "## Limits", "",
      "- The rent model's link volume follows the US power build only: it holds content per GW flat, holds Vertiv's "
      "sales outside AI data centers flat, and does not count sales outside the US on their own path. A rise in "
      "liquid-cooling content per GW, or faster growth abroad, would lift Vertiv above the link path (E).",
      "- The margin path is the rent model's P50 for the link; Vertiv's own frame has the margin rising to 27%.",
      "- The price is an estimate from a move reported for 16 December; the share count is our estimate (380-395M).",
      "- The fade after 2030 is ours (E).",
      "- No citable 2027 EPS consensus is in hand, so the check reads the price against paths, not the Street's EPS.", "",
      "Checks failed: %d" % len(failed)]
with open(os.path.join(ROOT, "supply/power_street/out/vrt_check.md"), "w", encoding="utf-8") as f:
    f.write("\n".join(L) + "\n")

print("mv", r(M, 1), "| net cash", r(NET_CASH, 2), "| stub", r(RAW["stub_cash_b"], 3), "| net int", r(NET_INT, 4),
      "| R26", R26, "| eps26 formula", r(EPS_GUIDE_CHECK, 3))
for pid in ORDER:
    rp = P_[pid]
    print(pid, "| rev", {y: r(v, 2) for y, v in rp["revenue"].items()}, "| margin", {y: r(v, 4) for y, v in rp["margin"].items()},
          "| g30", r(rp["growth_2030"], 4))
    print("   irr k0", opt(rp["irr_k0"], 4), "k1", opt(rp["irr_k1"], 4), "| k*", r(rp["k_at_hurdle"], 3),
          "| v0", r(rp["value_k0_b"], 1), "v1", r(rp["value_k1_b"], 1), "vnorm", r(rp["value_normal_b"], 1),
          "| per share", r(rp["value_k0_per_share"], 1), r(rp["value_k1_per_share"], 1), "| steady", r(rp["steady_margin"], 4))
print("parts", {k_: r(v_, 1) for k_, v_ in PARTS.items()})
print("bridge", {k_: r(v_, 1) for k_, v_ in BRIDGE.items()}, {k_: r(v_, 1) for k_, v_ in BRIDGE_PS.items()})
print("need", {k_: opt(v_, 4) for k_, v_ in NEED.items()}, {k_: r(v_, 2) for k_, v_ in NEED_2030.items()})
print("need by rate", {k_: opt(v_, 4) for k_, v_ in NEED_GRID.items()})
print("eps", {pid: {y: r(v_, 2) for y, v_ in EPS[pid].items()} for pid in ("lead", "frame_rate", "same_year")})
print("pe", {k_: r(v_, 2) for k_, v_ in PE.items()})
print("grid", {k_: (r(v_, 4) if isinstance(v_, float) else v_) for k_, v_ in GRID.items()})
print("normal", {n_: {k_: opt(v_, 4) for k_, v_ in row.items()} for n_, row in NORMAL_SENS.items()})
print("shares", {s_: {k_: opt(v_, 4) for k_, v_ in row.items()} for s_, row in SHARES_SENS.items()})
print("worlds", {k_: (r(v_["irr_k0"], 4), r(v_["irr_k1"], 4)) for k_, v_ in WORLD_IRR.items()}, "| mean", {k_: r(v_, 4) for k_, v_ in W_MEAN.items()},
      "| ratio", {k_: {y: r(v_, 3) for y, v_ in p_.items()} for k_, p_ in W_RATIO.items()})
print("rule", {n_: {k_: r(v_, 4) for k_, v_ in row.items()} for n_, row in RULE.items()})
print("checks failed %d" % len(failed), failed)
