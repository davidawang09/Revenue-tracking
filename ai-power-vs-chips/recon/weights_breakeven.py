"""WP97 (2026-12-19): how far the hand-set world weights must move to flip the call, and what a measured 2027 count does.

The reconciled view blends 5 power worlds x 4 chip worlds with weights that are our judgment [E]
(recon/inputs/outside_reports.json, key weights.reconciled). This script asks two questions. No number of the model moves.

Part A, the weights. The blend is linear in the weights. Group the worlds as four_worlds does (power arrives or is slow;
money caps chips or is ample) and keep the reconciled mix inside each group. Then, in each year,
    P(chips bind) = (1-a)(1-b) AC + (1-a) b AA + a (1-b) SC + a b SA,
where a = the weight on the slow power worlds (0.35 now) and b = the weight on the money-ample chip worlds (0.45 now).
The script gives the four corners, the a (at b = 0.45) and the b (at a = 0.35) where the year turns at 50%, the 50% line,
and every single move of weight from one world to another on one side, with the smallest move that turns the year.

Part B, a measured 2027 count. A count of power switched on in the US in 2027 (or of global chips shipped in 2027), on our
basis, with a log measurement error s_m. The prior is the reconciled weights. The likelihood comes from the model's own
runs, so a low count also lowers the later years inside each world (the model's year-to-year link). To get the runs, the
script executes model/gap_model_v4.py up to the line that builds the grid (nothing is written), re-runs the 20 cells
on the same draws, and checks each cell against gap_results_v4.json. A world-level version (each world's 2027 range as a
lognormal, no link inside a world) is kept for comparison: it puts the 2028 break-even lower.

Usage: python3 -I recon/weights_breakeven.py recon/inputs/outside_reports.json model/results/gap_results_v4.json \
           recon/out/recon.json model/gap_model_v4.py recon/out/weights_breakeven.json recon/out/weights_breakeven.md
Storage: 4 decimals (the rounding rule of WP93). Text is built from the raw values.
"""
import json, math, sys
from decimal import Decimal, ROUND_HALF_UP
import numpy as np
import os as _os, sys as _sys  # noqa: E401  WP109: one rounding rule for every script
_sys.path.insert(0, _os.path.join(_os.path.dirname(_os.path.abspath(__file__)), "..", "lib"))
from hround import hround, hq  # noqa: E402  (lib/hround.py: round half-up on a tie, as the doc does)

db_path, gap_path, recon_path, model_path, out_path, md_path = sys.argv[1:7]
DB = json.load(open(db_path, encoding="utf-8"))
GAP = json.load(open(gap_path))
RC = json.load(open(recon_path, encoding="utf-8"))
YEARS = GAP["years"]
GRID = GAP["recon_grid"]
CELLS = GRID["cells"]
PW, CW = GRID["power_worlds"], GRID["chip_worlds"]
W = DB["weights"]["reconciled"]
FW = DB["four_worlds"]
SLOW, AMPLE = FW["power"]["slow"], FW["chips"]["ample"]
ARRIVES, CAPS = FW["power"]["arrives"], FW["chips"]["caps"]
S_M = (0.10, 0.15, 0.25)          # log measurement error of a count on our basis [E]; 0.15 is the central case
S_CENTRAL = 0.15


class Stored(float):
    """WP108: a four-decimal store that keeps the raw value it came from. json writes the stored value and the sums
    below use it as before; the markdown rounds once from .raw, so a store on an edge (0.7255 from 0.725454) cannot
    show one place high (72.6% where the raw value gives 72.5%)."""
    __slots__ = ("raw",)


def r4(x):
    if x is None:
        return None
    s = Stored(hround(float(x) + 0.0, 4))
    s.raw = getattr(x, "raw", float(x))
    return s


def P(t, p, c):
    return CELLS[p][c][t]["raw6"]["p_chips_bind"]     # WP111: the six-decimal copy (gap results raw6), so each view rounds once


def blend(t, wp, wc):
    return sum(wp[p] * wc[c] * P(t, p, c) for p in wp for c in wc)


