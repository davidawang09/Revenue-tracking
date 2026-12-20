"""Link check (WP116): how much the call rests on the links between the gap model's draws.

The gap model (model/gap_model_v4.py) draws its chip and power shocks as normal scores with two links set by
hand: the chip-power link (RHO_CP, 0.3: hyperscalers plan chips and power together) and the year-to-year link
(RHO_YEARS, 0.7: a shock carries into the next year). The grid score and the on-site score both lean on the chip
score with the chip-power link, so they correlate with each other at its square (0.09) and through nothing else:
the grid-on-site link. This check runs the gap model and the reconciliation (recon/build_recon.py, with the
arguments of its README line) again with other values of each link, one link at a time, and reads the same
numbers as the seed check (rebuild/seed_check.py): the call table, the P10 and P90 of the four GW rows, the
other two blends of the reconciliation and the four worlds. Four families of runs:
  chip-power   the chip-power link at other values; the grid-on-site link follows at its square;
  year         the year-to-year link at other values;
  grid-onsite  the grid-on-site link at other values, the chip-power link as stored;
  held         the chip-power link at other values with the grid-on-site link held at its stored value, to
               split the two effects of the chip-power link (it links chips with power, and grid with on-site).

To set the grid-on-site link without a new draw, the on-site score's own part becomes
k x the grid score's own part + sqrt(1 - k^2) x its own draw, with k = (link - cp^2) / (1 - cp^2). Both parts
are AR(1) series with the same year-to-year link and unit variance, so the sum is one too. At k = 0 this is
the stored line exactly.

Every run uses the model's own seed. A change of any link changes no draw and no order of draws (each year's
score still takes its own standard normal draws), so each run uses the same random numbers, and a move is the
effect of the link alone, not noise from the draws (rebuild/out/seed_check.md gives that noise). The first
run keeps every link as stored. It must give model/results/gap_results_v4.json exactly, and
recon/out/recon.json apart from the path of the gap results that the reconciliation records as its basis;
if it does not, the check stops (exit 1).

The check does not change the model. It writes a copy of the model into <work_dir> with the seed check's
four lines changed (the folder of lib/, the seed, the folder the model reads its inputs from and the file it
writes), the line of the two links and the lines of the grid and on-site scores, and it asserts that each of
those lines occurs once.

The links also set two links of the 2028 chip score, by the model's own lines. The 2028 chip score is
b x the chip score + sqrt(1 - b^2) x a score of its own, with b = min(rho28 / year-to-year link, 0.99) and
rho28 the 2027-2028 chip link of model/results/chip_inputs_v4.json, so that its link to the 2027 chip score
stays at rho28 unless b is at its cap. Thus the year-to-year link also sets the 2028 chip score's link to the
power scores (b x the chip-power link). The check asserts the line of b and records these links per run.

A move is a value at the other link less the value at the stored links: in points for a share and in GW for
a GW number, read raw where the scripts keep a raw value (as in the seed check). "Direction" asks whether a
share of the call table stays on the same side of one half (chips the limit in more or in fewer than half of
the runs) in every run.

Usage (from ai-power-vs-chips/):
    python3 -I rebuild/link_check.py <work_dir> [--jobs N]
A run takes about 90 s; --jobs runs that many at once (default 1). Thirteen runs: about 12 minutes with
--jobs 2. Writes rebuild/out/link_check.json and rebuild/out/link_check.md; the runs and their logs stay in
<work_dir>.
"""
import importlib.util
import json
import math
import os
import re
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
RHO_RE = re.compile(r"^RHO_YEARS, RHO_CP = ([0-9.]+), ([0-9.]+)$", re.M)
RHO_NEW = 'RHO_YEARS, RHO_CP = float(__import__("sys").argv[3]), float(__import__("sys").argv[4])'
POW_LINE = 'Z["pow"] = RHO_CP * Z["chip"] + math.sqrt(1 - RHO_CP**2) * ar1(5, RHO_YEARS, N)'
BTM_LINE = 'Z["btm"] = RHO_CP * Z["chip"] + math.sqrt(1 - RHO_CP**2) * ar1(5, RHO_YEARS, N)'
POW_NEW = '_E_POW = ar1(5, RHO_YEARS, N); Z["pow"] = RHO_CP * Z["chip"] + math.sqrt(1 - RHO_CP**2) * _E_POW'
BTM_NEW = ('_K_GO = float(__import__("sys").argv[5]); Z["btm"] = RHO_CP * Z["chip"] + math.sqrt(1 - RHO_CP**2) '
           '* (_K_GO * _E_POW + math.sqrt(1 - _K_GO**2) * ar1(5, RHO_YEARS, N))')
