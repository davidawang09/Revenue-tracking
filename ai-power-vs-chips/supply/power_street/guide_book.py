#!/usr/bin/env python3
"""
WP99 (2026-12-19): what the January capex guides do to the book.
WP100 (2026-12-19): Micron's memory case now moves inside each world with the guide's chips (step 4).

Question: the 2027 capex guides of Alphabet, Amazon, Meta and Microsoft (about 28 January to 4 February 2027) are the
first hard money signal. WP98 (recon/capex_guide_reading.py) measured what their sum does to the call. What does it do
to the ten names of the book check (supply/power_street/book_check.py): whose return moves, by how much, and at which
guide sum does a name cross the 10% hurdle?

Method (reading A of WP98, the central reading: the guide moves chips, not the power build)
  1. Weights. The guide moves only the money axis of the book's four worlds. The weight on the money-ample worlds is
     WP98's w_ample at each guide sum. The power axis keeps the book's split, which is the same in both money worlds
     (power arrives 65%, slow 35%; checked), so the weights stay a product of the two axes.
  2. Inside each world. The guide also moves the chips inside each chip world (WP98's posterior chip P50s). The rent
     model builds each world's volume from the weighted mean of its cells' chip medians (gap model recon grid); here each
     chip world's cell median moves by the ratio of its posterior P50 to its prior P50 (2027 and 2028; the at-capacity
     world's 2028 chips are its 2027 chips times growth, so they move by its 2027 ratio), and the money group's mean is
     re-weighted by the posterior chip-world weights. Nvidia's and Broadcom's world revenue paths scale with that ratio
     (2027 by the 2027 ratio; 2028-2030 by the 2028 ratio, held), with the excess margin kept; each check's own value and
     return code (run without its output step) solves the return and the level. Variant: no change after 2028.
  3. Our map. The book's groups read our P50 path, the 'ours' chip world; at each guide sum it moves by that world's
     ratios.
  4. Micron (WP100). Each world carries one case of the memory check (supply/dram/street_check.py: base, makers or bear).
     Inside each world the case now moves with its money group's chip ratio, at the memory model's own response to the
     chip count (supply/dram/build_dram.py, chip_response_by_case: the arc elasticity of each series from the gap model's
     P10 to its P90 chips, by case): in 2029-2030 the standard DRAM price and bits sold and the HBM bits sold and price;
     2027-2028 stay on contracts and the makers' plans (TrendForce's price paths, the planned HBM bits), except the bear
     case's HBM bits, which follow the chip count one for one (as that case defines them). The makers' case does not
     respond (its demand and its HBM take are set by the makers' view). Our map moves the base case by the 'ours' ratios.
     The memory check's own value and return code (run without its output step) solves each return and level. Variants:
     weights only (WP99) and the 2029 response from 2027 (an upper bound). The power-side names (Vertiv, the turbine
     makers, the plant owners) do not move in reading A: their returns differ only by power world, or not at all (checked).
  5. Crossings: the guide sum at which a return crosses the 10% hurdle, by linear interpolation on WP98's $25B grid.
  6. Predictive: our weights' distribution of the guide sum, rebuilt for each chip world from WP98's implied-capex
     triples (a split normal in log space with the guide error added), checked against the nine points WP98 stores. The
     chance of each crossing. The mean of w_ample over that distribution must equal the prior weight (a check of the
     rebuild and of the grid).
Limits: reading B (a weak guide also slows the power build) is not mapped here; the excess margin per unit stays as it
is in each world; the 2029-2030 revenue holds the 2028 ratio (the variant drops it). Micron: the cost per bit stays on
the memory check's one path, NAND does not move, and each calendar year's response is one factor on that year's months.
Labels: returns, weights, levels, crossings and chances E; the stances in the doc are I.
Reads: recon/out/capex_guide_reading.json, recon/inputs/outside_reports.json, model/results/chip_inputs_v4.json,
model/results/gap_results_v4.json, supply/rent/out/rent_balance.json, supply/power_street/out/{book,nvda,avgo}_check.json,
and supply/power_street/{nvda,avgo}_check.py with their inputs; WP100: supply/dram/out/{dram_balance,street_check}.json and
supply/dram/street_check.py with its inputs.
Writes: supply/power_street/out/guide_book.json and supply/power_street/out/guide_book.md.
Run from ai-power-vs-chips/:  python3 -I supply/power_street/guide_book.py   (after WP98, book_check.py and the memory model)
"""
import contextlib
import io
import json
import math
import os
from decimal import Decimal, ROUND_HALF_UP
import os as _os, sys as _sys  # noqa: E401  WP109: one rounding rule for every script
_sys.path.insert(0, _os.path.join(_os.path.dirname(_os.path.abspath(__file__)), "..", "..", "lib"))
from hround import hround, hq  # noqa: E402  (lib/hround.py: round half-up on a tie, as the doc does)

ROOT = os.getcwd()


def J(p):
    with open(os.path.join(ROOT, p), encoding="utf-8") as f:
        return json.load(f)


def r4(x):
    return None if x is None else hround(float(x), 4)


def hu(x, nd=0):
    """Half-up, once, from the raw value."""
    return float(hq(Decimal(str(x)), Decimal(1).scaleb(-nd)))


CGR = J("recon/out/capex_guide_reading.json")
DB = J("recon/inputs/outside_reports.json")
CIO = J("model/results/chip_inputs_v4.json")
GAP = J("model/results/gap_results_v4.json")
RB = J("supply/rent/out/rent_balance.json")
BK = J("supply/power_street/out/book_check.json")
NVJ = J("supply/power_street/out/nvda_check.json")
AVJ = J("supply/power_street/out/avgo_check.json")

CHECKS = {}


def check(name, ok, detail=None):
    CHECKS[name] = {"ok": bool(ok), "detail": detail}


HURDLE = BK["hurdle"]
PW = BK["world_weights"]
WORLDS = list(PW)
assert set(WORLDS) == {"caps_arrives", "ample_arrives", "ample_slow", "caps_slow"}
W_AMPLE0 = PW["ample_arrives"] + PW["ample_slow"]
P_ARR = PW["caps_arrives"] / (PW["caps_arrives"] + PW["caps_slow"])
check("the book's power split is the same in both money worlds (the weights are a product of two axes)",
      abs(PW["ample_arrives"] / W_AMPLE0 - P_ARR) < 1e-9, {"p_arrives": r4(P_ARR)})
check("the book's money-ample weight equals WP98's prior", abs(W_AMPLE0 - CGR["prior"]["w_ample"]) < 1e-9,
      {"book": r4(W_AMPLE0), "wp98": CGR["prior"]["w_ample"]})


def weights(wa):
    return {"caps_arrives": (1 - wa) * P_ARR, "ample_arrives": wa * P_ARR,
            "ample_slow": wa * (1 - P_ARR), "caps_slow": (1 - wa) * (1 - P_ARR)}


