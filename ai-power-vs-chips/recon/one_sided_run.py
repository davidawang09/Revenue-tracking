#!/usr/bin/env python3
"""WP129 (2026-12-21): the items not folded into the call, run together in the gap model's own draws.

Question: the call lists five sized items that are not in its numbers, and all five lean toward chips as the limit:
fiber (WP64), small inference sites (WP81), SemiAnalysis's 2026 figure (WP95; 2026 only), the 2028 HBM slip (WP124) and
the memory tax that the slip's 2028 DRAM price puts on the low chip world (WP126). Each was sized alone. This script runs
the four that touch 2027-2030 together, on the same draws, and asks how far the reconciled view moves and whether 2027
crosses one half. It runs the same steps on the on-time base-rate reading (WP13, WP16), the check that leans the other
way, so that both sides show on one page.

Method (model output, E):
1) Gap model: model/gap_model_v4.py up to its reconciliation grid (as supply/optics/fiber_gap_run.py runs it). Five
   power runs and four chip runs give the 20 worlds (power does not depend on chips, asserted). Every stored cell
   (2026-2030, at 3 and 6 decimals) and the four blends of recon/out/recon.json come back exactly.
2) Steps, added in this order on the same draws (recon/inputs/one_sided_inputs.json):
   a) small sites: extra usable AI power in 2027 and 2028 in every power world (the WP81 screen row's ranges read as
      P10-P90 on the gap model's lognormal two-piece curve, one draw per run for both years; none in 2029-2030);
   b) fiber: WP64's fiber test (supply/optics/fiber_gap_run.py's own functions and draws) in each chip world, in its
      four cases, weighted with its case weights. With no other step, each case and the weighted reading give
      supply/optics/out/fiber_gap_run.json exactly;
   c) the chip-tool slip with HBM held (a stress case): WP124's 2028 HBM count (no new wafers, 12-high stacks kept) in
      the chip inputs' own draws, through WP123's runner and WP124's seed, and WP126's memory-tax scale (the 2028 DRAM
      price at the base path's own elasticity, through WP126's runner of the memory model) on the low world's money.
      Alone, the count gives supply/hbm/out/hbm_gap_run.json and the scale gives supply/dram/out/tool_price_check.json
      exactly.
3) Blends: the 20 worlds' six-decimal cells weighted as recon.json weights them, rounded once (3 decimals, with a
   6-decimal twin). Each step is also run alone, to show how much the steps overlap.
4) The base-rate reading: our power path x the stored base-rate factors k (sites/out/arrival_base_rates.json, 4
   decimals), chips blended with the reconciled chip weights; as stored (checked against the stored values) and with
   every step. It replaces the slow power worlds; it does not stack on them.

A check: no stored output moves and the call does not change. 2029-2030 are partial: small sites stop after 2028, the
fiber balance runs to 2028 (its waits join 2029), and the 2028 HBM cut carries into 2029-2030 at the model's growth (an
upper bound, as WP124 says).

Usage: python3 -I recon/one_sided_run.py recon/inputs/one_sided_inputs.json recon/out
(run from ai-power-vs-chips/, after supply/optics/fiber_gap_run.py, supply/hbm/hbm_gap_run.py,
supply/dram/tool_price_check.py and sites/arrival_rates.py; about a minute). Writes one_sided_run.json and
one_sided_run.md (ASCII).
"""
import contextlib
import copy
import importlib.util
import io
import json
import math
import os
import sys
from decimal import Decimal

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, ".."))
sys.path.insert(0, os.path.join(ROOT, "lib"))
from hround import hq, hround, hset  # noqa: E402  (lib/hround.py: round half-up on a tie, as the doc does)

YEARS_OUT = ("2026", "2027", "2028", "2029", "2030")
BLENDS = ("inside_view", "reconciled", "outside_view", "equal_weights")
WORLDS = ("low", "ours", "money_x1_3", "at_capacity")
FIBER_CASES = (("bottom_up", "own"), ("bottom_up", "queue"), ("trendforce_intensity", "own"), ("trendforce_intensity", "queue"))
Z90 = 1.2816
K12 = "gw_cap_if_12hi_kept_p10_p50_p90"
K27 = "hbm_at_plan_specs_p10_p50_p90"
SLIP_KEY = {"plan": "stored", "no_wafers": "no_wafers", "no_growth": "no_growth"}


def J(rel):
    with open(os.path.join(ROOT, rel), encoding="utf-8") as f:
        return json.load(f)


class Stored(float):
    """A store that keeps the raw value it came from (WP108): json writes the stored value; the markdown rounds once
    from .raw."""
    __slots__ = ("raw",)


def rh(x, nd=3):
    s = Stored(float(hq(Decimal(repr(float(x))), Decimal(1).scaleb(-nd))))
    s.raw = getattr(x, "raw", float(x))
    return s


def pc(x, nd=1):
    """A share as a percent with nd decimals, rounded half up once from the raw value; a store on a rounding edge
    (its last kept digit a 5 at nd + 1 decimals) shows one more decimal (the WP105 rule)."""
    d = Decimal(repr(float(getattr(x, "raw", x)))) * 100
    st = Decimal(repr(float(x))) * 100
    if (st * Decimal(10) ** nd) % 1 == Decimal("0.5"):
        nd += 1
    return "%s%%" % hq(d, Decimal(1).scaleb(-nd))


