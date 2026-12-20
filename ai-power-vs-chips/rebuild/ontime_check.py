"""On-time check (WP117): the call table's on-time rows and simple break-even, on other seeds and links.

The seed check (rebuild/seed_check.py, WP115) and the link check (rebuild/link_check.py, WP116) run the gap
model and the reconciliation again, with other seeds and with other links between the model's draws, and read
the numbers of the call table that those two scripts write. Three rows of the call table come from the site
scripts that run after them, and neither check read them:
  power switched on at on-time base rates   the mid, low and high case and the back-test, 2027 and 2028
                                            (sites/arrival_rates.py, from the evidence grades of
                                            sites/site_ledger.py and the rates of sites/ontime_backtest.py);
  chips the limit at on-time base rates     the mid case and the back-test, reconciled chip mix, 2027 and 2028
                                            (sites/arrival_rates.py runs the gap model's draws through
                                            sites/gap_head.py, with the power cut to what the rates deliver);
  break-even power switched on              the simple break-even (sites/site_ledger.py: the power at which
                                            usable power just meets the median chips, from the model's
                                            medians) and, in the same cell, the reconciliation's (chips the
                                            limit in half of the runs), 2027 and 2028.
All of them read the gap results, and the odds also run the model's own draws, so a new seed or a new link
moves them.

For the model's own seed and links, each seed of the seed check and each link setting of the link check, this
check runs the gap model, the reconciliation (with the arguments of its README line) and the three site scripts
in their README order (the ledger with <epoch_dir>, the back-test, the on-time rates), in a copy of this folder
(data/ left out) in which only the model's seed line or its link lines differ: the same lines as in the two
checks, with the values written in the line. The copy is put back before each run, and after each run the
check lists any file that the scripts changed other than their own outputs. The first run keeps the model's
own seed and links: it must give the stored gap results, reconciliation, ledger, back-test and on-time rates
byte for byte; if it does not, the check stops (exit 1). Each run's gap results and reconciliation must also
give the numbers that rebuild/out/seed_check.json or rebuild/out/link_check.json records for that run, so the
runs here are the runs of those two records.

The numbers are read as stored and shown with the call table's rules (docgen/check_call_table.py): GW at one
decimal half-up (the back-test at two decimals on a rounding edge, as the doc shows it), shares in whole
percents half-up (one decimal on a rounding edge). The simple break-even is also read raw: the ledger's formula
on the run's medians. A move is a value less the value of the first run: in points for a share and in GW for a
GW number. "Direction" asks whether a share stays on the same side of one half in every run. A cell holds if it
shows the same text in every run.

Usage (from ai-power-vs-chips/):
    python3 -I rebuild/ontime_check.py <work_dir> <epoch_dir> [--jobs N]
<epoch_dir> is the Epoch download that the ledger reads (data/epoch in the README run order). A run takes
about two and a half minutes; the 23 runs take about half an hour with --jobs 2. <work_dir> must be outside
this folder. Writes rebuild/out/ontime_check.json and rebuild/out/ontime_check.md; the copies, the outputs of
each run and the logs stay in <work_dir>.
"""
import filecmp
import importlib.util
import json
import os
import queue
import shutil
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "lib"))
from hround import hround  # noqa: E402  (lib/hround.py: round half-up on a tie, as the doc does)


def _load(name, rel):
    spec = importlib.util.spec_from_file_location(name, os.path.join(ROOT, rel))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


CCT = _load("check_call_table", "docgen/check_call_table.py")   # the doc's display rules: pct(), gw(), gw_edge()
SC = _load("seed_check", "rebuild/seed_check.py")               # the seed line, the seeds and the numbers read
LC = _load("link_check", "rebuild/link_check.py")               # the link lines and the link settings
MODEL = SC.MODEL
SITE_OUTPUTS = ["sites/out/site_ledger.json", "sites/out/site_ledger.tsv", "report/site_ledger_2027.html",
                "sites/out/ontime_backtest.json", "sites/out/arrival_base_rates.json"]
SITE_LINES = ["python3 -I sites/site_ledger.py data/epoch", "python3 -I sites/ontime_backtest.py",
              "python3 -I sites/arrival_rates.py"]
