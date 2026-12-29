#!/usr/bin/env python3
"""
WP70 (2026-12-19): the owners of PJM power plants. What the share prices of Constellation, Vistra, Talen and NRG pay
for, against the rent model's PJM capacity path (the generation_owners link).

Question: the rent model counts the PJM capacity payments above the pre-2025 level as rent (P50 $11.5B a year, plus
$1.2B from nuclear contracts). The price collar holds the capacity price at the cap until 31 May 2030 (the end of the
2029/30 delivery year); after that the price is open (the rent model's 2030 multiplier: 0.5 / 0.9 / 1.5 at P10 / P50 /
P90). How much of the capacity rent after the collar does each share price pay for, and what return does a buyer at
today's price earn on each path?

Method
  1. Capacity rent of each company = cleared MW (2028/29 auction, UCAP; for Vistra plus the PJM plants of Cogentrix)
     x (price - normal) x days, by delivery year: 2026/27 $329.17, 2027/28 $333.44, 2028/29 $325.00, 2029/30 at the cap
     until the result of 22 December 2026 (S). Normal = the rent model's mid ($95). After the collar (from 1 June 2030)
     the price = normal + k x (cap - normal).
  2. Cash flow to shareholders = the company's own free-cash-flow guide (2027 for all; 2028-2029 for Constellation and
     Talen; a straight line between guided years); the cash flow without rent = the guide less the after-tax capacity
     rent in it (the guides assume the cap for 2029/30); years after the last guide grow at g. Value = 2027-2030 cash
     flow with each year's rent (in 2030, k x the rent after 31 May), then a perpetuity from 2031 on (the cash flow
     without rent + k x the full-year rent at the cap) growing at g; mid-year discounting from the valuation date;
     tax 25%. Talen: the capacity cash it sold on 1 October 2026 is a claim ahead of the shares.
  3. Readings: (a) the return (IRR) at today's price for each k: 0, the rent model's 2030 P10 / P50 / P90 held for good,
     1, and the k of PJM's own uncapped simulation (the newest delivery year simulated: 2029/30 since WP144); (b)
     the k that the price pays for at a 10% cost of
     equity, and the steady capacity price that k means; (c) the value at stake after the collar (k = 1 less k = 0) as
     a share of the market value, and the value of each $10/MW-day of steady price after the collar.
  4. Grid: cost of equity x growth x price x the cleared-MW basis (Vistra) x the sold capacity cash (Talen).
  5. Reading rule for the 2029/30 auction result (22 December 2026): the lock effect (rent for June 2029-May 2030) and
     the signal effect (k after the collar scaled to where the price clears between normal and the cap).
  6. Private-market cross-check: 2026 prices per kW for PJM gas plants and for fleets partly or wholly outside PJM,
     against the capacity rent per kW.
  7. WP144 (2026-12-28), PJM's detailed report on the 2029/30 auction: the capacity that utilities hold in their own
     plans (FRR) above their obligation, the bridge of the shortfall, the price without the collar by year, the local
     balance by area, the load-adjustment adder against the forecast's Table B-9b, the four companies' 2029/30
     cleared MW, the price of Talen's seven-year capacity agreement, and the returns on the 2029/30 MW basis (a
     sensitivity: the central case keeps the 2028/29 basis).

Labels: inputs carry their own labels in ipp_street.json (F, F2, E, S); every number computed here is E.
Reads: supply/power_street/inputs/ipp_street.json; supply/rent/inputs/rent_inputs.json;
supply/rent/out/rent_balance.json; gov/out/pjm_b9b.json (WP144).
Writes: supply/power_street/out/ipp_check.json and supply/power_street/out/ipp_check.md.
Run from ai-power-vs-chips/:  python3 -I supply/power_street/ipp_check.py
"""
import itertools
import json
import os
import statistics
from datetime import date, timedelta
from decimal import Decimal, ROUND_HALF_UP
import os as _os, sys as _sys  # noqa: E401  WP109: one rounding rule for every script
_sys.path.insert(0, _os.path.join(_os.path.dirname(_os.path.abspath(__file__)), "..", "..", "lib"))
from hround import hround, hq  # noqa: E402  (lib/hround.py: round half-up on a tie, as the doc does)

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


S = J("supply/power_street/inputs/ipp_street.json")
RI = J("supply/rent/inputs/rent_inputs.json")
RB = J("supply/rent/out/rent_balance.json")

VAL = date.fromisoformat(S["valuation_date"])
V = S["valuation"]
RATES, GROWTHS, TAX, BAND = V["cost_of_equity"], V["growth"], V["tax_rate"], V["price_band"]
R_MID, G_MID = RATES[1], GROWTHS[1]
HURDLE = R_MID
P = S["pjm"]
CAP, FLOOR = P["cap"], P["floor"]
COLLAR_END = date.fromisoformat(P["collar_end"])
DYS = P["delivery_years"]
YEARS = (2027, 2028, 2029, 2030)

GO_IN = next(x for x in RI["links"] if x["id"] == "generation_owners")
GO_OUT = next(x for x in RB["rent_links"] if x["id"] == "generation_owners")
CAP_PART = next(p for p in GO_IN["parts"] if p["type"] == "price")
CAP_PART_OUT = next(p for p in GO_OUT["parts"] if p["measured"])
NORMALS = CAP_PART["price_normal"]
NORMAL = NORMALS[1]
K_OURS = dict(zip(("p10", "p50", "p90"), GO_IN["forward"]["mult_override"]["2030"]))
AI_SHARE = GO_IN["ai_share"]
UNC = P["uncapped_simulation"]
UNC_DY = "2029/30" if "2029/30" in UNC else "2028/29"      # WP144: the newest delivery year that PJM simulated
K_UNCAPPED = (UNC[UNC_DY] - NORMAL) / (CAP - NORMAL)
P2930_INPUT = next(d for d in DYS if d["dy"] == "2029/30")["price"]


def years_to(d):
    return (d - VAL).days / 365.25


T = {y: years_to(date(y, 7, 1)) for y in YEARS}


# ------------------------------------------------------------------ days under the collar and after it
def overlap_days(y, a, b):
    s, e = max(a, date(y, 1, 1)), min(b, date(y, 12, 31))
    return max(0, (e - s).days + 1)


def lock_price_days(y, p2930, normal):
    """Sum over the delivery years under the collar of (days in calendar year y) x (price - normal)."""
    tot = 0.0
    for d in DYS:
        a, b = date.fromisoformat(d["start"]), min(date.fromisoformat(d["end"]), COLLAR_END)
        price = p2930 if d["dy"] == "2029/30" else d["price"]
        tot += overlap_days(y, a, b) * (price - normal)
    return tot


def after_days(y):
    return overlap_days(y, COLLAR_END + timedelta(days=1), date(y, 12, 31))


# ------------------------------------------------------------------ the four companies
CO = {}
for cid, c in S["companies"].items():
    fg = {int(y): (v[0] + v[1]) / 2.0 for y, v in c["fcf_guide_b"].items()}
    CO[cid] = {"name": c["name"], "price": c["price"]["central"], "price_date": c["price"]["date"],
               "shares": c["shares_m"]["value"], "mw_reported": c["cleared_mw"]["reported"],
               "mw_used": c["cleared_mw"]["reported"] + c["cleared_mw"]["adjust"],
               "revenue_2028_29_b": c["cleared_mw"].get("revenue_2028_29_b"),
               "fcf_guide": fg, "fcf_guide_range": {int(y): v for y, v in c["fcf_guide_b"].items()},
               "debt_like": {int(y): v for y, v in ((c["debt_like_b"] or {}).get("flows") or {}).items()}}


def mv(co, price=None):
    c = CO[co]
    return (c["price"] if price is None else price) * c["shares"] / 1000.0


def guide_path(co):
    """The guide by year up to the last guided year, on a straight line between guided years."""
    g = CO[co]["fcf_guide"]
    ys = sorted(g)
    out = {}
    for y in range(ys[0], ys[-1] + 1):
        if y in g:
            out[y] = g[y]
        else:
            lo, hi = max(x for x in ys if x < y), min(x for x in ys if x > y)
            out[y] = g[lo] + (g[hi] - g[lo]) * (y - lo) / (hi - lo)
    return out


def fcf_without_rent(co, g, mw, normal=NORMAL):
    """Cash flow without the capacity rent, 2027-2030: the guide less the after-tax rent in it (the guides assume the
    cap for 2029/30); after the last guided year the cash flow without rent grows at g."""
    gp = guide_path(co)
    fn = {}
    for y in YEARS:
        if y in gp:
            fn[y] = gp[y] - (1 - TAX) * mw * lock_price_days(y, CAP, normal) / 1e9
        else:
            fn[y] = fn[y - 1] * (1 + g)
    return fn


def rent_pre_tax(mw, y, k, p2930, normal=NORMAL):
    """Capacity rent before tax in calendar year y ($B): the collar part plus k x (cap - normal) after it."""
    return mw * (lock_price_days(y, p2930, normal) + after_days(y) * k * (CAP - normal)) / 1e9


def full_year_rent(mw, normal=NORMAL):
    return mw * 365 * (CAP - normal) / 1e9


def value(co, k, rate, g, mw=None, normal=NORMAL, p2930=None, debt_like=True):
    """Value of the shares ($B): 2027-2030 cash flow with each year's rent, then the perpetuity from 2031, less the
    present value of a claim ahead of the shares (Talen's sold capacity cash)."""
    c = CO[co]
    mw = c["mw_used"] if mw is None else mw
    p2930 = P2930_INPUT if p2930 is None else p2930
    fn = fcf_without_rent(co, g, mw, normal)
    v = 0.0
    for y in YEARS:
        v += (fn[y] + (1 - TAX) * rent_pre_tax(mw, y, k, p2930, normal)) / (1 + rate) ** T[y]
    f31 = (fn[2030] + (1 - TAX) * k * full_year_rent(mw, normal)) * (1 + g)
    v += f31 / (rate - g) / (1 + rate) ** T[2030]
    if debt_like:
        v -= sum(x / (1 + rate) ** T[y] for y, x in c["debt_like"].items())
    return v


def solve_k(co, rate=HURDLE, g=G_MID, price=None, **kw):
    v0, v1 = value(co, 0.0, rate, g, **kw), value(co, 1.0, rate, g, **kw)
    return (mv(co, price) - v0) / (v1 - v0), v0, v1


def irr(co, k, g=G_MID, price=None, **kw):
    """The cost of equity at which the value equals the market value (the return a buyer at the price earns on the
    path). Bisection; None if the root is outside (g + 0.5 points, 60%)."""
    target = mv(co, price)
    lo, hi = g + 0.005, 0.60
    f_lo, f_hi = value(co, k, lo, g, **kw) - target, value(co, k, hi, g, **kw) - target
    if f_lo < 0 or f_hi > 0:
        return None
    for _ in range(200):
        mid = (lo + hi) / 2
        if value(co, k, mid, g, **kw) - target > 0:
            lo = mid
        else:
            hi = mid
    return (lo + hi) / 2


def variants(co):
    """The grid's discrete variants: the cleared-MW basis (only Vistra differs) and the sold capacity cash (only Talen)."""
    c = CO[co]
    mws = sorted({c["mw_reported"], c["mw_used"]})
    dls = [True, False] if c["debt_like"] else [True]
    return [{"mw": m, "debt_like": d} for m in mws for d in dls]


PATHS = {"k0": 0.0, "ours_p10": K_OURS["p10"], "ours_p50": K_OURS["p50"], "k1": 1.0, "ours_p90": K_OURS["p90"],
         "pjm_uncapped": K_UNCAPPED}
PATH_TEXT = {"k0": "normal after the collar (k = 0)", "ours_p10": "rent model 2030 P10 held (k = %s)" % K_OURS["p10"],
             "ours_p50": "rent model 2030 P50 held (k = %s)" % K_OURS["p50"], "k1": "cap held for good (k = 1)",
             "ours_p90": "rent model 2030 P90 held (k = %s)" % K_OURS["p90"],
             "pjm_uncapped": "PJM's uncapped %s price held (k = %s)" % (UNC_DY, hu(K_UNCAPPED, 2))}

def k_reading(k):
    """Plain reading of the k that a price pays for at the hurdle. Far outside 0-1 the price is set by other things."""
    if k < -1.0:
        return "below the value with no rent after the collar; k is not a useful reading"
    if k < 0.25:
        return "about none of the rent after the collar"
    if k < 0.75:
        return "part of the rent after the collar"
    if k <= 1.25:
        return "about the cap held for good"
    return "more than the cap held for good; k is not a useful reading"