B28_LINE = 'b = min(p["rho28"] / RHO_YEARS, 0.99)'   # the 2028 chip score's lean on the chip score
B28_CAP = 0.99
CHIP_INPUTS = "model/results/chip_inputs_v4.json"     # rho_chip27_chip28: the 2027-2028 chip link (rho28)
CP_VALUES = [0.0, 0.15, 0.5, 0.7]       # the chip-power link: none, half, and two stronger links
YEAR_VALUES = [0.5, 0.9]                # the year-to-year link: weaker and stronger
GO_VALUES = [-0.3, 0.0, 0.3, 0.6]       # the grid-on-site link: on-site fills in when the grid is slow (-0.3),
                                        # none, and the same buyers drive both (0.3, 0.6)
HELD_CP = [0.5, 0.7]                    # the chip-power link with the grid-on-site link held as stored
FAMILIES = [("chip-power", "chip-power link"), ("year", "year-to-year link"),
            ("grid-onsite", "grid-on-site link"), ("held", "chip-power link, grid-on-site link held")]
CALL_SHARES = ["Chips are the limit: base model",
               "Chips are the limit: the model\u2019s own weights (70% base, 30% government pace)",
               "Chips are the limit: outside views weighted in"]
SHORT = {CALL_SHARES[0]: "base", CALL_SHARES[1]: "own weights", CALL_SHARES[2]: "reconciled"}
POWER_ON = "Power switched on (grid plus on-site load)"
GAP = "Gap: chips minus usable power"


def patched_model(work):
    """The seed check's copy of the model, with the links also set from outside; returns (path, seed, links)."""
    path_seed, seed = SC.patched_model(work)
    src = open(path_seed, encoding="utf-8").read()
    found = RHO_RE.findall(src)
    assert len(found) == 1, "the model must set its two links on one line"
    uses = [ln for ln in src.split("\n") if "RHO_CP" in ln and not RHO_RE.match(ln)]
    assert uses == [POW_LINE, BTM_LINE], "the chip-power link is used in other places than the two power scores"
    assert src.count(B28_LINE) == 1 and src.count("RHO_YEARS") == 5, \
        "the year-to-year link is used in other places than the chip, power and on-site scores and the 2028 lean"
    assert src.count("_E_POW") == 0 and src.count("_K_GO") == 0
    src = RHO_RE.sub(RHO_NEW, src).replace(POW_LINE, POW_NEW).replace(BTM_LINE, BTM_NEW)
    path = os.path.join(work, "gap_link.py")
    with open(path, "w", encoding="utf-8") as f:
        f.write(src)
    return path, seed, (float(found[0][0]), float(found[0][1]))


def k_for(link, rcp):
    """The weight k on the grid score's own part that gives a grid-on-site link of `link` at chip-power link rcp."""
    k = (link - rcp * rcp) / (1 - rcp * rcp)
    assert -1 <= k <= 1, "no k gives a grid-on-site link of %g at a chip-power link of %g" % (link, rcp)
    return k


def implied_links(ry, rcp, k, rho28):
    """The links a run implies, unrounded (see the module text): grid with on-site power, the 2028 chip score's
    lean b, its link to the 2027 chip score and its link to the 2028 power scores."""
    b = min(rho28 / ry, B28_CAP)
    return {"grid_onsite": rcp * rcp + (1 - rcp * rcp) * k, "k": k, "b28": b, "chip27_chip28": b * ry,
            "chip28_power28": b * rcp}


