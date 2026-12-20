#!/usr/bin/env python3
"""ERCOT's interconnection queue, project by project: gas with signed agreements, slip base rates, and the room for new
load at the summer net-peak hour in 2027-2030 (WP86).

ERCOT posts a Generator Interconnection Status (GIS) workbook each month (report type 15933). Its "Project Details -
Large Gen" sheet lists every large project for which a full interconnection study was requested (inactive projects are
left out), with the projected commercial operation date (COD), fuel, MW and the dates of each milestone: signed
interconnection agreement (IA), financial security and notice to proceed, the planning-model test (Planning Guide
6.9(1), which ERCOT's capacity reports use to count a planned unit), construction start. Each workbook also lists the
projects approved for commercial operation, cancelled or made inactive in the month. This script:

 1. reads 13 monthly workbooks (November 2025 to November 2026) and checks the detail against each workbook's own
    summary;
 2. gives gas (and every fuel) by projected COD year and milestone for three snapshots, and the 2023-2026 queue trend;
 3. follows each project of the November 2025 list to November 2026: commercial operation, cancelled, inactive, still
    listed at the same date, or listed at a later date (the slip base rate);
 4. measures the last six months: projects that met the planning-model test and were due by the 2026 summer, in
    commercial operation by the 2026 peak or not;
 5. takes the change in ERCOT's resource lists between December 2025 and December 2026 (WP85 rebuild) as one
    observation of how a summer's capacity drifts as it comes nearer, and applies it to the December 2026 list for
    2027-2030; then gives the room for new load at the summer net-peak hour (to a zero margin and to ERCOT's
    reference margins) against our ERCOT data-center path, now to 2030;
 6. compares the firm capacity that the room lacks with the gas that has a signed agreement but is not yet on the list.

Needs openpyxl. Usage:
  python3 -I gov/ercot_gis.py gov/inputs/ercot_gis.json gov/out/ercot_gis.json data/wp86_ercot_gis/GIS_Report_*.xlsx
"""
import collections
import datetime as dt
import json
import os
import re
import sys
import warnings
from decimal import Decimal, ROUND_HALF_UP

import openpyxl
import os as _os, sys as _sys  # noqa: E401  WP109: one rounding rule for every script
_sys.path.insert(0, _os.path.join(_os.path.dirname(_os.path.abspath(__file__)), "..", "lib"))
from hround import hround, hq  # noqa: E402  (lib/hround.py: round half-up on a tie, as the doc does)

warnings.filterwarnings("ignore", category=UserWarning, module="openpyxl")

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LARGE = "Project Details - Large Gen"
HEAD = {0: "INR", 6: "CDR Reporting Zone", 7: "Projected COD", 8: "Fuel", 9: "Technology", 10: "Capacity (MW)",
        18: "IA Signed", 20: "Air Permit", 23: "Meets Planning", 24: "Meets All Planning", 26: "Construction Start"}
FS_COL = 19
INR = re.compile(r"^\d{2}INR\d{3,4}")
GROUPS = ("gas", "storage", "solar", "wind", "nuclear", "other")
WORD = {"gas": "gas", "battery storage": "storage", "solar": "solar", "wind": "wind", "nuclear": "nuclear"}


def rh(x, n=0):
    """Round half-up once, from the raw value."""
    q = Decimal(1).scaleb(-n)
    return float(hq(Decimal(repr(x)), q))


def raw(x, n=3):
    return hround(x, n)


class KeepRaw(float):
    """WP109: a stored number that keeps its unrounded value: json writes the stored value, and a later step of
    this script reads the unrounded one with unr(), so each number is rounded once, from raw parts."""
    __slots__ = ("unr",)


def kr(x, nd):
    k = KeepRaw(hround(x, nd)); k.unr = float(x); return k


def unr(x):
    return getattr(x, "unr", x)


def pct(x, n=0):
    return "%s%%" % format(rh(100.0 * x, n), ".%df" % n).replace("-", "\u2212")


def gw(mw, n=1):
    return format(rh(mw / 1000.0, n), ".%df" % n).replace("-", "\u2212")


def day(s):
    return dt.datetime.strptime(s, "%Y-%m-%d")


def isdate(v):
    return isinstance(v, dt.datetime)


def group(fuel, tech):
    f, t = str(fuel or "").strip().upper(), str(tech or "").strip().upper()
    if f == "GAS":
        return "gas"
    if f == "OTH" and t == "BA":
        return "storage"
    return {"SOL": "solar", "WIN": "wind", "NUC": "nuclear"}.get(f, "other")


def months_between(a, b):
    return (b.year - a.year) * 12 + (b.month - a.month) + (b.day - a.day) / 30.4375


def rows_of(ws):
    return list(ws.iter_rows(values_only=True))


def side_table(ws, first):
    rows = rows_of(ws)
    h = [i for i, r in enumerate(rows[:40]) if r and r[0] is not None and str(r[0]).strip() == first]
    assert h, "no %r header in %s" % (first, ws.title)
    return rows[h[0]], [r for r in rows[h[0] + 1:] if r and r[0] is not None and str(r[0]).strip()]


