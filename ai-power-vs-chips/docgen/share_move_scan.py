"""Share-move scan (WP127): shares whose shown form moved since a base commit, and the doc lines
that may still show the old form.

Usage (from ai-power-vs-chips/):
    python3 -I docgen/share_move_scan.py <base_commit> <out_stem> name=path[:max_line] ...

Each name=path is a markdown export of a doc tab or an HTML file (the summary report, the site
ledger); max_line cuts the file there (for example, the main tab before its change logs).

The script reads the JSON files that changed between <base_commit> and the working tree
(git diff --name-only; not data, docgen, rebuild/out, the catalog or the older model versions;
inputs count, because the doc quotes some of them). It keeps the stored shares: 0 < v <= 1, with
decimals, and no part of the path that names a unit (as rebuild/edge_scan.py reads a path: a word of
a key between underscores such as gw, b or a price word; a p_ key is a share) or a change in points
(pts, points, delta, change, diff). For each share it writes the old and the new store the way the
doc shows a share: the whole percent half up, or one decimal when the store sits on a rounding edge
(three decimals, last digit 5: WP105's rule), and the one-decimal percent of a store with three
decimals or more. Where a shown form of the old store is not a shown form of the new one, it looks
in each text for that form as a percent ("78%", "46.8%", or the first number of "78-80%"), with two
digits or more. docgen/stale_scan.py drops forms with fewer than three digits, so it cannot see a
whole percent such as "78%"; WP127 found two stale shares of that kind by hand.

Each hit gets a score: the words of the share's path (stems of five letters; words of three or four
letters as whole words) found within 160 characters of it; a year counts half. Hits are listed by
score; a place that matches several shares of one file is one hit, with the best score. A hit is
set aside (not scored) when "was" opens its parentheses, "before" comes just before
it, or it is the first number of "from X to Y", because those notes give old values on purpose.
The result is a list for a hand check, not a verdict: most hits are other values with the same
digits.

Outputs <out_stem>.json and <out_stem>.md (with the text around each hit, for the hand check: keep
them out of the repo).
"""
import html
import json
import re
import subprocess
import sys
from decimal import Decimal, ROUND_HALF_UP

OLD = re.compile(r"gap_results_v(3|4_\d+)\.json$|gap_results_v[12]\.json$|chip_inputs_v4_\d+\.json$")
SKIP_PREFIX = ("data/", "docgen/", "rebuild/out/", "catalog/")
UNIT_TOK = {"gw", "m", "b", "gwh", "mw", "tw", "bcfd", "usd", "kw", "units", "h100e", "per", "eps"}
POINT_TOK = {"pts", "points", "delta", "change", "diff"}
GENERIC = {"the", "and", "out", "raw", "value", "values", "share", "shares", "base", "case", "cases",
           "year", "years", "all", "sum", "total", "mid", "low", "high", "row", "rows", "list", "data",
           "run", "runs", "model", "result", "results", "p10", "p50", "p90", "by", "of", "in", "to"}
WINDOW = 160
YEAR = re.compile(r"^(19|20)\d\d$")


def hu(x, k):
    return x.quantize(Decimal(1).scaleb(-k), rounding=ROUND_HALF_UP)


def walk(o, path=""):
    if isinstance(o, dict):
        for k, v in o.items():
            yield from walk(v, path + "/" + str(k))
    elif isinstance(o, list):
        for i, v in enumerate(o):
            yield from walk(v, path + "[%d]" % i)
    elif isinstance(o, Decimal):
        yield path, o


def comps(path):
    return re.findall(r"/[^/\[]*|\[\d+\]", path)


def unit_or_points(path):
    """True when a part of the path names a unit (as in rebuild/edge_scan.py) or a change in points."""
    for c in comps(path):
        name = c.lstrip("/").lower()
        if not name or name.startswith("["):
            continue
        toks = set(re.split(r"[_\s]+", name))
        if POINT_TOK & toks:
            return True
        if name.startswith("p_"):
            continue
        if UNIT_TOK & toks or any(t.startswith("price") for t in toks):
            return True
    return False


def read_doc(path, mx):
    s = open(path, encoding="utf-8").read()
    if path.endswith(".html"):
        s = re.sub(r"<style.*?</style>", " ", s, flags=re.S)
        s = re.sub(r"<script.*?</script>", " ", s, flags=re.S)
        s = re.sub(r"</(p|li|tr|h\d|div|figcaption|caption)>", "\n", s)
        s = html.unescape(re.sub(r"<[^>]+>", " ", s))
    lines = s.split("\n")
    return lines[:mx] if mx else lines


def shown(v):
    """The forms in which the doc may show a stored share v (as percent text, no sign)."""
    t = v.as_tuple()
    d = -t.exponent if t.exponent < 0 else 0
    w = v * 100
    out = set()
    if d == 3 and t.digits[-1] == 5:
        out.add(str(hu(w, 1)))
    else:
        out.add(str(hu(w, 0)))
    if d >= 3:
        out.add(str(hu(w, 1)))
    if d == 4 and t.digits[-1] == 5:
        out.add(str(hu(w, 2)))
    return {f for f in out if sum(c.isdigit() for c in f) >= 2 and Decimal(f) != 0}


