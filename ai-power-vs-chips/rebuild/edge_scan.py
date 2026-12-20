"""Edge-share scan (WP110): stored shares that sit exactly on a whole-percent rounding edge
(a three-decimal store such as 0.295) and the doc lines that may show them as a whole percent
(30% half up, or 29% where an older formatter sent the tie down).

The doc's rule (WP105, model item 8): a share whose stored value sits exactly on a rounding edge
shows one more decimal, with the digits from the raw value (29.5%). For a three-decimal store the
rule always gives x.5%, so a line that shows the whole percent breaks it.

Usage:
    python3 -I rebuild/edge_scan.py <repo> <out_stem> name=path[:max_line] ...

Each name=path is a markdown export of a doc tab or an HTML report; max_line cuts the file there
(for example, the main tab before its change logs). The script reads every JSON output of the repo
(not inputs, docgen, data or rebuild/out; not the older model versions), finds the stored shares
(0 < |v| <= 1, three decimals, last digit 5; a path with a part that names a unit, such as a key
with a gw, b or price word, is left out: WP113 reads the path part by part, and a p_ key is a
share) and counts a line when it holds one of the share's two whole percents (half up, or
rounded down) and, within 160 characters, the whole percents of at least two other shares of the
same object or list (two significant digits or more): the sibling rule. A second rule, the
series rule, reads a row that shows one value per year or per case: the share's series is the same
path with one part varying (a year, a list index, a case name), in key order, and a line counts when
its percent figures hold three or more members of that series in a row, in order, with the share
shown as a whole percent. A third rule, the range rule, reads a range: for a stored list of three
rising shares (P10, P50, P90, or p10/p50/p90 keys) with an edge share among them, a line counts when
it shows "A-B%" (en dash, hyphen or "to") with A shown as the P10 and B as the P90, and the edge
member shown as a whole percent (the P50 is read just before the range, as in "16% (5-34%)"). Each
rule is a matcher, not a proof: read each line by hand.

Outputs <out_stem>.json and <out_stem>.md. They hold line numbers, files and paths, never doc text.
"""
import html
import json
import os
import re
import sys
from collections import defaultdict
from datetime import date
from decimal import Decimal, ROUND_HALF_UP

OLD = re.compile(r"gap_results_v(3|4_\d+)\.json$|gap_results_v[12]\.json$|chip_inputs_v4_\d+\.json$")
SKIP = {"catalog/registry.json", "docgen/charts_manifest.json", "catalog/out/catalog.json"}
# WP113: a unit is read part by part (a word of a key between underscores), not anywhere in the
# path: "_b" no longer drops p_chips_bind, nor "_m" a _money key; a p_ key is a share.
UNIT_TOK = {"gw", "m", "b", "gwh", "mw", "tw", "bcfd", "usd", "kw", "units", "h100e", "per", "eps"}
WINDOW = 160
RUN = 3   # series rule: members of the series in a row, the share among them
TOK = re.compile(r"(?<![\d.,])(\d+(?:\.\d+)?)(?=\s?%|–\d+(?:\.\d+)?\s?%)")
NUM = r"(\d+(?:\.\d+)?)"
RNG = re.compile(r"(?<![\d.,])" + NUM + r"\s?%?\s?(?:–|-| to )\s?" + NUM + r"\s?%")   # range rule: A-B%
PRE = re.compile(r"(?<![\d.,])" + NUM + r"\s?%?\s?\(?\s?$")                            # the P50 just before it


def hu(x, k):
    return x.quantize(Decimal(1).scaleb(-k), rounding=ROUND_HALF_UP)


def walk(o, path="", parent=None):
    if isinstance(o, dict):
        for k, v in o.items():
            yield from walk(v, path + "/" + str(k), o)
    elif isinstance(o, list):
        for i, v in enumerate(o):
            yield from walk(v, path + "[%d]" % i, o)
    elif isinstance(o, Decimal):
        yield path, o, parent