check("the weights at the prior are the book's", all(abs(weights(W_AMPLE0)[w] - PW[w]) < 1e-9 for w in WORLDS))

# ---------------------------------------------------------------- 1. WP98's grid: weights and chips by chip world
WCH = DB["weights"]["reconciled"]["chips"]
CW = list(WCH)
assert CW == GAP["recon_grid"]["chip_worlds"] == ["low", "ours", "money_x1_3", "at_capacity"]
AMPLE = DB["four_worlds"]["chips"]["ample"]
GROUP = {c: ("ample" if c in AMPLE else "caps") for c in CW}
assert sorted(AMPLE) == ["at_capacity", "money_x1_3"]
check("WP98's prior money-ample weight is the reconciled chip weights' ample share",
      abs(sum(WCH[c] for c in AMPLE) - W_AMPLE0) < 1e-9)

ROWS = sorted(CGR["rows"], key=lambda x: x["guide_sum_b"])
GS = [x["guide_sum_b"] for x in ROWS]
assert all(b > a for a, b in zip(GS, GS[1:]))
G_LO, G_HI = GS[0], GS[-1]
WA = [x["w_ample"] for x in ROWS]
check("w_ample rises with the guide sum on WP98's grid", all(b >= a - 1e-4 for a, b in zip(WA, WA[1:])),
      {"first": WA[0], "last": WA[-1]})

PRIOR = {"low": (CIO["low_2027"]["chip27"][0], CIO["low_2027"]["chip28"][0]),
         "ours": (CIO["chip27"][0], CIO["chip28"][0]),
         "money_x1_3": (CIO["recon_money"]["x1_3"]["chip27"][0], CIO["recon_money"]["x1_3"]["chip28"][0]),
         "at_capacity": (CIO["chip27_plan_capped"][0], None)}

# the rent model's volume: each chip world's cell median of global chips (the same in every power world)
CELLS = GAP["recon_grid"]["cells"]
YIX = {y: GAP["years"].index(y) for y in (2027, 2028)}
CELLMED = {}
for c in CW:
    meds = {y: [CELLS[p][c][YIX[y]]["chip_global"][1] for p in CELLS] for y in (2027, 2028)}
    assert all(max(v) - min(v) < 1e-9 for v in meds.values()), (c, meds)
    CELLMED[c] = {y: meds[y][0] for y in (2027, 2028)}


def group_mean(y, wts, ratio):
    """Weighted mean of the chip worlds' cell medians in each money group. If a group has no weight left (an extreme
    guide), its mix inside the group falls back to the prior weights: the group then carries no weight in the book."""
    out = {}
    for m in ("caps", "ample"):
        cs = [c for c in CW if GROUP[c] == m]
        w_ = wts if sum(wts[c] for c in cs) > 1e-6 else WCH
        out[m] = sum(w_[c] * CELLMED[c][y] * ratio[c] for c in cs) / sum(w_[c] for c in cs)
    return out


ONE = {c: 1.0 for c in CW}
GM0 = {y: group_mean(y, WCH, ONE) for y in (2027, 2028)}
RW = RB["worlds"]["worlds"]
check("the prior group means are the rent model's world chip paths (to its 0.1 GW rounding)",
      all(abs(GM0[y]["caps" if w.startswith("caps") else "ample"] - RW[w]["chip_global_p50_gw"][str(y)]) < 0.0501
          for w in WORLDS for y in (2027, 2028)),
      {w: {str(y): [hround(GM0[y]["caps" if w.startswith("caps") else "ample"], 2), RW[w]["chip_global_p50_gw"][str(y)]]
           for y in (2027, 2028)} for w in WORLDS})


def lerp(g, key, c=None):
    """Linear interpolation of a row value on WP98's grid (c: one chip world's value); flat outside the grid."""
    def val(x):
        return x[key] if c is None else x[key][c]
    if g <= G_LO:
        return val(ROWS[0])
    if g >= G_HI:
        return val(ROWS[-1])
    i = max(k for k in range(len(GS)) if GS[k] <= g)
    if GS[i] == g:
        return val(ROWS[i])
    a, b = ROWS[i], ROWS[i + 1]
    t = (g - GS[i]) / (GS[i + 1] - GS[i])
    va, vb = val(a), val(b)
    return va + t * (vb - va)


def state(g):
    """World weights and within-world ratios at guide sum g (None = no guide)."""
    if g is None:
        wa, wch = W_AMPLE0, dict(WCH)
        r27 = r28 = dict(ONE)
    else:
        wa = lerp(g, "w_ample")
        wch = {c: lerp(g, "w_by_chip_world", c=c) for c in CW}
        r27 = {c: lerp(g, "chip27_p50_gw_by_world", c=c) / PRIOR[c][0] for c in CW}
        r28 = {c: (r27[c] if PRIOR[c][1] is None else lerp(g, "chip28_p50_gw_by_world", c=c) / PRIOR[c][1]) for c in CW}
    gm = {2027: group_mean(2027, wch, r27), 2028: group_mean(2028, wch, r28)}
    ratio = {m: {"2027": gm[2027][m] / GM0[2027][m], "2028": gm[2028][m] / GM0[2028][m]} for m in ("caps", "ample")}
    ratio["ours"] = {"2027": r27["ours"], "2028": r28["ours"]}
    return {"w_ample": wa, "weights": weights(wa), "w_by_chip_world": wch, "ratio": ratio}


# ---------------------------------------------------------------- 2. the Nvidia and Broadcom checks, run without their output step
def check_ns(rel, marker='with open(os.path.join(ROOT, "supply/power_street/out/'):
    src = open(os.path.join(ROOT, rel), encoding="utf-8").read()
    cut = src.index(marker)
    ns = {"__name__": "wp99_prefix", "__file__": os.path.join(ROOT, rel)}
    with contextlib.redirect_stdout(io.StringIO()):
        exec(compile(src[:cut], rel, "exec"), ns)
    return ns


NS = {"nvda": check_ns("supply/power_street/nvda_check.py"), "avgo": check_ns("supply/power_street/avgo_check.py")}
STORED = {"nvda": NVJ, "avgo": AVJ}
for nid, ns in NS.items():
    st = STORED[nid]
    ok = all(r4(ns["RAW"]["paths"][pid]["irr_k0"]) == r4(st["paths"][pid]["irr_k0"]) and
             r4(ns["RAW"]["paths"][pid]["irr_k1"]) == r4(st["paths"][pid]["irr_k1"]) for pid in st["paths"])
    check(f"{nid}: the check run here gives its stored returns on every path", ok)


