#!/usr/bin/env python3
"""WP124: the 2028 HBM slip inside the model's own draws (the real move of the 2028 share).

WP123 (supply/hbm/hbm_slip_check.py) took the makers' planned 2028 growth out of the WS3 HBM count and compared the
count with the reconciliation's 2028 chip paths at the P50. It gave a bound: if the two high chip worlds fell to our
chip world, the reconciled 2028 share of runs in which chips are the limit would go from 57% to 66%. This script puts
the 2028 HBM cap into the chip inputs' own draws and the gap model's 20 reconciliation worlds, and gives the move
itself.

Method (model output, E):
1) HBM model: supply/hbm/build_hbm.py on its own seed, through hbm_slip_check.py's runner, in the three WP123 cases
   of 2028 HBM bit growth (makers' plan, no new HBM wafers, no growth). The stored case must give
   supply/hbm/out/hbm_balance.json and every case's 12-high cap must match hbm_slip_check.json. Per case: the 2028
   cap at 12-high stacks kept and at 8-high stacks standard (P10/P50/P90), and the rank link between the 2027 12-high
   ceiling and each 2028 cap in the model's own draws (as model/chip_inputs_v4.py measures links: Gaussian rank).
2) Chip inputs: model/chip_inputs_v4.py up to its write, on its own seed (as supply/money/money_ladder.py runs it).
   The run must give the stored model/results/chip_inputs_v4.json values that this script uses. In each draw the 2028
   HBM score = link x the draw's 2027 HBM score + sqrt(1 - link^2) x a new normal draw (seed SEED, the same draws in
   every case), and the cap is the two-piece curve through the case's P10/P50/P90, as the chip inputs treat the 2027
   HBM ceiling. Two stack rules:
     12hi    12-high stacks kept (the WP123 reading rule; the harsher rule);
     lever   the draw's share of the 8-high lever in 2027 (chip inputs: triangle 0.3/0.7/1.0) applied between the
             12-high-kept and 8-high-standard caps (8-high stacks hold a third less memory per stack).
3) 2028 chips by chip world, per draw, as the chip inputs build them, with HBM added to the physical ceilings:
   capacity = min(substrates, logic, HBM); ours = min(capacity, money); money x1.3 = min(capacity, 1.3 x money);
   low = min(capacity, the memory-tax money); at capacity = capacity (the gap model's 2028 growth from the 2027
   capped plan). Triples (p50, p10, p90) and the 2027-2028 rank link as the chip inputs store them. With no 2028 HBM
   cap (the model as stored) they give the stored values exactly (asserted).
4) Gap model: model/gap_model_v4.py up to its reconciliation grid (as supply/optics/fiber_gap_run.py). Power does not
   depend on chips and chips do not depend on the power path (asserted through the cells): five power runs and four
   chip runs give the 20 cells. With no 2028 HBM cap every stored cell comes back exactly (3 and 6 decimals). The four
   blends of recon/out/recon.json weight the six-decimal cells and round once.
5) 2029-2030: the model grows chips from the 2028 level, so a 2028 cut carries into 2029-2030 at the model's growth.
   Those years are an upper bound: HBM tools put in during 2028 add bits in 2029.

A check: it changes no stored output, and the call numbers do not move.

Usage: python3 -I supply/hbm/hbm_gap_run.py supply/hbm/out
(run from ai-power-vs-chips/, after supply/hbm/hbm_slip_check.py and recon/build_recon.py; about a minute).
Writes hbm_gap_run.json and hbm_gap_run.md.
"""
import copy
import importlib.util
import io
import contextlib
import json
import math
import os
import sys
from decimal import Decimal

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "lib"))
from hround import hround, hq, hset  # noqa: E402  (lib/hround.py: round half-up on a tie, as the doc does)

SEED = 20261221          # the new normal draws of the 2028 HBM score (E)
YEARS_OUT = ("2026", "2027", "2028", "2029", "2030")
CASES = ("plan", "no_wafers", "no_growth")
SLIP_KEY = {"plan": "stored", "no_wafers": "no_wafers", "no_growth": "no_growth"}
RULES = ("12hi", "lever")
WORLDS = ("low", "ours", "money_x1_3", "at_capacity")
BLENDS = ("inside_view", "reconciled", "outside_view", "equal_weights")
K12, K8 = "gw_cap_if_12hi_kept_p10_p50_p90", "gw_cap_if_8hi_standard_p10_p50_p90"
K27 = "hbm_at_plan_specs_p10_p50_p90"


