"""Book-links check (WP120): credit, rent and the book with the gap model's three main links at the two ends of the
pair-links grid.

The pair-links check (rebuild/pair_links_check.py, WP119) moved the chip-power, year-to-year and grid-on-site links of
the gap model together and read the call: its shares and GW numbers. The book (supply/power_street/book_check.py)
reads the gap model through a longer chain: the reconciliation, the credit view (the orders that buyers defer when
chips wait for power, by world), the rent model (the pools by world), the five name checks and the memory check, then
the guide reading and the guide book. This check runs that whole chain at the two runs of the pair-links grid that put the base model's
2028 share (chips are the limit) at the two ends of its range; they do the same for the model's own weights:

  narrow  cp0.7_year0.5  chip-power link 0.7, year-to-year link 0.5, grid-on-site link 0.09 as stored (k = -0.784):
                         the highest share (99%; 98% with the model's own weights) and the narrowest spread of the
                         gap (chips less usable power, P10 to P90) in 2026-2028
  wide    cp0_go0.6      chip-power link 0, year-to-year link 0.7 as stored, grid-on-site link 0.6 (k = 0.6): the
                         lowest share (86%; 83%) and one of the widest spreads of the gap
The check stops if the pair-links record gives other runs at those ends.

For each run it makes a git worktree of the last commit in <work_dir>, links this folder's data/ into it, writes the
links into the worktree's model/gap_model_v4.py (the two lines that the link check patches, with the values written
in; the model keeps its own seed, so the gap model's draws are the pair-links run's), and runs the rebuild check
(rebuild/rebuild_check.py) there: every line of the README run block, re-run until a pass changes nothing, so the loops
through the labor, memory and money scripts settle at the new links. Then it compares the worktree's outputs with the
same commit's outputs:
  - the files that changed, and the lines that ran again in later passes;
  - the call: the 107 numbers of the seed check, which equal the pair-links run's if the loops do not move the model;
  - the call table's on-time rows and break-evens, read as the on-time check reads them (rebuild/ontime_check.py);
  - the spread of the gap (P10 to P90) by year;
  - credit: the expected cost of idle chips and idle power by year, and the orders deferred by world;
  - rent: the pool's P50 by year, in the base and the reconciled views;
  - the book: each name's return with no rent after the path (k0) and with the rent kept (kept), on our path, by
    world and weighted; its group at the 10% hurdle; the group counts at 8-12%;
  - the guide sums that turn 2027 and 2028, reading B's 2027 rows at or above one half, and the guide book's
    crossings and failed checks;
  - a failed line, run once more alone for its last error line.
A move is the difference of two stored values. The check does not test other seeds or other links.

Usage (from ai-power-vs-chips/):
    python3 -I rebuild/book_links_check.py <work_dir> [--jobs N] [--prepare | --compare] [data/x=data/y ...]
<work_dir>      a scratch folder outside this folder; the worktrees, the rebuild work folders and their logs go there.
--jobs N        run N of the two rebuilds at a time (default 1).
--prepare       make the worktrees and patch their models, then stop (to read the patched lines before a long run).
--compare       run nothing; compare the worktrees already in <work_dir> (after a run, or to redo the record).
data/x=data/y   a download folder, as for the rebuild check: pass the dated folders that rebuild/inputs/
                rebuild_inputs.json names, so that the worktree rebuild starts from the committed outputs.
A run takes 45-90 minutes. Writes rebuild/out/book_links_check.json and rebuild/out/book_links_check.md.
"""
import importlib.util
import json
import os
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "lib"))
from hround import hfmt, hround  # noqa: E402  (lib/hround.py: round half-up on a tie, as the doc does)


def _load(name, rel):
    spec = importlib.util.spec_from_file_location(name, os.path.join(ROOT, rel))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


PL = _load("pair_links_check", "rebuild/pair_links_check.py")   # the grid of runs (keys, links and k)
LC = PL.LC                                                       # the lines that the link check patches
SC = PL.SC                                                       # numbers(): the seed check's 107 numbers
OC = _load("ontime_check", "rebuild/ontime_check.py")            # read_run(): the call table's on-time rows
PAIR_REC = "rebuild/out/pair_links_check.json"
INPUTS = "rebuild/inputs/rebuild_inputs.json"
MODEL = "model/gap_model_v4.py"
GAP = "model/results/gap_results_v4.json"
RECON = "recon/out/recon.json"
CREDIT = "supply/credit/out/credit_balance.json"
RENT = "supply/rent/out/rent_balance.json"
BOOK = "supply/power_street/out/book_check.json"
GUIDE = "recon/out/capex_guide_reading.json"
GUIDE_BOOK = "supply/power_street/out/guide_book.json"
RUNS = (("narrow", "cp0.7_year0.5", "the base model's highest 2028 share in the pair-links grid and the narrowest "
                                      "spread of the gap"),
        ("wide", "cp0_go0.6", "the base model's lowest 2028 share in the pair-links grid and one of the widest "
                              "spreads of the gap"))
ENDS = ("call table | Chips are the limit: base model | 2028",
        "call table | Chips are the limit: the model\u2019s own weights (70% base, 30% government pace) | 2028")