RAW, RESULTS = {}, {}
for co, c in CO.items():
    m = mv(co)
    mw = c["mw_used"]
    gp = guide_path(co)
    fn = fcf_without_rent(co, G_MID, mw)
    rent27 = rent_pre_tax(mw, 2027, 0.0, P2930_INPUT)
    full = full_year_rent(mw)
    k_star, v0, v1 = solve_k(co)
    stake = (v1 - v0) / m
    per10 = (v1 - v0) * 10.0 / (CAP - NORMAL) / m
    irrs = {pid: irr(co, kk) for pid, kk in PATHS.items()}
    # grid
    kpts, i0pts, i1pts, i50pts = [], [], [], []
    for rate, g, band in itertools.product(RATES, GROWTHS, (-BAND, 0.0, BAND)):
        price = c["price"] * (1 + band)
        for vv in variants(co):
            kpts.append(solve_k(co, rate, g, price, **vv)[0])
    for g, band in itertools.product(GROWTHS, (-BAND, 0.0, BAND)):
        price = c["price"] * (1 + band)
        for vv in variants(co):
            i0pts.append(irr(co, 0.0, g, price, **vv))
            i50pts.append(irr(co, K_OURS["p50"], g, price, **vv))
            i1pts.append(irr(co, 1.0, g, price, **vv))
    qs = statistics.quantiles(kpts, n=10)
    # normal sensitivity (k and the price it means are redefined around each normal)
    normal_rows = {}
    for nm in NORMALS:
        kn, vn0, vn1 = solve_k(co, normal=nm)
        normal_rows[str(int(nm))] = {"normal": nm, "k": kn, "steady_price": nm + kn * (CAP - nm),
                                     "irr_k0": irr(co, 0.0, normal=nm), "irr_k1": irr(co, 1.0, normal=nm),
                                     "stake_share": (vn1 - vn0) / m}
    # reading rule for the 2029/30 result
    rule = {}
    for p in (CAP, 300.0, 250.0, FLOOR):
        k_sig = K_OURS["p50"] * (p - NORMAL) / (CAP - NORMAL)
        rule[str(int(p))] = {"price": p, "rent_change_2029_30_m": -mw * (CAP - p) * 365 / 1e6 + 0.0,
                             "irr_k0": irr(co, 0.0, p2930=p), "irr_ours_p50": irr(co, K_OURS["p50"], p2930=p),
                             "k_signal": k_sig, "irr_signal": irr(co, k_sig, p2930=p),
                             # WP78: the value per share at the hurdle after the result (the entry levels on 22 December)
                             "level_k0": value(co, 0.0, HURDLE, G_MID, p2930=p) * 1000.0 / c["shares"],
                             "level_ours_p50": value(co, K_OURS["p50"], HURDLE, G_MID, p2930=p) * 1000.0 / c["shares"],
                             "level_signal": value(co, k_sig, HURDLE, G_MID, p2930=p) * 1000.0 / c["shares"]}
    RAW[co] = {"market_value_b": m, "fcf_guide_path_b": gp, "fcf_without_rent_b": fn,
               "fcf_yield_2027": gp[2027] / m, "rent_2027_pre_tax_b": rent27, "rent_full_year_pre_tax_b": full,
               "rent_share_of_2027_fcf": (1 - TAX) * rent27 / gp[2027],
               "k_at_hurdle": k_star, "steady_price": NORMAL + k_star * (CAP - NORMAL), "value_k0_b": v0, "value_k1_b": v1,
               "stake_share": stake, "per_10_share": per10, "stake_ai_share_p50": stake * AI_SHARE[1],
               "irr": irrs,
               "grid_k": {"points": len(kpts), "min": min(kpts), "p10": qs[0], "median": statistics.median(kpts),
                          "p90": qs[-1], "max": max(kpts), "share_at_or_above_0": sum(1 for x in kpts if x >= 0) / len(kpts),
                          "share_at_or_above_ours_p50": sum(1 for x in kpts if x >= K_OURS["p50"]) / len(kpts)},
               "grid_irr": {"points": len(i0pts), "k0": [min(i0pts), max(i0pts)], "ours_p50": [min(i50pts), max(i50pts)],
                            "k1": [min(i1pts), max(i1pts)]},
               "normal_sensitivity": normal_rows, "reading_rule_2029_30": rule}
    RESULTS[co] = {"name": c["name"], "price": c["price"], "price_date": c["price_date"], "shares_m": c["shares"],
                   "market_value_b": r(m, 2), "mw_reported": c["mw_reported"], "mw_used": mw,
                   "fcf_guide_path_b": {str(y): r(v, 3) for y, v in gp.items()},
                   "fcf_without_rent_b": {str(y): r(v, 3) for y, v in fn.items()},
                   "fcf_yield_2027": r(gp[2027] / m, 4), "rent_2027_pre_tax_b": r(rent27, 3),
                   "rent_full_year_pre_tax_b": r(full, 3), "rent_share_of_2027_fcf": r((1 - TAX) * rent27 / gp[2027], 4),
                   "k_at_hurdle": r(k_star, 3), "k_reading": k_reading(k_star),
                   "reading_note": (S["companies"][co].get("reading_note") or {}).get("text"),
                   "steady_price": r(NORMAL + k_star * (CAP - NORMAL), 1),
                   "value_k0_b": r(v0, 2), "value_k1_b": r(v1, 2), "stake_share": r(stake, 4), "per_10_share": r(per10, 4),
                   "stake_ai_share_p50": r(stake * AI_SHARE[1], 4),
                   "irr": {pid: None if v is None else r(v, 4) for pid, v in irrs.items()},
                   "grid_k": {k_: (r(v, 3) if isinstance(v, float) else v) for k_, v in RAW[co]["grid_k"].items()},
                   "grid_irr": {k_: (v if k_ == "points" else [r(x, 4) for x in v]) for k_, v in RAW[co]["grid_irr"].items()},
                   "normal_sensitivity": {nm: {k_: (None if v is None else r(v, 4)) for k_, v in row.items()}
                                          for nm, row in normal_rows.items()},
                   "reading_rule_2029_30": {p: {k_: (None if v is None else r(v, 4)) for k_, v in row.items()}
                                            for p, row in rule.items()}}

# ------------------------------------------------------------------ the four together, and the rent model
mw_rep_total = sum(c["mw_reported"] for c in CO.values())
mw_used_total = sum(c["mw_used"] for c in CO.values())
full_total = sum(full_year_rent(c["mw_used"]) for c in CO.values())
cap_part_p50 = CAP_PART_OUT["rent_b"][1]
TOGETHER = {"mw_reported": mw_rep_total, "mw_used": mw_used_total,
            "share_of_pjm_cleared": r(mw_rep_total / P["auction_2028_29"]["cleared_mw"], 4),
            "rent_full_year_pre_tax_b": r(full_total, 3), "rent_model_capacity_part_p50_b": cap_part_p50,
            "share_of_rent_model_capacity_part": r(full_total / cap_part_p50, 4),
            "market_value_b": r(sum(mv(co) for co in CO), 2)}

# ------------------------------------------------------------------ private-market cross-check (rough)
pr = P["private_rate"]
elcc = P["elcc_gas_cc"]
deals = {d["id"]: d for d in S["private_deals"]}
d_pjm = deals["ceg_plants_to_ls_power"]
t0 = date.fromisoformat(d_pjm["agreed"])
rent_kw_year = (CAP - NORMAL) * 365 * elcc / 1000.0          # $/kW of nameplate a year, before tax
lock_pv_kw = 0.0
for d in DYS:
    a, b = date.fromisoformat(d["start"]), min(date.fromisoformat(d["end"]), COLLAR_END)
    days = (b - a).days + 1
    mid = a + (b - a) / 2
    lock_pv_kw += (1 - TAX) * (d["price"] - NORMAL) * days * elcc / 1000.0 / (1 + pr) ** ((mid - t0).days / 365.25)
post_pv_kw = (1 - TAX) * rent_kw_year / (pr - G_MID) / (1 + pr) ** ((COLLAR_END - t0).days / 365.25)
per_kw = {k_: 1000.0 * d["price_b"] / d["gw"] for k_, d in deals.items()}
prem = {k_: per_kw["ceg_plants_to_ls_power"] - v for k_, v in per_kw.items() if k_ != "ceg_plants_to_ls_power"}
# the other fleet's own PJM share carries part of the PJM value: scale the premium to all-PJM against no PJM
prem_scaled = {k_: v / (1.0 - deals[k_]["in_pjm_share"]) for k_, v in prem.items()}
k_private = {k_: (v - lock_pv_kw) / post_pv_kw for k_, v in prem.items()}
k_private_scaled = {k_: (v - lock_pv_kw) / post_pv_kw for k_, v in prem_scaled.items()}
PRIVATE = {"per_kw": {k_: r(v, 0) for k_, v in per_kw.items()},
           "pjm_premium_per_kw": {k_: r(v, 0) for k_, v in prem.items()},
           "rent_per_kw_year_pre_tax": r(rent_kw_year, 1), "lock_rent_pv_per_kw_after_tax": r(lock_pv_kw, 0),
           "rent_after_collar_pv_per_kw_after_tax_k1": r(post_pv_kw, 0),
           "pjm_premium_scaled_per_kw": {k_: r(v, 0) for k_, v in prem_scaled.items()},
           "premium_over_lock_pv": {k_: r(v / lock_pv_kw, 2) for k_, v in prem.items()},
           "rough_k_private": {k_: r(v, 2) for k_, v in k_private.items()},
           "rough_k_private_scaled": {k_: r(v, 2) for k_, v in k_private_scaled.items()},
           "rough_k_private_range": [r(min(list(k_private.values()) + list(k_private_scaled.values())), 2),
                                     r(max(list(k_private.values()) + list(k_private_scaled.values())), 2)],
           "basis": "Rough (I): deal prices are enterprise values for fleets of different age, efficiency and market, and "
                    "the PJM sale was required by FERC and DOJ (a forced sale may be cheap). The scaled premium divides by the other "
                    "fleet's share outside PJM (Cogentrix is about 56%% PJM). Capacity rent per kW = (cap - normal) x 365 x %s (accredited "
                    "factor, E); after tax %s; discounted at %s from %s; the rent after the collar kept for good grows at %s."
                    % (elcc, pct(TAX, 0), pct(pr, 0), d_pjm["agreed"], pct(G_MID, 0))}

# ------------------------------------------------------------------ checks
checks = []


def check(name, ok, detail):
    checks.append({"check": name, "ok": bool(ok), "detail": detail})


rev = {co: (c["mw_reported"] * CAP * 365 / 1e9, c["revenue_2028_29_b"]) for co, c in CO.items() if c["revenue_2028_29_b"]}
check("2028/29 capacity revenue (cleared MW x $325 x 365) within 5% of the company figure (Utility Dive)",
      all(abs(a / b - 1) < 0.05 for a, b in rev.values()), {co: [r(a, 3), b] for co, (a, b) in rev.items()})
check("the four hold 25-45% of PJM's cleared 2028/29 capacity", 0.25 <= mw_rep_total / P["auction_2028_29"]["cleared_mw"] <= 0.45,
      r(mw_rep_total / P["auction_2028_29"]["cleared_mw"], 4))
_cp = CAP_PART["qty"] * (CAP_PART["price_now"][1] - NORMAL) * 365 / 1e9
check("the rent model's capacity part at the P50 is qty x (price now - normal) x 365", abs(_cp - cap_part_p50) < 0.06,
      [r(_cp, 3), cap_part_p50])
check("2030 has 151 days under the collar and 214 after it", overlap_days(2030, date(2029, 6, 1), COLLAR_END) == 151
      and after_days(2030) == 214, [overlap_days(2030, date(2029, 6, 1), COLLAR_END), after_days(2030)])
check("the return rises with k for every company",
      all(all(a is not None and b is not None and a < b for a, b in zip(
          [RAW[co]["irr"][p_] for p_ in ("k0", "ours_p10", "ours_p50", "k1", "ours_p90", "pjm_uncapped")],
          [RAW[co]["irr"][p_] for p_ in ("ours_p10", "ours_p50", "k1", "ours_p90", "pjm_uncapped")][:5])) for co in CO), "")
check("value is linear in k", all(abs(value(co, 0.5, HURDLE, G_MID) - (RAW[co]["value_k0_b"] + RAW[co]["value_k1_b"]) / 2) < 1e-9
                                 for co in CO), "")
check("the value at the solved k equals the market value", all(abs(value(co, RAW[co]["k_at_hurdle"], HURDLE, G_MID) - mv(co)) < 1e-6
                                                             for co in CO), "")
check("the return at the solved k equals the cost of equity used to solve it",
      all(abs(irr(co, RAW[co]["k_at_hurdle"]) - HURDLE) < 1e-6 for co in CO), "")
check("Talen's sold capacity cash sums to the $1.5B face", abs(sum(CO["tln"]["debt_like"].values()) - 1.5) < 1e-9,
      sum(CO["tln"]["debt_like"].values()))
check("growth below the cost of equity on the whole grid", max(GROWTHS) < min(RATES), [max(GROWTHS), min(RATES)])
check("PJM's uncapped %s price means a k between 1.5 and 2.5" % UNC_DY, 1.5 <= K_UNCAPPED <= 2.5, r(K_UNCAPPED, 3))
check("the rent model's P50 for 2030 matches its own 2030 rent path within 0.03",
      abs(GO_OUT["rent_path_b"]["2030"][1] / GO_OUT["rent_now_b"][1] - K_OURS["p50"]) < 0.03,
      [r(GO_OUT["rent_path_b"]["2030"][1] / GO_OUT["rent_now_b"][1], 3), K_OURS["p50"]])