def run_setting(key, ry, rcp, k, model_copy, seed, work, rargs):
    t0 = time.time()
    gap = os.path.join(work, "gap_%s.json" % key)
    rec = os.path.join(work, "recon_%s.json" % key)
    with open(os.path.join(work, "gap_%s.log" % key), "w") as log:
        p = subprocess.run([sys.executable, "-I", model_copy, str(seed), gap, repr(ry), repr(rcp), repr(k)],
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


def main():
    args = sys.argv[1:]
    if not args:
        sys.exit(__doc__)
    work, jobs = os.path.abspath(args[0]), 1
    if len(args) == 3 and args[1] == "--jobs":
        jobs = int(args[2])
    elif len(args) != 1:
        sys.exit(__doc__)
    os.makedirs(work, exist_ok=True)
    model_copy, seed, (ry0, rcp0) = patched_model(work)
    go0 = rcp0 * rcp0
    # (key, year-to-year link, chip-power link, k, family, what)
    settings = [("stored", ry0, rcp0, 0.0, "stored", "every link as stored")]
    settings += [("cp_%g" % v, ry0, v, 0.0, "chip-power", "chip-power link %g" % v) for v in CP_VALUES if v != rcp0]
    settings += [("year_%g" % v, v, rcp0, 0.0, "year", "year-to-year link %g" % v) for v in YEAR_VALUES if v != ry0]
    settings += [("go_%g" % c, ry0, rcp0, k_for(c, rcp0), "grid-onsite", "grid-on-site link %g" % c)
                 for c in GO_VALUES if abs(c - go0) > 1e-12]
    settings += [("held_%g" % v, ry0, v, k_for(go0, v), "held",
                  "chip-power link %g, grid-on-site link held at %g" % (v, go0)) for v in HELD_CP if v != rcp0]
    rargs = SC.recon_args()
    rho28 = json.load(open(os.path.join(ROOT, CHIP_INPUTS)))["rho_chip27_chip28"]
    implied = {s[0]: implied_links(s[1], s[2], s[3], rho28) for s in settings}
    t0 = time.time()
    with ThreadPoolExecutor(max_workers=max(1, jobs)) as ex:
        runs = list(ex.map(lambda s: run_setting(s[0], s[1], s[2], s[3], model_copy, seed, work, rargs), settings))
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
    for s in settings:
        key = s[0]
        g = json.load(open(os.path.join(work, "gap_%s.json" % key)))
        rc = json.load(open(os.path.join(work, "recon_%s.json" % key)))
        per[key] = SC.numbers(g, rc)
        for k, (_, _, _, unit, store, raw) in per[key].items():
            if raw is not None and hround(raw, 3 if unit == "share" else 1) != store:
                not_from_raw.append("%s %s: store %s, raw %s" % (key, k, store, raw))

    def val(n):
        return n[5] if n[5] is not None else n[4]

    others = [s for s in settings if s[0] != "stored"]
    keys = [s[0] for s in settings]
    rows = []
    for k, (group, label, y, unit, store, raw) in per["stored"].items():
        scale = 100.0 if unit == "share" else 1.0
        v0 = val(per["stored"][k])
        at = {}
        for key, ry, rcp, kk, fam, _ in settings:
            n = per[key][k]
            at[key] = {"rho_years": ry, "rho_cp": rcp, "k": kk, "store": n[4], "raw": n[5],
                       "shown": SC.shown(unit, n[4]), "move": hround((val(n) - v0) * scale, 6)}
        largest = {}
        for fam, _ in FAMILIES:
            ms = [at[s[0]]["move"] for s in others if s[4] == fam]
            largest[fam] = hround(max(abs(m) for m in ms), 6) if ms else 0.0
        row = {"group": group, "label": label, "year": y, "unit": unit, "read": "raw" if raw is not None else "stored",
               "move_unit": "points" if unit == "share" else "GW", "at": at,
               "holds": all(at[s[0]]["shown"] == at["stored"]["shown"] for s in others),
               "largest_move_chip_power": largest["chip-power"], "largest_move_year": largest["year"],
               "largest_move_grid_onsite": largest["grid-onsite"], "largest_move_held": largest["held"]}
        if unit == "share":
            sides = {val(per[s[0]][k]) > 0.5 for s in settings}
            row["direction_holds"] = len(sides) == 1
            row["lowest"] = hround(min(val(per[s[0]][k]) for s in settings), 6)
            row["highest"] = hround(max(val(per[s[0]][k]) for s in settings), 6)
        rows.append(row)

    FIELD = {"chip-power": "largest_move_chip_power", "year": "largest_move_year",
             "grid-onsite": "largest_move_grid_onsite", "held": "largest_move_held"}

    def biggest(sel, which):
        r = max((x for x in rows if sel(x)), key=lambda x: x[which])
        return {"move": r[which], "unit": r["move_unit"], "label": r["label"], "year": r["year"]}

    call = [r for r in rows if r["group"] == "call table"]
    shares = [r for r in call if r["unit"] == "share"]

    def raw_of(key, r):
        return val(per[key]["call table | %s | %s" % (r["label"], r["year"])])

    def shown_range(r, fams=None):
        """The shown values at the lowest and the highest raw value over the runs of these families (all, if None),
        the stored run included."""
        ks = [s[0] for s in settings if fams is None or s[4] in fams or s[0] == "stored"]
        lo = min(ks, key=lambda k: raw_of(k, r))
        hi = max(ks, key=lambda k: raw_of(k, r))
        return [r["at"][lo]["shown"], r["at"][hi]["shown"]]

    def num(label, y, k):
        return per[k]["call table | %s | %s" % (label, y)]

    def width(label, y, k):
        """P90 less P10 of a GW row, from the shown (stored) values."""
        return hround(per[k]["ranges | %s, P90 | %s" % (label, y)][4] - per[k]["ranges | %s, P10 | %s" % (label, y)][4], 1)

    rec_rows = [r for r in shares if r["label"] == CALL_SHARES[2]]
    summary = {
        "largest_move_reconciled_any_link": max(max(r[f] for f in FIELD.values()) for r in rec_rows),
        "call_share_shown_range": {SHORT[r["label"]] + " " + r["year"]: shown_range(r) for r in shares},
        "call_share_shown_range_by_family": {fam: {SHORT[r["label"]] + " " + r["year"]: shown_range(r, [fam])
                                                   for r in shares} for fam, _ in FAMILIES},
        "p10_p90_width_gw": {y: {lab: {k: width(lab, y, k) for k in keys} for lab in (POWER_ON, GAP)}
                             for y in ("2027", "2028")},
        "numbers": len(rows), "hold": sum(r["holds"] for r in rows),
        "call_table_numbers": len(call), "call_table_hold": sum(r["holds"] for r in call),
        "direction_changes": ["%s | %s" % (r["label"], r["year"]) for r in shares if not r["direction_holds"]],
        "call_shares": {SHORT[r["label"]] + " " + r["year"]: {s[0]: r["at"][s[0]]["shown"] for s in settings}
                        for r in shares},
        "call_share_raw": {SHORT[r["label"]] + " " + r["year"]: {s[0]: raw_of(s[0], r) for s in settings}
                           for r in shares},
    }
    for fam, _ in FAMILIES:
        f = fam.replace("-", "_")
        summary["largest_move_call_table_share_" + f] = biggest(lambda x: x in shares, FIELD[fam])
        summary["largest_move_call_table_gw_" + f] = biggest(lambda x: x in call and x["unit"] == "GW", FIELD[fam])
    rec = {
        "_about": "Link check (WP116, rebuild/link_check.py): the gap model and the reconciliation run again with "
                  "other values of the chip-power link (RHO_CP), the year-to-year link (RHO_YEARS) and the "
                  "grid-on-site link of the gap model's draws, one link at a time, on the model's own seed, and with "
                  "the chip-power link at other values while the grid-on-site link is held. Each number as the doc "
                  "shows it (docgen/check_call_table.py rules) and its move from the stored links (raw where the "
                  "scripts keep one, else stored), in points for a share and GW for a GW number.",
        "model": SC.MODEL, "seed": seed, "stored_links": {"rho_years": ry0, "rho_cp": rcp0, "grid_onsite": go0},
        "families": {fam: what for fam, what in FAMILIES},
        "settings": [{"key": k, "family": fam, "rho_years": ry, "rho_cp": rcp, "k": hround(kk, 6), "what": w,
                      "implied_links": {n: hround(v, 6) for n, v in implied[k].items()},
                      "b28_at_cap": rho28 / ry > B28_CAP} for k, ry, rcp, kk, fam, w in settings],
        "rho28": rho28,
        "reproduces_stored": {"gap_results": same_gap, "recon": same_recon},
        "stores_not_from_raw": not_from_raw,
        "seconds_per_run": secs, "seconds_total": hround(time.time() - t0, 1),
        "summary": summary, "rows": rows,
    }
    out_dir = os.path.join(ROOT, "rebuild", "out")
    with open(os.path.join(out_dir, "link_check.json"), "w", encoding="utf-8") as f:
        json.dump(rec, f, indent=1)
        f.write("\n")

    def head(s):
        key, ry, rcp, kk, fam, _ = s
        return {"stored": "stored", "chip-power": "cp %g" % rcp, "year": "year %g" % ry,
                "grid-onsite": "go %g" % hround(implied[key]["grid_onsite"], 6),
                "held": "cp %g, go held" % rcp}[fam]

    def pct1(x):
        return "%.1f%%" % hround(100 * x, 1)

    M = ["# Link check (WP116)", "",
         "The gap model and the reconciliation, run again with other values of the links between the gap model's "
         "draws, one link at a time: the chip-power link (stored %g) at %s; the year-to-year link (stored %g) at "
         "%s; and the grid-on-site link (stored %g, through the chip draw alone) at %s. Two more runs set the "
         "chip-power link at %s with the grid-on-site link held at %g, to split its two effects. Every run uses "
         "the model's own seed (%d), so each run uses the same random numbers and a move is the effect of the "
         "link alone. Written by rebuild/link_check.py; every value is in rebuild/out/link_check.json. Column "
         "keys: cp = chip-power link, year = year-to-year link, go = grid-on-site link."
         % (rcp0, ", ".join("%g" % s[2] for s in others if s[4] == "chip-power"), ry0,
            ", ".join("%g" % s[1] for s in others if s[4] == "year"), go0,
            ", ".join("%g" % hround(implied[s[0]]["grid_onsite"], 6) for s in others if s[4] == "grid-onsite"),
            " and ".join("%g" % s[2] for s in others if s[4] == "held"), go0, seed), "",
         "- The stored links give the stored outputs: gap results %s, reconciliation %s (apart from the path it "
         "records)." % ("yes" if same_gap else "NO", "yes" if same_recon else "NO"),
         "- Shown values that hold in every run: %d of %d numbers; %d of %d in the call table."
         % (summary["hold"], summary["numbers"], summary["call_table_hold"], summary["call_table_numbers"])]
    for fam, what in FAMILIES:
        f = fam.replace("-", "_")
        b = summary["largest_move_call_table_share_" + f]
        g = summary["largest_move_call_table_gw_" + f]
        M.append("- Largest move, %s: a call-table share %.2f points (%s, %s); a call-table GW number %.2f GW "
                 "(%s, %s)." % (what, hround(b["move"], 2), SC.ascii_text(b["label"]), b["year"],
                                hround(g["move"], 2), g["label"], g["year"]))
    dc = summary["direction_changes"]
    M.append("- Call-table shares that cross one half in a run: %d%s."
             % (len(dc), (" (" + "; ".join(SC.ascii_text(x) for x in dc) + ")") if dc else ""))
    M.append("- Largest move of a share with outside views weighted in, any run: %.2f points."
             % hround(summary["largest_move_reconciled_any_link"], 2))
    M.append("- Stores that do not round from their raw value: %d." % len(not_from_raw))

    M += ["", "## The links each run implies", "",
          "From the model's own lines: the grid and on-site scores correlate at cp^2 + (1 - cp^2) x k, where k is "
          "the weight of the grid score's own part in the on-site score (0 as stored). The 2028 chip score leans "
          "on the chip score by b = min(rho28 / year-to-year link, %g), with rho28 = %g (%s). Its link to the 2027 "
          "chip score is b x the year-to-year link, and its link to the 2028 power scores is b x the chip-power "
          "link. At a year-to-year link below rho28 / %g, b is at its cap and the 2027-2028 chip link falls below "
          "rho28." % (B28_CAP, rho28, CHIP_INPUTS, B28_CAP), "",
          "| Run | Year-to-year link | Chip-power link | k | Grid with on-site | b (2028 chip) | 2027-2028 chip link "
          "| 2028 chip with power |", "|---|---|---|---|---|---|---|---|"]
    for s in settings:
        im = implied[s[0]]
        M.append("| %s | %g | %g | %.3f | %.3f | %.3f%s | %.3f | %.3f |" % (
            head(s), s[1], s[2], hround(im["k"], 3), hround(im["grid_onsite"], 3), hround(im["b28"], 3),
            " (cap)" if rho28 / s[1] > B28_CAP else "", hround(im["chip27_chip28"], 3),
            hround(im["chip28_power28"], 3)))

    base27 = next(r for r in shares if r["label"] == CALL_SHARES[0] and r["year"] == "2027")
    base28 = next(r for r in shares if r["label"] == CALL_SHARES[0] and r["year"] == "2028")
    M += ["", "## Two effects of the chip-power link", "",
          "A stronger chip-power link narrows the gap, because chips and power then move together. It also links "
          "the grid and on-site scores to each other (at the square of the link), and that widens power. The "
          "held runs keep the second effect out. P90 less P10 and the medians (P50), in GW, from the shown "
          "values; the base model's shares from the raw values, at one decimal.", "",
          "| Run | Grid with on-site | 2027 power on, P90 less P10 | 2027 gap, P90 less P10 | 2027 power on, P50 "
          "| 2027 gap, P50 | 2028 power on, P90 less P10 | 2028 gap, P90 less P10 | Base model 2027 "
          "| Base model 2028 |", "|---|---|---|---|---|---|---|---|---|---|"]
    order = (["stored"] + [s[0] for s in others if s[4] == "chip-power"] + [s[0] for s in others if s[4] == "held"]
             + [s[0] for s in others if s[4] == "grid-onsite"] + [s[0] for s in others if s[4] == "year"])
    sett = {s[0]: s for s in settings}
    for key in order:
        M.append("| %s | %.3f | %.1f | %.1f | %s | %s | %.1f | %.1f | %s | %s |" % (
            head(sett[key]), hround(implied[key]["grid_onsite"], 3),
            width(POWER_ON, "2027", key), width(GAP, "2027", key),
            SC.shown("GW", num(POWER_ON, "2027", key)[4]), SC.shown("GW", num(GAP, "2027", key)[4]),
            width(POWER_ON, "2028", key), width(GAP, "2028", key),
            pct1(raw_of(key, base27)), pct1(raw_of(key, base28))))

    for title, fams in (("The call-table shares: the chip-power and year-to-year links", ("chip-power", "year")),
                        ("The call-table shares: the grid-on-site link and the held runs", ("grid-onsite", "held"))):
        ks = ["stored"] + [s[0] for s in others if s[4] in fams]
        M += ["", "## " + title, "",
              "Chips are the limit, as the doc shows it, with the move from the stored links in points.", "",
              "| Share | Year | " + " | ".join(head(sett[k]) for k in ks) + " |", "|---|---|" + "---|" * len(ks)]
        for r in shares:
            cells = []
            for k in ks:
                a = r["at"][k]
                cells.append(a["shown"] if k == "stored" else "%s (%+.1f)" % (a["shown"], hround(a["move"], 1)))
            M.append("| %s | %s | %s |" % (SHORT[r["label"]], r["year"], " | ".join(cells)))
    for title, fams in (("The call-table GW numbers: the chip-power and year-to-year links", ("chip-power", "year")),
                        ("The call-table GW numbers: the grid-on-site link and the held runs", ("grid-onsite", "held"))):
        ks = ["stored"] + [s[0] for s in others if s[4] in fams]
        M += ["", "## " + title, "", "As the doc shows it, with the move from the stored links in GW.", "",
              "| Number | Year | " + " | ".join(head(sett[k]) for k in ks) + " |", "|---|---|" + "---|" * len(ks)]
        for r in call:
            if r["unit"] != "GW":
                continue
            cells = []
            for k in ks:
                a = r["at"][k]
                cells.append(a["shown"] if k == "stored" else "%s (%+.2f)" % (a["shown"], hround(a["move"], 2)))
            M.append("| %s | %s | %s |" % (r["label"], r["year"], " | ".join(cells)))
    M += ["", "## Every number read", "",
          "Largest move in any run of each family; \"read\" says whether the move is of the raw value (the "
          "script's own unrounded result) or of the stored value.", "",
          "| Group | Number | Year | Stored shows | Read | Chip-power link | Year-to-year link | Grid-on-site link "
          "| Chip-power link, grid-on-site held | Holds |", "|---|---|---|---|---|---|---|---|---|---|"]
    for r in rows:
        M.append("| %s | %s | %s | %s | %s | %s | %s |" % (
            r["group"], r["label"], r["year"], r["at"]["stored"]["shown"], r["read"],
            " | ".join("%.2f %s" % (hround(r[FIELD[fam]], 2), r["move_unit"]) for fam, _ in FAMILIES),
            "yes" if r["holds"] else "no"))
    with open(os.path.join(out_dir, "link_check.md"), "w", encoding="utf-8") as f:
        f.write(SC.ascii_text("\n".join(M)) + "\n")
    print("stored links reproduce stored: gap %s, recon %s" % (same_gap, same_recon))
    print("hold %d of %d (call table %d of %d); direction changes %d; stores not from raw %d; %.0f s"
          % (summary["hold"], summary["numbers"], summary["call_table_hold"], summary["call_table_numbers"],
             len(dc), len(not_from_raw), time.time() - t0))
    for k, v in summary["call_shares"].items():
        print("  %-18s %s" % (k, "  ".join("%s=%s" % (kk, SC.ascii_text(vv)) for kk, vv in v.items())))
    return 0 if (same_gap and same_recon and not not_from_raw) else 1


if __name__ == "__main__":
    sys.exit(main())
