"""End-seed check (WP121): the noise of the random draws at the ends of the links' ranges.

The seed check (rebuild/seed_check.py, WP115) ran the gap model and the reconciliation with ten other seeds at the
stored links: a seed moves a share of the call table by 0.27 points or less. The pair-links check
(rebuild/pair_links_check.py, WP119) moved the chip-power, year-to-year and grid-on-site links together, on the
model's own seed only. This check joins the two. It runs the gap model and the reconciliation with the seed check's
ten seeds at the two runs of the pair-links grid that put the base model's 2028 share (chips are the limit) at the
ends of its range, the runs of the book-links check (rebuild/book_links_check.py, WP120):

  narrow  cp0.7_year0.5  chip-power link 0.7, year-to-year link 0.5, grid-on-site link 0.09 as stored
  wide    cp0_go0.6      chip-power link 0, year-to-year link 0.7 as stored, grid-on-site link 0.6

It asks two questions. Is the noise of the draws at the ends about the same as at the stored links? And does each
share of the call table stay on its side of one half on every seed at the ends?

It uses the link check's copy of the gap model and its runner (rebuild/link_check.py), the seed check's seeds,
reader and display rules (rebuild/seed_check.py), and the book-links check's two settings, which it takes from the
pair-links record. The model's own seed runs first at each end and must give the pair-links check's numbers there
exactly; if it does not, or if a store does not round from its raw value, the check stops (exit 1).

For each of the seed check's 107 numbers and each end it gives the value on each seed as the doc shows it, the
seed move (the largest distance of a seed's value from the own seed's, raw where the script keeps one, else
stored; in points for a share and in GW for a GW number), the seed check's noise for the same number at the stored
links, and the mean of all eleven seeds. For each share of the call table it also gives the band over the 24
pair-links runs and the 20 runs here together.

Usage (from ai-power-vs-chips/):
    python3 -I rebuild/end_seed_check.py <work_dir> [--jobs N]
A run takes 80-110 s; 22 runs. <work_dir> must be outside this folder.
Writes rebuild/out/end_seed_check.json and rebuild/out/end_seed_check.md; the runs and their logs stay in
<work_dir>.
"""
import importlib.util
import json
import os
import statistics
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


BL = _load("book_links_check", "rebuild/book_links_check.py")   # the two settings
PL, LC, SC = BL.PL, BL.LC, BL.SC                                # pair-links check, link check, seed check
SEED_REC = "rebuild/out/seed_check.json"
PAIR_REC = "rebuild/out/pair_links_check.json"
NEAR = ("2026", "2027", "2028")
TOL = 1e-9


def val(n):
    return n[5] if n[5] is not None else n[4]


def num(s):
    """A shown value (with the doc's minus sign and percent) as a number."""
    return float(s.replace("\u2212", "-").replace("%", ""))


def span(shown):
    """Shown values as the doc gives a range: one value, or the lowest to the highest."""
    v = sorted(set(shown), key=num)
    if len(v) == 1:
        return v[0]
    if num(v[0]) < 0:      # the doc writes a range with a negative end as "-3.7 to -3.3"
        return v[0] + " to " + v[-1]
    return (v[0].rstrip("%") if v[-1].endswith("%") else v[0]) + "\u2013" + v[-1]


def ascii_text(s):
    return s.replace("\u2212", "-").replace("\u2013", "-").replace("\u2019", "'")


