#!/usr/bin/env python3
"""ERCOT large loads in 2026: load approved to energize against load drawn, month by month, and the large-load queue (WP84).

Reads ERCOT's Monthly Operational Overview PDFs (January to November 2026; the URLs are in the inputs file) and the queue
tables typed into gov/inputs/ercot_llis_2026.json. Writes gov/out/ercot_large_load_monthly.json and a .md beside it.

From each PDF it takes one sentence on the slide 'Loads Approved to Energize - Observations':
  'Of the X MW that have received Approval to Energize, ERCOT (has) observed a non-simultaneous monthly peak consumption of
   Y MW in <Month YYYY>, which is a <change> since <Month YYYY>.'
X = load approved to energize: all large loads of 75 MW and more (data centers, crypto, oil and gas, hydrogen, industry).
Y = the sum of each approved load's peak in the month; ERCOT reads it as the approved load that is now operational.

Then it gives the drawn share (Y / X), the 2026 changes, the approval pace before the pause (no new approvals for data
centers and crypto from 2026-08-03), the queue by the year that loads ask to start, the part of the queue for 2026 that got
approval or drew power, and a check against our ERCOT data-center grid adds (supply/grid/out/grid_balance.json,
regions.ERCOT): ERCOT's 2026 count against our 2026 range, and the approvals that each of our 2027 values needs.

Needs pdftotext (poppler-utils). Usage:
  python3 -I gov/ercot_moo.py gov/inputs/ercot_llis_2026.json gov/out/ercot_large_load_monthly.json data/wp84_ercot/*.pdf
"""
import json
import os
import re
import subprocess
import sys
import os as _os, sys as _sys  # noqa: E401  WP109: one rounding rule for every script
_sys.path.insert(0, _os.path.join(_os.path.dirname(_os.path.abspath(__file__)), "..", "lib"))
from hround import hround  # noqa: E402  (lib/hround.py: round half-up on a tie, as the doc does)

MONTHS = {m: i for i, m in enumerate(["January", "February", "March", "April", "May", "June", "July", "August",
                                       "September", "October", "November", "December"], 1)}
SENT = re.compile(r"Of the ([\d,]+) MW that have received Approval to Energize, ERCOT (?:has )?observed a non-simultaneous "
                  r"monthly peak consumption of ([\d,]+) MW in (\w+) (\d{4}),? which is an? ([a-z ]+?) since (\w+) (\d{4})")
DONE = ("Planning Studies Approved", "Section 9.5 Requirements Met", "Section 9.4/9.5 Requirements Met")
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def pdf_text(path):
    t = subprocess.run(["pdftotext", "-layout", path, "-"], capture_output=True, text=True, check=True).stdout
    t = re.sub(r"-[ \t]*\n\s*", "-", t)          # 'non-' at a line end + 'simultaneous' on the next line
    return re.sub(r"\s+", " ", t)


def r1(x):
    return hround(x + 1e-9, 1)


