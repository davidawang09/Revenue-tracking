"""Chart edge check (WP113): numbers on a rounding edge in the doc's chart code.

The doc's rule (WP105): a share whose store sits exactly on a rounding edge shows one more
decimal, with the digits from the raw value. A three-decimal store that ends in 5 (0.245)
shows as 24.5%, not 25%. A four-decimal store that ends in 5 (0.1125), shown as a percent
with one decimal, shows as 11.25, not 11.3.

Usage (from ai-power-vs-chips/):
    python3 -I docgen/chart_edge_scan.py docgen/charts_manifest.json <code_dir> <out_stem>

<code_dir> holds one <widget>.jsx per chart, as docgen/chart_scan.py reads it. Four checks:

  whole_percent   The chart rounds a value to a whole percent (Math.round(x * 100) or
                  (x * 100).toFixed(0)) in more places than it has an edge branch (the text
                  "% 10 === 5"; a site with "chart-axis", "chart-grid" or "tick" in the 250
                  characters before it is an axis label and is not counted), and its data
                  ("key:number" pairs) hold a three-decimal number
                  that ends in 5. Such a chart shows 0.245 as 25%. The edge-aware form in the
                  doc's charts: const t = v * 1000, n = Math.round(t); then
                  Math.abs(t - n) < 1e-6 && n % 10 === 5 ? (n / 10).toFixed(1) + '%'
                  : Math.round(v * 100) + '%'.
  one_decimal     The chart shows a value at one decimal of percent ((x * 100).toFixed(1)) and
                  its data hold a four-decimal number that ends in 5 (JavaScript's toFixed
                  then sends the tie one way, and the rule shows two decimals).
  data_one_decimal  The chart's data hold a series of a JSON source as percents (one key of
                  the chart, such as p, holds 100 x the members of a source list at one decimal,
                  or at two where a member is on the edge), and a four-decimal member that ends
                  in 5 is there at one decimal (half up or half even), not at two. Such a chart
                  holds 11.3 for 0.1125. A source list is a family of leaves whose paths differ
                  only in list indexes; the chart plots it when 80% or more of its members (five
                  or more) are among the key's numbers, and 80% or more of the key's numbers
                  are members of the lists it plots.
  data_whole      The same test for whole percents: one key holds 100 x the members of a source
                  list as whole numbers, or with one decimal where a member is on the edge, and
                  a member on the edge (0.535, or 0.535000 in a six-decimal copy) is there as a
                  whole number (54), not as 53.5. Lists of three or more members count here, as
                  a chart of cases often plots three or four cases a year.

A match read by hand and found to be another number goes in the chart's "edge_ok" list in the
manifest (key, number, path and why); the check then lists it as acknowledged, not as a finding,
and names any edge_ok entry that no longer matches.

A percent typed in a chart's text ("25%" for 0.245) is read by rebuild/edge_scan.py, with
each code file given as a doc (c_<widget>=<code_dir>/<widget>.jsx).

Each finding is a matcher, not a proof: read each by hand (a value in GW can equal an edge
share's percent). Outputs <out_stem>.json and <out_stem>.md, with chart ids, keys, paths and
numbers; no chart text.
"""
import json
import os
import re
import sys
from datetime import date
from decimal import Decimal, ROUND_HALF_EVEN, ROUND_HALF_UP

PAIR = re.compile(r"(?<![\w.$])([A-Za-z_]\w*):\s?(-?\d+(?:\.\d+)?)(?![\w.])")
NUMS = re.compile(r"(?<![\w.])(-?\d+\.\d+)(?![\w.])")
WHOLE = re.compile(r"Math\.round\(\s*[\w.\[\]'\"]+\s*\*\s*100\s*\)|\(\s*[\w.\[\]'\"]+\s*\*\s*100\s*\)\.toFixed\(\s*0\s*\)")
ONE = re.compile(r"\(\s*[\w.\[\]'\"]+\s*\*\s*100\s*\)\.toFixed\(\s*1\s*\)")
MARK = re.compile(r"%\s*10\s*===\s*5")
AXIS = re.compile(r"chart-axis|chart-grid|tick", re.I)   # a whole percent drawn as an axis or grid label
LAYOUT = {"x", "y", "r", "x0", "x1", "x2", "y0", "y1", "y2", "w", "h", "width", "height", "fontSize", "dx", "dy",
          "rx", "ry", "cx", "cy", "step", "gap", "pad", "left", "right", "top", "bottom", "lo", "hi", "size",
          "strokeWidth", "opacity", "fillOpacity", "min", "max", "tick", "ticks",
          "row", "col", "idx", "i", "rank", "order"}                  # index keys, not data