K_ARG = 'float(__import__("sys").argv[5])'
YEARS = ["2026", "2027", "2028", "2029", "2030"]
WORLDS = ["caps_arrives", "ample_arrives", "ample_slow", "caps_slow"]
SETS = ("reconciled", "inside_view", "outside_view", "equal_weights")
GROUP_TEXT = {"clears": "clears", "only_if_rent_lasts": "only if the rent lasts", "does_not_clear": "does not clear"}


def git(cwd, *a):
    return subprocess.run(["git", "-C", cwd] + list(a), capture_output=True, text=True, encoding="utf-8",
                          check=True).stdout


def patch(src, ry, rcp, k):
    """The model with the three links written in (the link check's lines, with values in place of argv)."""
    found = LC.RHO_RE.findall(src)
    assert len(found) == 1, "the model must set its two links on one line"
    uses = [ln for ln in src.split("\n") if "RHO_CP" in ln and not LC.RHO_RE.match(ln)]
    assert uses == [LC.POW_LINE, LC.BTM_LINE], "the chip-power link is used in other places than the two power scores"
    assert src.count(LC.B28_LINE) == 1 and src.count("RHO_YEARS") == 5, \
        "the year-to-year link is used in other places than the chip, power and on-site scores and the 2028 lean"
    assert src.count("_E_POW") == 0 and src.count("_K_GO") == 0 and LC.BTM_NEW.count(K_ARG) == 1
    out = LC.RHO_RE.sub("RHO_YEARS, RHO_CP = %r, %r" % (ry, rcp), src)
    out = out.replace(LC.POW_LINE, LC.POW_NEW).replace(LC.BTM_LINE, LC.BTM_NEW.replace(K_ARG, repr(k)))
    assert out.count("_E_POW") == 3 and out.count("_K_GO") == 3 and out.count("argv") == src.count("argv")
    return out, (float(found[0][0]), float(found[0][1]))


def settings():
    """The two runs, with their links and k exactly as the pair-links check made them."""
    src = open(os.path.join(ROOT, MODEL), encoding="utf-8").read()
    _, (ry0, rcp0) = patch(src, 0.7, 0.3, 0.0)
    grid, _ = PL.grid(ry0, rcp0)
    by_key = {g[0]: g for g in grid}
    pair_rec = json.load(open(os.path.join(ROOT, PAIR_REC), encoding="utf-8"))
    rec = {s["key"]: s for s in pair_rec["settings"]}
    rows = {"%s | %s | %s" % (r["group"], r["label"], r["year"]): r for r in pair_rec["rows"]}
    for end in ENDS:
        assert (rows[end]["highest"]["run"], rows[end]["lowest"]["run"]) == (RUNS[0][1], RUNS[1][1]), \
            "the pair-links record puts other runs at the ends of " + end
    out = []
    for name, key, why in RUNS:
        _, ry, rcp, go, k, moved = by_key[key]
        assert abs(rec[key]["k"] - k) < 1e-6 and rec[key]["rho_years"] == ry and rec[key]["rho_cp"] == rcp, key
        out.append({"name": name, "key": key, "why": why, "rho_years": ry, "rho_cp": rcp, "grid_onsite": go,
                    "k": k, "links_moved": moved})
    return out


def worktree(work, s, commit):
    """A worktree of the commit with this folder's data/ linked in and the links written into the model."""
    top = git(ROOT, "rev-parse", "--show-toplevel").strip()
    wt = os.path.join(work, "wt_" + s["name"])
    if not os.path.exists(wt):
        git(ROOT, "worktree", "add", "--detach", wt, commit)
    proj = os.path.join(wt, os.path.relpath(ROOT, top))
    link = os.path.join(proj, "data")
    if not os.path.lexists(link):
        os.symlink(os.path.join(ROOT, "data"), link)
    src = git(proj, "show", "HEAD:./" + MODEL)
    new, _ = patch(src, s["rho_years"], s["rho_cp"], s["k"])
    path = os.path.join(proj, MODEL)
    now = open(path, encoding="utf-8").read()
    if now != new:
        assert now == src, "the worktree's model is neither the commit's nor this run's patch: " + path
        with open(path, "w", encoding="utf-8") as f:
            f.write(new)
    return proj


def rebuild(s, proj, work, maps):
    rbw = os.path.join(work, "rb_" + s["name"])
    t0 = time.time()
    with open(os.path.join(work, "rb_%s.log" % s["name"]), "w") as log:
        p = subprocess.run([sys.executable, "-I", "rebuild/rebuild_check.py", INPUTS, rbw] +
                           ["%s=%s" % kv for kv in maps], cwd=proj, stdout=log, stderr=subprocess.STDOUT)
    return s["name"], p.returncode, time.time() - t0


def leaves(x, path=""):
    if isinstance(x, bool) or x is None:
        return
    if isinstance(x, (int, float)):
        yield path, x
    elif isinstance(x, dict):
        for k, v in x.items():
            yield from leaves(v, "%s/%s" % (path, k))
    elif isinstance(x, list):
        for i, v in enumerate(x):
            yield from leaves(v, "%s[%d]" % (path, i))


def mv(a, b, nd=6):
    return None if a is None or b is None else hround(b - a, nd)


def pair(a, b, nd=6):
    return {"commit": a, "run": b, "move": mv(a, b, nd)}


def dig(d, *keys):
    for k in keys:
        if d is None:
            return None
        d = d[k] if isinstance(d, list) else d.get(k)
    return d


