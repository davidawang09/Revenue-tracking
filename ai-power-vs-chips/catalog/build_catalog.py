"""Database catalog for the US AI power vs chips work.

Reads catalog/registry.json (hand-kept) and the workstream outputs, checks that every listed path exists, counts
records, and writes:
  catalog/out/catalog.json            every data asset with files, record counts, source, access and as-of date
  catalog/out/bottleneck_ledger.csv   one row per link and year: supply, demand, headroom, P(short), who sets the level
  catalog/out/bottleneck_ledger.json  the same, plus the yearly call (which side binds)
  catalog/out/CATALOG.md              the tables in readable form, with the model map and the data-access table
If supply/rent/out/rent_balance.json exists (WS23), its rent fields are joined to the ledger by link id.

Run from ai-power-vs-chips/:  python3 -I catalog/build_catalog.py
"""
import csv, json, os, subprocess, sys
from decimal import Decimal, ROUND_HALF_UP
import os as _os, sys as _sys  # noqa: E401  WP109: one rounding rule for every script
_sys.path.insert(0, _os.path.join(_os.path.dirname(_os.path.abspath(__file__)), "..", "lib"))
from hround import hq  # noqa: E402  (lib/hround.py: round half-up on a tie, as the doc does)

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "catalog", "out")


def hu(x, nd=1):
    if x is None:
        return ""
    return str(hq(Decimal(str(x)), Decimal(1).scaleb(-nd)))


def pct(p):
    return "" if p is None else hu(Decimal(str(p)) * 100, 0) + "%"


def load(rel):
    with open(os.path.join(ROOT, rel), encoding="utf-8") as fh:
        return json.load(fh)


def expand(paths):
    files, missing = [], []
    for p in paths:
        full = os.path.join(ROOT, p)
        if os.path.isdir(full):
            for dp, dn, fn in os.walk(full):
                dn[:] = [d for d in dn if d != "__pycache__"]
                for f in sorted(fn):
                    files.append(os.path.relpath(os.path.join(dp, f), ROOT))
        elif os.path.isfile(full):
            files.append(p)
        else:
            missing.append(p)
    return sorted(set(files)), missing


def count(spec):
    rel, key = spec.split("::")
    full = os.path.join(ROOT, rel)
    # "rows" and "lines" count a CSV or text file; in a JSON file they are ordinary keys.
    if key == "rows" and not rel.endswith(".json"):
        with open(full, newline="", encoding="utf-8") as fh:
            return sum(1 for _ in csv.reader(fh)) - 1
    if key == "lines" and not rel.endswith(".json"):
        with open(full, encoding="utf-8") as fh:
            return sum(1 for line in fh if line.strip()) - 1
    d = load(rel)
    for part in key.split("."):
        d = d[part]
    return len(d)


def last_commit(paths):
    try:
        r = subprocess.run(["git", "log", "-1", "--format=%ad", "--date=short", "--"] + paths, cwd=ROOT,
                           capture_output=True, text=True, check=True)
        return r.stdout.strip() or None
    except Exception:
        return None


def readme_files():
    """Path -> description from the README's Files table."""
    out, on = {}, False
    with open(os.path.join(ROOT, "README.md"), encoding="utf-8") as fh:
        for line in fh:
            if line.startswith("## Files"):
                on = True
                continue
            if on and line.startswith("## "):
                break
            if on and line.startswith("| `"):
                cells = [c.strip() for c in line.strip().strip("|").split("|")]
                if len(cells) >= 2:
                    out[cells[0].strip("`")] = cells[1]
    return out


def access_check():
    p = os.path.join(OUT, "access_check.tsv")
    res = {}
    if os.path.exists(p):
        with open(p, encoding="utf-8") as fh:
            for row in csv.DictReader(fh, delimiter="\t"):
                res[row["id"]] = row
    return res


def status(ratio, p_sets, p_short):
    """binds: sets US additions in 30% of runs or more, or supply/demand at or below 1.02.
    tight: supply/demand below 1.25. loose: the rest; a loose link that is still short in 15% of runs or more says so."""
    if (p_sets is not None and p_sets >= 0.30) or (ratio is not None and ratio <= 1.02):
        return "binds"
    if ratio is not None and ratio < 1.25:
        return "tight"
    if p_short is not None and p_short >= 0.15:
        return "loose (short in %s of runs)" % pct(p_short)
    return "loose"


