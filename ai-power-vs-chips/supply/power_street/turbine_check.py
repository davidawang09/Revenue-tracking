#!/usr/bin/env python3
"""
WP68 (2026-12-19): the turbine makers. What the share prices of GE Vernova and Siemens Energy pay for,
against the rent model's turbine path.

Question: the rent model (WS23) has the gas-turbine rent rising to 2029-2030, because orders priced in
2025-2027 reach revenue only then (the order book), while new-order prices fall from 2028, when power turns
loose. How much of that rent does each maker's share price already pay for, and for how long?

Method
  1. Our margin path in a covered segment: margin(t) = normal + (now - normal) x m(t). m(t) is the link's
     rent path over (rent now x volume index): the reported excess-margin multiplier of the rent model
     (1.24, 1.45, 1.68, 1.67 for turbines at the P50, 2027-2030). P10 and P90 use the link's own quantiles;
     'now' and 'normal' are the rent model's mid values for the part. The turbines link sets GE Vernova
     Power and Siemens Energy Gas Services. The transformers link sets GE Vernova Electrification and
     Siemens Energy Grid Technologies in the 'both links' case only.
  2. Earnings, 2026-2030 (GE Vernova: adjusted EBITDA, segment sum; Siemens Energy: profit before special
     items, fiscal years to September, FY2027 set against calendar 2027): the company case (every segment at
     the company's guides and targets) and our cases (the covered segments on our path, every other segment
     at the company's targets). Revenue follows the company-based path in every case.
  3. Value of the business = cash conversion x earnings in 2027-2030 (Siemens Energy: the part of FY2027
     still to come, then FY2028-FY2030), discounted at mid-year from the valuation date; then the lock
     years (2031-2032) with the 2030 rent held, because the order books are full to 2032; then a perpetuity
     on N + k x R that grows at g from the end of the lock. R = the covered segments' 2030 rent (revenue x
     (margin - normal)); N = 2030 earnings less R. k solves value = enterprise value: k = 0 means no rent
     after the order book; k = 1 means the 2030 rent kept for good. Implied steady margin in the covered
     segment = normal + k x (its 2030 margin - normal).
  4. Grid: discount rate x growth x cash conversion x price x shares x net cash (486 points). Multiples
     on the Street's, the company's and our numbers. Signals: company statements against the model.
  5. Normal-margin test: the rent model's normal margin (GE Vernova Power 11%, Siemens Energy Gas Services
     10%) is set instead at the segment's own recent margin (GE Vernova Power 12.5% in 2024 and 14.7% in
     2025; Gas Services 13% in FY2025), on our P50 path. A higher normal lowers our margin path (the
     multiplier is above 1) and the rent, so k rises; the steady margin the price needs moves less.
  6. Backlog reading (WP69, for the January 2027 call): X = the 2026 change in the average contribution margin of
     Power's equipment backlog, in points (2025: +11). Power margin = the company's path + equipment share x weight x X,
     with services margins and the fixed-cost ratio held (weights 0, 0.5, 1 and 1 in 2027-2030: the 2026 change is not
     for 2027 deliveries). The bar is the X at which the 2029-2030 Power margin meets our P50 path; k, the steady margin
     and the value follow for each X in the input. Check: the company's own 2028 outlook implies a pass-through near
     the 2028 equipment share.
  7. Buyer's return (WP77): the discount rate at which the value with k = 0 (no rent after the order book) and
     with k = 1 (the 2030 rent kept for good) equals the enterprise value, at central growth and cash conversion,
     no net cash. It needs no discount rate as an input, so the book check (book_check.py) can set it beside the
     other market checks. The book check also reads k at a 10% rate (HURDLE), the rate the other checks use; the
     central rate here stays 9%.

Labels: inputs carry their own labels in turbine_street.json (F, F2, E); every number computed here is E.
Reads: supply/power_street/inputs/turbine_street.json; supply/rent/inputs/rent_inputs.json;
supply/rent/out/rent_balance.json.
Writes: supply/power_street/out/turbine_check.json and supply/power_street/out/turbine_check.md.
Run from ai-power-vs-chips/:  python3 -I supply/power_street/turbine_check.py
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


def keep(x, n=3):
    return x


S = J("supply/power_street/inputs/turbine_street.json")
RI = J("supply/rent/inputs/rent_inputs.json")
RB = J("supply/rent/out/rent_balance.json")

VAL = date.fromisoformat(S["valuation_date"])
YALL = ("2026", "2027", "2028", "2029", "2030")
YEARS = YALL[1:]
QS = ("p10", "p50", "p90")
V = S["valuation"]
LOCK = V["lock_years_after_2030"]
RATES, GROWTHS = V["discount_rate"], V["growth"]
R_MID, G_MID = RATES[1], GROWTHS[1]
G_TAIL = V["services_growth_case"]


def years_to(d):
    return (d - VAL).days / 365.25


def link_out(lid):
    return next(x for x in RB["rent_links"] if x["id"] == lid)


def link_in(lid):
    return next(x for x in RI["links"] if x["id"] == lid)


def part_in(lid, who):
    return next(p for p in link_in(lid)["parts"] if p["who"] == who)


def multipliers(lid, scale=1.0):
    """Reported excess-margin multiplier by quantile and year: rent path / (rent now x volume index).
    scale < 1 shrinks the rise above 1 (the 'orders stop in 2028' case: order-book multiple 1.3 against 1.7)."""
    L = link_out(lid)
    out = {}
    for i, q in enumerate(QS):
        out[q] = {y: 1.0 + scale * (L["rent_path_b"][y][i] / (L["rent_now_b"][i] * L["volume_index_p50"][y]) - 1.0)
                  for y in YEARS}
    return out


def margin_path(now, normal, mult):
    return {y: normal + (now - normal) * mult[y] for y in YEARS}


def by_year(arr):
    assert len(arr) == len(YALL)
    return dict(zip(YALL, arr))


# ------------------------------------------------------------------ the rent model's links and parts
MT = multipliers("turbines")
MX = multipliers("transformers")
STOP = RI["cases"]["power_orders_stop_in_2028"]
STOP_MULT = STOP["over"]["turbines"]["backlog_mult"][1]
BASE_MULT = link_in("turbines")["forward"]["backlog_mult"][1]
STOP_SCALE = (STOP_MULT - 1.0) / (BASE_MULT - 1.0)
MT_STOP = multipliers("turbines", STOP_SCALE)

G = S["gev"]
SE = S["siemens_energy"]
PW = part_in("turbines", "GE Vernova Power")
GS = part_in("turbines", "Siemens Energy Gas Services")
GT = part_in("transformers", "Siemens Energy Grid Technologies")
EL = part_in("transformers", G["rent_parts"]["electrification"]["who"])
PW_NOW, PW_NORMAL = PW["margin_now"][1], PW["margin_normal"][1]
GS_NOW, GS_NORMAL = GS["margin_now"][1], GS["margin_normal"][1]
GT_NOW, GT_NORMAL = GT["margin_now"][1], GT["margin_normal"][1]
EL_NOW, EL_NORMAL = G["rent_parts"]["electrification"]["margin_now"], EL["margin_normal"][1]

GP = {k: by_year(G["path"][k]) for k in ("power_revenue_b", "power_margin_company", "electrification_revenue_b",
                                         "electrification_margin_company", "wind_revenue_b", "wind_margin", "corporate_b")}
SP = {k: by_year(SE["path"][k]) for k in ("revenue_b", "margin_company", "gs_revenue_b", "gs_margin_company",
                                          "gt_revenue_b", "gt_margin_company")}


def gev_case(power_m=None, elec_m=None, covered=("power",), power_normal=None):
    """GE Vernova adjusted EBITDA by year ($B) and the 2030 rent of the covered segments."""
    pn = PW_NORMAL if power_normal is None else power_normal
    pm = dict(GP["power_margin_company"])
    pm.update(power_m or {})
    em = dict(GP["electrification_margin_company"])
    em.update(elec_m or {})
    E = {y: (GP["power_revenue_b"][y] * pm[y] + GP["electrification_revenue_b"][y] * em[y]
             + GP["wind_revenue_b"][y] * GP["wind_margin"][y] + GP["corporate_b"][y]) for y in YALL}
    rent = {}
    if "power" in covered:
        rent["power"] = GP["power_revenue_b"]["2030"] * (pm["2030"] - pn)
    if "electrification" in covered:
        rent["electrification"] = GP["electrification_revenue_b"]["2030"] * (em["2030"] - EL_NORMAL)
    steady = {"power": (pn, pm["2030"])}
    if "electrification" in covered:
        steady["electrification"] = (EL_NORMAL, em["2030"])
    return {"earnings_b": E, "rent_2030_b": sum(rent.values()), "rent_2030_by_segment_b": rent,
            "margins": {"power": pm, "electrification": em}, "steady": steady}


def se_case(gs_m=None, gt_m=None, covered=("gas_services",), gs_normal=None):
    """Siemens Energy profit before special items by fiscal year (EUR B) and the 2030 rent of the covered
    segments. Segments not on our path keep the company's group target: other = group - GS - GT (company)."""
    gn = GS_NORMAL if gs_normal is None else gs_normal
    gm = dict(SP["gs_margin_company"])
    gm.update(gs_m or {})
    tm = dict(SP["gt_margin_company"])
    tm.update(gt_m or {})
    E = {}
    for y in YALL:
        other = (SP["revenue_b"][y] * SP["margin_company"][y] - SP["gs_revenue_b"][y] * SP["gs_margin_company"][y]
                 - SP["gt_revenue_b"][y] * SP["gt_margin_company"][y])
        E[y] = other + SP["gs_revenue_b"][y] * gm[y] + SP["gt_revenue_b"][y] * tm[y]
    rent = {}
    if "gas_services" in covered:
        rent["gas_services"] = SP["gs_revenue_b"]["2030"] * (gm["2030"] - gn)
    if "grid_technologies" in covered:
        rent["grid_technologies"] = SP["gt_revenue_b"]["2030"] * (tm["2030"] - GT_NORMAL)
    steady = {"gas_services": (gn, gm["2030"])}
    if "grid_technologies" in covered:
        steady["grid_technologies"] = (GT_NORMAL, tm["2030"])
    return {"earnings_b": E, "rent_2030_b": sum(rent.values()), "rent_2030_by_segment_b": rent,
            "margins": {"gas_services": gm, "grid_technologies": tm}, "steady": steady}