def words(path):
    out = {}
    for c in comps(path):
        name = c.lstrip("/").lower()
        if not name or name.startswith("["):
            continue
        for t in re.split(r"[^a-z0-9]+", name):
            if YEAR.match(t):
                out[t] = 0.5
            elif len(t) >= 3 and t not in GENERIC and not t.isdigit():
                out[t] = 1.0
    return out


def score(ws, text):
    low = text.lower()
    s = 0.0
    for t, wt in ws.items():
        if len(t) >= 5 and not YEAR.match(t):
            if t[:5] in low:
                s += wt
        elif re.search(r"(?<![a-z0-9])" + re.escape(t) + r"(?![a-z0-9])", low):
            s += wt
    return s


def noted(line, start):
    pre = line[max(0, start - 40):start]
    if re.search(r"\(\s*was\s*[^)]*$", line[max(0, start - 60):start]) or re.search(r"\bbefore\s*$", pre):
        return True
    return bool(re.search(r"\bfrom\s*$", pre))


def main():
    if len(sys.argv) < 4:
        sys.exit(__doc__)
    base, stem = sys.argv[1], sys.argv[2]
    docs = []
    for spec in sys.argv[3:]:
        name, rest = spec.split("=", 1)
        m = re.match(r"(.*?)(?::(\d+))?$", rest)
        docs.append((name, read_doc(m.group(1), int(m.group(2)) if m.group(2) else 0)))
    names = subprocess.run(["git", "diff", "--name-only", "--relative", base, "--", "*.json"],
                           capture_output=True, text=True, check=True).stdout.split()
    files = sorted(p for p in names if not p.startswith(SKIP_PREFIX) and not OLD.search(p))
    moves, best, n_zero, n_noted, n_new = [], {}, 0, 0, 0
    for f in files:
        old_txt = subprocess.run(["git", "show", "%s:./%s" % (base, f)], capture_output=True, text=True)
        if old_txt.returncode != 0:
            n_new += 1
            continue
        try:
            old = dict(walk(json.loads(old_txt.stdout, parse_float=Decimal)))
            new = dict(walk(json.load(open(f, encoding="utf-8"), parse_float=Decimal)))
        except (OSError, ValueError):
            continue
        for path, ov in old.items():
            nv = new.get(path)
            if nv is None or nv == ov or unit_or_points(path):
                continue
            if not (0 < ov <= 1 and 0 < nv <= 1):
                continue
            of, nf = shown(ov), shown(nv)
            gone = sorted(of - nf)
            if not gone:
                continue
            moves.append({"file": f, "path": path, "old": str(ov), "new": str(nv),
                          "old_forms": sorted(of), "new_forms": sorted(nf), "moved": gone})
            ws = words(path)
            pat = re.compile("|".join(r"(?<![\d.,])" + re.escape(g) + r"(?=\s?%|\s?[–-]\s?\d+(?:\.\d+)?\s?%)"
                                      for g in sorted(gone, key=len, reverse=True)))
            for dn, lines in docs:
                for i, line in enumerate(lines, 1):
                    for m in pat.finditer(line):
                        if noted(line, m.start()):
                            n_noted += 1
                            continue
                        ctx = line[max(0, m.start() - WINDOW):m.end() + WINDOW]
                        sc = score(ws, ctx)
                        if sc == 0:
                            n_zero += 1
                            continue
                        key = (dn, i, m.start(), f)
                        h = best.get(key)
                        if h is None or sc > h["score"]:
                            best[key] = {"score": sc, "doc": dn, "line": i, "form": m.group(0) + "%",
                                         "new_forms": [x + "%" for x in sorted(nf)], "file": f, "path": path,
                                         "paths": (h["paths"] if h else 0) + 1, "context": ctx.replace("\n", " ")}
                        else:
                            h["paths"] += 1
    hits = sorted(best.values(), key=lambda h: (-h["score"], h["doc"], h["line"]))
    res = {"base": base, "files_changed": len(files), "files_new": n_new, "moves": moves,
           "hits": hits, "hits_score_0": n_zero, "hits_noted": n_noted}
    json.dump(res, open(stem + ".json", "w", encoding="utf-8"), indent=1, ensure_ascii=False)
    md = ["# Share-move scan against %s" % base, "",
          "%d changed JSON files (%d new); %d shares whose shown form moved; %d hits with a score above 0; "
          "%d with score 0 (not listed); %d in was/before/from notes (not listed)."
          % (len(files), n_new, len(moves), len(hits), n_zero, n_noted), "",
          "A hit is one place in a text for one file; where several shares of the file match it, the row gives the",
          "best-scoring share and the count of shares.", "",
          "| Score | Doc:line | Old form | New form | File and path (shares) | Text around it |", "|---|---|---|---|---|---|"]
    for h in hits:
        md.append("| %.1f | %s:%d | %s | %s | %s%s (%d) | %s |" % (
            h["score"], h["doc"], h["line"], h["form"], ", ".join(h["new_forms"]), h["file"], h["path"],
            h["paths"], h["context"].replace("|", "/")))
    open(stem + ".md", "w", encoding="utf-8").write("\n".join(md) + "\n")
    print("files %d (new %d); moves %d; hits %d; score 0 %d; noted %d" % (len(files), n_new, len(moves), len(hits), n_zero, n_noted))


if __name__ == "__main__":
    main()