def ledger():
    bm = load("supply/binding_map/out/binding_map.json")
    gap = load("model/results/gap_results_v4.json")
    rent = None
    rp = os.path.join(ROOT, "supply", "rent", "out", "rent_balance.json")
    if os.path.exists(rp):
        with open(rp, encoding="utf-8") as fh:
            rent = json.load(fh).get("links", {})
    rows = []
    wb = {str(k): v for k, v in bm["who_binds"]["weighted_70_30"].items()}
    for c in bm["chain"]:
        for y, v in c["by_year"].items():
            row = {"link_id": c["id"], "link": c["name"], "side": c["side"], "who": c["who"], "year": int(y), "unit": c["unit"],
                   "supply_p10": None, "supply_p50": None, "supply_p90": None, "demand_p50": None, "headroom_ratio_p50": None,
                   "p_supply_below_demand": None, "p_sets_us_additions": None, "status": None,
                   "source": "supply/binding_map/out/binding_map.json"}
            if "ceiling_p10_p50_p90" in v:
                row["supply_p10"], row["supply_p50"], row["supply_p90"] = v["ceiling_p10_p50_p90"]
                row["demand_p50"] = v.get("flow_p50")
                row["headroom_ratio_p50"] = v["ratio_p10_p50_p90"][1]
            elif "supply_p10_p50_p90" in v:
                row["supply_p10"], row["supply_p50"], row["supply_p90"] = v["supply_p10_p50_p90"]
            elif "cap_thousand_fte_p50" in v:  # electricians: thousand FTE
                row["unit"] = "thousand FTE (pool the sites can draw on vs need)"
                row["supply_p50"] = v["cap_thousand_fte_p50"]
                row["demand_p50"] = v["need_thousand_fte_p10_p50_p90"][1]
                row["headroom_ratio_p50"] = v["ratio_p10_p50_p90"][1]
            elif "range_low_high" in v:
                row["supply_p10"], row["supply_p90"] = v["range_low_high"]
                row["demand_p50"] = v.get("flow_p50")
                row["headroom_ratio_p50"] = v["ratio_low_high"][0]
            row["p_supply_below_demand"] = v.get("p_below_flow", v.get("p_binds"))
            ps = v.get("p_sets_us_additions")
            row["p_sets_us_additions"] = ps.get("weighted_70_30") if isinstance(ps, dict) else None
            if c["id"] in ("grid", "onsite"):
                row["status"] = "part of usable power"
            elif v.get("calibrated_to_2026_shipments"):
                row["status"] = "calibrated to 2026 shipments (not a limit)"
            else:
                row["status"] = status(row["headroom_ratio_p50"], row["p_sets_us_additions"], row["p_supply_below_demand"])
            rows.append(row)
    # the composite power link, 2026-2030, and the chip level that money sets in 2029-2030
    weighted = gap["weighted"]
    for r in gap["base"]:
        y = r["year"]
        ratio = float(hu(Decimal(str(r["power_ai"][1])) / Decimal(str(r["chip_us"][1])), 2))
        p_power_sets = wb.get(str(y), {}).get("power") if str(y) in wb else None
        p_short = float(hu(1 - Decimal(str(weighted[str(y)])), 3))
        rows.append({"link_id": "power", "link": "Usable power for AI (grid + on-site, after AI share, lag and reuse)", "side": "power",
                     "who": "Utilities, IPPs, on-site plant makers, developers", "year": y, "unit": "US facility GW",
                     "supply_p10": r["power_ai"][0], "supply_p50": r["power_ai"][1], "supply_p90": r["power_ai"][2],
                     "demand_p50": r["chip_us"][1], "headroom_ratio_p50": ratio, "p_supply_below_demand": p_short,
                     "p_sets_us_additions": p_power_sets, "status": status(ratio, p_power_sets, p_short),
                     "source": "model/results/gap_results_v4.json (base; P(short) on the 70/30 view)"})
        if y >= 2029:
            rows.append({"link_id": "money", "link": "Money (what buyers can pay for)", "side": "chips",
                         "who": "Hyperscalers, Oracle, neoclouds, labs; their lenders", "year": y, "unit": "global facility GW",
                         "supply_p10": r["chip_global"][0], "supply_p50": r["chip_global"][1], "supply_p90": r["chip_global"][2],
                         "demand_p50": None, "headroom_ratio_p50": None, "p_supply_below_demand": None, "p_sets_us_additions": None,
                         "status": "sets the chip level (physical ceilings not built for 2029-2030)",
                         "source": "supply/money/out/money_balance.json (WS21) through gap model v4.11"})
            rows.append({"link_id": "grid", "link": "Grid connections (utility adds)", "side": "power",
                         "who": "Utilities, ISOs (PJM, ERCOT, MISO, SERC, SPP, WECC)", "year": y, "unit": "US facility GW",
                         "supply_p10": r["grid"][0], "supply_p50": r["grid"][1], "supply_p90": r["grid"][2], "demand_p50": None,
                         "headroom_ratio_p50": None, "p_supply_below_demand": None, "p_sets_us_additions": None,
                         "status": "part of usable power", "source": "supply/grid/out/grid_balance.json (WS19)"})
            rows.append({"link_id": "onsite", "link": "On-site plants (load served)", "side": "power",
                         "who": "GE Vernova, Caterpillar, Bloom, Wartsila", "year": y, "unit": "US facility GW",
                         "supply_p10": r["btm_load"][0], "supply_p50": r["btm_load"][1], "supply_p90": r["btm_load"][2], "demand_p50": None,
                         "headroom_ratio_p50": None, "p_supply_below_demand": None, "p_sets_us_additions": None,
                         "status": "part of usable power", "source": "supply/turbines/out/turbines_balance.json (WS20)"})
    # memory markets (WS24 for 2026-2028, WS25 for 2029-2030): supply against wanted bits; a short market raises price, it does not cap the chip count
    dp = os.path.join(ROOT, "supply", "dram", "out", "dram_balance.json")
    if os.path.exists(dp):
        with open(dp, encoding="utf-8") as fh:
            fl = json.load(fh)["for_ledger"]
        words = {"binds": "short (raises price; AI servers are served first)", "tight": "tight", "loose": "loose (surplus)"}
        for lid, name, who, unit, nd in (
                ("dram", "Standard DRAM (bits made against bits wanted)", "Samsung, SK hynix, Micron, CXMT", "EB of standard DRAM (without HBM)", 1),
                ("nand", "NAND flash (bits made against bits wanted)", "Samsung, SK hynix, Kioxia, Micron, SanDisk", "bit index (2026 supply = 1)", 2)):
            for y, v in fl[lid].items():
                rows.append({"link_id": lid, "link": name, "side": "chips", "who": who, "year": int(y), "unit": unit,
                             "supply_p10": v["supply"][0], "supply_p50": v["supply"][1], "supply_p90": v["supply"][2],
                             "demand_p50": v["wanted_p50"], "headroom_ratio_p50": float(hu(v["ratio_p50"], 2)),
                             "p_supply_below_demand": v["p_short"], "p_sets_us_additions": None, "status": words[v["state"]],
                             "decimals": nd, "source": "supply/dram/out/dram_balance.json (%s)" % ("WS25" if int(y) >= 2029 else "WS24")})
    if rent:
        for row in rows:
            rr = rent.get(row["link_id"])
            if rr:
                row["rent_note"] = rr.get("ledger_note")
    rows.sort(key=lambda r: (r["year"], r["side"], r["link_id"]))
    calls = []
    for r in gap["base"]:
        y = str(r["year"])
        top = bm["top_binding_link"]["weighted_70_30"].get(y)
        calls.append({"year": r["year"], "us_chips_gw_p50": r["chip_us"][1], "usable_power_gw_p50": r["power_ai"][1],
                      "gap_gw_p50": r["gap"][1], "p_chips_bind_base": r["p_chips_bind"], "p_chips_bind_weighted": weighted[y],
                      "idle_chips_end_gw_p50": r["idle_chips_end"][1], "idle_power_end_gw_p50": r["idle_power_end"][1],
                      "top_binding_link_weighted": top if top else ("money" if r["p_chips_bind"] > 0.5 else "power"),
                      "who_sets_us_additions_weighted": wb.get(y)})
    return rows, calls