check("a lower 2029/30 price lowers the return at every k", all(
    RAW[co]["reading_rule_2029_30"]["325"]["irr_ours_p50"] > RAW[co]["reading_rule_2029_30"]["175"]["irr_ours_p50"] for co in CO), "")
# WP78: entry levels. The value per share at the hurdle (10% a year) on each path after the collar (k = 0, our P10-P90
# held, the cap held for good, PJM's uncapped price): the price at or below which a buyer earns at least 10% a year on
# that path. Value is linear in k, so each level is the k = 0 value plus k x (the k = 1 value less the k = 0 value). The
# levels do not depend on the share price.
LEVELS = {co: {p_: (RAW[co]["value_k0_b"] + kk * (RAW[co]["value_k1_b"] - RAW[co]["value_k0_b"])) * 1000.0 / CO[co]["shares"]
               for p_, kk in PATHS.items()} for co in CO}
check("WP78: value is linear in k (the level at our P50 is the value at k = %s)" % K_OURS["p50"],
      all(abs(value(co, K_OURS["p50"], HURDLE, G_MID) * 1000.0 / CO[co]["shares"] - LEVELS[co]["ours_p50"]) < 1e-6 for co in CO), "")
check("WP78: the price is at or below a path's level exactly when the return on that path is at or above the hurdle",
      all((CO[co]["price"] <= LEVELS[co][p_]) == (RAW[co]["irr"][p_] is not None and RAW[co]["irr"][p_] >= HURDLE)
          for co in CO for p_ in PATHS),
      {co: {p_: r(v, 2) for p_, v in LEVELS[co].items()} for co in CO})
# WP79: the hurdle band. The value per share at hurdles of 8-12% a year with no capacity rent after the collar (k = 0)
# and with our P50 held (k = 0.9), the same construction as the levels at 10% above.
HBAND = (0.08, 0.09, 0.10, 0.11, 0.12)
HB_LEVELS = {co: {"%.2f" % h: {p_: value(co, PATHS[p_], h, G_MID) * 1000.0 / CO[co]["shares"] for p_ in ("k0", "ours_p50")}
                  for h in HBAND} for co in CO}
check("WP79: at the 10% hurdle the band's levels equal the entry levels",
      all(abs(HB_LEVELS[co]["%.2f" % HURDLE][p_] - LEVELS[co][p_]) < 1e-6 for co in CO for p_ in ("k0", "ours_p50")), "")
check("WP79: on each hurdle of the band the price is at or below the level exactly when the return is at or above it",
      all((CO[co]["price"] <= HB_LEVELS[co]["%.2f" % h][p_]) == (RAW[co]["irr"][p_] is not None and RAW[co]["irr"][p_] >= h)
          for co in CO for h in HBAND for p_ in ("k0", "ours_p50")),
      {co: {h_: [r(v["k0"], 2), r(v["ours_p50"], 2)] for h_, v in HB_LEVELS[co].items()} for co in CO})
check("WP79: the levels fall as the hurdle rises",
      all(HB_LEVELS[co]["%.2f" % a][p_] > HB_LEVELS[co]["%.2f" % b][p_]
          for co in CO for a, b in zip(HBAND, HBAND[1:]) for p_ in ("k0", "ours_p50")), "")


# ------------------------------------------------------------------ display values
check("WP78: at a clear at the 2029/30 input price the rule's k = 0 and P50 levels equal the entry levels",
      all(abs(RAW[co]["reading_rule_2029_30"][str(int(P2930_INPUT))]["level_k0"] - LEVELS[co]["k0"]) < 1e-6 and
          abs(RAW[co]["reading_rule_2029_30"][str(int(P2930_INPUT))]["level_ours_p50"] - LEVELS[co]["ours_p50"]) < 1e-6
          for co in CO) if str(int(P2930_INPUT)) in RAW[next(iter(CO))]["reading_rule_2029_30"] else True,
      {"p2930_input": P2930_INPUT})
check("WP78: on each clearing price of the rule, the price is at or below the level exactly when the return is at or "
      "above the hurdle (k = 0 and the signal)",
      all((CO[co]["price"] <= row["level_k0"]) == (row["irr_k0"] is not None and row["irr_k0"] >= HURDLE) and
          (CO[co]["price"] <= row["level_signal"]) == (row["irr_signal"] is not None and row["irr_signal"] >= HURDLE)
          for co in CO for row in RAW[co]["reading_rule_2029_30"].values()),
      {co: {p_: [r(row["level_k0"], 2), r(row["level_signal"], 2)] for p_, row in RAW[co]["reading_rule_2029_30"].items()}
       for co in CO})