def solve(nid, base_pid, r27, r28, after_2028=True):
    """Return (k = 0 and kept) and the level at the hurdle (k = 0), with the path's revenue scaled."""
    ns = NS[nid]
    p = ns["PATHS"][base_pid]
    sc = {y: (r27 if y == "2027" else (r28 if (after_2028 or y == "2028") else 1.0)) for y in ns["YS"]}
    tag = "_wp99"
    ns["PATHS"][tag] = ns["path"]({y: p["revenue"][y] * sc[y] for y in ns["YS"]}, p["excess"], tag)
    try:
        out = {"k0": ns["irr"](tag, 0.0), "kept": ns["irr"](tag, 1.0),
               "level_k0": ns["value"](tag, 0.0, ns["HURDLE"], ns["G_MID"]) * 1000.0 / ns["SHARES"]}
    finally:
        del ns["PATHS"][tag]
    return out


for nid in NS:
    bw = BK["names"][nid]["worlds"]
    ok = all(r4(solve(nid, "w_" + w, 1.0, 1.0)[k]) == r4(bw[w][k]) for w in WORLDS for k in ("k0", "kept"))
    check(f"{nid}: unscaled world paths give the book's world returns", ok)
    m = solve(nid, "money", 1.0, 1.0)
    check(f"{nid}: the unscaled money path gives the book's return on our map",
          r4(m["k0"]) == r4(BK["names"][nid]["k0"]) and r4(m["kept"]) == r4(BK["names"][nid]["kept"]))

# ---------------------------------------------------------------- 2b. WP100: the memory check, run without its output step
MU_NS = check_ns("supply/dram/street_check.py", 'with open(os.path.join(ROOT, "supply/dram/out/street_check.json")')
MEMJ = J("supply/dram/out/street_check.json")
CR = J("supply/dram/out/dram_balance.json")["ws25_2029_2030"]["chip_response_by_case"]
MU_WC = MU_NS["WORLD_CASE"]
assert set(MU_WC) == set(WORLDS)
_BYC = MEMJ["fiscal_2029_2030"]["buyer_return_at_price"]["by_case"]
check("micron: the memory check run here gives its stored case returns",
      all(r4(MU_NS["IRR"][c][a]) == r4(_BYC[c][a]) for c in _BYC for a in ("normal", "hold")))
MU_SERIES = {"dram_price": ("price", "dram"), "dram_bits_sold": ("vol", "dram"), "hbm_bits_sold": ("vol", "hbm"),
             "hbm_price": ("price", "hbm")}
assert all(set(CR["cases"][c][y]) == set(MU_SERIES) for c in CR["cases"] for y in CR["cases"][c])
check("the memory model's makers' case does not respond to the chip count (all its elasticities are 0)",
      all(v["elasticity"] == 0 for yv in CR["cases"]["makers"].values() for v in yv.values()))
MU_MODES = ("weights_only", "within", "from_2027")


def mu_el(case, y, series, mode):
    """The memory model's response to the chip count (arc elasticity). 2029-2030: chip_response_by_case. 2027-2028: none
    (contracts and plans), except the bear case's HBM bits, which follow the chip count. mode 'from_2027': the 2029
    response from 2027 (an upper bound)."""
    if y >= 2029:
        return CR["cases"][case][str(y)][series]["elasticity"]
    if mode == "from_2027":
        return CR["cases"][case]["2029"][series]["elasticity"]
    return 1.0 if (case == "bear" and series == "hbm_bits_sold") else 0.0


def year_of(t):
    return 2026 + (t + 6) // 12          # t = 0 is July 2026 (supply/dram/street_check.py)


assert year_of(MU_NS["t_of"](2026, 12)) == 2026 and year_of(MU_NS["t_of"](2027, 1)) == 2027 and year_of(MU_NS["N_MONTHS"] - 1) == 2030


def mu_solve(case, r27, r28, mode="within"):
    """Micron in one memory case with the chips moved by r27 (2027) and r28 (2028, held for 2029-2030): the return (k = 0
    and kept), the level at the hurdle (k = 0) and the EPS. mode: 'within' (WP100), 'from_2027' (the upper bound) or
    'weights_only' (WP99: the case does not move)."""
    ns, tag = MU_NS, "_wp100"
    c = ns["CASES"][case]
    new = {k: {pr: list(c[k][pr]) for pr in ns["PRODUCTS"]} for k in ("price", "vol")}
    if mode != "weights_only":
        for t in range(ns["N_MONTHS"]):
            y = year_of(t)
            if y < 2027:
                continue
            r = r27 if y == 2027 else r28
            for series, (kind, prod) in MU_SERIES.items():
                e = mu_el(case, y, series, mode)
                if e:
                    new[kind][prod][t] = c[kind][prod][t] * r ** e
    ns["CASES"][tag] = new
    try:
        _, op, _ = ns["maker_months"]("micron", tag)
        f_, sh, tot = ns["F_EPS"], ns["SHARES"], ns["total"]
        ns["RAW"][tag] = {k: tot(op, ts) * f_ / sh for k, ts in ns["FY"].items()}
        ns["RAW"][tag]["FY2027_rest"] = sum(tot(op, ns["FQ"][k]) for k in ("FQ2_FY27", "FQ3_FY27", "FQ4_FY27")) * f_ / sh
        ns["NORMAL"][tag] = {k: ns["normal_op"]("micron", tag, ns["FY"][k]) * f_ / sh for k in ("FY2029", "FY2030")}
        out = {"k0": ns["irr_ours"](tag, "normal"), "kept": ns["irr_ours"](tag, "hold"),
               "level_k0": ns["value_ours"](tag, *ns["CEN"], "normal"),
               "eps": {k: ns["RAW"][tag][k] for k in ("FY2028", "FY2029", "FY2030")}}
    finally:
        for d_ in (ns["CASES"], ns["RAW"], ns["NORMAL"]):
            d_.pop(tag, None)
    return out


_M1 = {w: mu_solve(MU_WC[w], 1.0, 1.0) for w in WORLDS}
_MB = BK["names"]["mu"]
check("micron: unmoved cases give the book's world returns and levels",
      all(r4(_M1[w]["k0"]) == r4(_MB["worlds"][w]["k0"]) and r4(_M1[w]["kept"]) == r4(_MB["worlds"][w]["kept"])
          and abs(_M1[w]["level_k0"] - _MB["lv"]["worlds_k0"][w]) < 1e-3 for w in WORLDS))
_UP = {c: mu_solve(c, 1.05, 1.05)["level_k0"] - mu_solve(c, 1.0, 1.0)["level_k0"] for c in ("base", "bear", "makers")}
check("micron: 5% more chips raise the base and bear cases' value and leave the makers' case as it is",
      _UP["base"] > 0 and _UP["bear"] > 0 and abs(_UP["makers"]) < 1e-9, {c: r4(v) for c, v in _UP.items()})

# ---------------------------------------------------------------- 3. every name at a guide sum
NAMES = list(BK["names"])
SCALED = ("nvda", "avgo")