REPRODUCE = {"gap results": SC.GAP_OUT, "reconciliation": SC.RECON_OUT, "ledger": "sites/out/site_ledger.json",
             "back-test": "sites/out/ontime_backtest.json", "on-time rates": "sites/out/arrival_base_rates.json"}
ROW_POWER = "Power switched on at on-time base rates (low\u2013high case; back-test)"
ROW_ODDS = "Chips are the limit at on-time base rates (back-test), reconciled chip mix"
ROW_BE = "Break-even power switched on: simple; chips the limit in half of runs"
CASES = [("mid", "mid case"), ("low", "low case"), ("high", "high case"), ("backtest", "back-test")]
ODDS_CASES = [("mid", "mid case"), ("backtest", "back-test")]
FAMILIES = [("seed", "seed")] + LC.FAMILIES
YEARS = ["2027", "2028"]


def site_lines_in_order():
    """The three site lines must be in the README run order, in this order (the ledger's second run follows)."""
    lines = [ln.strip() for ln in open(os.path.join(ROOT, "README.md"), encoding="utf-8")]
    at = []
    for want in SITE_LINES:
        idx = [i for i, ln in enumerate(lines) if ln == want and (not at or i > at[-1])]
        assert idx, "README.md has no run line %r after the line before it" % want
        at.append(idx[0])
    assert at[1] - at[0] < 10 and at[2] - at[1] < 10, "the three site lines are not together in the run order"


def model_source(seed, links):
    """The model's source with its seed written in the seed line and, for a link run, the links written in the
    link lines (the link check's lines, with the values in place of the reads of sys.argv)."""
    src = open(os.path.join(ROOT, MODEL), encoding="utf-8").read()
    found = SC.SEED_RE.findall(src)
    assert len(found) == 1 and src.count("default_rng(") == 1, "the model must make its one generator on one line"
    out = SC.SEED_RE.sub("rng = np.random.default_rng(%d)" % seed, src)
    if links is not None:
        ry, rcp, k = links
        assert len(LC.RHO_RE.findall(out)) == 1, "the model must set its two links on one line"
        uses = [ln for ln in out.split("\n") if "RHO_CP" in ln and not LC.RHO_RE.match(ln)]
        assert uses == [LC.POW_LINE, LC.BTM_LINE], "the chip-power link is used in other places than the two power scores"
        argv_k = 'float(__import__("sys").argv[5])'
        assert LC.BTM_NEW.count(argv_k) == 1 and "argv" not in LC.POW_NEW
        out = LC.RHO_RE.sub("RHO_YEARS, RHO_CP = %r, %r" % (float(ry), float(rcp)), out)
        out = out.replace(LC.POW_LINE, LC.POW_NEW).replace(LC.BTM_LINE, LC.BTM_NEW.replace(argv_k, repr(float(k))))
    assert "argv" not in out, "the copy of the model reads sys.argv"
    return out, int(found[0])


def copy_tree(src, dst, top_only_data=True):
    """A copy of a folder without __pycache__ and, at its top, without data/."""
    def ignore(d, names):
        drop = {n for n in names if n == "__pycache__"}
        if top_only_data and os.path.abspath(d) == os.path.abspath(src):
            drop |= {n for n in names if n == "data"}
        return drop
    shutil.copytree(src, dst, ignore=ignore, symlinks=True)


def files_of(top):
    out = set()
    for d, dirs, files in os.walk(top):
        dirs[:] = [x for x in dirs if x != "__pycache__"]
        out |= {os.path.relpath(os.path.join(d, f), top) for f in files}
    return out


def other_changes(slot, base, own_files):
    """Files of the copy that differ from the base copy, other than the files the steps write."""
    a, b = files_of(slot), files_of(base)
    out = sorted("%s (new)" % f for f in a - b) + sorted("%s (gone)" % f for f in b - a)
    out += sorted(f for f in a & b if f not in own_files
                  and not filecmp.cmp(os.path.join(slot, f), os.path.join(base, f), shallow=False))
    return out