# ---------------------------------------------------------------- Part A: the weights
A0 = sum(W["power"][p] for p in SLOW)
B0 = sum(W["chips"][c] for c in AMPLE)


def group_mix(group, side):
    tot = sum(W[side][k] for k in group)
    return {k: W[side][k] / tot for k in group}


MIX = {"arrives": group_mix(ARRIVES, "power"), "slow": group_mix(SLOW, "power"),
       "caps": group_mix(CAPS, "chips"), "ample": group_mix(AMPLE, "chips")}


def corner(t, pg, cg):
    return sum(MIX[pg][p] * MIX[cg][c] * P(t, p, c) for p in MIX[pg] for c in MIX[cg])


def p_ab(k, a, b):
    return (1 - a) * (1 - b) * k["AC"] + (1 - a) * b * k["AA"] + a * (1 - b) * k["SC"] + a * b * k["SA"]


def solve_a(k, b):
    """a where P = 0.5 at this b; None if the line leaves [0, 1]."""
    lo = (1 - b) * k["AC"] + b * k["AA"]
    hi = (1 - b) * k["SC"] + b * k["SA"]
    if hi == lo:
        return None
    a = (0.5 - lo) / (hi - lo)
    return a if 0 <= a <= 1 else None


def solve_b(k, a):
    lo = (1 - a) * k["AC"] + a * k["SC"]
    hi = (1 - a) * k["AA"] + a * k["SA"]
    if hi == lo:
        return None
    b = (0.5 - lo) / (hi - lo)
    return b if 0 <= b <= 1 else None


def moves(t, side):
    """Every move of weight x from world i to world j on one side, the other side held. P is linear in x."""
    base = blend(t, W["power"], W["chips"])
    rows = []
    for i, wi in W[side].items():
        if wi <= 0:
            continue
        for j in (PW if side == "power" else CW):
            if j == i:
                continue
            w2 = dict(W[side])
            w2[i] = 0.0
            w2[j] = w2.get(j, 0.0) + wi
            full = blend(t, w2, W["chips"]) if side == "power" else blend(t, W["power"], w2)
            slope = (full - base) / wi
            x = None if slope == 0 else (0.5 - base) / slope
            rows.append({"from": i, "to": j, "points_to_turn": r4(100 * x) if x is not None and 0 < x <= wi + 1e-12 else None,
                         "p_after_full_move": r4(full), "weight_from": wi})
    return rows


PART_A = {"basis": "Reconciled weights; the four groups of four_worlds with the reconciled mix inside each group. a = weight on "
                   "the slow power worlds (pace_25gw, pace_17gw), b = weight on the money-ample chip worlds (money_x1_3, "
                   "at_capacity). Exact: the cells are those of model/results/gap_results_v4.json, key recon_grid (six-decimal copies, raw6).",
          "a_now": r4(A0), "b_now": r4(B0), "mix_inside_groups": {k: {kk: r4(vv) for kk, vv in v.items()} for k, v in MIX.items()},
          "years": {}}
for t, y in enumerate(YEARS):
    k = {"AC": corner(t, "arrives", "caps"), "AA": corner(t, "arrives", "ample"), "SC": corner(t, "slow", "caps"), "SA": corner(t, "slow", "ample")}
    now = blend(t, W["power"], W["chips"])
    assert abs(p_ab(k, A0, B0) - now) < 1e-12, (y, p_ab(k, A0, B0), now)
    assert abs(now - RC["blends"]["reconciled"]["p_chips_bind"][str(y)]) < 0.0006, (y, now)
    mp, mc = moves(t, "power"), moves(t, "chips")
    best_p = min((m for m in mp if m["points_to_turn"] is not None), key=lambda m: m["points_to_turn"], default=None)
    best_c = min((m for m in mc if m["points_to_turn"] is not None), key=lambda m: m["points_to_turn"], default=None)
    PART_A["years"][str(y)] = {
        "p_now": r4(now), "lean": "chips" if now >= 0.5 else "power",
        "corners": {kk: r4(v) for kk, v in k.items()},
        "a_turn_at_b_now": r4(solve_a(k, B0)), "b_turn_at_a_now": r4(solve_b(k, A0)),
        "line_50": [{"b": r4(b), "a": r4(solve_a(k, b))} for b in [i / 20 for i in range(21)]],
        "smallest_power_move": best_p, "smallest_chip_move": best_c,
        "power_moves_from_ours": [m for m in mp if m["from"] == "ours"],
        "chip_moves_from_ours": [m for m in mc if m["from"] == "ours"],
        "all_power_moves": mp, "all_chip_moves": mc}