# ---------------------------------------------------------------- workbook
def read_large(wb):
    rows = rows_of(wb[LARGE])
    h = [i for i, r in enumerate(rows[:60]) if r and r[0] is not None and str(r[0]).strip().upper() == "INR"]
    assert len(h) == 1, "header row not found once"
    hdr, sub = rows[h[0]], rows[h[0] + 1]
    for c, name in HEAD.items():
        assert str(hdr[c]).strip().startswith(name), (c, hdr[c], name)
    assert str(sub[FS_COL]).strip().startswith("Financial Security"), sub[FS_COL]
    out = {}
    for r in rows[h[0] + 1:]:
        if not r or r[0] is None or not INR.match(str(r[0]).strip()) or r[10] is None:
            continue
        inr = str(r[0]).strip()
        assert inr not in out, "duplicate INR %s" % inr
        out[inr] = {
            "cod": r[7] if isdate(r[7]) else None,
            "group": group(r[8], r[9]), "tech": str(r[9] or "").strip(), "zone": str(r[6] or "").strip(),
            "mw": float(r[10]),
            "ia": isdate(r[18]), "fs": str(r[FS_COL]).strip().lower() == "yes",
            "air": isdate(r[20]) or str(r[20]).strip().lower() == "not required",
            "pg691": isdate(r[23]), "pg_all": isdate(r[24]), "construction": isdate(r[26]),
        }
    return out


def read_summary(wb):
    rows = rows_of(wb["Summary"])
    h = [i for i, r in enumerate(rows[:30]) if r and len(r) > 5 and str(r[4]).strip() == "Fuel"]
    assert len(h) == 1
    h = h[0]
    lab = {}
    for c in range(6, 19):
        lab[c] = " / ".join(str(rows[h + k][c]).strip() for k in range(3) if rows[h + k][c] is not None)
    ia_cols = [c for c in range(6, 16) if lab[c].endswith("/ IA") and "No IA" not in lab[c]]
    no_ia_cols = [c for c in range(6, 16) if lab[c].endswith("No IA")]
    small_cols = [c for c in range(16, 18)]
    assert lab[18] == "TOTAL" and len(ia_cols) == 5 and len(no_ia_cols) == 5, lab
    fuels, cur = {}, None
    for r in rows[h + 3:h + 20]:
        if r[4] is None:
            continue
        f = str(r[4]).strip()
        if f.upper().startswith("TOTAL") or f.startswith("*"):
            if f.upper() == "TOTAL":
                fuels["TOTAL"] = {"total_mw": float(r[18] or 0), "ia_mw": sum(float(r[c] or 0) for c in ia_cols)}
            continue
        t = str(r[5]).strip() if r[5] is not None else ""
        key = (f + " / " + t) if t else f
        fuels[key] = {"total_mw": float(r[18] or 0), "ia_mw": sum(float(r[c] or 0) for c in ia_cols),
                      "no_ia_mw": sum(float(r[c] or 0) for c in no_ia_cols),
                      "small_gen_mw": sum(float(r[c] or 0) for c in small_cols),
                      "by_stage_mw": {lab[c]: float(r[c] or 0) for c in range(6, 18)}}
    totals = {}
    for r in rows[h:h + 40]:
        if r and r[0] is not None and r[1] is not None:
            k = str(r[0]).strip()
            if k in ("Total Capacity Under Study", "Interconnection Agreements Executed", "Total Interconnection Requests"):
                totals[k] = float(r[1])
    return {"fuels": fuels, "totals": totals, "ia_stage_labels": [lab[c] for c in ia_cols]}


def read_trend(wb):
    rows = rows_of(wb["GIM Trends"])
    h = [i for i, r in enumerate(rows[:30]) if r and any(str(v).strip() == "Signed Interconnection Agreement" for v in r if v is not None)]
    assert len(h) == 1
    hdr = rows[h[0]]
    col = {str(v).strip(): c for c, v in enumerate(hdr) if v is not None}
    want = {"wind": "Wind", "solar": "Solar", "gas": "Gas", "nuclear": "Nuclear", "battery": "Battery", "other": "Other",
            "signed_ia_count": "Signed Interconnection Agreement", "cancelled_count": "Cancelled"}
    for v in want.values():
        assert v in col, v
    mnum = {m: i for i, m in enumerate(["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"], 1)}
    out = {}
    for r in rows[h[0] + 1:]:
        if not r or r[1] is None or r[2] is None or str(r[2]).strip()[:3] not in mnum:
            continue
        k = "%04d-%02d" % (int(r[1]), mnum[str(r[2]).strip()[:3]])
        out[k] = {kk: (float(r[col[v]]) if r[col[v]] is not None else 0.0) for kk, v in want.items()}
        out[k]["total_projects"] = float(r[3])
    return out


def read_month(path):
    wb = openpyxl.load_workbook(path, read_only=True, data_only=True)
    m = {"large": read_large(wb)}
    _, comm = side_table(wb["Commissioning Update"], "Commissioning Category")
    m["commercial_operation"] = {str(r[1]).strip(): {"group": WORD.get(str(r[4]).strip().lower(), "other"), "date": r[6], "mw": float(r[7] or 0)}
                                 for r in comm if r[1] is not None and str(r[0]).strip().lower().startswith("commercial operation")}
    _, canc = side_table(wb["Cancellation Update"], "INR")
    m["cancelled"] = {str(r[0]).strip(): {"group": WORD.get(str(r[3]).strip().lower(), "other"), "date": r[5], "mw": float(r[6] or 0)}
                      for r in canc if r[6] is not None and INR.match(str(r[0]).strip())}
    _, inac = side_table(wb["Inactive Projects"], "INR")
    m["inactive"] = {str(r[0]).strip(): {"group": WORD.get(str(r[3]).strip().lower(), "other"), "date": r[5], "mw": float(r[6] or 0)}
                     for r in inac if r[6] is not None and INR.match(str(r[0]).strip())}
    small = set()
    for r in rows_of(wb["Project Details - Small Gen"]):
        if r and r[0] is not None and INR.match(str(r[0]).strip()):
            small.add(str(r[0]).strip())
    m["small"] = small
    m["summary"] = read_summary(wb)
    m["trend"] = read_trend(wb)
    return m


