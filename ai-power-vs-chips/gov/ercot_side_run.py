#!/usr/bin/env python3
"""ERCOT side run (WP84): what ERCOT's own 2026 count and the pace of its 2027 restart do to the call, on copies of the models.

For each case in gov/inputs/ercot_llis_2026.json (side_run_cases) the script:
 1. runs supply/grid/build_grid.py in memory, with the case's ERCOT data-center grid adds in place of the ERCOT inputs in
    supply/grid/inputs/grid_inputs.json (regions.ERCOT; p10, p50, p90 by year). Nothing is written (the script's output file
    is os.devnull). It keeps the national grid p50 / p10 / p90 for 2026-2028 (gap_model_cases.grid_ws11);
 2. runs the gap model's 20 worlds (model/gap_model_v4.py, the part before the scenario loop, as sites/texas_freeze.py does)
    with each year's grid scaled by the case's national p50 over the base p50 (grid_mult; in a world with its own grid path,
    the case scales that path), and keeps 2026-2028: our power and chip paths, the chance that chips are the limit in base
    runs, and the inside and reconciled views (weights: recon/inputs/outside_reports.json).
The base case must give the stored values (supply/grid/out/grid_balance.json, model/results/gap_results_v4.json,
recon/out/recon.json). Writes gov/out/ercot_side_run.json. The models and their outputs do not change. About 3 minutes.

Usage: python3 -I gov/ercot_side_run.py
"""
import contextlib
import io
import json
import os
import sys
import time
import os as _os, sys as _sys  # noqa: E401  WP109: one rounding rule for every script
_sys.path.insert(0, _os.path.join(_os.path.dirname(_os.path.abspath(__file__)), "..", "lib"))
from hround import hround  # noqa: E402  (lib/hround.py: round half-up on a tie, as the doc does)

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
INP = os.path.join(HERE, "inputs", "ercot_llis_2026.json")
OUT = os.path.join(HERE, "out", "ercot_side_run.json")
GRID_SRC = os.path.join(ROOT, "supply", "grid", "build_grid.py")
GRID_INP = os.path.join(ROOT, "supply", "grid", "inputs", "grid_inputs.json")
MODEL = os.path.join(ROOT, "model", "gap_model_v4.py")
t0 = time.time()

# ---------- 1. the grid build, in memory ----------
gsrc = open(GRID_SRC, encoding="utf-8").read()
OLD = "P = json.load(open(inp_path))"
assert gsrc.count(OLD) == 1, "build_grid.py changed: find where it loads its inputs"
gcode = compile(gsrc.replace(OLD, "P = __P__"), GRID_SRC, "exec")
GI = json.load(open(GRID_INP, encoding="utf-8"))


def national(ercot):
    P = json.loads(json.dumps(GI))
    for y, tri in ercot.items():
        assert y in P["regions"]["ERCOT"], y
        P["regions"]["ERCOT"][y] = list(tri)
    ns = {"__file__": GRID_SRC, "__name__": "build_grid_side_run", "__P__": P}
    argv = sys.argv
    sys.argv = [GRID_SRC, "-", os.devnull]
    try:
        with contextlib.redirect_stdout(io.StringIO()):
            exec(gcode, ns)
    finally:
        sys.argv = argv
    o = ns["out"]
    return dict(grid=[list(g) for g in o["gap_model_cases"]["grid_ws11"]["grid"][:3]], ercot=o["regions"]["ERCOT"],
                consistency_total_2026_p50=o["consistency_2026"]["power_switched_on_2026_gw"]["total_p50"])


# ---------- 2. the gap model's head and its 20 worlds ----------
src = open(MODEL, encoding="utf-8").read().split("\n")
cut = [i for i, l in enumerate(src) if l.startswith("for name, p in scen.items():")]
assert len(cut) == 1, "gap_model_v4.py changed: find the scenario loop"
ns = {"__file__": MODEL, "__name__": "gap_model_head"}
with contextlib.redirect_stdout(io.StringIO()):
    exec(compile("\n".join(src[:cut[0]]), MODEL, "exec"), ns)
simulate, summarize, variant, BASE = ns["simulate"], ns["summarize"], ns["variant"], ns["BASE"]
_rawv = lambda x, _r=ns["raw"], _s=ns["hset"]: _s(float(_r(x)), 6)   # WP111: a run share at six decimals, as the gap
#   model stores it for the reconciliation (raw6); weight these, then round once
assert ns["YEARS"][:3] == [2026, 2027, 2028]
CI = ns["CI"]
RPM = ns["RECON_PM"]
scen = ns["scen"]
_rm = {k: v for k, v in CI["recon_money"].items() if k != "basis"}
PW = {"sa_like": dict(grid=scen["sa_like_power"]["grid"], btm_np=scen["sa_like_power"]["btm_np"]), "ours": {},
      "gov_pace": dict(grid=ns["GOV_GRID"]),
      "pace_25gw": dict(power_mult=RPM["recon_power_25gw_pace"]), "pace_17gw": dict(power_mult=RPM["recon_power_17gw_pace"])}
CW = {"low": dict(chip27=tuple(CI["low_2027"]["chip27"]), chip28=tuple(CI["low_2027"]["chip28"])), "ours": {},
      "money_x1_3": dict(chip27=tuple(_rm["x1_3"]["chip27"]), chip28=tuple(_rm["x1_3"]["chip28"])),
      "at_capacity": dict(chip27=ns["cap27"], growth=ns["g_cap"], chip28=None)}
