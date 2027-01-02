#!/usr/bin/env python3
"""WP22 (WORKPLAN row 45): what the credit market prices, against our power map.

Reads the hand-kept market prices of named AI credits (supply/credit/inputs/market_prices.json, as of 2026-12-18), the named debt
by site and power evidence (supply/credit/out/debt_by_site.json, WP15) and the credit model (supply/credit/out/credit_balance.json).
It computes yields to maturity and CDS-implied 5-year default chances [E], joins each market line to our map, and tests one claim
on three pairs of instruments with one payer each: at issue, the market's price gap between the two legs was small next to the gap
in their power evidence. Writes supply/credit/out/market_check.json and supply/credit/out/market_check.md.
Result since 2026-12-26 (WORKPLAN rows 157 and 158): the claim holds for the Oracle-tenant pair only. In the two pairs with one
payer the gap in our map is now small too, after better evidence on the second leg's site (El Paso; Dalton).

Run from the project folder: python3 -I supply/credit/market_check.py
"""
import calendar
import datetime as dt
import json
import math
import os
import os as _os, sys as _sys  # noqa: E401  WP109: one rounding rule for every script
_sys.path.insert(0, _os.path.join(_os.path.dirname(_os.path.abspath(__file__)), "..", "..", "lib"))
from hround import hround  # noqa: E402  (lib/hround.py: round half-up on a tie, as the doc does)

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


def P(*a):
    return os.path.join(ROOT, *a)


def load(p):
    with open(P(p)) as f:
        return json.load(f)


IN = "supply/credit/inputs/market_prices.json"
OUT = "supply/credit/out/market_check.json"
OUT_MD = "supply/credit/out/market_check.md"
M = load(IN)
DB = load("supply/credit/out/debt_by_site.json")
CB = load("supply/credit/out/credit_balance.json")
INS = {r["id"]: r for r in DB["instruments"]}
YEARS = ("2028", "2029", "2030")


def r1(x):
    return None if x is None else hround(x + 0.0, 1)


def r2(x):
    return None if x is None else hround(x + 0.0, 2)


def r3(x):
    return None if x is None else hround(x + 0.0, 3)


# ---------- CDS-implied default chance [E] ----------
def cds_pd(spread_bp, rec, years):
    return 1.0 - math.exp(-years * (spread_bp / 1e4) / (1.0 - rec))


# ---------- yield to maturity [E] ----------
def day(s):
    return dt.date.fromisoformat(s)


def add_months(d, m):
    y, mo = divmod(d.month - 1 + m, 12)
    y += d.year
    mo += 1
    return dt.date(y, mo, min(d.day, calendar.monthrange(y, mo)[1]))


def schedule(settle, maturity):
    """Coupon dates after settlement (ascending) and the last coupon date on or before it, every 6 months back from maturity."""
    dates, k = [], 0
    while True:
        d = add_months(maturity, -6 * k)
        if d <= settle:
            return d, sorted(dates)
        dates.append(d)
        k += 1


def clean_price(y, cpn, settle, maturity):
    prev, dates = schedule(settle, maturity)
    w = (dates[0] - settle).days / (dates[0] - prev).days     # part of the period still to run
    c = cpn / 2.0
    pv = 0.0
    for i, d in enumerate(dates):
        pv += (c + (100.0 if d == maturity else 0.0)) / (1.0 + y / 2.0) ** (w + i)
    return pv - c * (1.0 - w)


def ytm(price, cpn, settle, maturity):
    lo, hi = -0.05, 1.0
    for _ in range(200):
        mid = (lo + hi) / 2.0
        if clean_price(mid, cpn, settle, maturity) > price:
            lo = mid
        else:
            hi = mid
    return (lo + hi) / 2.0 * 100.0


REC = M["cds_recovery"]
T = M["cds_horizon_years"]
checks = []

cds_rows = []
for q in M["cds"]:
    pd_ = cds_pd(q["spread_bp"], REC, T)
    cds_rows.append({**q, "pd_5y_risk_neutral": r3(pd_)})

