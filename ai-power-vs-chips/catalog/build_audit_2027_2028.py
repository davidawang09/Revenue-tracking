"""Depth check of 2027 and 2028: how well each input is sourced, and what moves the call.

Reads (all in the repo):
  catalog/audit_inputs_2027_2028.json   hand-kept: one row per link or model input (evidence, cross-check, grade, gap,
                                        next fix, the model cases that test it)
  catalog/out/bottleneck_ledger.json    supply, need, headroom and P(short) by link and year
  model/results/gap_results_v4.json     the base, every case and the share of runs where each link sets US additions
  supply/dram/out/dram_balance.json     the memory balance (WS24)
  supply/rent/out/rent_balance.json     rent by link (WS23 + WS24)
  catalog/registry.json                 asset ids (checked)
Writes:
  catalog/out/audit_2027_2028.json      everything below, as data
  catalog/out/audit_2027_2028.md        the same as tables

What it adds to the hand-kept rows: the numbers for each row and year; the width of each range; the "depth score" (the
share of the who-sets-the-level weight that rests on each evidence grade); the move of the 2027 and 2028 gap in every
model case (a tornado); the rent of each link in 2027 and 2028 with volume, price and locked share.

Printed numbers use half-up rounding on the stored values. No random draws.
Run from ai-power-vs-chips/, after the catalog and the rent model:  python3 -I catalog/build_audit_2027_2028.py
"""
import json
import os
import sys
from decimal import Decimal, ROUND_HALF_UP
import os as _os, sys as _sys  # noqa: E401  WP109: one rounding rule for every script
_sys.path.insert(0, _os.path.join(_os.path.dirname(_os.path.abspath(__file__)), "..", "lib"))
from hround import hround, hq  # noqa: E402  (lib/hround.py: round half-up on a tie, as the doc does)

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "catalog", "out")
YEARS = ("2027", "2028")
# A range is flagged as narrow for its grade when (P90 - P10) / P50 is below these values.
NARROW = {"C": 0.25, "D": 0.40}


def hu(x, nd=1):
    if x is None:
        return ""
    return str(hq(Decimal(str(x)), Decimal(1).scaleb(-nd)))


def sg(x, nd=1):
    """Signed, half-up."""
    if x is None:
        return ""
    s = hu(x, nd)
    return s if s.startswith("-") or Decimal(s) == 0 else "+" + s


def pct(p, nd=0):
    """Percent, half-up from the stored value; a value exactly on a rounding edge (0.325) shows one more decimal (32.5%)."""
    if p is None:
        return ""
    v = Decimal(str(p)) * 100
    if v.scaleb(nd) % 1 == Decimal("0.5"):
        nd += 1
    return hu(v, nd) + "%"


def on_edge(p):
    """True when a share sits exactly on a rounding edge of a whole percent (0.065)."""
    return p is not None and (Decimal(str(p)) * 100) % 1 == Decimal("0.5")


def load(rel):
    with open(os.path.join(ROOT, rel), encoding="utf-8") as fh:
        return json.load(fh)


def dig(d, path, year):
    for k in path:
        d = d[k.replace("{year}", year)]
    return d


