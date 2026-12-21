"""Pair-links check (WP119): the call with two or three links of the gap model's draws moved together.

The link check (rebuild/link_check.py, WP116) moved the chip-power link, the year-to-year link and the
grid-on-site link one at a time. Here they move together. Each link takes a lower value, its stored value and a
higher value, and the check runs every combination that the model allows (a full grid), on the model's own seed:

  chip-power link (RHO_CP)         0, 0.3 (stored), 0.7
  year-to-year link (RHO_YEARS)    0.5, 0.7 (stored), 0.9
  grid-on-site link                -0.3, 0.09 (stored), 0.6

The grid-on-site link is set as in the link check: the on-site score's own part becomes k x the grid score's own
part + sqrt(1 - k^2) x its own draw, with k = (link - cp^2) / (1 - cp^2). Here the grid-on-site link keeps its
own value when the chip-power link moves (as in the link check's held runs), so the three links move apart. At a
chip-power link of 0.7, no k from -1 to 1 gives a grid-on-site link of -0.3 (the lowest is 2 cp^2 - 1 = -0.02),
so those three runs are left out: 24 runs. One keeps every link as stored and must give the stored gap results
and reconciliation (the reconciliation apart from the path of the gap results that it records). Six move one
link; five of them are link-check runs and must give the link check's numbers exactly (the chip-power link at 0.7
with the grid-on-site link held, the year-to-year link at 0.5 and 0.9, the grid-on-site link at -0.3 and 0.6).
Eleven move two links and six move all three. If a run that must reproduce does not, the check stops (exit 1).

Every run uses the model's own seed, so each run uses the same random numbers, and a move is the effect of the
links alone. The check reads the same 107 numbers as the seed check (rebuild/seed_check.py) and compares each
move with the seed check's noise for that number (rebuild/out/seed_check.json: the largest distance of a seed's
value from ours). The question: can two or three links that are wrong together turn a share of the call? It
records, for each share of the call table, the lowest and highest value over the runs and the runs that give
them, whether it stays on the same side of one half in every run, and how far a run with two links moved is from
the sum of the two one-link moves (the interaction).

Usage (from ai-power-vs-chips/):
    python3 -I rebuild/pair_links_check.py <work_dir> [--jobs N]
A run takes 80-110 s; the 24 runs took 17-19 minutes with --jobs 2 while two other checks ran. <work_dir> must be
outside this folder.
Writes rebuild/out/pair_links_check.json and rebuild/out/pair_links_check.md; the runs and their logs stay in
<work_dir>.
"""
import importlib.util
import json
import os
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


SC = _load("seed_check", "rebuild/seed_check.py")     # the numbers read, the shown values, the reconciliation line
LC = _load("link_check", "rebuild/link_check.py")     # the patched model with three links from outside, one run
SEED_REC = "rebuild/out/seed_check.json"
LINK_REC = "rebuild/out/link_check.json"
CP_LEVELS = (0.0, 0.7)      # the chip-power link below and above its stored value
YEAR_LEVELS = (0.5, 0.9)    # the year-to-year link below and above
GO_LEVELS = (-0.3, 0.6)     # the grid-on-site link below and above
LINKS = (("cp", "chip-power link"), ("year", "year-to-year link"), ("go", "grid-on-site link"))
TOL = 1e-9


def grid(ry0, rcp0):
    """Every combination of the three links, as (key, year-to-year link, chip-power link, grid-on-site link, k,
    links moved), and the combinations that no k allows."""
    go0 = rcp0 * rcp0
    runs, skipped = [], []
    for rcp in (CP_LEVELS[0], rcp0, CP_LEVELS[1]):
        for ry in (YEAR_LEVELS[0], ry0, YEAR_LEVELS[1]):
            for go in (GO_LEVELS[0], go0, GO_LEVELS[1]):
                vals = {"cp": rcp, "year": ry, "go": go}
                stored = {"cp": rcp0, "year": ry0, "go": go0}
                moved = [n for n, _ in LINKS if abs(vals[n] - stored[n]) > 1e-12]
                key = "_".join("%s%g" % (n, vals[n]) for n in moved) or "stored"
                if go < 2 * rcp * rcp - 1 - 1e-12:
                    skipped.append({"key": key, "rho_years": ry, "rho_cp": rcp, "grid_onsite": go,
                                    "why": "no k from -1 to 1 gives a grid-on-site link of %g at a chip-power link "
                                           "of %g (the lowest is %g)" % (go, rcp, hround(2 * rcp * rcp - 1, 6))})
                    continue
                runs.append((key, ry, rcp, go, LC.k_for(go, rcp), moved))
    return runs, skipped