bond_rows, YRAW = [], {}
for b in M["bonds"]:
    s = day(b["settle"])
    ys = [ytm(b["price"], b["coupon_pct"], s, day(m)) for m in b["maturity"]]
    lo, hi = min(ys), max(ys)
    YRAW[b["id"]] = (lo, hi)  # the unrounded yields: a change between two issues is rounded once, from these
    row = {**b, "ytm_pct": [r2(lo), r2(hi)]}
    if b.get("reported_yield_pct") is not None:
        gap = abs((lo + hi) / 2.0 - b["reported_yield_pct"])
        row["ytm_vs_reported_pt"] = r2(gap)
        checks.append({"check": f"{b['id']}: our yield within 0.5 point of the reported {b['reported_yield_pct']}%",
                       "ok": gap <= 0.5, "value": r2((lo + hi) / 2.0)})
    bond_rows.append(row)
BY = {b["id"]: b for b in bond_rows}


# ---------- our map, by instrument ----------
def inst_map(iid):
    r = INS[iid]
    y27, y28 = r["y2027_b"], r["y2028_b"]
    due = y27["total"] + y28["total"]
    weak = y27["grade_3"] + y27["grade_4"] + y28["grade_3"] + y28["grade_4"]
    late27 = r["late_b"]["2027"]["mid"]
    late28 = r["late_b"]["2028"]["mid"]
    return {
        "id": iid, "name": r["name"], "size_b": r["size_b"], "tenant": r["tenant"], "price_in_ledger": r["price"],
        "on_by_end_2026_b": r["on_by_end_2026_b"], "due_2027_b": y27["total"], "due_2028_b": y28["total"],
        "grade_1_2027_2028_b": r2(y27["grade_1"] + y28["grade_1"]), "grade_3_4_2027_2028_b": r2(weak),
        "after_2028_b": r["after_2028_b"], "unmapped_b": r["unmapped_b"],
        "late_mid_2027_b": late27, "late_mid_2028_b": late28,
        "late_mid_2027_share_of_2027_due": r3(late27 / y27["total"]) if y27["total"] else None,
        "late_mid_2027_2028_share_of_size": r3((late27 + late28) / r["size_b"]),
        "weak_or_later_share_of_size": r3((weak + r["after_2028_b"] + r["unmapped_b"]) / r["size_b"]),
        "grade_1_share_of_2027_2028_due": r3((y27["grade_1"] + y28["grade_1"]) / due) if due else None,
        "late_mid_2027_2028_share_of_due": r3((late27 + late28) / due) if due else None,
    }


pairs = []
for p in M["pairs"]:
    legs = [inst_map(i) for i in p["legs"]]
    a, b = legs
    pairs.append({**p, "map": legs,
                  "late_share_gap_pt": r1(100 * ((b["late_mid_2027_2028_share_of_due"] or 0) - (a["late_mid_2027_2028_share_of_due"] or 0))),
                  "weak_share_gap_pt": r1(100 * (b["weak_or_later_share_of_size"] - a["weak_or_later_share_of_size"]))})
    checks.append({"check": f"{p['id']}: legs found in debt_by_site", "ok": all(i in INS for i in p["legs"]), "value": p["legs"]})


# ---------- Oracle: market against the credit model ----------
def oracle_p(path_fn):
    out = {}
    for y in YEARS:
        out[y] = path_fn(y)["by_group"]["oracle"]["p_cash_above_10pct_ocf"]
    return out


V = CB["views"]
oracle_map = {
    "measure": "Chance that Oracle's cash charges for idle power pass 10% of its operating cash flow [E]; a stress measure, not a default chance.",
    "inside_view_base": oracle_p(lambda y: CB["idle_power"][y]["cases"]["base"]),
    "reconciled": oracle_p(lambda y: V["sets"]["reconciled"]["idle_power"][y]["base_case"]),
    "caps_arrives_world": oracle_p(lambda y: V["worlds"]["caps_arrives"]["idle_power"][y]["base_case"]),
    "base_rates_mid": oracle_p(lambda y: V["base_rates"]["cases"]["mid"]["idle_power"][y]["base_case"]),
    "lab_chain_first": oracle_p(lambda y: CB["idle_power"][y]["cases"]["lab_chain"]),
    "idle_chip_cost_2027_b_p10_p50_p90": V["base_rates"]["cases"]["mid"]["idle_chips_by_holder"]["2027"]["oracle"]["economic_carry_b"],
}
neo = V["base_rates"]["cases"]["mid"]["idle_chips_by_holder"]["2027"]["neo"]
neo_map = {
    "group": "Neoclouds and SpaceX/xAI (base-rate mid case, 2027)",
    "economic_carry_b_p10_p50_p90": neo["economic_carry_b"],
    "cash_carry_b_p10_p50_p90": neo["cash_carry_b"],
    "economic_carry_pct_of_capex_p10_p50_p90": neo["economic_carry_pct_of_capex"],
}