# ------------------------------------------------------------------ WP144 (2026-12-28): PJM's detailed 2029/30 report
# The facts are inputs (F, F2) in ipp_street.json; every number computed here is E. The central valuation keeps the
# 2028/29 cleared MW; part (g) sizes what the 2029/30 figures would change (a sensitivity, not a new central case).
D30 = P.get("auction_2029_30_detail")
DETAIL, DETAIL_SHOW = None, None
if D30:
    _A29, _A30 = P["auction_2028_29"], P["auction_2029_30"]
    _t, _f, _ld = D30["totals"], D30["frr"], D30["load"]
    _dys = ("2026/27", "2027/28", "2028/29", "2029/30")
    # (a) capacity in utility plans (FRR): PJM's by-type table counts the auction plus all FRR commitments
    _off_rows = sum(v[0] for v in _f["by_type_2029_30"].values())
    _clr_rows = sum(v[1] for v in _f["by_type_2029_30"].values())
    FRR_ALL = {dy: _f["by_type_offered_total_mw"][dy] - _f["rpm_offered_mw"][dy] for dy in _dys}
    FRR_ALL["2029/30"] = _off_rows - _f["rpm_offered_mw"]["2029/30"]      # the rows carry one decimal; the total is whole MW
    _frr_from_cleared = _clr_rows - (_t["cleared_annual_mw"] + _t["cleared_summer_mw"] + _t["cleared_winter_mw"])
    ABOVE = FRR_ALL["2029/30"] - _t["frr_obligation_mw"]
    ABOVE_PRIOR = FRR_ALL["2028/29"] - _A29["frr_mw"]
    # (b) the shortfall: requirement = cleared + FRR obligation + shortfall
    _req = _t["cleared_mw"] + _t["frr_obligation_mw"] + _t["short_mw"]
    _req_prior = _A29["cleared_mw"] + _A29["frr_mw"] + _A29["short_mw"]
    BRIDGE = {"short_prior_mw": _A29["short_mw"], "requirement_up_mw": _req - _req_prior,
              "frr_obligation_up_mw": _t["frr_obligation_mw"] - _A29["frr_mw"],
              "cleared_down_mw": _A29["cleared_mw"] - _t["cleared_mw"],
              "of_which_offered_down_mw": _t["offered_prior_mw"] - _t["offered_mw"],
              "of_which_uncleared_up_mw": _t["uncleared_mw"] - _t["uncleared_prior_mw"], "short_mw": _t["short_mw"]}
    SHORT_PLANS = _t["short_mw"] - ABOVE
    SHORT_PLANS_PRIOR = _A29["short_mw"] - ABOVE_PRIOR
    # (c) the price without the collar by simulated year: against that year's clearing price (the cap), and as k
    _clear = {d_["dy"]: d_["price"] for d_ in DYS}
    UNC_ROWS = {dy: {"price": UNC[dy], "clearing_price": _clear[dy], "ratio_to_clearing_price": UNC[dy] / _clear[dy],
                     "k": (UNC[dy] - NORMAL) / (CAP - NORMAL)} for dy in ("2027/28", "2028/29", "2029/30")}
    # (d) local balance: internal resources cleared against the area's base obligation
    LOCAL = {a: {"obligation_mw": v[0], "internal_cleared_mw": v[1], "internal_less_obligation_mw": v[1] - v[0],
                 "cover": v[1] / v[0]} for a, v in D30["local"].items()}
    # (e) the load-adjustment adder of the planning parameters against the forecast's Table B-9b (summer 2029)
    B9 = J("gov/out/pjm_b9b.json")
    _b9 = {z: float(v["2029"]) for z, v in B9["zones"].items()}
    _b9["PL (incl. UGI)"] = _b9["PL"] + _b9["UGI"]
    _adder = _ld["la_adder_by_zone_mw"]
    _zones_b9 = [z for z in _b9 if z not in ("PL", "UGI") and (_b9[z] or _adder.get(z))]
    LA_CMP = {z: {"adder_mw": _adder.get(z, 0.0), "b9b_2029_mw": _b9[z], "adder_less_b9b_mw": _adder.get(z, 0.0) - _b9[z]}
              for z in _zones_b9}
    LA_TOTAL = {"adder_mw": _ld["rto"]["la_adder_mw"], "b9b_2029_mw": float(B9["rto"]["2029"]),
                "adder_less_b9b_mw": _ld["rto"]["la_adder_mw"] - float(B9["rto"]["2029"]),
                "rpm_part_mw": _ld["rpm_adjustment_total_mw"],
                "frr_part_mw": _ld["rto"]["la_adder_mw"] - _ld["rpm_adjustment_total_mw"]}
    _frr_load = sum(_ld["frr_portion_by_zone_mw"].values())
    # (f) the four companies in 2029/30, and the stated revenue of Talen's seven-year agreement as a price
    COMP30 = {}
    for co in CO:
        _c = S["companies"][co]["cleared_mw_2029_30"]
        COMP30[co] = {"mw_2029_30": _c["reported"], "mw_2028_29": CO[co]["mw_reported"],
                      "change_mw": _c["reported"] - CO[co]["mw_reported"],
                      "change_share": _c["reported"] / CO[co]["mw_reported"] - 1.0,
                      "outside_auction_mw": _c.get("outside_auction_mw"),
                      "revenue_2029_30_b": _c["reported"] * P2930_INPUT * 365 / 1e9, "revenue_stated_b": _c.get("revenue_b"),
                      "share_of_pjm_cleared": _c["reported"] / _t["cleared_mw"], "label": _c["label"]}
    _mw30 = sum(v["mw_2029_30"] for v in COMP30.values())
    _ag = S["companies"]["tln"]["capacity_agreements"]
    _a7 = next(x for x in _ag["items"] if x["revenue_m_a_year"])
    AG_PRICE = _a7["revenue_m_a_year"] * 1e6 / (_a7["mw"] * 365.0)
    AGREEMENT = {"mw": _a7["mw"], "first": _a7["first"], "last": _a7["last"], "delivery_years": _a7["delivery_years"],
                 "delivery_years_after_the_collar": _a7["delivery_years"] - 1, "revenue_m_a_year": _a7["revenue_m_a_year"],
                 "price_usd_mw_day": AG_PRICE, "ratio_to_2029_30_cap": AG_PRICE / P2930_INPUT,
                 "k": (AG_PRICE - NORMAL) / (CAP - NORMAL), "itemized_mw": sum(x["mw"] for x in _ag["items"]),
                 "total_2029_30_mw": _ag["total_2029_30_mw"],
                 "not_itemized_mw": _ag["total_2029_30_mw"] - sum(x["mw"] for x in _ag["items"]), "label": _ag["label"]}
    # (g) the returns on the 2029/30 MW basis (the same MW in every year, as in the central case)
    SENS = {}
    for co in CO:
        _bases = {"cleared_2029_30": COMP30[co]["mw_2029_30"]}
        if COMP30[co]["outside_auction_mw"]:
            _bases["cleared_plus_agreements"] = COMP30[co]["mw_2029_30"] + COMP30[co]["outside_auction_mw"]
        _rows = {}
        for _bid, _mw in _bases.items():
            _i0, _i50 = irr(co, 0.0, mw=_mw), irr(co, K_OURS["p50"], mw=_mw)
            assert _i0 is not None and _i50 is not None, (co, _bid)
            _rows[_bid] = {"mw": _mw, "irr_k0": _i0, "irr_ours_p50": _i50, "k_at_hurdle": solve_k(co, mw=_mw)[0],
                           "side_k0_same": (_i0 >= HURDLE) == (RAW[co]["irr"]["k0"] >= HURDLE),
                           "side_ours_p50_same": (_i50 >= HURDLE) == (RAW[co]["irr"]["ours_p50"] >= HURDLE)}
        SENS[co] = {"mw_central": CO[co]["mw_used"], "irr_k0_central": RAW[co]["irr"]["k0"],
                    "irr_ours_p50_central": RAW[co]["irr"]["ours_p50"], "bases": _rows}
    SIDES_SAME = all(b_["side_k0_same"] and b_["side_ours_p50_same"] for v in SENS.values() for b_ in v["bases"].values())

    _ids = {x["id"] for x in S["sources"]}
    _named = list(D30["source_ids"]) + list(_ag["source_ids"]) + [i_ for co in CO for i_ in
                                                                    S["companies"][co]["cleared_mw_2029_30"]["source_ids"]]
    check("WP144: PJM's detailed totals match the release's figures to the MW",
          all(abs(a_ - b_) < 0.6 for a_, b_ in ((_t["cleared_mw"], _A30["cleared_mw"]), (_t["frr_obligation_mw"], _A30["frr_mw"]),
                                                (_t["total_mw"], _A30["total_mw"]), (_t["short_mw"], _A30["short_mw"]),
                                                (_t["offered_mw"], _A30["offered_mw"]), (_t["new_total_mw"], _A30["new_gen_mw"]))),
          [_t["cleared_mw"], _t["frr_obligation_mw"], _t["total_mw"], _t["short_mw"], _t["offered_mw"], _t["new_total_mw"]])
    check("WP144: cleared plus the shortfall equals the auction's requirement net of FRR",
          abs(_t["cleared_mw"] + _t["short_mw"] - _t["rpm_requirement_mw"]) < 0.11, r(_t["cleared_mw"] + _t["short_mw"], 1))
    check("WP144: the requirement rose by PJM's stated figure (within 1 MW)",
          abs(BRIDGE["requirement_up_mw"] - _t["requirement_change_mw"]) < 1.0, r(BRIDGE["requirement_up_mw"], 1))
    check("WP144: the bridge of the shortfall closes",
          abs(BRIDGE["short_prior_mw"] + BRIDGE["requirement_up_mw"] - BRIDGE["frr_obligation_up_mw"] + BRIDGE["cleared_down_mw"]
              - BRIDGE["short_mw"]) < 0.11 and
          abs(BRIDGE["of_which_offered_down_mw"] + BRIDGE["of_which_uncleared_up_mw"] - BRIDGE["cleared_down_mw"]) < 0.11,
          {k_: r(v, 1) for k_, v in BRIDGE.items()})
    check("WP144: the by-type rows sum to PJM's whole-MW totals (offered and cleared)",
          abs(_off_rows - _f["by_type_offered_total_mw"]["2029/30"]) < 1.0 and
          abs(_clr_rows - _f["by_type_cleared_total_mw"]["2029/30"]) < 1.0, [r(_off_rows, 1), r(_clr_rows, 1)])
    check("WP144: capacity in utility plans is the same from the offered and the cleared columns (within 0.6 MW)",
          abs(FRR_ALL["2029/30"] - _frr_from_cleared) < 0.6, [r(FRR_ALL["2029/30"], 1), r(_frr_from_cleared, 1)])
    check("WP144: the FRR obligation is the FRR load times the pool requirement (within 1 MW)",
          abs(_frr_load * _t["fpr"] - _t["frr_obligation_mw"]) < 1.0, r(_frr_load * _t["fpr"], 1))
    check("WP144: the zonal adders sum to the RTO adder, and the auction's zonal adjustments to the workbook's total",
          abs(sum(_adder.values()) - _ld["rto"]["la_adder_mw"]) < 0.11 and
          abs(sum(_ld["rpm_adjustment_by_zone_mw"].values()) - _ld["rpm_adjustment_total_mw"]) < 0.11,
          [r(sum(_adder.values()), 1), r(sum(_ld["rpm_adjustment_by_zone_mw"].values()), 1)])
    check("WP144: the zonal base obligations sum to the cleared total (within 0.6 MW)",
          abs(sum(_ld["rpm_base_obligation_by_zone_mw"].values()) - _t["cleared_mw"]) < 0.6,
          r(sum(_ld["rpm_base_obligation_by_zone_mw"].values()), 1))
    check("WP144: the forecast peak of the parameters is the stored forecast peak (within 1 MW)",
          abs(_ld["rto"]["prelim_total_mw"] - _A30["peak_forecast_mw"]) < 1.0, _ld["rto"]["prelim_total_mw"])
    check("WP144: Table B-9b's zones sum to its RTO figure for 2029",
          abs(sum(v for z, v in _b9.items() if z != "PL (incl. UGI)") - float(B9["rto"]["2029"])) < 0.5, B9["rto"]["2029"])
    check("WP144: no area cleared more than it offered", all(v[1] <= v[0] + 1e-9 for v in D30["by_area"].values()),
          len(D30["by_area"]))
    check("WP144: the price without the collar is above the clearing price in each simulated year and rises each year",
          all(v["ratio_to_clearing_price"] > 1.0 for v in UNC_ROWS.values()) and
          UNC["2027/28"] < UNC["2028/29"] < UNC["2029/30"], {dy: r(v["ratio_to_clearing_price"], 3) for dy, v in UNC_ROWS.items()})
    check("WP144: Talen's stated 2029/30 capacity revenue is cleared MW x price x 365 within 1%",
          abs(COMP30["tln"]["revenue_2029_30_b"] / COMP30["tln"]["revenue_stated_b"] - 1.0) < 0.01,
          r(COMP30["tln"]["revenue_2029_30_b"], 4))
    check("WP144: the four hold 25-45% of PJM's cleared 2029/30 capacity", 0.25 <= _mw30 / _t["cleared_mw"] <= 0.45,
          r(_mw30 / _t["cleared_mw"], 4))
    check("WP144: every source id named in the WP144 inputs exists", all(i_ in _ids for i_ in _named), len(_named))
    CAUSES = D30.get("causes")
    if CAUSES:
        _pr = CAUSES["press"]
        check("WP144: the press figure for the fall in cleared supply (about 7 GW) is PJM's figure within 0.5 GW; the "
              "pool-wide accreditation factor fell; the causes' source ids exist",
              abs(_pr["cleared_lower_gw"] * 1000.0 - BRIDGE["cleared_down_mw"]) < 500.0 and
              _t["pool_factor_pct"] < _t["pool_factor_prior_pct"] and CAUSES["source_id"] in _ids and _pr["source_id"] in _ids,
              [r(BRIDGE["cleared_down_mw"], 1), _t["pool_factor_prior_pct"], _t["pool_factor_pct"]])

    DETAIL = {
        "_about": "WP144: PJM's detailed report on the 2029/30 auction, read on 28 December 2026. Inputs F and F2 in "
                  "ipp_street.json (auction_2029_30_detail; each company's cleared_mw_2029_30; Talen's capacity_agreements); "
                  "every number here is E. The central valuation keeps the 2028/29 cleared MW.",
        "utility_plans": {"all_frr_commitments_mw": {dy: r(v, 1) for dy, v in FRR_ALL.items()},
                          "frr_obligation_mw": {"2028/29": _A29["frr_mw"], "2029/30": _t["frr_obligation_mw"]},
                          "above_the_obligation_mw": {"2028/29": r(ABOVE_PRIOR, 1), "2029/30": r(ABOVE, 1)},
                          "above_as_forecast_peak_mw": r(ABOVE / _t["fpr"], 1),
                          "icap_in_plans_mw": _f["icap_commitments_mw"],
                          "basis": "All FRR commitments = PJM's by-type table (auction offers plus all FRR commitments, "
                                   "offered column) less the auction's offered MW. Whole-MW totals before 2029/30, so "
                                   "those years are good to about 1 MW."},
        "shortfall": {"bridge_mw": {k_: r(v, 1) for k_, v in BRIDGE.items()},
                      "counting_the_plans_mw": {"2028/29": r(SHORT_PLANS_PRIOR, 1), "2029/30": r(SHORT_PLANS, 1)},
                      "share_of_the_rise_that_moved_into_plans": r((ABOVE - ABOVE_PRIOR) / (_t["short_mw"] - _A29["short_mw"]), 4)},
        "causes": None if not CAUSES else {
            "pjm_quote": CAUSES["quote"], "label": CAUSES["label"],
            "pool_factor_pct": {"2028/29": _t["pool_factor_prior_pct"], "2029/30": _t["pool_factor_pct"]},
            "press": {k_: CAUSES["press"][k_] for k_ in ("label", "date", "cleared_lower_gw", "of_which_lower_accreditation_gw",
                                                          "demand_response_lower_gw", "areas_of_most_concern", "outage_warning",
                                                          "backstop")}},
        "without_the_collar": {dy: {k_: r(v, 4) for k_, v in row.items()} for dy, row in UNC_ROWS.items()},
        "local": {a: {k_: r(v, 4) for k_, v in row.items()} for a, row in LOCAL.items()},
        "load_adder": {"by_zone": {z: {k_: r(v, 1) for k_, v in row.items()} for z, row in LA_CMP.items()},
                       "total": {k_: r(v, 1) for k_, v in LA_TOTAL.items()}, "frr_load_mw": r(_frr_load, 1)},
        "companies": {co: {k_: (r(v, 4) if isinstance(v, float) else v) for k_, v in row.items()} for co, row in COMP30.items()},
        "together": {"mw_2029_30": _mw30, "mw_2028_29": sum(c_["mw_reported"] for c_ in CO.values()),
                     "share_of_pjm_cleared": r(_mw30 / _t["cleared_mw"], 4)},
        "agreement": {k_: (r(v, 4) if isinstance(v, float) else v) for k_, v in AGREEMENT.items()},
        "sensitivity_2029_30_mw": {co: {"mw_central": v["mw_central"], "irr_k0_central": r(v["irr_k0_central"], 4),
                                        "irr_ours_p50_central": r(v["irr_ours_p50_central"], 4),
                                        "bases": {b_: {k_: (r(x, 4) if isinstance(x, float) else x) for k_, x in row.items()}
                                                  for b_, row in v["bases"].items()}} for co, v in SENS.items()},
        "sides_of_the_hurdle_unchanged": SIDES_SAME,
    }

    def _pp(x, n=1):
        return r(100 * x, n)

    DETAIL_SHOW = {
        "utility_plans": {"all_gw": {dy: r(v / 1000.0, 1) for dy, v in FRR_ALL.items()},
                          "all_mw": {dy: r(v, 0) for dy, v in FRR_ALL.items()},
                          "above_mw": {"2028/29": r(ABOVE_PRIOR, 0), "2029/30": r(ABOVE, 0)},
                          "above_gw": {"2028/29": r(ABOVE_PRIOR / 1000.0, 1), "2029/30": r(ABOVE / 1000.0, 1)},
                          "above_as_forecast_peak_gw": r(ABOVE / _t["fpr"] / 1000.0, 1),
                          "icap_in_plans_gw": {dy: r(v / 1000.0, 1) for dy, v in _f["icap_commitments_mw"].items()}},
        "shortfall": {"gw": {"2028/29": r(_A29["short_mw"] / 1000.0, 1), "2029/30": r(_t["short_mw"] / 1000.0, 1)},
                      "counting_the_plans_gw": {"2028/29": r(SHORT_PLANS_PRIOR / 1000.0, 1), "2029/30": r(SHORT_PLANS / 1000.0, 1)},
                      "bridge_gw": {k_: r(v / 1000.0, 1) for k_, v in BRIDGE.items()},
                      "share_of_the_rise_that_moved_into_plans_pct": _pp((ABOVE - ABOVE_PRIOR) / (_t["short_mw"] - _A29["short_mw"]), 0)},
        "causes": None if not CAUSES else {
            "cleared_lower_gw": CAUSES["press"]["cleared_lower_gw"],
            "of_which_lower_accreditation_gw": CAUSES["press"]["of_which_lower_accreditation_gw"],
            "demand_response_lower_gw": CAUSES["press"]["demand_response_lower_gw"],
            "pool_factor_pct": {"2028/29": _t["pool_factor_prior_pct"], "2029/30": _t["pool_factor_pct"]}},
        "without_the_collar": {dy: {"price": row["price"], "clearing_price": row["clearing_price"],
                                    "ratio": r(row["ratio_to_clearing_price"], 2), "k": r(row["k"], 1)}
                               for dy, row in UNC_ROWS.items()},
        "without_the_collar_value_b": UNC["value_b_2029_30"], "without_the_collar_comed": UNC["comed_2029_30"],
        "without_the_collar_maac": UNC["maac_2029_30"],
        "local": {a: {"gap_mw": r(row["internal_less_obligation_mw"], 0), "cover_pct": _pp(row["cover"], 0)}
                  for a, row in LOCAL.items()},
        "load_adder": {"total_gw": r(LA_TOTAL["adder_mw"] / 1000.0, 1), "b9b_2029_gw": r(LA_TOTAL["b9b_2029_mw"] / 1000.0, 1),
                       "differ": {z: {"adder_mw": r(row["adder_mw"], 0), "b9b_2029_mw": r(row["b9b_2029_mw"], 0)}
                                  for z, row in LA_CMP.items() if abs(row["adder_less_b9b_mw"]) > 0.5},
                       "zones_equal": sum(1 for row in LA_CMP.values() if abs(row["adder_less_b9b_mw"]) <= 0.5),
                       "frr_load_gw": r(_frr_load / 1000.0, 1), "frr_part_of_adder_mw": r(LA_TOTAL["frr_part_mw"], 0),
                       "rpm_part_gw": r(LA_TOTAL["rpm_part_mw"] / 1000.0, 1)},
        "companies": {co: {"mw_2029_30": r(row["mw_2029_30"], 0), "mw_2028_29": r(row["mw_2028_29"], 0),
                           "change_mw": r(row["change_mw"], 0), "change_pct": _pp(row["change_share"], 0),
                           "revenue_2029_30_b": r(row["revenue_2029_30_b"], 2), "share_of_pjm_cleared_pct": _pp(row["share_of_pjm_cleared"], 1),
                           "outside_auction_gw": None if not row["outside_auction_mw"] else r(row["outside_auction_mw"] / 1000.0, 1)}
                      for co, row in COMP30.items()},
        "together": {"mw_2029_30": r(_mw30, 0), "share_of_pjm_cleared_pct": _pp(_mw30 / _t["cleared_mw"], 0)},
        "agreement": {"price": r(AG_PRICE, 0), "above_the_2029_30_cap_pct": _pp(AG_PRICE / P2930_INPUT - 1.0, 0),
                      "k": r(AGREEMENT["k"], 1), "itemized_gw": r(AGREEMENT["itemized_mw"] / 1000.0, 2),
                      "total_gw": r(AGREEMENT["total_2029_30_mw"] / 1000.0, 1), "not_itemized_gw": r(AGREEMENT["not_itemized_mw"] / 1000.0, 2)},
        "sensitivity": {co: {b_: {"mw": r(row["mw"], 0), "irr_k0_pct": _pp(row["irr_k0"]), "irr_ours_p50_pct": _pp(row["irr_ours_p50"]),
                                  "k_at_10pct": r(row["k_at_hurdle"], 2)} for b_, row in v["bases"].items()}
                        for co, v in SENS.items()},
        "sides_of_the_hurdle_unchanged": SIDES_SAME,
    }