def J(rel):
    return json.load(open(os.path.join(ROOT, rel)))


class Stored(float):
    """A store that keeps the raw value it came from (WP108): json writes the stored value; the markdown rounds once
    from .raw."""
    __slots__ = ("raw",)


def rh(x, nd=2):
    s = Stored(float(hq(Decimal(repr(float(x))), Decimal(1).scaleb(-nd))))
    s.raw = getattr(x, "raw", float(x))
    return s


def pc(x, nd=0):
    """A share as a percent with nd decimals, rounded half up once from the raw value; a store on a rounding edge
    (its last kept digit a 5 at nd + 1 decimals) shows one more decimal (the WP105 rule)."""
    d = Decimal(repr(float(getattr(x, "raw", x)))) * 100
    st = Decimal(repr(float(x))) * 100
    if (st * Decimal(10) ** nd) % 1 == Decimal("0.5"):
        nd += 1
    return "%s%%" % hq(d, Decimal(1).scaleb(-nd))


def g1(x):
    return str(hq(Decimal(repr(float(getattr(x, "raw", x)))), Decimal("0.1")))


def g2(x):
    return str(hq(Decimal(repr(float(getattr(x, "raw", x)))), Decimal("0.01")))


def exec_head(path, mark, ns):
    src = open(path, encoding="utf-8").read()
    assert src.count(mark) == 1, (path, mark)
    i = src.index(mark)
    exec(compile(src[:i], path, "exec"), ns)
    return ns


def load_module(name, path):
    sys.dont_write_bytecode = True               # no __pycache__ beside the scripts
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def one_array(seen, want, what):
    """The draws behind one stored percentile triple of the HBM model (every call that gives it must agree)."""
    hits = [x for x, r in seen if r == want and x.ndim == 1]
    assert hits, what
    for h in hits[1:]:
        assert np.array_equal(h, hits[0]), what
    return hits[0]


