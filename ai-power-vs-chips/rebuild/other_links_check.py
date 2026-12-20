"""Other-links check (WP118): the links between the gap model's draws that the link check left as set.

The link check (rebuild/link_check.py, WP116) ran the gap model at other values of the chip-power link (0.3),
the year-to-year link of the chip and power scores (0.7) and the grid-on-site link (0.09). The model sets four
more links by hand (model/gap_model_v4.py):
  slow     the year-to-year link of five draws (ar1(5, 0.8, N)): the US share of chips (Z["share"]), the
           provisioning factor (Z["prov"]), the AI share of new power (Z["ai"]), the reuse of older power
           (Z["reuse"]) and the non-AI base (Z["nonai"]);
  growth   the year-to-year link of the chip growth draw (Z["g"], ar1(5, 0.5, N));
  mix      the weight of the chip score in the chip growth score of 2029 and 2030 (0.6; the growth draw takes
           sqrt(1 - 0.6^2) = 0.8, so the score keeps unit variance);
  bridge   the link of the bridge double-count draw (Z["dc"], one per run) with the mean of the 2028-2030 grid
           scores (RHO_DC, 0.4).
This check runs the gap model and the reconciliation (recon/build_recon.py, with the arguments of its README
line) again with each of them at other values, one at a time, and reads the 107 numbers of the seed check
(rebuild/seed_check.py): the call table, the P10 and P90 of its four GW rows, the other two blends and the
four worlds.

What each link can move, from the model's code [E]. Each number read is of one year. In a year the model uses
the slow draws of that year alone, and each slow draw is an AR(1) series with unit variance that no other draw
leans on. Its year-to-year link sets how its score in a year follows its score in the year before; it does not
change the spread of its score in any year or its independence from the other draws. So the slow links cannot
move the expected value of any number read: a run at another slow link only mixes the same random numbers in
another way, which is noise of the kind that the seed check measures. The growth draw enters the 2028 chip
count through its 2028 score alone (as above), and the chip counts of 2029 and 2030 as growth on the year
before; so the growth link and the mix can move 2029 and 2030 numbers (and 2028 numbers of a model case with
no 2028 chip triple, if a number read uses one). The bridge draw sets the double count of every year from
2027; its link with the grid scores sets how the double count moves with the grid, and so the spread of power
switched on.

Every run uses the model's own seed. A change of these links changes no draw and no order of draws, so each
run uses the same random numbers. The first run keeps every link as stored. It must give
model/results/gap_results_v4.json exactly, and recon/out/recon.json apart from the path of the gap results that
the reconciliation records as its basis; if it does not, the check stops (exit 1).

The check does not change the model. It writes a copy of the model into <work_dir> with the seed check's four
lines changed and the eight lines of these links set from outside (the five slow draws, the growth draw, the
mix and RHO_DC), and it asserts that each of those lines occurs once.

A move is a value at the other link less the value at the stored links: in points for a share and in GW for a
GW number, read raw where the scripts keep a raw value (as in the seed check). The seed noise of a number is the
largest distance of a seed's value from ours in the seed check's record (rebuild/out/seed_check.json, ten other
seeds), read in the same way; a move "within the seed noise" is no larger than that (with 1e-9 for float
noise). "Direction" asks whether a share of the call table stays on the same side of one half in every run.

Usage (from ai-power-vs-chips/):
    python3 -I rebuild/other_links_check.py <work_dir> [--jobs N]
A run takes about 90 s; --jobs runs that many at once (default 1). Nine runs: about 8 minutes with --jobs 2.
Writes rebuild/out/other_links_check.json and rebuild/out/other_links_check.md; the runs and their logs stay in
<work_dir>.
"""
import importlib.util
import json
import math
import os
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


SC = _load("seed_check", "rebuild/seed_check.py")     # the patch, the reconciliation line and the numbers read
SEED_REC = "rebuild/out/seed_check.json"
SLOW_DRAWS = ["share", "prov", "ai", "reuse", "nonai"]
SLOW_LINES = ['Z["%s"] = ar1(5, 0.8, N)' % d for d in SLOW_DRAWS]
SLOW_NEW = 'Z["%s"] = ar1(5, float(__import__("sys").argv[3]), N)'
G_LINE = 'Z["g"] = ar1(5, 0.5, N)'
G_NEW = 'Z["g"] = ar1(5, float(__import__("sys").argv[4]), N)'
DC_LINE = "RHO_DC = 0.4"
DC_NEW = 'RHO_DC = float(__import__("sys").argv[5])'
MIX_LINE = 'cg[:, t] = cg[:, t - 1] * two_piece(0.6 * Z["chip"][:, t] + 0.8 * Z["g"][:, t], m, lo, hi)'
MIX_NEW = ('_MIX = float(__import__("sys").argv[6]); cg[:, t] = cg[:, t - 1] * two_piece(_MIX * Z["chip"][:, t] '
           '+ math.sqrt(1 - _MIX**2) * Z["g"][:, t], m, lo, hi)')