# ---------- sector drift over 2026 [E] ----------
SP = {s["id"]: s for s in M["spreads"]}
drift = {
    "sasb_data_center_bp": SP["sasb_dc_oct"]["spread_bp"] - SP["sasb_dc_jun"]["spread_bp"],
    "sasb_premium_over_other_bp": {"2026-06": SP["sasb_dc_jun"]["spread_bp"] - 122, "2026-10-16": SP["sasb_dc_oct"]["spread_bp"] - 133},
    "apld_new_issue_ytm_pct": {k: BY[k]["ytm_pct"] for k in ("apld_cc1", "apld_cc2", "apld_cc3", "apld_df1")},
    # from the unrounded yields, rounded once: the difference of two rounded yields can be 0.01 away from it
    "apld_change_jun_to_dec_pt": [r2(YRAW["apld_df1"][0] - YRAW["apld_cc3"][1]),
                                  r2(YRAW["apld_df1"][1] - YRAW["apld_cc3"][0])],
    "coreweave_cds_bp": {q["date"]: q["spread_bp"] for q in M["cds"] if q["obligor"] == "CoreWeave"},
    "gpu_payer_gap_bp": [SP["gpu_no_ig"]["spread_bp"][0] - SP["gpu_ig_offtaker"]["spread_bp"],
                         SP["gpu_no_ig"]["spread_bp"][1] - SP["gpu_ig_offtaker"]["spread_bp"]],
}

# ---------- checks on the input ----------
used = set()
for sec in ("cds", "bonds", "yields", "spreads", "prices", "terms"):
    for q in M[sec]:
        used.update(q["sources"])
missing = sorted(used - set(M["sources"]))
checks.append({"check": "every source id is in the sources map", "ok": not missing, "value": missing})
nourl = sorted(k for k, s in M["sources"].items() if not s.get("url", "").startswith("https://"))
checks.append({"check": "every source has an https URL", "ok": not nourl, "value": nourl})
unused = sorted(set(M["sources"]) - used)
checks.append({"check": "no unused sources", "ok": not unused, "value": unused})
orc = [q for q in cds_rows if q["obligor"] == "Oracle"]
checks.append({"check": "Oracle CDS-implied chance rises with the spread", "ok": all(orc[i]["pd_5y_risk_neutral"] <= orc[i + 1]["pd_5y_risk_neutral"] for i in range(len(orc) - 1)), "value": [q["pd_5y_risk_neutral"] for q in orc]})
# ---------- the two site-note issues of December 2026 (WORKPLAN row 45 (e)) [E] ----------
# Two issues of one month, one region (MISO) and one grade of power evidence in our map; the payer differs.
TS = {q["id"]: q for q in M["terms"]}["wulf_ky_subsidy"]
PEND = {x["id"]: x for x in DB.get("pending", {}).get("instruments", [])}
wk, ad = BY["wulf_ky"], BY["apld_df1"]
assert wk["maturity"] == ad["maturity"], "the like-for-like gap needs the same maturity range"
same = [ytm(wk["price"], wk["coupon_pct"], day(wk["settle"]), day(m)) - ytm(ad["price"], ad["coupon_pct"], day(ad["settle"]), day(m))
        for m in wk["maturity"]]
iss = [ytm(wk["price"], TS["issuer_pct"], day(wk["settle"]), day(m)) for m in wk["maturity"]]
assert abs(TS["issuer_pct"] + TS["tenant_pct"] - wk["coupon_pct"]) < 1e-9, "the coupon split must add to the coupon"
ten_b = TS["size_b"] * TS["tenant_pct"] / 100.0
rent_b = TS["lease_revenue_b"] / TS["lease_years"]


NEW2 = ("apld_computeco4", "wulf_raylan")
if all(x in PEND for x in NEW2):
    WHERE = "Both issues are in the pending list of debt_by_site.json until a closing is on record."
else:                                                  # one issue closed and moved to the totals (WP152)
    WHERE = " ".join("In debt_by_site.json the issue %s is %s." % (x, "in the pending list until a closing is on record" if x in PEND
                                                                   else "in the totals (closed on %s)" % INS[x]["closed"]) for x in NEW2)