def compare(s, proj, pair_rows):
    def head(p):
        return json.loads(git(proj, "show", "HEAD:./" + p))

    def now(p):
        return json.load(open(os.path.join(proj, p), encoding="utf-8"))

    rb = now("rebuild/out/rebuild_check.json")
    run = rb["run"]
    reran = [{"pass": r["pass"], "n": st["n"], "script": st["script"], "changed": len(r["changed"])}
             for st in rb["steps"] for r in st["runs"] if r["pass"] > 1]
    changed = [c["path"] for c in rb["changed_files"]]
    out = {"rebuild": {"passes": run["passes"], "fixed_point": run["fixed_point"], "lines_run": run["lines_run"],
                       "lines_failed": run["lines_failed"], "minutes": run["minutes"],
                       "dirty_at_start": run["dirty_at_start"], "files_changed": len(changed),
                       "gap_model_runs": sum(1 for st in rb["steps"] if st.get("script") == MODEL
                                             for _ in st["runs"]),
                       "reran_in_later_passes": reran}}
    # a failed line: run it once more alone in the worktree for its last error line (the rebuild record keeps no
    # error text); a line with a placeholder is not run again
    failed = []
    for st in rb["steps"]:
        bad = [r["pass"] for r in st.get("runs", []) if r.get("exit") not in (0, None)]
        if not bad:
            continue
        again = None
        if "<" not in st["line"] and st["line"].startswith("python3 "):
            p = subprocess.run([sys.executable] + st["line"].split()[1:], cwd=proj, capture_output=True, text=True,
                               encoding="utf-8")
            err = [ln.strip() for ln in (p.stderr or "").split("\n") if ln.strip()]
            again = {"exit": p.returncode, "last_error_line": err[-1] if err else None}
        failed.append({"n": st["n"], "script": st.get("script"), "failed_in_passes": bad, "run_again": again})
    out["rebuild"]["failed_lines"] = failed
    # the call: the seed check's numbers against the pair-links run
    g0, g1, r0, r1 = head(GAP), now(GAP), head(RECON), now(RECON)
    n0, n1 = SC.numbers(g0, r0), SC.numbers(g1, r1)
    same, diffs = 0, []
    for key, (grp, label, y, unit, store, raw) in n1.items():
        at = pair_rows[key]["at"][s["key"]]
        ok = at["store"] == store and (raw is None or at["raw"] == raw)
        same += ok
        if not ok:
            diffs.append({"number": key, "pair_links": [at["store"], at.get("raw")], "run": [store, raw]})
    call = {}
    for key, (grp, label, y, unit, store, raw) in n1.items():
        if grp == "call table" and (label.startswith("Chips are the limit") or "switched on" in label
                                    or label.startswith("Gap")):
            call[key] = pair(n0[key][4], store, 6)
    out["call"] = {"numbers": len(n1), "equal_to_pair_links": same, "differ": diffs[:20], "moves": call}
    base0 = {str(b["year"]): b for b in g0["base"]}
    base1 = {str(b["year"]): b for b in g1["base"]}
    # the call table's on-time rows and break-evens, read as the on-time check reads them (rebuild/ontime_check.py):
    # copies of the four files it reads, named as its run folders name them, in <work_dir>
    ot = {}
    for side, read in (("commit", lambda p: git(proj, "show", "HEAD:./" + p)),
                       ("run", lambda p: open(os.path.join(proj, p), encoding="utf-8").read())):
        d = os.path.join(os.path.dirname(os.path.dirname(proj)), "ontime_%s_%s" % (s["name"], side))
        os.makedirs(d, exist_ok=True)
        for p in ("sites/out/arrival_base_rates.json", "sites/out/site_ledger.json", SC.GAP_OUT, SC.RECON_OUT):
            with open(os.path.join(d, p.replace("/", "__")), "w", encoding="utf-8") as f:
                f.write(read(p))
        ot[side] = OC.read_run(d)
    (o0, c0_, _), (o1, c1_, _) = ot["commit"], ot["run"]
    out["ontime"] = {
        "numbers": {k: {"commit": o0[k]["shown"], "run": o1[k]["shown"], "store": [o0[k]["store"], o1[k]["store"]],
                        "move": mv(o0[k]["store"], o1[k]["store"], 6)} for k in o1},
        "cells": {"%s | %s" % rk: [c0_[rk], c1_[rk]] for rk in c1_},
        "odds_direction_holds": all((o0[k]["store"] - 0.5) * (o1[k]["store"] - 0.5) > 0
                                    for k in o1 if o1[k]["unit"] == "share")}
    out["gap_p10_p90_width_gw"] = {y: pair(hround(base0[y]["gap"][2] - base0[y]["gap"][0], 1),
                                           hround(base1[y]["gap"][2] - base1[y]["gap"][0], 1), 1) for y in YEARS}
    # credit
    c0, c1 = head(CREDIT), now(CREDIT)
    out["credit"] = {
        "idle_chips_mean_economic_carry_b": {y: pair(dig(c0, "idle_chips", y, "mean_economic_carry_b"),
                                                     dig(c1, "idle_chips", y, "mean_economic_carry_b"), 2)
                                             for y in YEARS[:3]},
        "idle_power_base_mean_cash_b": {y: pair(dig(c0, "idle_power", y, "cases", "base", "mean_cash_b"),
                                                dig(c1, "idle_power", y, "cases", "base", "mean_cash_b"), 2)
                                        for y in YEARS[2:]},
        "expected_cost_total_mean_b": {y: pair(dig(c0, "chart_expected_cost_b", y, "total_mean_b"),
                                               dig(c1, "chart_expected_cost_b", y, "total_mean_b"), 1) for y in YEARS},
        "mean_orders_deferred_gw": {w: {y: pair(dig(c0, "views", "worlds", w, "idle_chips", y,
                                                    "mean_orders_deferred_gw"),
                                                dig(c1, "views", "worlds", w, "idle_chips", y,
                                                    "mean_orders_deferred_gw"), 2) for y in YEARS[2:]}
                                    for w in WORLDS}}
    rc0, rc1 = dig(c0, "views", "sets", "reconciled"), dig(c1, "views", "sets", "reconciled")
    out["credit"]["reconciled"] = {
        "idle_chips_mean_economic_carry_b": {y: pair(dig(rc0, "idle_chips", y, "mean_economic_carry_b"),
                                                     dig(rc1, "idle_chips", y, "mean_economic_carry_b"), 2)
                                             for y in YEARS[:3]},
        "idle_chips_end_p50_gw": {y: pair(dig(rc0, "idle_chips", y, "idle_stock_end_gw", 1),
                                          dig(rc1, "idle_chips", y, "idle_stock_end_gw", 1), 1) for y in YEARS[:3]},
        "idle_power_mean_cash_b": {y: pair(dig(rc0, "idle_power", y, "base_case", "mean_cash_b"),
                                           dig(rc1, "idle_power", y, "base_case", "mean_cash_b"), 2) for y in YEARS[2:]}}
    out["credit"]["worlds_idle_chips_2028_mean_economic_carry_b"] = {
        w: pair(dig(c0, "views", "worlds", w, "idle_chips", "2028", "mean_economic_carry_b"),
                dig(c1, "views", "worlds", w, "idle_chips", "2028", "mean_economic_carry_b"), 2) for w in WORLDS}
    out["credit"]["base_rates"] = {
        case: {"idle_chips_2027_mean_economic_carry_b": pair(
                   dig(c0, "views", "base_rates", "cases", case, "idle_chips", "2027", "mean_economic_carry_b"),
                   dig(c1, "views", "base_rates", "cases", case, "idle_chips", "2027", "mean_economic_carry_b"), 2),
               "idle_chips_end_2027_p50_gw": pair(
                   dig(c0, "views", "base_rates", "cases", case, "idle_chips", "2027", "idle_stock_end_gw", 1),
                   dig(c1, "views", "base_rates", "cases", case, "idle_chips", "2027", "idle_stock_end_gw", 1), 1),
               "idle_chips_2028_mean_economic_carry_b": pair(
                   dig(c0, "views", "base_rates", "cases", case, "idle_chips", "2028", "mean_economic_carry_b"),
                   dig(c1, "views", "base_rates", "cases", case, "idle_chips", "2028", "mean_economic_carry_b"), 2)}
        for case in ("mid", "low", "high")}
    def costs(a, b):
        """The credit view's idle cost in one year, as the report's credit table reads it: mean, P90, chips, power."""
        o = {}
        for y in YEARS:
            ca, cb = dig(a, "chart_expected_cost_b", y), dig(b, "chart_expected_cost_b", y)
            if ca is None or cb is None:
                continue
            o[y] = {"total_mean_b": pair(ca["total_mean_b"], cb["total_mean_b"], 2),
                    "total_p90_b": pair(ca["total_p90_b"], cb["total_p90_b"], 2),
                    "chips_mean_b": pair(hround(sum(ca["chips_by_group_mean_b"].values()), 6),
                                         hround(sum(cb["chips_by_group_mean_b"].values()), 6), 2),
                    "power_mean_b": pair(hround(sum(ca["power_by_group_mean_b"].values()), 6),
                                         hround(sum(cb["power_by_group_mean_b"].values()), 6), 2),
                    # the mean from the six-decimal group means, so that a whole-number view rounds once
                    "total_mean_from_groups_b": pair(
                        hround(sum(ca["chips_by_group_mean_b"].values()) + sum(ca["power_by_group_mean_b"].values()), 6),
                        hround(sum(cb["chips_by_group_mean_b"].values()) + sum(cb["power_by_group_mean_b"].values()), 6),
                        6)}
        return o
    out["credit"]["sets_expected_cost_b"] = {k: costs(dig(c0, "views", "sets", k), dig(c1, "views", "sets", k))
                                             for k in SETS}
    out["credit"]["worlds_expected_cost_b"] = {w: costs(dig(c0, "views", "worlds", w), dig(c1, "views", "worlds", w))
                                               for w in WORLDS}
    out["idle_odds_reconciled"] = {
        "%s %s above 20 GW" % (e, kind): pair(dig(r0, "blends", "reconciled", e, "p_idle_%s_gt_gw" % kind, "20"),
                                              dig(r1, "blends", "reconciled", e, "p_idle_%s_gt_gw" % kind, "20"), 3)
        for e in ("end_2028", "end_2030") for kind in ("chips", "power")}
    # rent
    t0, t1 = head(RENT), now(RENT)
    out["rent"] = {"pool_p50_b": {y: pair(t0["pool"]["total_b"][y][1], t1["pool"]["total_b"][y][1], 1) for y in YEARS},
                   "pool_reconciled_p50_b": {y: pair(t0["worlds"]["pool_reconciled_b"][y][1],
                                                     t1["worlds"]["pool_reconciled_b"][y][1], 1) for y in YEARS},
                   "by_link_2028_weighted_b": {ln: pair(dig(t0, "worlds", "by_link", ln, "2028", "weighted_b"),
                                                        dig(t1, "worlds", "by_link", ln, "2028", "weighted_b"), 1)
                                               for ln in t1["worlds"]["by_link"]}}
    # the book
    b0, b1 = head(BOOK), now(BOOK)
    names = {}
    for nid, nm in b1["names"].items():
        o = b0["names"][nid]
        names[nid] = {"name": nm["name"], "group": [o["group"], nm["group"]],
                      "k0": pair(o["k0"], nm["k0"], 4), "kept": pair(o["kept"], nm["kept"], 4),
                      "weighted_k0": pair(o["weighted"]["k0"], nm["weighted"]["k0"], 4),
                      "weighted_kept": pair(o["weighted"]["kept"], nm["weighted"]["kept"], 4),
                      "worlds": {w: {"k0": pair(o["worlds"][w]["k0"], nm["worlds"][w]["k0"], 4),
                                     "kept": pair(o["worlds"][w]["kept"], nm["worlds"][w]["kept"], 4)}
                                 for w in WORLDS if w in nm.get("worlds", {})}}
    rows0 = {r["id"]: r for r in b0["display"]["rows"]}
    shown = {r["id"]: {"k0_pct": [rows0[r["id"]]["k0_pct"], r["k0_pct"]],
                       "kept_pct": [rows0[r["id"]]["kept_pct"], r["kept_pct"]]} for r in b1["display"]["rows"]}
    band = {"counts": [b0["hurdle_band"]["counts"], b1["hurdle_band"]["counts"]],
            "holds": [b0["hurdle_band"]["holds"], b1["hurdle_band"]["holds"]]}
    out["book"] = {"names": names, "shown": shown, "band": band,
                   "group_changes": [nid for nid, v in names.items() if v["group"][0] != v["group"][1]],
                   "band_changes": b0["hurdle_band"]["counts"] != b1["hurdle_band"]["counts"],
                   "checks_failed": [b0.get("checks_failed"), b1.get("checks_failed")]}
    # the guide reading and the guide book
    q0, q1 = head(GUIDE), now(GUIDE)
    gb0, gb1 = head(GUIDE_BOOK), now(GUIDE_BOOK)
    cross = {}
    for nid, lst in gb1["crossings"].items():
        old = {c["measure"]: c["guide_sum_b"] for c in gb0["crossings"].get(nid, [])}
        cross[nid] = {c["measure"]: pair(old.get(c["measure"]), c["guide_sum_b"], 4) for c in lst}
    out["guide"] = {k: pair(q0.get(k), q1.get(k), 4) for k in
                    ("turn_2027_central", "turn_2028_central", "turn_2028_b", "turn_2028_world_level")}
    # reading B's 2027 (the bound: a weak guide slows the power build too) rides on the chip-power link
    out["guide_b_central"] = {y: {"commit": dig(q0, "turns", "B", "s_g 0.05, face", y),
                                  "run": dig(q1, "turns", "B", "s_g 0.05, face", y)} for y in YEARS}
    out["guide_b_2027_by_case"] = {c: {"commit": dig(q0, "turns", "B", c, "2027"), "run": dig(q1, "turns", "B", c, "2027")}
                                   for c in (q1.get("turns", {}).get("B") or {})}

    def window(q):
        """Reading B, 2027, on the stored rows ($800B-1,500B; $10B steps below $900B, $5B above): the sums where chips
        are the limit in at least half of the weighted runs, and the highest share with its sum."""
        pts = sorted([(r["guide_sum_b"], r["p"]) for r in q.get("p2027_low_scan_b", [])] +
                     [(r["guide_sum_b"], r["p_chips_bind"]["2027"]) for r in q.get("rows_b", [])])
        pts = [pt for i, pt in enumerate(pts) if i == 0 or pt[0] != pts[i - 1][0]]
        on = [g for g, v in pts if v >= 0.5]
        top = max(pts, key=lambda pt: pt[1]) if pts else (None, None)
        runs, cur = [], []
        for g, v in pts:
            if v >= 0.5:
                cur.append(g)
            elif cur:
                runs.append([cur[0], cur[-1]])
                cur = []
        if cur:
            runs.append([cur[0], cur[-1]])
        return {"sums_at_or_above_half": runs, "points": len(on), "highest": {"guide_sum_b": top[0], "p": top[1]}}
    out["guide_b_2027_window"] = {"commit": window(q0), "run": window(q1)}
    out["guide_book_crossings_b"] = cross
    # the guide book's own checks: one asks that the 2027 turn, our modes ($1,055B), the consensus ($1,100B), the 2028
    # turn and the ample signpost ($1,225B) stay in that order
    out["guide_book_checks_failed"] = [gb0.get("checks_failed"), gb1.get("checks_failed")]
    # every changed json: how many numbers moved, and the largest moves
    files = []
    for p in changed:
        if not p.endswith(".json"):
            continue
        try:
            a = dict(leaves(head(p)))
        except subprocess.CalledProcessError:
            a = {}
        bb = dict(leaves(now(p)))
        moved = sorted(((abs(bb[k] - a[k]), k, a[k], bb[k]) for k in bb if k in a and a[k] != bb[k]), reverse=True)
        files.append({"path": p, "numbers": len(bb), "moved": len(moved),
                      "largest": [{"at": k, "commit": x, "run": y} for _, k, x, y in moved[:5]]})
    out["files"] = files
    out["files_not_json"] = [p for p in changed if not p.endswith(".json")]
    return out