# ------------------------------------------------------------------ timing
SE_FY27_END = date(2027, 9, 30)
SE_SHARE_LEFT = (SE_FY27_END - VAL).days / 365.0
TIMING = {
    "gev": {"flows": {y: years_to(date(int(y), 7, 1)) for y in YEARS}, "first_share": 1.0,
            "note": "calendar years; mid-year flows from the valuation date; the lock ends on 31 December 2032"},
    "se": {"flows": {"2027": years_to(VAL + (SE_FY27_END - VAL) / 2), "2028": years_to(date(2028, 4, 1)),
                     "2029": years_to(date(2029, 4, 1)), "2030": years_to(date(2030, 4, 1))},
           "first_share": SE_SHARE_LEFT,
           "note": "fiscal years to September; FY2027 counts only the part after the valuation date, at its mid-point; the lock ends on 30 September 2032"},
}


def value(E, R, k, rate, g, conv, tm):
    """Value of the business: 2027-2030 cash flow, the lock years with the 2030 rent held, then the perpetuity."""
    flows = tm["flows"]
    N = E["2030"] - R
    v = 0.0
    for y in YEARS:
        share = tm["first_share"] if y == YEARS[0] else 1.0
        v += conv * E[y] * share / (1 + rate) ** flows[y]
    for j in range(1, LOCK + 1):
        v += conv * (N * (1 + g) ** j + R) / (1 + rate) ** (flows["2030"] + j)
    first = conv * (N + k * R) * (1 + g) ** (LOCK + 1)          # first year after the lock, at its mid-point
    v += first / (rate - g) / (1 + rate) ** (flows["2030"] + LOCK)
    return v


def solve_k(case, ev, rate, g, conv, tm):
    E, R = case["earnings_b"], case["rent_2030_b"]
    v0 = value(E, R, 0.0, rate, g, conv, tm)
    v1 = value(E, R, 1.0, rate, g, conv, tm)
    return (ev - v0) / (v1 - v0), v0, v1


# ------------------------------------------------------------------ the two companies
CO = {
    "gev": {"name": G["name"], "currency": "$", "price": G["price"], "shares": G["shares_m"], "cash": G["cash_b"]["value"],
            "conv": G["cash_conversion"], "tm": TIMING["gev"], "record": G["record_close"]},
    "se": {"name": SE["name"], "currency": "EUR ", "price": SE["price"], "shares": SE["shares_m"], "cash": SE["cash_b"]["value"],
           "conv": SE["cash_conversion"], "tm": TIMING["se"], "record": SE["record_close"]},
}


def ev_of(co, price=None, shares=None, net="none"):
    c = CO[co]
    p = c["price"]["central"] if price is None else price
    s = c["shares"]["central"] if shares is None else shares
    return p * s / 1000.0 - (c["cash"] if net == "less_cash" else 0.0)


GEV_CASES = {
    "ours_p50": gev_case(power_m=margin_path(PW_NOW, PW_NORMAL, MT["p50"])),
    "ours_p10": gev_case(power_m=margin_path(PW_NOW, PW_NORMAL, MT["p10"])),
    "ours_p90": gev_case(power_m=margin_path(PW_NOW, PW_NORMAL, MT["p90"])),
    "ours_both_links": gev_case(power_m=margin_path(PW_NOW, PW_NORMAL, MT["p50"]),
                                elec_m=margin_path(EL_NOW, EL_NORMAL, MX["p50"]), covered=("power", "electrification")),
    "orders_stop_2028": gev_case(power_m=margin_path(PW_NOW, PW_NORMAL, MT_STOP["p50"])),
    "company": gev_case(),
}
SE_CASES = {
    "ours_p50": se_case(gs_m=margin_path(GS_NOW, GS_NORMAL, MT["p50"])),
    "ours_p10": se_case(gs_m=margin_path(GS_NOW, GS_NORMAL, MT["p10"])),
    "ours_p90": se_case(gs_m=margin_path(GS_NOW, GS_NORMAL, MT["p90"])),
    "ours_both_links": se_case(gs_m=margin_path(GS_NOW, GS_NORMAL, MT["p50"]),
                               gt_m=margin_path(GT_NOW, GT_NORMAL, MX["p50"]), covered=("gas_services", "grid_technologies")),
    "orders_stop_2028": se_case(gs_m=margin_path(GS_NOW, GS_NORMAL, MT_STOP["p50"])),
    "company": se_case(),
}
CASES = {"gev": GEV_CASES, "se": SE_CASES}
# Normal-margin test (method step 5): the covered segment's normal margin at its own recent level, our P50 path.
NORMAL_ALT = {"gev": {"normal_at_2024_margin": G["fy2025"]["power_margin_prior"], "normal_at_2025_margin": G["fy2025"]["power_margin"]},
              "se": {"normal_at_fy2025_margin": SE["fy2026"]["gs_margin_prior"]}}
