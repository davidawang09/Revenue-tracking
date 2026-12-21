"""Raw-store check (WP110): every stored number against its raw value; the doc numbers that may round twice.

Each python line of the README run block, as rebuild/rebuild_check.py plans it (the same skip rules and data maps;
WP124: not the stored rebuild record, which lags one commit), runs, in order, on a scratch copy of
this folder under rebuild/raw_runner.py, which keeps the script's own roundings to 1-4 decimals at 9 decimals.
Each JSON file that the line writes is compared, leaf by leaf, with the file as stored in this folder; then the
copy gets the stored file back, so each script runs on the stored inputs (the raw value of a number is its
script's own unrounded result on the stored inputs, as in WP108).

A stored number is flagged when its raw value differs from it by no more than half a unit in the last stored
place (the difference is the store's own rounding) and the two round half-up differently at one, two or three
fewer decimals: a place that shows fewer decimals than the store rounds twice there. A stored number whose raw
value is more than half a unit away is listed as not rounded once: the script built it from rounded parts, or a
rounded value changed a branch (read each by hand). Text outputs (.md, .tsv, .html) whose lines change under the
runner are counted; a changed line is text built from stored, rounded values.

--doc name=path[:max_line]  (repeat) a markdown export of a doc tab, or a report's HTML: each flag is looked for
    there; a line counts when it holds the stored value's rounding as a number and, within 160 characters of
    it, at least two other numbers of the same object or list in the output, each with two significant digits
    or more (a matcher, not a proof: read each candidate line by hand). A line with "(was" before the number is
    skipped.
--charts <dir>  the doc's chart code (<widget>.jsx files, as docgen/chart_scan.py reads them) with
    docgen/charts_manifest.json: a number in a chart's code is flagged when a stored leaf of the chart's JSON
    sources rounds half-up to it at its own decimals (as is, or x100 for a share, a leaf of at most 1) and no
    raw value does.
--export <main tab export.md>  the main-tab export that docgen/check_call_table.py reads; without it that line
    is skipped. That line writes no stores and runs as is, not under the runner: under the runner the check's
    own roundings stay raw, and it would compare raw values with the shown values of the doc.
The outputs name each doc candidate by tab and line, not by its text: open the export at that line.

Usage: python3 -I rebuild/raw_check.py <work_dir> [data/x=data/y ...] [--export <md>] [--doc name=path ...]
         [--charts <dir>]
Writes rebuild/out/raw_check.json and rebuild/out/raw_check.md; the raw values, all flags and the numbers not
rounded once go to <work_dir>/overlay.json, <work_dir>/flags.json and <work_dir>/not_once.json.
"""
import hashlib
import html
import json
import os
import re
import shutil
import subprocess
import sys
import time
from collections import defaultdict
from decimal import Decimal, ROUND_HALF_UP, InvalidOperation

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
args, export, docs_in, charts_dir, maps, work = sys.argv[1:], None, [], None, {}, None
i = 0
while i < len(args):
    a = args[i]
    if a in ("--export", "--doc", "--charts"):
        v = args[i + 1]
        if a == "--export":
            export = os.path.abspath(v)
        elif a == "--doc":
            docs_in.append(v)
        else:
            charts_dir = os.path.abspath(v)
        i += 2
        continue
    if a.startswith("data/") and "=" in a:
        k, v = a.split("=", 1)
        maps[k] = v
    elif work is None:
        work = os.path.abspath(a)
    else:
        sys.exit("unknown argument: %s" % a)
    i += 1
assert work, __doc__
copy = os.path.join(work, "root")
gen_out = os.path.join(work, "gen_out")
assert not os.path.exists(copy), "use a new work folder: %s exists" % copy
RUNNER = os.path.join(copy, "rebuild", "raw_runner.py")
TEXT = (".md", ".tsv", ".html", ".txt", ".csv")


def hu(x, k):
    return x.quantize(Decimal(1).scaleb(-k), rounding=ROUND_HALF_UP)


