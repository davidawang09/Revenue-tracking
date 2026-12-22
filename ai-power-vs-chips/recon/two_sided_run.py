#!/usr/bin/env python3
"""WP130 (2026-12-21): both sides together. The chip-side items that the call does not fold in (WP129) and the named
power shocks of the shock ladder (WP34, WP35, WP42) on the same draws of the gap model.

Question: WP129 ran the items that lean toward chips as the limit (small sites, fiber, the chip-tool slip with HBM held)
together and moved reconciled 2027 from 45.8% to 54.4%. The shock ladder runs the named power shocks that lean the
other way (a Jupiter slip, generator cover rules, moratoriums, PJM and Northern Virginia hookup holds) and moves 2027 down
(the likely PJM case to 25.5%). Each side was run with the other side as stored. This script runs both sides at once:
for each ladder case, the power shock with every chip-side item, and asks where 2027 and 2028 land and how many GW of
power the chip-side items are worth.

Method (model output, E):
1) Gap model: model/gap_model_v4.py up to its reconciliation grid (as recon/one_sided_run.py runs it). Five power runs
   and four chip runs give the 20 worlds; every stored cell and the four blends of recon/out/recon.json come back.
2) Chip side, as WP129 builds it (recon/inputs/one_sided_inputs.json): the small-site draws; fiber's four cases
   (supply/optics/fiber_gap_run.py's own draws and functions) on the stored chips and on the chips with the chip-tool
   slip with HBM held (WP124's 2028 HBM count and WP126's memory-tax scale, through their own runners). Chips do not
   depend on the power path (asserted), so these chip arrays are built once.
3) Power side, as supply/screen/build_shocks.py runs it: each case cuts its GW from the grid line of the year (a grid
   multiplier, 1 - cut / the base P50 grid line) in all five power worlds; the units come from the same files. Small
   sites are added after the cut and are not cut (recon/inputs/two_sided_inputs.json).
4) Each case gives three readings: the shock with chips as stored (the ladder's own run: its stored chances come back
   exactly), the shock with small sites and fiber, and the shock with every chip-side item. With no shock, the last two
   give WP129's steps exactly.
5) Even points (reconciled blend): the same-year grid cut at which a year's share is one half, as stored and with every
   chip-side item, and the cut that brings the share with every chip-side item back to the call's stored share (what
   the chip-side items are worth in GW of power). Found by halving a bracket (the share falls as the cut grows; checked).

A check: no stored output moves and the call does not change. The ladder's cases are named stress cases and their
combinations add units (upper bounds); the chip-tool slip is a stress case too (WP129). 2029-2030 are not read here: the
shocks and small sites stop after 2028.

Usage: python3 -I recon/two_sided_run.py recon/inputs/two_sided_inputs.json recon/out
(run from ai-power-vs-chips/, after recon/one_sided_run.py and supply/screen/build_shocks.py; about three minutes).
Writes two_sided_run.json and two_sided_run.md (ASCII).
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
READ_YEARS = ("2027", "2028")
SY = (2027, 2028)
BLENDS = ("inside_view", "reconciled", "outside_view", "equal_weights")
WORLDS = ("low", "ours", "money_x1_3", "at_capacity")
FIBER_CASES = (("bottom_up", "own"), ("bottom_up", "queue"), ("trendforce_intensity", "own"), ("trendforce_intensity", "queue"))
Z90 = 1.2816
K12 = "gw_cap_if_12hi_kept_p10_p50_p90"
K27 = "hbm_at_plan_specs_p10_p50_p90"
SLIP_KEY = {"plan": "stored", "no_wafers": "no_wafers", "no_growth": "no_growth"}
SIDES = ("stored", "small_sites_fiber", "all")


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


def g1(x):
    return str(hq(Decimal(repr(float(getattr(x, "raw", x)))), Decimal("0.1")))


def g2(x):
    return str(hq(Decimal(repr(float(getattr(x, "raw", x)))), Decimal("0.01")))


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
    OSI = J(P["chip_side_inputs"])
    assert tuple(OSI["steps"]) == ("small_sites", "fiber", "tool_slip"), OSI["steps"]
    assert P["small_sites_under_shocks"] == "not_cut"
    RC = J("recon/out/recon.json")
    GR = J("model/results/gap_results_v4.json")
    FI = J("supply/optics/inputs/fiber_inputs.json")
    HG = J("supply/hbm/out/hbm_gap_run.json")
    SCK = J("supply/hbm/out/hbm_slip_check.json")
    TP = J("supply/dram/out/tool_price_check.json")
    CIR = J("model/results/chip_inputs_v4.json")
    SCR = J("supply/screen/inputs/screen_inputs.json")
    OSR = J("recon/out/one_sided_run.json")
    SH = J("supply/screen/out/shocks.json")
    DBW = J("recon/inputs/outside_reports.json")["weights"]
    checks = {}

    # ---- 0) the small-site ranges are the WP81 screen row's (as WP129) ----
    SS = OSI["small_sites"]
    row = [r for r in SCR["screen"] if r["id"] == "small_sites"]
    assert len(row) == 1
    a27, e28 = SS["add_2027_gw_p10_p50_p90"], SS["end_2028_gw_p10_p50_p90"]
    for k, txt in SS["screen_text"].items():
        assert txt in row[0][k], (k, txt)
    assert OSR["inputs"]["small_sites"]["seed"] == SS["seed"]

    # ---- 1) the gap model head and the 20 worlds ----
    with contextlib.redirect_stdout(io.StringIO()):
        G = exec_head(os.path.join(ROOT, "model/gap_model_v4.py"), "RECON_GRID = None",
                      {"__file__": os.path.join(ROOT, "model/gap_model_v4.py"), "__name__": "gap_model_head"})
    for a, b in zip(G["out"]["base"], GR["base"]):
        for key in ("chip_us", "power_ai", "gap", "p_chips_bind", "idle_power_end", "grid"):
            assert a[key] == b[key], (a["year"], key, a[key], b[key])
    YEARS = G["YEARS"]
    N = int(G["N"])
    t_of = {str(y): t for t, y in enumerate(YEARS)}
    assert tuple(t_of) == YEARS_OUT
    CI = G["CI"]
    BASE = G["BASE"]
    _rm = {k: v for k, v in CI["recon_money"].items() if k != "basis"}
    sap = G["scen"]["sa_like_power"]
    PW = {"sa_like": dict(grid=sap["grid"], btm_np=sap["btm_np"]), "ours": {}, "gov_pace": dict(grid=G["GOV_GRID"]),
          "pace_25gw": dict(power_mult=G["RECON_PM"]["recon_power_25gw_pace"]),
          "pace_17gw": dict(power_mult=G["RECON_PM"]["recon_power_17gw_pace"])}
    MX = RC["p_chips_bind_by_world"]
    GC = GR["recon_grid"]["cells"]
    assert set(PW) == set(RC["blends"]["reconciled"]["weights"]["power"])
    for wn in ("inside_view", "reconciled"):              # the ladder weights from outside_reports.json are recon.json's
        assert DBW[wn]["power"] == RC["blends"][wn]["weights"]["power"] and DBW[wn]["chips"] == RC["blends"][wn]["weights"]["chips"], wn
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

    # ---- 2) the small-site draws (WP129's seed: one normal draw per run sets both years) ----
    z = np.random.default_rng(int(SS["seed"])).standard_normal(N)
    add27 = logn_tp(z, *a27)
    end28 = logn_tp(z, *e28)
    small = {"2027": add27, "2028": np.maximum(end28 - add27, 0.0)}
    del z, end28

    def with_small(pw):
        out = {}
        for p, arr in pw.items():
            a = arr.copy()
            for y, add in small.items():
                a[:, t_of[y]] = a[:, t_of[y]] + add
            out[p] = a
        return out

    # ---- 3) fiber: fiber_gap_run.py's own draws and test (as WP129) ----
    fg = load_module("fiber_gap_run_wp130", os.path.join(ROOT, "supply/optics/fiber_gap_run.py"))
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
    del cg0, ours_g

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

    # ---- 4) the chip-tool slip with HBM held (as WP129: WP126's memory-tax scale, WP124's 2028 HBM count) ----
    TS = OSI["tool_slip"]
    assert TS["stack_rule"] == "12hi" and TS["elasticity"] == "e0"
    tpc = load_module("tool_price_check_wp130", os.path.join(ROOT, "supply/dram/tool_price_check.py"))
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
    assert rh(mt_scale, 6) == OSR["tool_slip"]["memory_tax_scale"], mt_scale

    slip = load_module("hbm_slip_check_wp130", os.path.join(ROOT, "supply/hbm/hbm_slip_check.py"))
    hc = TS["hbm_case"]
    x = copy.deepcopy(J("supply/hbm/inputs/hbm_inputs.json"))
    x["outlook_2028"]["supply_growth_2028"] = SCK["cases"][SLIP_KEY[hc]]["growth_2028_triangle"]
    plan_path = os.path.join(ROOT, "supply/accelerators/out/plan_2027.json")
    out_h, seen = slip._run_model(plan_path, x)
    q12 = out_h["check_2028"][K12]
    assert q12 == SCK["cases"][SLIP_KEY[hc]]["gw_cap_12hi_p10_p50_p90"] == HG["cases"][hc]["hbm_cap_12hi_p10_p50_p90"], q12
    h27 = one_array(seen, out_h["ceilings_2027_facility_gw"][K27], "2027 12-high ceiling")
    h12 = one_array(seen, q12, "2028 12-high cap")
    del seen, out_h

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
    r12 = grho(h27, h12)
    assert rh(r12, 3) == HG["cases"][hc]["link_2027_2028"]["12hi"], r12
    rr = hset(r12, 3)                                     # the stored link drives the draws (a set value), as WP124
    assert int(TS["hbm_seed"]) == HG["check"]["seed_2028_hbm_score"]
    e_h = np.random.default_rng(int(TS["hbm_seed"])).standard_normal(NC)
    cap_h = tp_c(rr * C["zh"] + math.sqrt(1 - rr * rr) * e_h, *q12)

    def chips_2028(h28, sc):
        """2028 chips by world, as the chip inputs build them (a copy of WP129's step)."""
        cap = base_cap if h28 is None else np.minimum(base_cap, h28)
        ours = np.minimum(cap, C["money28"])
        return {"capacity_p10_p50_p90": pctc(cap), "ours": tri(ours), "money_x1_3": tri(np.minimum(cap, C["money28"] * f13)),
                "low": tri(np.minimum(cap, C["money28"] * mt28 * sc)),
                "rho_chip27_chip28": hset(grho(C["chip27"], ours), 3)}        # a set value: the gap model reads it

    tr0 = chips_2028(None, 1.0)
    assert tr0["ours"] == CIR["chip28"] and tr0["capacity_p10_p50_p90"] == CIR["capacity_2028"]["ceiling_gw_p10_p50_p90"]
    assert tr0["low"] == CIR["low_2027"]["chip28"] and tr0["money_x1_3"] == CIR["recon_money"]["x1_3"]["chip28"]
    tr_t = chips_2028(cap_h, mt_scale)                    # the tool slip with HBM held
    assert {w: tr_t[w] for w in ("low", "ours", "money_x1_3")} == OSR["tool_slip"]["chip28_p50_p10_p90"]
    del C, cap_h, e_h, h27, h12, base_cap
    cap27 = G["cap27"]

    def chip_worlds(tr):
        s28 = tr["capacity_p10_p50_p90"]
        g_cap = dict(BASE["growth"])
        g_cap[2] = (hset(s28[1] / cap27[0], 3), hset(s28[0] / cap27[0], 3), hset(s28[2] / cap27[0], 3))
        rho = tr["rho_chip27_chip28"]
        return {"low": dict(chip27=tuple(CI["low_2027"]["chip27"]), chip28=tuple(tr["low"]), rho28=rho),
                "ours": dict(chip28=tuple(tr["ours"]), rho28=rho),
                "money_x1_3": dict(chip27=tuple(_rm["x1_3"]["chip27"]), chip28=tuple(tr["money_x1_3"]), rho28=rho),
                "at_capacity": dict(chip27=cap27, growth=g_cap, chip28=None)}

    cu_chk, _ = chip_runs(chip_worlds(tr0))
    for c in WORLDS:
        assert np.array_equal(cu_chk[c], cu0[c]), c       # the chip worlds as rebuilt are the stored ones
    del cu_chk
    cu_t, _ = chip_runs(chip_worlds(tr_t))

    # ---- 5) the chip-side arrays, built once: fiber's four cases on the stored chips and on the tool-slip chips ----
    CF = {"small_sites_fiber": {}, "all": {}}
    for nm, pl in FIBER_CASES:
        key = "%s|%s" % (nm, pl)
        CF["small_sites_fiber"][key] = fiber_cut(cu0, nm, pl)
        CF["all"][key] = fiber_cut(cu_t, nm, pl)
    del cu_t

    def plain(cu, pw):
        return blends(cells(cu, pw, 6)), oo_raw(cu, pw)

    def weighted(cf, pw):
        """The four fiber cases, each blended from its six-decimal cells, weighted with WP64's case weights (the order
        and sums of WP129's fiber step); the base model's raw share weighted the same way."""
        wb = {b: {y: 0.0 for y in YEARS_OUT} for b in BLENDS}
        wo = {y: 0.0 for y in YEARS_OUT}
        for nm, pl in FIBER_CASES:
            key = "%s|%s" % (nm, pl)
            bl, oo = plain(cf[key], pw)
            for b in BLENDS:
                for y in YEARS_OUT:
                    wb[b][y] += FW[key] * bl[b][y]
            for y in YEARS_OUT:
                wo[y] += FW[key] * oo[y]
        return wb, wo

    def read_all(pw):
        pws = with_small(pw)
        return {"stored": plain(cu0, pw), "small_sites_fiber": weighted(CF["small_sites_fiber"], pws),
                "all": weighted(CF["all"], pws)}

    # ---- 6) the shock ladder's units and cases (the method and files of supply/screen/build_shocks.py) ----
    K = SCR["shocks"]
    SC = J("supply/screen/out/screen.json")
    SB = J("supply/standby/out/standby_balance.json")
    GS = J("supply/gas/out/gas_balance.json")
    TX = J("sites/out/texas_freeze_2028.json")
    GI = J("supply/grid/inputs/grid_inputs.json")
    MU = SC["moratoria"]["unit_cuts_gw"]
    TXC = {c["id"]: c for c in TX["cases"]}
    UNIT = {"jupiter": {y: GS["jupiter_slip_test"][str(y)]["load_lost_gw"][1] for y in SY},
            "sa": {2027: MU["sa"]["2027"], 2028: 0.0},
            "rystad": {y: MU["rystad"][str(y)] for y in SY},
            "standby_half": {y: SB["by_year"][str(y)]["ai_grid_gw_waiting_for_sets"]["grid_rules"]["mean"] for y in SY},
            "standby_full": {y: SB["by_year"][str(y)]["ai_grid_gw_waiting_for_sets"]["full_backup"]["p50"] for y in SY},
            "pjm_hold": {y: K["units"]["pjm_hold"]["peak_gw_not_served"][str(y)] / GI["pjm"]["u_peak"][1] for y in SY},
            "ercot_pause": {2027: 0.0, 2028: TXC["base"]["total_on"][1] - TXC["ercot_pause_to_end_2028"]["total_on"][1]},
            "nova_hold": {y: K["units"]["nova_hold"]["peak_gw_held"][str(y)] / GI["pjm"]["u_peak"][1] for y in SY}}
    assert set(UNIT) == set(K["units"]), "units in the inputs and this script differ"
    for u, v in UNIT.items():
        for y in SY:
            assert hround(v[y], 2) == SH["units_gw"][u][str(y)], (u, y, v[y])
    grid_p50 = {y: GR["base"][y - 2026]["grid"][1] for y in SY}
    LAD = {c["id"]: c for c in K["ladder"]}
    SHC = {c["id"]: c for c in SH["cases"]}
    assert list(P["cases"]) == [c["id"] for c in SH["cases"]], "the cases are the stored ladder's, in its order"
    cases = []
    for cid in P["cases"]:
        units = {str(y): [] for y in SY} if cid == "base" else LAD[cid]["cut"]
        cut = {y: sum(UNIT[u][y] for u in units[str(y)]) for y in SY}
        mult = {y: 1.0 - cut[y] / grid_p50[y] for y in SY}
        for y in SY:                                      # the same cut and multiplier as the stored ladder
            assert hround(cut[y], 2) == SHC[cid][str(y)]["cut_gw"] and hround(mult[y], 4) == SHC[cid][str(y)]["grid_mult"], (cid, y)
        cases.append({"id": cid, "name": SHC[cid]["name"], "label": SHC[cid]["label"], "units": units, "cut": cut, "mult": mult})

    def kw_for(pk, mm):
        kw = dict(pk)
        v = list(kw.get("grid_mult", BASE["grid_mult"]))
        for t, k in mm.items():
            v[t] *= k
        kw["grid_mult"] = v
        return kw

    def power_runs(mm):
        pw = {}
        for p in PW:
            r = G["simulate"](G["variant"](**kw_for(PW[p], mm)))
            assert np.array_equal(r["chip_us"], cu_default), p          # chips do not depend on the grid cut
            pw[p] = r["power_ai"]
            del r
        return pw

    # ---- 7) each case: the shock as stored, with small sites and fiber, and with every chip-side item ----
    res = {}
    for i, c in enumerate(cases):
        mm = {y - 2026: c["mult"][y] for y in SY if c["cut"][y] > 0}
        pw = power_runs(mm)
        if c["id"] == "base":
            for p in PW:
                assert np.array_equal(pw[p], pai[p]), p   # no cut: the stored power runs
        if i == 1:                                        # power does not depend on chips under a cut either
            r = G["simulate"](G["variant"](**kw_for(PW["ours"], mm), **chip_worlds(tr0)["low"]))
            assert np.array_equal(r["power_ai"], pw["ours"]) and np.array_equal(r["chip_us"], cu0["low"])
            del r
        rd = read_all(pw)
        c6 = cells(cu0, pw, 6)
        for y in READ_YEARS:                              # the ladder's stored chances come back (its own sums)
            assert hround(rd["stored"][1][y], 3) == SHC[c["id"]][y]["base_p"], (c["id"], y, rd["stored"][1][y])
            for wn in ("inside_view", "reconciled"):
                wt = DBW[wn]
                v = sum(wt["power"][p] * wt["chips"][ch] * c6[y][p][ch] for p in wt["power"] for ch in wt["chips"])
                assert hround(v, 4) == SHC[c["id"]][y][wn], (c["id"], y, wn, v)
                assert abs(v - rd["stored"][0][wn][y]) < 1e-12, (c["id"], y, wn)
        del c6, pw
        res[c["id"]] = rd
        print("case", c["id"], {y: (round(rd["stored"][0]["reconciled"][y], 4), round(rd["all"][0]["reconciled"][y], 4))
                                for y in READ_YEARS}, flush=True)
    checks["ladder_chances_come_back"] = len(cases)
    b0 = res["base"]
    for b in BLENDS:                                      # no shock: WP129's steps come back exactly (six decimals)
        for y in YEARS_OUT:
            assert rh(b0["stored"][0][b][y], 6) == OSR["steps"]["stored"]["blends_6dp"][b][y], (b, y)
            assert rh(b0["small_sites_fiber"][0][b][y], 6) == OSR["steps"]["small_sites_fiber"]["blends_6dp"][b][y], (b, y)
            assert rh(b0["all"][0][b][y], 6) == OSR["steps"]["all"]["blends_6dp"][b][y], (b, y)
    for y in YEARS_OUT:
        assert rh(b0["all"][1][y], 3) == OSR["steps"]["all"]["ours_ours"][y], y
    checks["no_shock_gives_wp129"] = True
    for c in cases:                                       # the chip-side items raise each case's 2027-2028 shares
        for b in BLENDS:
            for y in READ_YEARS:
                assert res[c["id"]]["small_sites_fiber"][0][b][y] >= res[c["id"]]["stored"][0][b][y] - 1e-12, (c["id"], b, y)
                if y == "2028":
                    assert res[c["id"]]["all"][0][b][y] >= res[c["id"]]["small_sites_fiber"][0][b][y] - 1e-12, (c["id"], b)
    checks["chip_side_items_raise_every_case"] = True

    # ---- 8) even points: the same-year grid cut at which the reconciled share hits a target ----
    EP = P["even_points"]
    assert EP["blend"] == "reconciled" and tuple(EP["years"]) == READ_YEARS
    WR = RC["blends"]["reconciled"]["weights"]

    def blend_y(cu, pw, y):
        t = t_of[y]
        c6 = {p: {c: hset(float((cu[c][:, t] - pw[p][:, t] < 0).mean()), 6) for c in WORLDS} for p in PW}
        return sum(wp * sum(WR["chips"][c] * c6[p][c] for c in WR["chips"]) for p, wp in WR["power"].items())

    def weighted_y(cf, pw, y):
        v = 0.0
        for nm, pl in FIBER_CASES:
            key = "%s|%s" % (nm, pl)
            v += FW[key] * blend_y(cf[key], pw, y)
        return v

    memo = {y: {} for y in READ_YEARS}

    def at_cut(y, gw):
        if gw not in memo[y]:
            pw = power_runs({t_of[y]: 1.0 - gw / grid_p50[int(y)]})
            pws = with_small(pw)
            memo[y][gw] = {"stored": blend_y(cu0, pw, y), "small_sites_fiber": weighted_y(CF["small_sites_fiber"], pws, y),
                           "all": weighted_y(CF["all"], pws, y)}
            del pw, pws
        return memo[y][gw]

    for y in READ_YEARS:                                  # no cut: the stored and WP129 readings, to the last bit
        v = at_cut(y, 0.0)
        assert v["stored"] == b0["stored"][0]["reconciled"][y] and v["all"] == b0["all"][0]["reconciled"][y], y
        assert v["small_sites_fiber"] == b0["small_sites_fiber"][0]["reconciled"][y], y
    lo0, hi0 = (float(v) for v in EP["bracket_gw"])
    tol = float(EP["tolerance_gw"])
    call_raw = {y: bl0["reconciled"][y] for y in READ_YEARS}

    def even_point(y, side, target):
        lo, hi = lo0, hi0
        flo, fhi = at_cut(y, lo)[side], at_cut(y, hi)[side]
        if not flo >= target >= fhi:
            raise SystemExit("the bracket does not hold the target: %s %s %r %r %r" % (y, side, flo, target, fhi))
        n = 0
        while hi - lo > tol:
            mid = (lo + hi) / 2.0
            fm = at_cut(y, mid)[side]
            if fm >= target:
                lo, flo = mid, fm
            else:
                hi, fhi = mid, fm
            n += 1
        return {"cut_gw": (lo + hi) / 2.0, "bracket_gw": [lo, hi], "share_at_bracket": [flo, fhi], "halvings": n}

    SEARCH = (("stored", "one_half"), ("small_sites_fiber", "one_half"), ("all", "one_half"),
              ("small_sites_fiber", "the_call"), ("all", "the_call"))
    ev = {}
    for y in READ_YEARS:
        ev[y] = {}
        for side, tg in SEARCH:
            target = float(EP["one_half"]) if tg == "one_half" else call_raw[y]
            ev[y]["%s_to_%s" % (side, tg)] = even_point(y, side, target)
        pts = sorted(memo[y])                             # the share falls as the cut grows (every point searched)
        for side in SIDES:
            seq = [memo[y][g][side] for g in pts]
            assert all(a >= b for a, b in zip(seq, seq[1:])), (y, side)
        print("even", y, {k: round(v["cut_gw"], 3) for k, v in ev[y].items()}, "points", len(pts), flush=True)
    checks["share_falls_as_the_cut_grows"] = True
    n_points = {y: len(memo[y]) for y in READ_YEARS}
    del memo, CF

    # ---- 9) outputs ----
    def bl_out(bl, nd, years=YEARS_OUT):
        return {b: {y: rh(bl[b][y], nd) for y in years} for b in BLENDS}

    def side_out(pair):
        bl, oo = pair
        return {"blends": bl_out(bl, 3, READ_YEARS), "blends_6dp": bl_out(bl, 6, READ_YEARS),
                "ours_ours": {y: rh(oo[y], 3) for y in READ_YEARS}}

    case_out = []
    for c in cases:
        rd = res[c["id"]]
        case_out.append({"id": c["id"], "name": c["name"], "label": c["label"], "units": c["units"],
                         "cut_gw": {str(y): rh(c["cut"][y], 2) for y in SY},
                         "grid_mult": {str(y): rh(c["mult"][y], 4) for y in SY},
                         **{s: side_out(rd[s]) for s in SIDES}})
    rec = {c["id"]: {s: res[c["id"]][s][0]["reconciled"] for s in SIDES} for c in cases}
    summary = {}
    for y in READ_YEARS:
        summary[y] = {
            "two_sided_at_or_above_one_half": [c["id"] for c in cases if rec[c["id"]]["all"][y] >= 0.5],
            "two_sided_below_the_call": [c["id"] for c in cases if rec[c["id"]]["all"][y] < call_raw[y]],
            "stored_at_or_above_one_half": [c["id"] for c in cases if rec[c["id"]]["stored"][y] >= 0.5]}
    out = {
        "as_of": "2026-12-21",
        "about": ("WP130: both sides together. WP129's chip-side items (small sites WP81, fiber WP64, the chip-tool slip "
                  "with HBM held WP124 and WP126) with each named power shock of the shock ladder (WP34, WP35, WP42) on "
                  "the same draws of the gap model's 20 reconciliation worlds, and the same-year power cut at which "
                  "the reconciled share hits one half or the call. A sensitivity: no stored output moves and the call "
                  "does not change. Model output (E)."),
        "check": dict(checks, draws_gap_model=N, draws_chip_inputs=NC, even_point_runs=n_points),
        "inputs": {"cases": list(P["cases"]), "small_sites_under_shocks": P["small_sites_under_shocks"],
                   "chip_side_inputs": P["chip_side_inputs"],
                   "even_points": {"blend": EP["blend"], "bracket_gw": EP["bracket_gw"], "tolerance_gw": EP["tolerance_gw"],
                                   "grid_p50_gw": {str(y): grid_p50[y] for y in SY}}},
        "the_call_reconciled": {y: rh(call_raw[y], 3) for y in READ_YEARS},
        "the_call_reconciled_6dp": {y: rh(call_raw[y], 6) for y in READ_YEARS},
        "cases": case_out,
        "even_points_gw": {y: {k: {"cut_gw": rh(v["cut_gw"], 2), "bracket_gw": [rh(v["bracket_gw"][0], 4), rh(v["bracket_gw"][1], 4)],
                                   "share_at_bracket": [rh(v["share_at_bracket"][0], 6), rh(v["share_at_bracket"][1], 6)],
                                   "halvings": v["halvings"]}
                               for k, v in ev[y].items()} for y in READ_YEARS},
        "summary": summary,
        "notes": {
            "sides": ("'stored' = the shock with chips as stored (the ladder's own run); 'small_sites_fiber' = with small "
                      "sites and fiber's four cases weighted; 'all' = also with the chip-tool slip with HBM held (a stress "
                      "case)."),
            "even_points": ("A same-year cut from the grid line in all five power worlds (the ladder's method); a "
                            "negative cut adds grid power. 'x_to_the_call' is the cut that brings side x back to the "
                            "call's stored reconciled share: what the chip-side items are worth in GW of power that "
                            "year."),
            "cases": ("The ladder's cases are named stress cases, not central estimates; the combinations add their "
                      "units (upper bounds). The two Texas cases come from a stored WP12 output and are not run here."),
            "small_sites": ("Small sites are added after the shock and are not cut (the shocks are aimed at large "
                            "loads); some of them may already sit in WS13's reuse, so the chip-side lift is an upper side."),
        },
        "reads": ["recon/inputs/two_sided_inputs.json", "recon/inputs/one_sided_inputs.json", "recon/out/one_sided_run.json",
                  "recon/out/recon.json", "recon/inputs/outside_reports.json", "model/gap_model_v4.py",
                  "model/results/gap_results_v4.json", "model/chip_inputs_v4.py", "model/inputs/chip_inputs_v4.json",
                  "model/results/chip_inputs_v4.json", "supply/screen/inputs/screen_inputs.json",
                  "supply/screen/out/screen.json", "supply/screen/out/shocks.json", "supply/standby/out/standby_balance.json",
                  "supply/gas/out/gas_balance.json", "sites/out/texas_freeze_2028.json", "supply/grid/inputs/grid_inputs.json",
                  "supply/optics/fiber_gap_run.py", "supply/optics/inputs/fiber_inputs.json",
                  "supply/optics/out/optics_balance.json", "chain/out/chain.json", "supply/hbm/hbm_slip_check.py",
                  "supply/hbm/build_hbm.py", "supply/hbm/inputs/hbm_inputs.json", "supply/hbm/out/hbm_slip_check.json",
                  "supply/hbm/out/hbm_balance.json", "supply/hbm/out/hbm_gap_run.json",
                  "supply/accelerators/out/plan_2027.json", "supply/dram/tool_price_check.py", "supply/dram/build_dram.py",
                  "supply/dram/inputs/dram_inputs.json", "supply/dram/out/tool_price_check.json"],
    }
    os.makedirs(out_dir, exist_ok=True)
    with open(os.path.join(out_dir, "two_sided_run.json"), "w") as f:
        json.dump(out, f, indent=1)
        f.write("\n")

    CO = {c["id"]: c for c in out["cases"]}
    EV = out["even_points_gw"]

    def cut_txt(c):
        return "%s / %s" % (g1(c["cut_gw"]["2027"]), g1(c["cut_gw"]["2028"]))

    order = sorted(out["cases"], key=lambda c: (c["cut_gw"]["2027"].raw, c["cut_gw"]["2028"].raw))
    L = ["# Both sides together: the chip-side items with each named power shock (WP130)", "",
         "Model output (E). WP129's chip-side items (small sites, fiber in four cases weighted, the chip-tool slip with "
         "HBM held) and each case of the shock ladder (WP34, WP35, WP42) on the same draws of the gap model's 20 "
         "reconciliation worlds (%d draws). Shares of runs in which chips are the limit. 'Shock alone' is the ladder's "
         "stored run; with no shock, 'with every chip-side item' is WP129's result. The ladder's cases are named stress "
         "cases (combinations add their units, so they are upper bounds); the chip-tool slip is a stress case too." % N, "",
         "| Named power shock | Label | Cut 2027 / 2028, GW | Reconciled 2027, shock alone | Reconciled 2027, with every "
         "chip-side item | Reconciled 2028, shock alone | Reconciled 2028, with every chip-side item | Base model "
         "2027 / 2028, with every chip-side item |",
         "| --- | --- | --- | --- | --- | --- | --- | --- |"]
    for c in order:
        L.append("| %s | %s | %s | %s | %s | %s | %s | %s / %s |" % (
            c["name"], c["label"], cut_txt(c), pc(c["stored"]["blends"]["reconciled"]["2027"]),
            pc(c["all"]["blends"]["reconciled"]["2027"]), pc(c["stored"]["blends"]["reconciled"]["2028"]),
            pc(c["all"]["blends"]["reconciled"]["2028"]), pc(c["all"]["ours_ours"]["2027"]), pc(c["all"]["ours_ours"]["2028"])))

    def ev_txt(y, k):
        return g1(EV[y][k]["cut_gw"])

    L += ["", "Even points (reconciled; a same-year cut from the grid line in all five power worlds, the ladder's "
              "method; a negative cut adds power):", ""]
    for y in READ_YEARS:
        L.append("- %s: as stored, the share is one half at a cut of %s GW; with every chip-side item at %s GW (small "
                 "sites and fiber only: %s GW). The cut that brings the share with every chip-side item back to the call's "
                 "%s is %s GW (small sites and fiber only: %s GW): what the chip-side items are worth in %s power." % (
                     y, ev_txt(y, "stored_to_one_half"), ev_txt(y, "all_to_one_half"),
                     ev_txt(y, "small_sites_fiber_to_one_half"), pc(out["the_call_reconciled"][y]),
                     ev_txt(y, "all_to_the_call"), ev_txt(y, "small_sites_fiber_to_the_call"), y))
    s27, s28 = summary["2027"], summary["2028"]

    def names(ids):
        return "; ".join(CO[i]["name"] for i in ids) or "none"

    L += ["", "Cases in which reconciled 2027 is one half or more with every chip-side item: %s (as stored: %s). Cases in "
              "which it stays below the call's %s: %s." % (
                  names(s27["two_sided_at_or_above_one_half"]), names(s27["stored_at_or_above_one_half"]),
                  pc(out["the_call_reconciled"]["2027"]), names(s27["two_sided_below_the_call"])),
          "Cases in which reconciled 2028 is one half or more with every chip-side item: %s (as stored: %s)." % (
              names(s28["two_sided_at_or_above_one_half"]), names(s28["stored_at_or_above_one_half"])), ""]
    with open(os.path.join(out_dir, "two_sided_run.md"), "w") as f:
        f.write("\n".join(L))
    print("\n".join(L))


if __name__ == "__main__":
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    main(sys.argv[1], sys.argv[2])