def group_of(k0, kept):
    return "clears" if k0 >= HURDLE else ("only_if_rent_lasts" if kept >= HURDLE else "does_not_clear")


def at(g, after_2028=True, mu_mode="within"):
    s = state(g)
    wt = s["weights"]
    names = {}
    for nid in NAMES:
        nb = BK["names"][nid]
        if nid in SCALED:
            wr = {w: solve(nid, "w_" + w, s["ratio"]["caps" if w.startswith("caps") else "ample"]["2027"],
                           s["ratio"]["caps" if w.startswith("caps") else "ample"]["2028"], after_2028) for w in WORLDS}
            mp = solve(nid, "money", s["ratio"]["ours"]["2027"], s["ratio"]["ours"]["2028"], after_2028)
            p50 = {"k0": mp["k0"], "kept": mp["kept"]}
            lvl = sum(wt[w] * wr[w]["level_k0"] for w in WORLDS)
        elif nid == "mu" and mu_mode != "weights_only":
            grp = {w: ("caps" if w.startswith("caps") else "ample") for w in WORLDS}
            wr = {w: mu_solve(MU_WC[w], s["ratio"][grp[w]]["2027"], s["ratio"][grp[w]]["2028"], mu_mode) for w in WORLDS}
            mp = mu_solve("base", s["ratio"]["ours"]["2027"], s["ratio"]["ours"]["2028"], mu_mode)
            p50 = {"k0": mp["k0"], "kept": mp["kept"]}
            lvl = sum(wt[w] * wr[w]["level_k0"] for w in WORLDS)
        else:
            wr = {w: dict(nb["worlds"][w]) for w in WORLDS}
            p50 = {"k0": nb["k0"], "kept": nb["kept"]}
            lv = nb.get("lv") or {}
            lvl = sum(wt[w] * lv["worlds_k0"][w] for w in WORLDS) if lv.get("worlds_k0") else None
        wtd = {k: sum(wt[w] * wr[w][k] for w in WORLDS) for k in ("k0", "kept")}
        names[nid] = {"weighted": wtd, "p50": p50, "group_p50": group_of(p50["k0"], p50["kept"]),
                      "group_weighted": group_of(wtd["k0"], wtd["kept"]), "level_weighted_k0": lvl,
                      "worlds": {w: {"k0": wr[w]["k0"], "kept": wr[w]["kept"]} for w in WORLDS}}
    return {"guide_sum_b": g, "w_ample": s["w_ample"], "weights": wt, "w_by_chip_world": s["w_by_chip_world"],
            "ratio": s["ratio"], "names": names}


PRIOR_AT = at(None)
_D_RET = max(abs(PRIOR_AT["names"][n]["weighted"][k] - BK["names"][n]["weighted"][k]) for n in NAMES for k in ("k0", "kept"))
_D_LV = max(abs(PRIOR_AT["names"][n]["level_weighted_k0"] - BK["names"][n]["lv"]["weighted_k0"]) for n in NAMES
            if PRIOR_AT["names"][n]["level_weighted_k0"] is not None)
# the book stores 4 decimals: a weight-sum of stored world returns can differ from the stored weighted return by 1e-4
check("with no guide every name's weighted return and level are the book's (to the book's 4 decimals)",
      _D_RET <= 1.0001e-4 and _D_LV < 1e-3, {"max_return_diff": _D_RET, "max_level_diff": _D_LV})

GRID = [at(g) for g in GS]
MOVERS = [n for n in NAMES if max(abs(x["names"][n]["weighted"]["k0"] - PRIOR_AT["names"][n]["weighted"]["k0"]) for x in GRID) > 1e-6]
STILL = [n for n in NAMES if n not in MOVERS]
check("the power-side names do not move in reading A",
      all(BK["names"][n]["side"] == "power" for n in STILL) and set(MOVERS) == {"nvda", "avgo", "mu"},
      {"movers": MOVERS, "still": STILL})

# ---------------------------------------------------------------- 4. crossings of the hurdle
MEASURES = (("weighted", "k0"), ("weighted", "kept"), ("p50", "k0"), ("p50", "kept"))


def crossings(nid, h=None):
    h = HURDLE if h is None else h
    out = []
    for blk, k in MEASURES:
        v = [x["names"][nid][blk][k] for x in GRID]
        for i in range(len(GS) - 1):
            a, b = v[i] - h, v[i + 1] - h
            if a == 0 or (a < 0) != (b < 0):
                t = 0.0 if a == 0 else a / (a - b)
                out.append({"measure": blk + " " + k, "guide_sum_b": GS[i] + t * (GS[i + 1] - GS[i]),
                            "direction": "rises above" if b > a else "falls below"})
    return out


CROSS = {n: crossings(n) for n in MOVERS}
BAND = BK["hurdle_band"]["hurdles"] if isinstance(BK.get("hurdle_band"), dict) and "hurdles" in BK["hurdle_band"] else [0.08, 0.09, 0.10, 0.11, 0.12]
CROSS_BAND = {f"{h:.2f}": {n: crossings(n, h) for n in MOVERS} for h in BAND}

# ---------------------------------------------------------------- 5. our weights' distribution of the guide sum
TRI = CGR["implied_capex_by_world_p10_p50_p90_b"]
SG = CGR["s_g_central"]
Z90 = 1.2815515655446004


def Phi(x):
    return 0.5 * (1.0 + math.erf(x / math.sqrt(2.0)))


def pred_cdf(g):
    """P(guide sum <= g) under the reconciled chip weights: a split normal in log space per world, guide error added."""
    s = 0.0
    x = math.log(g)
    for c in CW:
        p10, p50, p90 = TRI[c]
        mu = math.log(p50)
        sig = (mu - math.log(p10)) / Z90 if x < mu else (math.log(p90) - mu) / Z90
        s += WCH[c] * Phi((x - mu) / math.sqrt(sig ** 2 + SG ** 2))
    return s


PR = CGR["predictive"]
CDF_POINTS = [(PR["p10_p50_p90_b"][0], 0.10), (PR["p10_p50_p90_b"][1], 0.50), (PR["p10_p50_p90_b"][2], 0.90),
              (1055.0, PR["p_at_or_below_1055"]), (1100.0, PR["p_at_or_below_1100"]), (1225.0, 1 - PR["p_at_or_above_1225"]),
              (CGR["turn_2027_central"], PR["p_at_or_below_turn_2027_a"]),
              (CGR["turn_2028_central"], 1 - PR["p_at_or_above_turn_2028_a"]),
              (CGR["turn_2028_b"], 1 - PR["p_at_or_above_turn_2028"])]
CDF_ERR = max(abs(pred_cdf(g) - p) for g, p in CDF_POINTS)
check("the rebuilt distribution of the guide sum matches WP98's nine stored points within 0.5 points", CDF_ERR < 0.005,
      {"max_abs_error": r4(CDF_ERR)})