assert list(PW) == ns["RECON_GRID"]["power_worlds"] and list(CW) == ns["RECON_GRID"]["chip_worlds"], "the worlds changed in the model"
DB = json.load(open(os.path.join(ROOT, "recon", "inputs", "outside_reports.json"), encoding="utf-8"))
W = {k: DB["weights"][k] for k in ("inside_view", "reconciled")}
G = json.load(open(os.path.join(ROOT, "model", "results", "gap_results_v4.json"), encoding="utf-8"))
RC = json.load(open(os.path.join(ROOT, "recon", "out", "recon.json"), encoding="utf-8"))
GB = json.load(open(os.path.join(ROOT, "supply", "grid", "out", "grid_balance.json"), encoding="utf-8"))
YRS = ["2026", "2027", "2028"]
stored = {"base_runs": {y: G["base"][t]["p_chips_bind"] for t, y in enumerate(YRS)},
          "inside_view": {y: G["weighted"][y] for y in YRS},
          # WP111: the stored reconciled blend (rounded once from raw), not a sum of the four worlds' 3-decimal stores
          "reconciled": {y: RC["blends"]["reconciled"]["p_chips_bind"][y] for y in YRS},
          "grid_ws11": [list(g) for g in GB["gap_model_cases"]["grid_ws11"]["grid"][:3]]}


def scaled(pk, k):
    kw = dict(pk)
    v = list(kw.get("grid_mult", BASE["grid_mult"]))
    kw["grid_mult"] = [a * b for a, b in zip(v, k)]
    return kw


I = json.load(open(INP, encoding="utf-8"))
cases = I["side_run_cases"]["cases"]
assert cases[0]["id"] == "base" and not cases[0]["ercot"]
out_cases = []
raw_cases = []   # WP114: each case's shares before they round, so a point move rounds once from raw
base_grid = None
for c in cases:
    nat = national(c["ercot"])
    if base_grid is None:
        base_grid = nat["grid"]
        assert base_grid == stored["grid_ws11"], (base_grid, stored["grid_ws11"])
    k = [nat["grid"][t][0] / base_grid[t][0] for t in range(3)] + [1.0, 1.0]
    cells = {}
    for p, pk in PW.items():
        for ch, ck in CW.items():
            cells[(p, ch)] = summarize(simulate(variant(**scaled(pk, k), **ck)))
    b = cells[("ours", "ours")]
    years = {}
    raws = {}
    for t, y in enumerate(YRS):
        r = b[t]
        row = {key: r[key] for key in ("grid", "total_on", "power_ai", "chip_us", "gap", "cum_gap", "energized", "idle_chips_end",
                                       "idle_power_end")}
        row["base_runs"] = r["p_chips_bind"]
        raws[y] = {"base_runs": float(ns["raw"](r["p_chips_bind"]))}   # the base-run share before its 3-decimal store
        for wn, wt in W.items():
            raws[y][wn] = sum(wt["power"][p] * wt["chips"][ch] * _rawv(cells[(p, ch)][t]["p_chips_bind"])
                              for p in wt["power"] for ch in wt["chips"])
            row[wn] = hround(raws[y][wn], 4)
        years[y] = row
    raw_cases.append(raws)
    out_cases.append(dict(id=c["id"], ercot=c["ercot"], ercot_out=nat["ercot"], national_grid_p50_p10_p90=nat["grid"],
                          grid_mult=[hround(x, 4) for x in k[:3]], total_2026_p50_ws11=nat["consistency_total_2026_p50"], years=years))
    print(c["id"], "grid", nat["grid"], "k", [hround(x, 3) for x in k[:3]],
          {y: (years[y]["total_on"][1], years[y]["base_runs"], years[y]["inside_view"], years[y]["reconciled"]) for y in YRS},
          "%.0fs" % (time.time() - t0))
    sys.stdout.flush()

base = out_cases[0]
for y in YRS:
    assert base["years"][y]["base_runs"] == stored["base_runs"][y], (y, base["years"][y]["base_runs"], stored["base_runs"][y])
    for wn in ("inside_view", "reconciled"):
        assert abs(base["years"][y][wn] - stored[wn][y]) < 0.0015, (y, wn, base["years"][y][wn], stored[wn][y])
# WP114: a point move is the raw move rounded once (the difference of two 4-decimal stores is -12.65 points for the
# slow-2027 case, which rounded again to -12.7; the raw move rounds to -12.6)
for c, rc in zip(out_cases, raw_cases):
    c["vs_base_points"] = {y: {wn: hround(100 * (rc[y][wn] - raw_cases[0][y][wn]), 1) for wn in ("base_runs", "inside_view", "reconciled")}
                           for y in YRS}
res = dict(about="ERCOT side run (WP84) on copies of the grid build (supply/grid/build_grid.py) and the gap model (model/gap_model_v4.py, "
                 "v4.11, 20 worlds). Each case puts ERCOT data-center grid adds (GW, p10 / p50 / p90; gov/inputs/ercot_llis_2026.json) in "
                 "place of the WS11 ERCOT inputs; the national grid p50 ratio scales each year's grid in every world. Per year: our power "
                 "and chip paths (p10, p50, p90, GW), base_runs = the chance that chips are the limit in our world, inside_view and "
                 "reconciled = the 20 worlds weighted as recon/inputs/outside_reports.json. [E] cases; [I] readings. Nothing in the "
                 "models changes.",
           label="I", weights=W, check=dict(stored=stored, base_run={y: {wn: base["years"][y][wn] for wn in ("base_runs", "inside_view", "reconciled")}
                                                                     for y in YRS}),
           cases=out_cases)
with open(OUT, "w", encoding="utf-8") as f:
    json.dump(res, f, indent=1)
print("wrote", os.path.relpath(OUT, ROOT), "%.0fs" % (time.time() - t0))