# ---------------------------------------------------------------- tables
def by_cod(large, groups=("gas",)):
    tab = collections.defaultdict(lambda: collections.defaultdict(float))
    for p in large.values():
        if p["group"] not in groups:
            continue
        y = str(p["cod"].year) if p["cod"] else "none"
        e = tab[y]
        e["all_mw"] += p["mw"]
        if p["ia"]:
            e["ia_mw"] += p["mw"]
            if p["fs"]:
                e["ia_fs_mw"] += p["mw"]
            if p["cod"] and p["cod"].month < 6:
                e["ia_before_june_mw"] += p["mw"]
        if p["pg691"]:
            e["planning_model_mw"] += p["mw"]
        if p["construction"]:
            e["construction_start_mw"] += p["mw"]
    return {y: {k: raw(v, 2) for k, v in sorted(e.items())} for y, e in sorted(tab.items())}


def ia_by_fuel(large):
    tab = collections.defaultdict(lambda: collections.defaultdict(float))
    for p in large.values():
        if p["ia"]:
            tab[str(p["cod"].year) if p["cod"] else "none"][p["group"]] += p["mw"]
    return {y: {g: raw(v, 2) for g, v in sorted(e.items())} for y, e in sorted(tab.items())}


def mw_median(pairs):
    """MW-weighted median of (value, mw) pairs."""
    pairs = sorted(pairs)
    tot = sum(w for _, w in pairs)
    if not tot:
        return None
    acc = 0.0
    for v, w in pairs:
        acc += w
        if acc >= tot / 2.0:
            return v
    return pairs[-1][0]


def fates(W, base, last, cfg, subset):
    """Follow each project of the base month's list to the last month."""
    months = sorted(W)
    later = [k for k in months if base < k <= last]
    cod_ops, canc = {}, {}
    for k in later:
        for inr, v in W[k]["commercial_operation"].items():
            cod_ops.setdefault(inr, (k, v["date"]))
        for inr, v in W[k]["cancelled"].items():
            canc.setdefault(inr, (k, v["date"]))
    L, B = W[last], W[base]
    thr = cfg["slip_threshold_months"]
    out = {}
    for w in cfg["windows"]:
        a, b = day(w["from"]), day(w["to"])
        agg = collections.defaultdict(lambda: collections.defaultdict(float))
        cnt = collections.defaultdict(lambda: collections.defaultdict(int))
        slips = collections.defaultdict(list)
        for inr, p in B["large"].items():
            if not subset(p) or not p["cod"] or not (a <= p["cod"] < b):
                continue
            if inr in cod_ops:
                f = "commercial_operation"
            elif inr in canc:
                f = "cancelled"
            elif inr in L["large"]:
                q = L["large"][inr]
                if q["cod"] is None:
                    f = "listed_no_date"
                else:
                    s = months_between(p["cod"], q["cod"])
                    f = "listed_later" if s > thr else ("listed_earlier" if s < -thr else "listed_same_date")
                    if f == "listed_later":
                        for g in (p["group"], "all"):
                            slips[g].append((s, p["mw"]))
            elif inr in L["inactive"]:
                f = "inactive"
            elif inr in L["small"]:
                f = "moved_to_small"
            else:
                f = "not_found"
            for g in (p["group"], "all"):
                agg[g][f] += p["mw"]
                agg[g]["_total"] += p["mw"]
                cnt[g][f] += 1
                cnt[g]["_total"] += 1
        res = {}
        for g in list(GROUPS) + ["all"]:
            if g not in agg or not agg[g]["_total"]:
                continue
            t = agg[g]["_total"]
            res[g] = {"mw": raw(t, 2), "projects": cnt[g]["_total"],
                      "share": {k: kr(v / t, 4) for k, v in sorted(agg[g].items()) if k != "_total"},
                      "mw_by_fate": {k: raw(v, 2) for k, v in sorted(agg[g].items()) if k != "_total"},
                      "later_median_months_mw_weighted": raw(mw_median(slips[g]), 2) if slips[g] else None,
                      # WP108: six-decimal twins for displays at whole percents and whole months (round once)
                      "share_6dp": {k: raw(v / t, 6) for k, v in sorted(agg[g].items()) if k != "_total"},
                      "later_median_months_mw_weighted_6dp": raw(mw_median(slips[g]), 6) if slips[g] else None}
        out[w["key"]] = {"what": w["what"], "by_group": res}
    return out


