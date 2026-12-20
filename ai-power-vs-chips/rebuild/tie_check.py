"""Tie check (WP109): every python line of the rebuild record, run in order under rebuild/tie_watch.py.

The doc rounds half-up (lib/hround.py). Python's round(), format specs such as {:.1f} and "%.1f", and
Decimal.quantize with the default rounding send a value that sits exactly on a half to the even digit, and float
noise can push a decimal half just below it (5.115 is 5.11499... in binary). The check runs each script of the
rebuild record (rebuild/out/rebuild_check.json) on a scratch copy of this folder, with each rounding point
watched, and lists every point where a value sat on a half and the script's result was not half-up. The watch
changes no output, and the scratch copy keeps this folder as it is.

Usage: python3 -I rebuild/tie_check.py <work_dir> [data/x=data/y ...] [--export <main tab export.md>]
  <work_dir>  a new or empty scratch folder; the copy goes in <work_dir>/root, the log in <work_dir>/tie_log.jsonl
  data/x=data/y  the same data folder maps as rebuild/rebuild_check.py takes
  --export    the main-tab export that docgen/check_call_table.py reads; without it that line is skipped
Writes rebuild/out/tie_check.json and rebuild/out/tie_check.md. Expect "tie points 0" outside print() calls
and the kept lines; a point inside a print() call shows on the console only. A kept line (KEPT below) is a rounding
point that keeps Python's rounding on purpose; the check lists its hits apart.
"""
import json
import os
import shutil
import subprocess
import sys
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
# Rounding points that keep Python's rounding on purpose: (script, text of the source line) -> why
KEPT = {("supply/binding_map/build_binding_map.py", 'd = {"ceiling_p10_p50_p90": [round(c, 1) for c in ceiling]'):
        "the chip ceilings are 2-decimal stores of model/results/chip_inputs_v4.json; rounding a store again at a tie "
        "follows the store, not the raw value (54.15 is stored for a raw 54.148), so the line keeps Python's round() "
        "until it can read raw values (the raw-store check, WP110, lists it)"}
args = sys.argv[1:]
export = None
if "--export" in args:
    i = args.index("--export")
    export = os.path.abspath(args[i + 1])
    del args[i:i + 2]
work = os.path.abspath(args[0])
maps = dict(a.split("=", 1) for a in args[1:])
copy = os.path.join(work, "root")
log_path = os.path.join(work, "tie_log.jsonl")
gen_out = os.path.join(work, "gen_out")
assert not os.path.exists(copy), "use a new work folder: %s exists" % copy
os.makedirs(gen_out, exist_ok=True)
shutil.copytree(ROOT, copy, symlinks=True, ignore=lambda d, names: ["data"] if os.path.abspath(d) == ROOT else [])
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
open(log_path, "w").close()
WATCH = os.path.join(copy, "rebuild", "tie_watch.py")
rec = json.load(open(os.path.join(ROOT, "rebuild", "out", "rebuild_check.json"), encoding="utf-8"))
runs, seen = [], set()
t_all = time.time()
for st in rec["steps"]:
    script = st.get("script", "")
    if st["skip"] or not script.endswith(".py"):
        continue
    line = st["line"].replace("<out_dir>", gen_out)
    if "<main tab export.md>" in line:
        if not export:
            runs.append(dict(n=st["n"], script=script, skipped="no --export given"))
            continue
        line = line.replace("<main tab export.md>", export)
    if line in seen:
        continue
    seen.add(line)
    if not line.startswith("python3 "):
        continue
    cmd = line.replace("python3 -I ", "python3 ", 1).replace("python3 ", "python3 -I %s %s " % (WATCH, log_path), 1)
    t0 = time.time()
    p = subprocess.run(["bash", "-c", cmd], cwd=copy, capture_output=True, text=True, timeout=7200)
    runs.append(dict(n=st["n"], script=script, exit=p.returncode, sec=round(time.time() - t0, 1),
                     stderr=p.stderr[-400:] if p.returncode else ""))
    print("line %d %s exit %d %.1fs" % (st["n"], script, p.returncode, time.time() - t0), flush=True)