def read_doc(path, mx):
    s = open(path, encoding="utf-8").read()
    if path.endswith(".html"):
        s = re.sub(r"<style.*?</style>", " ", s, flags=re.S)
        s = re.sub(r"<script.*?</script>", " ", s, flags=re.S)
        s = re.sub(r"</(p|li|tr|h\d|div|figcaption|caption)>", "\n", s)
        s = html.unescape(re.sub(r"<[^>]+>", " ", s))
    lines = s.split("\n")
    return lines[:mx] if mx else lines


def comps(path):
    return re.findall(r"/[^/\[]*|\[\d+\]", path)


def unit_path(path):
    """True when a part of the path names a unit (GW, $M, $B, a price, a count per unit...)."""
    for c in comps(path):
        name = c.lstrip("/").lower()
        if not name or name.startswith("[") or name.startswith("p_"):
            continue
        toks = re.split(r"[_\s]+", name)
        if UNIT_TOK & set(toks) or any(t.startswith("price") for t in toks):
            return True
    return False


def keyorder(k):
    m = re.match(r"\[(\d+)\]$", k) or re.match(r"/(\d+)$", k)
    return (0, int(m.group(1)), "") if m else (1, 0, k)


def shown_forms(w):
    """How a series member may show: its whole percent half up, or one decimal when that ends in .5."""
    w = abs(w) * 100
    s = {str(hu(w, 0))}
    if hu(w, 1) % 1 == Decimal("0.5"):
        s.add(str(hu(w, 1)))
    return s


def is_edge(v):
    return 0 < abs(v) <= 1 and v.as_tuple().exponent == -3 and v.as_tuple().digits[-1] == 5


def wrong_forms(v):
    """How an edge share shows when the rule is broken: its whole percent half up, or rounded down."""
    w = abs(v) * 100
    return {str(hu(w, 0)), str(hu(w - Decimal("0.5"), 0))} - {"0"}


def triples(o, path=""):
    """Stored lists of three numbers, and dicts with p10, p50 and p90 keys, as (path, [P10, P50, P90])."""
    if isinstance(o, dict):
        ks = {str(k).lower(): k for k in o}
        if all(k in ks for k in ("p10", "p50", "p90")):
            x = [o[ks[k]] for k in ("p10", "p50", "p90")]
            if all(isinstance(v, Decimal) for v in x):
                yield path, x
        for k, v in o.items():
            yield from triples(v, path + "/" + str(k))
    elif isinstance(o, list):
        if len(o) == 3 and all(isinstance(v, Decimal) for v in o):
            yield path, list(o)
        for i, v in enumerate(o):
            yield from triples(v, path + "[%d]" % i)


def pct_pat(vals):
    return re.compile("|".join(r"(?<![\d.,])" + re.escape(v) + r"\s?%" for v in sorted(vals, key=len, reverse=True)))


def json_files(repo):
    out = []
    for d, dirs, fs in os.walk(repo):
        rel = os.path.relpath(d, repo)
        if rel.startswith((".git", "data", "rebuild/out", "docgen")) or "/inputs" in "/" + rel or "/node_modules" in "/" + rel:
            dirs[:] = []
            continue
        for f in fs:
            if f.endswith(".json"):
                p = os.path.relpath(os.path.join(d, f), repo)
                if p not in SKIP and not OLD.search(p):
                    out.append(p)
    return sorted(out)