def pct(x, nd=2):
    return "" if x is None else ("%.*f" % (nd, hround(x * 100, nd)))


def signed(x, nd):
    if x is None:
        return ""
    v = hround(x, nd)
    return ("%+.*f" % (nd, v)).replace("-", "\u2212") if v else "%.*f" % (nd, 0.0)


TIMES = {1: "once", 2: "twice"}


def count(n, one, many):
    return "%d %s" % (n, one if n == 1 else many)


def write_md(rec):
    L = ["# Book-links check (WP120), %s" % rec["date_utc"], "",
         "The gap model's chip-power, year-to-year and grid-on-site links at the two ends of the pair-links grid, "
         "with every line of the README run block run again at those links (`rebuild/book_links_check.py`). "
         "Commit %s." % rec["commit"][:7], ""]
    s = rec["summary"]
    L += ["## Result", "", s["text"], ""]
    for r in rec["runs"]:
        rr = r["result"]["rebuild"]
        L += ["## %s: %s" % (r["name"], r["key"]), "",
              "Chip-power link %g, year-to-year link %g, grid-on-site link %s (k = %s): %s." % (
                  r["rho_cp"], r["rho_years"], ("%g" % hround(r["grid_onsite"], 6)), ("%g" % hround(r["k"], 6)),
                  r["why"]), "",
              "- Rebuild: %d lines run, failed %s, %s, fixed point %s, %s changed, %s minutes; the gap model "
              "ran %s." % (rr["lines_run"], rr["lines_failed"] or "none", count(rr["passes"], "pass", "passes"),
                           "yes" if rr["fixed_point"] else "no", count(rr["files_changed"], "file", "files"),
                           hfmt(rr["minutes"], 1), TIMES.get(rr["gap_model_runs"], "%d times" % rr["gap_model_runs"])),
              ] + ["- Failed line %d (`%s`, pass %s): %s" % (
                  f["n"], f["script"], ", ".join(str(x) for x in f["failed_in_passes"]),
                  "not run again" if f["run_again"] is None else "run again alone: exit %d, %s" % (
                      f["run_again"]["exit"], f["run_again"]["last_error_line"] or "no error text"))
                  for f in rr.get("failed_lines", [])] + [
              "- The call: %d of %d numbers equal the pair-links run." % (
                  r["result"]["call"]["equal_to_pair_links"], r["result"]["call"]["numbers"]),
              "- On-time rows of the call table, as the doc shows them (commit \u2192 run): " + "; ".join(
                  "%s: %s \u2192 %s" % (k, a, b) for k, (a, b) in r["result"]["ontime"]["cells"].items())
              + "; each share at on-time base rates %s on its side of one half." % (
                  "stays" if r["result"]["ontime"]["odds_direction_holds"] else "does not stay"), ""]
        L += ["| Name | Group (commit \u2192 run) | k0 commit | k0 run | move | kept commit | kept run | move |",
              "|---|---|---|---|---|---|---|---|"]
        for nid, v in r["result"]["book"]["names"].items():
            g = v["group"]
            L.append("| %s | %s | %s%% | %s%% | %s | %s%% | %s%% | %s |" % (
                v["name"], GROUP_TEXT[g[0]] if g[0] == g[1] else "%s \u2192 %s" % (GROUP_TEXT[g[0]], GROUP_TEXT[g[1]]),
                pct(v["k0"]["commit"]), pct(v["k0"]["run"]), signed(v["k0"]["move"] * 100, 2),
                pct(v["kept"]["commit"]), pct(v["kept"]["run"]), signed(v["kept"]["move"] * 100, 2)))
        L += ["", "Weighted over the four worlds (k0 / kept, %):", ""]
        L += ["| Name | k0 commit | k0 run | kept commit | kept run |", "|---|---|---|---|---|"]
        for nid, v in r["result"]["book"]["names"].items():
            L.append("| %s | %s | %s | %s | %s |" % (v["name"], pct(v["weighted_k0"]["commit"]),
                                                     pct(v["weighted_k0"]["run"]), pct(v["weighted_kept"]["commit"]),
                                                     pct(v["weighted_kept"]["run"])))
        cr, rt = r["result"]["credit"], r["result"]["rent"]
        L += ["", "| Number | " + " | ".join(YEARS) + " |", "|---|" + "---|" * len(YEARS)]

        def row(label, d, nd):
            L.append("| %s | %s |" % (label, " | ".join(
                ("%s \u2192 %s" % (hfmt(d[y]["commit"], nd), hfmt(d[y]["run"], nd))) if y in d and d[y]["commit"] is not None
                else "" for y in YEARS)))
        row("Gap P10\u2013P90 width, GW", r["result"]["gap_p10_p90_width_gw"], 1)
        row("Idle chips, mean economic carry, $B", cr["idle_chips_mean_economic_carry_b"], 2)
        row("Idle power, base case mean cash cost, $B", cr["idle_power_base_mean_cash_b"], 2)
        row("Credit, expected cost (mean), $B", cr["expected_cost_total_mean_b"], 1)
        row("Rent pool P50, $B", rt["pool_p50_b"], 1)
        row("Rent pool P50 with outside views, $B", rt["pool_reconciled_p50_b"], 1)
        rec_c = cr["reconciled"]
        row("Idle chips, outside views weighted in, mean cost, $B", rec_c["idle_chips_mean_economic_carry_b"], 2)
        row("Idle chips at year end, outside views weighted in, P50, GW", rec_c["idle_chips_end_p50_gw"], 1)
        row("Idle power, outside views weighted in, mean cash cost, $B", rec_c["idle_power_mean_cash_b"], 2)
        L += ["", "Idle-chip cost in 2028 by world ($B, mean): " + "; ".join(
            "%s %s \u2192 %s" % (w, hfmt(v["commit"], 2), hfmt(v["run"], 2))
            for w, v in cr["worlds_idle_chips_2028_mean_economic_carry_b"].items()) + ".", "",
              "At on-time base rates (mean idle-chip cost 2027 and 2028, $B; idle chips at the end of 2027, P50, "
              "GW): " + "; ".join("%s %s \u2192 %s, %s \u2192 %s, %s \u2192 %s" % (
                  c, hfmt(v["idle_chips_2027_mean_economic_carry_b"]["commit"], 2),
                  hfmt(v["idle_chips_2027_mean_economic_carry_b"]["run"], 2),
                  hfmt(v["idle_chips_2028_mean_economic_carry_b"]["commit"], 2),
                  hfmt(v["idle_chips_2028_mean_economic_carry_b"]["run"], 2),
                  hfmt(v["idle_chips_end_2027_p50_gw"]["commit"], 1), hfmt(v["idle_chips_end_2027_p50_gw"]["run"], 1))
                  for c, v in cr["base_rates"].items()) + ".", "",
              "Odds of more than 20 GW idle, outside views weighted in: " + "; ".join(
                  "%s %s \u2192 %s" % (k, v["commit"], v["run"]) for k, v in r["result"]["idle_odds_reconciled"].items())
              + ".", ""]
        L += ["Idle cost by set of weights and by world, as the report's credit table reads it ($B a year; mean "
              "(P90), chips / power; commit \u2192 run):", "",
              "| Set or world | 2028 | 2030 |", "|---|---|---|"]
        for grp in ("sets_expected_cost_b", "worlds_expected_cost_b"):
            for k, v in cr[grp].items():
                L.append("| %s | %s | %s |" % (k, *[
                    "%s (%s), %s / %s \u2192 %s (%s), %s / %s" % tuple(hfmt(v[y][m][side], 1) for side in ("commit", "run")
                                                                     for m in ("total_mean_b", "total_p90_b", "chips_mean_b",
                                                                               "power_mean_b")) if y in v else ""
                    for y in ("2028", "2030")]))
        L += ["", "Guide sums that turn the call ($B): " + "; ".join(
            "%s %s \u2192 %s" % (k, v["commit"], v["run"]) for k, v in r["result"]["guide"].items()) + ".", ""]

        def b_turn(e):
            if e is None:
                return "-"
            lo, hi = (pct(x, 2) + "%" for x in e["p_range_on_grid"])
            if e["turn"] is None:
                return "none (%s to %s)" % (lo, hi)
            return "%s%s (%s to %s)" % (e["turn"], "" if e["holds_to_grid_end"] else ", crosses back", lo, hi)
        L += ["Reading B (a weak guide slows the power build too; s_g 0.05, face), the guide sum at which each year "
              "turns ($B, as stored; the share's range on the $900B\u20131,500B grid; commit \u2192 run): " + "; ".join(
                  "%s %s \u2192 %s" % (y, b_turn(v["commit"]), b_turn(v["run"]))
                  for y, v in r["result"]["guide_b_central"].items()) + ".", "",
              "Reading B's 2027 by case: " + "; ".join("%s: %s \u2192 %s" % (c, b_turn(v["commit"]), b_turn(v["run"]))
                                                      for c, v in r["result"]["guide_b_2027_by_case"].items()) + ".", ""]
        win = r["result"]["guide_b_2027_window"]

        def w_text(w):
            spans = ", ".join("$%g\u2013%gB" % (a, b) if a != b else "$%gB" % a for a, b in w["sums_at_or_above_half"])
            return "%s; highest %s%% at $%gB" % (spans or "no sum", pct(w["highest"]["p"], 2), w["highest"]["guide_sum_b"])
        L += ["Reading B, 2027, the stored rows ($800B\u20131,500B) where chips are the limit in at least half of the "
              "weighted runs: commit %s; run %s." % (w_text(win["commit"]), w_text(win["run"])), ""]
        gbf = r["result"].get("guide_book_checks_failed", [None, None])
        L += ["The guide book's failed checks (commit \u2192 run): %s \u2192 %s." % tuple(
            "; ".join(x) if x else "none" for x in gbf), ""]
    open(os.path.join(ROOT, "rebuild/out/book_links_check.md"), "w", encoding="utf-8").write("\n".join(L) + "\n")