NORMAL_CASES = {
    "gev": {sid: gev_case(power_m=margin_path(PW_NOW, v, MT["p50"]), power_normal=v) for sid, v in NORMAL_ALT["gev"].items()},
    "se": {sid: se_case(gs_m=margin_path(GS_NOW, v, MT["p50"]), gs_normal=v) for sid, v in NORMAL_ALT["se"].items()},
}
CASE_TEXT = {
    "ours_p50": "Our turbine path (P50); other segments at the company's targets",
    "ours_p10": "Our turbine path (P10)",
    "ours_p90": "Our turbine path (P90)",
    "ours_both_links": "Our turbine and grid-gear paths (P50)",
    "orders_stop_2028": "Rent model case: power orders stop in 2028 (order-book multiple 1.3, not 1.7)",
    "company": "The company's own margins (held after its last target year)",
}


def case_row(co, cid, rate=R_MID, g=G_MID, conv=None, net="none", price=None, case=None, raw=False):
    q = keep if raw else r
    c = CO[co]
    conv = c["conv"][1] if conv is None else conv
    case = CASES[co][cid] if case is None else case
    ev = ev_of(co, price=price, net=net)
    k, v0, v1 = solve_k(case, ev, rate, g, conv, c["tm"])
    seg = next(iter(case["steady"]))
    normal, m30 = case["steady"][seg]
    cash_back = c["cash"] if net == "less_cash" else 0.0
    sh = c["shares"]["central"] / 1000.0
    return {"k": q(k, 3), "value_per_share_k0": q((v0 + cash_back) / sh, 1), "value_per_share_k1": q((v1 + cash_back) / sh, 1),
            "price": price if price is not None else c["price"]["central"],
            "price_over_value_k0": q((ev + cash_back) / (v0 + cash_back), 3),
            "segment": seg, "margin_2030": q(m30, 4), "normal_margin": normal,
            "implied_steady_margin": q(normal + k * (m30 - normal), 4),
            "implied_steady_margin_by_segment": {s_: q(n_ + k * (m_ - n_), 4) for s_, (n_, m_) in case["steady"].items()},
            "rent_2030_b": q(case["rent_2030_b"], 3), "normal_earnings_2030_b": q(case["earnings_b"]["2030"] - case["rent_2030_b"], 3)}


def growth_for(co, cid, k_target, rate=R_MID, net="none", case=None, raw=False):
    """Long-run growth at which the price equals the value with k = k_target (bisection; None if outside -5% to r - 0.5%)."""
    c = CO[co]
    case = CASES[co][cid] if case is None else case
    ev = ev_of(co, net=net)
    lo, hi = -0.05, rate - 0.005

    def f(g):
        return value(case["earnings_b"], case["rent_2030_b"], k_target, rate, g, c["conv"][1], c["tm"]) - ev
    if f(lo) > 0 or f(hi) < 0:
        return None
    for _ in range(80):
        mid = (lo + hi) / 2
        if f(mid) > 0:
            hi = mid
        else:
            lo = mid
    return (lo + hi) / 2 if raw else r((lo + hi) / 2, 4)


def irr_for(co, cid, k, g=G_MID, net="none", case=None):
    """WP77: the discount rate at which the value with k equals the enterprise value (the buyer's return a year at
    today's price), at central growth and cash conversion. Bisection between g + 0.5 point and 60%; None outside."""
    c = CO[co]
    case = CASES[co][cid] if case is None else case
    ev = ev_of(co, net=net)
    lo, hi = g + 0.005, 0.60

    def f(rate):
        return value(case["earnings_b"], case["rent_2030_b"], k, rate, g, c["conv"][1], c["tm"]) - ev
    if f(lo) < 0 or f(hi) > 0:
        return None
    for _ in range(200):
        mid = (lo + hi) / 2
        if f(mid) > 0:
            lo = mid
        else:
            hi = mid
    return (lo + hi) / 2


IRR = {co: {cid: {"k0": irr_for(co, cid, 0.0), "k1": irr_for(co, cid, 1.0)} for cid in CASES[co]} for co in CO}
HURDLE = 0.10   # WP77: the hurdle of the other market checks (Nvidia, Broadcom, Vertiv, plant owners, Micron)
K_HURDLE = {co: {cid: case_row(co, cid, rate=HURDLE, raw=True)["k"] for cid in CASES[co]} for co in CO}
# WP78: entry levels. The value per share at the 10% hurdle in each case, k = 0 and k = 1 (no net cash counted, as in the
# return above): the price at or below which a buyer earns at least 10% a year in that case. It does not depend on the
# price.
LEVELS = {co: {cid: {kk: row["value_per_share_" + kk] for kk in ("k0", "k1")}
               for cid, row in ((cid, case_row(co, cid, rate=HURDLE, raw=True)) for cid in CASES[co])} for co in CO}
# WP79: the hurdle band. The value per share in our P50 case at hurdles of 8-12% a year, k = 0 and k = 1 (no net cash,
# as above). The turbine check's own discount rates are 8-10%; the band is the book check's.
HBAND = (0.08, 0.09, 0.10, 0.11, 0.12)
HB_LEVELS = {co: {"%.2f" % h: {kk: row["value_per_share_" + kk] for kk in ("k0", "k1")}
                  for h, row in ((h, case_row(co, "ours_p50", rate=h, raw=True)) for h in HBAND)} for co in CO}


def grid(co, cid, raw=False):
    c = CO[co]
    case = CASES[co][cid]
    ks = []
    for rate, g, conv, pk, sk, net in itertools.product(RATES, GROWTHS, c["conv"], ("low", "central", "high"),
                                                        ("low", "central", "high"), ("none", "less_cash")):
        ev = ev_of(co, price=c["price"][pk], shares=c["shares"][sk], net=net)
        ks.append(solve_k(case, ev, rate, g, conv, c["tm"])[0])
    ks.sort()
    n = len(ks)
    q = keep if raw else r
    return {"points": n, "min": q(ks[0], 3), "p10": q(ks[int(0.1 * (n - 1))], 3), "median": q(statistics.median(ks), 3),
            "p90": q(ks[int(0.9 * (n - 1))], 3), "max": q(ks[-1], 3), "share_at_or_above_1": q(sum(k >= 1 for k in ks) / n, 3)}


def rate_growth_table(co, cid):
    c = CO[co]
    case = CASES[co][cid]
    return {"%.0f%%" % (100 * rate): {"%.0f%%" % (100 * g): r(solve_k(case, ev_of(co), rate, g, c["conv"][1], c["tm"])[0], 2)
                                      for g in GROWTHS + [G_TAIL]} for rate in RATES}


