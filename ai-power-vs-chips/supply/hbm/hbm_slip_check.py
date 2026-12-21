#!/usr/bin/env python3
"""WP123: HBM room in 2028 if the chip-tool shortage stops the 2028 HBM adds.

The chip-tool screen row (WP122) says the tool shortage is a risk to the 2028 memory adds, not to
the AI GW, because the WS3 HBM count at 12-high stacks (74 GW of chips at the P50) is above every
global chip path of the reconciliation. That count has the makers' planned 2028 growth in it. This
check takes the growth out and asks how much of it the chip paths need.

Usage:
  python3 -I supply/hbm/hbm_slip_check.py PLAN_2027_JSON HBM_INPUTS_JSON DRAM_INPUTS_JSON
                                          RECON_JSON HBM_BALANCE_JSON OUT_DIR
    PLAN_2027_JSON     supply/accelerators/out/plan_2027.json (WS2 output)
    HBM_INPUTS_JSON    supply/hbm/inputs/hbm_inputs.json
    DRAM_INPUTS_JSON   supply/dram/inputs/dram_inputs.json (WS24: hbm.bits_per_wafer_growth_2028)
    RECON_JSON         recon/out/recon.json (2028 global chip paths; chip-bind shares by world)
    HBM_BALANCE_JSON   supply/hbm/out/hbm_balance.json (the stored run, which the first case must give)
    OUT_DIR            supply/hbm/out (writes hbm_slip_check.json and hbm_slip_check.md)

It runs the WS3 HBM model (supply/hbm/build_hbm.py, a fresh copy of the module each time, so on
the model's own seed) in three cases. Only the 2028 growth of HBM bit supply changes:
  stored      the stored inputs (the run must give the stored hbm_balance.json exactly);
  no_wafers   no new HBM wafers in 2028: HBM bits grow only by the memory model's bits-per-wafer
              gain for HBM (WS24 input hbm.bits_per_wafer_growth_2028);
  no_growth   no 2028 growth of HBM bits: the triangle (1, 1, 1 + 1e-9), so the draw still takes
              one uniform number per run.
numpy's triangular draw takes one uniform number per run for any triangle, so every other draw is
the one of the stored run; the check confirms that every other output stays the same.

For each case it takes the 12-high cap on facility GW in every draw (the model's gw28_12hi, read
from its percentile call) and compares it with the reconciliation's 2028 global chip paths (P50,
recon.json worlds.paths.chip_global_p50). It gives the 2028 HBM bit growth at which the cap's P50
equals each path (the cap scales with the growth in each draw), and two bounds on the 2028 share
of runs in which chips are the limit: the reconciled and the outside-view blends recomputed from
the stored cells (p_chips_bind_by_world_6dp), and the same blends with the two high chip worlds
(money_x1_3, at_capacity) given our chip world's cells. A cap that leaves those worlds above our
path moves the share less, so the second figure is an upper bound.

Model output (E). Each store is rounded once from its raw value (lib/hround.py).
"""
import builtins
import contextlib
import copy
import importlib.util
import io
import json
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "..", "lib"))
from hround import hround, hfmt  # noqa: E402

YEAR = "2028"
WORLDS = ("low", "ours", "money_x1_3", "at_capacity")
HIGH = ("money_x1_3", "at_capacity")
CAP_KEY = "gw_cap_if_12hi_kept_p10_p50_p90"
CHANGED_KEYS = {"supply_2028_eb_p10_p50_p90", CAP_KEY, "gw_cap_if_8hi_standard_p10_p50_p90"}


class _Keep(io.StringIO):
    """A text sink that keeps its text after close (the model writes its output through open())."""

    def close(self):
        pass