# WP79: the failed list is taken after every check (the two WP78 checks of the reading rule above came after it).
# ------------------------------------------------------------------ WP146: the share prices after the 2029/30 result
# The facts are in ipp_street.json (price.previous, price.before_result, price.after_result; F2, search text). Every move
# below is computed here [E]; none of them is typed into the input.
PRICE_MOVES = {}
for co in CO:
    pr = S["companies"][co]["price"]
    if "previous" not in pr:
        continue
    prev, br, ar = pr["previous"]["central"], pr.get("before_result"), pr.get("after_result")
    before = None
    if br:
        before = (br["price"] if br["price"] is not None
                  else br["implied_from"]["price"] / (1.0 + br["implied_from"]["change_pct"] / 100.0))
    after = ar["price"] if ar else None
    lv = LEVELS[co]
    PRICE_MOVES[co] = {
        "price": pr["central"], "price_date": pr["date"], "price_kind": pr["kind"],
        "previous": prev, "previous_date": pr["previous"]["date"], "move": pr["central"] / prev - 1.0,
        "before_result": before, "before_result_date": br["date"] if br else None,
        "before_result_implied": bool(br and br["price"] is None),
        "run_up": None if before is None else before / prev - 1.0,
        "after_result": after, "after_result_date": ar["date"] if ar else None,
        "after_result_kind": ar["kind"] if ar else None,
        "reaction": None if (before is None or after is None) else after / before - 1.0,
        "level_k0": lv["k0"], "level_ours_p50": lv["ours_p50"],
        "price_to_level_k0": lv["k0"] / pr["central"] - 1.0,
        "price_to_level_ours_p50": lv["ours_p50"] / pr["central"] - 1.0,
        "side_k0": "at or below the level" if pr["central"] <= lv["k0"] else "above the level",
        "irr_previous_price": {"k0": irr(co, 0.0, price=prev), "ours_p50": irr(co, K_OURS["p50"], price=prev)},
        "other_quotes": [{"price": q["price"], "kind": q["kind"], "price_to_level_k0": lv["k0"] / q["price"] - 1.0,
                          "irr_k0": irr(co, 0.0, price=q["price"]), "irr_ours_p50": irr(co, K_OURS["p50"], price=q["price"])}
                         for q in pr.get("other_quotes", [])],
    }
if PRICE_MOVES:
    check("WP146: every price that moved has its earlier price, a kind and a date in the input; the price of the check is "
          "the newest dated figure, and where a figure after the result exists the check uses it",
          all(v["price_kind"] and v["price_date"] >= v["previous_date"]
              and (v["after_result"] is None or (v["price"] == v["after_result"] and v["price_date"] == v["after_result_date"]))
              and (v["before_result_date"] is None or v["before_result_date"] <= v["price_date"])
              for v in PRICE_MOVES.values()),
          {co: [v["previous_date"], v["before_result_date"], v["price_date"]] for co, v in PRICE_MOVES.items()})
    check("WP146: the side of each price against its level at k = 0 agrees with the return at k = 0 against the hurdle",
          all((v["price"] <= v["level_k0"]) == (RAW[co]["irr"]["k0"] >= HURDLE) for co, v in PRICE_MOVES.items()),
          {co: [r(v["price_to_level_k0"], 4), r(RAW[co]["irr"]["k0"], 4)] for co, v in PRICE_MOVES.items()})

# WP146: the k that each price pays for at each hurdle of the band (8-12% a year), and its move per point of the cost of
# equity, against the gap between our P10 and P90. An earlier line said that one point moves k by more than that gap; the
# stored numbers did not support it, so the move is now computed, stored and printed.
K_BY_HURDLE = {co: {"%.2f" % h: solve_k(co, rate=h)[0] for h in HBAND} for co in CO}
K_STEP = {co: {"down": K_BY_HURDLE[co]["0.10"] - K_BY_HURDLE[co]["0.09"], "up": K_BY_HURDLE[co]["0.11"] - K_BY_HURDLE[co]["0.10"]}
          for co in CO}
K_GAP_OURS = K_OURS["p90"] - K_OURS["p10"]
check("WP146: the k at each hurdle from the solver equals the k from the two levels at that hurdle, and at 10% the stored k",
      all(abs(K_BY_HURDLE[co][h_] - K_OURS["p50"] * (CO[co]["price"] - HB_LEVELS[co][h_]["k0"])
              / (HB_LEVELS[co][h_]["ours_p50"] - HB_LEVELS[co][h_]["k0"])) < 1e-6 for co in CO for h_ in K_BY_HURDLE[co])
      and all(abs(K_BY_HURDLE[co]["%.2f" % HURDLE] - RAW[co]["k_at_hurdle"]) < 1e-9 for co in CO),
      {co: {h_: r(v, 3) for h_, v in K_BY_HURDLE[co].items()} for co in CO})
check("WP146: k rises with the cost of equity at every step of the band",
      all(K_BY_HURDLE[co]["%.2f" % a] < K_BY_HURDLE[co]["%.2f" % b] for co in CO for a, b in zip(HBAND, HBAND[1:])),
      {co: {k_: r(v, 3) for k_, v in K_STEP[co].items()} for co in CO})

failed = [c_["check"] for c_ in checks if not c_["ok"]]


def show(co):
    """The numbers that the doc and the summary report show, rounded half-up once from the raw values to the places
    shown. Readers format these and never round the JSON numbers again."""
    rw = RAW[co]
    return {
        "market_value_b": r(rw["market_value_b"], 1), "fcf_yield_2027_pct": r(100 * rw["fcf_yield_2027"], 1),
        "mw_used": r(CO[co]["mw_used"], 0), "rent_full_year_b": r(rw["rent_full_year_pre_tax_b"], 2),
        "rent_share_of_2027_fcf_pct": r(100 * rw["rent_share_of_2027_fcf"], 0),
        "irr_pct": {p_: None if v is None else r(100 * v, 1) for p_, v in rw["irr"].items()},
        "irr_gain_k0_to_ours_p50_points": r(100 * (rw["irr"]["ours_p50"] - rw["irr"]["k0"]), 1),
        "k_at_10pct": r(rw["k_at_hurdle"], 2), "k_reading": k_reading(rw["k_at_hurdle"]),
        "levels": {p_: r(v, 0) for p_, v in LEVELS[co].items()},
        "levels_by_hurdle": {h_: {p_: r(v, 0) for p_, v in d.items()} for h_, d in HB_LEVELS[co].items()},
        "steady_price": r(rw["steady_price"], 0),
        "stake_pct": r(100 * rw["stake_share"], 0), "per_10_pct": r(100 * rw["per_10_share"], 1),
        "stake_ai_pct": r(100 * rw["stake_ai_share_p50"], 0),
        "grid_k": [r(rw["grid_k"]["min"], 2), r(rw["grid_k"]["max"], 2)],
        "grid_k_share_at_or_above_0_pct": r(100 * rw["grid_k"]["share_at_or_above_0"], 0),
        "grid_irr_k0_pct": [r(100 * rw["grid_irr"]["k0"][0], 1), r(100 * rw["grid_irr"]["k0"][1], 1)],
        "rule_rent_change_m": {p_: r(row["rent_change_2029_30_m"], 0) for p_, row in rw["reading_rule_2029_30"].items()},
        "rule_irr_signal_pct": {p_: None if row["irr_signal"] is None else r(100 * row["irr_signal"], 1)
                                for p_, row in rw["reading_rule_2029_30"].items()},
        "rule_level_k0": {p_: r(row["level_k0"], 0) for p_, row in rw["reading_rule_2029_30"].items()},
        "rule_level_signal": {p_: r(row["level_signal"], 0) for p_, row in rw["reading_rule_2029_30"].items()},
    }


# WP132 (2026-12-22): the 2029/30 result against the reading rule. Lock effect: the rent for June 2029 to May 2030
# at the result price against the $325 placeholder. The rent model's rule reads the shortfall and the new generation.
A30 = P.get("auction_2029_30")
RESULT = None
if A30:
    assert A30["price"] == P2930_INPUT, "auction_2029_30 price differs from the 2029/30 delivery-year price"
    _open = P2930_INPUT < 300.0 or A30["new_gen_mw"] > 2000.0
    _short = A30["short_mw"]
    RESULT = {
        "date": A30["date"], "label": A30["label"], "price": P2930_INPUT, "price_minus_cap_scale": r(P2930_INPUT - CAP, 2),
        "short_gw": r(_short / 1000.0, 1), "short_prior_gw": r(A30["short_prior_mw"] / 1000.0, 1),
        "short_ratio_to_prior": r(_short / A30["short_prior_mw"], 2),
        "new_gen_gw": r(A30["new_gen_mw"] / 1000.0, 2), "new_gen_prior_gw": r(A30["new_gen_prior_mw"] / 1000.0, 2),
        "irm_cleared_pct": r(100 * A30["irm_cleared"], 1), "irm_target_pct": r(100 * A30["irm_target"], 1),
        "offered_change_gw": r((A30["offered_mw"] - A30["offered_prior_mw"]) / 1000.0, 1),
        "rent_change_2029_30_m": {co: r(CO[co]["mw_used"] * (P2930_INPUT - CAP) * 365 / 1e6, 0) for co in CO},
        "rule": {"plant_owner_rent_2029": "open" if _open else "capped",
                 "shortfall": ("up to about 7 GW: no change" if _short <= 7000.0 else
                               "above 10 GW: the risk of a state hold rises" if _short >= 10000.0 else
                               "between 7 and 10 GW: watch"),
                 "k_after_the_collar": "at the cap: our P50 (%s) stays" % K_OURS["p50"] if P2930_INPUT >= CAP else "below the cap: see the signal rows"},
    }


DISPLAY = {"_about": "Rounded half-up once from the raw values, to the places that the doc and the summary report show.",
           "companies": {co: show(co) for co in CO}, "k_uncapped": r(K_UNCAPPED, 1), "k_ours": K_OURS,
           "together": {"share_of_pjm_cleared_pct": r(100 * mw_rep_total / P["auction_2028_29"]["cleared_mw"], 0),
                        "rent_full_year_b": r(full_total, 1),
                        "share_of_rent_model_capacity_part_pct": r(100 * full_total / cap_part_p50, 0)},
           "private": {"per_kw": {k_: r(v, 0) for k_, v in per_kw.items()}, "lock_pv_per_kw": r(lock_pv_kw, 0),
                       "post_pv_per_kw": r(post_pv_kw, 0), "premium_per_kw": {k_: r(v, 0) for k_, v in prem.items()},
                       "premium_scaled_per_kw": {k_: r(v, 0) for k_, v in prem_scaled.items()},
                       "rough_k": {k_: r(v, 1) for k_, v in k_private.items()},
                       "rough_k_scaled": {k_: r(v, 1) for k_, v in k_private_scaled.items()}}}

if DETAIL_SHOW:
    DISPLAY["wp144"] = DETAIL_SHOW