def pend_map(iid):
    r = PEND[iid] if iid in PEND else INS[iid]       # a pending issue, or one that closed and is in the totals (WP152)
    st = r["status"] if iid in PEND else "closed on %s; in the totals" % r["closed"]
    due = r["y2027_b"]["total"] + r["y2028_b"]["total"]
    o = {"id": iid, "size_b": r["size_b"], "status": st, "due_2027_b": r["y2027_b"]["total"], "due_2028_b": r["y2028_b"]["total"],
         "grade_1_share_of_2027_2028_due": r3((r["y2027_b"]["grade_1"] + r["y2028_b"]["grade_1"]) / due),
         "late_mid_2027_2028_share_of_due": r3((r["late_b"]["2027"]["mid"] + r["late_b"]["2028"]["mid"]) / due),
         "late_2027_share_at_builder_rate": r.get("builder_rate_case", {}).get("late_share_of_2027_due"),
         "late_2027_share_at_ledger_slip_view": r.get("ledger_slip_view", {}).get("late_share_of_2027_due")}
    return o


new_issues = {
    "apld_df1_ytm_pct": ad["ytm_pct"], "wulf_ky_ytm_pct": wk["ytm_pct"],
    "payer_gap_same_maturity_pt": [r2(min(same)), r2(max(same))],
    "wulf_ky_issuer_cost_pct": [r2(min(iss)), r2(max(iss))],
    "wulf_ky_coupon_split_pct": {"issuer": TS["issuer_pct"], "tenant": TS["tenant_pct"]},
    "wulf_ky_tenant_interest_b_per_year": r3(ten_b),
    "wulf_ky_avg_lease_revenue_b_per_year": r2(rent_b),
    "wulf_ky_tenant_interest_share_of_avg_lease_revenue": r3(ten_b / rent_b),
    "wulf_coupon_pct": {"2025-10 (Lake Mariner)": INS["wulf_compute"]["coupon_pct"], "2026-12 (Kentucky)": wk["coupon_pct"]},
    "wulf_coupon_change_pt": r2(wk["coupon_pct"] - INS["wulf_compute"]["coupon_pct"]),
    "map": [pend_map(x) for x in NEW2] if all(x in PEND or x in INS for x in NEW2) else [],
    "basis": ("Yields at the issue price [E]; the settlement dates are the expected closings. The gap compares the two issues at the same "
              "assumed maturity month. The issuer's cost is the yield of the part of the coupon that TeraWulf bears, at the issue price. "
              "The tenant's part is set against the lease's average yearly revenue (reported total over its years) [E]. " + WHERE),
}
if new_issues["map"]:
    g1 = [x["grade_1_share_of_2027_2028_due"] for x in new_issues["map"]]
    checks.append({"check": "the two December site-note issues have the same grade of power evidence in our map", "ok": g1[0] == g1[1], "value": g1})
checks.append({"check": "TeraWulf's Kentucky issue yields more than Applied Digital's Delta Forge 1 issue at the same maturity", "ok": min(same) > 0,
               "value": new_issues["payer_gap_same_maturity_pt"]})


OUTD = {
    "about": "WP22 market check (WORKPLAN row 45). Market prices are Fs/F as given in the input; yields, default chances, shares and gaps are E.",
    "as_of": M["as_of"], "inputs": [IN, "supply/credit/out/debt_by_site.json", "supply/credit/out/credit_balance.json"],
    "cds_basis": M["cds_basis"], "ytm_basis": M["ytm_basis"],
    "cds": cds_rows, "bonds": bond_rows, "yields": M["yields"], "spreads": M["spreads"], "prices": M["prices"], "terms": M["terms"],
    "pairs": pairs, "oracle": oracle_map, "neoclouds": neo_map, "drift_2026": drift, "new_issues_dec_2026": new_issues,
    "new_issues_as_of": M.get("new_issues_as_of"), "checks": checks,
}
with open(P(OUT), "w") as f:
    json.dump(OUTD, f, indent=1, ensure_ascii=False)


# ---------- markdown summary ----------
def pct(x, nd=0):
    return "n/a" if x is None else f"{100 * x:.{nd}f}%"


def rng(v, nd=1, unit=""):
    lo, hi = v
    return f"{lo:.{nd}f}{unit}" if abs(lo - hi) < 10 ** (-nd) / 2 else f"{lo:.{nd}f}-{hi:.{nd}f}{unit}"


L = [f"# WP22 market check (as of {M['as_of']})", "",
     "Prices are as reported (Fs) or from company releases (F). Yields, default chances, shares and gaps are our arithmetic (E).", "",
     "## CDS-implied 5-year default chance (risk-neutral, R = 40%)", "", "| Obligor | Date | Spread (bp) | Chance [E] |", "|---|---|---|---|"]