def walk(o, path=""):
    if isinstance(o, dict):
        for k, v in o.items():
            yield from walk(v, path + "/" + str(k))
    elif isinstance(o, list):
        for i, v in enumerate(o):
            yield from walk(v, path + "[%d]" % i)
    elif isinstance(o, Decimal):
        yield path, o


def edge3(v):
    t = v.as_tuple()
    return 0 < abs(v) <= 1 and t.exponent == -3 and t.digits[-1] == 5


def edge4(v):
    t = v.as_tuple()
    return 0 < abs(v) <= 1 and t.exponent == -4 and t.digits[-1] == 5


def one_form(v):
    """(ok, bad) for a share shown as a percent with one decimal; None for a store finer than four decimals."""
    if v.as_tuple().exponent < -4:
        return None
    d2 = v * 100
    if edge4(v):
        return d2.quantize(Decimal("0.01")), {d2.quantize(Decimal("0.1"), rounding=ROUND_HALF_UP), d2.quantize(Decimal("0.1"), rounding=ROUND_HALF_EVEN)}
    return d2.quantize(Decimal("0.1"), rounding=ROUND_HALF_UP), set()


def whole_form(v):
    """(ok, bad) for a share shown as a whole percent; a share on the edge (0.535) shows 53.5, not 54."""
    d2 = v * 100
    if edge3(v.normalize()):
        return d2.quantize(Decimal("0.1")), {d2.quantize(Decimal("1"), rounding=ROUND_HALF_UP), d2.quantize(Decimal("1"), rounding=ROUND_HALF_EVEN)}
    return d2.quantize(Decimal("1"), rounding=ROUND_HALF_UP), set()


CHECKS = (("data_one_decimal", one_form, 5), ("data_whole", whole_form, 3))