PART_A["weight_sets"] = {name: {"a": r4(sum(ws["power"].get(p, 0) for p in SLOW)), "b": r4(sum(ws["chips"].get(c, 0) for c in AMPLE)),
                                "p_chips_bind": {str(y): r4(blend(t, ws["power"], ws["chips"])) for t, y in enumerate(YEARS)}}
                         for name, ws in DB["weights"].items()}

# ---------------------------------------------------------------- Part B: a measured 2027 count
SRC = open(model_path).read()
MARK = '    RECON_GRID = {"power_worlds": list(_pw), "chip_worlds": list(_cw)'
assert SRC.count(MARK) == 1, "the grid line of the model moved; update MARK"
NS = {"__file__": model_path, "__name__": "gap_model_prefix"}
exec(compile(SRC[:SRC.index(MARK)], model_path, "exec"), NS)
simulate, variant, _pw, _cw = NS["simulate"], NS["variant"], NS["_pw"], NS["_cw"]
assert list(_pw) == PW and list(_cw) == CW

LO, HI, DX = math.log(3.0), math.log(250.0), 0.002
NB = int((HI - LO) / DX) + 1
XC = LO + DX * (np.arange(NB) + 0.5)
NP, MP = {}, {}         # power count 2027: runs per bin by power world; chips-bind runs per bin by cell and year
NC, MC = {}, {}         # chip count 2027 (global): the same by cell
CHECK = []
for p, pk in _pw.items():
    for c, ck in _cw.items():
        r = simulate(variant(**pk, **ck))
        binds = r["gap"] < 0
        for t in range(5):
            ref = CELLS[p][c][t]
            got = [hround(float(binds[:, t].mean()), 3), hround(float(np.percentile(r["total_on"][:, t], 50)), 1),
                   hround(float(np.percentile(r["chip_global"][:, t], 50)), 1)]
            want = [ref["p_chips_bind"], ref["total_on"][1], ref["chip_global"][1]]
            assert got == want, (p, c, YEARS[t], got, want)
        CHECK.append(p + "/" + c)
        xp = np.log(r["total_on"][:, 1])
        xg = np.log(r["chip_global"][:, 1])
        assert xp.min() > LO and xp.max() < HI and xg.min() > LO and xg.max() < HI
        bp = ((xp - LO) / DX).astype(int)
        bg = ((xg - LO) / DX).astype(int)
        cp = np.bincount(bp, minlength=NB).astype(float)
        if p in NP:
            assert np.array_equal(NP[p], cp)          # power does not depend on the chip world
        NP[p] = cp
        NC[(p, c)] = np.bincount(bg, minlength=NB).astype(float)
        for t in range(5):
            MP[(p, c, t)] = np.bincount(bp, weights=binds[:, t].astype(float), minlength=NB)
            MC[(p, c, t)] = np.bincount(bg, weights=binds[:, t].astype(float), minlength=NB)
NRUN = float(NP["ours"].sum())


def kern(R, s):
    return np.exp(-0.5 * ((math.log(R) - XC) / s) ** 2)


def post_power(R, s):
    k = kern(R, s)
    den = sum(W["power"][p] * (k * NP[p]).sum() for p in W["power"])
    pw = {p: W["power"][p] * (k * NP[p]).sum() / den for p in W["power"]}
    pb = [sum(W["power"][p] * W["chips"][c] * (k * MP[(p, c, t)]).sum() for p in W["power"] for c in W["chips"]) / den for t in range(5)]
    return pw, pb