def main():
    inp, out = sys.argv[1], sys.argv[2]
    pdfs = sys.argv[3:]
    I = json.load(open(inp, encoding="utf-8"))

    # ---------- monthly series from the PDFs ----------
    rows = {}
    for p in pdfs:
        m = SENT.search(pdf_text(p))
        if not m:
            raise SystemExit("no approved/drawn sentence in %s" % p)
        a, y, mon, yr, change, pmon, pyr = m.groups()
        key = "%s-%02d" % (yr, MONTHS[mon])
        assert key not in rows, key
        rows[key] = dict(month=key, approved_mw=int(a.replace(",", "")), drawn_mw=int(y.replace(",", "")),
                         ercot_says="%s since %s %s" % (change, pmon, pyr), file=os.path.basename(p), url=I["overviews"][key])
    keys = sorted(rows)
    assert keys == sorted(I["overviews"]), (keys, sorted(I["overviews"]))
    months, prev = [], None
    for k in keys:
        r = rows[k]
        r["drawn_share"] = hround(r["drawn_mw"] / r["approved_mw"], 3)
        r["approved_not_drawn_mw"] = r["approved_mw"] - r["drawn_mw"]
        if prev:
            r["d_approved_mw"] = r["approved_mw"] - prev["approved_mw"]
            r["d_drawn_mw"] = r["drawn_mw"] - prev["drawn_mw"]
            # ERCOT's own word on the drawn change against the sign of the numbers (May 2026 says 'decrease' on a rise)
            word = "increase" if "increase" in r["ercot_says"] else "decrease" if "decrease" in r["ercot_says"] else None
            r["word_matches_numbers"] = None if word is None else (r["d_drawn_mw"] > 0) == (word == "increase")
        months.append(r)
        prev = r
    first, last = months[0], months[-1]
    frozen = [r["month"] for r in months if r["approved_mw"] == last["approved_mw"]]
    jul = rows["2026-07"]
    pace_mw_month = (jul["approved_mw"] - first["approved_mw"]) / 6.0          # January to July: 6 monthly steps
    drawn_mw_month = (last["drawn_mw"] - first["drawn_mw"]) / (len(months) - 1)
    mid = [r["drawn_share"] for r in months if "2026-03" <= r["month"] <= "2026-09"]
    top = max(months, key=lambda r: r["drawn_mw"])
    summary = {
        "approved_mw": {"first": first["approved_mw"], "last": last["approved_mw"],
                        "change": last["approved_mw"] - first["approved_mw"], "unchanged_from": frozen[0],
                        "months_unchanged": len(frozen)},
        "drawn_mw": {"first": first["drawn_mw"], "last": last["drawn_mw"], "change": last["drawn_mw"] - first["drawn_mw"],
                     "max": top["drawn_mw"], "max_month": top["month"], "mw_per_month": hround(drawn_mw_month)},
        "drawn_share": {"mar_to_sep": [min(mid), max(mid)], "oct": rows["2026-10"]["drawn_share"],
                        "nov": rows["2026-11"]["drawn_share"]},
        "approvals_before_pause": {"mw_per_month": hround(pace_mw_month), "gw_per_year": hround(pace_mw_month * 12 / 1000, 2),
                                   "basis": "January to July 2026; the pause on new data-center and crypto approvals began "
                                            "2026-08-03 and approved load has not moved since July"},
        "approved_fell": [r["month"] for r in months if r.get("d_approved_mw", 0) < 0],
        "word_mismatch": [r["month"] for r in months if r.get("word_matches_numbers") is False],
        "note": "ERCOT's text for a month can call a rise a decrease (the numbers are kept as printed); approved load can fall "
                "when a load leaves or is cut.",
    }

    # ---------- queue tables (typed from page 9 of the January-July overviews) ----------
    Q = I["queue_tables"]
    snaps = []
    raw_tot = {}  # WP108: totals before rounding, so the growth multiples round once from the tables' own numbers
    for k in sorted(x for x in Q if not x.startswith("_")):
        t = Q[k]
        f = 1000.0 if t["unit"] == "MW" else 1.0
        yrs, R = t["years"], t["rows"]
        stages = [n for n in R if n != "Total"]
        tol = 1 if t["unit"] == "MW" else 0.3
        for j, yy in enumerate(yrs):
            s = sum(R[n][j] for n in stages)
            assert abs(s - R["Total"][j]) <= tol, (k, yy, s, R["Total"][j])
        done = [n for n in R if n in DONE]
        a2e = [n for n in R if n.startswith("A2E") or n.startswith("Approved to Energize")]
        assert len(done) == 1 and len(a2e) == 1, (k, list(R))

        def col(names, yy):
            return hround(sum(R[n][yrs.index(yy)] for n in names) / f, 2)
        snaps.append({"month": k, "unit": t["unit"], "last_year": yrs[-1], "studies_done_stage": done[0],
                      "total_gw": {str(yy): r1(R["Total"][yrs.index(yy)] / f) for yy in (2026, 2027, 2028, 2030, yrs[-1])},
                      "studies_done_gw": {str(yy): col(done, yy) for yy in (2026, 2027, yrs[-1])},
                      "approved_gw": col(a2e + ["Observed Energized"], yrs[-1]),
                      "observed_alltime_peak_gw": col(["Observed Energized"], 2026)})
        raw_tot[k] = {str(yy): R["Total"][yrs.index(yy)] / f for yy in (2027, 2030)}
    sj, sl = snaps[0], snaps[-1]
    q26_jul = sl["total_gw"]["2026"]
    q26_jan = sj["total_gw"]["2026"]
    queue = {
        "snapshots": snaps,
        "growth": {"by_2027_gw": [sj["total_gw"]["2027"], sl["total_gw"]["2027"]],
                   "by_2027_x": hround(raw_tot[sl["month"]]["2027"] / raw_tot[sj["month"]]["2027"] + 1e-9, 2),
                   "by_2030_gw": [sj["total_gw"]["2030"], sl["total_gw"]["2030"]],
                   "by_2030_x": hround(raw_tot[sl["month"]]["2030"] / raw_tot[sj["month"]]["2030"] + 1e-9, 2),
                   "months": [sj["month"], sl["month"]]},
        "realised_2026": {
            "queue_by_2026_gw": {"jan_table": q26_jan, "jul_table": q26_jul},
            "approved_nov_gw": hround(last["approved_mw"] / 1000, 2), "drawn_nov_gw": hround(last["drawn_mw"] / 1000, 2),
            "approved_share_of_jul_queue": hround(last["approved_mw"] / 1000 / q26_jul, 3),
            "drawn_share_of_jul_queue": hround(last["drawn_mw"] / 1000 / q26_jul, 3),
            "approved_share_of_jan_queue": hround(last["approved_mw"] / 1000 / q26_jan, 3),
            "drawn_share_of_jan_queue": hround(last["drawn_mw"] / 1000 / q26_jan, 3),
            "basis": "[I] Load asking to start by the end of 2026 in ERCOT's own queue table, against the load approved to "
                     "energize and the load drawn in November 2026. The July table counts loads added after January."},
        "note": "ERCOT renamed the study stage twice (Planning Studies Approved; Section 9.5 Requirements Met; Section 9.4/9.5 "
                "Requirements Met), so studies_done is not one series. Observed Energized in the table is each load's all-time "
                "peak, summed; the monthly series above uses each load's peak in the month.",
    }

    # ---------- check against our ERCOT data-center grid adds ----------
    GB = json.load(open(os.path.join(ROOT, "supply", "grid", "out", "grid_balance.json"), encoding="utf-8"))
    E = GB["regions"]["ERCOT"]
    S = I["dc_share_of_large_load"]
    sh = [S["low"], S["mid"], S["high"]]
    d_app = (last["approved_mw"] - first["approved_mw"]) / 1000.0
    d_drw = (last["drawn_mw"] - first["drawn_mw"]) / 1000.0
    dc_app = [hround(d_app * s, 2) for s in sh]
    dc_drw = [hround(d_drw * s, 2) for s in sh]
    L = I["in_line_2027"]
    in_line = L["ready_blocked_gw"] + L["q1_2027_gw"] + L["q2_2027_gw"]
    app_now = last["approved_mw"] / 1000.0
    need = {lab: v / S["mid"] for lab, v in zip(("p10", "p50", "p90"), E["2027"])}
    pace_gwy = pace_mw_month * 12 / 1000.0
    model = {
        "ours_gw": {"2026": E["2026"], "2027": E["2027"], "2028": E["2028"], "order": "p10, p50, p90",
                    "basis": "ERCOT data-center grid adds by year, facility GW (supply/grid/out/grid_balance.json, regions.ERCOT)"},
        "ercot_count_2026": {
            "approved_gw": hround(d_app, 2), "drawn_gw": hround(d_drw, 2),
            "data_centers_gw_on_approved": dc_app, "data_centers_gw_on_drawn": dc_drw, "dc_share": sh,
            "below_our_p10": max(dc_app + dc_drw) < E["2026"][0],
            "gap_to_our_p50_gw": [hround(E["2026"][1] - max(dc_app + dc_drw), 2), hround(E["2026"][1] - min(dc_app + dc_drw), 2)],
            "basis": "[F] January to November 2026, all large loads of 75 MW and more; [E] data centers 70-80% of them. "
                     "ERCOT's count leaves out loads under 75 MW. [I] Our 2026 US grid number blends three methods with equal "
                     "weight (meters, PJM scaled, sum of regions); ERCOT enters only the sum of regions."},
        "approvals_needed_2027": {
            "large_load_gw": {k: hround(v, 2) for k, v in need.items()},
            "approved_total_by_mid_2027_gw": {k: r1(app_now + v / 2) for k, v in need.items()},
            "approved_total_by_end_2027_gw": {k: r1(app_now + v) for k, v in need.items()},
            "in_line_gw": hround(in_line, 1), "p50_share_of_in_line": hround(need["p50"] / in_line, 2),
            "p50_x_pace_before_pause": hround(need["p50"] / pace_gwy, 1),
            "basis": "[E] Our ERCOT data-center adds for 2027 (p10, p50, p90) divided by the 75% data-center share give the "
                     "large-load approvals each needs; ERCOT approves a load to energize when it is ready, so approvals in a year "
                     "stand for hookups in that year; half by mid-year. In line [F]: 6.6 GW ready but blocked, 2.0 GW for Q1 2027, "
                     "6.9 GW for Q2 2027."},
    }

    res = {"about": "ERCOT large loads, 2026 (WP84): approved to energize and drawn load by month, from ERCOT's Monthly "
                    "Operational Overview; the large-load queue table of January-July 2026; a check against our ERCOT "
                    "data-center grid adds. Inputs: gov/inputs/ercot_llis_2026.json. Labels: F for ERCOT's numbers, E and I as marked.",
           "label": "F", "months": months, "summary": summary, "queue_snapshots": snaps, "queue": queue, "model_check": model}
    os.makedirs(os.path.dirname(out), exist_ok=True)
    with open(out, "w", encoding="utf-8") as fh:
        json.dump(res, fh, indent=1)

    # ---------- markdown ----------
    md = ["# ERCOT large loads, 2026: approved to energize against drawn (WP84)", "",
          "Source: ERCOT Monthly Operational Overview, one PDF a month (links below) [F]. Approved = load of 75 MW and more with "
          "ERCOT's approval to energize. Drawn = the sum of each approved load's peak in the month.", "",
          "| Month | Approved (MW) | Drawn (MW) | Drawn share | ERCOT's words | Source |", "|---|---:|---:|---:|---|---|"]
    for r in months:
        md.append("| %s | %s | %s | %.1f%% | %s | [PDF](%s) |" % (r["month"], format(r["approved_mw"], ","), format(r["drawn_mw"], ","),
                                                                  100 * r["drawn_share"], r["ercot_says"], r["url"]))
    s = summary
    md += ["", "- Approved: %s MW in %s, %s MW in %s (%+d MW); unchanged since %s (%d months)." % (
               format(s["approved_mw"]["first"], ","), first["month"], format(s["approved_mw"]["last"], ","), last["month"],
               s["approved_mw"]["change"], s["approved_mw"]["unchanged_from"], s["approved_mw"]["months_unchanged"]),
           "- Drawn: %s MW to %s MW (%+d MW, about %d MW a month); peak %s MW in %s." % (
               format(s["drawn_mw"]["first"], ","), format(s["drawn_mw"]["last"], ","), s["drawn_mw"]["change"],
               s["drawn_mw"]["mw_per_month"], format(s["drawn_mw"]["max"], ","), s["drawn_mw"]["max_month"]),
           "- Drawn share: %.1f-%.1f%% from March to September, %.1f%% in October, %.1f%% in November." % (
               100 * s["drawn_share"]["mar_to_sep"][0], 100 * s["drawn_share"]["mar_to_sep"][1], 100 * s["drawn_share"]["oct"],
               100 * s["drawn_share"]["nov"]),
           "- Approvals before the pause: about %d MW a month (%.2f GW a year)." % (
               s["approvals_before_pause"]["mw_per_month"], s["approvals_before_pause"]["gw_per_year"]),
           "", "## Queue by the year loads ask to start (GW, cumulative) [F]", "",
           "| Table of | By 2026 | By 2027 | By 2028 | By 2030 | By last year | Studies done, by 2027 | Approved (A2E + observed) |",
           "|---|---:|---:|---:|---:|---:|---:|---:|"]
    for q in snaps:
        md.append("| %s | %.1f | %.1f | %.1f | %.1f | %.1f (%d) | %.1f | %.1f |" % (
            q["month"], q["total_gw"]["2026"], q["total_gw"]["2027"], q["total_gw"]["2028"], q["total_gw"]["2030"],
            q["total_gw"][str(q["last_year"])], q["last_year"], q["studies_done_gw"]["2027"], q["approved_gw"]))
    rz = queue["realised_2026"]
    md += ["", "- [I] Load asking to start by the end of 2027 grew %.2fx from %s to %s; by 2030, %.2fx." % (
               queue["growth"]["by_2027_x"], sj["month"], sl["month"], queue["growth"]["by_2030_x"]),
           "- [I] Of the %.1f GW asking to start by the end of 2026 (July table), %.1f%% had approval to energize and %.1f%% drew "
           "power in November 2026 (January table, %.1f GW: %.1f%% and %.1f%%)." % (
               q26_jul, 100 * rz["approved_share_of_jul_queue"], 100 * rz["drawn_share_of_jul_queue"], q26_jan,
               100 * rz["approved_share_of_jan_queue"], 100 * rz["drawn_share_of_jan_queue"]),
           "- " + queue["note"], "", "## Against our ERCOT data-center grid adds", ""]
    mc = model["ercot_count_2026"]
    an = model["approvals_needed_2027"]
    md += ["- Ours (p10, p50, p90, GW): 2026 %s; 2027 %s; 2028 %s." % (E["2026"], E["2027"], E["2028"]),
           "- ERCOT's count for 2026 [F]: approved %+.2f GW, drawn %+.2f GW (all large loads). Data centers at 70-80%% [E]: "
           "%.2f-%.2f GW on approvals, %.2f-%.2f GW on drawn. Below our p10: %s." % (
               mc["approved_gw"], mc["drawn_gw"], dc_app[0], dc_app[2], dc_drw[0], dc_drw[2], mc["below_our_p10"]),
           "- Approvals our 2027 values need [E]: %.1f / %.1f / %.1f GW of large load (p10 / p50 / p90); approved total "
           "%.1f / %.1f / %.1f GW by mid-2027 and %.1f / %.1f / %.1f GW by the end of 2027 (now %.1f GW)." % (
               an["large_load_gw"]["p10"], an["large_load_gw"]["p50"], an["large_load_gw"]["p90"],
               an["approved_total_by_mid_2027_gw"]["p10"], an["approved_total_by_mid_2027_gw"]["p50"],
               an["approved_total_by_mid_2027_gw"]["p90"], an["approved_total_by_end_2027_gw"]["p10"],
               an["approved_total_by_end_2027_gw"]["p50"], an["approved_total_by_end_2027_gw"]["p90"], app_now),
           "- [I] Our p50 needs %.0f%% of the %.1f GW in line by mid-2027, and %.1fx the approval pace before the pause." % (
               100 * an["p50_share_of_in_line"], an["in_line_gw"], an["p50_x_pace_before_pause"])]
    with open(os.path.splitext(out)[0] + ".md", "w", encoding="utf-8") as fh:
        fh.write("\n".join(md) + "\n")

    print("months", len(months), "approved", first["approved_mw"], "->", last["approved_mw"], "drawn", first["drawn_mw"], "->",
          last["drawn_mw"], "share", [r["drawn_share"] for r in months])
    print("pace before pause MW/month", summary["approvals_before_pause"]["mw_per_month"], "queue by 2027", queue["growth"]["by_2027_gw"],
          "x", queue["growth"]["by_2027_x"], "realised 2026", {k: v for k, v in rz.items() if k != "basis"})
    print("ercot count 2026 dc GW", dc_app, dc_drw, "ours", E["2026"], "needs 2027", {k: v for k, v in an.items() if k != "basis"})


if __name__ == "__main__":
    main()