if PRICE_MOVES:
    DISPLAY["wp146"] = {co: {
        "price": v["price"], "price_date": v["price_date"], "price_kind": v["price_kind"],
        "previous": v["previous"], "previous_date": v["previous_date"], "move_pct": r(100 * v["move"], 1),
        "before_result": None if v["before_result"] is None else r(v["before_result"], 2),
        "before_result_date": v["before_result_date"], "before_result_implied": v["before_result_implied"],
        "run_up_pct": None if v["run_up"] is None else r(100 * v["run_up"], 1),
        "after_result": v["after_result"], "after_result_date": v["after_result_date"],
        "after_result_kind": v["after_result_kind"],
        "reaction_pct": None if v["reaction"] is None else r(100 * v["reaction"], 1),
        "level_k0": r(v["level_k0"], 0), "level_ours_p50": r(v["level_ours_p50"], 0),
        "price_to_level_k0_pct": r(100 * v["price_to_level_k0"], 1),
        "price_to_level_ours_p50_pct": r(100 * v["price_to_level_ours_p50"], 1), "side_k0": v["side_k0"],
        "irr_previous_price_pct": {k_: r(100 * x, 1) for k_, x in v["irr_previous_price"].items()},
        "other_quotes": [{"price": q["price"], "kind": q["kind"], "price_to_level_k0_pct": r(100 * q["price_to_level_k0"], 1),
                          "irr_k0_pct": r(100 * q["irr_k0"], 1), "irr_ours_p50_pct": r(100 * q["irr_ours_p50"], 1)}
                         for q in v["other_quotes"]],
    } for co, v in PRICE_MOVES.items()}
DISPLAY["k_by_hurdle"] = {"_about": "WP146: the k that the price pays for at each hurdle, 2 places; step_per_point: the move in k "
                                    "for one point of the cost of equity around 10% (from 9% to 10%, from 10% to 11%).",
                          "by_company": {co: {h_: r(v, 2) for h_, v in K_BY_HURDLE[co].items()} for co in CO},
                          "step_per_point": {co: [r(K_STEP[co]["down"], 2), r(K_STEP[co]["up"], 2)] for co in CO},
                          "gap_ours_p10_p90": r(K_GAP_OURS, 1)}

# WP135: contracts approved after the guides, sized per $10/MWh of premium over the wholesale price (not in the valuation)
NEW_CONTRACTS = {}
for co in S["companies"]:
    for c in S["companies"][co].get("new_contracts", []):
        mwh_full = c["mw"] * 8760.0 * c["capacity_factor"]
        per10_full = mwh_full * 10.0 / 1e6                       # $M a year per $10/MWh at full ramp
        guide = S["companies"][co]["fcf_guide_b"]["2027"]
        NEW_CONTRACTS.setdefault(co, []).append({
            "id": c["id"], "what": c["what"], "mw": c["mw"], "ramp": c["ramp"], "capacity_factor": c["capacity_factor"],
            "twh_a_year_at_full_ramp": r(mwh_full / 1e6, 2),
            "usd_m_a_year_per_10_per_mwh_at_full_ramp": r(per10_full, 1),
            "usd_a_share_per_10_per_mwh_at_full_ramp": r(per10_full / S["companies"][co]["shares_m"]["value"], 2),
            "share_of_2027_guide_mid_per_10_per_mwh": r(per10_full / ((guide[0] + guide[1]) / 2.0 * 1000.0), 4),
            "usd_m_a_year_per_10_per_mwh_at_the_first_step": r(c["ramp"][0][1] * 8760.0 * c["capacity_factor"] * 10.0 / 1e6, 1),
            "approved": c["approved"], "label": c["label"], "basis": c["basis"]})

OUT = {
    "_about": "WP70: what the share prices of Constellation, Vistra, Talen and NRG pay for, against the rent model's PJM "
              "capacity path. Every number here is E (computed); inputs carry their own labels in ipp_street.json.",
    "as_of": S["as_of"], "valuation_date": S["valuation_date"],
    "valuation": {"cost_of_equity": RATES, "growth": GROWTHS, "tax_rate": TAX, "hurdle": HURDLE, "price_band": BAND,
                  "basis": V["basis"]},
    "rent_model": {"normal": NORMALS, "k_2030": K_OURS, "ai_share": AI_SHARE, "capacity_part_rent_b": CAP_PART_OUT["rent_b"],
                   "link_rent_now_b": GO_OUT["rent_now_b"], "link_rent_2030_b": GO_OUT["rent_path_b"]["2030"],
                   "state_used": GO_OUT["state_used"]},
    "pjm": {"cap": CAP, "floor": FLOOR, "collar_end": P["collar_end"], "p2930_used": P2930_INPUT,
            "p2930_label": next(d for d in DYS if d["dy"] == "2029/30")["label"],
            "uncapped_2028_29": UNC["2028/29"], "uncapped_year_used": UNC_DY, "uncapped_used": UNC[UNC_DY],
            "k_uncapped": r(K_UNCAPPED, 3)},
    "paths": {p_: {"k": r(v, 3), "text": PATH_TEXT[p_]} for p_, v in PATHS.items()},
    "levels_at_hurdle": {"_about": "WP78: the value per share at the hurdle (10%) on each path after the collar: the price at "
                                   "or below which a buyer earns at least 10% a year on that path. It does not depend on the "
                                   "price. E.",
                         "per_share": {co: {p_: r(v, 4) for p_, v in LEVELS[co].items()} for co in CO}},
    "levels_by_hurdle": {"_about": "WP79: the value per share at hurdles of 8-12% a year with no capacity rent after the "
                                   "collar (k0) and with our P50 held (ours_p50, k = 0.9). It does not depend on the "
                                   "price. E.",
                         "per_share": {co: {h_: {p_: r(v, 4) for p_, v in d.items()} for h_, d in HB_LEVELS[co].items()}
                                       for co in CO}},
    "companies": RESULTS, "together": TOGETHER, "private_market": PRIVATE, "signals": S["signals"], "display": DISPLAY,
    "new_contracts": NEW_CONTRACTS,
    "price_moves": {"_about": "WP146: the share prices around the 2029/30 result. Facts: ipp_street.json (F2). Moves, levels and "
                              "returns: computed here (E), as fractions.",
                    "by_company": {co: {k_: (r(x, 6) if isinstance(x, float) else
                                             ({a_: r(b_, 6) for a_, b_ in x.items()} if isinstance(x, dict) else
                                              ([{a_: (r(b_, 6) if isinstance(b_, float) else b_) for a_, b_ in q.items()} for q in x]
                                               if isinstance(x, list) else x)))
                                        for k_, x in v.items()} for co, v in PRICE_MOVES.items()}},
    "k_by_hurdle": {"_about": "WP146: the k that each price pays for at each hurdle of the band, and its move per point of the "
                              "cost of equity around 10%, against the gap between our P10 and P90 (E).",
                    "by_company": {co: {h_: r(v, 4) for h_, v in K_BY_HURDLE[co].items()} for co in CO},
                    "step_per_point": {co: {k_: r(v, 4) for k_, v in K_STEP[co].items()} for co in CO},
                    "gap_ours_p10_p90": r(K_GAP_OURS, 4)},
    "result_2029_30": RESULT,
    "detail_2029_30": DETAIL,
    "checks": checks, "checks_failed": failed,
}
os.makedirs(os.path.join(ROOT, "supply/power_street/out"), exist_ok=True)
with open(os.path.join(ROOT, "supply/power_street/out/ipp_check.json"), "w", encoding="utf-8") as f:
    json.dump(OUT, f, indent=1, ensure_ascii=False)


# ------------------------------------------------------------------ markdown summary
def ip(x, n=1):
    return "n/a" if x is None else pct(x, n)


def money(x, n=0):
    """$ text; a steady price below zero means nothing as a price, so it reads 'below $0'."""
    return "below $0" if x < 0 else "$" + hu(x, n)


def hu_c(x):
    """Whole number, half-up once from the raw value, with thousands separators."""
    return "{:,}".format(int(Decimal(hu(x, 0))))


def signed(x, n=1):
    return ("+" if x >= 0 else "-") + hu(abs(x), n)


P2930_LABEL = next(d for d in DYS if d["dy"] == "2029/30")["label"]
def gap_shown(a, b, n=1):
    """A shown difference in points: the difference of the two shown percents (WP108, the WP43 rule), so 11.4%
    against 10.2% reads +1.2, not the +1.3 of the raw difference."""
    d = Decimal(hu(100 * a, n)) - Decimal(hu(100 * b, n))
    return ("+" if d >= 0 else "-") + str(abs(d))


most = max(CO, key=lambda co: RAW[co]["stake_share"])
k_priv = PRIVATE["rough_k_private_range"]
near0 = [CO[co]["name"] for co in CO if -1.0 <= RAW[co]["k_at_hurdle"] < 0.25]
below_outside = [n_ for n_ in near0 if all(RAW[co]["k_at_hurdle"] < min(k_priv[0], K_UNCAPPED) for co in CO
                                           if CO[co]["name"] == n_)]
L = ["# PJM plant owners: what the share prices pay for, against our capacity path (as of %s)" % S["as_of"], "",
     "Inputs: supply/power_street/inputs/ipp_street.json (labels F, F2, E, S there); every number computed here is E. "
     "Source: supply/power_street/ipp_check.py. Numbers here are rounded half-up once, from the raw values.", "",
     "k = the share of the capacity rent at the cap that lasts after the collar ends on %s. k = 0: the price returns to "
     "normal ($%s/MW-day); k = 1: it stays at the cap ($%s) for good. The rent model's 2030 multiplier is %s / %s / %s "
     "(P10 / P50 / P90); PJM's own run of the %s auction without the collar cleared at $%s, which is k = %s. "
     "Central: cost of equity %s, growth %s, tax %s. The 2029/30 price is $%s (%s) until the result of 22 December."
     % (P["collar_end"], hu(NORMAL, 0), hu(CAP, 0), K_OURS["p10"], K_OURS["p50"], K_OURS["p90"], UNC_DY, hu(UNC[UNC_DY], 2),
        hu(K_UNCAPPED, 2), pct(R_MID, 0), pct(G_MID, 0), pct(TAX, 0), hu(P2930_INPUT, 2), P2930_LABEL), "",
     "## Result (E)", "",
     "- The return at today's price if the rent model's P50 holds after the collar (k = %s), against a return to normal "
     "(k = 0): %s." % (K_OURS["p50"], "; ".join("%s %s against %s (%s points)" % (
         CO[co]["name"], ip(RAW[co]["irr"]["ours_p50"]), ip(RAW[co]["irr"]["k0"]), gap_shown(RAW[co]["irr"]["ours_p50"], RAW[co]["irr"]["k0"])) for co in CO)),
     "- What each price pays for at a %s cost of equity: %s." % (pct(HURDLE, 0), "; ".join(
         "%s k = %s (%s)" % (CO[co]["name"], hu(RAW[co]["k_at_hurdle"], 2), k_reading(RAW[co]["k_at_hurdle"])) for co in CO)),
     "- Most exposed: %s. The capacity rent is %s of its 2027 cash flow, and %s of its market value rests on the rent "
     "after the collar (the value at k = 1 less the value at k = 0)." % (
         CO[most]["name"], pct(RAW[most]["rent_share_of_2027_fcf"], 0), pct(RAW[most]["stake_share"], 0)),
     "- Outside readings: PJM's own uncapped run of %s means k = %s; the 2026 private plant sales mean k of about "
     "%s to %s (rough). %s" % (UNC_DY, hu(K_UNCAPPED, 1), hu(k_priv[0], 1), hu(k_priv[1], 1),
                               ("Both are above the k that the prices of %s pay for." % " and ".join(below_outside))
                               if below_outside else "Compare them with the k of each price below."), "",
     "## The four companies", "",
     "| Company | Price (date) | Market value ($B) | 2027 cash-flow guide, mid ($B) | Yield | Cleared MW used | "
     "Capacity rent at the cap ($B a year, before tax) | Rent after tax / 2027 cash flow |",
     "|---|---|---|---|---|---|---|---|"]
for co, c in CO.items():
    rw = RAW[co]
    L.append("| %s | $%s (%s) | %s | %s | %s | %s | %s | %s |" % (
        c["name"], hu(c["price"], 2), c["price_date"], hu(rw["market_value_b"], 1), hu(rw["fcf_guide_path_b"][2027], 3),
        pct(rw["fcf_yield_2027"]), "{:,}".format(int(hround(c["mw_used"]))), hu(rw["rent_full_year_pre_tax_b"], 2),
        pct(rw["rent_share_of_2027_fcf"], 0)))
L += ["", "Together: %s MW reported, %s of PJM's cleared 2028/29 capacity; capacity rent at the cap $%sB a year before tax, "
      "%s of the rent model's P50 capacity rent ($%sB)." % (
          "{:,}".format(int(mw_rep_total)), pct(mw_rep_total / P["auction_2028_29"]["cleared_mw"], 0), hu(full_total, 2),
          pct(full_total / cap_part_p50, 0), hu(cap_part_p50, 1)), "",
      "## The return at today's price, by the path after the collar", "",
      "| Company | " + " | ".join(PATH_TEXT[p_] for p_ in PATHS) + " |", "|---|" + "---|" * len(PATHS)]
for co, c in CO.items():
    L.append("| %s | %s |" % (c["name"], " | ".join(ip(RAW[co]["irr"][p_]) for p_ in PATHS)))