def post_chips(R, s):
    k = kern(R, s)
    tot = {(p, c): W["power"][p] * W["chips"][c] * (k * NC[(p, c)]).sum() for p in W["power"] for c in W["chips"]}
    den = sum(tot.values())
    wc = {c: sum(v for (p, cc), v in tot.items() if cc == c) / den for c in W["chips"]}
    pb = [sum(W["power"][p] * W["chips"][c] * (k * MC[(p, c, t)]).sum() for p in W["power"] for c in W["chips"]) / den for t in range(5)]
    return wc, pb


def turn(fn, s, t, lo, hi):
    f = lambda R: fn(R, s)[1][t] - 0.5
    flo, fhi = f(lo), f(hi)
    if flo * fhi > 0:
        return None
    for _ in range(60):
        mid = 0.5 * (lo + hi)
        if flo * f(mid) <= 0:
            hi = mid
        else:
            lo, flo = mid, f(mid)
    return 0.5 * (lo + hi)


# check: a flat likelihood gives back the reconciled blend
for fn in (post_power, post_chips):
    _, pb = fn(25.0, 1e6)
    for t, y in enumerate(YEARS):
        assert abs(pb[t] - blend(t, W["power"], W["chips"])) < 0.0006, (fn.__name__, y, pb[t])


def predictive(dens, s, R):
    """P(count < R) under the reconciled weights, with the measurement error (exact, from the binned runs)."""
    z = (math.log(R) - XC) / s
    return float((dens * 0.5 * (1 + np.vectorize(math.erf)(z / math.sqrt(2)))).sum())


DENS_P = sum(W["power"][p] * NP[p] for p in W["power"]) / NRUN
DENS_C = sum(W["power"][p] * W["chips"][c] * NC[(p, c)] for p in W["power"] for c in W["chips"]) / NRUN


def quantile(dens, s, q, lo, hi):
    for _ in range(60):
        mid = 0.5 * (lo + hi)
        if predictive(dens, s, mid) < q:
            lo = mid
        else:
            hi = mid
    return 0.5 * (lo + hi)


def world_level_turn(s, t):
    """Each power world's 2027 range as a lognormal (P10-P90 from the grid), widened by s; no link inside a world."""
    par = {}
    for p in PW:
        p10, p50, p90 = CELLS[p]["ours"][1]["total_on"]
        par[p] = (math.log(p50), math.log(p90 / p10) / (2 * 1.2815516))

    def f(R):
        lw = {p: W["power"][p] * math.exp(-0.5 * ((math.log(R) - par[p][0]) ** 2) / (par[p][1] ** 2 + s * s)) /
              math.sqrt(par[p][1] ** 2 + s * s) for p in W["power"]}
        den = sum(lw.values())
        return sum(lw[p] / den * W["chips"][c] * P(t, p, c) for p in W["power"] for c in W["chips"]) - 0.5
    lo, hi = 10.0, 60.0
    if f(lo) * f(hi) > 0:
        return None
    for _ in range(60):
        mid = 0.5 * (lo + hi)
        if f(lo) * f(mid) <= 0:
            hi = mid
        else:
            lo = mid
    return 0.5 * (lo + hi)


POWER_R = [14 + 0.5 * i for i in range(53)]          # 14-40 GW
CHIP_R = [30 + 1.0 * i for i in range(31)]           # 30-60 GW
SIGNPOST = {"low": 23.0, "high": 26.0}                # the hand-set thresholds (doc and report, 2026-12-17)
PART_B = {"basis": "A measured count in 2027 on our basis (facility GW; US power switched on, or global chips shipped), with a "
                   "log measurement error s_m [E]. Prior: the reconciled weights. Likelihood: the model's own runs in each of the "
                   "20 cells (same draws as recon_grid; each cell re-run and checked against gap_results_v4.json), so the "
                   "year-to-year link inside each world counts. s_m = 0.15 is the central case.",
          "cells_checked": len(CHECK), "runs_per_cell": int(NRUN), "s_m": list(S_M), "s_m_central": S_CENTRAL,
          "power": {"what": "US power switched on in 2027 (total_on, facility GW)",
                    "p50_by_world": {p: CELLS[p]["ours"][1]["total_on"][1] for p in PW},
                    "turn": {}, "world_level_turn": {}, "rows": {}, "signposts": {}, "predictive": {}},
          "chips": {"what": "global AI chips shipped in 2027 (chip_global, facility GW)",
                    "p50_by_world": {c: CELLS["ours"][c][1]["chip_global"][1] for c in CW},
                    "turn": {}, "rows": {}, "predictive": {}}}
