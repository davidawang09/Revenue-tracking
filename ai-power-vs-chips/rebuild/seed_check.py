"""Seed check (WP115): how much of each headline number is noise from the random draws.

The gap model (model/gap_model_v4.py) draws its 200,000 runs from one fixed seed, so a run gives the same
numbers each time. This check runs the gap model and the reconciliation (recon/build_recon.py, with the
arguments of its README line) again with other seeds. For each number of the call table that comes from
them, it reports the value on each seed as the doc shows it, the spread of the raw value, and whether the
shown value is the same on every seed. The display rules are those of docgen/check_call_table.py: whole
percents half-up, with one decimal for a share on a rounding edge (64.5%), and GW at one decimal half-up.
It also reads the P10 and P90 of the four GW rows, the other two blends of the reconciliation (outside view,
equal weights) and the four worlds.

The check does not change the model. It writes a copy of the model into <work_dir> with four lines changed
(the folder of lib/, the seed, the folder the model reads its inputs from and the file it writes), and it
asserts that each of those lines occurs once. The first run uses the model's own seed. It must give
model/results/gap_results_v4.json exactly, and recon/out/recon.json apart from the path of the gap results
that the reconciliation records as its basis; if it does not, the check stops (exit 1).

A raw value is the script's own unrounded result: the gap model's six-decimal copies (raw6) of the base
run shares and the base medians of power switched on and US chips, and the blends weighted from them as
the two scripts weight them (kept at 9 decimals). The other numbers (usable power, the gap, the P10 and
P90, the break-even and the four worlds) are read as stored. A move is the largest distance of another
seed's value from ours, in points for a share and in GW for a GW number.

Usage (from ai-power-vs-chips/):
    python3 -I rebuild/seed_check.py <work_dir> [--jobs N] [seed ...]
Default seeds: 20270101 to 20270110. A seed takes about 90 s; --jobs runs that many seeds at once (default 1).
Writes rebuild/out/seed_check.json and rebuild/out/seed_check.md; the runs and their logs stay in <work_dir>.
"""
import importlib.util
import json
import os
import re
import statistics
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


CCT = _load("check_call_table", "docgen/check_call_table.py")      # the doc's display rules: pct() and gw()
MODEL = "model/gap_model_v4.py"
GAP_OUT = "model/results/gap_results_v4.json"
RECON_OUT = "recon/out/recon.json"
RECON_LINE = "python3 -I recon/build_recon.py "
YEARS = ["2026", "2027", "2028", "2029", "2030"]
DEFAULT_SEEDS = list(range(20270101, 20270111))
SEED_RE = re.compile(r"^rng = np\.random\.default_rng\((\d+)\)$", re.M)
PATCH = [
    ('_sys.path.insert(0, _os.path.join(_os.path.dirname(_os.path.abspath(__file__)), "..", "lib"))',
     "_sys.path.insert(0, %r)" % os.path.join(ROOT, "lib")),
    ("HERE = os.path.dirname(os.path.abspath(__file__))", "HERE = %r" % os.path.join(ROOT, "model")),
    ('with open(os.path.join(HERE, "results", "gap_results_v4.json"), "w") as f:',
     'with open(__import__("sys").argv[2], "w") as f:'),
]
GW_ROWS = [("chip_us", "Chips that can fill US sites"),
           ("total_on", "Power switched on (grid plus on-site load)"),
           ("power_ai", "Usable power for AI chips"),
           ("gap", "Gap: chips minus usable power")]
RAW6_P50 = {"chip_us": "chip_us_p50", "total_on": "total_on_p50"}