def link_check_twin(moved, vals, ry0, rcp0):
    """The link check's key for a run that moves one link as the link check did, else None."""
    if len(moved) != 1:
        return None
    n = moved[0]
    if n == "cp":
        return "held_%g" % vals["cp"] if vals["cp"] in LC.HELD_CP else None
    if n == "year":
        return "year_%g" % vals["year"] if vals["year"] in LC.YEAR_VALUES else None
    return "go_%g" % vals["go"] if vals["go"] in LC.GO_VALUES else None


def shown_num(s):
    """A shown value (as SC.shown gives it, with the doc's minus sign) as a number."""
    return float(s.replace("\u2212", "-").replace("%", ""))


def seed_noise():
    """The seed check's noise per number: the largest distance of a seed's value from ours (raw if the record has
    one, else stored), in points for a share and in GW for a GW number."""
    rec = json.load(open(os.path.join(ROOT, SEED_REC), encoding="utf-8"))
    out = {}
    for r in rec["rows"]:
        scale = 100.0 if r["unit"] == "share" else 1.0

        def v(x):
            return x["raw"] if x.get("raw") is not None else x["store"]
        o = v(r["ours"])
        out["%s | %s | %s" % (r["group"], r["label"], r["year"])] = hround(
            max(abs(v(x) - o) for x in r["seeds"].values()) * scale, 6)
    return out, rec["seeds"]