def tree_hashes(root):
    h = {}
    for dp, dns, fns in os.walk(root):
        dns[:] = [d for d in dns if not (dp == root and d == "data") and d != "__pycache__"]
        for fn in fns:
            p = os.path.join(dp, fn)
            if os.path.islink(p):
                continue
            with open(p, "rb") as fh:
                h[os.path.relpath(p, root)] = hashlib.sha1(fh.read()).hexdigest()
    return h


def pairs(a, b, path=""):
    if isinstance(a, dict) and isinstance(b, dict):
        for k in a:
            if k in b:
                yield from pairs(a[k], b[k], path + "/" + str(k))
    elif isinstance(a, list) and isinstance(b, list):
        for j in range(min(len(a), len(b))):
            yield from pairs(a[j], b[j], path + "[%d]" % j)
    elif isinstance(a, Decimal) and isinstance(b, (Decimal, int)) and not isinstance(b, bool):
        yield path, a, Decimal(b) if isinstance(b, int) else b


def walk(o, path="", parent=None):
    if isinstance(o, dict):
        for k, v in o.items():
            yield from walk(v, path + "/" + str(k), o)
    elif isinstance(o, list):
        for j, v in enumerate(o):
            yield from walk(v, path + "[%d]" % j, o)
    elif isinstance(o, Decimal) or (isinstance(o, int) and not isinstance(o, bool)):
        yield path, o, parent


# 1. scratch copy (data entries as links, the same maps as rebuild/rebuild_check.py)
t_all = time.time()
os.makedirs(gen_out, exist_ok=True)
shutil.copytree(ROOT, copy, symlinks=True,
                ignore=lambda d, names: (["data"] if os.path.abspath(d) == ROOT else []) + [n for n in names if n == "__pycache__"])
data = os.path.join(ROOT, "data")
os.makedirs(os.path.join(copy, "data"), exist_ok=True)
if os.path.isdir(data):
    for e in os.listdir(data):
        os.symlink(os.path.join(data, e), os.path.join(copy, "data", e))
for k, v in maps.items():
    dst = os.path.join(copy, k)
    if os.path.lexists(dst):
        os.unlink(dst)
    os.symlink(os.path.join(data, os.path.relpath(v, "data")), dst)
base = tree_hashes(copy)
sys.path.insert(0, os.path.join(ROOT, "rebuild"))
import rebuild_check  # noqa: E402  (its plan: the run block's lines with the rebuild check's own skip rules; WP124)
rec = {"steps": rebuild_check.plan(json.load(open(os.path.join(ROOT, "rebuild", "inputs", "rebuild_inputs.json"),
                                                  encoding="utf-8")), None, None, maps)}