def patched_model(work):
    """The model with its seed, lib folder, input folder and output file set from outside; returns (path, seed)."""
    src = open(os.path.join(ROOT, MODEL), encoding="utf-8").read()
    found = SEED_RE.findall(src)
    assert len(found) == 1 and src.count("default_rng(") == 1, "the model must make its one generator on one line"
    assert "random.seed(" not in src and "RandomState(" not in src, "the model draws from a second generator"
    src = SEED_RE.sub('rng = np.random.default_rng(int(__import__("sys").argv[1]))', src)
    for old, new in PATCH:
        assert src.count(old) == 1, "this line is not in the model exactly once: " + old
        src = src.replace(old, new)
    assert "__file__" not in src, "the model finds another path from its own place"
    writes = re.findall(r"""open\([^\n]*,\s*["'][wa]b?["']""", src)
    assert len(writes) == 1, "the model writes %d files, not one" % len(writes)
    path = os.path.join(work, "gap_seed.py")
    with open(path, "w", encoding="utf-8") as f:
        f.write(src)
    return path, int(found[0])


def recon_args():
    """The reconciliation's arguments, from its README line."""
    lines = [ln.strip() for ln in open(os.path.join(ROOT, "README.md"), encoding="utf-8")
             if ln.startswith(RECON_LINE)]
    assert len(lines) == 1, "README.md must have one run line for recon/build_recon.py"
    args = lines[0][len(RECON_LINE):].split()
    assert args.count(GAP_OUT) == 1 and args[-2] == RECON_OUT and args[-1].endswith(".md"), args
    return args


def run_seed(seed, model_copy, work, rargs):
    t0 = time.time()
    gap = os.path.join(work, "gap_%d.json" % seed)
    rec = os.path.join(work, "recon_%d.json" % seed)
    with open(os.path.join(work, "gap_%d.log" % seed), "w") as log:
        p = subprocess.run([sys.executable, "-I", model_copy, str(seed), gap], cwd=work,
                           stdout=log, stderr=subprocess.STDOUT, timeout=1800)
    if p.returncode:
        return seed, "the gap model exited %d" % p.returncode, time.time() - t0
    args = [gap if a == GAP_OUT else a for a in rargs[:-2]] + [rec, os.path.join(work, "scorecard_%d.md" % seed)]
    with open(os.path.join(work, "recon_%d.log" % seed), "w") as log:
        p = subprocess.run([sys.executable, "-I", "recon/build_recon.py"] + args, cwd=ROOT,
                           stdout=log, stderr=subprocess.STDOUT, timeout=900)
    if p.returncode:
        return seed, "the reconciliation exited %d" % p.returncode, time.time() - t0
    return seed, None, time.time() - t0


def blend_raw(cells, w, t):
    """A blend of the six-decimal run shares, kept at 9 decimals (the float sum carries binary noise below that)."""
    return hround(sum(wp * wc * cells[p][c][t]["raw6"]["p_chips_bind"]
                      for p, wp in w["power"].items() for c, wc in w["chips"].items()), 9)


def numbers(g, rc):
    """Every number read, as {key: (group, label, year, unit, store, raw)}; raw is None where only the store is read."""
    out = {}
    base = {str(b["year"]): b for b in g["base"]}
    cells = g["recon_grid"]["cells"]
    gw_w = g["weights"]
    assert set(gw_w) == {"base", "power_at_gov_pace"}, gw_w

    def put(group, label, y, unit, store, raw=None):
        out["%s | %s | %s" % (group, label, y)] = (group, label, y, unit, store, raw)

    for t, y in enumerate(YEARS):
        own = cells["ours"]["ours"][t]["raw6"]
        for k, label in GW_ROWS:
            put("call table", label, y, "GW", base[y][k][1], own[RAW6_P50[k]] if k in RAW6_P50 else None)
        put("call table", "Chips are the limit: base model", y, "share", base[y]["p_chips_bind"], own["p_chips_bind"])
        gov = cells["gov_pace"]["ours"][t]["raw6"]["p_chips_bind"]      # the grid's gov_pace world is the case
        w_raw = hround(gw_w["base"] * own["p_chips_bind"] + gw_w["power_at_gov_pace"] * gov, 9)
        put("call table", "Chips are the limit: the model\u2019s own weights (70% base, 30% government pace)", y,
            "share", g["weighted"][y], w_raw)
        put("call table", "Chips are the limit: outside views weighted in", y, "share",
            rc["blends"]["reconciled"]["p_chips_bind"][y], blend_raw(cells, rc["blends"]["reconciled"]["weights"], t))
    for y in ("2027", "2028"):
        put("call table", "Break-even power switched on: chips the limit in half of runs", y, "GW",
            rc["breakeven_power"]["our_chips"][y]["total_on_gw"])
    for t, y in enumerate(YEARS):
        for k, label in GW_ROWS:
            put("ranges", label + ", P10", y, "GW", base[y][k][0])
            put("ranges", label + ", P90", y, "GW", base[y][k][2])
        for view, label in (("outside_view", "Chips are the limit: outside view"),
                            ("equal_weights", "Chips are the limit: equal weights")):
            put("other blends", label, y, "share", rc["blends"][view]["p_chips_bind"][y],
                blend_raw(cells, rc["blends"][view]["weights"], t))
        for wd in rc["four_worlds"]["sets"]["reconciled"]:
            put("four worlds", "Chips are the limit: " + wd["name"], y, "share", wd["p_chips_bind"][y])
    return out