def tables(co, raw=False):
    """Case rows, sensitivities, grids and the growth needed: rounded for the JSON, or raw for the markdown."""
    c = CO[co]
    q = keep if raw else r
    rows = {cid: case_row(co, cid, raw=raw) for cid in CASES[co]}
    sens = {
        "net_cash_counted": case_row(co, "ours_p50", net="less_cash", raw=raw),
        "services_tail_g5": case_row(co, "ours_p50", g=G_TAIL, raw=raw),
        "price_low": case_row(co, "ours_p50", price=c["price"]["low"], raw=raw),
        "price_high": case_row(co, "ours_p50", price=c["price"]["high"], raw=raw),
        "conversion_low": case_row(co, "ours_p50", conv=c["conv"][0], raw=raw),
        "conversion_high": case_row(co, "ours_p50", conv=c["conv"][2], raw=raw),
        "record_price_on_todays_path": case_row(co, "ours_p50", price=c["record"]["value"], raw=raw),
    }
    for sid, ncase in NORMAL_CASES[co].items():
        sens[sid] = case_row(co, "ours_p50", case=ncase, raw=raw)
        sens[sid]["margin_path"] = {y: q(v, 4) for y, v in ncase["margins"]["power" if co == "gev" else "gas_services"].items()}
        sens[sid]["growth_needed_no_rent_after_lock"] = growth_for(co, "ours_p50", 0.0, case=ncase, raw=raw)
    growth = {cid: {"no_rent_after_lock": growth_for(co, cid, 0.0, raw=raw), "full_rent_kept": growth_for(co, cid, 1.0, raw=raw),
                    "no_rent_after_lock_net_cash_counted": growth_for(co, cid, 0.0, net="less_cash", raw=raw)}
              for cid in ("ours_p50", "ours_both_links", "company")}
    return {"cases": rows, "sensitivities": sens, "grid_ours_p50": grid(co, "ours_p50", raw=raw),
            "grid_company": grid(co, "company", raw=raw), "growth_needed": growth}


RESULTS = {}
RAW = {}
for co in CO:
    c = CO[co]
    T = tables(co)
    RAW[co] = tables(co, raw=True)
    paths = {}
    for cid, case in CASES[co].items():
        paths[cid] = {"earnings_b": {y: r(v, 3) for y, v in case["earnings_b"].items()},
                      "margins": {seg: {y: r(v, 4) for y, v in m.items()} for seg, m in case["margins"].items()},
                      "rent_2030_by_segment_b": {s: r(v, 3) for s, v in case["rent_2030_by_segment_b"].items()}}
    RESULTS[co] = {"name": c["name"], "market_value_b": r(ev_of(co), 2), "enterprise_value_central_b": r(ev_of(co), 2),
                   "enterprise_value_less_cash_b": r(ev_of(co, net="less_cash"), 2),
                   "cases": T["cases"], "sensitivities": T["sensitivities"], "grid_ours_p50": T["grid_ours_p50"],
                   "grid_company": T["grid_company"], "k_by_rate_and_growth_ours_p50": rate_growth_table(co, "ours_p50"),
                   "growth_needed": T["growth_needed"],
                   "irr": {cid: {kk: None if v is None else r(v, 4) for kk, v in d.items()} for cid, d in IRR[co].items()},
                   "k_at_10pct": {cid: r(v, 3) for cid, v in K_HURDLE[co].items()},
                   "levels_at_hurdle": {cid: {kk: r(v, 4) for kk, v in d.items()} for cid, d in LEVELS[co].items()},
                   "levels_by_hurdle": {h_: {kk: r(v, 4) for kk, v in d.items()} for h_, d in HB_LEVELS[co].items()},
                   "paths": paths, "timing": {"flows_years": {y: r(t, 3) for y, t in c["tm"]["flows"].items()},
                                              "first_year_share": r(c["tm"]["first_share"], 3), "note": c["tm"]["note"]}}

# ------------------------------------------------------------------ backlog reading (WP69)
BR = G["backlog_reading"]
SVC_B = {}
_svc = G["fy2025"]["power_services_revenue_b"]
for _y in YALL:
    _svc *= 1.0 + BR["services_growth"]
    SVC_B[_y] = _svc
EQ_SHARE = {y: 1.0 - SVC_B[y] / GP["power_revenue_b"][y] for y in YALL}
W26 = BR["weight_2026_change"]


def backlog_path(x):
    """GE Vernova Power margin by year if the 2026 change in the equipment-backlog margin is x points."""
    return {y: GP["power_margin_company"][y] + EQ_SHARE[y] * W26[y] * x / 100.0 for y in YEARS}


BACKLOG_CASES = {x: gev_case(power_m=backlog_path(x)) for x in BR["x_points"]}
_pm_ours = GEV_CASES["ours_p50"]["margins"]["power"]
X_BAR = {y: 100.0 * (_pm_ours[y] - GP["power_margin_company"][y]) / (EQ_SHARE[y] * W26[y]) for y in ("2029", "2030")}
_bm = G["backlog_margin_expansion_pts"]["power"]
PASS_OUTLOOK = (G["outlook_2028"]["power_margin"] - G["fy2025"]["power_margin"]) / ((_bm["FY2024"] + _bm["FY2025"]) / 100.0)


def backlog_rows(raw=False):
    q = keep if raw else r
    rows = {}
    for x, case in BACKLOG_CASES.items():
        row = case_row("gev", "ours_p50", case=case, raw=raw)
        row["power_margin"] = {y: q(v, 4) for y, v in case["margins"]["power"].items()}
        row["earnings_b"] = {y: q(v, 3) for y, v in case["earnings_b"].items()}
        row["growth_needed_no_rent_after_lock"] = growth_for("gev", "ours_p50", 0.0, case=case, raw=raw)
        rows[str(x)] = row
    return rows


BACKLOG_RAW = backlog_rows(raw=True)
QC = G["q3_call_2026_10_28"]
# k if the 2026 change equals the 2025 change (+11 points): the company's words, read in points, put the change above it
K_AT_2025_PACE = case_row("gev", "ours_p50", case=gev_case(power_m=backlog_path(_bm["FY2025"])), raw=True)["k"]
BACKLOG = {"x_points": BR["x_points"], "services_revenue_b": {y: r(v, 3) for y, v in SVC_B.items()},
           "equipment_share": {y: r(v, 4) for y, v in EQ_SHARE.items()}, "weight_2026_change": W26,
           "x_bar_points": {y: r(v, 2) for y, v in X_BAR.items()}, "company_outlook_pass_through": r(PASS_OUTLOOK, 3),
           "k_at_2025_pace": r(K_AT_2025_PACE, 3),
           "rows": backlog_rows(), "basis": BR["basis"]}

# ------------------------------------------------------------------ multiples
street = {x["who"]: x for x in G["street"]}
bar = street["Barchart (consensus)"]["values"]
ms = street["MarketScreener (consensus)"]["values"]
erste = street["MarketBeat (Erste Group)"]["values"]
gev_p = G["price"]["central"]
gev_ev = ev_of("gev")
o28 = G["outlook_2028"]
MULT = {
    "gev": {
        "pe_on_street_eps": {"2026 (Barchart %.2f)" % bar["2026"]: r(gev_p / bar["2026"], 1),
                             "2027 (Barchart %.2f)" % bar["2027"]: r(gev_p / bar["2027"], 1),
                             "2027 (Erste %.2f)" % erste["2027"]: r(gev_p / erste["2027"], 1)},
        "ev_ebitda_street_2027": r(gev_ev / ms["ebitda"], 1),
        "ev_ebitda_company_outlook_2028": r(gev_ev / (o28["revenue_b"] * o28["adj_ebitda_margin"]), 1),
        "ev_ebitda_company_case": {y: r(gev_ev / GEV_CASES["company"]["earnings_b"][y], 1) for y in ("2027", "2028", "2030")},
        "ev_ebitda_ours_p50": {y: r(gev_ev / GEV_CASES["ours_p50"]["earnings_b"][y], 1) for y in ("2027", "2028", "2030")},
        "ebitda_b": {"street_2027": ms["ebitda"], "company_outlook_2028": r(o28["revenue_b"] * o28["adj_ebitda_margin"], 2),
                     "company_case": {y: r(GEV_CASES["company"]["earnings_b"][y], 2) for y in ("2027", "2028", "2030")},
                     "ours_p50": {y: r(GEV_CASES["ours_p50"]["earnings_b"][y], 2) for y in ("2027", "2028", "2030")}},
    },
    "se": {
        "pe_on_fy2027_net_income_guide": r(ev_of("se") / SE["guide_fy2027"]["net_income_b"], 1),
        "ev_profit_company_case": {y: r(ev_of("se") / SE_CASES["company"]["earnings_b"][y], 1) for y in ("2027", "2028", "2030")},
        "ev_profit_ours_p50": {y: r(ev_of("se") / SE_CASES["ours_p50"]["earnings_b"][y], 1) for y in ("2027", "2028", "2030")},
        "profit_b": {"company_case": {y: r(SE_CASES["company"]["earnings_b"][y], 2) for y in ("2027", "2028", "2030")},
                     "ours_p50": {y: r(SE_CASES["ours_p50"]["earnings_b"][y], 2) for y in ("2027", "2028", "2030")}},
    },
}