# the mean of w_ample over the distribution must equal the prior (Bayes: the expected posterior is the prior)
LO_, HI_, NSTEP = math.log(600.0), math.log(2600.0), 4000
EW, ER = 0.0, {n: {k: 0.0 for k in ("k0", "kept")} for n in MOVERS}
prev = pred_cdf(600.0)
mid_pts = []
for i in range(NSTEP):
    g1 = math.exp(LO_ + (HI_ - LO_) * (i + 1) / NSTEP)
    c1 = pred_cdf(g1)
    gm = math.exp(LO_ + (HI_ - LO_) * (i + 0.5) / NSTEP)
    mid_pts.append((gm, c1 - prev))
    prev = c1
MASS = sum(p for _, p in mid_pts)
EW = sum(p * lerp(g, "w_ample") for g, p in mid_pts) / MASS
check("the expected money-ample weight after the guide equals the prior within 1 point", abs(EW - W_AMPLE0) < 0.01,
      {"expected": r4(EW), "prior": W_AMPLE0, "mass_600_2600": r4(MASS)})

# the weight channel alone is linear in w_ample, so its expected weighted return equals the book's; the money path inside
# each world is not linear, so with both channels the expected return can differ a little from the book's: measured here
WGRID = [(g, p) for g, p in mid_pts if p > 1e-7]
EXP_BOTH = {}
for n in MOVERS:
    tot = {"k0": 0.0, "kept": 0.0}
    # integrate on WP98's grid cells (the return is computed at grid points and interpolated)
    vals = {k: [x["names"][n]["weighted"][k] for x in GRID] for k in ("k0", "kept")}
    for g, p in WGRID:
        gg = min(max(g, G_LO), G_HI)
        i = max(k for k in range(len(GS)) if GS[k] <= gg)
        j = min(i + 1, len(GS) - 1)
        t = 0.0 if j == i else (gg - GS[i]) / (GS[j] - GS[i])
        for k in ("k0", "kept"):
            tot[k] += p * (vals[k][i] + t * (vals[k][j] - vals[k][i]))
    EXP_BOTH[n] = {k: tot[k] / MASS for k in ("k0", "kept")}


def p_beyond(g, direction):
    """Chance that the guide sum lands where the measure is above the hurdle (rises above: at or above g)."""
    c = pred_cdf(g)
    return 1.0 - c if direction == "rises above" else c


for n in MOVERS:
    for x in CROSS[n]:
        x["p_above_hurdle_side"] = p_beyond(x["guide_sum_b"], x["direction"])
        x["p_below_hurdle_side"] = 1.0 - x["p_above_hurdle_side"]
for hk in CROSS_BAND:
    for n in MOVERS:
        for x in CROSS_BAND[hk][n]:
            x["p_above_hurdle_side"] = p_beyond(x["guide_sum_b"], x["direction"])

# ---------------------------------------------------------------- 5b. WP100: Micron in each mode, on the grid
# weights_only = WP99 (the memory case does not move inside a world); within = WP100; from_2027 = the upper bound
MU_GRID = {"within": [x["names"]["mu"] for x in GRID]}
for md in ("weights_only", "from_2027"):
    MU_GRID[md] = [at(g, mu_mode=md)["names"]["mu"] for g in GS]


def cross_list(vals, h):
    out = []
    for i in range(len(GS) - 1):
        a, b = vals[i] - h, vals[i + 1] - h
        if a == 0 or (a < 0) != (b < 0):
            t = 0.0 if a == 0 else a / (a - b)
            g_ = GS[i] + t * (GS[i + 1] - GS[i])
            d_ = "rises above" if b > a else "falls below"
            pa = p_beyond(g_, d_)
            out.append({"guide_sum_b": g_, "direction": d_, "p_above_hurdle_side": pa, "p_below_hurdle_side": 1.0 - pa})
    return out


MU_CROSS = {md: {blk + " " + k: cross_list([x[blk][k] for x in MU_GRID[md]], HURDLE) for blk, k in MEASURES} for md in MU_MODES}
check("micron: the within-world grid is the main grid's Micron",
      all(abs(MU_CROSS["within"]["weighted k0"][i]["guide_sum_b"] - x["guide_sum_b"]) < 1e-9
          for i, x in enumerate(c for c in CROSS["mu"] if c["measure"] == "weighted k0")))
MU_MOVE = {k: max(abs(a["weighted"][k] - b["weighted"][k]) for a, b in zip(MU_GRID["within"], MU_GRID["weights_only"]))
           for k in ("k0", "kept")}
MU_MOVE_MID = {k: max(abs(a["weighted"][k] - b["weighted"][k]) for g, a, b in zip(GS, MU_GRID["within"], MU_GRID["weights_only"])
                      if 1000.0 <= g <= 1300.0) for k in ("k0", "kept")}

# ---------------------------------------------------------------- 6. named points
POINTS = [("no_guide", None, "no guide (the book now)"),
          ("g950", 950.0, "a weak guide"),
          ("g1000", 1000.0, "a round $1,000B"),
          ("turn_2027", CGR["turn_2027_central"], "the 2027 turn of WP98"),
          ("our_modes", 1055.0, "our four modes; the caps signpost"),
          ("consensus", 1100.0, "about the consensus"),
          ("pred_p50", PR["p10_p50_p90_b"][1], "the middle of our weights' distribution"),
          ("turn_2028", CGR["turn_2028_central"], "the 2028 turn of WP98"),
          ("ample_signpost", 1225.0, "the ample signpost"),
          ("g1300", 1300.0, "a strong guide")]
PTS = {}
for pid, g, lab in POINTS:
    a = at(g)
    a["label"] = lab
    b = at(g, after_2028=False)
    a["variant_no_change_after_2028"] = {n: {"weighted": b["names"][n]["weighted"], "p50": b["names"][n]["p50"]} for n in SCALED}
    a["mu_modes"] = {"within": a["names"]["mu"], **{md: at(g, mu_mode=md)["names"]["mu"] for md in ("weights_only", "from_2027")}}
    PTS[pid] = a

# Micron's weighted return at k = 0 sits near the hurdle with no guide: say so
MU_GAP = PRIOR_AT["names"]["mu"]["weighted"]["k0"] - HURDLE
check("the expected weighted return over the guide is the book's for each moving name (to 0.1 point)",
      all(abs(EXP_BOTH[n][k] - BK["names"][n]["weighted"][k]) < 0.001 for n in MOVERS for k in ("k0", "kept")),
      {n: {k: r4(EXP_BOTH[n][k] - BK["names"][n]["weighted"][k]) for k in ("k0", "kept")} for n in MOVERS})
check("the turns and our points are in order", PTS["turn_2027"]["guide_sum_b"] < 1055 < 1100 < PTS["turn_2028"]["guide_sum_b"] < 1225)
check("the within-world ratios are 1 with no guide", all(abs(v - 1) < 1e-12 for m in PRIOR_AT["ratio"].values() for v in m.values()))