hits = []
src_lines = {}
for raw in open(log_path, encoding="utf-8"):
    r = json.loads(raw)
    for h in r["hits"]:
        if r["script"] not in src_lines:
            src_lines[r["script"]] = open(os.path.join(copy, r["script"]), encoding="utf-8").read().split("\n")
        text = src_lines[r["script"]][h["line"] - 1].strip()
        kept = next((why for (s, t), why in KEPT.items() if s == r["script"] and text.startswith(t)), "")
        hits.append(dict(script=r["script"], argv=r["argv"][1:], kept=kept, **h))
points = sorted({(h["script"], h["line"], h["kind"], h["print"], bool(h["kept"])) for h in hits})
outside = [p for p in points if not p[3] and not p[4]]
kept_points = [p for p in points if p[4]]
res = dict(about="WP109 tie check: rounding points where a value sat on a half (within 5e-10) and the script's result "
                 "was not half-up (lib/hround.py). Watched: round(), format(), f-string and str.format() specs .Nf/.N%, "
                 "'%' formatting, Decimal.quantize(). print = the point is inside a print() call (console only).",
           record=os.path.relpath(os.path.join(ROOT, "rebuild", "out", "rebuild_check.json"), ROOT),
           minutes=round((time.time() - t_all) / 60, 1),
           lines_run=sum(1 for r in runs if "exit" in r), lines_failed=[r for r in runs if r.get("exit")],
           lines_skipped=[r for r in runs if "skipped" in r],
           tie_points=len(points), tie_points_kept=len(kept_points), tie_points_outside_print=len(outside),
           kept={"%s: %s" % k: v for k, v in KEPT.items()}, hits=hits)
os.makedirs(os.path.join(ROOT, "rebuild", "out"), exist_ok=True)
with open(os.path.join(ROOT, "rebuild", "out", "tie_check.json"), "w", encoding="utf-8") as f:
    json.dump(res, f, indent=1, ensure_ascii=False)
L = ["# Tie check (WP109)", "",
     "Each python line of the rebuild record, run under rebuild/tie_watch.py. A tie point is a rounding point where a "
     "value sat on a half and the result was not half-up. Lines run: %d; failed: %d; skipped: %d. Tie points: %d "
     "(kept on purpose: %d; others outside print() calls: %d)." % (
         res["lines_run"], len(res["lines_failed"]), len(res["lines_skipped"]), len(points), len(kept_points),
         len(outside)), ""]
if hits:
    L += ["| Script | Line | Kind | Print | Kept | Count | Example: value, decimals, result, half-up |",
          "|---|---|---|---|---|---|---|"]
    for h in sorted(hits, key=lambda h: (h["print"], h["script"], h["line"])):
        e = h["examples"][0]
        L.append("| %s | %d | %s | %s | %s | %d | %s, %s, %s, %s |" % (
            h["script"], h["line"], h["kind"], "yes" if h["print"] else "no", "yes" if h["kept"] else "no",
            h["count"], e["value"], e["nd"], e["python"], e["half_up"]))
if KEPT:
    L += ["", "Kept on purpose:"] + ["- %s: %s" % ("%s: %s" % k, v) for k, v in KEPT.items()]
for r in res["lines_failed"]:
    L += ["", "Failed: line %d %s (exit %d): %s" % (r["n"], r["script"], r["exit"], r["stderr"].replace("\n", " | "))]
with open(os.path.join(ROOT, "rebuild", "out", "tie_check.md"), "w", encoding="utf-8") as f:
    f.write("\n".join(L) + "\n")
print("lines %d, failed %d, tie points %d (kept %d, others outside print %d), %.1f min" % (
    res["lines_run"], len(res["lines_failed"]), len(points), len(kept_points), len(outside), res["minutes"]))