# ------------------------------------------------------------------ the rent model's own dollars for the same parts
TL = link_out("turbines")
rent_model_parts = {}
for who, part in (("GE Vernova Power", PW), ("Siemens Energy Gas Services", GS)):
    now_b = part["revenue"][1] * (part["margin_now"][1] - part["margin_normal"][1])
    rent_model_parts[who] = {y: r(now_b * TL["volume_index_p50"][y] * MT["p50"][y], 2) for y in YEARS}
rent_model_parts["note"] = ("The rent model's part rent at the P50: rent now x volume index x multiplier, in $B (Siemens Energy at "
                            "EUR/USD 1.10). It grows revenue with the maker's capacity (10%% a year) only; the revenue paths here "
                            "also carry price, so the rent on our margin path is larger (GE Vernova Power 2030: $%.2fB here)." %
                            GEV_CASES["ours_p50"]["rent_2030_by_segment_b"]["power"])

# ------------------------------------------------------------------ signals against the model
spot = TL["spot_index_p50"]
tr = G["transcript_2026_12_03"]
ship_2027 = (G["outlook_2028"]["gas_output_gw"]["mid_2026"] + G["outlook_2028"]["gas_output_gw"]["2028"]) / 2.0
orders_floor_2027 = tr["contracted_gw_end_2027"] - tr["contracted_gw_end_2026"] + ship_2027
ours_signal = {
    "gev_price_new_contracts": "Spot index (new-order price, 2026 = 1): %s." % ", ".join("%s %.2f" % (y, spot[y]) for y in YEARS),
    "gev_contracts_2027": "Floor on 2027 new contracts: %.0f - %.0f + %.0f shipped = about %.0f GW (E)." % (
        tr["contracted_gw_end_2027"], tr["contracted_gw_end_2026"], ship_2027, orders_floor_2027),
    "gev_price_full_year": "Spot index (new-order price, 2026 = 1): %s." % ", ".join("%s %.2f" % (y, spot[y]) for y in YEARS),
    "gev_backlog_margin": "Our reported multiplier (P50): %s. The 2026 change our 2029-2030 Power margin needs on the company's "
                          "path (backlog reading): %s-%s points (E)." % (", ".join("%s %.2f" % (y, MT["p50"][y]) for y in YEARS),
                                                                    hu(min(X_BAR.values()), 0), hu(max(X_BAR.values()), 0)),
    "gev_lock": "Locked share of the turbine rent (P50): %s." % ", ".join("%s %.2f" % (y, v) for y, v in TL["locked_share_p50"].items()),
    "gev_margin_2028": "Our Power margin (P50): %s; company case %s." % (
        ", ".join("%s %.1f%%" % (y, 100 * GEV_CASES["ours_p50"]["margins"]["power"][y]) for y in YEARS),
        ", ".join("%s %.1f%%" % (y, 100 * GEV_CASES["company"]["margins"]["power"][y]) for y in YEARS)),
    "se_margin_fy2027": "Our Gas Services margin (P50): %s; company case %s." % (
        ", ".join("FY%s %.1f%%" % (y, 100 * SE_CASES["ours_p50"]["margins"]["gas_services"][y]) for y in YEARS),
        ", ".join("FY%s %.1f%%" % (y, 100 * SE_CASES["company"]["margins"]["gas_services"][y]) for y in YEARS)),
    "prices_fell": "k at each record price on today's path: GE Vernova %s, Siemens Energy %s." % (
        hu(RAW["gev"]["sensitivities"]["record_price_on_todays_path"]["k"], 2), hu(RAW["se"]["sensitivities"]["record_price_on_todays_path"]["k"], 2)),
}
signals = []
for sg in S["signals"]:
    row = dict(sg)
    row["ours"] = ours_signal.get(sg["id"], "")
    signals.append(row)

# ------------------------------------------------------------------ checks
checks = []


def check(name, ok, detail):
    checks.append({"check": name, "ok": bool(ok), "detail": detail})


gm = GEV_CASES["ours_p50"]["margins"]["power"]
check("turbine multiplier P50 matches the rent model's reported multiplier within 0.03",
      all(abs(MT["p50"][y] - TL["reported_multiplier_p50"][y]) <= 0.03 for y in YEARS),
      {y: (r(MT["p50"][y], 3), TL["reported_multiplier_p50"][y]) for y in YEARS})
check("our 2026 Power margin is the company guide mid (2026 is nearly done)", abs(gm["2026"] - 0.20) < 1e-9, gm["2026"])
check("company case 2028 adjusted EBITDA within 5% of the 2028 outlook (revenue x 20%)",
      abs(GEV_CASES["company"]["earnings_b"]["2028"] / (o28["revenue_b"] * o28["adj_ebitda_margin"]) - 1) < 0.05,
      [r(GEV_CASES["company"]["earnings_b"]["2028"], 2), r(o28["revenue_b"] * o28["adj_ebitda_margin"], 2)])
g26 = G["guide_2026"]
e26 = GEV_CASES["company"]["earnings_b"]["2026"]
rev26 = GP["power_revenue_b"]["2026"] + GP["electrification_revenue_b"]["2026"] + GP["wind_revenue_b"]["2026"]
check("company case 2026 revenue inside the 2026 guide", g26["revenue_b"][0] <= rev26 <= g26["revenue_b"][1], r(rev26, 2))
check("company case 2026 adjusted EBITDA margin inside the 2026 guide", g26["adj_ebitda_margin"][0] <= e26 / rev26 <= g26["adj_ebitda_margin"][1],
      r(e26 / rev26, 4))
f26 = SE["fy2026"]
check("Siemens Energy FY2026 profit in the path matches the reported EUR 5.48B within 2%",
      abs(SE_CASES["company"]["earnings_b"]["2026"] / f26["profit_bsi_b"] - 1) < 0.02, r(SE_CASES["company"]["earnings_b"]["2026"], 3))
check("Siemens Energy FY2027 share left matches the input within 0.01", abs(SE_SHARE_LEFT - SE["fy2027_share_left"]) < 0.01, r(SE_SHARE_LEFT, 3))
check("value rises with k for every case", all(case_row(co, cid)["value_per_share_k1"] > case_row(co, cid)["value_per_share_k0"]
                                              for co in CO for cid in CASES[co]), "")
kn = [case_row("gev", "ours_p50")["k"]] + [case_row("gev", "ours_p50", case=NORMAL_CASES["gev"][sid])["k"]
                                            for sid in ("normal_at_2024_margin", "normal_at_2025_margin")]