def run_one(st, slots, base, work, rargs, epoch, outputs):
    key, fam, seed, links, what = st
    slot = slots.get()
    t0 = time.time()
    try:
        for rel in outputs + [MODEL]:
            shutil.copy2(os.path.join(base, rel), os.path.join(slot, rel))
        with open(os.path.join(slot, MODEL), "w", encoding="utf-8") as f:
            f.write(model_source(seed, links)[0])
        out = os.path.join(work, "runs", key)
        os.makedirs(out, exist_ok=True)
        steps = [("gap", [MODEL]), ("recon", ["recon/build_recon.py"] + rargs),
                 ("ledger", ["sites/site_ledger.py", epoch]), ("backtest", ["sites/ontime_backtest.py"]),
                 ("ontime", ["sites/arrival_rates.py"])]
        for name, cmd in steps:
            with open(os.path.join(out, name + ".log"), "w") as log:
                p = subprocess.run([sys.executable, "-I"] + cmd, cwd=slot, stdout=log, stderr=subprocess.STDOUT,
                                   timeout=1800)
            if p.returncode:
                return key, "%s exited %d (see %s)" % (name, p.returncode, os.path.join(out, name + ".log")), \
                    time.time() - t0, []
        for rel in outputs:
            shutil.copy2(os.path.join(slot, rel), os.path.join(out, rel.replace("/", "__")))
        return key, None, time.time() - t0, other_changes(slot, base, set(outputs + [MODEL]))
    finally:
        slots.put(slot)


def read_run(out):
    """Every number read in a run, as {key: dict}; and the call-table cells, as {(row, year): text}."""
    def J(rel):
        return json.load(open(os.path.join(out, rel.replace("/", "__")), encoding="utf-8"))
    ab, led, g, rc = J("sites/out/arrival_base_rates.json"), J("sites/out/site_ledger.json"), J(SC.GAP_OUT), J(SC.RECON_OUT)
    cases = {c["id"]: c for c in ab["cases"]}
    base = {str(b["year"]): b for b in g["base"]}
    nums, cells = {}, {}

    def put(row, part, y, unit, store, raw=None, edge=False):
        shown = CCT.pct(store) if unit == "share" else (CCT.gw_edge(store) if edge else CCT.gw(store))
        nums["%s | %s | %s" % (row, part, y)] = {"row": row, "part": part, "year": y, "unit": unit, "store": store,
                                                 "raw": raw, "shown": shown}

    for y in YEARS:
        for cid, part in CASES:
            put(ROW_POWER, part, y, "GW", cases[cid]["power_gw"][y], edge=(cid == "backtest"))
        for cid, part in ODDS_CASES:
            put(ROW_ODDS, part, y, "share", cases[cid][y]["p_year"]["blend"])
        b = base[y]                                  # the ledger's formula, in its order (sites/site_ledger.py)
        fixed = b["power_ai"][1] - b["total_on"][1] * b["ai_share"][1]
        raw = (b["chip_us"][1] - fixed) / b["ai_share"][1]
        store = led["breakeven_%s" % y]["power_switched_on_gw"]
        assert hround(raw, 1) == store, "the ledger's simple break-even does not round from its formula (%s)" % y
        put(ROW_BE, "simple", y, "GW", store, hround(raw, 6))
        put(ROW_BE, "chips the limit in half of runs", y, "GW", rc["breakeven_power"]["our_chips"][y]["total_on_gw"])
        n = {k: v["shown"] for k, v in nums.items() if v["year"] == y}
        cells[(ROW_POWER, y)] = "%s (%s\u2013%s; %s)" % tuple(n["%s | %s | %s" % (ROW_POWER, p, y)] for _, p in CASES)
        cells[(ROW_ODDS, y)] = "%s (%s)" % tuple(n["%s | %s | %s" % (ROW_ODDS, p, y)] for _, p in ODDS_CASES)
        cells[(ROW_BE, y)] = "%s; %s" % (n["%s | simple | %s" % (ROW_BE, y)],
                                         n["%s | chips the limit in half of runs | %s" % (ROW_BE, y)])
    k = {c: cases[c]["k"] for c in ("mid", "backtest")}
    return nums, cells, {"k_mid": k["mid"], "k_backtest": k["backtest"],
                         "grades_total_gw": {y: ab["totals_gw"][y] for y in YEARS},
                         # the model's median total less the sum of the medians of its grid and on-site lines; grade 4
                         # of the ledger takes it (before WP117 the ledger stopped in 2027 if it was not zero)
                         "total_less_lines_gw": {y: led["evidence_%s" % y]["total_median_difference_gw"] for y in YEARS}}