def last_mile(W, base, cfg, elcc, peak_day):
    """Projects that met the planning-model test and were due within six months: in commercial operation by the peak?"""
    a, b, by = day(cfg["from"]), day(cfg["to"]), day(cfg["by"])
    ops = {}
    for k in sorted(W):
        if k <= base:
            continue
        for inr, v in W[k]["commercial_operation"].items():
            if isdate(v["date"]):
                ops.setdefault(inr, v["date"])
    agg = collections.defaultdict(lambda: collections.defaultdict(float))
    for inr, p in W[base]["large"].items():
        if not p["pg691"] or not p["cod"] or not (a <= p["cod"] < b):
            continue
        g = p["group"]
        if g == "storage":
            s = elcc["storage"]
        elif g == "wind":
            s = elcc["wind_c"] if p["zone"] == "COASTAL" else (elcc["wind_p"] if p["zone"] == "PANHANDLE" else elcc["wind_o"])
        elif g == "solar":
            s = elcc["solar_w"] if p["zone"] == "WEST" else elcc["solar_o"]
        else:
            s = 1.0
        arrived = inr in ops and ops[inr] <= by
        for gg in (g, "all"):
            agg[gg]["mw"] += p["mw"]
            agg[gg]["net_peak_mw"] += p["mw"] * s
            if arrived:
                agg[gg]["arrived_mw"] += p["mw"]
                agg[gg]["arrived_net_peak_mw"] += p["mw"] * s
    res = {}
    for g, e in agg.items():
        res[g] = {k: raw(v, 2) for k, v in e.items()}
        res[g]["arrived_share"] = raw(e["arrived_mw"] / e["mw"], 4) if e["mw"] else None
        res[g]["arrived_share_net_peak"] = kr(e["arrived_net_peak_mw"] / e["net_peak_mw"], 4) if e["net_peak_mw"] else None
        # WP108: six-decimal twins for the whole-percent display (0.315 here is 0.31498 raw: 31%, not 32%)
        res[g]["arrived_share_6dp"] = raw(e["arrived_mw"] / e["mw"], 6) if e["mw"] else None
        res[g]["arrived_share_net_peak_6dp"] = raw(e["arrived_net_peak_mw"] / e["net_peak_mw"], 6) if e["net_peak_mw"] else None
    return {"what": cfg["what"], "peak_day": peak_day, "by_group": dict(sorted(res.items()))}