check("GE Vernova: k rises as the normal margin rises (11% < 12.5% < 14.7%)", kn[0] < kn[1] < kn[2], kn)
_irr_ok = []
for co in CO:
    for cid in CASES[co]:
        i0, i1, k_ = IRR[co][cid]["k0"], IRR[co][cid]["k1"], case_row(co, cid, raw=True)["k"]
        _irr_ok.append(i0 is not None and i1 is not None and i1 > i0
                       and ((i0 <= R_MID <= i1) if 0 <= k_ <= 1 else (i1 < R_MID if k_ > 1 else i0 > R_MID)))
check("buyer's return (WP77): k = 1 above k = 0 in every case, and the two bracket the central rate as k does", all(_irr_ok),
      {co: {cid: [r(IRR[co][cid]["k0"], 4), r(IRR[co][cid]["k1"], 4)] for cid in CASES[co]} for co in CO})
_k10_ok = []
for co in CO:
    for cid in CASES[co]:
        k9, k10 = case_row(co, cid, raw=True)["k"], K_HURDLE[co][cid]
        i0, i1 = IRR[co][cid]["k0"], IRR[co][cid]["k1"]
        _k10_ok.append(k10 > k9 and ((i0 <= HURDLE <= i1) if 0 <= k10 <= 1 else (i1 < HURDLE if k10 > 1 else i0 > HURDLE)))
check("k at the 10% hurdle (WP77): above k at the central 9% in every case, and on the side of the buyer's return", all(_k10_ok),
      {co: {cid: r(K_HURDLE[co][cid], 3) for cid in CASES[co]} for co in CO})
check("terminal growth below the discount rate on the whole grid", max(GROWTHS + [G_TAIL]) < min(RATES), [max(GROWTHS + [G_TAIL]), min(RATES)])
check("backlog reading: the company's 2028 outlook implies a pass-through within 0.1 of the 2028 equipment share",
      abs(PASS_OUTLOOK - EQ_SHARE["2028"]) <= 0.1, [r(PASS_OUTLOOK, 3), r(EQ_SHARE["2028"], 3)])
_kx = [BACKLOG_RAW[str(x)]["k"] for x in BR["x_points"]]
check("backlog reading: k falls as X rises", all(a > b for a, b in zip(_kx, _kx[1:])), [r(v, 3) for v in _kx])
check("backlog reading: X = 0 gives the company case",
      all(abs(gev_case(power_m=backlog_path(0))["earnings_b"][y] - GEV_CASES["company"]["earnings_b"][y]) < 1e-9 for y in YALL), "")
check("WP78: the price is at or below a case's level exactly when the return in that case is at or above 10%",
      all((CO[co]["price"]["central"] <= LEVELS[co][cid][kk]) == (IRR[co][cid][kk] is not None and IRR[co][cid][kk] >= HURDLE)
          for co in CO for cid in CASES[co] for kk in ("k0", "k1")),
      {co: {cid: [r(v["k0"], 2), r(v["k1"], 2)] for cid, v in LEVELS[co].items()} for co in CO})
check("WP79: at the 10% hurdle the band's levels equal the entry levels in our P50 case",
      all(abs(HB_LEVELS[co]["%.2f" % HURDLE][kk] - LEVELS[co]["ours_p50"][kk]) < 1e-6 for co in CO for kk in ("k0", "k1")), "")
check("WP79: on each hurdle of the band the price is at or below the level exactly when the return is at or above it",
      all((CO[co]["price"]["central"] <= HB_LEVELS[co]["%.2f" % h][kk]) ==
          (IRR[co]["ours_p50"][kk] is not None and IRR[co]["ours_p50"][kk] >= h)
          for co in CO for h in HBAND for kk in ("k0", "k1")),
      {co: {h_: [r(v["k0"], 2), r(v["k1"], 2)] for h_, v in HB_LEVELS[co].items()} for co in CO})
check("WP79: the levels fall as the hurdle rises",
      all(HB_LEVELS[co]["%.2f" % a][kk] > HB_LEVELS[co]["%.2f" % b][kk]
          for co in CO for a, b in zip(HBAND, HBAND[1:]) for kk in ("k0", "k1")), "")
failed = [c["check"] for c in checks if not c["ok"]]


# ------------------------------------------------------------------ display values
def show(co):
    """The numbers that the doc and the summary report show, rounded half-up once from the raw values to the places
    shown. Readers format these and never round the 3-place JSON numbers again (1.665 would print 1.67; the raw is 1.6647)."""
    rw, c, case = RAW[co], CO[co], CASES[co]
    cs, sn = rw["cases"], rw["sensitivities"]
    seg = "power" if co == "gev" else "gas_services"

    def ks(gs):
        return [solve_k(case["ours_p50"], ev_of(co), rate, g, c["conv"][1], c["tm"])[0] for rate in RATES for g in gs]
    k_all, k_hi = ks(GROWTHS), ks(GROWTHS[1:])
    steady = [cs[cid]["implied_steady_margin"] for cid in cs]
    return {
        "k": {cid: r(cs[cid]["k"], 2) for cid in cs},
        "value_per_share_k0": {cid: r(cs[cid]["value_per_share_k0"], 0) for cid in cs},
        "value_per_share_k1": {cid: r(cs[cid]["value_per_share_k1"], 0) for cid in cs},
        "price_over_value_k0": {cid: r(cs[cid]["price_over_value_k0"], 2) for cid in cs},
        "steady_margin_pct": {cid: r(100 * cs[cid]["implied_steady_margin"], 1) for cid in cs},
        "steady_margin_pct_six_cases": [r(100 * min(steady), 1), r(100 * max(steady), 1)],
        "steady_margin_pct_whole": {cid: r(100 * cs[cid]["implied_steady_margin"], 0) for cid in cs},
        "sensitivity_k": {sid: r(sn[sid]["k"], 2) for sid in sn},
        "sensitivity_steady_margin_pct": {sid: r(100 * sn[sid]["implied_steady_margin"], 1) for sid in sn},
        "growth_no_rent_pct": {cid: r(100 * v["no_rent_after_lock"], 1) for cid, v in rw["growth_needed"].items()},
        "growth_full_rent_pct": {cid: r(100 * v["full_rent_kept"], 1) for cid, v in rw["growth_needed"].items()},
        "k_range_rates_8_10_growth_2_4": [r(min(k_all), 2), r(max(k_all), 2)],
        "k_range_rates_8_10_growth_3_4": [r(min(k_hi), 2), r(max(k_hi), 2)],
        "grid_points": rw["grid_ours_p50"]["points"],
        "grid_share_k_at_or_above_1_pct": r(100 * rw["grid_ours_p50"]["share_at_or_above_1"], 0),
        "margin_path_pct": {y: r(100 * v, 1) for y, v in case["ours_p50"]["margins"][seg].items()},
        "earnings_b": {y: r(v, 1) for y, v in case["ours_p50"]["earnings_b"].items()},
        "earnings_company_b": {y: r(v, 1) for y, v in case["company"]["earnings_b"].items()},
        "market_value_b": r(ev_of(co), 1),
        "irr_pct": {cid: {kk: None if v is None else r(100 * v, 1) for kk, v in IRR[co][cid].items()} for cid in cs},
        "k_at_10pct": {cid: r(K_HURDLE[co][cid], 2) for cid in cs},
        "levels": {cid: {kk: r(v, 0) for kk, v in LEVELS[co][cid].items()} for cid in cs},
        "levels_by_hurdle": {h_: {kk: r(v, 0) for kk, v in d.items()} for h_, d in HB_LEVELS[co].items()},
    }