# 2. each python line under the runner; compare; put the stored files back
flags, not_once, overlay, runs, text_files, n_leaves, n_raw = [], [], {}, [], defaultdict(int), 0, 0
seen_lines = set()
for st in rec["steps"]:
    script = st.get("script") or ""
    if st["skip"] or not script.endswith(".py"):
        continue
    line = st["line"].replace("<out_dir>", gen_out)
    as_is = "<main tab export.md>" in line   # a check of the doc: no stores; run it as is (see --export)
    if as_is:
        if not export:
            runs.append(dict(n=st["n"], script=script, skipped="no --export given"))
            continue
        line = line.replace("<main tab export.md>", export)
    if line in seen_lines or not line.startswith("python3 "):
        continue
    seen_lines.add(line)
    cmd = line if as_is else line.replace("python3 -I ", "python3 ", 1).replace("python3 ", "python3 -I -O %s " % RUNNER, 1)
    t0 = time.time()
    p = subprocess.run(["bash", "-c", cmd], cwd=copy, capture_output=True, text=True, timeout=7200)
    now = tree_hashes(copy)
    changed = sorted(f for f in now if f in base and base[f] != now[f])
    new = sorted(f for f in now if f not in base)
    nflag = 0
    for f in changed:
        src, orig = os.path.join(copy, f), os.path.join(ROOT, f)
        if f.endswith(".json"):
            try:
                a = json.load(open(orig, encoding="utf-8"), parse_float=Decimal)
                b = json.load(open(src, encoding="utf-8"), parse_float=Decimal)
            except Exception:
                shutil.copy2(orig, src)
                continue
            ov = overlay.setdefault(f, {})
            for path, s, r in pairs(a, b):
                t = format(s, "f")
                d = len(t.split(".")[1]) if "." in t else 0
                n_leaves += 1
                if r == s:
                    continue
                if abs(r - s) > Decimal(5).scaleb(-(d + 1)) + Decimal("1e-9"):
                    not_once.append(dict(n=st["n"], script=script, file=f, path=path, stored=t, raw=format(r, "f")))
                    continue
                if d < 1:
                    continue
                n_raw += 1
                ov[path] = format(r, "f")
                for k in range(d - 1, max(-1, d - 4), -1):
                    x, y = hu(s, k), hu(r, k)
                    if x != y:
                        flags.append(dict(n=st["n"], script=script, file=f, path=path, stored=t, raw=format(r, "f"),
                                          decimals_shown=k, from_stored=format(x, "f"), from_raw=format(y, "f")))
                        nflag += 1
        elif f.endswith(TEXT):
            try:
                la = open(orig, encoding="utf-8").read().split("\n")
                lb = open(src, encoding="utf-8").read().split("\n")
                text_files[f] += sum(1 for x, y in zip(la, lb) if x != y) + abs(len(la) - len(lb))
            except Exception:
                pass
        shutil.copy2(orig, src)
    for f in new:
        os.remove(os.path.join(copy, f))
    for f in base:
        if f not in now:
            os.makedirs(os.path.dirname(os.path.join(copy, f)), exist_ok=True)
            shutil.copy2(os.path.join(ROOT, f), os.path.join(copy, f))
    runs.append(dict(n=st["n"], script=script, exit=p.returncode, sec=round(time.time() - t0, 1),
                     changed=len(changed), flags=nflag, stderr=p.stderr[-400:] if p.returncode else ""))
    print("line %d %s exit %d %.1fs changed %d flags %d" % (st["n"], script, p.returncode, time.time() - t0,
                                                            len(changed), nflag), flush=True)
json.dump(overlay, open(os.path.join(work, "overlay.json"), "w"))
json.dump(flags, open(os.path.join(work, "flags.json"), "w"), indent=0)
json.dump(not_once, open(os.path.join(work, "not_once.json"), "w"), indent=0)

# 3. doc candidates (the WP108 matcher)
OLD = re.compile(r"gap_results_v(3|4_\d+)\.json$|gap_results_v[12]\.json$|chip_inputs_v4_\d+\.json$")
YEARS = {str(y) for y in range(2019, 2032)}


def variants(t):
    t = t.lstrip("-")
    vs = {t}
    ip, _, fp = t.partition(".")
    if len(ip) > 3:
        vs.add("{:,}".format(int(ip)) + ("." + fp if fp else ""))
    return vs


def pat(vs):
    return re.compile("|".join(r"(?<![\d.,])" + re.escape(v) + r"(?![\d])(?!\.\d)" for v in sorted(vs, key=len, reverse=True)))


docs = []
for spec in docs_in:
    name, rest = spec.split("=", 1)
    mx = None
    if ":" in rest and rest.rsplit(":", 1)[1].isdigit():
        rest, mx = rest.rsplit(":", 1)
        mx = int(mx)
    s = open(rest, encoding="utf-8").read()
    if rest.endswith(".html"):
        s = re.sub(r"<style.*?</style>", " ", s, flags=re.S)
        s = re.sub(r"<script.*?</script>", " ", s, flags=re.S)
        s = re.sub(r"</(p|li|tr|h\d|div|figcaption|caption)>", "\n", s)
        s = html.unescape(re.sub(r"<[^>]+>", " ", s))
    lines = s.split("\n")
    docs.append((name, lines[:mx] if mx else lines))