def summarize(runs):
    """Per end: the call against the pair-links run, the book (groups, band, the largest move of a return on the base
    path or weighted over the worlds), the largest move of the rent pool's P50, the failed lines, reading B's 2027
    (the turn on the central case and the stored rows at or above one half), the guide turns and the guide book's
    failed checks."""
    lines, any_group, ends = [], False, {}
    for r in runs:
        res = r["result"]
        b = res["book"]
        any_group |= bool(b["group_changes"])
        big = max([(abs(v[m]["move"]), v["name"], m) for v in b["names"].values()
                   for m in ("k0", "kept", "weighted_k0", "weighted_kept")])
        rent = max(abs(v["move"]) for grp in ("pool_p50_b", "pool_reconciled_p50_b") for v in res["rent"][grp].values())
        e27 = res["guide_b_central"]["2027"]["run"] or {}
        ends[r["key"]] = {
            "name": r["name"], "call_equal_to_pair_links": [res["call"]["equal_to_pair_links"], res["call"]["numbers"]],
            "group_changes": b["group_changes"], "band_changes": b["band_changes"],
            "largest_return_move": {"points": hround(big[0] * 100, 2), "name": big[1], "measure": big[2]},
            "rent_pool_largest_move_b": hround(rent, 1),
            "failed_lines": [f["script"] for f in res["rebuild"].get("failed_lines", [])],
            "guide_b_2027": {"turn": e27.get("turn"), "holds_to_grid_end": e27.get("holds_to_grid_end"),
                             "rows_at_or_above_half": res["guide_b_2027_window"]["run"]},
            "guide_turns": {k: v["run"] for k, v in res["guide"].items()},
            "guide_book_checks_failed": (res.get("guide_book_checks_failed") or [None, None])[1] or []}
        lines.append("%s: %s; the largest move of a return is %s points (%s, %s)." % (
            r["key"], ("no name changes its group at 10%" if not b["group_changes"] else
                       "group changes: " + ", ".join(b["group_changes"])),
            ("%.2f" % hround(big[0] * 100, 2)), big[1], big[2].replace("_", " ")))
    return {"any_group_change": any_group, "ends": ends, "text": " ".join(lines)}