def _run_model(plan_path, inputs):
    """Run build_hbm.main on a fresh copy of the module with the given inputs dict.
    Returns (output dict, list of (array, percentiles) from its percentile calls)."""
    sys.dont_write_bytecode = True        # no __pycache__ beside the model
    spec = importlib.util.spec_from_file_location("build_hbm_copy", os.path.join(HERE, "build_hbm.py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)          # module-level rng: the model's own seed, fresh
    texts = {"<inputs>": json.dumps(inputs)}
    sinks = {}

    def _open(path, mode="r", *a, **k):
        if path in texts:
            return io.StringIO(texts[path])
        if "w" in mode and path == "<out>":
            s = _Keep()
            sinks[path] = s
            return s
        return builtins.open(path, mode, *a, **k)

    seen = []
    pct0 = mod.pct

    def _pct(x, *a, **k):
        r = pct0(x, *a, **k)
        seen.append((np.array(x, dtype=float), r))
        return r

    mod.open = _open
    mod.pct = _pct
    with contextlib.redirect_stdout(io.StringIO()):
        mod.main(plan_path, "<inputs>", "<out>")
    return json.loads(sinks["<out>"].getvalue()), seen


def _cap_draws(out, seen):
    """The 12-high cap in every draw: the one percentile call whose result is the stored cap."""
    want = out["check_2028"][CAP_KEY]
    hits = [x for x, r in seen if r == want and x.ndim == 1]
    if len(hits) != 1:
        sys.exit(f"hbm_slip_check: {len(hits)} percentile calls match the 12-high cap; expected 1")
    return hits[0]


def _same_except(a, b, path=""):
    """True if a and b are equal everywhere except the 2028 keys that the growth moves."""
    if isinstance(a, dict) and isinstance(b, dict):
        if set(a) != set(b):
            return False
        return all((k in CHANGED_KEYS and path.endswith("check_2028")) or _same_except(a[k], b[k], path + "/" + k)
                   for k in a)
    return a == b


def _blend(cells, weights, swap=False):
    """Blend of the 2028 chip-bind cells; with swap, the high chip worlds take our chip world's cells."""
    tot = 0.0
    for pw, wp in weights["power"].items():
        for cw, wc in weights["chips"].items():
            src = "ours" if (swap and cw in HIGH) else cw
            tot += wp * wc * cells[pw][src]
    return tot


def main(plan_path, hbm_inputs_path, dram_inputs_path, recon_path, balance_path, out_dir):
    inp = json.load(open(hbm_inputs_path))
    dram = json.load(open(dram_inputs_path))
    recon = json.load(open(recon_path))
    stored = json.load(open(balance_path))
    bpw = dram["hbm"]["bits_per_wafer_growth_2028"]
    cases = {
        "stored": inp["outlook_2028"]["supply_growth_2028"],
        "no_wafers": bpw,
        "no_growth": [1.0, 1.0, 1.0 + 1e-9],
    }
    about = {
        "stored": "The makers' plan as stored: 2028 HBM bit supply grows by the WS3 triangle (E).",
        "no_wafers": "No new HBM wafers in 2028: HBM bits grow only by the bits-per-wafer gain of the memory model (WS24 input, E).",
        "no_growth": "No 2028 growth of HBM bits at all (the triangle 1, 1, 1 + 1e-9; E).",
    }
    paths = {w: recon["worlds"]["paths"]["chip_global_p50"][w][2] for w in WORLDS}   # 2028 is the third year
    draws, outs = {}, {}
    for c, tri_ in cases.items():
        x = copy.deepcopy(inp)
        x["outlook_2028"]["supply_growth_2028"] = tri_
        out, seen = _run_model(plan_path, x)
        outs[c] = out
        draws[c] = _cap_draws(out, seen)
    if outs["stored"] != stored:
        sys.exit("hbm_slip_check: the stored case does not give the stored hbm_balance.json")
    same_rest = all(_same_except(outs[c], outs["stored"]) for c in cases)
    if not same_rest:
        sys.exit("hbm_slip_check: a case moved an output other than the 2028 HBM supply and caps")

    res = {}
    for c in cases:
        g = draws[c]
        res[c] = {
            "growth_2028_triangle": cases[c],
            "about": about[c],
            "gw_cap_12hi_p10_p50_p90": outs[c]["check_2028"][CAP_KEY],
            "p_cap_below_path": {w: hround(float(np.mean(g < paths[w])), 3) for w in WORLDS},
        }
    cap0_p50 = float(np.median(draws["no_growth"]))
    need = {w: hround(paths[w] / cap0_p50 - 1, 3) for w in WORLDS}
    cells = recon["p_chips_bind_by_world_6dp"][YEAR]
    blends = {}
    for b in ("reconciled", "outside_view"):
        w = recon["blends"][b]["weights"]
        raw0, raw1 = _blend(cells, w), _blend(cells, w, swap=True)
        blends[b] = {"stored_p_chips_bind": recon["blends"][b]["p_chips_bind"][YEAR],
                     "from_cells_6dp": hround(raw0, 6), "from_cells": hround(raw0, 3),
                     "if_high_chip_worlds_at_ours_6dp": hround(raw1, 6),
                     "if_high_chip_worlds_at_ours": hround(raw1, 3)}
        # a check of this script's own rounding: an assert, so that the raw-store check (-O) skips it (WP124)
        assert hround(raw0, 3) == blends[b]["stored_p_chips_bind"], \
            f"hbm_slip_check: the {b} blend from the cells ({raw0}) does not give the stored share"

    out = {
        "as_of": "2026-12-21",
        "about": ("WP123: HBM room in 2028 if the chip-tool shortage stops the 2028 HBM adds. The WS3 HBM model "
                  "is run three times on its own seed; only the 2028 growth of HBM bit supply changes. The 12-high "
                  "cap on facility GW is compared with the reconciliation's 2028 global chip paths (P50). Model "
                  "output (E)."),
        "check": {"stored_case_gives_stored_balance": True, "other_outputs_same_in_every_case": same_rest,
                  "draws": int(draws["stored"].size)},
        "paths_2028_gw": paths,
        "cases": res,
        "growth_needed_for_p50_cap_at_path": need,
        "growth_needed_note": ("2028 HBM bit growth at which the P50 of the 12-high cap equals each world's 2028 "
                               "path; the cap scales with the growth in each draw. Stored triangle 1.25/1.4/1.55; "
                               "the memory model's bits-per-wafer gain alone 1.05/1.15/1.25."),
        "share_2028_chips_limit": blends,
        "share_note": ("The 2028 share of runs in which chips are the limit, from the stored cells. The second "
                       "figure gives the two high chip worlds (money_x1_3, at_capacity) our chip world's cells: "
                       "an upper bound for a cap that trims those worlds, since a cap above our path trims them "
                       "less."),
        "reads": [plan_path, hbm_inputs_path, dram_inputs_path, recon_path, balance_path, "supply/hbm/build_hbm.py"],
    }
    os.makedirs(out_dir, exist_ok=True)
    jp = os.path.join(out_dir, "hbm_slip_check.json")
    with open(jp, "w") as f:
        json.dump(out, f, indent=1)
        f.write("\n")

    def gw(v):
        return hfmt(v, 1)

    lines = ["# HBM room in 2028 if the tool shortage stops the 2028 HBM adds (WP123)", "",
             "Model output (E). The WS3 HBM model on its own seed; only the 2028 growth of HBM bit supply changes.",
             f"Draws: {out['check']['draws']}. The stored case gives the stored hbm_balance.json; every other "
             "output is the same in each case.", "",
             "| Case | 2028 HBM bit growth (low/mode/high) | 12-high cap, GW: P10 / P50 / P90 | "
             + " | ".join(f"Cap below {w} ({gw(paths[w])} GW)" for w in WORLDS) + " |",
             "| --- | --- | --- | " + " | ".join("---" for _ in WORLDS) + " |"]
    for c in cases:
        r = res[c]
        t = cases[c] if c != "no_growth" else [1.0, 1.0, 1.0]
        lines.append(f"| {c} | {'/'.join(str(v) for v in t)} | "
                     + " / ".join(gw(v) for v in r["gw_cap_12hi_p10_p50_p90"]) + " | "
                     + " | ".join(f"{hfmt(100 * r['p_cap_below_path'][w], 1)}%" for w in WORLDS) + " |")
    lines += ["", "2028 HBM bit growth at which the P50 cap equals each path: "
              + "; ".join(f"{w} {hfmt(100 * need[w], 1)}%" for w in WORLDS) + ".", ""]
    for b, v in blends.items():
        lines.append(f"- {b}: chips are the limit in {hfmt(100 * v['from_cells'], 1)}% of 2028 runs as stored; "
                     f"{hfmt(100 * v['if_high_chip_worlds_at_ours'], 1)}% at most if the two high chip worlds "
                     "fell to our chip world.")
    lines.append("")
    mp = os.path.join(out_dir, "hbm_slip_check.md")
    with open(mp, "w") as f:
        f.write("\n".join(lines))
    print("\n".join(lines))


if __name__ == "__main__":
    if len(sys.argv) != 7:
        sys.exit(__doc__)
    main(*sys.argv[1:])