L += ["", "Grid of returns (growth %s, price +/-%s, variants): %s." % (
    " / ".join(pct(g, 0) for g in GROWTHS), pct(BAND, 0),
    "; ".join("%s k = 0 %s to %s, our P50 %s to %s" % (
        CO[co]["name"], ip(RAW[co]["grid_irr"]["k0"][0]), ip(RAW[co]["grid_irr"]["k0"][1]),
        ip(RAW[co]["grid_irr"]["ours_p50"][0]), ip(RAW[co]["grid_irr"]["ours_p50"][1])) for co in CO)), "",
      "## Entry levels at %s (WP78)" % pct(HURDLE, 0), "",
      "The value per share at the hurdle on each path: the price at or below which a buyer earns at least %s a year on "
      "that path. The levels do not depend on the share price." % pct(HURDLE, 0), "",
      "| Company | Price | " + " | ".join(PATH_TEXT[p_] for p_ in PATHS) + " |", "|---|---|" + "---|" * len(PATHS)]
for co, c in CO.items():
    L.append("| %s | $%s | %s |" % (c["name"], hu(c["price"], 2), " | ".join("$" + hu(LEVELS[co][p_], 0) for p_ in PATHS)))
L += ["", "## Entry levels by hurdle (WP79)", "",
      "The value per share at hurdles of 8-12%% a year with no capacity rent after the collar (k = 0) and with our P50 "
      "held (k = %s): k = 0 / our P50." % K_OURS["p50"], "",
      "| Company | Price | " + " | ".join(pct(h, 0) for h in HBAND) + " |", "|---|---|" + "---|" * len(HBAND)]
for co, c in CO.items():
    L.append("| %s | $%s | %s |" % (c["name"], hu(c["price"], 2), " | ".join(
        "$%s / $%s" % (hu(HB_LEVELS[co]["%.2f" % h]["k0"], 0), hu(HB_LEVELS[co]["%.2f" % h]["ours_p50"], 0)) for h in HBAND)))
L += ["", "## What the price pays for at a %s cost of equity" % pct(HURDLE, 0), "",
      "| Company | k | Reading | Steady capacity price ($/MW-day) | Value at stake after the collar (share of market value) | "
      "Each $10/MW-day after the collar | AI part of the stake (x %s) | Grid k (%d points) | Share of grid points at k >= 0 |" % (
          AI_SHARE[1], RAW["ceg"]["grid_k"]["points"]),
      "|---|---|---|---|---|---|---|---|---|"]
for co, c in CO.items():
    rw = RAW[co]
    L.append("| %s | %s | %s | %s | %s | %s | %s | %s to %s | %s |" % (
        c["name"], hu(rw["k_at_hurdle"], 2), k_reading(rw["k_at_hurdle"]), money(rw["steady_price"]),
        pct(rw["stake_share"], 0), pct(rw["per_10_share"]), pct(rw["stake_ai_share_p50"], 0), hu(rw["grid_k"]["min"], 2),
        hu(rw["grid_k"]["max"], 2), pct(rw["grid_k"]["share_at_or_above_0"], 0)))
notes = [(CO[co]["name"], RESULTS[co]["reading_note"]) for co in CO if RESULTS[co]["reading_note"]]
if notes:
    L += [""] + ["- %s (I): %s" % (n_, txt) for n_, txt in notes]
L += ["", "Normal sensitivity (k and the steady price are redefined around each normal):", ""]
for co, c in CO.items():
    L.append("- %s: %s." % (c["name"], "; ".join(
        "normal $%s: k %s, steady price %s, return %s (k = 0) to %s (k = 1), stake %s" % (
            nm, hu(row["k"], 2), money(row["steady_price"]), ip(row["irr_k0"]), ip(row["irr_k1"]), pct(row["stake_share"], 0))
        for nm, row in RAW[co]["normal_sensitivity"].items())))
if RESULT:
    assert RESULT["offered_change_gw"] < 0   # the md line says "fell"
    L += ["", "## The 2029/30 result (PJM, %s)" % RESULT["date"], "",
          "Facts (F): all of PJM cleared at the cap of $%s/MW-day; the auction is %s GW short of the reliability requirement (%s GW a year before, %sx); "
          "new generation and uprates %s GW (%s GW); reserve margin %s%% against a %s%% target; supply offered fell by %s GW." % (
              hu(RESULT["price"], 2), hu(RESULT["short_gw"], 1), hu(RESULT["short_prior_gw"], 1), hu(RESULT["short_ratio_to_prior"], 2),
              hu(RESULT["new_gen_gw"], 2), hu(RESULT["new_gen_prior_gw"], 2), hu(RESULT["irm_cleared_pct"], 1), hu(RESULT["irm_target_pct"], 1),
              hu(-RESULT["offered_change_gw"], 1)), "",
          "Lock effect (E): the result price is $%s above the $%s scale that k uses, so the rent for June 2029 to May 2030 changes by %s ($M, before tax). "
          "The returns and levels above already use the result price." % (
              hu(RESULT["price_minus_cap_scale"], 2), hu(CAP, 0),
              "; ".join("%s %s" % (CO[co]["name"], hu_c(RESULT["rent_change_2029_30_m"][co])) for co in CO)), "",
          "Reading by the rule (I): k after the collar: %s. Plant owners' 2029 rent in the rent model: %s. Shortfall: %s." % (
              RESULT["rule"]["k_after_the_collar"], RESULT["rule"]["plant_owner_rent_2029"], RESULT["rule"]["shortfall"])]
L += ["", "## Reading rule for the 2029/30 result (written before 22 December 2026; the rows are on the $%s scale)" % hu(CAP, 0), "",
      "Lock effect: the rent for June 2029 to May 2030 at the clearing price. Signal effect: k after the collar = our P50 "
      "(%s) x (price - normal) / (cap - normal) (S)." % K_OURS["p50"], "",
      "| Company | Clearing price | Rent change for 2029/30 ($M, before tax) | Return, k = 0 | Return, our P50 held | "
      "k after the collar on the signal | Return on the signal | Buy level at 10%, k = 0 (WP78) | Level at 10% on the signal (WP78) |",
      "|---|---|---|---|---|---|---|---|---|"]
for co, c in CO.items():
    for p_, row in RAW[co]["reading_rule_2029_30"].items():
        L.append("| %s | $%s | %s | %s | %s | %s | %s | $%s | $%s |" % (
            c["name"], p_, hu_c(row["rent_change_2029_30_m"]), ip(row["irr_k0"]), ip(row["irr_ours_p50"]),
            hu(row["k_signal"], 2), ip(row["irr_signal"]), hu(row["level_k0"], 0), hu(row["level_signal"], 0)))
L += ["",
      "- Backstop (F): if 2029/30 also clears more than one percentage point below the installed reserve margin (2027/28 "
      "and 2028/29 both did), PJM's tariff requires a Reliability Backstop Auction. PJM has asked FERC to waive it and to "
      "run its Reliability Backstop Procurement instead, from 1 March 2027 (filing ER27-454, 9 November 2026): charges go "
      "to the load-serving entities of new large loads, which can offset them with contracts of five years or more for "
      "new capacity. Either way new supply comes outside the auction, which lowers k.",
      "- The rent model's own rule (WP46, README): at the cap with a shortfall of up to about 7 GW, no change; 10-15 GW "
      "short, the risk of a state hold rises; below about $300/MW-day, or more than about 2 GW of new generation, the plant "
      "owners' 2029 rent goes from capped to open.",
      "- After the result (done in WP132 and WP144): the clearing price is in ipp_street.json (delivery year 2029/30, "
      "label F), and each company's 2029/30 cleared MW is in its cleared_mw_2029_30 block (F2); see the WP144 section.", "",
      "## Private-market cross-check (rough)", "",
      "Prices per kW (deal value over nameplate): %s." % "; ".join(
          "%s $%s" % (deals[k_]["short"], hu_c(v)) for k_, v in per_kw.items()),
      "",
      "PJM premium of the all-PJM plants: %s." % "; ".join(
          ("against %s $%s per kW (scaled to a fleet with no PJM plants: $%s)" % (deals[k_]["short"], hu_c(v),
                                                                                  hu_c(prem_scaled[k_])))
          if deals[k_]["in_pjm_share"] > 0 else "against %s $%s per kW" % (deals[k_]["short"], hu_c(v))
          for k_, v in prem.items()),
      "",
      "Capacity rent per kW of nameplate: $%s a year before tax; to May 2030, worth $%s per kW after tax at the deal date; "
      "after the collar, kept for good, $%s per kW. Rough k paid by the private buyers (premium less the rent to May 2030, "
      "over the rent after it): %s; range %s to %s. %s" % (
          hu(rent_kw_year, 1), hu(lock_pv_kw, 0), hu(post_pv_kw, 0), "; ".join(
              ("against %s %s (scaled %s)" % (deals[k_]["short"], hu(k_private[k_], 2), hu(k_private_scaled[k_], 2)))
              if deals[k_]["in_pjm_share"] > 0 else "against %s %s" % (deals[k_]["short"], hu(k_private[k_], 2))
              for k_ in prem), hu(k_priv[0], 2), hu(k_priv[1], 2), PRIVATE["basis"]), "",
      "## Signals", "", "| Signal | Label | Reading |", "|---|---|---|"]
for sg in S["signals"]:
    L.append("| %s | %s | %s |" % (sg["what"], sg["label"], sg["reading"]))
if NEW_CONTRACTS:
    L += ["", "## Contracts approved after the guides (sized per $10/MWh of premium; not in the valuation)", "",
          "| Company | Contract | MW at full ramp | TWh a year | $M a year per $10/MWh | $ a share | Share of the 2027 guide mid | $M a year at the first step |",
          "|---|---|---|---|---|---|---|---|"]
    for co, rows_ in NEW_CONTRACTS.items():
        for c in rows_:
            L.append("| %s | %s (approved %s; %s MW at %s to %s MW at %s) | %.0f | %.2f | %.1f | %.2f | %.1f%% | %.1f |" % (
                S["companies"][co]["name"], c["what"], c["approved"], "%.0f" % c["ramp"][0][1], c["ramp"][0][0], "%.0f" % c["ramp"][-1][1],
                c["ramp"][-1][0], c["mw"], c["twh_a_year_at_full_ramp"], c["usd_m_a_year_per_10_per_mwh_at_full_ramp"],
                c["usd_a_share_per_10_per_mwh_at_full_ramp"], r(100.0 * c["share_of_2027_guide_mid_per_10_per_mwh"], 1),
                c["usd_m_a_year_per_10_per_mwh_at_the_first_step"]))
    L += ["", "Basis [E]: MW x 8,760 hours x the capacity factor x $10/MWh, before tax. The contract prices are not public."]