def main():
    repo = os.path.abspath(sys.argv[1])
    stem = sys.argv[2]
    docs = []
    for spec in sys.argv[3:]:
        name, rest = spec.split("=", 1)
        mx = None
        if ":" in rest and rest.rsplit(":", 1)[1].isdigit():
            rest, mx = rest.rsplit(":", 1)
            mx = int(mx)
        docs.append((name, read_doc(rest, mx), mx))
    toks = {}
    for name, lines, _ in docs:
        for j, ln in enumerate(lines, 1):
            t = TOK.findall(ln)
            if len(t) >= RUN:
                toks[(name, j)] = t
    ranges = []
    for name, lines, _ in docs:
        for j, ln in enumerate(lines, 1):
            for m in RNG.finditer(ln):
                mp = PRE.search(ln[max(0, m.start() - 14):m.start()])
                ranges.append((name, j, m.group(1), m.group(2), mp.group(1) if mp else None))
    cands = defaultdict(list)
    n_edge = 0
    n_range = 0
    by_file = defaultdict(int)
    for f in json_files(repo):
        try:
            o = json.load(open(os.path.join(repo, f), encoding="utf-8"), parse_float=Decimal)
        except Exception:
            continue
        rseen = set()
        for path, x in triples(o):
            if unit_path(path) or not all(abs(v) <= 1 for v in x) or not (x[0] <= x[1] <= x[2]):
                continue
            eg = [is_edge(v) for v in x]
            if not any(eg):
                continue
            n_range += 1
            F = [wrong_forms(v) if eg[i] else shown_forms(v) for i, v in enumerate(x)]
            for name, j, a, b, p50 in ranges:
                if a not in F[0] or b not in F[2]:
                    continue
                for i, t in ((0, a), (2, b), (1, p50)):
                    if not eg[i] or t not in F[i] or (name, j, path, i) in rseen:
                        continue
                    rseen.add((name, j, path, i))
                    v = x[i]
                    cands[(name, j)].append({"rule": "range", "file": f, "path": path, "stored": str(v),
                                             "whole_percent": t + "%",
                                             "how": "half up" if t == str(hu(abs(v) * 100, 0)) else "rounded down",
                                             "rule_shows": str(hu(abs(v) * 100, 1)) + "%",
                                             "member": ("P10", "P50", "P90")[i], "list": [str(y) for y in x]})
        series = defaultdict(dict)
        for path, v, par in walk(o):
            if abs(v) <= 1:
                cs = comps(path)
                for i in range(len(cs)):
                    series[(tuple(cs[:i]), tuple(cs[i + 1:]), cs[i][0])][cs[i]] = v
        for path, v, par in walk(o):
            if not (0 < abs(v) <= 1) or v.as_tuple().exponent != -3 or v.as_tuple().digits[-1] != 5:
                continue
            if unit_path(path):
                continue
            n_edge += 1
            by_file[f] += 1
            up = str(hu(abs(v) * 100, 0))
            down = str(hu(abs(v) * 100 - Decimal("0.5"), 0))
            cs = comps(path)
            seen = set()
            for i in range(len(cs)):
                ser = series[(tuple(cs[:i]), tuple(cs[i + 1:]), cs[i][0])]
                if len(ser) < RUN:
                    continue
                keys = sorted(ser, key=keyorder)
                pos = keys.index(cs[i])
                forms = [shown_forms(ser[k]) for k in keys]
                for (name, j), tk in toks.items():
                    for q, t in enumerate(tk):
                        if t not in (up, down) or t == "0":
                            continue
                        a = 0
                        while pos - a - 1 >= 0 and q - a - 1 >= 0 and tk[q - a - 1] in forms[pos - a - 1]:
                            a += 1
                        b = 0
                        while pos + b + 1 < len(keys) and q + b + 1 < len(tk) and tk[q + b + 1] in forms[pos + b + 1]:
                            b += 1
                        key = (name, j, t, cs[i])
                        if a + b + 1 >= RUN and key not in seen:
                            seen.add(key)
                            cands[(name, j)].append({"rule": "series", "file": f, "path": path, "stored": str(v),
                                                     "whole_percent": t + "%", "how": "half up" if t == up else "rounded down",
                                                     "rule_shows": str(hu(abs(v) * 100, 1)) + "%",
                                                     "varies": cs[i], "run": a + b + 1})
            sibs = set()
            for x in (par.values() if isinstance(par, dict) else par):
                if isinstance(x, Decimal) and x is not v and 0 < abs(x) <= 1:
                    t = str(hu(abs(x) * 100, 0))
                    if len(t) >= 2 and t not in (up, down):
                        sibs.add(t)
            if len(sibs) < 2:
                continue
            ps = pct_pat(sibs)
            for shown, how in ((up, "half up"), (down, "rounded down")):
                if shown == "0":
                    continue
                pa = pct_pat({shown})
                for name, lines, _ in docs:
                    for j, ln in enumerate(lines, 1):
                        if not pa.search(ln):
                            continue
                        best = []
                        for m in pa.finditer(ln):
                            near = sorted(set(re.sub(r"\s?%", "", x) for x in ps.findall(ln[max(0, m.start() - WINDOW):m.end() + WINDOW])))
                            if len(near) > len(best):
                                best = near
                        if len(best) >= 2:
                            cands[(name, j)].append({"rule": "siblings", "file": f, "path": path, "stored": str(v),
                                                     "whole_percent": shown + "%", "how": how,
                                                     "rule_shows": str(hu(abs(v) * 100, 1)) + "%",
                                                     "siblings_on_line": best[:6]})
    rows = [{"doc": name, "line": j, "matches": v} for (name, j), v in sorted(cands.items())]
    by_doc = defaultdict(int)
    by_rule = defaultdict(int)
    for r in rows:
        by_doc[r["doc"]] += 1
        by_rule["+".join(sorted(set(m["rule"] for m in r["matches"])))] += 1
    out = {
        "as_of": date.today().isoformat(),
        "about": "Stored shares on a whole-percent rounding edge (three decimals, last digit 5) and the doc lines that may show them as a whole percent (half up, or rounded down as Python's round() does on an even tie); the rule shows one more decimal (WP105, WP110). Three rules find a line: siblings (two other shares of the same object or list within 160 characters), series (three or more members of the share's series in a row, in key order) and range (a P10-P90 range of a stored list of three rising shares, with the edge member shown as a whole percent). A matcher, not a proof: read each line by hand. No doc text is copied here.",
        "docs": [{"doc": name, "lines_read": len(lines), "max_line": mx} for name, lines, mx in docs],
        "edge_shares": n_edge,
        "edge_shares_by_file": dict(sorted(by_file.items())),
        "range_lists_with_an_edge_share": n_range,
        "candidate_lines": len(rows),
        "candidate_lines_by_doc": dict(sorted(by_doc.items())),
        "candidate_lines_by_rule": dict(sorted(by_rule.items())),
        "candidates": rows,
    }
    with open(stem + ".json", "w", encoding="utf-8") as fh:
        json.dump(out, fh, indent=1, ensure_ascii=False)
        fh.write("\n")
    md = ["# Edge-share scan (WP110)", "",
          "Stored shares on a whole-percent rounding edge: %d in %d files. Candidate doc lines: %d." % (n_edge, len(by_file), len(rows)),
          "",
          "A line counts under the sibling rule when it holds the share's whole percent and, within %d characters, the whole percents of at least two other shares of the same object or list; under the series rule when its percent figures hold %d or more members of the share's series (the same path with one part varying) in a row, in key order; under the range rule when it shows a P10-P90 range of a stored list of three rising shares (%d such lists hold an edge share) with the edge member shown as a whole percent. By rule: %s. Read each line by hand: a line in a dated change log, or a number that is a different quantity, is not a break of the rule. No doc text is copied here." % (WINDOW, RUN, n_range, ", ".join("%s %d" % kv for kv in sorted(by_rule.items()))),
          "", "| Doc | Line | Rule | File | Path | Stored | Whole percent | How | The rule shows |", "|---|---|---|---|---|---|---|---|---|"]
    for r in rows:
        for m in r["matches"][:6]:
            md.append("| %s | %d | %s | %s | %s | %s | %s | %s | %s |" % (r["doc"], r["line"], m["rule"] + (" (%s)" % m["member"] if "member" in m else ""), m["file"], m["path"].replace("|", "/"), m["stored"], m["whole_percent"], m["how"], m["rule_shows"]))
    with open(stem + ".md", "w", encoding="utf-8") as fh:
        fh.write("\n".join(md) + "\n")
    print("edge shares %d in %d files | candidate lines %d | %s | by rule: %s" % (n_edge, len(by_file), len(rows), ", ".join("%s %d" % kv for kv in sorted(by_doc.items())), ", ".join("%s %d" % kv for kv in sorted(by_rule.items()))))


if __name__ == "__main__":
    main()