def main(out_dir):
    SC = J("supply/hbm/out/hbm_slip_check.json")
    HB = J("supply/hbm/out/hbm_balance.json")
    CIR = J("model/results/chip_inputs_v4.json")
    RC = J("recon/out/recon.json")
    GR = J("model/results/gap_results_v4.json")

    # ---- 1) the HBM model in the three WP123 cases ----
    slip = load_module("hbm_slip_check_copy", os.path.join(HERE, "hbm_slip_check.py"))
    inp = J("supply/hbm/inputs/hbm_inputs.json")
    plan_path = os.path.join(ROOT, "supply/accelerators/out/plan_2027.json")
    hbm = {}
    for c in CASES:
        tri_ = SC["cases"][SLIP_KEY[c]]["growth_2028_triangle"]
        x = copy.deepcopy(inp)
        x["outlook_2028"]["supply_growth_2028"] = tri_
        out, seen = slip._run_model(plan_path, x)
        if c == "plan":
            assert out == HB, "the stored case does not give the stored hbm_balance.json"
        assert out["check_2028"][K12] == SC["cases"][SLIP_KEY[c]]["gw_cap_12hi_p10_p50_p90"], c
        a27 = one_array(seen, out["ceilings_2027_facility_gw"][K27], "2027 12-high ceiling")
        a12 = one_array(seen, out["check_2028"][K12], "2028 12-high cap")
        a8 = one_array(seen, out["check_2028"][K8], "2028 8-high cap")
        hbm[c] = {"growth": tri_, "q12": out["check_2028"][K12], "q8": out["check_2028"][K8], "a27": a27, "a12": a12, "a8": a8}

    # ---- 2) the chip inputs on their own seed ----
    old_argv = sys.argv
    sys.argv = ["chip_inputs_v4.py", plan_path, os.path.join(ROOT, "supply/hbm/out/hbm_balance.json"),
                os.path.join(ROOT, "model/inputs/chip_inputs_v4.json"), os.path.join(ROOT, "model/results/_never_written.json")]
    try:
        with contextlib.redirect_stdout(io.StringIO()):
            C = exec_head(os.path.join(ROOT, "model/chip_inputs_v4.py"), 'with open(out_path, "w") as f:',
                          {"__file__": os.path.join(ROOT, "model/chip_inputs_v4.py"), "__name__": "chip_inputs_head"})
    finally:
        sys.argv = old_argv
    tri, pctc, grho = C["triple"], C["pct"], C["gauss_rho"]
    two_piece, N = C["two_piece"], int(C["N"])
    f13 = float(C["rmf"]["x1_3"])
    mt28 = float(C["mt"]["2028"])
    assert tri(C["chip27"]) == CIR["chip27"] and tri(C["chip28"]) == CIR["chip28"]
    assert pctc(C["cap28"]) == CIR["capacity_2028"]["ceiling_gw_p10_p50_p90"]
    assert tri(np.minimum(C["cap28"], C["money28"] * f13)) == CIR["recon_money"]["x1_3"]["chip28"]
    assert tri(np.minimum(C["cap28"], C["money28"] * mt28)) == CIR["low_2027"]["chip28"]
    assert hset(grho(C["chip27"], C["chip28"]), 3) == CIR["rho_chip27_chip28"]
    # the share of the 8-high lever each draw used in 2027 (the chip inputs draw it once: hbm_cap = c12 + u x (c8 - c12))
    d8 = C["c8"] - C["c12"]
    assert float(d8.min()) > 0
    lever = (C["hbm_cap"] - C["c12"]) / d8
    lo_, md_, hi_ = J("model/inputs/chip_inputs_v4.json")["chip27"]["eight_hi_lever_used"]
    assert float(lever.min()) >= lo_ - 1e-9 and float(lever.max()) <= hi_ + 1e-9
    zh = C["zh"]
    e = np.random.default_rng(SEED).standard_normal(N)

    def chips_2028(h28):
        """2028 chips by world with the HBM cap h28 (None: the model as stored)."""
        cap = np.minimum(C["sub_cap28"], C["logic_cap28"]) if h28 is None else np.minimum.reduce([C["sub_cap28"], C["logic_cap28"], h28])
        ours = np.minimum(cap, C["money28"])
        r = {"capacity": cap, "ours": ours, "money_x1_3": np.minimum(cap, C["money28"] * f13),
             "low": np.minimum(cap, C["money28"] * mt28)}
        tr = {"capacity_p10_p50_p90": pctc(cap), "ours": tri(ours), "money_x1_3": tri(r["money_x1_3"]), "low": tri(r["low"]),
              "rho_chip27_chip28": hset(grho(C["chip27"], ours), 3)}       # a set value: the gap model reads it
        if h28 is not None:
            tr["hbm_cap_p10_p50_p90"] = [rh(float(v), 2) for v in np.percentile(h28, [10, 50, 90])]   # own store: the md
            # rounds once from the raw value (a 2-dp store that ends in 5 must not be rounded again to 1 dp)
            tr["p_hbm_sets"] = {"capacity": rh(float((h28 < np.minimum(C["sub_cap28"], C["logic_cap28"])).mean()), 3),
                                "ours": rh(float(((ours == h28) & (h28 < C["money28"])).mean()), 3),
                                "money_x1_3": rh(float(((r["money_x1_3"] == h28) & (h28 < C["money28"] * f13)).mean()), 3),
                                "low": rh(float(((r["low"] == h28) & (h28 < C["money28"] * mt28)).mean()), 3)}
            tr["p50_cut_gw"] = {w: rh(float(np.median(r[k])) - float(np.median(b)), 2)
                                for w, k, b in (("capacity", "capacity", np.minimum(C["sub_cap28"], C["logic_cap28"])),
                                                ("ours", "ours", np.minimum(np.minimum(C["sub_cap28"], C["logic_cap28"]), C["money28"])),
                                                ("money_x1_3", "money_x1_3", np.minimum(np.minimum(C["sub_cap28"], C["logic_cap28"]), C["money28"] * f13)),
                                                ("low", "low", np.minimum(np.minimum(C["sub_cap28"], C["logic_cap28"]), C["money28"] * mt28)))}
        return tr

    base_tr = chips_2028(None)
    assert base_tr["ours"] == CIR["chip28"] and base_tr["capacity_p10_p50_p90"] == CIR["capacity_2028"]["ceiling_gw_p10_p50_p90"]
    assert base_tr["rho_chip27_chip28"] == CIR["rho_chip27_chip28"]
    links, trs = {}, {}
    for c in CASES:
        h = hbm[c]
        r12, r8 = grho(h["a27"], h["a12"]), grho(h["a27"], h["a8"])
        links[c] = {"12hi": rh(r12, 3), "8hi": rh(r8, 3)}
        rr = hset(r12, 3)                                # the stored link drives the draws (a set value)
        z28 = rr * zh + math.sqrt(1 - rr * rr) * e
        h12 = two_piece(z28, *h["q12"])
        h8 = two_piece(z28, *h["q8"])
        trs[(c, "12hi")] = chips_2028(h12)
        trs[(c, "lever")] = chips_2028(h12 + lever * (h8 - h12))

    # ---- 3) the gap model and its 20 worlds ----
    with contextlib.redirect_stdout(io.StringIO()):
        G = exec_head(os.path.join(ROOT, "model/gap_model_v4.py"), "RECON_GRID = None",
                      {"__file__": os.path.join(ROOT, "model/gap_model_v4.py"), "__name__": "gap_model_head"})
    for a, b in zip(G["out"]["base"], GR["base"]):
        for key in ("chip_us", "power_ai", "gap", "p_chips_bind", "idle_power_end"):
            assert a[key] == b[key], (a["year"], key, a[key], b[key])
    YEARS = G["YEARS"]
    t_of = {str(y): t for t, y in enumerate(YEARS)}
    CI = G["CI"]
    _rm = {k: v for k, v in CI["recon_money"].items() if k != "basis"}
    sap = G["scen"]["sa_like_power"]
    PW = {"sa_like": dict(grid=sap["grid"], btm_np=sap["btm_np"]), "ours": {}, "gov_pace": dict(grid=G["GOV_GRID"]),
          "pace_25gw": dict(power_mult=G["RECON_PM"]["recon_power_25gw_pace"]),
          "pace_17gw": dict(power_mult=G["RECON_PM"]["recon_power_17gw_pace"])}
    MX = RC["p_chips_bind_by_world"]
    GC = GR["recon_grid"]["cells"]
    cap27 = G["cap27"]

    def chip_worlds(tr):
        s28 = tr["capacity_p10_p50_p90"]
        g_cap = dict(G["BASE"]["growth"])
        g_cap[2] = (hset(s28[1] / cap27[0], 3), hset(s28[0] / cap27[0], 3), hset(s28[2] / cap27[0], 3))
        rho = tr["rho_chip27_chip28"]
        return {"low": dict(chip27=tuple(CI["low_2027"]["chip27"]), chip28=tuple(tr["low"]), rho28=rho),
                "ours": dict(chip28=tuple(tr["ours"]), rho28=rho),
                "money_x1_3": dict(chip27=tuple(_rm["x1_3"]["chip27"]), chip28=tuple(tr["money_x1_3"]), rho28=rho),
                "at_capacity": dict(chip27=cap27, growth=g_cap, chip28=None)}

    cw0 = chip_worlds(base_tr)
    assert cw0["at_capacity"]["growth"] == G["g_cap"], (cw0["at_capacity"]["growth"], G["g_cap"])
    pai, cu_ours = {}, None
    for p in PW:
        r = G["simulate"](G["variant"](**PW[p]))
        pai[p] = r["power_ai"]
        if cu_ours is None:
            cu_ours = r["chip_us"]
        else:
            assert np.array_equal(cu_ours, r["chip_us"]), p          # chips do not depend on the power path
        del r

    def chip_runs(cw):
        res, path = {}, {}
        for c in WORLDS:
            r = G["simulate"](G["variant"](**PW["ours"], **cw[c]))
            assert np.array_equal(r["power_ai"], pai["ours"]), c         # power does not depend on chips
            res[c] = r["chip_us"]
            path[c] = G["pct"](r["chip_global"][:, t_of["2028"]])[1]     # 2028 global chips, P50 (recon.json's paths)
            del r
        return res, path

    def cells(cu, nd):
        return {y: {p: {c: hset(float((cu[c][:, t_of[y]] - pai[p][:, t_of[y]] < 0).mean()), nd) for c in WORLDS} for p in PW}
                for y in YEARS_OUT}

    def blends(c6):
        res = {}
        for b in BLENDS:
            w = RC["blends"][b]["weights"]
            res[b] = {y: sum(wp * sum(w["chips"][c] * c6[y][p][c] for c in w["chips"]) for p, wp in w["power"].items())
                      for y in YEARS_OUT}
        return res

    cu0, path0 = chip_runs(cw0)
    assert np.array_equal(cu0["ours"], cu_ours)
    assert path0 == {c: RC["worlds"]["paths"]["chip_global_p50"][c][2] for c in WORLDS}, path0
    base3, base6 = cells(cu0, 3), cells(cu0, 6)
    for y in YEARS_OUT:                                   # every stored cell comes back exactly
        for p in PW:
            for c in WORLDS:
                assert base3[y][p][c] == MX[y][p][c], (y, p, c, base3[y][p][c], MX[y][p][c])
                assert base6[y][p][c] == GC[p][c][t_of[y]]["raw6"]["p_chips_bind"], (y, p, c)
    bl0 = blends(base6)
    for b in BLENDS:
        for y in YEARS_OUT:
            assert hround(bl0[b][y], 3) == RC["blends"][b]["p_chips_bind"][y], (b, y, bl0[b][y])

    runs = {}
    for c in CASES:
        for rule in RULES:
            cu, path = chip_runs(chip_worlds(trs[(c, rule)]))
            c3, c6 = cells(cu, 3), cells(cu, 6)
            assert c3["2026"] == base3["2026"] and c3["2027"] == base3["2027"], (c, rule)   # 2026-2027 do not move
            bl = blends(c6)
            rw = RC["blends"]["reconciled"]["weights"]
            pts = {w: rh(100 * rw["chips"][w] * sum(wp * (c6["2028"][p][w] - base6["2028"][p][w]) for p, wp in rw["power"].items()), 2)
                   for w in WORLDS}
            runs[(c, rule)] = {"cells": c3, "blends": bl, "points": pts, "path": path}
            print(c, rule, {b: rh(bl[b]["2028"], 3) for b in BLENDS}, flush=True)

    # ---- 4) outputs ----
    def bl_out(bl):
        return {b: {y: rh(bl[b][y], 3) for y in YEARS_OUT if y >= "2028"} for b in BLENDS}

    def bl_out6(bl):
        return {b: {y: rh(bl[b][y], 6) for y in YEARS_OUT if y >= "2028"} for b in BLENDS}

    res_cases = {}
    for c in CASES:
        res_cases[c] = {"growth_2028_triangle": hbm[c]["growth"], "hbm_cap_12hi_p10_p50_p90": hbm[c]["q12"],
                        "hbm_cap_8hi_standard_p10_p50_p90": hbm[c]["q8"], "link_2027_2028": links[c], "rules": {}}
        for rule in RULES:
            tr, rn = trs[(c, rule)], runs[(c, rule)]
            res_cases[c]["rules"][rule] = {
                "hbm_cap_2028_in_chip_draws_p10_p50_p90": tr["hbm_cap_p10_p50_p90"],
                "capacity_2028_p10_p50_p90": tr["capacity_p10_p50_p90"],
                "chip28_p50_p10_p90": {w: tr[w] for w in ("low", "ours", "money_x1_3")},
                "rho_chip27_chip28": tr["rho_chip27_chip28"],
                "p_hbm_sets": tr["p_hbm_sets"], "p50_cut_gw": tr["p50_cut_gw"],
                "chip_global_2028_p50_gw": rn["path"],
                "blends": bl_out(rn["blends"]), "blends_6dp": bl_out6(rn["blends"]),
                "cells_2028": rn["cells"]["2028"], "ours_ours": {y: rn["cells"][y]["ours"]["ours"] for y in YEARS_OUT},
                "reconciled_points_2028_by_chip_world": rn["points"],
            }
    base_out = {"capacity_2028_p10_p50_p90": base_tr["capacity_p10_p50_p90"],
                "chip28_p50_p10_p90": {w: base_tr[w] for w in ("low", "ours", "money_x1_3")},
                "rho_chip27_chip28": base_tr["rho_chip27_chip28"],
                "chip_global_2028_p50_gw": path0,
                "blends": bl_out(bl0), "blends_6dp": bl_out6(bl0), "cells_2028": base3["2028"],
                "ours_ours": {y: base3[y]["ours"]["ours"] for y in YEARS_OUT}}
    bound = SC["share_2028_chips_limit"]
    out = {
        "as_of": "2026-12-21",
        "about": ("WP124: the 2028 HBM slip (WP123) inside the chip inputs' own draws and the gap model's 20 "
                  "reconciliation worlds. Model output (E)."),
        "check": {"hbm_stored_case_gives_stored_balance": True, "hbm_caps_match_slip_check": True,
                  "chip_inputs_give_stored_values": True, "stored_cells_come_back": len(PW) * len(WORLDS) * len(YEARS_OUT),
                  "stored_blends_come_back": True, "draws_chip_inputs": N, "draws_gap_model": int(G["N"]),
                  "draws_hbm_model": int(hbm["plan"]["a12"].size), "seed_2028_hbm_score": SEED},
        "model_as_stored": base_out,
        "cases": res_cases,
        "wp123_bounds_2028": {"reconciled": bound["reconciled"]["if_high_chip_worlds_at_ours"],
                              "outside_view": bound["outside_view"]["if_high_chip_worlds_at_ours"]},
        "notes": {
            "rules": ("12hi: 12-high stacks kept (the WP123 reading rule). lever: each draw's share of the 8-high "
                      "lever in 2027 applied between the 12-high-kept and 8-high-standard caps."),
            "years_2029_2030": ("The model grows chips from the 2028 level, so a 2028 cut carries into 2029-2030; "
                                "those years are an upper bound (HBM tools put in during 2028 add bits in 2029)."),
            "p_hbm_sets": ("Share of draws in which HBM sets the 2028 level: of the capacity (below substrates and "
                           "logic) and of each world's chips (below the capacity and that world's money)."),
        },
        "reads": ["supply/hbm/build_hbm.py", "supply/hbm/hbm_slip_check.py", "supply/hbm/inputs/hbm_inputs.json",
                  "supply/hbm/out/hbm_slip_check.json", "supply/hbm/out/hbm_balance.json",
                  "supply/accelerators/out/plan_2027.json", "model/chip_inputs_v4.py", "model/inputs/chip_inputs_v4.json",
                  "model/results/chip_inputs_v4.json", "model/gap_model_v4.py", "model/results/gap_results_v4.json",
                  "recon/out/recon.json"],
    }
    os.makedirs(out_dir, exist_ok=True)
    with open(os.path.join(out_dir, "hbm_gap_run.json"), "w") as f:
        json.dump(out, f, indent=1)
        f.write("\n")

    rb = out["model_as_stored"]["blends"]
    L = ["# The 2028 HBM slip inside the model's own draws (WP124)", "",
         "Model output (E). The WP123 cases of 2028 HBM bit growth, put into the chip inputs' own draws "
         f"({N} draws) and the gap model's 20 reconciliation worlds ({int(G['N'])} draws). With no 2028 HBM cap, "
         "every stored cell and blend comes back exactly.", "",
         "| 2028 HBM case | Stack rule | HBM cap, GW: P50 (P10-P90) | HBM sets the capacity | 2028 global chips P50, GW: "
         "low / ours / money x1.3 / at capacity | Reconciled 2028 | Outside view 2028 |",
         "| --- | --- | --- | --- | --- | --- | --- |",
         "| Model as stored (no 2028 HBM cap) | - | - | - | %s | %s | %s |" % (
             " / ".join(g1(path0[w]) for w in WORLDS), pc(rb["reconciled"]["2028"], 1), pc(rb["outside_view"]["2028"], 1))]
    for c in CASES:
        for rule in RULES:
            r = res_cases[c]["rules"][rule]
            q = r["hbm_cap_2028_in_chip_draws_p10_p50_p90"]
            L.append("| %s | %s | %s (%s-%s) | %s | %s | %s | %s |" % (
                c, rule, g1(q[1]), g1(q[0]), g1(q[2]), pc(r["p_hbm_sets"]["capacity"], 1),
                " / ".join(g1(r["chip_global_2028_p50_gw"][w]) for w in WORLDS), pc(r["blends"]["reconciled"]["2028"], 1),
                pc(r["blends"]["outside_view"]["2028"], 1)))
    L += ["", "WP123 bounds (the two high chip worlds at our chip world's cells): reconciled %s, outside view %s." % (
        pc(out["wp123_bounds_2028"]["reconciled"], 1), pc(out["wp123_bounds_2028"]["outside_view"], 1)), "",
          "Points of the reconciled 2028 share by chip world (no new HBM wafers, 12-high kept): " + "; ".join(
              "%s %s" % (w, g2(res_cases["no_wafers"]["rules"]["12hi"]["reconciled_points_2028_by_chip_world"][w])) for w in WORLDS) + ".",
          "", "2029-2030 carry the 2028 cut at the model's growth (an upper bound for those years).", ""]
    with open(os.path.join(out_dir, "hbm_gap_run.md"), "w") as f:
        f.write("\n".join(L))
    print("\n".join(L))


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    main(sys.argv[1])