DISPLAY = {"_about": "Rounded half-up once from the raw values, to the places that the doc and the summary report show.",
           "gev": show("gev"), "siemens_energy": show("se"),
           "turbine_multiplier_p50": {y: r(MT["p50"][y], 2) for y in YEARS},
           "orders_floor_2027_gw": r(orders_floor_2027, 0),
           "backlog_reading": {
               "x_bar_points": {y: r(v, 1) for y, v in X_BAR.items()},
               "x_bar_whole": [r(min(X_BAR.values()), 0), r(max(X_BAR.values()), 0)],
               "equipment_share_pct": {y: r(100 * v, 0) for y, v in EQ_SHARE.items()},
               "company_outlook_pass_through": r(PASS_OUTLOOK, 2),
               "k_at_2025_pace": r(K_AT_2025_PACE, 2),
               "rows": {x: {"k": r(row["k"], 2), "power_margin_pct": {y: r(100 * v, 1) for y, v in row["power_margin"].items()},
                            "steady_margin_pct": r(100 * row["implied_steady_margin"], 1),
                            "steady_margin_pct_whole": r(100 * row["implied_steady_margin"], 0),
                            "ebitda_b": {y: r(row["earnings_b"][y], 1) for y in ("2028", "2030")},
                            "value_per_share_k0": r(row["value_per_share_k0"], 0),
                            "growth_no_rent_pct": None if row["growth_needed_no_rent_after_lock"] is None
                            else r(100 * row["growth_needed_no_rent_after_lock"], 1)}
                        for x, row in BACKLOG_RAW.items()}}}

OUT = {
    "_about": "WP68: what the share prices of GE Vernova and Siemens Energy pay for, against the rent model's turbine path. "
              "Every number here is E (computed); inputs carry their own labels in turbine_street.json.",
    "as_of": S["as_of"], "valuation_date": S["valuation_date"],
    "valuation": {"discount_rate": RATES, "growth": GROWTHS, "services_growth_case": G_TAIL, "lock_years_after_2030": LOCK,
                  "basis": V["basis"]},
    "rent_model": {"turbine_multiplier": {q: {y: r(v, 3) for y, v in MT[q].items()} for q in QS},
                   "transformer_multiplier": {q: {y: r(v, 3) for y, v in MX[q].items()} for q in QS},
                   "orders_stop_2028_scale": r(STOP_SCALE, 4),
                   "turbine_spot_index_p50": spot, "turbine_state": TL["state_used"],
                   "parts_mid": {"GE Vernova Power": [PW_NOW, PW_NORMAL], "Siemens Energy Gas Services": [GS_NOW, GS_NORMAL],
                                 "Siemens Energy Grid Technologies": [GT_NOW, GT_NORMAL],
                                 "GE Vernova Electrification": [EL_NOW, EL_NORMAL]},
                   "part_rent_p50_b": rent_model_parts},
    "case_text": CASE_TEXT,
    "gev": RESULTS["gev"], "siemens_energy": RESULTS["se"], "multiples": MULT,
    "orders_floor_2027_gw": r(orders_floor_2027, 1), "backlog_reading": BACKLOG, "signals": signals, "display": DISPLAY,
    "checks": checks, "checks_failed": failed,
}
os.makedirs(os.path.join(ROOT, "supply/power_street/out"), exist_ok=True)
with open(os.path.join(ROOT, "supply/power_street/out/turbine_check.json"), "w", encoding="utf-8") as f:
    json.dump(OUT, f, indent=1, ensure_ascii=False)

# ------------------------------------------------------------------ markdown summary
def pct(x, n=1):
    return hu(100 * x, n) + "%"


L = ["# Turbine makers: what the share prices pay for, against our turbine path (as of %s)" % S["as_of"], "",
     "Inputs: supply/power_street/inputs/turbine_street.json (labels F, F2, E there); every number computed here is E. "
     "Source: supply/power_street/turbine_check.py. Numbers here are rounded half-up once, from the raw values.", "",
     "k = the share of the covered segments' 2030 rent that the price keeps for good after the order book (2033 on). "
     "k = 0: margins fall to normal after 2032; k = 1: the 2030 rent kept for good. Central: discount rate %s, growth %s, "
     "cash conversion at the mid, no net cash." % (pct(R_MID, 0), pct(G_MID, 0)), ""]
for co in CO:
    res = RESULTS[co]
    rw = RAW[co]
    cur = CO[co]["currency"]
    L += ["## %s (price %s%.2f; market value %s%sB)" % (res["name"], cur, CO[co]["price"]["central"], cur, hu(ev_of(co), 1)), "",
          "| Case | 2030 margin (covered segment) | 2030 rent (B) | k | Implied steady margin | Value a share, k = 0 | Value a share, k = 1 | Price / value at k = 0 |",
          "|---|---|---|---|---|---|---|---|"]
    for cid, row in rw["cases"].items():
        L.append("| %s | %s | %s | %s | %s | %s%s | %s%s | %s |" % (
            CASE_TEXT[cid], pct(row["margin_2030"]), hu(row["rent_2030_b"], 2), hu(row["k"], 2),
            ", ".join("%s %s" % (s_, pct(v_)) for s_, v_ in row["implied_steady_margin_by_segment"].items()),
            cur, hu(row["value_per_share_k0"], 0), cur, hu(row["value_per_share_k1"], 0), hu(row["price_over_value_k0"], 2)))
    L += ["", "Buyer's return a year at today's price (WP77; central growth and cash conversion, no net cash), k = 0 / k = 1: %s." % (
        "; ".join("%s %s / %s" % (cid, "n/a" if v["k0"] is None else pct(v["k0"]), "n/a" if v["k1"] is None else pct(v["k1"]))
                  for cid, v in IRR[co].items())),
          "k at a 10%% rate (the hurdle of the other market checks; WP77): %s." % "; ".join(
              "%s %s" % (cid, hu(v, 2)) for cid, v in K_HURDLE[co].items()),
          "Entry levels at 10%% (WP78; the value per share at the hurdle, which does not depend on the price), k = 0 / "
          "k = 1: %s." % "; ".join("%s %s%s / %s%s" % (cid, cur, hu(v["k0"], 0), cur, hu(v["k1"], 0))
                                   for cid, v in LEVELS[co].items()),
          "Entry levels by hurdle (WP79; our P50 case, k = 0 / k = 1): %s." % "; ".join(
              "%s %s%s / %s%s" % (pct(float(h_), 0), cur, hu(v["k0"], 0), cur, hu(v["k1"], 0))
              for h_, v in HB_LEVELS[co].items())]
    gn = rw["growth_needed"]
    L += ["", "Long-run growth at which the price needs no rent after the order book (and the full 2030 rent), at r = %s: %s." % (
        pct(R_MID, 0), "; ".join("%s %s (%s)" % (cid, "n/a" if v["no_rent_after_lock"] is None else pct(v["no_rent_after_lock"]),
                                                "n/a" if v["full_rent_kept"] is None else pct(v["full_rent_kept"])) for cid, v in gn.items()))]
    L += ["", "Sensitivities on our P50 path:", ""]
    for sid, row in rw["sensitivities"].items():
        extra = ""
        if sid.startswith("normal_at_"):
            gnr = row["growth_needed_no_rent_after_lock"]
            extra = (" Normal margin %s; our 2030 margin %s; value a share %s%s at k = 0 and %s%s at k = 1; growth needed "
                     "with no rent after the order book %s." % (pct(row["normal_margin"]), pct(row["margin_2030"]), cur,
                                                               hu(row["value_per_share_k0"], 0), cur, hu(row["value_per_share_k1"], 0),
                                                               "n/a" if gnr is None else pct(gnr)))
        L.append("- %s: k %s (implied steady margin %s; price %s%.2f).%s" % (sid, hu(row["k"], 2), pct(row["implied_steady_margin"]),
                                                                          cur, row["price"], extra))
    gq = rw["grid_ours_p50"]
    gc = rw["grid_company"]
    L += ["", "Grid (%d points): our P50 path k %s to %s (P10 %s, median %s, P90 %s; %s of points at k >= 1); "
          "company case k %s to %s (median %s)." % (gq["points"], hu(gq["min"], 2), hu(gq["max"], 2), hu(gq["p10"], 2),
                                                    hu(gq["median"], 2), hu(gq["p90"], 2), pct(gq["share_at_or_above_1"], 0),
                                                    hu(gc["min"], 2), hu(gc["max"], 2), hu(gc["median"], 2)), "",
          "k by discount rate (rows) and growth (columns), our P50 path:", "",
          "| r \\ g | " + " | ".join(res["k_by_rate_and_growth_ours_p50"][pct(R_MID, 0)].keys()) + " |",
          "|---|" + "---|" * len(res["k_by_rate_and_growth_ours_p50"][pct(R_MID, 0)])]
    for rate, row in res["k_by_rate_and_growth_ours_p50"].items():
        L.append("| %s | %s |" % (rate, " | ".join(hu(v, 2) for v in row.values())))
    L += [""]