def records_match(per_run, own_seed, settings):
    """Do the gap results and reconciliation of each run give the numbers of the seed and link checks' records?"""
    sc = json.load(open(os.path.join(ROOT, "rebuild", "out", "seed_check.json"), encoding="utf-8"))
    lc = json.load(open(os.path.join(ROOT, "rebuild", "out", "link_check.json"), encoding="utf-8"))
    keys = {s[0] for s in settings}
    bad = []
    if sc["own_seed"] != own_seed or ["seed_%d" % s for s in sc["seeds"]] != [s[0] for s in settings if s[1] == "seed"]:
        bad.append("the seeds differ from rebuild/out/seed_check.json")
    lc_keys = set(lc["rows"][0]["at"]) - {"stored"}
    if lc_keys != {s[0] for s in settings if s[1] not in ("own", "seed")}:
        bad.append("the link settings differ from rebuild/out/link_check.json")
    for rec, runs in ((sc, lambda r: [("own", r["ours"])] + [("seed_" + s, v) for s, v in r["seeds"].items()]),
                      (lc, lambda r: [("own" if k == "stored" else k, v) for k, v in r["at"].items()])):
        for r in rec["rows"]:
            key = "%s | %s | %s" % (r["group"], r["label"], r["year"])
            for run, v in runs(r):
                if run not in keys:
                    continue
                n = per_run[run][key]
                if (n[4], n[5]) != (v["store"], v["raw"]):
                    bad.append("%s %s: here %s / %s, record %s / %s" % (run, key, n[4], n[5], v["store"], v["raw"]))
    return bad


def ascii_text(s):
    return s.replace("\u2212", "-").replace("\u2013", "-").replace("\u2019", "'")