candidates, cache, used = defaultdict(list), {}, set()
for f in flags if docs else []:
    if OLD.search(f["file"]) or "/inputs/" in "/" + f["file"]:
        continue
    key = (f["file"], f["path"], f["decimals_shown"])
    if key in used:
        continue
    used.add(key)
    if f["file"] not in cache:
        try:
            o = json.load(open(os.path.join(ROOT, f["file"]), encoding="utf-8"), parse_float=Decimal)
            cache[f["file"]] = {pp: (v, par) for pp, v, par in walk(o)}
        except Exception:
            cache[f["file"]] = {}
    ent = cache[f["file"]].get(f["path"])
    if not ent:
        continue
    v, par = ent
    k, sibs = f["decimals_shown"], set()
    for x in (par.values() if isinstance(par, dict) else par):
        if isinstance(x, bool) or not isinstance(x, (Decimal, int)) or x is v:
            continue
        x = Decimal(x)
        t = format(x, "f")
        d = len(t.split(".")[1]) if "." in t else 0
        for kk in {k, max(0, d - 1), d}:
            if kk <= 3:
                sibs |= variants(format(hu(x, kk), "f"))
    sibs -= variants(f["from_stored"]) | variants(f["from_raw"])
    sibs = {s for s in sibs if len(s) >= 3 and s not in YEARS and s not in ("0.0", "1.0", "100", "0.00", "1.00")
            and len(s.lstrip("-").replace(",", "").replace(".", "").lstrip("0")) >= 2}   # two significant digits
    if not sibs:
        continue
    pa, ps = pat(variants(f["from_stored"])), pat(sibs)
    for name, lines in docs:
        for j, ln in enumerate(lines, 1):
            if not pa.search(ln):
                continue
            if "(was" in ln and f["from_stored"].lstrip("-") in ln.split("(was", 1)[1][:40]:
                continue
            hits = []
            for m in pa.finditer(ln):   # two numbers of the same object within 160 characters of the shown one
                near = sorted(set(ps.findall(ln[max(0, m.start() - 160):m.end() + 160])))
                if len(near) > len(hits):
                    hits = near
            if len(hits) >= 2:
                candidates[(name, j)].append(dict(file=f["file"], path=f["path"], stored=f["stored"], raw=f["raw"],
                                                  decimals_shown=k, shows=f["from_stored"], raw_shows=f["from_raw"],
                                                  siblings=hits[:8]))