for s in S_M:
    key = "%.2f" % s
    PART_B["power"]["turn"][key] = {str(YEARS[t]): r4(turn(post_power, s, t, 10.0, 60.0)) for t in range(1, 5)}
    PART_B["power"]["world_level_turn"][key] = {str(YEARS[t]): r4(world_level_turn(s, t)) for t in range(1, 5)}
    PART_B["chips"]["turn"][key] = {str(YEARS[t]): r4(turn(post_chips, s, t, 20.0, 90.0)) for t in range(1, 5)}
    rows = []
    for R in POWER_R:
        pw, pb = post_power(R, s)
        rows.append({"reading_gw": R, "w_slow": r4(sum(pw[p] for p in SLOW)), "w_by_world": {p: r4(v) for p, v in pw.items()},
                     "p_chips_bind": {str(YEARS[t]): r4(pb[t]) for t in range(1, 5)}})
    PART_B["power"]["rows"][key] = rows
    rows = []
    for R in CHIP_R:
        wc, pb = post_chips(R, s)
        rows.append({"reading_gw": R, "w_ample": r4(sum(wc[c] for c in AMPLE)), "w_by_world": {c: r4(v) for c, v in wc.items()},
                     "p_chips_bind": {str(YEARS[t]): r4(pb[t]) for t in range(1, 5)}})
    PART_B["chips"]["rows"][key] = rows
    sg = {}
    for name, R in SIGNPOST.items():
        pw, pb = post_power(R, s)
        sg[name] = {"reading_gw": R, "w_slow": r4(sum(pw[p] for p in SLOW)), "p_chips_bind": {str(YEARS[t]): r4(pb[t]) for t in range(1, 5)}}
    PART_B["power"]["signposts"][key] = sg
    tp = PART_B["power"]["turn"][key]
    PART_B["power"]["predictive"][key] = {
        "p10_p50_p90_gw": [r4(quantile(DENS_P, s, q, 5.0, 90.0)) for q in (0.1, 0.5, 0.9)],
        "p_below_turn_2028": r4(predictive(DENS_P, s, tp["2028"])) if tp["2028"] else None,
        "p_at_or_above_turn_2027": r4(1 - predictive(DENS_P, s, tp["2027"])) if tp["2027"] else None,
        "p_below_23": r4(predictive(DENS_P, s, 23.0)), "p_at_or_above_26": r4(1 - predictive(DENS_P, s, 26.0))}
    tc = PART_B["chips"]["turn"][key]
    PART_B["chips"]["predictive"][key] = {
        "p10_p50_p90_gw": [r4(quantile(DENS_C, s, q, 10.0, 150.0)) for q in (0.1, 0.5, 0.9)],
        "p_above_turn_2028": r4(1 - predictive(DENS_C, s, tc["2028"])) if tc["2028"] else None}

OUT = {"basis": {"as_of": DB["as_of"], "inputs": [db_path, gap_path, recon_path, model_path],
                 "note": "WP97. Our judgment of the weights [E] is not changed here; this file measures how far it must move to "
                         "turn each year, and what a measured 2027 count would do to it. Readings and moves are [E]."},
       "part_a_weights": PART_A, "part_b_readings": PART_B}
json.dump(OUT, open(out_path, "w", encoding="utf-8"), indent=1, ensure_ascii=False)


# ---------------------------------------------------------------- markdown
def _raw(x):
    """The raw value behind a store (WP108), as a Decimal."""
    return Decimal(repr(float(getattr(x, "raw", x))))


def _hu(d, places):
    q = hq(d, Decimal(1).scaleb(-places))
    return abs(q) if q == 0 else q