m = MULT["gev"]
L += ["## Multiples", "",
      "- GE Vernova P/E on the Street's EPS: %s." % ", ".join("%s %.1fx" % (k_, v) for k_, v in m["pe_on_street_eps"].items()),
      "- GE Vernova EV/EBITDA: Street 2027 %.1fx; company 2028 outlook %.1fx; company case %s; our P50 %s." % (
          m["ev_ebitda_street_2027"], m["ev_ebitda_company_outlook_2028"],
          ", ".join("%s %.1fx" % (y, v) for y, v in m["ev_ebitda_company_case"].items()),
          ", ".join("%s %.1fx" % (y, v) for y, v in m["ev_ebitda_ours_p50"].items())),
      "- Siemens Energy P/E on the FY2027 net income guide: %.1fx; EV/profit before special items, company case %s; our P50 %s." % (
          MULT["se"]["pe_on_fy2027_net_income_guide"], ", ".join("FY%s %.1fx" % (y, v) for y, v in MULT["se"]["ev_profit_company_case"].items()),
          ", ".join("FY%s %.1fx" % (y, v) for y, v in MULT["se"]["ev_profit_ours_p50"].items())), "",
      ]
L += ["## Backlog reading for the January 2027 call (WP69)", "",
      "X = the 2026 change in the average contribution margin of Power's equipment backlog (2025: +%d points; 2024: +%d). "
      "Power margin = the company's path + equipment share x weight x X, services margins and the fixed-cost ratio held. "
      "Weights %s; equipment share %s. The company's own 2028 outlook implies a pass-through of %s per point, against a 2028 "
      "equipment share of %s. Bar for our P50 path: %s points (2029) and %s points (2030)." % (
          _bm["FY2025"], _bm["FY2024"], ", ".join("%s %s" % (y, W26[y]) for y in YEARS),
          ", ".join("%s %s" % (y, pct(EQ_SHARE[y], 0)) for y in YALL), hu(PASS_OUTLOOK, 2), hu(EQ_SHARE["2028"], 2),
          hu(X_BAR["2029"], 1), hu(X_BAR["2030"], 1)), "",
      "| X (points) | Power margin 2027 / 2028 / 2029 / 2030 | Adjusted EBITDA 2028 / 2030 ($B) | k | Implied steady margin | "
      "Value a share, k = 0 | Growth needed, no rent after the order book |", "|---|---|---|---|---|---|---|"]
for x, row in BACKLOG_RAW.items():
    gnx = row["growth_needed_no_rent_after_lock"]
    L.append("| %s | %s | %s / %s | %s | %s | $%s | %s |" % (
        x, " / ".join(pct(row["power_margin"][y]) for y in YEARS), hu(row["earnings_b"]["2028"], 1), hu(row["earnings_b"]["2030"], 1),
        hu(row["k"], 2), pct(row["implied_steady_margin"]), hu(row["value_per_share_k0"], 0), "n/a" if gnx is None else pct(gnx)))
L += ["", "Our P50 path for comparison: Power margin %s; k %s." % (
    " / ".join(pct(_pm_ours[y]) for y in YEARS), hu(RAW["gev"]["cases"]["ours_p50"]["k"], 2)), ""]
L += ["GE Vernova's words (28 October 2026, F): the 2026 growth in margin dollars in its equipment backlog will be "
      "'substantially larger' than 2025's (about $%dB), and in the Q&A the margin in backlog will 'grow substantially more this "
      "year than last year'. The equipment backlog was $%dB at 30 September 2026, up %s in a year (Prolec included), so the "
      "dollars do not fix the points. Read in points (above +%d), k is below %s (I)." % (
          QC["margin_dollars_in_equipment_backlog_2025_b"], QC["equipment_backlog_q3_2026_b"],
          pct(QC["equipment_backlog_yoy_q3_2026"], 0), _bm["FY2025"], hu(K_AT_2025_PACE, 2)), ""]
L += ["## Signals", "", "| Signal | Label | Ours | Reading |", "|---|---|---|---|"]
for sg in signals:
    L.append("| %s | %s | %s | %s |" % (sg["what"], sg["label"], sg["ours"], sg["reading"]))
L += ["", "Rent model part rent at the P50 ($B): %s." % "; ".join(
    "%s %s" % (who, ", ".join("%s %.2f" % (y, v) for y, v in d.items())) for who, d in rent_model_parts.items() if who != "note"),
      rent_model_parts["note"], "", "Checks failed: %d" % len(failed)]
with open(os.path.join(ROOT, "supply/power_street/out/turbine_check.md"), "w", encoding="utf-8") as f:
    f.write("\n".join(L) + "\n")

print("backlog reading: bar (points)", {y: r(v, 2) for y, v in X_BAR.items()}, "| pass-through", r(PASS_OUTLOOK, 3),
      "| k by X", {x: r(v["k"], 3) for x, v in BACKLOG_RAW.items()})
for co in CO:
    res = RESULTS[co]
    print(res["name"], "| market value", res["market_value_b"], "| k by case:", {c: v["k"] for c, v in res["cases"].items()})
    print("   steady margins:", {c: v["implied_steady_margin"] for c, v in res["cases"].items()},
          "| per share k0/k1 (ours_p50):", res["cases"]["ours_p50"]["value_per_share_k0"], res["cases"]["ours_p50"]["value_per_share_k1"])
    print("   sensitivities:", {s: v["k"] for s, v in res["sensitivities"].items()})
    print("   grid ours:", res["grid_ours_p50"], "| grid company:", res["grid_company"])
print("multiples:", json.dumps(MULT))
print("growth needed:", {co: RESULTS[co]["growth_needed"] for co in CO})
print("orders floor 2027 GW:", r(orders_floor_2027, 1))
print("buyer's return k0/k1:", {co: {cid: [r(v["k0"], 4), r(v["k1"], 4)] for cid, v in IRR[co].items()} for co in CO})
print("k at 10%:", {co: {cid: r(v, 3) for cid, v in K_HURDLE[co].items()} for co in CO})
print("checks failed %d" % len(failed), failed)