def main():
    args = sys.argv[1:]
    if not args:
        sys.exit(__doc__)
    work, jobs = os.path.abspath(args[0]), 1
    if len(args) == 3 and args[1] == "--jobs":
        jobs = int(args[2])
    elif len(args) != 1:
        sys.exit(__doc__)
    assert not (work + os.sep).startswith(ROOT + os.sep), "the work folder must be outside %s" % ROOT
    os.makedirs(work, exist_ok=True)
    model_copy, seed, (ry0, rcp0) = LC.patched_model(work)
    go0 = rcp0 * rcp0
    runs, skipped = grid(ry0, rcp0)
    keys = [r[0] for r in runs]
    assert len(keys) == len(set(keys)) and keys.count("stored") == 1
    rargs = SC.recon_args()
    rho28 = json.load(open(os.path.join(ROOT, LC.CHIP_INPUTS)))["rho_chip27_chip28"]
    implied = {r[0]: LC.implied_links(r[1], r[2], r[4], rho28) for r in runs}
    t0 = time.time()
    with ThreadPoolExecutor(max_workers=max(1, jobs)) as ex:
        done = list(ex.map(lambda r: LC.run_setting(r[0], r[1], r[2], r[4], model_copy, seed, work, rargs), runs))
    secs = {k: hround(dt, 1) for k, _, dt in done}
    failed = [(k, why) for k, why, _ in done if why]
    assert not failed, "runs failed: %s (see the logs in %s)" % (failed, work)

    stored_g = json.load(open(os.path.join(ROOT, SC.GAP_OUT)))
    stored_r = json.load(open(os.path.join(ROOT, SC.RECON_OUT)))
    own_g = json.load(open(os.path.join(work, "gap_stored.json")))
    own_r = json.load(open(os.path.join(work, "recon_stored.json")))
    own_r["basis"]["gap_results"] = stored_r["basis"]["gap_results"]
    same_gap, same_recon = own_g == stored_g, own_r == stored_r

    per, not_from_raw = {}, []
    for r in runs:
        g = json.load(open(os.path.join(work, "gap_%s.json" % r[0])))
        rc = json.load(open(os.path.join(work, "recon_%s.json" % r[0])))
        per[r[0]] = SC.numbers(g, rc)
        for k, (_, _, _, unit, store, raw) in per[r[0]].items():
            if raw is not None and hround(raw, 3 if unit == "share" else 1) != store:
                not_from_raw.append("%s %s: store %s, raw %s" % (r[0], k, store, raw))

    # The runs that move one link as the link check did must give the link check's numbers exactly.
    lrec = json.load(open(os.path.join(ROOT, LINK_REC), encoding="utf-8"))
    twins = {}
    for key, ry, rcp, go, _, moved in runs:
        t = link_check_twin(moved, {"cp": rcp, "year": ry, "go": go}, ry0, rcp0)
        if t is not None:
            twins[key] = t
    twin_diffs = []
    for lr in lrec["rows"]:
        k = "%s | %s | %s" % (lr["group"], lr["label"], lr["year"])
        for key, t in twins.items():
            n = per[key][k]
            if lr["at"][t]["store"] != n[4] or lr["at"][t]["raw"] != n[5]:
                twin_diffs.append("%s (%s) %s: %s %s vs %s %s" % (key, t, k, n[4], n[5], lr["at"][t]["store"],
                                                                   lr["at"][t]["raw"]))
    same_twins = not twin_diffs and len(twins) == 5

    noise, noise_seeds = seed_noise()

    def val(n):
        return n[5] if n[5] is not None else n[4]

    mv = {r[0]: r[5] for r in runs}
    rows = []
    for k, (group, label, y, unit, store, raw) in per["stored"].items():
        scale = 100.0 if unit == "share" else 1.0
        v0 = val(per["stored"][k])
        at = {}
        for key in keys:
            n = per[key][k]
            at[key] = {"store": n[4], "raw": n[5], "shown": SC.shown(unit, n[4]),
                       "move": hround((val(n) - v0) * scale, 6)}
            if unit == "GW":    # the difference of the shown values, as the doc gives a GW move
                at[key]["shown_move"] = hround(shown_num(at[key]["shown"]) - shown_num(SC.shown(unit, store)), 1)
        largest, largest_shown = {}, {}
        for m in (1, 2, 3):
            ms = [abs(at[key]["move"]) for key in keys if len(mv[key]) == m]
            largest[str(m)] = hround(max(ms), 6) if ms else 0.0
            if unit == "GW":
                ss = [abs(at[key]["shown_move"]) for key in keys if len(mv[key]) == m]
                largest_shown[str(m)] = hround(max(ss), 1) if ss else 0.0
        inter = []
        for key in keys:
            if len(mv[key]) == 2:
                parts = [kk for kk in keys if len(mv[kk]) == 1 and kk in key.split("_")]
                assert len(parts) == 2, (key, parts)
                inter.append(abs(at[key]["move"] - sum(at[p]["move"] for p in parts)))
        row = {"group": group, "label": label, "year": y, "unit": unit, "read": "raw" if raw is not None else "stored",
               "move_unit": "points" if unit == "share" else "GW", "at": at, "seed_noise": noise[k],
               "largest_move": largest, "largest_interaction": hround(max(inter), 6) if inter else 0.0,
               **({"largest_shown_move": largest_shown} if unit == "GW" else {}),
               "within_seed_noise": {m: largest[m] <= noise[k] + TOL for m in largest},
               "holds": all(at[key]["shown"] == at["stored"]["shown"] for key in keys)}
        lo = min(keys, key=lambda kk: val(per[kk][k]))
        hi = max(keys, key=lambda kk: val(per[kk][k]))
        row["lowest"] = {"run": lo, "value": hround(val(per[lo][k]) * (100.0 if unit == "share" else 1.0), 6),
                         "shown": at[lo]["shown"]}
        row["highest"] = {"run": hi, "value": hround(val(per[hi][k]) * (100.0 if unit == "share" else 1.0), 6),
                          "shown": at[hi]["shown"]}
        if unit == "share":
            row["direction_holds"] = len({val(per[kk][k]) > 0.5 for kk in keys}) == 1
        rows.append(row)

    call = [r for r in rows if r["group"] == "call table"]
    shares = [r for r in call if r["unit"] == "share"]

    def biggest(sel, m, field="move"):
        """The number and run with the largest move (field "move": of the raw value; "shown_move": of the shown
        value, for a GW number) with m links moved."""
        big = "largest_move" if field == "move" else "largest_shown_move"
        r = max((x for x in rows if sel(x)), key=lambda x: x[big][m])
        run = max((kk for kk in keys if len(mv[kk]) == int(m)), key=lambda kk: abs(r["at"][kk][field]))
        return {"move": r[big][m], "unit": r["move_unit"], "label": r["label"], "year": r["year"],
                "run": run, "seed_noise": r["seed_noise"], "of": "raw value" if field == "move" else "shown value"}

    near = ("2026", "2027", "2028")
    summary = {"runs": len(runs), "skipped": len(skipped), "numbers": len(rows),
               "hold": sum(r["holds"] for r in rows), "call_table_numbers": len(call),
               "call_table_hold": sum(r["holds"] for r in call),
               "direction_changes": ["%s | %s" % (r["label"], r["year"]) for r in shares if not r["direction_holds"]],
               "call_share_range": {"%s %s" % (LC.SHORT[r["label"]], r["year"]):
                                    {"lowest": r["lowest"], "highest": r["highest"], "stored": r["at"]["stored"]["shown"]}
                                    for r in shares},
               "call_gw_range": {"%s | %s" % (r["label"], r["year"]):
                                 {"lowest": r["lowest"], "highest": r["highest"], "stored": r["at"]["stored"]["shown"]}
                                 for r in call if r["unit"] == "GW"}}
    for m in ("1", "2", "3"):
        for tag, ys in (("2026_2028", near), ("2029_2030", ("2029", "2030"))):
            summary["largest_move_call_table_share_%s_links_%s" % (m, tag)] = biggest(
                lambda x: x in shares and x["year"] in ys, m)
            summary["largest_move_call_table_gw_%s_links_%s" % (m, tag)] = biggest(
                lambda x: x in call and x["unit"] == "GW" and x["year"] in ys, m, "shown_move")
        summary["numbers_outside_seed_noise_%s_links" % m] = {
            tag: sum(1 for r in rows if r["year"] in ys and not r["within_seed_noise"][m])
            for tag, ys in (("2026_2028", near), ("2029_2030", ("2029", "2030")))}
    rec_rows = [r for r in shares if r["label"] == LC.CALL_SHARES[2]]
    summary["largest_move_reconciled_any_run"] = max(max(r["largest_move"].values()) for r in rec_rows)
    summary["largest_interaction_call_share_2026_2028"] = max(r["largest_interaction"] for r in shares
                                                              if r["year"] in near)
    summary["call_shares"] = {"%s %s" % (LC.SHORT[r["label"]], r["year"]): {kk: r["at"][kk]["shown"] for kk in keys}
                              for r in shares}

    rec = {
        "_about": "Pair-links check (WP119, rebuild/pair_links_check.py): the gap model and the reconciliation run "
                  "again with the chip-power link, the year-to-year link and the grid-on-site link of the gap "
                  "model's draws moved together, each at a lower value, as stored and at a higher value, in every "
                  "combination that the model allows, on the model's own seed. Each number as the doc shows it "
                  "(docgen/check_call_table.py rules) and its move from the stored links (raw where the scripts keep "
                  "one, else stored), in points for a share and GW for a GW number, against the seed check's noise.",
        "model": SC.MODEL, "seed": seed,
        "stored_links": {"rho_years": ry0, "rho_cp": rcp0, "grid_onsite": go0},
        "levels": {"rho_cp": [CP_LEVELS[0], rcp0, CP_LEVELS[1]], "rho_years": [YEAR_LEVELS[0], ry0, YEAR_LEVELS[1]],
                   "grid_onsite": [GO_LEVELS[0], go0, GO_LEVELS[1]]},
        "settings": [{"key": k, "links_moved": m, "rho_years": ry, "rho_cp": rcp, "grid_onsite": hround(go, 6),
                      "k": hround(kk, 6), "link_check_twin": twins.get(k),
                      "implied_links": {n: hround(v, 6) for n, v in implied[k].items()},
                      "b28_at_cap": rho28 / ry > LC.B28_CAP} for k, ry, rcp, go, kk, m in runs],
        "skipped": skipped, "rho28": rho28,
        "reproduces_stored": {"gap_results": same_gap, "recon": same_recon},
        "reproduces_link_check": {"runs": twins, "same": same_twins, "differences": twin_diffs[:20]},
        "stores_not_from_raw": not_from_raw,
        "seed_noise_from": {"record": SEED_REC, "seeds": noise_seeds},
        "seconds_per_run": secs, "seconds_total": hround(time.time() - t0, 1),
        "summary": summary, "rows": rows,
    }
    out_dir = os.path.join(ROOT, "rebuild", "out")
    with open(os.path.join(out_dir, "pair_links_check.json"), "w", encoding="utf-8") as f:
        json.dump(rec, f, indent=1)
        f.write("\n")

    def head(key):
        if key == "stored":
            return "stored"
        s = next(r for r in runs if r[0] == key)
        part = {"cp": "cp %g" % s[2], "year": "year %g" % s[1], "go": "go %g" % hround(s[3], 6)}
        return ", ".join(part[n] for n in s[5])

    def cell(r, key):
        """A share: the shown value and the move of its raw value in points; a GW number: the shown value and the
        difference of the shown values. A move under 0.05 shows as 0.0."""
        a = r["at"][key]
        if key == "stored":
            return a["shown"]
        m = hround(a["move"], 1) if r["unit"] == "share" else a["shown_move"]
        return "%s (%s)" % (a["shown"], "0.0" if m == 0 else "%+.1f" % m)

    order = sorted(keys, key=lambda kk: (len(mv[kk]), keys.index(kk)))
    M = ["# Pair-links check (WP119)", "",
         "The gap model and the reconciliation, run again with the three links of the link check moved together: "
         "the chip-power link (cp; stored %g) at %g and %g, the year-to-year link (year; stored %g) at %g and %g, "
         "and the grid-on-site link (go; stored %g) at %g and %g, in every combination that the model allows. The "
         "grid-on-site link keeps its value when the chip-power link moves. At cp %g, no weight gives go %g, so "
         "%d runs are left out: %d runs. Every run uses the model's own seed (%d), so each run uses the same "
         "random numbers and a move is the effect of the links alone. Written by rebuild/pair_links_check.py; "
         "every value is in rebuild/out/pair_links_check.json."
         % (rcp0, CP_LEVELS[0], CP_LEVELS[1], ry0, YEAR_LEVELS[0], YEAR_LEVELS[1], go0, GO_LEVELS[0], GO_LEVELS[1],
            CP_LEVELS[1], GO_LEVELS[0], len(skipped), len(runs), seed), "",
         "- The stored links give the stored outputs: gap results %s, reconciliation %s (apart from the path it "
         "records)." % ("yes" if same_gap else "NO", "yes" if same_recon else "NO"),
         "- The %d runs that move one link as the link check did give the link check's numbers exactly: %s."
         % (len(twins), "yes" if same_twins else "NO"),
         "- Shown values that hold in every run: %d of %d numbers; %d of %d in the call table."
         % (summary["hold"], summary["numbers"], summary["call_table_hold"], summary["call_table_numbers"])]
    for m, what in (("1", "one link"), ("2", "two links"), ("3", "three links")):
        for tag, yrs in (("2026_2028", "2026-2028"), ("2029_2030", "2029-2030")):
            b = summary["largest_move_call_table_share_%s_links_%s" % (m, tag)]
            g = summary["largest_move_call_table_gw_%s_links_%s" % (m, tag)]
            M.append("- Largest move with %s moved, %s: a call-table share %.2f points (%s, %s; %s; seed noise "
                     "%.2f); a call-table GW number, as shown, %.1f GW (%s, %s; %s)."
                     % (what, yrs, hround(b["move"], 2), SC.ascii_text(b["label"]), b["year"], head(b["run"]),
                        hround(b["seed_noise"], 2), hround(g["move"], 1), g["label"], g["year"], head(g["run"])))
        o = summary["numbers_outside_seed_noise_%s_links" % m]
        M.append("- Numbers outside the seed noise with %s moved: %d in 2026-2028, %d in 2029-2030."
                 % (what, o["2026_2028"], o["2029_2030"]))
    dc = summary["direction_changes"]
    M.append("- Call-table shares that cross one half in a run: %d%s."
             % (len(dc), (" (" + "; ".join(SC.ascii_text(x) for x in dc) + ")") if dc else ""))
    M.append("- Largest move of a share with outside views weighted in, any run: %.2f points."
             % hround(summary["largest_move_reconciled_any_run"], 2))
    M.append("- Largest interaction of a 2026-2028 call-table share (a two-link move less the sum of its two "
             "one-link moves): %.2f points." % hround(summary["largest_interaction_call_share_2026_2028"], 2))
    M.append("- Stores that do not round from their raw value: %d." % len(not_from_raw))

    M += ["", "## The range of each call-table share", "",
          "Lowest and highest value over the %d runs, as the doc shows it, the raw value at two decimals, and the "
          "run that gives it." % len(runs), "",
          "| Share | Year | Stored | Lowest | Run | Highest | Run | Same side of one half |",
          "|---|---|---|---|---|---|---|---|"]
    for r in shares:
        M.append("| %s | %s | %s | %s (%.2f) | %s | %s (%.2f) | %s | %s |" % (
            LC.SHORT[r["label"]], r["year"], r["at"]["stored"]["shown"], r["lowest"]["shown"],
            hround(r["lowest"]["value"], 2), head(r["lowest"]["run"]), r["highest"]["shown"],
            hround(r["highest"]["value"], 2), head(r["highest"]["run"]), "yes" if r["direction_holds"] else "NO"))
    for title, ys in (("The 2027 and 2028 call-table shares in each run", ("2027", "2028")),
                      ("The 2029 and 2030 call-table shares in each run", ("2029", "2030"))):
        sel = [r for r in shares if r["year"] in ys]
        M += ["", "## " + title, "",
              "Chips are the limit, as the doc shows it, with the move of the share's raw value from the stored "
              "links in points (0.0: less than 0.05 points).", "",
              "| Run | Links moved | " + " | ".join("%s %s" % (LC.SHORT[r["label"]], r["year"]) for r in sel) + " |",
              "|---|---|" + "---|" * len(sel)]
        for kk in order:
            M.append("| %s | %d | %s |" % (head(kk), len(mv[kk]), " | ".join(cell(r, kk) for r in sel)))
    gws = [r for r in call if r["unit"] == "GW" and r["year"] in ("2027", "2028")]
    M += ["", "## The 2027 and 2028 call-table GW numbers in each run", "",
          "As the doc shows it, with the difference from the shown value at the stored links in GW.", "",
          "| Run | " + " | ".join("%s %s" % (r["label"].split(" (")[0].split(":")[0], r["year"]) for r in gws) + " |",
          "|---|" + "---|" * len(gws)]
    for kk in order:
        M.append("| %s | %s |" % (head(kk), " | ".join(cell(r, kk) for r in gws)))
    M += ["", "## The links each run implies", "",
          "From the model's own lines (see rebuild/link_check.md): k is the weight of the grid score's own part in "
          "the on-site score; b is the 2028 chip score's lean on the chip score, min(rho28 / year-to-year link, "
          "%g), with rho28 = %g." % (LC.B28_CAP, rho28), "",
          "| Run | Year-to-year link | Chip-power link | Grid with on-site | k | b (2028 chip) | 2028 chip with power |",
          "|---|---|---|---|---|---|---|"]
    for kk in order:
        s = next(r for r in runs if r[0] == kk)
        im = implied[kk]
        M.append("| %s | %g | %g | %.3f | %.3f | %.3f%s | %.3f |" % (
            head(kk), s[1], s[2], hround(im["grid_onsite"], 3), hround(im["k"], 3), hround(im["b28"], 3),
            " (cap)" if rho28 / s[1] > LC.B28_CAP else "", hround(im["chip28_power28"], 3)))
    M += ["", "## Every number read", "",
          "Largest move in any run with one, two and three links moved; a star marks a move larger than the seed "
          "noise. \"Read\" says whether the move is of the raw value (the script's own unrounded result) or of the "
          "stored value.", "",
          "| Group | Number | Year | Stored shows | Read | Seed noise | One link | Two links | Three links | Holds |",
          "|---|---|---|---|---|---|---|---|---|---|"]
    for r in rows:
        M.append("| %s | %s | %s | %s | %s | %.2f | %s | %s |" % (
            r["group"], r["label"], r["year"], r["at"]["stored"]["shown"], r["read"], hround(r["seed_noise"], 2),
            " | ".join("%.2f%s" % (hround(r["largest_move"][m], 2), "" if r["within_seed_noise"][m] else " *")
                       for m in ("1", "2", "3")), "yes" if r["holds"] else "no"))
    with open(os.path.join(out_dir, "pair_links_check.md"), "w", encoding="utf-8") as f:
        f.write(SC.ascii_text("\n".join(M)) + "\n")
    print("stored links reproduce stored: gap %s, recon %s; link-check runs %s (%d)"
          % (same_gap, same_recon, same_twins, len(twins)))
    print("runs %d (skipped %d); hold %d of %d (call table %d of %d); direction changes %d; stores not from raw %d; "
          "%.0f s" % (len(runs), len(skipped), summary["hold"], summary["numbers"], summary["call_table_hold"],
                      summary["call_table_numbers"], len(dc), len(not_from_raw), time.time() - t0))
    for k, v in summary["call_share_range"].items():
        print("  %-18s stored %-6s lowest %-6s (%s) highest %-6s (%s)" % (
            k, SC.ascii_text(v["stored"]), v["lowest"]["shown"], head(v["lowest"]["run"]),
            v["highest"]["shown"], head(v["highest"]["run"])))
    return 0 if (same_gap and same_recon and same_twins and not not_from_raw) else 1


if __name__ == "__main__":
    sys.exit(main())