def main():
    A = load("catalog/audit_inputs_2027_2028.json")
    L = load("catalog/out/bottleneck_ledger.json")
    G = load("model/results/gap_results_v4.json")
    D = load("supply/dram/out/dram_balance.json")
    R = load("supply/rent/out/rent_balance.json")
    REG = load("catalog/registry.json")

    problems = []
    led = {(r["link_id"], str(r["year"])): r for r in L["rows"]}
    base = {str(r["year"]): r for r in G["base"]}
    scen = {c: {str(r["year"]): r for r in rows} for c, rows in G["scenarios"].items()}
    wb = {v: {str(r["year"]): r for r in G["who_binds"][v]} for v in ("weighted", "base", "power_at_gov_pace")}
    assets = {a["id"] for a in REG["assets"]}

    # ---- the call
    call = {}
    for y in YEARS:
        b = base[y]
        call[y] = {"chip_global_gw": b["chip_global"], "chip_us_gw": b["chip_us"], "usable_power_gw": b["power_ai"],
                   "gap_gw": b["gap"], "p_chips_bind_base": b["p_chips_bind"],
                   "p_chips_bind_weighted": G["weighted"][y], "idle_power_end_gw": b["idle_power_end"]}

    # ---- share of runs where each audit row sets US additions
    def sets(view, y):
        out = {}
        w = wb[view][y]
        for grp, m in A["binding_groups"].items():
            if grp.startswith("_"):
                continue
            share = w.get(grp, 0.0)
            if grp == "power":
                g, o = base[y]["grid"][1], base[y]["btm_load"][1]
                out["grid"] = out.get("grid", 0.0) + share * g / (g + o)
                out["onsite"] = out.get("onsite", 0.0) + share * o / (g + o)
            else:
                for rid, f in m.items():
                    out[rid] = out.get(rid, 0.0) + share * f
        return out

    sets_w = {y: sets("weighted", y) for y in YEARS}
    sets_b = {y: sets("base", y) for y in YEARS}

    # ---- every case against the base
    tornado = []
    for c, rows in scen.items():
        e = {"case": c}
        for y in YEARS:
            e["gap_" + y] = rows[y]["gap"][1]
            e["d_gap_" + y] = hround(rows[y]["gap"][1] - base[y]["gap"][1], 1)
            e["p_chips_bind_" + y] = rows[y]["p_chips_bind"]
            e["d_p_" + y] = hround(rows[y]["p_chips_bind"] - base[y]["p_chips_bind"], 3)
        tornado.append(e)
    tor = {e["case"]: e for e in tornado}

    # ---- rows
    rows_out = []
    for r in A["rows"]:
        for a in r["assets"]:
            if a not in assets:
                problems.append("asset %s of row %s is not in the registry" % (a, r["id"]))
        o = {k: r[k] for k in ("id", "name", "side", "counted_from", "evidence", "cross_check", "gap", "fix", "assets")}
        o["by_year"] = {}
        for y in YEARS:
            e = {"grade": r["grade"][y]}
            lr = led.get((r.get("ledger_id"), y))
            if r.get("ledger_id") and lr is None:
                problems.append("no ledger row for %s %s" % (r["ledger_id"], y))
            if lr:
                e.update(unit=lr["unit"], value_p10_p50_p90=[lr["supply_p10"], lr["supply_p50"], lr["supply_p90"]],
                         need_p50=lr["demand_p50"], headroom_ratio_p50=lr["headroom_ratio_p50"],
                         p_short=lr["p_supply_below_demand"], status=lr["status"], decimals=lr.get("decimals", 1))
            elif r.get("model_key"):
                e.update(unit=r.get("unit", ""), value_p10_p50_p90=base[y][r["model_key"]], decimals=3 if base[y][r["model_key"]][1] < 2 else 1)
            elif r.get("value"):
                v = dig(load(r["value"]["file"]), r["value"]["path"], y)
                e.update(unit=r["value"]["unit"], value_p10_p50_p90=v, decimals=3)
            v = e.get("value_p10_p50_p90")
            if v and None not in v and v[1]:
                e["range_width"] = hround((v[2] - v[0]) / v[1], 2)
                lim = NARROW.get(e["grade"])
                e["narrow_for_grade"] = bool(lim and e["range_width"] < lim)
            e["sets_us_additions_weighted"] = hround(sets_w[y].get(r["id"], 0.0), 3)
            e["sets_us_additions_base"] = hround(sets_b[y].get(r["id"], 0.0), 3)
            o["by_year"][y] = e
        cs = []
        for c in r["cases"]:
            if c not in tor:
                problems.append("case %s of row %s is not in the gap results" % (c, r["id"]))
                continue
            cs.append({k: tor[c][k] for k in ("case", "d_gap_2027", "d_gap_2028", "d_p_2027", "d_p_2028")})
        o["cases"] = cs
        for y in YEARS:
            if cs:
                lo = min(cs, key=lambda x: x["d_gap_" + y])
                hi = max(cs, key=lambda x: x["d_gap_" + y])
                o["by_year"][y]["case_moves_gw"] = {"low": {"case": lo["case"], "d_gap": lo["d_gap_" + y]},
                                                    "high": {"case": hi["case"], "d_gap": hi["d_gap_" + y]},
                                                    "n_cases": len(cs)}
        rows_out.append(o)

    # ---- depth score: who-sets-the-level weight by grade
    depth = {}
    for y in YEARS:
        d = {}
        for view, s in (("weighted", sets_w[y]), ("base", sets_b[y])):
            by = {}
            tot = sum(s.values())
            for ro in rows_out:
                w = s.get(ro["id"], 0.0)
                if w:
                    g = ro["by_year"][y]["grade"]
                    by[g] = by.get(g, 0.0) + w / tot
            d[view] = {g: hround(by.get(g, 0.0), 3) for g in "ABCD"}
            if abs(sum(by.values()) - 1.0) > 0.005:
                problems.append("depth score %s %s does not add to 1" % (y, view))
        d["rows_by_grade"] = {g: [ro["id"] for ro in rows_out if ro["by_year"][y]["grade"] == g] for g in "ABCD"}
        d["count_by_grade"] = {g: len(v) for g, v in d["rows_by_grade"].items()}
        depth[y] = d

    flips = {y: {"power_binds_at_p50": sorted(e["case"] for e in tornado if e["gap_" + y] > 0),
                 "n_cases": len(tornado)} for y in YEARS}
    stats = {}
    for y in YEARS:
        gs = sorted(e["gap_" + y] for e in tornado)
        ps = sorted(e["p_chips_bind_" + y] for e in tornado)
        stats[y] = {"gap_p50_min": gs[0], "gap_p50_max": gs[-1], "gap_p50_base": base[y]["gap"][1],
                    "cases_within_2gw_of_base": sum(1 for e in tornado if abs(e["d_gap_" + y]) <= 2.0),
                    "p_chips_bind_min": ps[0], "p_chips_bind_max": ps[-1],
                    "cases_p_chips_bind_above_half": sum(1 for p in ps if p > 0.5)}

    # ---- rent by link, 2027 and 2028
    rent = {"pool_b": {y: R["pool"]["total_b"][y] for y in ("2026",) + YEARS},
            "pool_in_ai_bill_b": {y: R["pool"]["in_ai_bill_b"][y] for y in ("2026",) + YEARS},
            "by_group_b": {g: {y: v[y] for y in ("2026",) + YEARS} for g, v in R["pool"]["by_group_b"].items()},
            "by_side_b": {g: {y: v[y] for y in ("2026",) + YEARS} for g, v in R["pool"]["by_side_b"].items()},
            "links": []}
    for l in R["rent_links"]:
        e = {"id": l["id"], "name": l["name"], "who": l["who"], "group": l["group"], "now_b": l["rent_now_b"],
             "measured_share_now": hround(l["rent_now_measured_b"][1] / l["rent_now_b"][1], 2) if l["rent_now_b"][1] else None,
             "by_year": {}}
        for y in YEARS:
            p = l["rent_path_b"][y]
            e["by_year"][y] = {"rent_b": p, "vs_now": hround(p[1] / l["rent_now_b"][1], 2) if l["rent_now_b"][1] else None,
                               "volume_index": l["volume_index_p50"][y], "spot_index": l["spot_index_p50"][y],
                               "reported_multiplier": l["reported_multiplier_p50"][y],
                               "locked_share": l["locked_share_p50"].get(y), "state": l["state_used"][y],
                               "share_of_pool": l["share_of_pool_p50"][y], "in_ai_bill_b": l["rent_path_in_ai_bill_b"][y],
                               "set_by_ws24": y in l.get("years_set_by_ws24", [])}
        rent["links"].append(e)
    rent["cases"] = {c: {"what": v["what"], "pool_b": {y: v["pool_b"][y] for y in YEARS},
                         "memory_p50_b": {y: v["group_p50_b"]["memory"][y] for y in YEARS}} for c, v in R["cases"].items()}

    pr = D["prices"]
    fr = D["for_rent_model"]
    memory = {
        "standard_dram_sufficiency": {y: D["sufficiency"]["standard_dram"][y] for y in ("2026",) + YEARS},
        "p_short": D["sufficiency"]["p_short"],
        "nand_2027": D["sufficiency"]["nand_2027"],
        "price_paths_3q26_1": {k: {"by_quarter_p50": pr[k]["index_by_quarter_p50"], "avg_2027": pr[k]["avg_2027_vs_3q26"],
                                   "avg_2028": pr[k]["avg_2028_vs_3q26"], "exit_2028": pr[k]["exit_2028_vs_3q26"]}
                               for k in ("standard_dram_base", "standard_dram_bear", "standard_dram_makers", "nand_base")},
        "hbm_price_vs_2026": {"2027": pr["hbm"]["asp_2027_vs_2026"], "2028": pr["hbm"]["asp_2028_vs_2026"]},
        "hbm_contract_against_need": fr["hbm_contract_against_need"],
        "memory_share_of_ai_it_bill": fr["memory_share_of_ai_it_bill"],
        "outside_views": D["sufficiency"]["outside_views"],
    }

    out = {
        "_about": "Depth check of 2027 and 2028 (catalog/build_audit_2027_2028.py). Grades say how each input was read, "
                  "not how likely it is to be right. Gap = US chip additions less usable US power, GW; a negative gap "
                  "means that chips, not power, set the year's additions.",
        "as_of": "2026-12-13",
        "grades": A["grades"],
        "narrow_rule": "A range is flagged when (P90 - P10) / P50 is below 0.25 for grade C or below 0.40 for grade D.",
        "call": call,
        "depth_score": depth,
        "inputs": rows_out,
        "who_sets_us_additions": {"weighted": {y: wb["weighted"][y] for y in YEARS}, "base": {y: wb["base"][y] for y in YEARS}},
        "tornado": sorted(tornado, key=lambda e: -abs(e["d_gap_2027"])),
        "case_stats": stats,
        "sign_flips": flips,
        "rent_2027_2028": rent,
        "memory": memory,
        "fixed_for_2027_2028": A["fixed_for_2027_2028"],
        "not_fixed": A["not_fixed"],
        "problems": problems,
    }
    os.makedirs(OUT, exist_ok=True)
    with open(os.path.join(OUT, "audit_2027_2028.json"), "w", encoding="utf-8") as fh:
        json.dump(out, fh, indent=1, ensure_ascii=False)
        fh.write("\n")

    # ---- markdown
    def cm(x, nd=1):
        """Half-up, with a thousands separator."""
        t = hu(x, nd)
        if not t:
            return t
        neg = t.startswith("-")
        whole, _, frac = t.lstrip("-").partition(".")
        whole = "{:,}".format(int(whole))
        return ("-" if neg else "") + whole + ("." + frac if frac else "")

    def tri(v, nd=1):
        if not v or v[1] is None:
            if v and v[0] is not None and v[2] is not None:
                return "%s to %s" % (cm(v[0], nd), cm(v[2], nd))
            return ""
        if v[0] is None or v[2] is None:
            return cm(v[1], nd)
        return "%s (%s to %s)" % (cm(v[1], nd), cm(v[0], nd), cm(v[2], nd))

    def xs(x):
        return "" if x is None else hu(x, 2) + "x"

    def pair(a, b):
        return "" if not a and not b else "%s / %s" % (a, b)

    md = []
    md.append("# Depth check of 2027 and 2028\n")
    md.append("Written by `catalog/build_audit_2027_2028.py` from `catalog/audit_inputs_2027_2028.json`, the ledger, the gap-model "
              "cases, the memory balance and the rent model. As of 2026-12-13.\n")
    md.append("Gap = US chip additions less usable US power, in GW. A negative gap means that chips set the year's additions; a "
              "positive gap means that power does. Ranges are P10 to P90.\n")
    md.append("## 1. The call\n")
    md.append("| | 2027 | 2028 |\n|---|---|---|")
    for lab, k, nd in (("Global AI chips, GW", "chip_global_gw", 1), ("US chips, GW", "chip_us_gw", 1),
                       ("Usable US power for AI, GW", "usable_power_gw", 1), ("Gap, GW", "gap_gw", 1),
                       ("Idle power at year end, GW", "idle_power_end_gw", 1)):
        md.append("| %s | %s | %s |" % (lab, tri(call["2027"][k], nd), tri(call["2028"][k], nd)))
    md.append("| P(chips set the additions), base | %s | %s |" % (pct(call["2027"]["p_chips_bind_base"]), pct(call["2028"]["p_chips_bind_base"])))
    md.append("| P(chips set the additions), weighted 70/30 | %s | %s |\n" % (pct(call["2027"]["p_chips_bind_weighted"], 1), pct(call["2028"]["p_chips_bind_weighted"], 1)))

    md.append("## 2. Depth score: what the call rests on\n")
    md.append("Each grade is a rule about how the input was read:\n")
    for g in "ABCD":
        md.append("- **%s** %s" % (g, A["grades"][g]))
    md.append("\nShare of the weight on who sets US additions (weighted view; base in brackets), by grade:\n")
    md.append("| Grade | 2027 | 2028 | Rows 2027 | Rows 2028 |\n|---|---|---|---|---|")
    # a year's shares add to 100%: when one sits on a rounding edge, the whole year shows one decimal
    ndy = {y: 1 if any(on_edge(depth[y][v][g]) for v in ("weighted", "base") for g in "ABCD") else 0 for y in ("2027", "2028")}
    for g in "ABCD":
        md.append("| %s | %s (%s) | %s (%s) | %d | %d |" % (
            g, pct(depth["2027"]["weighted"][g], ndy["2027"]), pct(depth["2027"]["base"][g], ndy["2027"]),
            pct(depth["2028"]["weighted"][g], ndy["2028"]), pct(depth["2028"]["base"][g], ndy["2028"]),
            depth["2027"]["count_by_grade"][g], depth["2028"]["count_by_grade"][g]))
    md.append("")

    for y in YEARS:
        md.append("## %d. Every input in %s\n" % (3 if y == "2027" else 4, y))
        md.append("| Input | Grade | Value (P10 to P90) | Unit | Need | Headroom | P(short) | Sets US additions | Range width | Move of the gap P50 in its test cases, GW (lowest to highest) |\n|---|---|---|---|---|---|---|---|---|---|")
        for ro in rows_out:
            e = ro["by_year"][y]
            nd = e.get("decimals", 1)
            lm = e.get("case_moves_gw")
            if not lm:
                mv = "no test case"
            elif lm["n_cases"] == 1 or lm["low"]["case"] == lm["high"]["case"]:
                mv = "%s (`%s`)" % (sg(lm["low"]["d_gap"]), lm["low"]["case"])
            else:
                mv = "%s (`%s`) to %s (`%s`)" % (sg(lm["low"]["d_gap"]), lm["low"]["case"], sg(lm["high"]["d_gap"]), lm["high"]["case"])
            md.append("| %s | %s | %s | %s | %s | %s | %s | %s | %s%s | %s |" % (
                ro["name"], e["grade"], tri(e.get("value_p10_p50_p90"), nd), e.get("unit", ""), hu(e.get("need_p50"), nd),
                hu(e.get("headroom_ratio_p50"), 2), pct(e.get("p_short")),
                pct(e["sets_us_additions_weighted"]) if e["sets_us_additions_weighted"] else "",
                hu(e.get("range_width"), 2), " (narrow for its grade)" if e.get("narrow_for_grade") else "",
                mv))
        md.append("")

    md.append("## 5. Evidence, gaps and the next fix\n")
    md.append("| Input | Counted from | How the evidence was read | Cross-check | Known gap | What firms it up |\n|---|---|---|---|---|---|")
    for ro in rows_out:
        md.append("| %s | %s | %s | %s | %s | %s |" % (ro["name"], ro["counted_from"], ro["evidence"], ro["cross_check"], ro["gap"], ro["fix"]))
    md.append("")

    md.append("## 6. What moves the call (all %d cases)\n" % len(tornado))
    md.append("A move above zero takes the year toward power as the limit (more chips or less power); a move below zero takes it "
              "toward chips as the limit.\n")
    for y in YEARS:
        s = stats[y]
        md.append("%s: the gap P50 runs from %s to %s GW over the cases (base %s); %d of %d cases stay within 2 GW of the base; "
                  "chips set the additions with a probability above 50%% in %d of %d cases; power sets them at the P50 in %d.\n" % (
                      y, sg(s["gap_p50_min"]), sg(s["gap_p50_max"]), sg(s["gap_p50_base"]), s["cases_within_2gw_of_base"],
                      len(tornado), s["cases_p_chips_bind_above_half"], len(tornado), len(flips[y]["power_binds_at_p50"])))
    md.append("| Case | Gap 2027 | Move 2027 | P(chips) 2027 | Gap 2028 | Move 2028 | P(chips) 2028 |\n|---|---|---|---|---|---|---|")
    md.append("| base | %s | | %s | %s | | %s |" % (sg(base["2027"]["gap"][1]), pct(base["2027"]["p_chips_bind"]), sg(base["2028"]["gap"][1]), pct(base["2028"]["p_chips_bind"])))
    for e in sorted(tornado, key=lambda e: -max(abs(e["d_gap_2027"]), abs(e["d_gap_2028"]))):
        md.append("| `%s` | %s | %s | %s | %s | %s | %s |" % (e["case"], sg(e["gap_2027"]), sg(e["d_gap_2027"]), pct(e["p_chips_bind_2027"]),
                                                          sg(e["gap_2028"]), sg(e["d_gap_2028"]), pct(e["p_chips_bind_2028"])))
    md.append("")

    md.append("## 7. Rent by link in 2027 and 2028 ($B a year)\n")
    md.append("Rent = operating profit above a normal margin. \"Now\" is the latest quarter x 4 (3Q26 for most links). Volume: units "
              "sold against the run rate of now. Rent per unit: the excess profit on one unit at the market price of the year, against "
              "now. Locked share: the part of volume whose price is held by contract, so that the reported rent lags the market.\n")
    md.append("| Link | Who | Now | 2027 | 2028 | 2027 vs now | 2028 vs now | Volume 2027 / 2028 | Rent per unit 2027 / 2028 | Locked 2027 / 2028 | State 2027 / 2028 | Measured now |\n|---|---|---|---|---|---|---|---|---|---|---|---|")
    for e in rent["links"]:
        a, b = e["by_year"]["2027"], e["by_year"]["2028"]
        md.append("| %s | %s | %s | %s | %s | %s | %s | %s | %s | %s | %s | %s |" % (
            e["name"], e["who"], tri(e["now_b"]), tri(a["rent_b"]), tri(b["rent_b"]), xs(a["vs_now"]), xs(b["vs_now"]),
            pair(hu(a["volume_index"], 2), hu(b["volume_index"], 2)), pair(hu(a["spot_index"], 2), hu(b["spot_index"], 2)),
            pair(pct(a["locked_share"]), pct(b["locked_share"])), pair(a["state"], b["state"]),
            pct(e["measured_share_now"]) if e["measured_share_now"] is not None else ""))
    md.append("| **Pool** | | %s | %s | %s | | | | | | | |" % (tri(rent["pool_b"]["2026"]), tri(rent["pool_b"]["2027"]), tri(rent["pool_b"]["2028"])))
    md.append("| Inside the AI bill | | %s | %s | %s | | | | | | | |\n" % (tri(rent["pool_in_ai_bill_b"]["2026"]), tri(rent["pool_in_ai_bill_b"]["2027"]), tri(rent["pool_in_ai_bill_b"]["2028"])))
    md.append("By group, P50 ($B): " + "; ".join("%s %s / %s / %s" % (g.replace("_", " "), cm(v["2026"][1], 0), cm(v["2027"][1], 0), cm(v["2028"][1], 0))
                                               for g, v in rent["by_group_b"].items()) + " (now / 2027 / 2028).\n")
    md.append("Rent cases (pool, $B):\n")
    md.append("| Case | 2027 | 2028 | Memory 2027 / 2028 (P50) |\n|---|---|---|---|")
    md.append("| base | %s | %s | %s / %s |" % (tri(rent["pool_b"]["2027"]), tri(rent["pool_b"]["2028"]), cm(rent["by_group_b"]["memory"]["2027"][1], 0), cm(rent["by_group_b"]["memory"]["2028"][1], 0)))
    for c, v in rent["cases"].items():
        md.append("| `%s` | %s | %s | %s / %s |" % (c, tri(v["pool_b"]["2027"]), tri(v["pool_b"]["2028"]), cm(v["memory_p50_b"]["2027"], 0), cm(v["memory_p50_b"]["2028"], 0)))
    md.append("")

    md.append("## 8. Memory in 2027 and 2028\n")
    su = memory["standard_dram_sufficiency"]
    md.append("| | 2026 | 2027 | 2028 |\n|---|---|---|---|")
    md.append("| Standard DRAM: bits made against bits wanted | %s | %s | %s |" % tuple(
        "%s (%s to %s)" % (sg(Decimal(str(su[y][1])) * 100, 1) + "%", sg(Decimal(str(su[y][0])) * 100, 1) + "%", sg(Decimal(str(su[y][2])) * 100, 1) + "%") for y in ("2026", "2027", "2028")))
    md.append("| P(short) | %s | %s | %s |" % tuple(pct(memory["p_short"][y]) for y in ("2026", "2027", "2028")))
    ms = memory["memory_share_of_ai_it_bill"]
    md.append("| Memory share of the AI IT bill | %s | %s | %s |\n" % tuple("%s (%s to %s)" % (pct(ms[y][1], 1), pct(ms[y][0], 1), pct(ms[y][2], 1)) for y in ("2026", "2027", "2028")))
    md.append("Contract-price paths (3Q26 = 1, P50):\n")
    qs = list(memory["price_paths_3q26_1"]["standard_dram_base"]["by_quarter_p50"].keys())
    md.append("| Path | " + " | ".join(qs) + " | Average 2027 | Average 2028 | Exit 2028 |\n|---|" + "---|" * (len(qs) + 3))
    names = {"standard_dram_base": "Standard DRAM, base", "standard_dram_bear": "Standard DRAM, turn in 4Q27",
             "standard_dram_makers": "Standard DRAM, makers' view", "nand_base": "NAND, base"}
    for k, v in memory["price_paths_3q26_1"].items():
        md.append("| %s | %s | %s | %s | %s |" % (names[k], " | ".join(hu(v["by_quarter_p50"][q], 2) for q in qs),
                                                tri(v["avg_2027"], 2), tri(v["avg_2028"], 2), tri(v["exit_2028"], 2)))
    h = memory["hbm_contract_against_need"]
    md.append("\nHBM: the makers plan bits at %sx (2027) and %sx (2028) of 2026 shipments; the chip count of the gap model needs %sx "
              "(%s to %s) and %sx (%s to %s). Planned over needed: %s in 2027 (%s to %s), about $%sB (%s to %s) at 2027 prices.\n" % (
                  hu(h["planned_bits_index"]["2027"][1], 2), hu(h["planned_bits_index"]["2028"][1], 2),
                  hu(h["needed_bits_index"]["2027"][1], 2), hu(h["needed_bits_index"]["2027"][0], 2), hu(h["needed_bits_index"]["2027"][2], 2),
                  hu(h["needed_bits_index"]["2028"][1], 2), hu(h["needed_bits_index"]["2028"][0], 2), hu(h["needed_bits_index"]["2028"][2], 2),
                  sg(Decimal(str(h["planned_over_needed"]["2027"][1])) * 100, 0) + "%", sg(Decimal(str(h["planned_over_needed"]["2027"][0])) * 100, 0) + "%",
                  sg(Decimal(str(h["planned_over_needed"]["2027"][2])) * 100, 0) + "%", hu(h["excess_2027_value_b"][1], 0),
                  hu(h["excess_2027_value_b"][0], 0), hu(h["excess_2027_value_b"][2], 0)))

    md.append("## 9. What is fixed for 2027 and 2028, and what is not\n")
    md.append("| Fixed by contract, guide or schedule | Label | Source |\n|---|---|---|")
    for f in A["fixed_for_2027_2028"]:
        md.append("| %s | %s | %s |" % (f["what"], f["label"], f["source"]))
    md.append("\nNot fixed:\n")
    for n in A["not_fixed"]:
        md.append("- " + n)
    md.append("")
    with open(os.path.join(OUT, "audit_2027_2028.md"), "w", encoding="utf-8") as fh:
        fh.write("\n".join(md) + "\n")

    print("rows %d, cases %d, problems %d" % (len(rows_out), len(tornado), len(problems)))
    for p in problems:
        print("PROBLEM", p)
    for y in YEARS:
        print(y, "depth weighted", depth[y]["weighted"], "base", depth[y]["base"], "counts", depth[y]["count_by_grade"])
        print(y, "stats", stats[y], "power binds at P50 in", flips[y]["power_binds_at_p50"])
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