def main():
    man_p, code_dir, stem = sys.argv[1], sys.argv[2], sys.argv[3]
    man = json.load(open(man_p, encoding="utf-8"))
    findings, watch, read, missing, acked, ok_unused = [], [], 0, [], [], []
    for ch in man["charts"]:
        w = ch["widget"]
        p = os.path.join(code_dir, w + ".jsx")
        if not os.path.exists(p):
            missing.append(w)
            continue
        read += 1
        n_before = len(findings)
        code = open(p, encoding="utf-8").read()
        pairs = [(m.group(1), Decimal(m.group(2))) for m in PAIR.finditer(code) if m.group(1) not in LAYOUT]
        allnums = {Decimal(x) for x in NUMS.findall(code)}
        n_whole = sum(1 for m in WHOLE.finditer(code) if not AXIS.search(code[max(0, m.start() - 250):m.start()]))
        n_one, n_mark = len(ONE.findall(code)), len(MARK.findall(code))
        e3 = [(k, v) for k, v in pairs if edge3(v)]
        e4 = [(k, v) for k, v in pairs if edge4(v)]
        if n_whole > n_mark:
            if e3:
                findings.append({"widget": w, "tab": ch["tab"], "check": "whole_percent", "formatters": n_whole,
                                 "edge_branches": n_mark, "edge_values": ["%s:%s" % kv for kv in e3]})
            else:
                watch.append({"widget": w, "tab": ch["tab"], "formatters": n_whole, "edge_branches": n_mark})
        if n_one and e4:
            findings.append({"widget": w, "tab": ch["tab"], "check": "one_decimal", "formatters": n_one,
                             "edge_values": ["%s:%s" % kv for kv in e4]})
        keys = {}
        for k, v in pairs:
            keys.setdefault(k, []).append(v)
        fams = {}
        for f in ch.get("sources", []):
            if not f.endswith(".json") or not os.path.exists(f):
                continue
            try:
                o = json.load(open(f, encoding="utf-8"), parse_float=Decimal)
            except Exception:
                continue
            for path, v in walk(o):
                if 0 < abs(v) <= 1 and "[" in path:
                    fams.setdefault((f, re.sub(r"\[\d+\]", "[*]", path)), []).append((path, v))
        for check, form, min_fam in CHECKS:
            for k, vals in keys.items():
                if len(vals) < 5:
                    continue
                vs = set(vals)
                plotted, union = [], set()
                for (f, fam), mem in fams.items():
                    forms = []
                    for path, v in mem:
                        okbad = form(v)
                        if okbad is not None:
                            forms.append((path, v) + okbad)
                    if len(forms) < min_fam:
                        continue
                    if sum(1 for path, v, ok, bad in forms if ok in vs or bad & vs) / len(forms) < 0.8:
                        continue
                    plotted.append((f, forms))
                    for path, v, ok, bad in forms:
                        union.add(ok)
                        union |= bad
                if not plotted or sum(1 for x in vals if x in union) / len(vals) < 0.8:
                    continue
                for f, forms in plotted:
                    for path, v, ok, bad in forms:
                        hit = bad & vs
                        if hit and ok not in vs:
                            findings.append({"widget": w, "tab": ch["tab"], "check": check, "key": k,
                                             "number": str(sorted(hit)[0]), "file": f, "path": path, "stored": str(v),
                                             "rule_shows": str(ok)})
        oks = ch.get("edge_ok", [])
        used = set()
        keep = []
        for x in findings[n_before:]:
            m = [i for i, e in enumerate(oks) if x.get("key") == e.get("key") and x.get("path") == e.get("path")
                 and Decimal(str(x.get("number", "nan"))) == Decimal(str(e.get("number")))]
            if m:
                used.update(m)
                acked.append(dict(x, why=oks[m[0]].get("why", "")))
            else:
                keep.append(x)
        findings[n_before:] = keep
        ok_unused += ["%s %s:%s %s" % (w, e.get("key"), e.get("number"), e.get("path")) for i, e in enumerate(oks) if i not in used]
    by = {}
    for x in findings:
        by[x["check"]] = by.get(x["check"], 0) + 1
    out = {"as_of": date.today().isoformat(),
           "about": "Chart edge check (WP113): charts that round a share on a rounding edge to a whole percent with no edge branch, charts that show four-decimal edge values at one decimal with toFixed, and one-decimal numbers in chart data that equal a four-decimal edge store of the chart's sources (the rule shows two decimals), and whole numbers in chart data that equal a three-decimal edge store (the rule shows one decimal). A matcher, not a proof: read each by hand. No chart text is copied here.",
           "charts_read": read, "charts_without_code": missing, "findings_by_check": by,
           "findings": findings, "acknowledged": acked, "edge_ok_not_matched": ok_unused,
           "watch_whole_percent_without_edge_branch": watch}
    with open(stem + ".json", "w", encoding="utf-8") as fh:
        json.dump(out, fh, indent=1, ensure_ascii=False)
        fh.write("\n")
    md = ["# Chart edge check (WP113)", "",
          "Charts read: %d. Findings: %d (%s). Acknowledged matches (read by hand; the manifest's edge_ok): %d. Charts with a whole-percent formatter and no edge branch, but no edge value in their data now: %d (watch them when their data change)."
          % (read, len(findings), ", ".join("%s %d" % kv for kv in sorted(by.items())) or "none", len(acked), len(watch)), "",
          "| Chart | Tab | Check | Detail |", "|---|---|---|---|"]
    for x in findings:
        if x["check"] in ("data_one_decimal", "data_whole"):
            det = "%s:%s; %s %s = %s; the rule shows %s" % (x["key"], x["number"], x["file"], x["path"].replace("|", "/"), x["stored"], x["rule_shows"])
        else:
            det = "%d formatter(s), %d edge branch(es); edge values %s" % (x["formatters"], x.get("edge_branches", 0), ", ".join(x["edge_values"][:8]))
        md.append("| %s | %s | %s | %s |" % (x["widget"], x["tab"], x["check"], det))
    if not findings:
        md.append("| none | | | |")
    if acked:
        md += ["", "Acknowledged:", ""]
        md += ["- %s (%s), %s:%s; %s %s = %s: %s" % (x["widget"], x["tab"], x["key"], x["number"], x["file"], x["path"], x["stored"], x["why"]) for x in acked]
    if ok_unused:
        md += ["", "edge_ok entries that no longer match (remove or update them): " + "; ".join(ok_unused) + "."]
    if watch:
        md += ["", "Watch (no edge value now): " + ", ".join("%s (%s)" % (x["widget"], x["tab"]) for x in watch) + "."]
    with open(stem + ".md", "w", encoding="utf-8") as fh:
        fh.write("\n".join(md) + "\n")
    print("charts read %d | findings %d (%s) | acknowledged %d | edge_ok not matched %d | watch %d | no code %d"
          % (read, len(findings), ", ".join("%s %d" % kv for kv in sorted(by.items())) or "none", len(acked), len(ok_unused), len(watch), len(missing)))


if __name__ == "__main__":
    main()