def main():
    args = sys.argv[1:]
    if not args:
        sys.exit(__doc__)
    work, jobs = os.path.abspath(args[0]), 1
    if len(args) == 3 and args[1] == "--jobs":
        jobs = int(args[2])
    elif len(args) != 1:
        sys.exit(__doc__)
    assert os.path.abspath(os.getcwd()) == ROOT, "run from " + ROOT
    assert not (work + os.sep).startswith(ROOT + os.sep), "the work folder must be outside %s" % ROOT
    os.makedirs(work, exist_ok=True)
    model_copy, own_seed, _ = LC.patched_model(work)
    srec = json.load(open(os.path.join(ROOT, SEED_REC), encoding="utf-8"))
    prec = json.load(open(os.path.join(ROOT, PAIR_REC), encoding="utf-8"))
    seeds = srec["seeds"]
    assert srec["own_seed"] == own_seed and own_seed not in seeds
    ends = BL.settings()
    rargs = SC.recon_args()
    jobs_list = [(e, s) for e in ends for s in [own_seed] + seeds]
    t0 = time.time()
    with ThreadPoolExecutor(max_workers=max(1, jobs)) as ex:
        done = list(ex.map(lambda es: LC.run_setting("%s_s%d" % (es[0]["key"], es[1]), es[0]["rho_years"],
                                                     es[0]["rho_cp"], es[0]["k"], model_copy, es[1], work, rargs),
                           jobs_list))
    secs = {k: hround(dt, 1) for k, _, dt in done}
    failed = [(k, why) for k, why, _ in done if why]
    assert not failed, "runs failed: %s (see the logs in %s)" % (failed, work)

    per, not_from_raw = {}, []
    for e, s in jobs_list:
        key = "%s_s%d" % (e["key"], s)
        g = json.load(open(os.path.join(work, "gap_%s.json" % key)))
        rc = json.load(open(os.path.join(work, "recon_%s.json" % key)))
        per[(e["key"], s)] = SC.numbers(g, rc)
        for k, (_, _, _, unit, store, raw) in per[(e["key"], s)].items():
            if raw is not None and hround(raw, 3 if unit == "share" else 1) != store:
                not_from_raw.append("%s %s: store %s, raw %s" % (key, k, store, raw))
    assert not not_from_raw, "stores that do not round from their raw value: %s" % not_from_raw[:5]

    # the own seed at each end must give the pair-links run's numbers exactly
    prow = {"%s | %s | %s" % (r["group"], r["label"], r["year"]): r for r in prec["rows"]}
    diffs = []
    for e in ends:
        for k, n in per[(e["key"], own_seed)].items():
            at = prow[k]["at"][e["key"]]
            if at["store"] != n[4] or at["raw"] != n[5]:
                diffs.append("%s %s: %s %s vs %s %s" % (e["key"], k, n[4], n[5], at["store"], at["raw"]))
    assert not diffs, "the own seed does not give the pair-links numbers: %s" % diffs[:5]
    snoise = {}
    for r in srec["rows"]:
        scale = 100.0 if r["unit"] == "share" else 1.0
        o = r["ours"]["raw"] if r["ours"]["raw"] is not None else r["ours"]["store"]
        snoise["%s | %s | %s" % (r["group"], r["label"], r["year"])] = hround(
            max(abs((x["raw"] if x["raw"] is not None else x["store"]) - o) for x in r["seeds"].values()) * scale, 6)

    rows = []
    for k, (group, label, y, unit, store, raw) in per[(ends[0]["key"], own_seed)].items():
        scale = 100.0 if unit == "share" else 1.0
        row = {"group": group, "label": label, "year": y, "unit": unit, "read": "raw" if raw is not None else "stored",
               "move_unit": "points" if unit == "share" else "GW", "seed_noise_stored_links": snoise[k], "ends": {}}
        for e in ends:
            own = per[(e["key"], own_seed)][k]
            others = [per[(e["key"], s)][k] for s in seeds]
            allv = [val(own)] + [val(o) for o in others]
            shows = [SC.shown(unit, own[4])] + [SC.shown(unit, o[4]) for o in others]
            move = hround(max(abs(val(o) - val(own)) for o in others) * scale, 6)
            d = {"own": {"store": own[4], "raw": own[5], "shown": shows[0]},
                 "seeds": {str(s): {"store": o[4], "raw": o[5], "shown": sh}
                           for s, o, sh in zip(seeds, others, shows[1:])},
                 "shown_range": span(shows), "holds": len(set(shows)) == 1,
                 "seed_move": move, "within_stored_noise": move <= snoise[k] + TOL,
                 "mean_all_seeds": hround(statistics.mean(allv), 6),
                 "mean_all_seeds_shown": SC.shown(unit, statistics.mean(allv)),
                 "min": hround(min(allv) * scale, 6), "max": hround(max(allv) * scale, 6)}
            if unit == "GW":     # the difference of the shown values, as the doc gives a GW move
                d["shown_move"] = hround(max(abs(num(sh) - num(shows[0])) for sh in shows[1:]), 1)
            if unit == "share":
                d["direction_holds"] = len({v > 0.5 for v in allv}) == 1
            row["ends"][e["key"]] = d
        if group == "call table" and unit == "share":
            pr = prow[k]
            pair_shown = [a["shown"] for a in pr["at"].values()]
            end_shown = [sh for e in ends for sh in
                         [row["ends"][e["key"]]["own"]["shown"]] +
                         [x["shown"] for x in row["ends"][e["key"]]["seeds"].values()]]
            pair_v = [val((None, None, None, None, a["store"], a["raw"])) for a in pr["at"].values()]
            end_v = [val(per[(e["key"], s)][k]) for e in ends for s in [own_seed] + seeds]
            row["band"] = {"pair_links": span(pair_shown), "with_end_seeds": span(pair_shown + end_shown),
                           "stored": pr["at"]["stored"]["shown"],
                           "lowest": hround(min(pair_v + end_v) * 100, 6), "highest": hround(max(pair_v + end_v) * 100, 6),
                           "direction_holds": len({v > 0.5 for v in pair_v + end_v}) == 1}
        rows.append(row)

    call = [r for r in rows if r["group"] == "call table"]
    shares = [r for r in call if r["unit"] == "share"]

    def biggest(sel, field="seed_move"):
        best = None
        for r in rows:
            if not sel(r):
                continue
            for e in ends:
                v = r["ends"][e["key"]][field]
                if best is None or v > best["move"]:
                    best = {"move": v, "unit": r["move_unit"], "label": r["label"], "year": r["year"],
                            "end": e["key"], "seed_noise_stored_links": r["seed_noise_stored_links"]}
        return best

    summary = {"runs": len(jobs_list), "seeds": len(seeds), "numbers": len(rows),
               "reproduces_pair_links": True,
               "direction_changes": ["%s | %s | %s" % (e["key"], r["label"], r["year"]) for r in shares for e in ends
                                     if not r["ends"][e["key"]]["direction_holds"]],
               "band_direction_changes": ["%s | %s" % (r["label"], r["year"]) for r in shares
                                          if not r["band"]["direction_holds"]],
               "hold_all_seeds": {e["key"]: sum(r["ends"][e["key"]]["holds"] for r in rows) for e in ends},
               "call_table_hold_all_seeds": {e["key"]: sum(r["ends"][e["key"]]["holds"] for r in call) for e in ends},
               "outside_stored_noise": {e["key"]: {tag: sum(1 for r in rows if r["year"] in ys and
                                                            not r["ends"][e["key"]]["within_stored_noise"])
                                                   for tag, ys in (("2026_2028", NEAR), ("2029_2030", ("2029", "2030")))}
                                        for e in ends},
               "stored_links": {
                   "largest_move_call_table_shares": srec["summary"]["largest_move_call_table_shares"],
                   "largest_move_reconciled": srec["summary"]["largest_move_reconciled"],
                   "largest_move_call_table_gw": srec["summary"]["largest_move_call_table_gw"]},
               "call_share_bands": {"%s %s" % (LC.SHORT[r["label"]], r["year"]): r["band"] for r in shares}}
    for tag, ys in (("2026_2028", NEAR), ("2029_2030", ("2029", "2030"))):
        summary["largest_move_call_table_share_" + tag] = biggest(lambda x: x in shares and x["year"] in ys)
        summary["largest_move_reconciled_" + tag] = biggest(
            lambda x: x in shares and x["label"] == LC.CALL_SHARES[2] and x["year"] in ys)
        summary["largest_move_call_table_gw_" + tag] = biggest(
            lambda x: x in call and x["unit"] == "GW" and x["year"] in ys, "shown_move")
    summary["largest_move_any_share"] = biggest(lambda x: x["unit"] == "share")
    ratios = [r["ends"][e["key"]]["seed_move"] / r["seed_noise_stored_links"] for r in shares for e in ends
              if r["seed_noise_stored_links"] > 0]
    summary["call_share_noise_ratio"] = {"median": hround(statistics.median(ratios), 3),
                                         "max": hround(max(ratios), 3), "n": len(ratios)}
    summary["mean_of_seeds_shows_other"] = [
        {"end": e["key"], "number": "%s | %s" % (r["label"], r["year"]), "own": r["ends"][e["key"]]["own"]["shown"],
         "mean_shows": r["ends"][e["key"]]["mean_all_seeds_shown"]}
        for r in call for e in ends if r["ends"][e["key"]]["mean_all_seeds_shown"] != r["ends"][e["key"]]["own"]["shown"]]

    rec = {"_about": ("End-seed check (WP121, rebuild/end_seed_check.py): the gap model and the reconciliation with the "
                      "seed check's ten seeds at the two link settings of the book-links check; the noise of the draws "
                      "there against the noise at the stored links, and the band of each call-table share over the "
                      "pair-links runs and these runs. See the script's docstring."),
           "model": SC.MODEL, "own_seed": own_seed, "seeds": seeds,
           "ends": [{k: e[k] for k in ("name", "key", "rho_cp", "rho_years", "grid_onsite", "k", "why")} for e in ends],
           "seconds_per_run": secs, "seconds_total": hround(time.time() - t0, 1),
           "summary": summary, "rows": rows}
    out_dir = os.path.join(ROOT, "rebuild", "out")
    with open(os.path.join(out_dir, "end_seed_check.json"), "w", encoding="utf-8") as f:
        json.dump(rec, f, indent=1)
        f.write("\n")

    S = summary
    M = ["# End-seed check (WP121)", "",
         "The gap model and the reconciliation with the seed check's %d seeds (%d to %d) and the model's own seed "
         "(%d), at the two link settings of the book-links check. Written by rebuild/end_seed_check.py; every value "
         "is in rebuild/out/end_seed_check.json." % (len(seeds), min(seeds), max(seeds), own_seed), ""]
    for e in ends:
        M.append("- %s (%s): chip-power link %g, year-to-year link %g, grid-on-site link %g." % (
            e["name"], e["key"], e["rho_cp"], e["rho_years"], hround(e["grid_onsite"], 6)))
    M += ["- The own seed gives the pair-links numbers at both ends: yes. Stores not rounded once: 0.",
          "- Call-table shares on the other side of one half on some seed: %d (%s)." % (
              len(S["direction_changes"]), "; ".join(ascii_text(x) for x in S["direction_changes"]) or "none"),
          "- Shown values that hold on every seed: %s of %d numbers; in the call table %s of %d." % (
              " and ".join("%d (%s)" % (S["hold_all_seeds"][e["key"]], e["name"]) for e in ends), len(rows),
              " and ".join("%d (%s)" % (S["call_table_hold_all_seeds"][e["key"]], e["name"]) for e in ends),
              len(call))]
    st = S["stored_links"]
    for tag, what in (("2026_2028", "2026-2028"), ("2029_2030", "2029-2030")):
        b, r, g = (S["largest_move_call_table_share_" + tag], S["largest_move_reconciled_" + tag],
                   S["largest_move_call_table_gw_" + tag])
        M.append("- Largest seed move at the ends, %s: a call-table share %.2f points (%s, %s; %s; at the stored "
                 "links %.2f); with outside views %.2f points (%s; %s); a GW number, as shown, %.1f GW (%s, %s; %s)." % (
                     what, hround(b["move"], 2), ascii_text(b["label"]), b["year"], b["end"],
                     hround(b["seed_noise_stored_links"], 2), hround(r["move"], 2), r["year"], r["end"],
                     hround(g["move"], 1), ascii_text(g["label"]), g["year"], g["end"]))
    M.append("- At the stored links (seed check): a call-table share %.2f points, with outside views %.2f points, a GW "
             "number %.1f GW." % (hround(st["largest_move_call_table_shares"]["max_move"], 2),
                                   hround(st["largest_move_reconciled"]["max_move"], 2),
                                   hround(st["largest_move_call_table_gw"]["max_move"], 1)))
    M.append("- A call-table share's seed move at an end against its noise at the stored links: median %.2f times, "
             "largest %.2f times (%d pairs)." % (S["call_share_noise_ratio"]["median"],
                                                  S["call_share_noise_ratio"]["max"], S["call_share_noise_ratio"]["n"]))
    M.append("- Numbers with a seed move above their noise at the stored links: " + "; ".join(
        "%s %d in 2026-2028 and %d in 2029-2030" % (e["name"], S["outside_stored_noise"][e["key"]]["2026_2028"],
                                                    S["outside_stored_noise"][e["key"]]["2029_2030"]) for e in ends) + ".")
    mo = S["mean_of_seeds_shows_other"]
    M.append("- Call-table numbers where the mean of the eleven seeds shows another value than the own seed: %d%s." % (
        len(mo), (" (" + "; ".join(ascii_text("%s %s: %s, mean %s" % (x["end"], x["number"], x["own"], x["mean_shows"]))
                                   for x in mo) + ")") if mo else ""))
    M += ["", "## Each share of the call table: the band over the links and the seeds", "",
          "As the doc shows them. Pair-links runs: the 24 runs on the model's own seed. With the seeds at the ends: "
          "those runs and the 20 runs here.", "",
          "| Share | Stored | Pair-links runs | With the seeds at the ends | " +
          " | ".join("%s, eleven seeds" % e["name"] for e in ends) + " |",
          "|---|---|---|---|" + "---|" * len(ends)]
    for r in shares:
        M.append(ascii_text("| %s, %s | %s | %s | %s | %s |" % (
            r["label"], r["year"], r["band"]["stored"], r["band"]["pair_links"],
            r["band"]["with_end_seeds"], " | ".join(r["ends"][e["key"]]["shown_range"] for e in ends))))
    M += ["", "## Seed moves at the ends against the noise at the stored links", "",
          "| Group | Number | Year | Noise at the stored links | " +
          " | ".join("%s: move (range shown)" % e["name"] for e in ends) + " |",
          "|---|---|---|---|" + "---|" * len(ends)]
    for r in rows:
        M.append("| %s | %s | %s | %.2f %s | %s |" % (
            r["group"], ascii_text(r["label"]), r["year"], hround(r["seed_noise_stored_links"], 2), r["move_unit"],
            " | ".join("%.2f (%s)" % (hround(r["ends"][e["key"]]["seed_move"], 2),
                                      ascii_text(r["ends"][e["key"]]["shown_range"])) for e in ends)))
    with open(os.path.join(out_dir, "end_seed_check.md"), "w", encoding="utf-8") as f:
        f.write("\n".join(M) + "\n")
    print("\n".join(M[:14]))


if __name__ == "__main__":
    main()