def main():
    args = sys.argv[1:]
    if len(args) not in (2, 4) or (len(args) == 4 and args[2] != "--jobs"):
        sys.exit(__doc__)
    work, epoch = os.path.abspath(args[0]), os.path.abspath(args[1])
    jobs = int(args[3]) if len(args) == 4 else 1
    assert not (work + os.sep).startswith(ROOT + os.sep), "<work_dir> must be outside " + ROOT
    for f in ("data_centers.csv", "data_center_timelines.csv"):
        assert os.path.exists(os.path.join(epoch, f)), "<epoch_dir> has no " + f
    site_lines_in_order()
    rargs = SC.recon_args()
    outputs = [SC.GAP_OUT, rargs[-2], rargs[-1]] + SITE_OUTPUTS
    src0 = open(os.path.join(ROOT, MODEL), encoding="utf-8").read()
    _, own_seed = model_source(0, None)
    assert model_source(own_seed, None)[0] == src0
    rho = LC.RHO_RE.findall(src0)
    ry0, rcp0 = float(rho[0][0]), float(rho[0][1])
    go0 = rcp0 * rcp0
    settings = [("own", "own", own_seed, None, "the model's own seed (%d) and links" % own_seed)]
    settings += [("seed_%d" % x, "seed", x, None, "seed %d" % x) for x in SC.DEFAULT_SEEDS]
    settings += [("cp_%g" % v, "chip-power", own_seed, (ry0, v, 0.0), "chip-power link %g" % v)
                 for v in LC.CP_VALUES if v != rcp0]
    settings += [("year_%g" % v, "year", own_seed, (v, rcp0, 0.0), "year-to-year link %g" % v)
                 for v in LC.YEAR_VALUES if v != ry0]
    settings += [("go_%g" % c, "grid-onsite", own_seed, (ry0, rcp0, LC.k_for(c, rcp0)), "grid-on-site link %g" % c)
                 for c in LC.GO_VALUES if abs(c - go0) > 1e-12]
    settings += [("held_%g" % v, "held", own_seed, (ry0, v, LC.k_for(go0, v)),
                  "chip-power link %g, grid-on-site link held at %g" % (v, go0)) for v in LC.HELD_CP if v != rcp0]

    os.makedirs(work, exist_ok=True)
    stamp = time.strftime("%Y%m%d_%H%M%S")
    base = os.path.join(work, "base_" + stamp)
    copy_tree(ROOT, base)
    slots = queue.Queue()
    for i in range(max(1, jobs)):
        slot = os.path.join(work, "copy%d_%s" % (i + 1, stamp))
        copy_tree(base, slot, top_only_data=False)
        slots.put(slot)
    t0 = time.time()
    first = run_one(settings[0], slots, base, work, rargs, epoch, outputs)
    assert first[1] is None, "the run with the model's own seed failed: " + first[1]
    own_dir = os.path.join(work, "runs", "own")
    same = {name: filecmp.cmp(os.path.join(own_dir, rel.replace("/", "__")), os.path.join(base, rel), shallow=False)
            for name, rel in REPRODUCE.items()}
    if not all(same.values()) or first[3]:
        print("the run with the model's own seed does not give the stored outputs:", same, "other changes:", first[3])
        return 1
    with ThreadPoolExecutor(max_workers=max(1, jobs)) as ex:
        runs = [first] + list(ex.map(lambda s: run_one(s, slots, base, work, rargs, epoch, outputs), settings[1:]))
    secs = {k: hround(dt, 1) for k, _, dt, _ in runs}
    failed = {k: why for k, why, _, _ in runs if why}
    changed = {k: ch for k, _, _, ch in runs if ch}
    done = [s for s in settings if s[0] not in failed]

    per_run, nums, cells, extra = {}, {}, {}, {}
    for s in done:
        out = os.path.join(work, "runs", s[0])
        g = json.load(open(os.path.join(out, SC.GAP_OUT.replace("/", "__")), encoding="utf-8"))
        rc = json.load(open(os.path.join(out, SC.RECON_OUT.replace("/", "__")), encoding="utf-8"))
        per_run[s[0]] = SC.numbers(g, rc)
        nums[s[0]], cells[s[0]], extra[s[0]] = read_run(out)
    bad_records = records_match(per_run, own_seed, done)

    def val(n):
        return n["raw"] if n["raw"] is not None else n["store"]

    fam_of = {s[0]: s[1] for s in settings}
    rows = []
    for key, n0 in nums["own"].items():
        scale = 100.0 if n0["unit"] == "share" else 1.0
        at = {s[0]: dict(nums[s[0]][key], move=hround((val(nums[s[0]][key]) - val(n0)) * scale, 6)) for s in done}
        for v in at.values():
            for x in ("row", "part", "year", "unit"):
                v.pop(x)
        largest = {}
        for fam, _ in FAMILIES:
            ms = [abs(at[k]["move"]) for k in at if fam_of[k] == fam]
            largest[fam] = hround(max(ms), 6) if ms else None
        shows = {}
        for k in at:
            shows[at[k]["shown"]] = shows.get(at[k]["shown"], 0) + 1
        row = {"row": n0["row"], "part": n0["part"], "year": n0["year"], "unit": n0["unit"],
               "read": "raw" if n0["raw"] is not None else "stored", "move_unit": "points" if scale == 100.0 else "GW",
               "ours": at["own"]["shown"], "shown_counts": shows, "holds": len(shows) == 1, "largest_move": largest,
               "at": at}
        if n0["unit"] == "share":
            vals = [val(nums[k][key]) for k in at]
            row["direction_holds"] = len({v > 0.5 for v in vals}) == 1
            row["whole_percent_holds"] = len({int(CCT.half_up(100 * v, 0)) for v in vals}) == 1
            row["lowest"], row["highest"] = min(vals), max(vals)
        rows.append(row)
    cell_rows = []
    for (row, y), c0 in cells["own"].items():
        cnt = {}
        for k in cells:
            cnt[cells[k][(row, y)]] = cnt.get(cells[k][(row, y)], 0) + 1
        cell_rows.append({"row": row, "year": y, "ours": c0, "shown_counts": cnt, "holds": len(cnt) == 1,
                          "runs_that_show_another": sorted(k for k in cells if cells[k][(row, y)] != c0)})

    def biggest(sel, fams):
        best = None
        for r in rows:
            if not sel(r):
                continue
            for f in fams:
                m = r["largest_move"][f]
                if m is not None and (best is None or m > best["move"]):
                    best = {"move": m, "unit": r["move_unit"], "family": f, "number": "%s, %s" % (r["part"], r["year"])}
        return best

    seed_f, link_f = ["seed"], [f for f, _ in LC.FAMILIES]
    is_power = lambda r: r["row"] == ROW_POWER  # noqa: E731
    is_odds = lambda r: r["row"] == ROW_ODDS  # noqa: E731
    is_be = lambda r: r["row"] == ROW_BE and r["part"] == "simple"  # noqa: E731
    summary = {
        "runs": len(settings), "runs_done": len(done), "failed": failed, "other_files_changed": changed,
        "own_run_reproduces": same, "records_match": not bad_records, "record_mismatches": bad_records[:20],
        "cells_hold": sum(c["holds"] for c in cell_rows), "cells": len(cell_rows),
        "cells_that_change": {"%s | %s" % (c["row"], c["year"]): c["shown_counts"] for c in cell_rows if not c["holds"]},
        "numbers_hold": sum(r["holds"] for r in rows), "numbers": len(rows),
        "largest_move": {
            "on-time power, seed": biggest(is_power, seed_f), "on-time power, links": biggest(is_power, link_f),
            "on-time odds, seed": biggest(is_odds, seed_f), "on-time odds, links": biggest(is_odds, link_f),
            "simple break-even, seed": biggest(is_be, seed_f), "simple break-even, links": biggest(is_be, link_f)},
        "odds_whole_percent_changes": ["%s, %s" % (r["part"], r["year"]) for r in rows
                                       if r["unit"] == "share" and not r["whole_percent_holds"]],
        "odds_direction_holds": all(r["direction_holds"] for r in rows if r["unit"] == "share"),
        "odds_range": {"%s, %s" % (r["part"], r["year"]): [CCT.pct(r["lowest"]), CCT.pct(r["highest"])]
                       for r in rows if r["unit"] == "share"},
        "total_less_lines_gw_range": {y: [min(e["total_less_lines_gw"][y] for e in extra.values()),
                                          max(e["total_less_lines_gw"][y] for e in extra.values())] for y in YEARS},
        "runs_with_total_less_lines_not_zero": {y: sorted(k for k, e in extra.items() if e["total_less_lines_gw"][y] != 0)
                                                for y in YEARS},
        "simple_break_even_range": {r["year"]: [CCT.gw(min(val(nums[k]["%s | simple | %s" % (ROW_BE, r["year"])])
                                                           for k in nums)),
                                                CCT.gw(max(val(nums[k]["%s | simple | %s" % (ROW_BE, r["year"])])
                                                           for k in nums))]
                                    for r in rows if is_be(r)},
    }
    rec = {
        "_about": "On-time check (WP117, rebuild/ontime_check.py): the call table's on-time rows and simple "
                  "break-even, from the gap model, the reconciliation and the site scripts run again in a copy of "
                  "this folder for the model's own seed and links, each seed of the seed check and each link setting "
                  "of the link check. Read as stored and shown with the call table's rules (docgen/"
                  "check_call_table.py); the simple break-even also raw. A move is a value less the value of the "
                  "first run, in points for a share and GW for a GW number.",
        "model": MODEL, "own_seed": own_seed, "links_as_stored": {"rho_years": ry0, "rho_cp": rcp0},
        "settings": [{"key": s[0], "family": s[1], "seed": s[2], "links": s[3], "what": s[4]} for s in settings],
        "epoch_dir": os.path.basename(epoch), "seconds_per_run": secs, "seconds_total": hround(time.time() - t0, 1),
        "summary": summary, "cells": cell_rows, "rows": rows,
        "per_run": {k: extra[k] for k in extra},
    }
    out_dir = os.path.join(ROOT, "rebuild", "out")
    with open(os.path.join(out_dir, "ontime_check.json"), "w", encoding="utf-8") as f:
        json.dump(rec, f, indent=1)
        f.write("\n")

    M = ["# On-time check (WP117)", "",
         "The gap model, the reconciliation and the site scripts (ledger, back-test, on-time rates), run again in a "
         "copy of this folder for the model's own seed and links, the %d seeds of the seed check and the %d link "
         "settings of the link check. Written by rebuild/ontime_check.py; every value is in "
         "rebuild/out/ontime_check.json." % (sum(s[1] == "seed" for s in settings),
                                              sum(s[1] not in ("own", "seed") for s in settings)), "",
         "- The run with our seed and links gives the stored outputs: %s."
         % "; ".join("%s %s" % (k, "yes" if v else "NO") for k, v in same.items()),
         "- The runs give the numbers of the seed and link checks' records: %s."
         % ("yes" if not bad_records else "NO (%d differences)" % len(bad_records)),
         "- Runs that failed: %d%s. Runs that changed a file other than their outputs: %d."
         % (len(failed), (" (" + "; ".join("%s: %s" % kv for kv in failed.items()) + ")") if failed else "", len(changed)),
         "- Cells of the call table that show the same text in every run: %d of %d."
         % (summary["cells_hold"], summary["cells"])]
    for name, b in summary["largest_move"].items():
        if b:
            M.append("- Largest move, %s: %.2f %s (%s; %s)." % (name, hround(b["move"], 2), b["unit"], b["number"],
                                                                b["family"]))
    M.append("- On-time odds whose whole percent changes: %d%s. Odds on the same side of one half in every run: %s."
             % (len(summary["odds_whole_percent_changes"]),
                (" (" + "; ".join(summary["odds_whole_percent_changes"]) + ")") if summary["odds_whole_percent_changes"]
                else "", "yes" if summary["odds_direction_holds"] else "NO"))
    tl = summary["total_less_lines_gw_range"]
    M.append("- The model's median total less the sum of the medians of its grid and on-site lines: %s to %s GW in "
             "2027 (not zero in %d runs) and %s to %s GW in 2028 (not zero in %d runs). Grade 4 of the ledger takes it."
             % (tl["2027"][0], tl["2027"][1], len(summary["runs_with_total_less_lines_not_zero"]["2027"]),
                tl["2028"][0], tl["2028"][1], len(summary["runs_with_total_less_lines_not_zero"]["2028"])))
    M += ["", "## Cells of the call table", "",
          "| Row | Year | Ours | Shown in the runs (count) |", "|---|---|---|---|"]
    for c in cell_rows:
        M.append("| %s | %s | %s | %s |" % (c["row"], c["year"], c["ours"], "; ".join(
            "%s x%d" % kv for kv in sorted(c["shown_counts"].items(), key=lambda kv: -kv[1]))))
    M += ["", "## Every number", "",
          "A move is in points for a share and in GW for a GW number; \"read\" says whether it is of the raw value "
          "or of the stored value.", "",
          "| Row | Number | Year | Ours | Shown in the runs (count) | Read | %s |"
          % " | ".join("Largest move: " + f for f, _ in FAMILIES),
          "|---|---|---|---|---|---|" + "---|" * len(FAMILIES)]
    short = {ROW_POWER: "on-time power", ROW_ODDS: "on-time odds", ROW_BE: "break-even"}
    for r in rows:
        M.append("| %s | %s | %s | %s | %s | %s | %s |" % (
            short[r["row"]], r["part"], r["year"], r["ours"],
            "; ".join("%s x%d" % kv for kv in sorted(r["shown_counts"].items(), key=lambda kv: -kv[1])), r["read"],
            " | ".join("%.2f" % hround(r["largest_move"][f], 2) if r["largest_move"][f] is not None else "-"
                       for f, _ in FAMILIES)))
    M += ["", "## Runs", "",
          "The last column is the model's median total less the sum of the medians of its grid and on-site lines; "
          "grade 4 of the ledger takes it.", "",
          "| Run | What | Seconds | Power cut k (mid, 2027 and 2028) | Total less its two lines, GW (2027, 2028) |",
          "|---|---|---|---|---|"]
    for s in settings:
        e = extra.get(s[0])
        M.append("| %s | %s | %s | %s | %s |" % (s[0], s[4], secs.get(s[0]),
                                                 ("%s, %s" % (e["k_mid"][1], e["k_mid"][2])) if e else "failed",
                                                 ("%s, %s" % (e["total_less_lines_gw"]["2027"],
                                                              e["total_less_lines_gw"]["2028"])) if e else "failed"))
    with open(os.path.join(out_dir, "ontime_check.md"), "w", encoding="utf-8") as f:
        f.write(ascii_text("\n".join(M)) + "\n")
    print("own run reproduces:", same, "| records match:", not bad_records, "| failed:", len(failed),
          "| other changes:", len(changed))
    print("cells hold %d of %d; numbers hold %d of %d; %.0f s" % (summary["cells_hold"], summary["cells"],
                                                                 summary["numbers_hold"], summary["numbers"],
                                                                 time.time() - t0))
    for k, v in summary["cells_that_change"].items():
        print("  changes:", ascii_text(k), ascii_text(json.dumps(v, ensure_ascii=False)))
    return 0 if (all(same.values()) and not bad_records and not failed and not changed) else 1


if __name__ == "__main__":
    sys.exit(main())