# 4. chart numbers (the WP108 chart raw check)
chart_flags, chart_read = [], 0
if charts_dir:
    SKIP_KEYS = {"x", "y", "x0", "x1", "x2", "y0", "y1", "y2", "w", "h", "width", "height", "r", "rx", "ry", "cx",
                 "cy", "dx", "dy", "fontSize", "fontWeight", "opacity", "o", "strokeWidth", "top", "left", "right",
                 "bottom", "pad", "gap", "k", "s", "z", "idx", "i", "n_ticks", "shade", "row", "by", "pw", "lx", "ly"}
    NUM_KV = re.compile(r"[{,]\s*([A-Za-z_]\w*)\s*:\s*(-?\d+(?:\.\d+)?)(?![\w.])")
    NUM_ANY = re.compile(r"(?<![\w.#])(-?\d+(?:\.\d+)?)(?![\w.%])")
    STR_LIT = re.compile(r"'([^'\\]*(?:\\.[^'\\]*)*)'")
    ATTR = re.compile(r"([A-Za-z_][\w-]*)\s*=\s*$")   # a JSX attribute just before a string, as in x='671'
    LAYOUT = SKIP_KEYS | {"transform", "points", "d", "viewBox", "textAnchor", "strokeDasharray", "dominantBaseline"}
    man = json.load(open(os.path.join(ROOT, "docgen", "charts_manifest.json"), encoding="utf-8"))
    leaf_cache = {}

    def leaves_of(f):
        if f not in leaf_cache:
            stored, raw = {}, {}
            try:
                o = json.load(open(os.path.join(ROOT, f), encoding="utf-8"), parse_float=Decimal)
                ovf = overlay.get(f, {})
                for pp, v, _ in walk(o):
                    stored[pp] = Decimal(v)
                    raw[pp] = Decimal(ovf[pp]) if pp in ovf else Decimal(v)
            except Exception:
                pass
            leaf_cache[f] = (stored, raw)
        return leaf_cache[f]

    for c in (man["charts"] if isinstance(man, dict) else man):
        cf = os.path.join(charts_dir, "%s.jsx" % c.get("widget"))
        srcs = [s for s in c.get("sources", []) if s.endswith(".json")]
        if not os.path.isfile(cf) or not srcs:
            continue
        code, nums = open(cf, encoding="utf-8").read(), []
        for m in NUM_KV.finditer(code):
            if m.group(1) not in SKIP_KEYS:
                nums.append(("kv:" + m.group(1), m.group(2).lstrip("-")))
        for m in STR_LIT.finditer(code):
            s = m.group(1)
            if len(s) < 3 or s.startswith("#") or "var(" in s:
                continue
            a = ATTR.search(code[max(0, m.start() - 40):m.start()])
            if a and a.group(1) in LAYOUT:   # a place on the drawing, not a number the chart shows
                continue
            nums += [("text", n.group(1).lstrip("-")) for n in NUM_ANY.finditer(s) if sum(ch.isdigit() for ch in n.group(1)) >= 2]
        for where, n in sorted(set(nums)):
            d = len(n.split(".")[1]) if "." in n else 0
            if d == 0 and len(n) < 3:
                continue
            chart_read += 1
            try:
                N = Decimal(n)
            except InvalidOperation:
                continue
            st_hits, raw_hit = [], False
            for f in srcs:
                stored, raw = leaves_of(f)
                for pp, v in stored.items():
                    for sc in ((1, 100) if abs(v) <= 1 else (1,)):
                        if hu(v * sc, d) == N:
                            st_hits.append("%s:%s=%s" % (os.path.basename(f), pp, format(v, "f")))
                        if not raw_hit and hu(raw[pp] * sc, d) == N:
                            raw_hit = True
            if st_hits and not raw_hit:
                chart_flags.append(dict(tab=c.get("tab"), widget=c.get("widget"), where=where, number=n,
                                        stored_leaves=st_hits[:4]))

# 5. outputs
res = dict(about="WP110 raw-store check: each stored number against its raw value (the script's own unrounded result "
                 "on the stored inputs, rebuild/raw_runner.py); flags are stored numbers whose half-up rounding at 1-3 "
                 "fewer decimals differs from the raw value's; doc candidates are export lines that hold a flag's "
                 "stored rounding beside two numbers of the same object (read each by hand); chart flags are numbers "
                 "in the chart code that only a stored value, and no raw value, rounds to.",
           record="README run block (rebuild/rebuild_check.py plan)", minutes=round((time.time() - t_all) / 60, 1),
           lines_run=sum(1 for r in runs if "exit" in r), lines_failed=[r for r in runs if r.get("exit")],
           lines_skipped=[r for r in runs if "skipped" in r], leaves_compared=n_leaves, leaves_raw_differs=n_raw,
           flags=len(flags), flags_by_file={},
           text_files_changed=dict(sorted(text_files.items())), docs=[d.split("=", 1)[0] for d in docs_in],
           doc_candidates=[dict(doc=nm, line=j, flags=v[:6]) for (nm, j), v in sorted(candidates.items())],
           chart_numbers_read=chart_read, chart_flags=chart_flags, not_rounded_once=len(not_once),
           not_rounded_once_by_file={})
nb = defaultdict(int)
for x in not_once:
    nb[x["file"]] += 1
res["not_rounded_once_by_file"] = dict(sorted(nb.items(), key=lambda kv: -kv[1]))
by_file = defaultdict(int)
for f in flags:
    by_file[f["file"]] += 1