def disp_pct(x, nd=1):
    return None if x is None else hu(Decimal(str(x)) * 100, nd)


def disp_ret(x):
    """A return in percent to one decimal; a value that shows as the hurdle but is on the other side of it shows more
    decimals (the rounding-edge rule of WP93, applied at the hurdle)."""
    d = disp_pct(x, 1)
    for nd in (2, 3):
        if d == disp_pct(HURDLE, 1) and abs(x - HURDLE) > 1e-12:
            d = disp_pct(x, nd)
    return d


def disp_point(p):
    return {"guide_sum_b": None if p["guide_sum_b"] is None else hu(p["guide_sum_b"], 0), "w_ample_pct": disp_pct(p["w_ample"], 0),
            "w_ours_chip_world_pct": disp_pct(p["w_by_chip_world"]["ours"], 0),
            "ratio_pct": {m: {y: hu((Decimal(str(v)) - 1) * 100, 1) for y, v in d.items()} for m, d in p["ratio"].items()},
            "names": {n: {"weighted_pct": {k: disp_ret(v) for k, v in p["names"][n]["weighted"].items()},
                          "p50_pct": {k: disp_ret(v) for k, v in p["names"][n]["p50"].items()},
                          "group_p50": p["names"][n]["group_p50"], "group_weighted": p["names"][n]["group_weighted"],
                          "level_weighted_k0": None if p["names"][n]["level_weighted_k0"] is None else hu(p["names"][n]["level_weighted_k0"], 2),
                          "level_move_from_price_pct": disp_pct(p["names"][n]["level_weighted_k0"] / BK["names"][n]["price"] - 1)}
                      for n in MOVERS}}


def disp_chances(x):
    a, b = disp_pct(x["p_above_hurdle_side"], 0), disp_pct(x["p_below_hurdle_side"], 0)
    if a + b != 100:  # a rounding edge: show one more decimal
        a, b = disp_pct(x["p_above_hurdle_side"], 1), disp_pct(x["p_below_hurdle_side"], 1)
    return a, b


DISPLAY = {"_about": "Values the doc and the report show, rounded half-up once from the raw values (percent to one decimal; "
                     "guide sums to $1B; levels to $0.01).",
           "points": {pid: disp_point(PTS[pid]) for pid, _, _ in POINTS},
           "crossings": {n: [{"measure": x["measure"], "guide_sum_b": hu(x["guide_sum_b"], 0), "direction": x["direction"],
                              "p_pct": disp_chances(x)[0], "p_other_side_pct": disp_chances(x)[1]} for x in CROSS[n]] for n in MOVERS},
           "crossings_band": {hk: {n: [{"measure": x["measure"], "guide_sum_b": hu(x["guide_sum_b"], 0), "direction": x["direction"],
                                        "p_pct": disp_pct(x["p_above_hurdle_side"], 0)} for x in CROSS_BAND[hk][n]] for n in MOVERS}
                              for hk in CROSS_BAND},
           "variant_no_change_after_2028_pct": {pid: {n: {blk: {k: disp_pct(v) for k, v in PTS[pid]["variant_no_change_after_2028"][n][blk].items()}
                                                          for blk in ("weighted", "p50")} for n in SCALED} for pid, _, _ in POINTS},
           "expected_both_channels_pct": {n: {k: disp_pct(v) for k, v in EXP_BOTH[n].items()} for n in EXP_BOTH}}


DISPLAY["grid"] = [{"guide_sum_b": hu(x["guide_sum_b"], 0), "w_ample_pct": disp_pct(x["w_ample"], 0),
                    "names": {n: {"weighted_pct": {k: disp_ret(v) for k, v in x["names"][n]["weighted"].items()}}
                              for n in MOVERS}} for x in GRID]
_GP = {d["guide_sum_b"]: d for d in DISPLAY["grid"]}
_GM = [(pid, d) for pid, d in DISPLAY["points"].items() if d["guide_sum_b"] is not None and d["guide_sum_b"] in _GP]
check("the chart rows (display grid) show the same returns as the named points where the sums meet",
      len(_GM) >= 3 and all(_GP[d["guide_sum_b"]]["names"][n]["weighted_pct"] == d["names"][n]["weighted_pct"]
                            and _GP[d["guide_sum_b"]]["w_ample_pct"] == d["w_ample_pct"] for pid, d in _GM for n in MOVERS),
      {"points_on_grid": [pid for pid, _ in _GM]})


def rnd(o):
    if isinstance(o, float):
        return r4(o)
    if isinstance(o, dict):
        return {k: rnd(v) for k, v in o.items()}
    if isinstance(o, list):
        return [rnd(v) for v in o]
    return o


def mu_disp(x):
    return {"weighted_pct": {k: disp_ret(v) for k, v in x["weighted"].items()},
            "p50_pct": {k: disp_ret(v) for k, v in x["p50"].items()},
            "level_weighted_k0": hu(x["level_weighted_k0"], 2), "group_weighted": x["group_weighted"]}


DISPLAY["micron_modes"] = {
    "points": {pid: {md: mu_disp(PTS[pid]["mu_modes"][md]) for md in MU_MODES} for pid, _, _ in POINTS},
    "crossings": {md: {m_: [{"guide_sum_b": hu(x["guide_sum_b"], 0), "direction": x["direction"],
                             "p_pct": disp_chances(x)[0], "p_other_side_pct": disp_chances(x)[1]} for x in xs]
                       for m_, xs in MU_CROSS[md].items()} for md in MU_MODES},
    "max_within_move_pts": {k: hu(Decimal(str(v)) * 100, 1) for k, v in MU_MOVE.items()},
    "max_within_move_1000_1300_pts": {k: hu(Decimal(str(v)) * 100, 1) for k, v in MU_MOVE_MID.items()}}
check("micron: with no guide the three modes show the same returns",
      len({str(DISPLAY["micron_modes"]["points"]["no_guide"][md]["weighted_pct"]) for md in MU_MODES}) == 1)
check("micron: the within-world points are the main table's Micron",
      all(DISPLAY["micron_modes"]["points"][pid]["within"]["weighted_pct"] == DISPLAY["points"][pid]["names"]["mu"]["weighted_pct"]
          for pid, _, _ in POINTS))