# ---------------------------------------------------------------- main
def main():
    inp, out = sys.argv[1], sys.argv[2]
    files = sys.argv[3:]
    I = json.load(open(inp, encoding="utf-8"))
    by_base = {os.path.basename(f): f for f in files}
    W = {}
    for r in I["reports"]:
        assert r["file"] in by_base, "missing %s" % r["file"]
        W[r["month"]] = read_month(by_base[r["file"]])
    months = sorted(W)
    F = I["fate"]
    base, last = F["base"], F["last"]

    # ---- checks of the detail against each workbook's own summary (F)
    checks = {}
    for k in months:
        m = W[k]
        gas_ia_detail = sum(p["mw"] for p in m["large"].values() if p["group"] == "gas" and p["ia"])
        gas_rows = [v for kk, v in m["summary"]["fuels"].items() if kk.startswith("Gas / Total")]
        assert len(gas_rows) == 1, k
        gs = gas_rows[0]
        assert abs(gas_ia_detail - gs["ia_mw"]) < 1.0, (k, gas_ia_detail, gs["ia_mw"])
        assert abs(m["trend"][k]["gas"] - gs["total_mw"]) < 1.0, (k, m["trend"][k]["gas"], gs["total_mw"])
        checks[k] = {"large_gen_projects": len(m["large"]), "gas_ia_detail_mw": raw(gas_ia_detail, 2), "gas_ia_summary_mw": raw(gs["ia_mw"], 2),
                     "gas_queue_mw": raw(gs["total_mw"], 2), "commercial_operation_approvals": len(m["commercial_operation"]),
                     "cancellations": len(m["cancelled"])}
    L = W[last]

    # ---- WP85 resource lists, our path and the WS19 adds
    G = json.load(open(os.path.join(ROOT, "gov/out/ercot_gen_forecast.json"), encoding="utf-8"))
    gb = json.load(open(os.path.join(ROOT, "supply/grid/out/grid_balance.json"), encoding="utf-8"))
    mc85 = G["model_check"]
    AP = G["actuals_path"]
    peak_day = AP["peak_2026"]["date"]
    assert F["last_mile"]["by"] == peak_day, (F["last_mile"]["by"], peak_day)
    ours = {y: list(mc85["ours_gw"][y]) for y in ("2027", "2028")}
    ws19 = gb["ws19"]["regions"]["ERCOT"]
    for y in ("2029", "2030"):
        ours[y] = list(ws19[y])
    s = AP["settings"]["share_of_year_by_summer_peak"]
    draw = AP["settings"]["dc_draw_at_peak"]
    nondc = AP["non_dc_large_load_mw_per_year"]
    held_now = AP["large_load_at_peak_2026_mw"] + AP["drawn_growth_after_july_mw"]
    years = I["room"]["years"]

    def new_ours(y, qi, share=s):
        tot, prev = 0.0, [x for x in years if x < y]
        for x in prev:
            tot += ours[x][qi] * 1000.0 * draw + nondc
        return tot + share * (ours[y][qi] * 1000.0 * draw + nondc)

    for y in ("2027", "2028"):
        for qi, q in enumerate(("p10", "p50", "p90")):
            assert abs(new_ours(y, qi) - mc85["our_new_load_by_summer_mw"][y][q]) < 0.01, (y, q)
    llf = G["dec2025_cdr"]["new_large_load_forecast_mw"]["total"]
    RM = mc85["reference_margins"]
    cap, held, room = {}, {}, {}
    for y in years:
        kn = "summer %s net" % y
        cap[y] = G["rebuilt"]["dec2026"][kn]["capacity_mw"]["total"]
        base_load = G["loads_mw"][kn]["ercot_dec2025_forecast"] - llf[y]
        held[y] = base_load + held_now
        if y in ("2027", "2028"):
            assert abs((cap[y] - held[y]) - mc85["room_at_summer_net_peak_mw"][y]) < 0.01, y

    # ---- list drift by horizon (pipeline only), from the WP85 rebuild (E)
    moved = G["slip_summer_2027"]["thermal"]["mw"]["in_service"]
    assert moved == G["slip_summer_2028"]["thermal"]["mw"]["in_service"]
    drift = {}
    for step, y in I["room"]["drift_steps"].items():
        a_ = G["rebuilt"]["dec2025"]["summer %s net" % y]["capacity_mw"]
        b_ = G["rebuilt"]["dec2026"]["summer %s net" % y]["capacity_mw"]
        parts = {"storage": b_["storage_elcc"] - a_["storage_elcc"], "wind": b_["wind_elcc"] - a_["wind_elcc"],
                 "solar": b_["solar_elcc"] - a_["solar_elcc"],
                 "thermal_new": (b_["thermal_planned"] - a_["thermal_planned"]) + moved}
        tot = b_["total"] - a_["total"]
        pipe = sum(parts.values())
        drift[step] = {"observed_on_summer": y, "pipeline_mw": kr(pipe, 1), "parts_mw": {k: kr(v, 1) for k, v in parts.items()},
                       "fleet_one_off_mw": raw(tot - pipe, 1), "total_mw": raw(tot, 1)}
    chain = {"2027": [], "2028": ["18_to_6"], "2029": ["30_to_18", "18_to_6"], "2030": ["42_to_30", "30_to_18", "18_to_6"]}

    # ---- last six months (F for the base rate; E when applied to the list)
    elcc27 = G["elcc_shares_dec2025"]["summer 2027 net"]
    lm = last_mile(W, base, F["last_mile"], elcc27, peak_day)
    c27 = G["capability_summer"]["dec2026"]["2027"]
    planned27 = {"storage": c27["storage_planned_mw"] * elcc27["storage"], "gas": c27["thermal_planned_mw"],
                 "solar": c27["solar_planned_mw"] * elcc27["solar_o"], "wind": c27["wind_planned_mw"] * elcc27["wind_o"]}
    miss = {g: 1.0 - (unr(lm["by_group"][g]["arrived_share_net_peak"]) or 0.0) for g in planned27}
    planned27_np = sum(planned27.values())
    last_mile_mw = sum(miss[g] * planned27[g] for g in planned27)

    # ---- room by year: the list as it is, the list with last year's drift, and the last six months (E)
    rooms = {}
    for y in years:
        d_ = sum(unr(drift[k]["pipeline_mw"]) for k in chain[y])
        e = {"list_months_ahead": I["room"]["list_months_ahead"][y], "capacity_mw": raw(cap[y], 1), "held_load_mw": raw(held[y], 1),
             "drift_steps": chain[y], "drift_mw": raw(d_, 1),
             "our_new_load_mw": {q: kr(new_ours(y, qi), 1) for qi, q in enumerate(("p10", "p50", "p90"))}}
        for case, c in (("list", cap[y]), ("drifted", cap[y] + d_), ("drifted_last_mile", cap[y] + d_ - last_mile_mw)):
            e[case] = {}
            for tag, t in (("zero", 0.0), ("reference_now", RM["now"]), ("reference_proposed", RM["proposed"])):
                r_ = c / (1.0 + t) - held[y]
                e[case][tag] = {"room_mw": kr(r_, 1),
                                "covers": {q: r_ >= unr(e["our_new_load_mw"][q]) for q in ("p10", "p50", "p90")},
                                "firm_mw_needed": {q: kr(max(0.0, (unr(e["our_new_load_mw"][q]) - r_) * (1.0 + t)), 1) for q in ("p50", "p90")}}
        rooms[y] = e

    # ---- gas with a signed agreement that is not on the December 2026 list (F), and its cancellation base rate
    on_list = {u["inr"] for u in G["thermal_pipeline_dec2026"]["units"] if u["inr"]}
    now = day("2026-12-01")
    pool = {}
    for y in years:
        cut = day("%s-06-01" % y)
        sel = [(inr, p) for inr, p in L["large"].items() if p["group"] == "gas" and p["ia"] and p["cod"] and now <= p["cod"] < cut]
        pool[y] = {"ia_gas_mw": raw(sum(p["mw"] for _, p in sel), 1),
                   "on_list_mw": raw(sum(p["mw"] for i, p in sel if i in on_list), 1),
                   "not_on_list_mw": kr(sum(p["mw"] for i, p in sel if i not in on_list), 1),
                   "not_on_list_with_financial_security_mw": raw(sum(p["mw"] for i, p in sel if i not in on_list and p["fs"]), 1)}
    gas_fate = fates(W, base, last, F, lambda p: p["group"] == "gas" and p["ia"])
    g28 = gas_fate["due_2028"]["by_group"]["gas"]["share"]
    keep28 = 1.0 - unr(g28.get("cancelled", 0.0)) - unr(g28.get("inactive", 0.0))
    for y in years:
        kept = unr(pool[y]["not_on_list_mw"]) * keep28
        in_drift = sum(unr(drift[k]["parts_mw"]["thermal_new"]) for k in chain[y])
        left = kept - in_drift
        pool[y]["not_on_list_after_one_year_cancellation_rate_mw"] = raw(kept, 1)
        pool[y]["new_thermal_already_in_drift_mw"] = raw(in_drift, 1)
        pool[y]["left_after_drift_mw"] = raw(left, 1)
        pool[y]["firm_beyond_signed_gas_mw"] = {q: raw(max(0.0, unr(rooms[y]["drifted"]["reference_now"]["firm_mw_needed"][q]) - left), 1) for q in ("p50", "p90")}

    # ---- snapshots
    snaps = {k: {"gas_by_cod_year": by_cod(W[k]["large"]), "ia_by_fuel_and_cod_year": ia_by_fuel(W[k]["large"])} for k in I["snapshots"]}
    sm = L["summary"]
    gas_tot = [v for kk, v in sm["fuels"].items() if kk.startswith("Gas / Total")][0]
    gas_ia_all = {k: raw(sum(p["mw"] for p in W[k]["large"].values() if p["group"] == "gas" and p["ia"]), 2) for k in months}
    gas_ia_fs = sum(p["mw"] for p in L["large"].values() if p["group"] == "gas" and p["ia"] and p["fs"])
    gas_pg = sum(p["mw"] for p in L["large"].values() if p["group"] == "gas" and p["pg691"])
    cons = {g: sum(1 for p in L["large"].values() if p["group"] == g and p["construction"]) for g in GROUPS}
    n_by = {g: sum(1 for p in L["large"].values() if p["group"] == g) for g in GROUPS}
    trend = L["trend"]
    tk = sorted(trend)
    pick = [k for k in tk if k.endswith("-11")]

    fate_ia = fates(W, base, last, F, lambda p: p["ia"])
    fate_pg = fates(W, base, last, F, lambda p: p["pg691"])

    # ---- the check, in numbers (E) and the reading (I)
    r = rooms
    mc = {
        "gas_queue_mw": raw(gas_tot["total_mw"], 2),
        "gas_ia_mw": raw(gas_tot["ia_mw"], 2),
        "gas_ia_with_financial_security_mw": raw(gas_ia_fs, 2),
        "gas_planning_model_mw": raw(gas_pg, 2),
        "gas_ia_mw_by_month": gas_ia_all,
        "gas_on_dec2026_list_installed_mw": G["thermal_pipeline_dec2026"]["gas_installed_mw"],
        "gas_queue_trend_november_mw": {k: raw(trend[k]["gas"], 2) for k in pick},
        "construction_start_reported": {"projects": sum(cons.values()), "of": sum(n_by.values()),
                                        "note": "ERCOT's notes say construction dates are reported only once its online interconnection system takes them; the field is nearly empty, so it is not used"},
        "drift": drift,
        "last_mile": {"miss_share_net_peak": {g: raw(v, 4) for g, v in miss.items()}, "planned_2027_net_peak_mw": {g: raw(v, 1) for g, v in planned27.items()},
                      "planned_2027_net_peak_total_mw": raw(planned27_np, 1), "haircut_mw": raw(last_mile_mw, 1),
                      "note": "the same MW is taken off each later summer in the 'drifted_last_mile' case (E)"},
        "room": {y: {"list_zero": r[y]["list"]["zero"]["room_mw"], "drifted_zero": r[y]["drifted"]["zero"]["room_mw"],
                     "list_reference_now": r[y]["list"]["reference_now"]["room_mw"], "drifted_reference_now": r[y]["drifted"]["reference_now"]["room_mw"],
                     "drifted_last_mile_reference_now": r[y]["drifted_last_mile"]["reference_now"]["room_mw"],
                     "our_p50": r[y]["our_new_load_mw"]["p50"], "our_p90": r[y]["our_new_load_mw"]["p90"]} for y in years},
        "gas_pool_not_on_list": pool,
        "gas_due_2028_kept_after_one_year": raw(keep28, 4),
        "reference_margins": RM,
        "basis": ("[E] Room = rebuilt capacity at the summer net-peak hour (HE21) on the December 2026 list (WP85), less the "
                  "load held at %s (ERCOT's base load, the large load drawn at the July 2026 peak and drawn growth since); "
                  "'drifted' adds last year's change in the list's pipeline at the same horizons (new storage, solar and wind "
                  "at ERCOT's ELCC shares, and new thermal); our new load continues the WP85 path with the WS19 ERCOT adds for "
                  "2029-2030 (P50 %s and %s GW; P90s added year on year). Fleet one-offs (%s to %s GW last year: existing thermal "
                  "ratings, switchable and mothballed units) are not carried forward; another year like that would take as much "
                  "again." % (AP["drawn_last_month"], ours["2029"][1], ours["2030"][1],
                              gw(max(v["fleet_one_off_mw"] for v in drift.values())), gw(min(v["fleet_one_off_mw"] for v in drift.values())))),
    }
    # the reading (I), with each claim asserted against the numbers
    z = all(rooms[y]["drifted"]["zero"]["covers"]["p90"] for y in years)
    eq = [y for y in years if abs(unr(rooms[y]["drifted"]["reference_now"]["room_mw"]) - unr(rooms[y]["our_new_load_mw"]["p50"])) < 250.0]
    short50 = [y for y in years if not rooms[y]["drifted"]["reference_now"]["covers"]["p50"] and y not in eq]
    short90 = [y for y in years if not rooms[y]["drifted"]["reference_now"]["covers"]["p90"]]
    assert z and eq == ["2028", "2029"] and short50 == ["2030"] and short90 == ["2028", "2029", "2030"], (z, eq, short50, short90)
    assert pool["2030"]["left_after_drift_mw"] < 0
    mc["reading"] = ("[I] Generation does not stop our ERCOT path at a zero margin through 2030: on last year's drift the room at "
                     "the summer net-peak hour covers our P90 new load each summer. At ERCOT's %s reference margin the room is "
                     "about equal to our P50 in 2028 and 2029 and short of it in 2030; at P90 it is short from 2028. For summer "
                     "2030 the drift already counts more new thermal than the signed gas that is not yet on ERCOT's list "
                     "(after last year's cancellations), so any more firm capacity needs projects with no agreement today. So Texas runs at about its reference margin from 2028 on our path: more hours "
                     "in which Senate Bill 6 lets ERCOT curtail new large loads, and higher scarcity prices. No model change." % pct(RM["now"], 2))
    D = {
        "about": ("ERCOT's monthly Generator Interconnection Status reports (November 2025 to November 2026), project by project: "
                  "gas with signed agreements, what happened to last year's projects, and the room for new load at the summer "
                  "net-peak hour in 2027-2030 on ERCOT's December 2026 resource list with last year's drift (WP86)."),
        "label": I["label"],
        "sources": I["sources"],
        "reports": I["reports"],
        "checks": checks,
        "queue_trend_mw": {k: {kk: raw(v, 2) for kk, v in trend[k].items()} for k in tk},
        "summary_last": {"month": last, "fuels": sm["fuels"], "totals": sm["totals"], "ia_stage_labels": sm["ia_stage_labels"]},
        "snapshots": snaps,
        "fate_ia_signed": fate_ia,
        "fate_planning_model": fate_pg,
        "last_mile_summer_2026": lm,
        "rooms": rooms,
        "model_check": mc,
        "signposts": I["signposts"],
    }
    os.makedirs(os.path.dirname(out), exist_ok=True)
    with open(out, "w", encoding="utf-8") as f:
        json.dump(D, f, indent=1, ensure_ascii=False, default=str)
        f.write("\n")
    write_md(D, out[:-5] + ".md")
    print("months %s..%s; gas queue %s GW, signed %s GW; room 13.75%% drifted %s" % (
        months[0], months[-1], gw(gas_tot["total_mw"]), gw(gas_tot["ia_mw"]),
        ", ".join("%s %s" % (y, gw(r[y]["drifted"]["reference_now"]["room_mw"])) for y in years)))