def g2(x):
    return str(hq(Decimal(repr(float(getattr(x, "raw", x)))), Decimal("0.01")))


def g3(x):
    return str(hq(Decimal(repr(float(getattr(x, "raw", x)))), Decimal("0.001")))


def exec_head(path, mark, ns):
    src = open(path, encoding="utf-8").read()
    assert src.count(mark) == 1, (path, mark)
    exec(compile(src[:src.index(mark)], path, "exec"), ns)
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


def logn_tp(z, p10, p50, p90):
    """Lognormal two-piece curve through p10, p50 and p90 (as the gap model reads its triples)."""
    sl = math.log(p50 / p10) / Z90
    sh = math.log(p90 / p50) / Z90
    return p50 * np.exp(np.where(z < 0, z * sl, z * sh))


def main(inp_path, out_dir):
    assert os.path.abspath(os.getcwd()) == ROOT, "run from ai-power-vs-chips/"
    with open(inp_path, encoding="utf-8") as f:
        P = json.load(f)
    assert tuple(P["steps"]) == ("small_sites", "fiber", "tool_slip"), P["steps"]
    RC = J("recon/out/recon.json")
    GR = J("model/results/gap_results_v4.json")
    FG = J("supply/optics/out/fiber_gap_run.json")
    FI = J("supply/optics/inputs/fiber_inputs.json")
    HG = J("supply/hbm/out/hbm_gap_run.json")
    SCK = J("supply/hbm/out/hbm_slip_check.json")
    TP = J("supply/dram/out/tool_price_check.json")
    CIR = J("model/results/chip_inputs_v4.json")
    AB = J("sites/out/arrival_base_rates.json")
    SCR = J("supply/screen/inputs/screen_inputs.json")
    checks = {}

    # ---- 0) the small-site ranges are the WP81 screen row's ----
    SS = P["small_sites"]
    row = [r for r in SCR["screen"] if r["id"] == "small_sites"]
    assert len(row) == 1
    a27, e28 = SS["add_2027_gw_p10_p50_p90"], SS["end_2028_gw_p10_p50_p90"]
    for k, txt in SS["screen_text"].items():
        assert txt in row[0][k], (k, txt)
    assert "%r-%r GW of extra power in 2027 (about %r GW)" % (a27[0], a27[2], a27[1]) in row[0]["verdict_2027"]
    assert "%r-%r GW by the end of 2028 (about %r GW)" % (e28[0], e28[2], e28[1]) in row[0]["verdict_2028"]
    checks["small_site_ranges_are_the_screen_row"] = True

    # ---- 1) the gap model head and the 20 worlds ----
    with contextlib.redirect_stdout(io.StringIO()):
        G = exec_head(os.path.join(ROOT, "model/gap_model_v4.py"), "RECON_GRID = None",
                      {"__file__": os.path.join(ROOT, "model/gap_model_v4.py"), "__name__": "gap_model_head"})
    for a, b in zip(G["out"]["base"], GR["base"]):
        for key in ("chip_us", "power_ai", "gap", "p_chips_bind", "idle_power_end"):
            assert a[key] == b[key], (a["year"], key, a[key], b[key])
    YEARS = G["YEARS"]
    N = int(G["N"])
    t_of = {str(y): t for t, y in enumerate(YEARS)}
    assert tuple(t_of) == YEARS_OUT
    CI = G["CI"]
    _rm = {k: v for k, v in CI["recon_money"].items() if k != "basis"}
    sap = G["scen"]["sa_like_power"]
    PW = {"sa_like": dict(grid=sap["grid"], btm_np=sap["btm_np"]), "ours": {}, "gov_pace": dict(grid=G["GOV_GRID"]),
          "pace_25gw": dict(power_mult=G["RECON_PM"]["recon_power_25gw_pace"]),
          "pace_17gw": dict(power_mult=G["RECON_PM"]["recon_power_17gw_pace"])}
    MX = RC["p_chips_bind_by_world"]
    GC = GR["recon_grid"]["cells"]
    assert set(PW) == set(RC["blends"]["reconciled"]["weights"]["power"])
    pai, cu_default = {}, None
    for p in PW:
        r = G["simulate"](G["variant"](**PW[p]))
        pai[p] = r["power_ai"]
        if cu_default is None:
            cu_default = r["chip_us"]
        else:
            assert np.array_equal(cu_default, r["chip_us"]), p          # chips do not depend on the power path
        del r

    def chip_runs(cw):
        cu, cg = {}, {}
        for c in WORLDS:
            r = G["simulate"](G["variant"](**PW["ours"], **cw[c]))
            assert np.array_equal(r["power_ai"], pai["ours"]), c         # power does not depend on chips
            cu[c], cg[c] = r["chip_us"], r["chip_global"]
            del r
        return cu, cg

    def cells(cu, pw, nd):
        """P(chips bind) by year, power world and chip world: the year's US chips below the year's usable AI power.
        A copy of the model's stored run shares at nd decimals (a set value, lib/hround.py hset)."""
        return {y: {p: {c: hset(float((cu[c][:, t_of[y]] - pw[p][:, t_of[y]] < 0).mean()), nd) for c in WORLDS} for p in PW}
                for y in YEARS_OUT}

    def oo_raw(cu, pw):
        """Our power world and our chip world (the base model): the raw share of runs in which chips bind."""
        return {y: float((cu["ours"][:, t_of[y]] - pw["ours"][:, t_of[y]] < 0).mean()) for y in YEARS_OUT}

    def blends(c6):
        res = {}
        for b in BLENDS:
            w = RC["blends"][b]["weights"]
            res[b] = {y: sum(wp * sum(w["chips"][c] * c6[y][p][c] for c in w["chips"]) for p, wp in w["power"].items())
                      for y in YEARS_OUT}
        return res

    cu0, cg0 = chip_runs({"low": dict(chip27=tuple(CI["low_2027"]["chip27"]), chip28=tuple(CI["low_2027"]["chip28"])),
                          "ours": {},
                          "money_x1_3": dict(chip27=tuple(_rm["x1_3"]["chip27"]), chip28=tuple(_rm["x1_3"]["chip28"])),
                          "at_capacity": dict(chip27=G["cap27"], growth=G["g_cap"], chip28=None)})
    assert np.array_equal(cu0["ours"], cu_default)
    base3, base6 = cells(cu0, pai, 3), cells(cu0, pai, 6)
    for y in YEARS_OUT:                                   # every stored cell comes back exactly
        for p in PW:
            for c in WORLDS:
                assert base3[y][p][c] == MX[y][p][c], (y, p, c, base3[y][p][c], MX[y][p][c])
                assert base6[y][p][c] == GC[p][c][t_of[y]]["raw6"]["p_chips_bind"], (y, p, c)
    bl0 = blends(base6)
    for b in BLENDS:
        for y in YEARS_OUT:
            assert hround(bl0[b][y], 3) == RC["blends"][b]["p_chips_bind"][y], (b, y, bl0[b][y])
    checks["stored_cells_come_back"] = len(PW) * len(WORLDS) * len(YEARS_OUT)
    checks["stored_blends_come_back"] = True

    # ---- 2) the small-site draws (one normal draw per run sets both years) ----
    z = np.random.default_rng(int(SS["seed"])).standard_normal(N)
    add27 = logn_tp(z, *a27)
    end28 = logn_tp(z, *e28)
    add28 = np.maximum(end28 - add27, 0.0)
    assert float(add27.min()) > 0 and float(np.median(end28 - add27)) > 0
    small = {"2027": add27, "2028": add28}

    def with_small(pw):
        out = {}
        for p, arr in pw.items():
            a = arr.copy()
            for y, add in small.items():
                a[:, t_of[y]] = a[:, t_of[y]] + add
            out[p] = a
        return out

    pai_s = with_small(pai)

    # ---- 3) fiber: fiber_gap_run.py's own draws and test ----
    fg = load_module("fiber_gap_run_wp129", os.path.join(ROOT, "supply/optics/fiber_gap_run.py"))
    OB = J("supply/optics/out/optics_balance.json")
    CH = J("chain/out/chain.json")["step6_gw"]
    assert int(FI["draws"]) == N
    F = fg.fiber_draws(FI, OB, CH, N, int(FI["seed"]))

    def gw_dict(arr):
        return {str(y): arr[:, t_of[str(y)]] for y in YEARS}

    ours_us, ours_g = gw_dict(cu0["ours"]), gw_dict(cg0["ours"])
    one = {y: 1.0 for y in F["YRS"]}
    k_ours = fg.tf_scale(F, ours_g)
    SCALE = {"bottom_up": one, "trendforce_intensity": k_ours}
    A26 = {"bottom_up": fg.anchor26(F, ours_us, one), "trendforce_intensity": fg.anchor26(F, ours_us, k_ours)}
    CWT = FI["calibration_wp64"]["case_weights"]
    FW = {"%s|%s" % (nm, pl): CWT["intensity"][nm] * CWT["placement"][pl] for nm, pl in FIBER_CASES}
    assert abs(sum(FW.values()) - 1.0) < 1e-12
    assert FG["weighted"]["weights"]["intensity"] == CWT["intensity"] and FG["weighted"]["weights"]["placement"] == CWT["placement"]

    def fiber_cut(cu, nm, pl):
        out = {}
        for c in WORLDS:
            d = gw_dict(cu[c])
            new, _ = fg.us_fiber(F, {y: d[y] for y in ("2026", "2027", "2028", "2029")}, SCALE[nm], A26[nm], place=pl, carry=True)
            arr = cu[c].copy()
            for y in ("2027", "2028", "2029"):
                arr[:, t_of[y]] = new[y]
            out[c] = arr
        return out

    def fiber_weighted(cu, pw):
        """The four fiber cases, each blended from its six-decimal cells, then weighted with WP64's case weights (raw);
        the base model's raw share weighted the same way. Returns (weighted blends, weighted base model, by case)."""
        wb = {b: {y: 0.0 for y in YEARS_OUT} for b in BLENDS}
        wo = {y: 0.0 for y in YEARS_OUT}
        by_case = {}
        for nm, pl in FIBER_CASES:
            key = "%s|%s" % (nm, pl)
            cf = fiber_cut(cu, nm, pl)
            bl = blends(cells(cf, pw, 6))
            oo = oo_raw(cf, pw)
            del cf
            by_case[key] = {"blends": bl, "ours_ours": oo}
            for b in BLENDS:
                for y in YEARS_OUT:
                    wb[b][y] += FW[key] * bl[b][y]
            for y in YEARS_OUT:
                wo[y] += FW[key] * oo[y]
        return wb, wo, by_case

    fb_alone, fo_alone, fcase_alone = fiber_weighted(cu0, pai)
    for key, v in fcase_alone.items():                     # each WP64 case comes back exactly
        for y in YEARS_OUT:
            assert rh(v["blends"]["reconciled"][y], 4) == FG["cases"][key]["reconciled"][y], (key, y, v["blends"]["reconciled"][y])
    for y in YEARS_OUT:
        assert rh(fb_alone["reconciled"][y], 4) == FG["weighted"]["reconciled"][y], (y, fb_alone["reconciled"][y])
    checks["fiber_cases_and_weighted_reading_come_back"] = True

    # ---- 4) the chip-tool slip with HBM held ----
    TS = P["tool_slip"]
    assert TS["stack_rule"] == "12hi" and TS["elasticity"] == "e0"
    # 4a) WP126's memory-tax scale: the memory model through WP126's own runner (stored run, the case's balance, the
    # case at e0)
    tpc = load_module("tool_price_check_wp129", os.path.join(ROOT, "supply/dram/tool_price_check.py"))
    ns0, _ = tpc.run_dram(1.0, False, False, {}, None)
    fo0 = tpc.memory_tax_raw(ns0)
    planned28 = {m: ns0["ebm"][m][2028] - ns0["ebm"][m][2027] for m in ns0["ebm"]}
    plan28 = ns0["plan_i"][2028]
    mk_anchor = {2028: ns0["sup"][2028], 2029: ns0["R25"]["makers"]["sold"][2029]}
    s_st = tpc.med(tpc.surplus28(ns0))
    a27_0, _a28_0, idx0 = ns0["rent_mult"]["standard_dram_base"]
    X = 1.0 - tpc.med(idx0["4Q28"]) / tpc.med(a27_0)
    e0 = s_st / X
    del ns0
    keep, delay, held = tpc.SETUP[TS["memory_case"]]
    assert held, "the tool-slip case holds HBM wafers (as WP124's no-new-wafers count)"
    nsp, _ = tpc.run_dram(keep, delay, held, dict(planned28), plan28, mk_anchor)
    s_case = tpc.med(tpc.surplus28(nsp))
    del nsp
    f_e0 = 1.0 - (s_st - s_case) / (e0 * X)
    ns_c, _dd = tpc.run_dram(keep, delay, held, dict(planned28), plan28, mk_anchor, price_f=f_e0)
    fo = tpc.memory_tax_raw(ns_c)
    del ns_c, _dd
    mt_scale = fo / fo0
    MT = TP["memory_tax_channel"]
    lbl = "%s_%s" % (tpc.SHARE[TS["memory_case"]], TS["elasticity"])
    assert rh(fo0, 3) == MT["first_order_factor_2028"]["stored"] and rh(fo, 3) == MT["first_order_factor_2028"][lbl], (fo0, fo)
    assert 0 < mt_scale <= 1.0

    # 4b) WP124's 2028 HBM count: the HBM model through WP123's runner
    slip = load_module("hbm_slip_check_wp129", os.path.join(ROOT, "supply/hbm/hbm_slip_check.py"))
    hc = TS["hbm_case"]
    x = copy.deepcopy(J("supply/hbm/inputs/hbm_inputs.json"))
    x["outlook_2028"]["supply_growth_2028"] = SCK["cases"][SLIP_KEY[hc]]["growth_2028_triangle"]
    plan_path = os.path.join(ROOT, "supply/accelerators/out/plan_2027.json")
    out_h, seen = slip._run_model(plan_path, x)
    q12 = out_h["check_2028"][K12]
    assert q12 == SCK["cases"][SLIP_KEY[hc]]["gw_cap_12hi_p10_p50_p90"] == HG["cases"][hc]["hbm_cap_12hi_p10_p50_p90"], q12
    h27 = one_array(seen, out_h["ceilings_2027_facility_gw"][K27], "2027 12-high ceiling")
    h12 = one_array(seen, q12, "2028 12-high cap")
    del seen

    # 4c) the chip inputs on their own seed (as supply/hbm/hbm_gap_run.py runs them)
    old_argv = sys.argv
    sys.argv = ["chip_inputs_v4.py", plan_path, os.path.join(ROOT, "supply/hbm/out/hbm_balance.json"),
                os.path.join(ROOT, "model/inputs/chip_inputs_v4.json"), os.path.join(ROOT, "model/results/_never_written.json")]
    try:
        with contextlib.redirect_stdout(io.StringIO()):
            C = exec_head(os.path.join(ROOT, "model/chip_inputs_v4.py"), 'with open(out_path, "w") as f:',
                          {"__file__": os.path.join(ROOT, "model/chip_inputs_v4.py"), "__name__": "chip_inputs_head"})
    finally:
        sys.argv = old_argv
    tri, pctc, grho, tp_c = C["triple"], C["pct"], C["gauss_rho"], C["two_piece"]
    NC = int(C["N"])
    f13 = float(C["rmf"]["x1_3"])
    mt28 = float(C["mt"]["2028"])
    base_cap = np.minimum(C["sub_cap28"], C["logic_cap28"])
    assert np.array_equal(C["cap28"], base_cap)
    assert rh(mt28 * mt_scale, 3) == MT["chip_inputs_factor_2028"][lbl], (mt28, mt_scale)
    r12 = grho(h27, h12)
    assert rh(r12, 3) == HG["cases"][hc]["link_2027_2028"]["12hi"], r12
    rr = hset(r12, 3)                                     # the stored link drives the draws (a set value), as WP124
    assert int(TS["hbm_seed"]) == HG["check"]["seed_2028_hbm_score"]
    e_h = np.random.default_rng(int(TS["hbm_seed"])).standard_normal(NC)
    cap_h = tp_c(rr * C["zh"] + math.sqrt(1 - rr * rr) * e_h, *q12)

    def chips_2028(h28, sc):
        """2028 chips by world, as the chip inputs build them: capacity = the lowest of substrates, logic (and the HBM
        count when given); ours = min(capacity, money); money x1.3; low = min(capacity, the memory-tax money x sc)."""
        cap = base_cap if h28 is None else np.minimum(base_cap, h28)
        ours = np.minimum(cap, C["money28"])
        return {"capacity_p10_p50_p90": pctc(cap), "ours": tri(ours), "money_x1_3": tri(np.minimum(cap, C["money28"] * f13)),
                "low": tri(np.minimum(cap, C["money28"] * mt28 * sc)),
                "rho_chip27_chip28": hset(grho(C["chip27"], ours), 3)}        # a set value: the gap model reads it

    tr0 = chips_2028(None, 1.0)
    assert tr0["ours"] == CIR["chip28"] and tr0["capacity_p10_p50_p90"] == CIR["capacity_2028"]["ceiling_gw_p10_p50_p90"]
    assert tr0["low"] == CIR["low_2027"]["chip28"] and tr0["money_x1_3"] == CIR["recon_money"]["x1_3"]["chip28"]
    assert tr0["rho_chip27_chip28"] == CIR["rho_chip27_chip28"]
    tr_h = chips_2028(cap_h, 1.0)                         # WP124 alone
    want = HG["cases"][hc]["rules"]["12hi"]
    assert {w: tr_h[w] for w in ("low", "ours", "money_x1_3")} == want["chip28_p50_p10_p90"]
    assert tr_h["capacity_p10_p50_p90"] == want["capacity_2028_p10_p50_p90"] and tr_h["rho_chip27_chip28"] == want["rho_chip27_chip28"]
    tr_m = chips_2028(None, mt_scale)                     # WP126 alone
    assert tr_m["low"] == MT["low_world_chip28_p50_p10_p90"][lbl], (tr_m["low"], MT["low_world_chip28_p50_p10_p90"][lbl])
    tr_t = chips_2028(cap_h, mt_scale)                    # both: the tool slip with HBM held
    hbm_q = [rh(float(v), 2) for v in np.percentile(cap_h, [10, 50, 90])]
    p_hbm_low = rh(float((cap_h < base_cap).mean()), 3)
    del C, cap_h, e_h, h27, h12, base_cap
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

    cw0 = chip_worlds(tr0)
    assert cw0["at_capacity"]["growth"] == G["g_cap"]
    cu_chk, _ = chip_runs(cw0)
    for c in WORLDS:
        assert np.array_equal(cu_chk[c], cu0[c]), c       # the chip worlds as rebuilt are the stored ones
    del cu_chk
    cu_h, _ = chip_runs(chip_worlds(tr_h))
    bh = blends(cells(cu_h, pai, 6))
    for b in BLENDS:                                      # WP124 alone comes back exactly (6 decimals, 2028-2030)
        for y in ("2028", "2029", "2030"):
            assert rh(bh[b][y], 6) == want["blends_6dp"][b][y], (b, y, bh[b][y])
    del cu_h
    cu_m, _ = chip_runs(chip_worlds(tr_m))
    for c in ("ours", "money_x1_3", "at_capacity"):
        assert np.array_equal(cu_m[c], cu0[c]), c         # the memory tax moves the low world only
    bm = blends(cells(cu_m, pai, 6))
    for b in BLENDS:                                      # WP126 alone comes back exactly (3 decimals, 2028-2030)
        for y in ("2028", "2029", "2030"):
            assert hround(bm[b][y], 3) == MT["blends"][lbl][b][y], (b, y, bm[b][y])
    del cu_m
    checks["hbm_count_alone_gives_wp124"] = True
    checks["memory_tax_alone_gives_wp126"] = True
    cu_t, _ = chip_runs(chip_worlds(tr_t))

    # ---- 5) the steps, in order, and each alone ----
    def plain(cu, pw):
        c6 = cells(cu, pw, 6)
        return blends(c6), oo_raw(cu, pw)

    steps = {}
    steps["stored"] = plain(cu0, pai)
    steps["small_sites"] = plain(cu0, pai_s)
    wb, wo, by_case_2 = fiber_weighted(cu0, pai_s)
    steps["small_sites_fiber"] = (wb, wo)
    wb, wo, by_case_all = fiber_weighted(cu_t, pai_s)
    steps["all"] = (wb, wo)
    alone = {"small_sites": steps["small_sites"], "fiber": (fb_alone, fo_alone), "tool_slip": plain(cu_t, pai)}
    for k, (bl, oo) in list(steps.items()) + list(alone.items()):     # 2026 does not move in any step
        for b in BLENDS:             # (to 1e-12: the fiber cases' weighted sum can differ in the last binary digit)
            assert abs(bl[b]["2026"] - steps["stored"][0][b]["2026"]) < 1e-12, (k, b)
    for b in BLENDS:                                      # the tool slip alone leaves 2027 as stored
        assert alone["tool_slip"][0][b]["2027"] == steps["stored"][0][b]["2027"], b
    # small sites and fiber raise the 2027 and 2028 shares and the tool slip raises 2028, in every blend. The tool slip
    # can lower 2027 a little once fiber is in: fewer 2028 chips need less fiber bought ahead in 2027 (WP64's lead), so
    # fewer 2027 chips wait for fiber. The two flags are findings, not stops (WP149): with other links between the
    # model's draws a step can lower a share that is already near 1 (the book-links check runs this script at the
    # ends of the links' ranges). The summary report's generator stops if a flag is false at our links
    order = ("stored", "small_sites", "small_sites_fiber", "all")
    lowers = [(b, y, s0, s1) for b in BLENDS for s0, s1 in zip(order, order[1:])
              for y in (("2027", "2028") if s1 != "all" else ("2028",))
              if not steps[s1][0][b][y] >= steps[s0][0][b][y] - 1e-12]
    for x in lowers:
        print("a step lowers a share (blend, year, from step, to step):", x, flush=True)
    checks["small_sites_and_fiber_raise_2027_and_2028"] = not [x for x in lowers if x[3] != "all"]
    checks["tool_slip_raises_2028"] = not [x for x in lowers if x[3] == "all"]
    checks["tool_slip_2027_change_after_fiber"] = {b: rh(steps["all"][0][b]["2027"] - steps["small_sites_fiber"][0][b]["2027"], 6)
                                                   for b in BLENDS}

    # ---- 6) the base-rate reading (WP13, WP16): our power path x the stored factors, the reconciled chip weights ----
    WCH = RC["blends"]["reconciled"]["weights"]["chips"]
    BR = {c["id"]: c for c in AB["cases"]}
    assert AB["chip_weights"] == WCH
    br = {}
    for cid in P["base_rate_cases"]:
        k = BR[cid]["k"]
        pm = list(G["BASE"]["power_mult"])
        pm[1] *= k[1]
        pm[2] *= k[2]
        pm[3] *= k[3]
        r = G["simulate"](G["variant"](power_mult=pm))
        pbr = {"ours": r["power_ai"]}
        del r
        pbr_s = {"ours": pbr["ours"].copy()}
        for y, add in small.items():
            pbr_s["ours"][:, t_of[y]] = pbr_s["ours"][:, t_of[y]] + add

        def chip_blend(cu, pw):
            return {y: sum(WCH[c] * hset(float((cu[c][:, t_of[y]] - pw["ours"][:, t_of[y]] < 0).mean()), 6) for c in WORLDS)
                    for y in YEARS_OUT}

        st = chip_blend(cu0, pbr)
        for y in ("2027", "2028"):                        # the stored reading comes back (from the stored factors)
            assert hround(st[y], 3) == BR[cid][y]["p_year"]["blend"], (cid, y, st[y], BR[cid][y]["p_year"]["blend"])
        al = {y: 0.0 for y in YEARS_OUT}
        for nm, pl in FIBER_CASES:
            key = "%s|%s" % (nm, pl)
            bc = chip_blend(fiber_cut(cu_t, nm, pl), pbr_s)
            for y in YEARS_OUT:
                al[y] += FW[key] * bc[y]
        br[cid] = {"k": k, "power_switched_on_gw": BR[cid]["power_gw"], "stored": st, "all": al,
                   "small_sites": chip_blend(cu0, pbr_s), "tool_slip": chip_blend(cu_t, pbr)}
    checks["base_rate_readings_come_back"] = list(P["base_rate_cases"])
    del cu_t

    # ---- 7) outputs ----
    def bl_out(bl, nd):
        return {b: {y: rh(bl[b][y], nd) for y in YEARS_OUT} for b in BLENDS}

    def step_out(pair):
        bl, oo = pair
        return {"blends": bl_out(bl, 3), "blends_6dp": bl_out(bl, 6), "ours_ours": {y: rh(oo[y], 3) for y in YEARS_OUT}}

    sq = {y: [rh(float(v), 2) for v in np.percentile(small[y], [10, 50, 90])] for y in small}
    sm = {y: rh(float(small[y].mean()), 2) for y in small}
    rec_all = steps["all"][0]["reconciled"]
    out = {
        "as_of": "2026-12-21",
        "about": ("WP129: the items not folded into the call (small sites WP81, fiber WP64, the chip-tool slip with HBM "
                  "held WP124 and WP126), run together in the gap model's own draws, in the 20 reconciliation worlds "
                  "and on the on-time base-rate reading. A sensitivity: no stored output moves and the call does not "
                  "change. Model output (E)."),
        "check": dict(checks, draws_gap_model=N, draws_chip_inputs=NC),
        "inputs": {"small_sites": {"add_2027_gw_p10_p50_p90": a27, "end_2028_gw_p10_p50_p90": e28, "seed": SS["seed"]},
                   "fiber_case_weights": {k: rh(v, 4) for k, v in FW.items()},
                   "tool_slip": {"hbm_case": hc, "stack_rule": TS["stack_rule"], "memory_case": TS["memory_case"],
                                 "elasticity": TS["elasticity"], "hbm_seed": TS["hbm_seed"]}},
        "small_sites_draws_gw": {"add_p10_p50_p90": sq, "add_mean": sm},
        "tool_slip": {"hbm_cap_2028_in_chip_draws_p10_p50_p90": hbm_q, "p_hbm_below_substrates_and_logic": p_hbm_low,
                      "memory_tax_first_order_2028": {"stored": rh(fo0, 3), "case": rh(fo, 3)},
                      "memory_tax_scale": rh(mt_scale, 6), "chip_inputs_factor_2028": rh(mt28 * mt_scale, 3),
                      "elasticity_e0": rh(e0, 3), "price_factor_F": rh(f_e0, 3),
                      "chip28_p50_p10_p90": {w: tr_t[w] for w in ("low", "ours", "money_x1_3")},
                      "capacity_2028_p10_p50_p90": tr_t["capacity_p10_p50_p90"],
                      "rho_chip27_chip28": tr_t["rho_chip27_chip28"]},
        "steps": {k: step_out(v) for k, v in steps.items()},
        "steps_order": list(order),
        "alone": {k: step_out(v) for k, v in alone.items()},
        "fiber_cases_with_every_step": {k: {"reconciled": {y: rh(v["blends"]["reconciled"][y], 3) for y in YEARS_OUT},
                                            "ours_ours": {y: rh(v["ours_ours"][y], 3) for y in YEARS_OUT}}
                                        for k, v in by_case_all.items()},
        "fiber_cases_small_sites_fiber": {k: {"reconciled": {y: rh(v["blends"]["reconciled"][y], 3) for y in YEARS_OUT}}
                                          for k, v in by_case_2.items()},
        "base_rate_reading": {cid: {"k": v["k"], "power_switched_on_gw": v["power_switched_on_gw"],
                                    **{s: {y: rh(v[s][y], 3) for y in YEARS_OUT} for s in ("stored", "small_sites", "tool_slip", "all")},
                                    "all_6dp": {y: rh(v["all"][y], 6) for y in YEARS_OUT}}
                              for cid, v in br.items()},
        "crosses_one_half": {"reconciled_2027_all": bool(rec_all["2027"] >= 0.5),
                             "reconciled_2027_small_sites_fiber": bool(steps["small_sites_fiber"][0]["reconciled"]["2027"] >= 0.5),
                             "equal_weights_2027_all": bool(steps["all"][0]["equal_weights"]["2027"] >= 0.5),
                             "outside_view_2027_all": bool(steps["all"][0]["outside_view"]["2027"] >= 0.5),
                             "base_rate_2027_all": {cid: bool(v["all"]["2027"] >= 0.5) for cid, v in br.items()}},
        "notes": {
            "order": ("Steps are added in this order: small sites, then fiber (four cases weighted), then the chip-tool "
                      "slip with HBM held. 'alone' runs each step on the stored model."),
            "years_2029_2030": ("Partial: no small-site power after 2028 (WP81 sized 2027-2028); the fiber balance runs "
                                "to 2028 and its waits join 2029; the 2028 HBM cut carries into 2029-2030 at the model's "
                                "growth (an upper bound, as WP124)."),
            "tool_slip": ("A stress case, not a weighted reading: every maker's 2028 DRAM wafer adds stop and HBM "
                          "wafers do not grow in 2028 (WP125's 'HBM held'), at the base path's own elasticity (e0)."),
            "base_rate": ("The on-time base-rate reading replaces the slow power worlds; it does not stack on them. "
                          "Its factors are read at their stored 4 decimals."),
            "small_sites": ("An upper side: some small-site power may already sit in WS13's reuse (re-let halls and "
                            "enterprise rooms) or in utility base forecasts."),
        },
        "reads": ["recon/inputs/one_sided_inputs.json", "recon/out/recon.json", "model/gap_model_v4.py",
                  "model/results/gap_results_v4.json", "model/chip_inputs_v4.py", "model/inputs/chip_inputs_v4.json",
                  "model/results/chip_inputs_v4.json", "supply/screen/inputs/screen_inputs.json",
                  "supply/optics/fiber_gap_run.py", "supply/optics/inputs/fiber_inputs.json",
                  "supply/optics/out/fiber_gap_run.json", "supply/optics/out/optics_balance.json", "chain/out/chain.json",
                  "supply/hbm/hbm_slip_check.py", "supply/hbm/build_hbm.py", "supply/hbm/inputs/hbm_inputs.json",
                  "supply/hbm/out/hbm_slip_check.json", "supply/hbm/out/hbm_balance.json", "supply/hbm/out/hbm_gap_run.json",
                  "supply/accelerators/out/plan_2027.json", "supply/dram/tool_price_check.py", "supply/dram/build_dram.py",
                  "supply/dram/inputs/dram_inputs.json", "supply/dram/out/tool_price_check.json",
                  "sites/out/arrival_base_rates.json"],
    }
    os.makedirs(out_dir, exist_ok=True)
    with open(os.path.join(out_dir, "one_sided_run.json"), "w") as f:
        json.dump(out, f, indent=1)
        f.write("\n")

    S = out["steps"]
    A = out["alone"]

    def r1(st, y, b="reconciled"):
        return pc(st["blends"][b][y], 1)

    L = ["# The items not in the call, run together (WP129)", "",
         "Model output (E). Small sites (WP81), fiber (WP64, four cases weighted) and the chip-tool slip with HBM held "
         "(WP124 and WP126) on the same draws of the gap model's 20 reconciliation worlds (%d draws). Each alone gives "
         "its stored result; with no step, every stored cell and blend comes back exactly. Shares of runs in which "
         "chips are the limit; the base model is our power world with our chip world." % N, "",
         "| Step (added in order) | Reconciled 2027 | Reconciled 2028 | Base model 2027 | Base model 2028 | "
         "Outside view 2027 | Outside view 2028 | Equal weights 2027 | Equal weights 2028 |",
         "| --- | --- | --- | --- | --- | --- | --- | --- | --- |"]
    names = {"stored": "Model as stored", "small_sites": "+ small sites (WP81)",
             "small_sites_fiber": "+ fiber, four cases weighted (WP64)",
             "all": "+ chip-tool slip, HBM held (WP124, WP126)"}
    for k in order:
        st = S[k]
        L.append("| %s | %s | %s | %s | %s | %s | %s | %s | %s |" % (
            names[k], r1(st, "2027"), r1(st, "2028"), pc(st["ours_ours"]["2027"], 1), pc(st["ours_ours"]["2028"], 1),
            r1(st, "2027", "outside_view"), r1(st, "2028", "outside_view"), r1(st, "2027", "equal_weights"),
            r1(st, "2028", "equal_weights")))
    FCN = {"bottom_up|own": "bottom-up, own installs", "bottom_up|queue": "bottom-up, fiber bought ahead first",
           "trendforce_intensity|own": "TrendForce shares, own installs",
           "trendforce_intensity|queue": "TrendForce shares, fiber bought ahead first"}
    BRN = {"mid": "Base rates, mid case", "backtest": "Base rates, back-test rates"}
    L += ["", "Each step alone (reconciled 2027 / 2028): small sites %s / %s; fiber %s / %s; chip-tool slip %s / %s." % (
        r1(A["small_sites"], "2027"), r1(A["small_sites"], "2028"), r1(A["fiber"], "2027"), r1(A["fiber"], "2028"),
        r1(A["tool_slip"], "2027"), r1(A["tool_slip"], "2028")), "",
          "With fiber in, the chip-tool slip moves reconciled 2027 from %s to %s: fewer 2028 chips need less fiber "
          "bought ahead in 2027, so fewer 2027 chips wait for fiber." % (r1(S["small_sites_fiber"], "2027"), r1(S["all"], "2027")), "",
          "Fiber cases with every step (reconciled 2027 / 2028): " + "; ".join(
              "%s %s / %s" % (FCN[k], pc(v["reconciled"]["2027"], 1), pc(v["reconciled"]["2028"], 1))
              for k, v in out["fiber_cases_with_every_step"].items()) + ".", "",
          "| On-time base-rate reading | Power switched on 2027 / 2028, GW | 2027 as stored | 2027 with every step | "
          "2028 as stored | 2028 with every step |", "| --- | --- | --- | --- | --- | --- |"]
    for cid, v in out["base_rate_reading"].items():
        L.append("| %s | %s / %s | %s | %s | %s | %s |" % (
            BRN[cid], g2(v["power_switched_on_gw"]["2027"]), g2(v["power_switched_on_gw"]["2028"]), pc(v["stored"]["2027"], 1),
            pc(v["all"]["2027"], 1), pc(v["stored"]["2028"], 1), pc(v["all"]["2028"], 1)))
    L += ["", "Small sites in the draws, GW (P10 / P50 / P90; mean): 2027 %s / %s / %s (%s); 2028 %s / %s / %s (%s)." % (
        g2(sq["2027"][0]), g2(sq["2027"][1]), g2(sq["2027"][2]), g2(sm["2027"]), g2(sq["2028"][0]), g2(sq["2028"][1]),
        g2(sq["2028"][2]), g2(sm["2028"])),
          "Chip-tool slip: the 2028 HBM count is below the substrate and logic ceilings in %s of draws; the low world's "
          "memory-tax factor is %s (stored %s)." % (pc(p_hbm_low, 1), g3(out["tool_slip"]["chip_inputs_factor_2028"]),
                                                   g3(MT["chip_inputs_factor_2028"]["stored"])),
          "", "Reconciled 2029 / 2030 with every step: %s / %s (as stored %s / %s; partial years, see the notes)." % (
              r1(S["all"], "2029"), r1(S["all"], "2030"), r1(S["stored"], "2029"), r1(S["stored"], "2030")), ""]
    with open(os.path.join(out_dir, "one_sided_run.md"), "w") as f:
        f.write("\n".join(L))
    print("\n".join(L))


if __name__ == "__main__":
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    main(sys.argv[1], sys.argv[2])