MU_OUT = {
    "_about": "WP100 (2026-12-19): Micron's memory case moves inside each world with the guide's chips, at the memory model's "
              "own response to the chip count (supply/dram/out/dram_balance.json, ws25_2029_2030.chip_response_by_case). "
              "Modes: weights_only (WP99), within (WP100, the main tables), from_2027 (the 2029 response from 2027: an upper "
              "bound). E.",
    "rule": "Each world's memory case (caps_arrives and ample_slow: base; ample_arrives: makers; caps_slow: bear) with its money "
            "group's chip ratio r (2027; 2028 held for 2029-2030): each series times r to the case's elasticity. 2029-2030: "
            "standard DRAM average price and bits sold, HBM bits sold and price. 2027-2028: no move (contracts and plans), "
            "except the bear case's HBM bits (elasticity 1). Our map: the base case with the 'ours' ratios.",
    "world_case": MU_WC,
    "elasticities_used": {md: {c: {str(y): {sr: mu_el(c, y, sr, md) for sr in MU_SERIES} for y in (2027, 2028, 2029, 2030)}
                               for c in ("base", "bear", "makers")} for md in ("within", "from_2027")},
    "grid": rnd({md: [{"guide_sum_b": g, "weighted": x["weighted"], "p50": x["p50"], "level_weighted_k0": x["level_weighted_k0"]}
                      for g, x in zip(GS, MU_GRID[md])] for md in MU_MODES}),
    "crossings": rnd(MU_CROSS),
    "max_within_move": rnd(MU_MOVE),
    "max_within_move_1000_1300": rnd(MU_MOVE_MID),
}


OUT = {
    "_about": "WP99 (2026-12-19): what the January capex guides do to the book. Reading A of WP98 (the guide moves chips, not "
              "the power build) mapped into the book check's four worlds: the weights move on the money axis; inside each "
              "world the money path of Nvidia and Broadcom moves with WP98's posterior chips, and (WP100) Micron's memory "
              "case moves at the memory model's response to the chip count. Returns, weights, levels, crossings and "
              "chances E. See supply/power_street/guide_book.py.",
    "as_of": BK["as_of"],              # WP142: the book check's date (it was set here as 2026-12-19)
    "hurdle": HURDLE,
    "basis": {"reading": "A (central) of recon/capex_guide_reading.py", "p_power_arrives": r4(P_ARR), "w_ample_prior": W_AMPLE0,
              "inputs": ["recon/out/capex_guide_reading.json", "recon/inputs/outside_reports.json", "model/results/chip_inputs_v4.json",
                         "model/results/gap_results_v4.json", "supply/rent/out/rent_balance.json",
                         "supply/power_street/out/book_check.json", "supply/power_street/out/nvda_check.json",
                         "supply/power_street/out/avgo_check.json", "supply/power_street/nvda_check.py",
                         "supply/power_street/avgo_check.py", "supply/dram/out/dram_balance.json",
                         "supply/dram/out/street_check.json", "supply/dram/street_check.py"],
              "inside_worlds": "Nvidia and Broadcom: each world's revenue path times the ratio of its money group's posterior "
                               "chip mean to the prior (2027; 2028 held for 2029-2030), excess margin kept. Micron (WP100): "
                               "each world's memory case moves with the same ratio at the memory model's response to the chip "
                               "count (2029-2030; in 2027-2028 only the bear case's HBM bits); see micron_inside_worlds. "
                               "Power-side names: no move in reading A.",
              "limits": "Reading B (a weak guide also slows power) is not mapped. The margin per unit stays as in each world. "
                        "The variant holds the revenue after 2028 at the world's path. Micron: one cost path per bit; NAND "
                        "does not move; one factor per calendar year."},
    "movers": MOVERS,
    "still": STILL,
    "group_means_prior_gw": {str(y): {m: r4(v) for m, v in GM0[y].items()} for y in GM0},
    "grid": rnd([{"guide_sum_b": x["guide_sum_b"], "w_ample": x["w_ample"], "ratio": x["ratio"],
                  "names": {n: {k: x["names"][n][k] for k in ("weighted", "p50", "group_p50", "group_weighted", "level_weighted_k0")}
                            for n in MOVERS}} for x in GRID]),
    "points": rnd({pid: {"label": PTS[pid]["label"], "guide_sum_b": PTS[pid]["guide_sum_b"], "w_ample": PTS[pid]["w_ample"],
                         "weights": PTS[pid]["weights"], "w_by_chip_world": PTS[pid]["w_by_chip_world"], "ratio": PTS[pid]["ratio"],
                         "names": {n: PTS[pid]["names"][n] for n in MOVERS},
                         "variant_no_change_after_2028": PTS[pid]["variant_no_change_after_2028"]} for pid, _, _ in POINTS}),
    "crossings": rnd(CROSS),
    "crossings_band": rnd(CROSS_BAND),
    "prices": {n: {"price": BK["names"][n]["price"], "date": BK["names"][n]["price_date"]} for n in MOVERS},
    "predictive": rnd({"cdf_max_abs_error": CDF_ERR, "expected_w_ample": EW, "mass_600_2600": MASS,
                       "expected_weighted_both_channels": EXP_BOTH,
                       "book_weighted": {n: BK["names"][n]["weighted"] for n in EXP_BOTH},
                       "x1_3_world_implied_p50_b": TRI["money_x1_3"][1],
                       "micron_weighted_k0_minus_hurdle_no_guide": MU_GAP}),
    "micron_inside_worlds": MU_OUT,
    "display": DISPLAY,
    "checks": CHECKS,
    "checks_failed": [k for k, v in CHECKS.items() if not v["ok"]],
}

with open(os.path.join(ROOT, "supply/power_street/out/guide_book.json"), "w", encoding="utf-8") as f:
    json.dump(OUT, f, indent=1, ensure_ascii=False)
    f.write("\n")

# ---------------------------------------------------------------- markdown
NM = {n: BK["names"][n]["name"] for n in NAMES}


def f1(x):
    """One decimal, or more where the rounding-edge rule gave more."""
    return f"{x:.1f}" if abs(x * 10 - round(x * 10)) < 1e-9 else f"{x}"

L = ["# What the January capex guides do to the book (WP99 and WP100, 2026-12-19)", "",
     "Reading A of WP98: the guide sum moves the weight on the money-ample worlds and the money path inside each world. "
     "Returns a year at today's price against the 10% hurdle [E]. Weighted = over the four worlds at the weights after the "
     "guide; our map = our P50 path after the guide. Power-side names do not move: " + ", ".join(NM[n] for n in STILL) + ".", "",
     "Our map reads the 'ours' chip world; far above our modes that world keeps little weight (in brackets after the "
     "money-ample weight), so read the weighted columns there.", "",
     "| Guide sum | Money-ample weight (ours world) | " + " | ".join(f"{NM[n]} weighted k=0 / kept" for n in MOVERS) + " | " +
     " | ".join(f"{NM[n]} our map k=0 / kept" for n in SCALED) + " |",
     "| --- | --- | " + " | ".join("---" for _ in MOVERS) + " | " + " | ".join("---" for _ in SCALED) + " |"]