def pc(x):
    """Percent, rounded half up once from the raw value (WP108). A value near a rounding edge (its one-decimal
    rounding is x.5) shows that one decimal, as this file always has; the edge is now judged on the raw value."""
    d = _raw(x) * 100
    d1 = _hu(d, 1)
    if abs(d1) % 1 == Decimal("0.5"):
        return "%s%%" % d1
    return "%s%%" % _hu(d, 0)


def gw(x):
    return "-" if x is None else str(_hu(_raw(x), 1))


def pts(x):
    return "-" if x is None else str(_hu(_raw(x), 1))


NAMES = {"sa_like": "SemiAnalysis-like", "ours": "ours", "gov_pace": "government pace", "pace_25gw": "25 GW a year",
         "pace_17gw": "17 GW a year", "low": "low (memory tax, substrates short)", "money_x1_3": "money x 1.3", "at_capacity": "at capacity"}
M = ["# How far the weights must move, and what a 2027 count does (WP97)", "",
     "As of %s. Written by recon/weights_breakeven.py; do not edit by hand. [E] throughout: the weights are our judgment, "
     "and this file only measures them." % DB["as_of"], "",
     "## 1. The weights that turn each year", "",
     "a = weight on the slow power worlds (now %s); b = weight on the money-ample chip worlds (now %s). The reconciled mix "
     "is kept inside each group." % (pc(A0), pc(B0)), "",
     "| Year | P(chips bind) now | Arrives, caps | Arrives, ample | Slow, caps | Slow, ample | a that turns it (b held) | b that turns it (a held) |",
     "|---|---|---|---|---|---|---|---|"]
for y, d in PART_A["years"].items():
    k = d["corners"]
    M.append("| %s | %s | %s | %s | %s | %s | %s | %s |" % (y, pc(d["p_now"]), pc(k["AC"]), pc(k["AA"]), pc(k["SC"]), pc(k["SA"]),
             "-" if d["a_turn_at_b_now"] is None else pc(d["a_turn_at_b_now"]), "-" if d["b_turn_at_a_now"] is None else pc(d["b_turn_at_a_now"])))
M += ["", "## 2. The smallest single move that turns each year", "",
      "| Year | Power side: move | Points | Chip side: move | Points |", "|---|---|---|---|---|"]
for y, d in PART_A["years"].items():
    bp, bc = d["smallest_power_move"], d["smallest_chip_move"]
    M.append("| %s | %s | %s | %s | %s |" % (
        y, "none turns it" if bp is None else "%s to %s" % (NAMES[bp["from"]], NAMES[bp["to"]]), "-" if bp is None else pts(bp["points_to_turn"]),
        "none turns it" if bc is None else "%s to %s" % (NAMES[bc["from"]], NAMES[bc["to"]]), "-" if bc is None else pts(bc["points_to_turn"])))
M += ["", "Moves of weight away from our own path (points to turn the year; '-' = the full move does not turn it):", "",
      "| Year | " + " | ".join("power: ours to " + NAMES[j] for j in PW if j != "ours") + " | " + " | ".join("chips: ours to " + NAMES[j] for j in CW if j != "ours") + " |",
      "|---|" + "---|" * (len(PW) - 1 + len(CW) - 1)]
for y, d in PART_A["years"].items():
    a = {m["to"]: m["points_to_turn"] for m in d["power_moves_from_ours"]}
    b = {m["to"]: m["points_to_turn"] for m in d["chip_moves_from_ours"]}
    M.append("| %s | %s | %s |" % (y, " | ".join(pts(a[j]) for j in PW if j != "ours"), " | ".join(pts(b[j]) for j in CW if j != "ours")))
M += ["", "## 3. The four weight sets", "", "| Set | a | b | 2026 | 2027 | 2028 | 2029 | 2030 |", "|---|---|---|---|---|---|---|---|"]
for name, d in PART_A["weight_sets"].items():
    M.append("| %s | %s | %s | %s |" % (name, pc(d["a"]), pc(d["b"]), " | ".join(pc(d["p_chips_bind"][str(y)]) for y in YEARS)))