def main():
    reg = load("catalog/registry.json")
    desc = readme_files()
    acc = access_check()
    assets, problems = [], []
    for a in reg["assets"]:
        files, missing = expand(a["paths"])
        if missing:
            problems.append("%s: missing %s" % (a["id"], missing))
        counts = {}
        for spec in a.get("count", []):
            try:
                counts[spec] = count(spec)
            except Exception as e:  # a wrong spec is a registry error: report it, do not hide it
                problems.append("%s: count %s failed (%s)" % (a["id"], spec, e))
        size = sum(os.path.getsize(os.path.join(ROOT, f)) for f in files)
        chk = acc.get(a.get("check", ""))
        rec = dict(a)
        rec.update({"files": [{"path": f, "what": desc.get(f)} for f in files], "n_files": len(files), "bytes": size,
                    "record_counts": counts, "last_commit": last_commit(a["paths"]),
                    "access_check": ({"http_code": chk["http_code"], "checked_utc": chk["checked_utc"], "url": chk["url"]} if chk else None)})
        assets.append(rec)
    rows, calls = ledger()
    os.makedirs(OUT, exist_ok=True)
    cat = {"_about": reg["_about"], "generated_from": "catalog/registry.json", "n_assets": len(assets),
           "n_files": sum(a["n_files"] for a in assets), "assets": assets, "blocked_sources": reg["blocked_sources"],
           "model_map": reg["model_map"], "still_top_down": reg["still_top_down"], "problems": problems}
    with open(os.path.join(OUT, "catalog.json"), "w", encoding="utf-8") as fh:
        json.dump(cat, fh, indent=1, ensure_ascii=False)
    with open(os.path.join(OUT, "bottleneck_ledger.json"), "w", encoding="utf-8") as fh:
        json.dump({"_about": "One row per link and year. Chip links in global facility GW, power links in US facility GW. "
                             "headroom_ratio = supply / demand at P50. status: binds (sets US additions in 30% of runs or more, "
                             "or ratio at or below 1.02), tight (ratio below 1.25), loose (the rest; a loose link that is short "
                             "in 15% of runs or more says so). The two memory-market rows (dram, nand; WS24 to 2028, WS25 for 2029-2030) use their own words: "
                             "short below -3%, loose above +2%; a short memory market raises price and does not cap the chip count. "
                             "All values are estimates [E] from the workstream named in source.",
                   "calls": calls, "rows": rows}, fh, indent=1, ensure_ascii=False)
    cols = ["year", "side", "link_id", "link", "who", "unit", "supply_p10", "supply_p50", "supply_p90", "demand_p50",
            "headroom_ratio_p50", "p_supply_below_demand", "p_sets_us_additions", "status", "rent_note", "source"]
    with open(os.path.join(OUT, "bottleneck_ledger.csv"), "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=cols, extrasaction="ignore")
        w.writeheader()
        for r in rows:
            w.writerow(r)

    md = ["# Database catalog", "",
          "Generated by `catalog/build_catalog.py` from `catalog/registry.json` and the workstream outputs. "
          "%d data assets, %d files." % (len(assets), cat["n_files"]), "",
          "## Model map: when and how each part was built", "",
          "| Version | Date | Kind | What it added | What it replaced |", "|---|---|---|---|---|"]
    for m in reg["model_map"]:
        md.append("| %s | %s | %s | %s | %s |" % (m["version"], m["date"], m["kind"], m["what"], m.get("replaces", "")))
    md += ["", "Still top-down (assumed, not counted):", ""] + ["- " + s for s in reg["still_top_down"]]
    md += ["", "## The call by year (gap model v4.11)", "",
           "| Year | US chips, GW | Usable power, GW | Gap, GW | P(chips bind), base / weighted | Idle chips at year end, GW | Idle power at year end, GW | Link that sets US additions most often |",
           "|---|---|---|---|---|---|---|---|"]
    for c in calls:
        md.append("| %d | %s | %s | %s | %s / %s | %s | %s | %s |" % (
            c["year"], hu(c["us_chips_gw_p50"]), hu(c["usable_power_gw_p50"]), hu(c["gap_gw_p50"]).replace("-", "−"),
            pct(c["p_chips_bind_base"]), pct(c["p_chips_bind_weighted"]), hu(c["idle_chips_end_gw_p50"]),
            hu(c["idle_power_end_gw_p50"]), c["top_binding_link_weighted"]))
    md += ["", "## Bottleneck ledger: supply / demand (headroom ratio), by link and year", "",
           "Chip links in global facility GW; power links in US facility GW. P50 values. Full ranges and probabilities are in "
           "`catalog/out/bottleneck_ledger.csv`.", "",
           "| Link | Who holds it | 2026 | 2027 | 2028 | 2029 | 2030 |", "|---|---|---|---|---|---|---|"]
    by = {}
    for r in rows:
        by.setdefault((r["side"], r["link_id"], r["link"], r["who"]), {})[r["year"]] = r
    for (side, lid, name, who), yrs in sorted(by.items()):
        cells = []
        for y in (2026, 2027, 2028, 2029, 2030):
            r = yrs.get(y)
            if not r:
                cells.append("")
            elif r["demand_p50"] is not None and r["supply_p50"] is not None:
                nd = r.get("decimals", 1)
                cells.append("%s / %s (%s) %s" % (hu(r["supply_p50"], nd), hu(r["demand_p50"], nd), hu(r["headroom_ratio_p50"], 2), r["status"]))
            elif r["supply_p50"] is not None:
                cells.append("%s (%s)" % (hu(r["supply_p50"]), r["status"].split(" (")[0]))
            else:
                cells.append("%s-%s / %s" % (hu(r["supply_p10"]), hu(r["supply_p90"]), hu(r["demand_p50"])))
        md.append("| %s (%s) | %s | %s |" % (name, side, who, " | ".join(cells)))
    md += ["", "## Data assets", "",
           "| Id | Workstream | What | One record is | Records | Source | Access | As of | Label | Feeds |", "|---|---|---|---|---|---|---|---|---|---|"]
    for a in assets:
        rc = "; ".join("%d %s" % (v, k.split("::")[1].split(".")[-1]) for k, v in a["record_counts"].items())
        ac = a["access"] + (" (HTTP %s on %s)" % (a["access_check"]["http_code"], a["access_check"]["checked_utc"][:10]) if a["access_check"] else "")
        md.append("| %s | %s | %s | %s | %s | %s | %s | %s | %s | %s |" % (
            a["id"], a["ws"], a["title"], a["record"], rc, a["source"], ac, a["as_of"], a["label"], a["feeds"]))
    md += ["", "Known gaps in detail:", ""] + ["- %s: %s" % (a["id"], a["gap"]) for a in assets if a.get("gap")]
    md += ["", "## Sources we cannot read in full", "",
           "| Host | What it holds | Status | What it costs us | What would fix it |", "|---|---|---|---|---|"]
    for b in reg["blocked_sources"]:
        md.append("| %s | %s | %s | %s | %s |" % (b["host"], b["what"], b["status"], b["cost"], b["fix"]))
    if acc:
        md += ["", "## Health check of the data pulls", "",
               "One plain ranged GET per file that the fetch scripts use (`catalog/check_access.sh`). 200 and 206 mean the file is served.", "",
               "| Pull | HTTP | Checked (UTC) | File |", "|---|---|---|---|"]
        for k, v in acc.items():
            md.append("| %s | %s | %s | %s |" % (k, v["http_code"], v["checked_utc"], v["url"]))
    with open(os.path.join(OUT, "CATALOG.md"), "w", encoding="utf-8") as fh:
        fh.write("\n".join(md) + "\n")
    print("assets %d, files %d, ledger rows %d, problems %d" % (len(assets), cat["n_files"], len(rows), len(problems)))
    for p in problems:
        print("PROBLEM", p)
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