for q in cds_rows:
    L.append(f"| {q['obligor']} | {q['date']} | {q['spread_bp']:,} | {pct(q['pd_5y_risk_neutral'], 1)} |")
L += ["", "## Yields to maturity", "", "| Bond | Price | Settle | Yield [E] |", "|---|---|---|---|"]
for b in bond_rows:
    L.append(f"| {b['name']} | {b['price']} | {b['settle']} | {rng(b['ytm_pct'], 2, '%')} |")
L += ["", "## Pairs with one payer: price gap against power-evidence gap", "",
      "| Pair | Leg | Size ($B) | Grade 1 of 2027-28 due | Late at mid rates, of 2027-28 due | Weak, later or unmapped, of size | Market |", "|---|---|---|---|---|---|---|"]
for p in pairs:
    for i, leg in enumerate(p["map"]):
        L.append(f"| {p['payer'] if i == 0 else ''} | {leg['id']} | {leg['size_b']} | {pct(leg['grade_1_share_of_2027_2028_due'])} | "
                 f"{pct(leg['late_mid_2027_2028_share_of_due'])} | {pct(leg['weak_or_later_share_of_size'])} | {p['market'] if i == 0 else ''} |")
L += ["", "## Oracle: chance that idle-power cash charges pass 10% of operating cash flow [E]", "", "| Case | 2028 | 2029 | 2030 |", "|---|---|---|---|"]
for k in ("inside_view_base", "reconciled", "caps_arrives_world", "base_rates_mid", "lab_chain_first"):
    v = oracle_map[k]
    L.append(f"| {k} | {pct(v['2028'], 1)} | {pct(v['2029'], 1)} | {pct(v['2030'], 1)} |")
L += ["", "## Drift over 2026 [E]", "",
      f"- Data-center SASB spread: +{drift['sasb_data_center_bp']} bp from late June to 16 October; premium over other SASB {drift['sasb_premium_over_other_bp']['2026-06']} bp, then {drift['sasb_premium_over_other_bp']['2026-10-16']} bp.",
      f"- Applied Digital new-issue yields: " + "; ".join(f"{k} {rng(v, 2, '%')}" for k, v in drift["apld_new_issue_ytm_pct"].items()) + f"; June to December change {rng(drift['apld_change_jun_to_dec_pt'], 2, ' points')} (from the unrounded yields).",
      f"- CoreWeave 5-year CDS: " + ", ".join(f"{k} {v:,} bp" for k, v in drift["coreweave_cds_bp"].items()) + ".",
      f"- GPU-backed loans, payer gap: {drift['gpu_payer_gap_bp'][0]}-{drift['gpu_payer_gap_bp'][1]} bp between no investment-grade customer and an investment-grade offtaker.",
      "", f"## The two site-note issues of December 2026 [E] (checked on {M.get('new_issues_as_of')})", "",
      f"- Yield at issue: Applied Digital, Delta Forge 1 {rng(new_issues['apld_df1_ytm_pct'], 2, '%')}; TeraWulf, Kentucky {rng(new_issues['wulf_ky_ytm_pct'], 2, '%')}; gap at the same maturity {rng(new_issues['payer_gap_same_maturity_pt'], 2, ' points')}.",
      f"- TeraWulf bears {TS['issuer_pct']} points of the coupon (a cost of {rng(new_issues['wulf_ky_issuer_cost_pct'], 2, '%')} at the issue price); the tenant bears {TS['tenant_pct']} points, ${1000 * new_issues['wulf_ky_tenant_interest_b_per_year']:.0f}M a year, {pct(new_issues['wulf_ky_tenant_interest_share_of_avg_lease_revenue'], 1)} of the lease's average yearly revenue.",
      f"- TeraWulf coupons: " + "; ".join(f"{k} {v}%" for k, v in new_issues["wulf_coupon_pct"].items()) + f"; change {new_issues['wulf_coupon_change_pt']} points.",
      "", "## Checks", ""]
for c in checks:
    L.append(f"- {'ok' if c['ok'] else 'FAIL'}: {c['check']} ({c['value']})")
with open(P(OUT_MD), "w") as f:
    f.write("\n".join(L) + "\n")

print(f"cds rows {len(cds_rows)}, bonds {len(bond_rows)}, pairs {len(pairs)}, checks failed {sum(1 for c in checks if not c['ok'])}")