def shown(unit, x):
    return CCT.pct(x) if unit == "share" else CCT.gw(x)


def ascii_text(s):
    return s.replace("\u2212", "-").replace("\u2013", "-").replace("\u2019", "'")


def main():
    args = sys.argv[1:]
    if not args:
        sys.exit(__doc__)
    work, jobs, seeds = os.path.abspath(args[0]), 1, []
    i = 1
    while i < len(args):
        if args[i] == "--jobs":
            jobs = int(args[i + 1])
            i += 2
        else:
            seeds.append(int(args[i]))
            i += 1
    seeds = seeds or DEFAULT_SEEDS
    os.makedirs(work, exist_ok=True)
    model_copy, own_seed = patched_model(work)
    m = re.search(r"^N = ([0-9_]+)$", open(os.path.join(ROOT, MODEL), encoding="utf-8").read(), re.M)
    draws = int(m.group(1).replace("_", "")) if m else None
    assert own_seed not in seeds, "the model's own seed runs first on its own"
    rargs = recon_args()
    t0 = time.time()
    with ThreadPoolExecutor(max_workers=max(1, jobs)) as ex:
        runs = list(ex.map(lambda s: run_seed(s, model_copy, work, rargs), [own_seed] + seeds))
    secs = {str(s): hround(dt, 1) for s, _, dt in runs}
    failed = [(s, why) for s, why, _ in runs if why]
    assert not failed, "runs failed: %s (see the logs in %s)" % (failed, work)

    stored_g = json.load(open(os.path.join(ROOT, GAP_OUT)))
    stored_r = json.load(open(os.path.join(ROOT, RECON_OUT)))
    own_g = json.load(open(os.path.join(work, "gap_%d.json" % own_seed)))
    own_r = json.load(open(os.path.join(work, "recon_%d.json" % own_seed)))
    own_r["basis"]["gap_results"] = stored_r["basis"]["gap_results"]
    same_gap, same_recon = own_g == stored_g, own_r == stored_r

    per_seed = {}
    not_from_raw = []         # a store that does not round from its raw value (3 decimals for a share, 1 for GW)
    for s in [own_seed] + seeds:
        g = json.load(open(os.path.join(work, "gap_%d.json" % s)))
        rc = json.load(open(os.path.join(work, "recon_%d.json" % s)))
        per_seed[s] = numbers(g, rc)
        for key, (_, _, _, unit, store, raw) in per_seed[s].items():
            if raw is not None and hround(raw, 3 if unit == "share" else 1) != store:
                not_from_raw.append("%d %s: store %s, raw %s" % (s, key, store, raw))

    def val(n):
        return n[5] if n[5] is not None else n[4]

    rows = []
    for key, (group, label, y, unit, store, raw) in per_seed[own_seed].items():
        scale = 100.0 if unit == "share" else 1.0
        ours_v = val(per_seed[own_seed][key])
        others = [per_seed[s][key] for s in seeds]
        shows = [shown(unit, o[4]) for o in others]
        counts = {}
        for x in shows:
            counts[x] = counts.get(x, 0) + 1
        ours_shown = shown(unit, store)
        allv = [ours_v] + [val(o) for o in others]
        mean_all = statistics.mean(allv)
        rows.append({
            "group": group, "label": label, "year": y, "unit": unit, "read": "raw" if raw is not None else "stored",
            "ours": {"store": store, "raw": raw, "shown": ours_shown},
            "seeds": {str(s): {"store": o[4], "raw": o[5], "shown": sh} for s, o, sh in zip(seeds, others, shows)},
            "shown_counts": counts,
            "holds": all(x == ours_shown for x in shows),
            "holds_whole_percent": (len({hround(100 * v, 0) for v in allv}) == 1) if unit == "share" else None,
            "min_others": hround(min(val(o) for o in others), 6), "max_others": hround(max(val(o) for o in others), 6),
            "sd_others": hround(statistics.stdev([val(o) for o in others]), 6) if len(others) > 1 else 0.0,
            "mean_all_seeds": hround(mean_all, 6),
            "mean_all_seeds_shown": shown(unit, mean_all),
            "max_move": hround(max(abs(val(o) - ours_v) for o in others) * scale, 6),
            "move_unit": "points" if unit == "share" else "GW",
        })

    def biggest(sel):
        r = max((x for x in rows if sel(x)), key=lambda x: x["max_move"])
        return {"max_move": r["max_move"], "unit": r["move_unit"], "label": r["label"], "year": r["year"]}

    call = [r for r in rows if r["group"] == "call table"]
    summary = {
        "numbers": len(rows), "hold": sum(r["holds"] for r in rows),
        "call_table_numbers": len(call), "call_table_hold": sum(r["holds"] for r in call),
        "largest_move_call_table_shares": biggest(lambda x: x["group"] == "call table" and x["unit"] == "share"),
        "largest_move_reconciled": biggest(lambda x: x["label"] == "Chips are the limit: outside views weighted in"),
        "largest_move_call_table_gw": biggest(lambda x: x["group"] == "call table" and x["unit"] == "GW"),
        "largest_move_all_shares": biggest(lambda x: x["unit"] == "share"),
        "largest_move_all_gw": biggest(lambda x: x["unit"] == "GW"),
        "do_not_hold": ["%s | %s | %s" % (r["group"], r["label"], r["year"]) for r in rows if not r["holds"]],
        "call_table_shares_whole_percent_change": ["%s | %s" % (r["label"], r["year"]) for r in call
                                                   if r["unit"] == "share" and not r["holds_whole_percent"]],
        "call_table_mean_of_all_seeds_shows_other": [
            {"number": "%s | %s" % (r["label"], r["year"]), "ours": r["ours"]["shown"],
             "mean_shows": r["mean_all_seeds_shown"]} for r in call if r["mean_all_seeds_shown"] != r["ours"]["shown"]],
    }
    rec = {
        "_about": "Seed check (WP115, rebuild/seed_check.py): the gap model and the reconciliation run again with "
                  "other seeds; each headline number on each seed as the doc shows it (docgen/check_call_table.py "
                  "rules), its spread and whether the shown value holds on every seed. A move is the largest "
                  "distance of another seed's value from ours (raw where the script keeps one, else stored), in "
                  "points for a share and GW for a GW number.",
        "model": MODEL, "draws_per_seed": draws,
        "own_seed": own_seed, "seeds": seeds,
        "reproduces_stored": {"gap_results": same_gap, "recon": same_recon},
        "stores_not_from_raw": not_from_raw,
        "seconds_per_seed": secs, "seconds_total": hround(time.time() - t0, 1),
        "summary": summary, "rows": rows,
    }
    out_dir = os.path.join(ROOT, "rebuild", "out")
    with open(os.path.join(out_dir, "seed_check.json"), "w", encoding="utf-8") as f:
        json.dump(rec, f, indent=1)
        f.write("\n")

    M = ["# Seed check (WP115)", "",
         "The gap model and the reconciliation, run again with %d other seeds (%d to %d) beside the model's own "
         "seed (%d). Written by rebuild/seed_check.py; every value is in rebuild/out/seed_check.json."
         % (len(seeds), min(seeds), max(seeds), own_seed), "",
         "- Our seed gives the stored outputs: gap results %s, reconciliation %s (apart from the path it records)."
         % ("yes" if same_gap else "NO", "yes" if same_recon else "NO"),
         "- Shown values that hold on every seed: %d of %d numbers; %d of %d in the call table."
         % (summary["hold"], summary["numbers"], summary["call_table_hold"], summary["call_table_numbers"])]
    for k, what in (("largest_move_call_table_shares", "call-table share"),
                    ("largest_move_reconciled", "reconciled share"),
                    ("largest_move_call_table_gw", "call-table GW number"),
                    ("largest_move_all_shares", "share of any group"),
                    ("largest_move_all_gw", "GW number of any group")):
        b = summary[k]
        M.append("- Largest move of a %s: %.2f %s (%s, %s)."
                 % (what, hround(b["max_move"], 2), b["unit"], ascii_text(b["label"]), b["year"]))
    wp = summary["call_table_shares_whole_percent_change"]
    M.append("- Call-table shares whose whole percent changes with the seed: %d%s."
             % (len(wp), (" (" + "; ".join(ascii_text(x) for x in wp) + ")") if wp else ""))
    mo = summary["call_table_mean_of_all_seeds_shows_other"]
    M.append("- Call-table numbers where the mean of all seeds shows another value than ours: %d%s."
             % (len(mo), (" (" + "; ".join(ascii_text("%s: %s, mean %s" % (x["number"], x["ours"], x["mean_shows"]))
                                           for x in mo) + ")") if mo else ""))
    M.append("- Stores that do not round from their raw value: %d." % len(not_from_raw))
    M += ["", "A share moves in points; a GW number in GW. \"Read\" says whether the spread is of the raw value "
          "(the script's own unrounded result) or of the stored value. The mean of all seeds (for a number read "
          "as stored, the mean of the stores) is the best guess of the value with no noise from the draws.", ""]

    def table(sel, title):
        rs = [r for r in rows if sel(r)]
        M.extend(["## " + title, ""])
        if not rs:
            M.extend(["None.", ""])
            return
        M.append("| Group | Number | Year | Ours | Other seeds show | Read | Ours, value | Others, range | Mean of all "
                 "seeds shows | Largest move |")
        M.append("|---|---|---|---|---|---|---|---|---|---|")
        for r in rs:
            f = (lambda v: "%.3f" % (100 * v)) if r["unit"] == "share" else (lambda v: "%.3f" % v)
            ov = r["ours"]["raw"] if r["ours"]["raw"] is not None else r["ours"]["store"]
            cnt = "; ".join("%s x%d" % (k, n) for k, n in sorted(r["shown_counts"].items(), key=lambda kv: -kv[1]))
            M.append("| %s | %s | %s | %s | %s | %s | %s | %s to %s | %s | %.2f %s |" % (
                r["group"], r["label"], r["year"], r["ours"]["shown"], cnt, r["read"], f(ov), f(r["min_others"]),
                f(r["max_others"]), r["mean_all_seeds_shown"], hround(r["max_move"], 2), r["move_unit"]))
        M.append("")

    table(lambda r: not r["holds"], "Shown values that change with the seed")
    for grp in ("call table", "ranges", "other blends", "four worlds"):
        table(lambda r, grp=grp: r["group"] == grp, "All numbers: " + grp)
    with open(os.path.join(out_dir, "seed_check.md"), "w", encoding="utf-8") as f:
        f.write(ascii_text("\n".join(M)) + "\n")
    print("own seed reproduces stored: gap %s, recon %s" % (same_gap, same_recon))
    print("hold %d of %d (call table %d of %d); stores not from raw %d; %.0f s"
          % (summary["hold"], summary["numbers"], summary["call_table_hold"], summary["call_table_numbers"],
             len(not_from_raw), time.time() - t0))
    for k in summary["do_not_hold"]:
        print("  changes:", ascii_text(k))
    return 0 if (same_gap and same_recon and not not_from_raw) else 1


if __name__ == "__main__":
    sys.exit(main())