res["flags_by_file"] = dict(sorted(by_file.items(), key=lambda kv: -kv[1]))
os.makedirs(os.path.join(ROOT, "rebuild", "out"), exist_ok=True)
with open(os.path.join(ROOT, "rebuild", "out", "raw_check.json"), "w", encoding="utf-8") as fh:
    json.dump(res, fh, indent=1, ensure_ascii=False)
L = ["# Raw-store check (WP110)", "",
     "Each python line of the README run block (as the rebuild check plans it), run on a scratch copy under "
     "rebuild/raw_runner.py (the script's own "
     "roundings to 1-4 decimals kept at 9 decimals), each JSON output compared leaf by leaf with the stored file.", "",
     "- Lines run: %d; failed: %d; skipped: %d; %.1f minutes." % (res["lines_run"], len(res["lines_failed"]),
                                                                 len(res["lines_skipped"]), res["minutes"]),
     "- Stored numbers compared: %d; raw value differs by the store's rounding: %d." % (n_leaves, n_raw),
     "- Flags (the stored and the raw value round differently at 1-3 fewer decimals): %d in %d files." % (
         len(flags), len(by_file)),
     "- Text outputs with lines that change under the runner (text built from stored, rounded values): %d files, "
     "%d lines." % (len(text_files), sum(text_files.values())),
     "- Doc candidates (%s): %d lines; read each by hand." % (", ".join(res["docs"]) or "no exports given",
                                                              len(res["doc_candidates"])),
     "- Chart numbers read: %d; flagged (only a stored value rounds to it): %d." % (chart_read, len(chart_flags)),
     "- Stored numbers that are not their raw value rounded once (the raw value is more than half a unit away, so the "
     "store was built from rounded parts or a rounded value changed a branch): %d in %d files." % (
         len(not_once), len(res["not_rounded_once_by_file"])), ""]
if res["doc_candidates"]:
    L += ["## Doc candidates", "", "| Doc | Line | Shows | Raw shows | Stored | Raw | Output and path | Flags on the line |",
          "|---|---|---|---|---|---|---|---|"]
    for c in res["doc_candidates"]:
        g = c["flags"][0]
        L.append("| %s | %d | %s | %s | %s | %s | %s %s | %d |" % (c["doc"], c["line"], g["shows"], g["raw_shows"],
                                                                   g["stored"], g["raw"][:12], g["file"],
                                                                   g["path"].replace("|", "/"), len(c["flags"])))
    L.append("")
if chart_flags:
    L += ["## Chart flags", "", "| Tab | Widget | Where | Number | Stored leaves |", "|---|---|---|---|---|"]
    for c in chart_flags:
        L.append("| %s | %s | %s | %s | %s |" % (c["tab"], c["widget"], c["where"], c["number"], "; ".join(c["stored_leaves"])))
    L.append("")
L += ["## Flags by output file", "", "| File | Flags |", "|---|---|"] + ["| %s | %d |" % kv for kv in res["flags_by_file"].items()]
if not_once:
    L += ["", "## Not rounded once, by output file (first example)", "", "| File | Numbers | Path | Stored | Raw |",
          "|---|---|---|---|---|"]
    first = {}
    for x in not_once:
        first.setdefault(x["file"], x)
    for fn, k in res["not_rounded_once_by_file"].items():
        x = first[fn]
        L.append("| %s | %d | %s | %s | %s |" % (fn, k, x["path"][:80], x["stored"], x["raw"][:14]))
for r in res["lines_failed"]:
    L += ["", "Failed: line %d %s (exit %d): %s" % (r["n"], r["script"], r["exit"], r["stderr"].replace("\n", " | "))]
with open(os.path.join(ROOT, "rebuild", "out", "raw_check.md"), "w", encoding="utf-8") as fh:
    fh.write("\n".join(L) + "\n")
print("lines %d, failed %d, compared %d, raw differs %d, flags %d, doc candidates %d, chart flags %d, "
      "not rounded once %d, %.1f min" % (res["lines_run"], len(res["lines_failed"]), n_leaves, n_raw, len(flags),
                                         len(res["doc_candidates"]), len(chart_flags), len(not_once), res["minutes"]))