for pid, _, lab in POINTS:
    d = DISPLAY["points"][pid]
    gtxt = lab if d["guide_sum_b"] is None else f"${d['guide_sum_b']:,.0f}B ({lab})"
    cells = [f"{f1(d['names'][n]['weighted_pct']['k0'])}% / {f1(d['names'][n]['weighted_pct']['kept'])}%" for n in MOVERS]
    cells += [f"{f1(d['names'][n]['p50_pct']['k0'])}% / {f1(d['names'][n]['p50_pct']['kept'])}%" for n in SCALED]
    L.append(f"| {gtxt} | {d['w_ample_pct']:.0f}% ({d['w_ours_chip_world_pct']:.0f}%) | " + " | ".join(cells) + " |")
L += ["", "Buy level (world-weighted value per share at 10% with no rent after 2030) and its move from today's price [E]:", "",
      "| Guide sum | " + " | ".join(f"{NM[n]} (price {BK['names'][n]['price']:,.2f})" for n in MOVERS) + " |",
      "| --- | " + " | ".join("---" for _ in MOVERS) + " |"]
for pid, _, lab in POINTS:
    d = DISPLAY["points"][pid]
    gtxt = lab if d["guide_sum_b"] is None else f"${d['guide_sum_b']:,.0f}B"
    L.append(f"| {gtxt} | " + " | ".join(f"{d['names'][n]['level_weighted_k0']:,.2f} ({d['names'][n]['level_move_from_price_pct']:+.1f}%)"
                                         for n in MOVERS) + " |")
L += ["", "Crossings of the 10% hurdle (guide sum; direction as the sum rises; chance under our weights that the sum lands on the "
      "side where the return is at or above 10%, and on the other side):", ""]
for n in MOVERS:
    xs = DISPLAY["crossings"][n]
    if not xs:
        L.append(f"- {NM[n]}: no crossing from ${G_LO:,.0f}B to ${G_HI:,.0f}B.")
    for x in xs:
        L.append(f"- {NM[n]}, {x['measure']}: {x['direction']} 10% at ${x['guide_sum_b']:,.0f}B "
                 f"(chance {x['p_pct']:g}%; other side {x['p_other_side_pct']:g}%).")
L += ["", "The same crossings at hurdles of 8-12% (WP79's band):", ""]
for hk, by in DISPLAY["crossings_band"].items():
    parts = []
    for n in MOVERS:
        for x in by[n]:
            parts.append(f"{NM[n]} {x['measure']} ${x['guide_sum_b']:,.0f}B ({x['p_pct']:g}%)")
    L.append(f"- {float(hk) * 100:.0f}%: " + ("; ".join(parts) if parts else "no crossing in the grid") + ".")
MM = DISPLAY["micron_modes"]
L += ["", "Micron inside each world (WP100): each world's memory case moves with its money group's chips at the memory model's "
      "own response to the chip count (2029-2030 standard DRAM price and bits, HBM bits and price; 2027-2028 only the bear "
      "case's HBM bits). Weighted k=0 / kept and the buy level [E]:", "",
      "| Guide sum | Weights only (WP99) | Inside worlds (WP100) | The 2029 response from 2027 (upper bound) |",
      "| --- | --- | --- | --- |"]
for pid, _, lab in POINTS:
    d = MM["points"][pid]
    gtxt = lab if DISPLAY["points"][pid]["guide_sum_b"] is None else f"${DISPLAY['points'][pid]['guide_sum_b']:,.0f}B"
    L.append(f"| {gtxt} | " + " | ".join(f"{f1(d[md]['weighted_pct']['k0'])}% / {f1(d[md]['weighted_pct']['kept'])}% "
                                         f"({d[md]['level_weighted_k0']:,.2f})" for md in MU_MODES) + " |")
for md, lab in (("weights_only", "weights only (WP99)"), ("within", "inside worlds (WP100)"), ("from_2027", "from 2027 (upper bound)")):
    xs = MM["crossings"][md]["weighted k0"]
    L.append(f"- Weighted k=0 crosses 10%, {lab}: " + ("; ".join(f"{x['direction']} at ${x['guide_sum_b']:,.0f}B (chance {x['p_pct']:g}%)"
                                                                  for x in xs) or "no crossing") + ".")
L.append(f"- Largest move inside the worlds on the grid: {MM['max_within_move_pts']['k0']:.1f} points at k=0, "
         f"{MM['max_within_move_pts']['kept']:.1f} points kept; from $1,000B to $1,300B: "
         f"{MM['max_within_move_1000_1300_pts']['k0']:.1f} and {MM['max_within_move_1000_1300_pts']['kept']:.1f} points.")
L += ["", "Variant (the guide moves 2027-2028 revenue only; 2029-2030 stay on each world's path), weighted k=0 / kept:", ""]
for pid, _, lab in POINTS:
    v = DISPLAY["variant_no_change_after_2028_pct"][pid]
    gtxt = lab if DISPLAY["points"][pid]["guide_sum_b"] is None else f"${DISPLAY['points'][pid]['guide_sum_b']:,.0f}B"
    L.append(f"- {gtxt}: " + "; ".join(f"{NM[n]} {v[n]['weighted']['k0']:.1f}% / {v[n]['weighted']['kept']:.1f}%" for n in SCALED) + ".")
L += ["", f"Expected weighted return over our weights' distribution of the guide sum, both channels: "
      + "; ".join(f"{NM[n]} {DISPLAY['expected_both_channels_pct'][n]['k0']:.1f}% / {DISPLAY['expected_both_channels_pct'][n]['kept']:.1f}%"
                  f" (book {disp_pct(BK['names'][n]['weighted']['k0']):.1f}% / {disp_pct(BK['names'][n]['weighted']['kept']):.1f}%)"
                  for n in EXP_BOTH) + f". Expected money-ample weight {disp_pct(EW, 1):.1f}% (prior {disp_pct(W_AMPLE0, 1):.1f}%).", ""]
L += ["", f"Checks: {len(CHECKS) - len(OUT['checks_failed'])} of {len(CHECKS)} pass; failed {OUT['checks_failed']}.", ""]
with open(os.path.join(ROOT, "supply/power_street/out/guide_book.md"), "w", encoding="utf-8") as f:
    f.write("\n".join(L))

print("movers", MOVERS, "| cdf err", r4(CDF_ERR), "| E[w_ample]", r4(EW))
for pid, _, lab in POINTS:
    d = DISPLAY["points"][pid]
    print(pid, d["guide_sum_b"], "w", d["w_ample_pct"], {n: (d["names"][n]["weighted_pct"], d["names"][n]["p50_pct"], d["names"][n]["group_weighted"]) for n in MOVERS})
for n in MOVERS:
    print(n, DISPLAY["crossings"][n])
print("expected both channels", DISPLAY["expected_both_channels_pct"])
print("micron modes crossings", {md: DISPLAY["micron_modes"]["crossings"][md]["weighted k0"] for md in MU_MODES},
      "| max move", DISPLAY["micron_modes"]["max_within_move_pts"])
print("checks failed", len(OUT["checks_failed"]), OUT["checks_failed"])