if DETAIL_SHOW:
    def _c1(x):
        return "{:,.1f}".format(Decimal(hu(x, 1)))

    _sh = DETAIL_SHOW
    L += ["", "## PJM's detailed report on the 2029/30 auction (WP144, read on 28 December 2026)", "",
          "Inputs: PJM's auction report, results workbook, planning parameters and lists of resources in utility plans (F); "
          "the companies' own 2029/30 figures from search text (F2). Every number computed from them is E. The central "
          "valuation above keeps the 2028/29 cleared MW.", "",
          "Price without the collar, on the same offers (F; the ratio and k are E):", "",
          "| Delivery year | Price without the collar ($/MW-day) | Clearing price | Ratio | k on the $%s scale |" % hu(CAP, 0),
          "|---|---|---|---|---|"]
    for dy, row in UNC_ROWS.items():
        L.append("| %s | %s | %s | %s | %s |" % (dy, hu(row["price"], 2), hu(row["clearing_price"], 2),
                                                hu(row["ratio_to_clearing_price"], 2), hu(row["k"], 1)))
    L += ["", "For 2029/30 the run gives $%s in ComEd and $%s in MAAC and its child areas, and $%sB in all against $%sB. "
          "PJM does not know how offers would have changed without the collar." % (
              hu(UNC["comed_2029_30"], 2), hu(UNC["maac_2029_30"], 2), hu(UNC["value_b_2029_30"], 1), hu(_A30["value_b"], 1)), "",
          "Capacity in utility plans (FRR), MW of UCAP (E from PJM's tables; PJM gives whole MW before 2029/30):", "",
          "| Delivery year | Auction offers | Auction offers plus all FRR commitments | All FRR commitments | FRR obligation | "
          "Above the obligation |", "|---|---|---|---|---|---|"]
    for dy in _dys:
        _obl = {"2028/29": _A29["frr_mw"], "2029/30": _t["frr_obligation_mw"]}.get(dy)
        _abv = {"2028/29": ABOVE_PRIOR, "2029/30": ABOVE}.get(dy)
        _tot = _off_rows if dy == "2029/30" else _f["by_type_offered_total_mw"][dy]
        L.append("| %s | %s | %s | %s | %s | %s |" % (
            dy, _c1(_f["rpm_offered_mw"][dy]), _c1(_tot) if dy == "2029/30" else hu_c(_tot), _c1(FRR_ALL[dy]),
            "n/a" if _obl is None else _c1(_obl), "n/a" if _abv is None else _c1(_abv)))
    L += ["", "PJM's shortfall of %s MW '%s'. Counting that capacity, the shortfall is %s GW (2028/29: %s GW against %s GW "
          "as PJM states it). The capacity above the obligation would carry %s GW of forecast peak at the pool requirement "
          "(%s); PJM says the plans hold it '%s'. Installed capacity in the plans: %s GW, from %s GW (F)." % (
              _c1(_t["short_mw"]), _f["quote_excludes"], hu(SHORT_PLANS / 1000.0, 1), hu(SHORT_PLANS_PRIOR / 1000.0, 1),
              hu(_A29["short_mw"] / 1000.0, 1), hu(ABOVE / _t["fpr"] / 1000.0, 1), _t["fpr"], _f["quote_future_load"],
              hu(_f["icap_commitments_mw"]["2029/30"] / 1000.0, 1), hu(_f["icap_commitments_mw"]["2028/29"] / 1000.0, 1)), "",
          "Bridge of the shortfall (MW of UCAP): %s for 2028/29; requirement up %s; FRR obligation up %s (it lowers the "
          "shortfall); auction cleared down %s (offered down %s, not cleared up %s); %s for 2029/30. The capacity that the "
          "plans hold above the obligation rose by %s of the rise of the shortfall." % (
              _c1(BRIDGE["short_prior_mw"]), _c1(BRIDGE["requirement_up_mw"]), _c1(BRIDGE["frr_obligation_up_mw"]),
              _c1(BRIDGE["cleared_down_mw"]), _c1(BRIDGE["of_which_offered_down_mw"]), _c1(BRIDGE["of_which_uncleared_up_mw"]),
              _c1(BRIDGE["short_mw"]), pct((ABOVE - ABOVE_PRIOR) / (_t["short_mw"] - _A29["short_mw"]), 0)), ""]
    if CAUSES:
        L += ["Why offers fell, in PJM's words (F): '%s' The pool-wide accredited UCAP factor fell from %s%% to %s%% (F). "
              "PJM's statements in the press (F2, %s): about %s GW less supply cleared than in the auction before, of which "
              "%s GW from lower average accreditation; demand response offered and cleared down about %s GW; %s; PJM is most "
              "concerned about %s." % (
                  CAUSES["quote"], hu(_t["pool_factor_prior_pct"], 1), hu(_t["pool_factor_pct"], 1), CAUSES["press"]["date"],
                  hu(CAUSES["press"]["cleared_lower_gw"], 0), hu(CAUSES["press"]["of_which_lower_accreditation_gw"], 0),
                  hu(CAUSES["press"]["demand_response_lower_gw"], 0), CAUSES["press"]["outage_warning"],
                  CAUSES["press"]["areas_of_most_concern"]), ""]
    L += [
          "Resources named in the 2029/30 plans (%s) and not in the 2028/29 plans (%s): %s. No longer named: %s. %s" % (
              _f["lists"]["as_of_2029_30"], _f["lists"]["as_of_2028_29"], "; ".join(_f["lists"]["new"]),
              "; ".join(_f["lists"]["gone"]), _f["lists"]["note"]), "",
          "Local balance (F; the gap and the cover are E): internal resources cleared against the area's base obligation "
          "(PS, DPL and ATSI are PJM's 'equivalent' areas in the workbook).", "",
          "| Area | Base obligation (MW) | Internal resources cleared (MW) | Cleared less obligation (MW) | Cover |",
          "|---|---|---|---|---|"]
    for a, row in sorted(LOCAL.items(), key=lambda kv: kv[1]["internal_less_obligation_mw"]):
        L.append("| %s | %s | %s | %s | %s |" % (a, _c1(row["obligation_mw"]), _c1(row["internal_cleared_mw"]),
                                                ("-" if row["internal_less_obligation_mw"] < 0 else "+") +
                                                _c1(abs(row["internal_less_obligation_mw"])), pct(row["cover"], 0)))
    L += ["", "Large-load adjustments in the 2029/30 forecast peak (the planning parameters' adder, F) against Table B-9b of "
          "the 2026 load forecast for summer 2029 (F): %s MW against %s MW. %d zones are equal; these differ: %s. PJM's "
          "files do not say why (the workbook points to Manual 19, Attachment B). The FRR load in the forecast peak is %s MW, "
          "all in the AEP zone; %s MW of the adder is FRR load and %s MW is in the auction's load." % (
              hu_c(LA_TOTAL["adder_mw"]), hu_c(LA_TOTAL["b9b_2029_mw"]),
              sum(1 for row in LA_CMP.values() if abs(row["adder_less_b9b_mw"]) <= 0.5),
              "; ".join("%s %s against %s" % (z, hu_c(row["adder_mw"]), hu_c(row["b9b_2029_mw"]))
                        for z, row in LA_CMP.items() if abs(row["adder_less_b9b_mw"]) > 0.5),
              _c1(_frr_load), _c1(LA_TOTAL["frr_part_mw"]), _c1(LA_TOTAL["rpm_part_mw"])), "",
          "The four companies in 2029/30 (F2; revenue and shares are E):", "",
          "| Company | Cleared MW 2028/29 | Cleared MW 2029/30 | Change | Capacity revenue at $%s ($B) | Share of PJM's cleared |"
          % hu(P2930_INPUT, 2), "|---|---|---|---|---|---|"]
    for co, row in COMP30.items():
        L.append("| %s | %s | %s | %s (%s%%) | %s | %s |" % (
            CO[co]["name"], hu_c(row["mw_2028_29"]), hu_c(row["mw_2029_30"]),
            ("-" if row["change_mw"] < 0 else "+") + hu_c(abs(row["change_mw"])),
            ("-" if row["change_share"] < 0 else "+") + hu(abs(100 * row["change_share"]), 0),
            hu(row["revenue_2029_30_b"], 2), pct(row["share_of_pjm_cleared"], 1)))
    L += ["", "Together: %s MW, %s of PJM's cleared 2029/30 capacity. Talen's figure leaves out capacity agreements of about "
          "%s GW for 2029/30 (F2), of which the search text itemizes %s GW." % (
              hu_c(_mw30), pct(_mw30 / _t["cleared_mw"], 0), hu(AGREEMENT["total_2029_30_mw"] / 1000.0, 1),
              hu(AGREEMENT["itemized_mw"] / 1000.0, 2)), "",
          "Talen's seven-year agreement (F2; the price is E): %s MW for %s to %s for about $%sM a year is about $%s per "
          "MW-day (365 days), %s above the 2029/30 cap, and k = %s on the model's scale; %d of its %d delivery years are "
          "after the collar. The MW basis (UCAP or installed) is not stated." % (
              hu_c(AGREEMENT["mw"]), AGREEMENT["first"], AGREEMENT["last"], hu(AGREEMENT["revenue_m_a_year"], 0),
              hu(AG_PRICE, 0), pct(AG_PRICE / P2930_INPUT - 1.0, 0), hu(AGREEMENT["k"], 1),
              AGREEMENT["delivery_years_after_the_collar"], AGREEMENT["delivery_years"]), "",
          "Returns on the 2029/30 MW basis (a sensitivity; the same MW in every year, as in the central case):", "",
          "| Company | MW, central | Basis | MW | Return at k = 0 (central) | Return at our P50 (central) | k at %s |"
          % pct(HURDLE, 0), "|---|---|---|---|---|---|---|"]
    for co, v in SENS.items():
        for b_, row in v["bases"].items():
            L.append("| %s | %s | %s | %s | %s (%s) | %s (%s) | %s |" % (
                CO[co]["name"], hu_c(v["mw_central"]),
                "2029/30 cleared" if b_ == "cleared_2029_30" else "2029/30 cleared plus capacity agreements",
                hu_c(row["mw"]), ip(row["irr_k0"]), ip(v["irr_k0_central"]), ip(row["irr_ours_p50"]),
                ip(v["irr_ours_p50_central"]), hu(row["k_at_hurdle"], 2)))
    L += ["", "No company changes side of the %s hurdle on either path: %s. For Talen the true case is between the two "
          "bases: the agreements are fixed for one, three and seven delivery years, so part of that revenue does not "
          "return to normal at k = 0." % (pct(HURDLE, 0), "true" if SIDES_SAME else "false")]
L += ["", "## Limits", "",
      "- The cash-flow guides include energy margins that rose with AI load (higher forward power prices) and nuclear "
      "contract premiums; the check treats all cash flow other than the capacity rent as lasting. If part of it is also "
      "temporary, the price pays for even less rent after the collar than k shows.",
      "- k depends on the cost of equity: around 10%%, one point on the cost of equity moves k by %s-%s for Vistra and %s-%s "
      "for Talen, against a gap of %s between our P10 and P90 (see the grid). The return on each path needs no cost of "
      "equity; read it first. (Corrected on 2026-12-29, WP146: this line said before that one point moves k by more than "
      "that gap.)" % (hu(min(K_STEP["vst"].values()), 2), hu(max(K_STEP["vst"].values()), 2),
                      hu(min(K_STEP["tln"].values()), 2), hu(max(K_STEP["tln"].values()), 2), hu(K_GAP_OURS, 1)),
      "- Prices are the newest dated figures found in search text (F2): %s. Share counts are from the latest filings found "
      "(Constellation's is from 30 April 2026)." % "; ".join(
          "%s %s (%s)" % (CO[co]["name"], CO[co]["price_date"], S["companies"][co]["price"].get("kind", "close")) for co in CO),
      "- Constellation's and Talen's later-year cash flows are their own outlooks (F2) with our splits (E); Vistra's and "
      "NRG's later years grow at g from the 2027 guide (E).",
      "- Cleared MW for 2028/29 stands in for every year; Vistra's figure adds an estimate for the Cogentrix plants (E). "
      "The 2029/30 figures, and the returns on that basis, are in the WP144 section.",
      "", "Checks failed: %d" % len(failed)]
if PRICE_MOVES:
    def _pc(x):
        return "n/a" if x is None else ("%s%s%%" % ("+" if x > 0 else "", hu(100 * x, 1)))
    M = ["", "## The share prices after the 2029/30 result (WP146)", "",
         "Facts (F2, search text) are in the input; every move is computed here (E). The run-up is the move from the earlier "
         "price of the check to the last price before the result of 22 December; the reaction is the move from that price to "
         "the newest figure after the result.", "",
         "| Company | Earlier price | Price of the check | Move | Before the result | Run-up | Reaction | Level at k = 0 | "
         "Price to the level |", "|---|---|---|---|---|---|---|---|---|"]
    for co, v in PRICE_MOVES.items():
        M.append("| %s | $%s (%s) | $%s (%s; %s) | %s | %s | %s | %s | $%s | %s |" % (
            CO[co]["name"], hu(v["previous"], 2), v["previous_date"], hu(v["price"], 2), v["price_date"], v["price_kind"],
            _pc(v["move"]),
            "n/a" if v["before_result"] is None else "$%s (%s%s)" % (hu(v["before_result"], 2), v["before_result_date"],
                                                                     ", implied" if v["before_result_implied"] else ""),
            _pc(v["run_up"]), _pc(v["reaction"]), hu(v["level_k0"], 0), _pc(v["price_to_level_k0"])))
    for co, v in PRICE_MOVES.items():
        for q in v["other_quotes"]:
            M.append("")
            M.append("%s, another figure of the search text: $%s (%s). At that price the level at k = 0 is %s away, and the return "
                     "is %s%% a year at k = 0 and %s%% on our P50." % (CO[co]["name"], hu(q["price"], 2), q["kind"],
                                                                     _pc(q["price_to_level_k0"]), hu(100 * q["irr_k0"], 1),
                                                                     hu(100 * q["irr_ours_p50"], 1)))
    L[-2:-2] = M
with open(os.path.join(ROOT, "supply/power_street/out/ipp_check.md"), "w", encoding="utf-8") as f:
    f.write("\n".join(L) + "\n")

for co in CO:
    rw = RAW[co]
    print(CO[co]["name"], "| mv", r(rw["market_value_b"], 2), "| yield", r(rw["fcf_yield_2027"], 4), "| rent full",
          r(rw["rent_full_year_pre_tax_b"], 3), "| rent share", r(rw["rent_share_of_2027_fcf"], 3), "| k", r(rw["k_at_hurdle"], 3),
          "| P*", r(rw["steady_price"], 1), "| stake", r(rw["stake_share"], 3), "| per10", r(rw["per_10_share"], 4))
    print("   irr:", {p_: None if v is None else r(v, 4) for p_, v in rw["irr"].items()})
    print("   grid k:", {k_: (r(v, 3) if isinstance(v, float) else v) for k_, v in rw["grid_k"].items()},
          "| grid irr:", {k_: (v if k_ == "points" else [r(x, 4) for x in v]) for k_, v in rw["grid_irr"].items()})
    print("   normal:", {nm: (r(row["k"], 3), r(row["steady_price"], 1)) for nm, row in rw["normal_sensitivity"].items()})
    print("   rule:", {p_: (r(row["rent_change_2029_30_m"], 1), r(row["irr_signal"], 4)) for p_, row in rw["reading_rule_2029_30"].items()})
print("together:", TOGETHER)
print("private:", {k_: v for k_, v in PRIVATE.items() if k_ != "basis"})
print("k uncapped", r(K_UNCAPPED, 3), "| k ours", K_OURS)
print("checks failed %d" % len(failed), failed)