def main():
    args = sys.argv[1:]
    if not args:
        sys.exit(__doc__)
    work, jobs, mode, maps = os.path.abspath(args[0]), 1, "run", []
    i = 1
    while i < len(args):
        a = args[i]
        if a == "--jobs":
            jobs, i = int(args[i + 1]), i + 2
            continue
        if a in ("--prepare", "--compare"):
            mode = a[2:]
        elif "=" in a:
            k, v = a.split("=", 1)
            maps.append((k.rstrip("/"), v.rstrip("/")))
        else:
            sys.exit(__doc__)
        i += 1
    assert os.path.abspath(os.getcwd()) == ROOT, "run from " + ROOT
    assert not (work + os.sep).startswith(ROOT + os.sep), "the work folder must be outside %s" % ROOT
    os.makedirs(work, exist_ok=True)
    commit = git(ROOT, "rev-parse", "HEAD").strip()
    runs = settings()
    projs = {}
    for s in runs:
        wt = os.path.join(work, "wt_" + s["name"])
        if mode == "run" and os.path.exists(wt):
            left = [ln for ln in git(wt, "status", "--porcelain").split("\n") if ln.strip()]
            assert all(ln.endswith(MODEL) or ln.endswith("/data") for ln in left), \
                "%s has other changes than the patch: use a new work folder, or --compare" % wt
        if mode == "compare":
            assert os.path.exists(wt), "%s is missing: run first" % wt
        projs[s["name"]] = worktree(work, s, commit)
        if mode == "compare":
            assert git(projs[s["name"]], "rev-parse", "HEAD").strip() == commit, "the worktree is at another commit"
    if mode == "prepare":
        for s in runs:
            src = open(os.path.join(projs[s["name"]], MODEL), encoding="utf-8").read()
            print(s["name"], s["key"], [ln for ln in src.split("\n") if "RHO_" in ln and ("=" in ln)][:4])
        return
    if mode == "run":
        with ThreadPoolExecutor(max_workers=max(1, jobs)) as ex:
            for name, code, sec in ex.map(lambda s: rebuild(s, projs[s["name"]], work, maps), runs):
                print("%s: rebuild exit %s, %.0f s" % (name, code, sec), flush=True)
    pair_rows = {"%s | %s | %s" % (r["group"], r["label"], r["year"]): r
                 for r in json.load(open(os.path.join(ROOT, PAIR_REC), encoding="utf-8"))["rows"]}
    for s in runs:
        s["result"] = compare(s, projs[s["name"]], pair_rows)
    rec = {"_about": ("WP120 book-links check: credit, rent and the book with the gap model's three main links at the "
                      "two ends of the pair-links grid, every line of the run block run again at those links. Written "
                      "by rebuild/book_links_check.py; see its docstring."),
           "date_utc": time.strftime("%Y-%m-%d", time.gmtime()), "commit": commit,
           "maps": dict(maps), "runs": runs, "summary": summarize(runs)}
    json.dump(rec, open(os.path.join(ROOT, "rebuild/out/book_links_check.json"), "w", encoding="utf-8"), indent=1,
              ensure_ascii=False)
    write_md(rec)
    print(rec["summary"]["text"])


if __name__ == "__main__":
    main()