STORED = {"slow": 0.8, "growth": 0.5, "bridge": 0.4, "mix": 0.6}
assert math.sqrt(1 - STORED["mix"] ** 2) == 0.8     # the stored mix line, exactly
VALUES = {"slow": [0.5, 0.95],      # five draws that change less (0.5) or more (0.95) slowly from year to year
          "growth": [0.2, 0.8],     # the chip growth draw: less or more carry from one year's growth to the next
          "mix": [0.3, 0.9],        # less or more of the chip score in the 2029-2030 growth score
          "bridge": [0.0, 0.8]}     # the double count does not follow the grid, or follows it closely
FAMILIES = [("slow", "year-to-year link of the five slow draws"), ("growth", "year-to-year link of the growth draw"),
            ("mix", "chip score's weight in the 2029-2030 growth score"),
            ("bridge", "bridge double-count link with the grid")]
CALL_SHARES = ["Chips are the limit: base model",
               "Chips are the limit: the model\u2019s own weights (70% base, 30% government pace)",
               "Chips are the limit: outside views weighted in"]
SHORT = {CALL_SHARES[0]: "base", CALL_SHARES[1]: "own weights", CALL_SHARES[2]: "reconciled"}
TOL = 1e-9


def patched_model(work):
    """The seed check's copy of the model, with the other links also set from outside; returns (path, seed)."""
    path_seed, seed = SC.patched_model(work)
    src = open(path_seed, encoding="utf-8").read()
    for line in SLOW_LINES + [G_LINE, DC_LINE, MIX_LINE]:
        assert src.count(line) == 1, "this line is not in the model exactly once: " + line
    assert src.count("ar1(5, 0.8, N)") == len(SLOW_LINES), "the model has another draw with a year-to-year link of 0.8"
    assert src.count("ar1(5, 0.5, N)") == 1, "the model has another draw with a year-to-year link of 0.5"
    assert src.count("RHO_DC") == 4, "RHO_DC is used in other places than its line, the bridge draw (twice) and the record"
    assert src.count('Z["g"]') == 3, "the growth draw is used in other places than its line and the two chip lines"
    assert "_MIX" not in src
    for d, line in zip(SLOW_DRAWS, SLOW_LINES):
        src = src.replace(line, SLOW_NEW % d)
    src = src.replace(G_LINE, G_NEW).replace(DC_LINE, DC_NEW).replace(MIX_LINE, MIX_NEW)
    path = os.path.join(work, "gap_other_links.py")
    with open(path, "w", encoding="utf-8") as f:
        f.write(src)
    return path, seed


def run_setting(key, links, model_copy, seed, work, rargs):
    t0 = time.time()
    gap = os.path.join(work, "gap_%s.json" % key)
    rec = os.path.join(work, "recon_%s.json" % key)
    argv = [repr(float(links[k])) for k in ("slow", "growth", "bridge", "mix")]
    with open(os.path.join(work, "gap_%s.log" % key), "w") as log:
        p = subprocess.run([sys.executable, "-I", model_copy, str(seed), gap] + argv,
                           cwd=work, stdout=log, stderr=subprocess.STDOUT, timeout=1800)
    if p.returncode:
        return key, "the gap model exited %d" % p.returncode, time.time() - t0
    args = [gap if a == SC.GAP_OUT else a for a in rargs[:-2]] + [rec, os.path.join(work, "scorecard_%s.md" % key)]
    with open(os.path.join(work, "recon_%s.log" % key), "w") as log:
        p = subprocess.run([sys.executable, "-I", "recon/build_recon.py"] + args, cwd=ROOT,
                           stdout=log, stderr=subprocess.STDOUT, timeout=900)
    if p.returncode:
        return key, "the reconciliation exited %d" % p.returncode, time.time() - t0
    return key, None, time.time() - t0