PB = PART_B["power"]
key = "%.2f" % S_CENTRAL
M += ["", "## 4. A measured 2027 power count (US power switched on, our basis)", "",
      "Likelihood from the model's own runs (%d cells re-run and checked, %d runs each). Central measurement error s_m = %.2f." % (
          PART_B["cells_checked"], PART_B["runs_per_cell"], S_CENTRAL), "",
      "| Count, GW | Weight on slow power | 2027 | 2028 | 2029 | 2030 |", "|---|---|---|---|---|---|"]
for row in PB["rows"][key]:
    if row["reading_gw"] in (16, 18, 20, 21, 22, 23, 24, 25, 26, 27, 28, 30, 33, 36, 40):
        M.append("| %s | %s | %s |" % (gw(row["reading_gw"]), pc(row["w_slow"]), " | ".join(pc(row["p_chips_bind"][str(y)]) for y in YEARS[1:])))
M += ["", "Count at which each year turns (GW):", "", "| s_m | 2027 | 2028 | 2029 | 2030 | 2028, world level only |", "|---|---|---|---|---|---|"]
for s in S_M:
    k2 = "%.2f" % s
    M.append("| %.2f | %s | %s |" % (s, " | ".join(gw(PB["turn"][k2][str(y)]) for y in YEARS[1:]), gw(PB["world_level_turn"][k2]["2028"])))
pr = PB["predictive"][key]
M += ["", "What the reconciled weights expect the count to be: P10 %s, P50 %s, P90 %s GW (s_m %.2f). Chance that it falls below "
      "the 2028 turn: %s; chance that it reaches the 2027 turn: %s. The hand-set signposts: 23 GW or less (chance %s), 26 GW or "
      "more (chance %s)." % (gw(pr["p10_p50_p90_gw"][0]), gw(pr["p10_p50_p90_gw"][1]), gw(pr["p10_p50_p90_gw"][2]), S_CENTRAL,
                              pc(pr["p_below_turn_2028"]), pc(pr["p_at_or_above_turn_2027"]), pc(pr["p_below_23"]), pc(pr["p_at_or_above_26"]))]
PC = PART_B["chips"]
M += ["", "## 5. A measured 2027 chip count (global chips shipped, our basis)", "",
      "| Count, GW | Weight on ample money | 2027 | 2028 | 2029 | 2030 |", "|---|---|---|---|---|---|"]
for row in PC["rows"][key]:
    if row["reading_gw"] in (32, 36, 40, 41, 44, 48, 50, 54, 58):
        M.append("| %s | %s | %s |" % (gw(row["reading_gw"]), pc(row["w_ample"]), " | ".join(pc(row["p_chips_bind"][str(y)]) for y in YEARS[1:])))
M += ["", "Count at which each year turns (GW):", "", "| s_m | 2027 | 2028 | 2029 | 2030 |", "|---|---|---|---|---|"]
for s in S_M:
    k2 = "%.2f" % s
    M.append("| %.2f | %s |" % (s, " | ".join(gw(PC["turn"][k2][str(y)]) for y in YEARS[1:])))
prc = PC["predictive"][key]
M += ["", "What the reconciled weights expect: P10 %s, P50 %s, P90 %s GW; chance of a count above the 2028 turn: %s." % (
    gw(prc["p10_p50_p90_gw"][0]), gw(prc["p10_p50_p90_gw"][1]), gw(prc["p10_p50_p90_gw"][2]),
    "-" if prc["p_above_turn_2028"] is None else pc(prc["p_above_turn_2028"])), ""]
open(md_path, "w", encoding="utf-8").write("\n".join(M))
print("weights_breakeven: cells checked %d; 2028 turns at a = %s (b held), b = %s (a held); 2028 power-count turn %s GW (s_m %.2f)" % (
    len(CHECK), pc(PART_A["years"]["2028"]["a_turn_at_b_now"]), pc(PART_A["years"]["2028"]["b_turn_at_a_now"]), gw(PB["turn"][key]["2028"]), S_CENTRAL))