def write_md(D, path):
    L = []
    a = L.append
    mc = D["model_check"]
    a("# ERCOT's interconnection queue, project by project: gas, slips and the room to 2030 (WP86)")
    a("")
    a(D["about"])
    a("")
    a("Labels: " + D["label"] + ".")
    a("")
    a("## Gas in the queue, signed and ready [F]")
    a("")
    t = mc["gas_queue_trend_november_mw"]
    a("- Gas in ERCOT's queue each November: " + "; ".join("%s %s GW" % (k[:4], gw(v)) for k, v in t.items()) + ".")
    a("- November 2026: %s GW of gas in the queue; %s GW with a signed interconnection agreement (%s); %s GW of it with financial "
      "security; %s GW meets the planning-model test; %s GW of gas is in ERCOT's December 2026 resource list (installed MW)." % (
          gw(mc["gas_queue_mw"]), gw(mc["gas_ia_mw"]), pct(mc["gas_ia_mw"] / mc["gas_queue_mw"]), gw(mc["gas_ia_with_financial_security_mw"]),
          gw(mc["gas_planning_model_mw"]), gw(mc["gas_on_dec2026_list_installed_mw"])))
    m = mc["gas_ia_mw_by_month"]
    a("- Gas with a signed agreement: %s GW in November 2025, %s GW in May 2026, %s GW in November 2026." % (
        gw(m["2025-11"]), gw(m["2026-05"]), gw(m["2026-11"])))
    cs = mc["construction_start_reported"]
    a("- Construction start is reported for %d of %d projects (%s)." % (cs["projects"], cs["of"], cs["note"]))
    a("")
    a("| COD year | Gas in queue GW | Signed (IA) | IA + financial security | Planning-model test |")
    a("|---|---|---|---|---|")
    for y, e in D["snapshots"]["2026-11"]["gas_by_cod_year"].items():
        a("| %s | %s | %s | %s | %s |" % (y, gw(e.get("all_mw", 0)), gw(e.get("ia_mw", 0)), gw(e.get("ia_fs_mw", 0)), gw(e.get("planning_model_mw", 0))))
    a("")
    a("Signed agreements by fuel and COD year, November 2026 (GW): " + "; ".join(
        "%s: %s" % (y, ", ".join("%s %s" % (g, gw(v)) for g, v in e.items() if v >= 50)) for y, e in D["snapshots"]["2026-11"]["ia_by_fuel_and_cod_year"].items()) + ".")
    a("")
    a("## What happened to last year's projects with signed agreements (November 2025 list, seen in November 2026) [F]")
    a("")
    a("| Due | Fuel | GW | Commercial operation | Same or earlier date | Later date (median months, MW-weighted) | Cancelled or inactive |")
    a("|---|---|---|---|---|---|---|")
    for wk, w in D["fate_ia_signed"].items():
        for g in ("gas", "storage", "solar", "wind", "all"):
            e = w["by_group"].get(g)
            if not e:
                continue
            sh = e["share_6dp"]
            med = e["later_median_months_mw_weighted_6dp"]
            a("| %s | %s | %s | %s | %s | %s%s | %s |" % (
                w["what"], g, gw(e["mw"]), pct(sh.get("commercial_operation", 0)), pct(sh.get("listed_same_date", 0) + sh.get("listed_earlier", 0)),
                pct(sh.get("listed_later", 0)), "" if med is None else " (%s)" % format(rh(med, 0), ".0f"),
                pct(sh.get("cancelled", 0) + sh.get("inactive", 0))))
    a("")
    lm = D["last_mile_summer_2026"]["by_group"]
    a("## The last six months [F]")
    a("")
    a("- " + D["last_mile_summer_2026"]["what"] + " " + "; ".join(
        "%s %s of %s GW (%s at the net-peak hour)" % (g, pct(e["arrived_share_6dp"]), gw(e["mw"]), pct(e["arrived_share_net_peak_6dp"]))
        for g, e in lm.items() if e.get("mw", 0) >= 50) + ".")
    a("- Applied fuel by fuel to the December 2026 list's planned capacity for summer 2027 (%s GW at the net-peak hour), the same miss takes %s GW (E); "
      "the 'last six months' case takes the same MW off each later summer." % (
        gw(mc["last_mile"]["planned_2027_net_peak_total_mw"]), gw(mc["last_mile"]["haircut_mw"])))
    a("")
    a("## How a summer's capacity drifts as it comes nearer (net-peak hour, December 2025 to December 2026 lists) [F] / [E]")
    a("")
    a("| Horizon (months ahead) | Seen on | Pipeline drift GW | of it storage | thermal | wind | solar | Fleet one-off GW |")
    a("|---|---|---|---|---|---|---|---|")
    for k, e in mc["drift"].items():
        p = e["parts_mw"]
        a("| %s | summer %s | %s | %s | %s | %s | %s | %s |" % (k.replace("_to_", " to "), e["observed_on_summer"], gw(e["pipeline_mw"]),
                                                       gw(p["storage"]), gw(p["thermal_new"]), gw(p["wind"]), gw(p["solar"]), gw(e["fleet_one_off_mw"])))
    a("")
    a("## Room for new load at the summer net-peak hour, 2027-2030 [E]")
    a("")
    a("| Summer | List months ahead | Drift GW | Room, list, 0%% | Room, drifted, 0%% | Room, list, %s | Room, drifted, %s | Our new load P50 (P90) |" % (
        pct(mc["reference_margins"]["now"], 2), pct(mc["reference_margins"]["now"], 2)))
    a("|---|---|---|---|---|---|---|---|")
    for y, e in D["rooms"].items():
        a("| %s | %d | %s | %s | %s | %s | %s | %s (%s) |" % (
            y, e["list_months_ahead"], gw(e["drift_mw"]), gw(e["list"]["zero"]["room_mw"]), gw(e["drifted"]["zero"]["room_mw"]),
            gw(e["list"]["reference_now"]["room_mw"]), gw(e["drifted"]["reference_now"]["room_mw"]),
            gw(e["our_new_load_mw"]["p50"]), gw(e["our_new_load_mw"]["p90"])))
    a("")
    a("Firm capacity needed beyond the drifted list to hold the %s reference margin (GW): " % pct(mc["reference_margins"]["now"], 2) + "; ".join(
        "%s P50 %s, P90 %s" % (y, gw(e["drifted"]["reference_now"]["firm_mw_needed"]["p50"]), gw(e["drifted"]["reference_now"]["firm_mw_needed"]["p90"]))
        for y, e in D["rooms"].items()) + ".")
    a("")
    a("Gas with a signed agreement, due from December 2026 to before each summer, not in the December 2026 list (GW): " + "; ".join(
        "%s %s (%s after last year's cancellation rate for 2028 gas; with financial security %s)" % (
            y, gw(e["not_on_list_mw"]), gw(e["not_on_list_after_one_year_cancellation_rate_mw"]), gw(e["not_on_list_with_financial_security_mw"]))
        for y, e in mc["gas_pool_not_on_list"].items()) + ".")
    a("")
    a("| Summer | Signed gas not on the list, kept GW | New thermal already in the drift | Left | Firm capacity beyond signed gas for the %s margin, P50 | P90 |" % pct(mc["reference_margins"]["now"], 2))
    a("|---|---|---|---|---|---|")
    for y, e in mc["gas_pool_not_on_list"].items():
        a("| %s | %s | %s | %s | %s | %s |" % (y, gw(e["not_on_list_after_one_year_cancellation_rate_mw"]), gw(e["new_thermal_already_in_drift_mw"]),
                                         gw(e["left_after_drift_mw"]), gw(e["firm_beyond_signed_gas_mw"]["p50"]), gw(e["firm_beyond_signed_gas_mw"]["p90"])))
    a("")
    a("- " + mc["basis"])
    a("")
    a("## Reading")
    a("")
    a(mc["reading"])
    a("")
    a("## Checks")
    a("")
    a("Each month: the gas with signed agreements in the project list equals the workbook's own summary, and the gas queue "
      "equals its trend sheet (to 1 MW): " + ", ".join(sorted(D["checks"])) + ".")
    a("")
    a("## Signposts")
    a("")
    for s_ in D["signposts"]:
        a("- " + s_)
    a("")
    with open(path, "w", encoding="utf-8") as fh:
        fh.write("\n".join(L))


if __name__ == "__main__":
    main()