def seed_noise():
    """The seed check's noise per number: the largest distance of a seed's value from ours (raw if the record has
    one, else stored), in points for a share and in GW for a GW number; and the seeds' shown values."""
    rec = json.load(open(os.path.join(ROOT, SEED_REC), encoding="utf-8"))
    out = {}
    for r in rec["rows"]:
        scale = 100.0 if r["unit"] == "share" else 1.0

        def v(x):
            return x["raw"] if x.get("raw") is not None else x["store"]
        o = v(r["ours"])
        out["%s | %s | %s" % (r["group"], r["label"], r["year"])] = {
            "noise": hround(max(abs(v(x) - o) for x in r["seeds"].values()) * scale, 6),
            "shown": sorted({x["shown"] for x in r["seeds"].values()} | {r["ours"]["shown"]})}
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
    if os.path.commonpath([work, ROOT]) == ROOT:
        sys.exit("<work_dir> must be outside this folder")
    os.makedirs(work, exist_ok=True)
    model_copy, seed = patched_model(work)
    # (key, links, family, what)
    settings = [("stored", dict(STORED), "stored", "every link as stored")]
    for fam, what in FAMILIES:
        for v in VALUES[fam]:
            links = dict(STORED)
            links[fam] = v
            settings.append(("%s_%g" % (fam, v), links, fam, "%s %g (stored %g)" % (what, v, STORED[fam])))
    rargs = SC.recon_args()
    noise, noise_seeds = seed_noise()
    t0 = time.time()
    with ThreadPoolExecutor(max_workers=max(1, jobs)) as ex:
        runs = list(ex.map(lambda s: run_setting(s[0], s[1], model_copy, seed, work, rargs), settings))
    secs = {k: hround(dt, 1) for k, _, dt in runs}
    failed = [(k, why) for k, why, _ in runs if why]
    assert not failed, "runs failed: %s (see the logs in %s)" % (failed, work)

    stored_g = json.load(open(os.path.join(ROOT, SC.GAP_OUT)))
    stored_r = json.load(open(os.path.join(ROOT, SC.RECON_OUT)))
    own_g = json.load(open(os.path.join(work, "gap_stored.json")))
    own_r = json.load(open(os.path.join(work, "recon_stored.json")))
    own_r["basis"]["gap_results"] = stored_r["basis"]["gap_results"]
    same_gap, same_recon = own_g == stored_g, own_r == stored_r

    per = {}
    not_from_raw = []
    for key, _, _, _ in settings:
        g = json.load(open(os.path.join(work, "gap_%s.json" % key)))
        rc = json.load(open(os.path.join(work, "recon_%s.json" % key)))
        per[key] = SC.numbers(g, rc)
        for k, (_, _, _, unit, store, raw) in per[key].items():
            if raw is not None and hround(raw, 3 if unit == "share" else 1) != store:
                not_from_raw.append("%s %s: store %s, raw %s" % (key, k, store, raw))
    assert set(per["stored"]) == set(noise), "the seed check's record reads other numbers: run it again"

    def val(n):
        return n[5] if n[5] is not None else n[4]

    others = [s for s in settings if s[0] != "stored"]
    rows = []
    for k, (group, label, y, unit, store, raw) in per["stored"].items():
        scale = 100.0 if unit == "share" else 1.0
        v0 = val(per["stored"][k])
        at = {}
        for key, links, fam, _ in settings:
            n = per[key][k]
            at[key] = {"store": n[4], "raw": n[5], "shown": SC.shown(unit, n[4]),
                       "move": hround((val(n) - v0) * scale, 6)}
        largest = {}
        for fam, _ in FAMILIES:
            largest[fam] = hround(max(abs(at[s[0]]["move"]) for s in others if s[2] == fam), 6)
        row = {"group": group, "label": label, "year": y, "unit": unit, "read": "raw" if raw is not None else "stored",
               "move_unit": "points" if unit == "share" else "GW", "at": at, "largest_move": largest,
               "seed_noise": noise[k]["noise"], "seed_shown": noise[k]["shown"],
               "within_seed_noise": {fam: largest[fam] <= noise[k]["noise"] + TOL for fam, _ in FAMILIES},
               "holds": all(at[s[0]]["shown"] == at["stored"]["shown"] for s in others),
               "shown_in_seed_range": all(at[s[0]]["shown"] in noise[k]["shown"] for s in others)}
        if unit == "share":
            sides = {val(per[s[0]][k]) > 0.5 for s in settings}
            row["direction_holds"] = len(sides) == 1
        rows.append(row)

    call = [r for r in rows if r["group"] == "call table"]
    shares = [r for r in call if r["unit"] == "share"]

    def biggest(sel, fam):
        r = max((x for x in rows if sel(x)), key=lambda x: x["largest_move"][fam])
        return {"move": r["largest_move"][fam], "unit": r["move_unit"], "label": r["label"], "year": r["year"],
                "group": r["group"], "seed_noise": r["seed_noise"]}

    summary = {"runs": len(settings), "numbers": len(rows), "hold": sum(r["holds"] for r in rows),
               "call_table_numbers": len(call), "call_table_hold": sum(r["holds"] for r in call),
               "direction_changes": ["%s | %s" % (r["label"], r["year"]) for r in shares if not r["direction_holds"]]}
    for fam, _ in FAMILIES:
        outside = [r for r in rows if not r["within_seed_noise"][fam]]
        summary[fam] = {
            "largest_move_call_table_share": biggest(lambda x: x in shares, fam),
            "largest_move_call_table_gw": biggest(lambda x: x in call and x["unit"] == "GW", fam),
            "largest_move_any": biggest(lambda x: True, fam),
            "numbers_outside_seed_noise": len(outside),
            "call_table_outside_seed_noise": ["%s | %s" % (r["label"], r["year"]) for r in outside if r in call],
            "years_outside_seed_noise": sorted({r["year"] for r in outside}),
            "shown_outside_seed_range": ["%s | %s | %s" % (r["group"], r["label"], r["year"]) for r in rows
                                         if any(r["at"][s[0]]["shown"] not in r["seed_shown"]
                                                for s in others if s[2] == fam)]}
    summary["call_shares"] = {SHORT[r["label"]] + " " + r["year"]: {s[0]: r["at"][s[0]]["shown"] for s in settings}
                              for r in shares}
    rec = {
        "_about": "Other-links check (WP118, rebuild/other_links_check.py): the gap model and the reconciliation run "
                  "again with other values of the model's links that the link check (WP116) left as set: the "
                  "year-to-year link of the five slow draws (0.8), of the growth draw (0.5), the chip score's weight "
                  "in the 2029-2030 growth score (0.6) and the bridge double-count link with the grid (0.4), one at "
                  "a time, on the model's own seed. Each number as the doc shows it and its move from the stored "
                  "links (raw where the scripts keep one, else stored), against the seed check's noise for the same "
                  "number.",
        "model": SC.MODEL, "seed": seed, "stored_links": STORED, "values": VALUES,
        "families": {fam: what for fam, what in FAMILIES},
        "settings": [{"key": k, "family": fam, "links": links, "what": w} for k, links, fam, w in settings],
        "seed_noise_from": {"record": SEED_REC, "seeds": noise_seeds},
        "reproduces_stored": {"gap_results": same_gap, "recon": same_recon},
        "stores_not_from_raw": not_from_raw,
        "seconds_per_run": secs, "seconds_total": hround(time.time() - t0, 1),
        "summary": summary, "rows": rows,
    }
    out_dir = os.path.join(ROOT, "rebuild", "out")
    with open(os.path.join(out_dir, "other_links_check.json"), "w", encoding="utf-8") as f:
        json.dump(rec, f, indent=1)
        f.write("\n")

    def head(s):
        return "stored" if s[0] == "stored" else "%s %g" % (s[2], s[1][s[2]])

    M = ["# Other-links check (WP118)", "",
         "The gap model and the reconciliation, run again with other values of the links between the gap model's "
         "draws that the link check (WP116) left as set, one link at a time: the year-to-year link of the five "
         "slow draws (US share, provisioning, AI share, reuse, non-AI base; stored %g) at %s; the year-to-year "
         "link of the chip growth draw (stored %g) at %s; the chip score's weight in the 2029-2030 growth score "
         "(stored %g) at %s; and the link of the bridge double-count draw with the grid (stored %g) at %s. Every "
         "run uses the model's own seed (%d). Written by rebuild/other_links_check.py; every value is in "
         "rebuild/out/other_links_check.json. A move is compared with the seed check's noise for the same number "
         "(the largest distance of a seed's value from ours, %d seeds)."
         % (STORED["slow"], " and ".join("%g" % v for v in VALUES["slow"]), STORED["growth"],
            " and ".join("%g" % v for v in VALUES["growth"]), STORED["mix"],
            " and ".join("%g" % v for v in VALUES["mix"]), STORED["bridge"],
            " and ".join("%g" % v for v in VALUES["bridge"]), seed, len(noise_seeds)), "",
         "- The stored links give the stored outputs: gap results %s, reconciliation %s (apart from the path it "
         "records)." % ("yes" if same_gap else "NO", "yes" if same_recon else "NO"),
         "- Shown values that hold in every run: %d of %d numbers; %d of %d in the call table."
         % (summary["hold"], summary["numbers"], summary["call_table_hold"], summary["call_table_numbers"])]
    for fam, what in FAMILIES:
        s = summary[fam]
        b, g = s["largest_move_call_table_share"], s["largest_move_call_table_gw"]
        M.append("- %s: largest move of a call-table share %.2f points (%s, %s; seed noise %.2f); of a call-table "
                 "GW number %.2f GW (%s, %s; seed noise %.2f); numbers outside the seed noise %d of %d%s."
                 % (what[0].upper() + what[1:], hround(b["move"], 2), SC.ascii_text(b["label"]), b["year"],
                    hround(b["seed_noise"], 2), hround(g["move"], 2), g["label"], g["year"],
                    hround(g["seed_noise"], 2), s["numbers_outside_seed_noise"], len(rows),
                    (" (years %s)" % ", ".join(s["years_outside_seed_noise"])) if s["years_outside_seed_noise"]
                    else ""))
    dc = summary["direction_changes"]
    M.append("- Call-table shares that cross one half in a run: %d%s."
             % (len(dc), (" (" + "; ".join(SC.ascii_text(x) for x in dc) + ")") if dc else ""))
    M.append("- Stores that do not round from their raw value: %d." % len(not_from_raw))

    ks = [s[0] for s in settings]
    sett = {s[0]: s for s in settings}
    M += ["", "## The call-table shares", "",
          "Chips are the limit, as the doc shows it, with the move from the stored links in points.", "",
          "| Share | Year | Seed noise | " + " | ".join(head(sett[k]) for k in ks) + " |",
          "|---|---|---|" + "---|" * len(ks)]
    for r in shares:
        cells = [r["at"][k]["shown"] if k == "stored" else "%s (%+.2f)" % (r["at"][k]["shown"], hround(r["at"][k]["move"], 2))
                 for k in ks]
        M.append("| %s | %s | %.2f | %s |" % (SHORT[r["label"]], r["year"], hround(r["seed_noise"], 2), " | ".join(cells)))
    M += ["", "## The call-table GW numbers", "", "As the doc shows it, with the move from the stored links in GW.", "",
          "| Number | Year | Seed noise | " + " | ".join(head(sett[k]) for k in ks) + " |",
          "|---|---|---|" + "---|" * len(ks)]
    for r in call:
        if r["unit"] != "GW":
            continue
        cells = [r["at"][k]["shown"] if k == "stored" else "%s (%+.2f)" % (r["at"][k]["shown"], hround(r["at"][k]["move"], 2))
                 for k in ks]
        M.append("| %s | %s | %.2f | %s |" % (r["label"], r["year"], hround(r["seed_noise"], 2), " | ".join(cells)))
    M += ["", "## Every number read", "",
          "Largest move in either run of each family, against the seed noise; \"read\" says whether the move is of "
          "the raw value or of the stored value. A star marks a move outside the seed noise.", "",
          "| Group | Number | Year | Stored shows | Read | Seed noise | " + " | ".join(f for f, _ in FAMILIES)
          + " | Holds |", "|---|---|---|---|---|---|" + "---|" * len(FAMILIES) + "---|"]
    for r in rows:
        M.append("| %s | %s | %s | %s | %s | %.2f %s | %s | %s |" % (
            r["group"], r["label"], r["year"], r["at"]["stored"]["shown"], r["read"], hround(r["seed_noise"], 2),
            r["move_unit"],
            " | ".join("%.2f%s" % (hround(r["largest_move"][f], 2), "" if r["within_seed_noise"][f] else " *")
                       for f, _ in FAMILIES), "yes" if r["holds"] else "no"))
    with open(os.path.join(out_dir, "other_links_check.md"), "w", encoding="utf-8") as f:
        f.write(SC.ascii_text("\n".join(M)) + "\n")
    print("stored links reproduce stored: gap %s, recon %s" % (same_gap, same_recon))
    print("hold %d of %d (call table %d of %d); direction changes %d; stores not from raw %d; %.0f s"
          % (summary["hold"], summary["numbers"], summary["call_table_hold"], summary["call_table_numbers"],
             len(dc), len(not_from_raw), time.time() - t0))
    for fam, _ in FAMILIES:
        s = summary[fam]
        print("  %-7s outside seed noise %d (years %s); call table %s" % (
            fam, s["numbers_outside_seed_noise"], ",".join(s["years_outside_seed_noise"]),
            "; ".join(SC.ascii_text(x) for x in s["call_table_outside_seed_noise"]) or "none"))
    for k, v in summary["call_shares"].items():
        print("  %-18s %s" % (k, "  ".join("%s=%s" % (kk, SC.ascii_text(vv)) for kk, vv in v.items())))
    return 0 if (same_gap and same_recon and not not_from_raw) else 1


if __name__ == "__main__":
    sys.exit(main())
