"""WP64 (2026-12-19): the fiber cap inside the gap model's own draws, and named checks on fiber per GW.

Question: WP63 (supply/optics/fiber_check.py) found that fiber can cap US AI chips in 2027 (27% of draws on our
bottom-up fiber per GW, 95% at TrendForce's data-center shares) and read the effect on the call through a straight
line (WP62's room, which moves our chip path only): the 2027 reconciled chance that chips bind went from 46% to about
48% (bottom-up) or 59% (TrendForce). This script puts the US fiber ceiling into the gap model's own draws, in all 20
reconciliation worlds, with the chips that wait carried into the next year, and asks how much the call moves.

Method ([E] unless the inputs label a value [F] or [F, secondary]):
1) Gap model: execute model/gap_model_v4.py up to its reconciliation grid (as supply/money/money_ladder.py does) and
   assert the base reproduces model/results/gap_results_v4.json. Build the 20 worlds (5 power paths x 4 chip paths)
   with the grid's own definitions and assert every cell without fiber reproduces recon/out/recon.json (100 cells).
   Power does not depend on chips in the model (asserted), so a fiber cut changes only the chip side of each world.
2) Fiber: the inputs, seed and draw order of fiber_check.py (fiber per GW, the lead, output, shares, the 2026 anchor,
   TrendForce's scale). Check: fed the chip chain's draws, this script gives fiber_check's chances that fiber caps US
   chips and its cuts exactly.
3) Each world, each draw: the US fiber need in year t is fiber per GW x (s x US chips(t) + (1 - s) x US chips(t+1)),
   plus fiber still owed from last year; the US build can take its 2026 share of non-Chinese output plus the points
   other users give up (fiber_check's anchor). The 2026 anchor and TrendForce's scale are set once per draw on our chip
   path and kept in every world: 2026 is history in all of them, and TrendForce's shares are a claim on fiber per GW,
   not on the number of chips (sensitivity: each path's own anchor).
4) Where the shortfall falls: 'own' = on the year's own installs (WP63's reading); 'queue' = on fiber bought ahead for
   next year's halls first, then on the year's own installs. Chips that wait leave year t and join year t+1; the fiber
   they lack is owed in t+1 (sensitivity: each year tested on its own). 2029 gets the 2028 chips that waited, with no
   fiber test (the fiber balance runs to 2028; TrendForce sees the shortage last to at least 2028).
5) The gap is US chips that can fill sites less usable power for AI, as in the model; the chance chips bind is the
   share of draws with a negative gap (here: chips, with the fiber to cable them, are short of power). The reconciled
   chance blends the 20 worlds with recon.json's weights; points by chip path show where the move comes from.
6) One fiber-adjusted reading weights the four cases (inputs: calibration_wp64.case_weights). A sweep scales fiber per
   GW in 2027-2028 by g (2026 fixed by the anchor) and finds where 2027 turns to chips.
7) Named checks on fiber per GW: Microsoft's Fairwater Wisconsin statement and Corning's fibers per GPU, against our
   per-accelerator fiber; the growth in fiber per accelerator that TrendForce's shares imply.

A check: fiber is not a cap in the gap model, and the call numbers do not change.

Usage: python3 -I supply/optics/fiber_gap_run.py supply/optics/inputs/fiber_inputs.json supply/optics/out
(run from ai-power-vs-chips/; about 25 seconds). Writes fiber_gap_run.json and fiber_gap_run.md.
"""
import json
import math
import os
import sys
from decimal import Decimal, ROUND_HALF_UP

import numpy as np
import os as _os, sys as _sys  # noqa: E401  WP109: one rounding rule for every script
_sys.path.insert(0, _os.path.join(_os.path.dirname(_os.path.abspath(__file__)), "..", "..", "lib"))
from hround import hround, hq, hset  # noqa: E402  (lib/hround.py: round half-up on a tie, as the doc does)

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
Z90 = 1.2816
TOL = 1e-9


def J(rel):
    return json.load(open(os.path.join(ROOT, rel)))


class Stored(float):
    """WP108: a store that keeps the raw value it came from. json writes the stored value and the sums below use it
    as before; the markdown rounds once from .raw (0.895 from 0.8949 is 89.5%, not 90%)."""
    __slots__ = ("raw",)


def rh(x, nd=2):
    q = Decimal(1).scaleb(-nd)
    s = Stored(float(hq(Decimal(repr(float(x))), q)))
    s.raw = getattr(x, "raw", float(x))
    return s


def pc(x):
    """A share as a whole percent, rounded half up once from the raw value (WP108). A share whose store sits on a
    rounding edge (x.5% as stored) shows one decimal (the WP105 rule, as the report shows it)."""
    d = Decimal(repr(float(getattr(x, "raw", x)))) * 100
    if abs(Decimal(repr(float(x))) * 100) % 1 == Decimal("0.5"):
        return "%s%%" % hq(d, Decimal("0.1"))
    return "%d%%" % int(hq(d, Decimal(1)))


def pct3(x, nd=1):
    return [rh(np.percentile(x, p), nd) for p in (10, 50, 90)]


def tp(z, lo, med, hi):
    """Two-piece normal (linear) from (p10, p50, p90), as fiber_check.py."""
    lo, med, hi = float(lo), float(med), float(hi)
    return med + np.where(z < 0, z * (med - lo) / Z90, z * (hi - med) / Z90)


def exec_head(path, mark, ns):
    src = open(path, encoding="utf-8").read()
    assert src.count(mark) == 1, (path, mark)
    i = src.index(mark)
    exec(compile(src[:i], path, "exec"), ns)
    return ns


def fiber_draws(P, OB, CH, N, seed):
    """fiber_check.py's draws, in its order (same seed, same calls), through the 2026 anchor. The chain's chip draws
    come first (zc); they serve the check against fiber_check and are not used in the gap-model run."""
    YRS = P["years"]
    Y4 = YRS + [str(int(YRS[-1]) + 1)]
    rng = np.random.default_rng(seed)
    rho = float(P["chips"]["year_rho"])
    zc, prev = {}, None
    for y in Y4:
        e = rng.standard_normal(N)
        zc[y] = e if prev is None else rho * prev + math.sqrt(1 - rho * rho) * e
        prev = zc[y]
    F = {"YRS": YRS, "Y4": Y4}
    F["chain_g"] = {y: np.maximum(tp(zc[y], *CH[y]["chip_global"]), 0.0) for y in Y4}
    F["chain_us"] = {y: np.maximum(tp(zc[y], *CH[y]["chip_us"]), 0.0) for y in Y4}
    zch = rng.standard_normal(N)
    F["china"] = {y: np.maximum(tp(zch, *P["china_ai_gw"][y]), 0.0) for y in Y4}
    NA = P["non_ai_dc_gw"]
    F["nonai"] = {y: np.maximum(tp(rng.standard_normal(N), *NA["each_year"]), 0.0) for y in YRS}
    F["nonai_rel"] = np.clip(tp(rng.standard_normal(N), *NA["intensity_vs_ai"]), 0.05, 1.5)
    ID = P["intra_dc"]
    z_pe, z_f, z_l = rng.standard_normal(N), rng.standard_normal(N), rng.standard_normal(N)
    ks = np.maximum(tp(rng.standard_normal(N), *ID["structured_factor"]), 1.0)
    OS = ID["optical_scale_up"]
    z_os = rng.standard_normal(N)
    os_f = np.maximum(tp(rng.standard_normal(N), *OS["fibers_per_accelerator"]), 0.0)
    os_km = np.maximum(tp(rng.standard_normal(N), *OS["km"]), 0.0)
    dci = np.maximum(tp(rng.standard_normal(N), *P["dci_m_fkm_per_gw"]), 0.0)
    F["intra"], F["inten"], F["acc_m"], F["fibers_per_acc"], F["fibers_per_acc_spares"] = {}, {}, {}, {}, {}
    for y in YRS:
        pe = np.maximum(tp(z_pe, *OB["by_year"][y]["intensity_m_800geq_per_gw_p10_p50_p90"]), 0.0)
        fpl = np.maximum(tp(z_f, *ID["fibers_per_link_800geq"][y]), 2.0)
        lkm = np.maximum(tp(z_l, *ID["link_km"][y]), 0.02)
        acc_m = 1000.0 / CH[y]["kw_per_accelerator"] / 1000.0
        links_fkm = pe / 2.0 * fpl * lkm * ks
        sh = np.clip(tp(z_os, *OS["share_of_accelerators"][y]), 0.0, 1.0)
        osu = acc_m * sh * os_f * os_km
        F["intra"][y] = links_fkm + osu
        F["inten"][y] = F["intra"][y] + dci
        F["acc_m"][y] = acc_m
        # fibers per accelerator (for the Corning check): links x fibers per link, without and with spare fibers,
        # plus optical scale-up fibers where used
        F["fibers_per_acc"][y] = pe / 2.0 * fpl / acc_m + sh * os_f
        F["fibers_per_acc_spares"][y] = pe / 2.0 * fpl * ks / acc_m + sh * os_f
    F["s"] = np.clip(tp(rng.standard_normal(N), *P["lead"]["same_year_share"]), 0.3, 1.0)
    S = P["supply"]
    out = {"2026": np.maximum(tp(rng.standard_normal(N), *S["world_output_2026_m_fkm"]), 1.0)}
    z_g7, z_g8 = rng.standard_normal(N), rng.standard_normal(N)
    out["2027"] = out["2026"] * np.maximum(tp(z_g7, *S["growth"]["2027"]), 0.9)
    out["2028"] = out["2027"] * np.maximum(tp(z_g8, *S["growth"]["2028"]), 0.9)
    ncs = np.clip(tp(rng.standard_normal(N), *S["non_china_share_of_output"]), 0.25, 0.7)
    F["out_nc"] = {y: out[y] * ncs for y in YRS}
    TD = P["top_down"]
    dc26 = rng.uniform(*TD["dc_share_2026"], N)
    dc27 = rng.uniform(*TD["dc_share_2027"], N)
    d27 = np.maximum(tp(rng.standard_normal(N), *TD["world_demand_growth_2027"]), 0.9)
    rng.standard_normal(N)                          # non-data-center demand growth (gnd): not used here, kept for order
    F["tf_dc"] = {"2026": TD["world_demand_2026_m_fkm"] * dc26, "2027": TD["world_demand_2026_m_fkm"] * d27 * dc27}
    AN = P["anchor_2026"]
    F["dus"] = [np.clip(tp(rng.standard_normal(N), *AN["us_share_points_per_year"]), 0.0, None) for _ in range(2)]
    F["CAP"] = float(AN["cap"])
    return F


def need_dc_world(F, gw_g):
    """World data-center fiber need (M fkm), 2026 and 2027, as fiber_check.py: non-China AI chips, China's AI chips and
    data centers without AI chips, with the lead."""
    s = F["s"]
    need_dc = {}
    for y in ("2026", "2027"):
        n = str(int(y) + 1)
        gb_g = s * gw_g[y] + (1 - s) * gw_g[n]
        gb_ch = s * F["china"][y] + (1 - s) * F["china"][n]
        need_dc[y] = F["inten"][y] * gb_g + F["inten"][y] * gb_ch + F["intra"][y] * F["nonai_rel"] * F["nonai"][y]
    return need_dc


def tf_scale(F, gw_g):
    """TrendForce intensity case (fiber_check.py): the scale that makes the world data-center total match TrendForce's
    data-center shares, per draw; 2028 keeps 2027's."""
    need_dc = need_dc_world(F, gw_g)
    k = {y: F["tf_dc"][y] / need_dc[y] for y in ("2026", "2027")}
    k["2028"] = k["2027"]
    return k


def anchor26(F, cu, sc):
    """The US share of non-Chinese output in 2026, taking the 2026 build (and fiber bought ahead for 2027) as served."""
    gb26 = F["s"] * cu["2026"] + (1 - F["s"]) * cu["2027"]
    return F["inten"]["2026"] * gb26 * sc["2026"] / F["out_nc"]["2026"]


def us_fiber(F, cu, sc, a26, place="own", carry=True):
    """The US fiber test for 2027 and 2028 on chip draws cu (dict year -> GW, 2026-2029).
    place: 'own' = the shortfall falls on the year's own installs (WP63's reading); 'queue' = on fiber bought ahead for
    next year's halls first. carry: chips that wait join next year's installs and the fiber they lack is owed next year.
    Returns the chips after the fiber test (2026-2029) and stats."""
    s = F["s"]
    new = {y: cu[y].copy() for y in cu}
    owed = None
    st = {}
    for i, y in enumerate(("2027", "2028")):
        n = str(int(y) + 1)
        it = F["inten"][y] * sc[y]                                      # M fkm per GW
        c_us = np.minimum(a26 + sum(F["dus"][:i + 1]), np.maximum(F["CAP"], a26))
        ceil = c_us * F["out_nc"][y] / it                               # GW of US build the fiber can serve
        gb = s * cu[y] + (1 - s) * cu[n]                                # GW the year's fiber purchase serves
        need = gb if owed is None else gb + owed / it                   # with fiber owed from last year, in GW
        short = np.maximum(need - ceil, 0.0)
        short = np.where(short > TOL * gb, short, 0.0)                  # GW-equivalent of fiber not delivered
        if place == "queue":
            ahead = np.minimum(short, (1 - s) * cu[n])                  # bought-ahead fiber for next year's halls waits first
            own = short - ahead
        else:
            own = short
        wait = np.minimum(own, new[y]) if carry else np.minimum(own, cu[y])
        new[y] = new[y] - wait
        if carry:
            new[n] = new[n] + wait
            owed = short * it                                           # M fkm still needed next year
        st[y] = {"p_cap": float(np.mean(ceil < need * (1 - TOL))), "short_gw": short, "wait_gw": wait, "ceiling_gw": ceil}
    return new, st


def main():
    inp, out_dir = sys.argv[1], sys.argv[2]
    P = json.load(open(inp))
    OB = J("supply/optics/out/optics_balance.json")
    CH = J("chain/out/chain.json")["step6_gw"]
    FC = J("supply/optics/out/fiber_check.json")
    RC = J("recon/out/recon.json")
    ML = J("supply/money/out/money_ladder.json")
    SD = J("sites/out/site_detail.json")
    N_f, SEED = int(P["draws"]), int(P["seed"])

    # ---- 1) the gap model head and the 20 worlds ----
    G = exec_head(os.path.join(ROOT, "model/gap_model_v4.py"), "RECON_GRID = None",
                  {"__file__": os.path.join(ROOT, "model/gap_model_v4.py"), "__name__": "gap_model_head"})
    ref = J("model/results/gap_results_v4.json")["base"]
    for a, b in zip(G["out"]["base"], ref):
        for key in ("chip_us", "power_ai", "gap", "p_chips_bind", "idle_power_end"):
            assert a[key] == b[key], (a["year"], key, a[key], b[key])
    YEARS = G["YEARS"]
    N = int(G["N"])
    assert N == N_f, (N, N_f)
    CI = G["CI"]
    _rm = {k: v for k, v in CI["recon_money"].items() if k != "basis"}
    sap = G["scen"]["sa_like_power"]
    PW = {"sa_like": dict(grid=sap["grid"], btm_np=sap["btm_np"]), "ours": {}, "gov_pace": dict(grid=G["GOV_GRID"]),
          "pace_25gw": dict(power_mult=G["RECON_PM"]["recon_power_25gw_pace"]),
          "pace_17gw": dict(power_mult=G["RECON_PM"]["recon_power_17gw_pace"])}
    CW = {"low": dict(chip27=tuple(CI["low_2027"]["chip27"]), chip28=tuple(CI["low_2027"]["chip28"])),
          "ours": {},
          "money_x1_3": dict(chip27=tuple(_rm["x1_3"]["chip27"]), chip28=tuple(_rm["x1_3"]["chip28"])),
          "at_capacity": dict(chip27=G["cap27"], growth=G["g_cap"], chip28=None)}
    RW, MX = RC["blends"]["reconciled"]["weights"], RC["p_chips_bind_by_world"]
    assert set(PW) == set(RW["power"]) and set(CW) == set(RW["chips"])
    cu_w, cg_w, pai_w = {}, {}, {}
    for p in PW:
        for c in CW:
            r = G["simulate"](G["variant"](**PW[p], **CW[c]))
            rows = G["summarize"](r)
            for t, y in enumerate(YEARS):                       # every stored cell comes back exactly
                assert rows[t]["p_chips_bind"] == MX[str(y)][p][c], (p, c, y, rows[t]["p_chips_bind"], MX[str(y)][p][c])
            if c in cu_w:
                assert np.array_equal(cu_w[c], r["chip_us"]) and np.array_equal(cg_w[c], r["chip_global"]), (p, c)
            else:
                cu_w[c], cg_w[c] = r["chip_us"], r["chip_global"]
            if p in pai_w:
                assert np.array_equal(pai_w[p], r["power_ai"]), (p, c)       # power does not depend on chips
            else:
                pai_w[p] = r["power_ai"]
            del r
    t_of = {str(y): t for t, y in enumerate(YEARS)}

    def cells(cu_by_c, nd=3):
        """P(chips bind) by year, power path and chip path; rounded as the model rounds (3 decimals): a copy of the
        model's stored run shares, so a set value (lib/hround.py hset). nd=6: the six-decimal copies that the model
        stores for the reconciliation (raw6), which the blends weight (WP111)."""
        res = {}
        for y in YEARS:
            t = t_of[str(y)]
            res[str(y)] = {p: {c: hset(float((cu_by_c[c][:, t] - pai_w[p][:, t] < 0).mean()), nd) for c in CW} for p in PW}
        return res

    def blend(cl, y):
        return sum(wp * sum(RW["chips"][c] * cl[y][p][c] for c in CW) for p, wp in RW["power"].items())

    base_cells, base6 = cells(cu_w), cells(cu_w, 6)
    rec0 = {str(y): blend(base6, str(y)) for y in YEARS}
    for y in YEARS:
        assert abs(rec0[str(y)] - RC["blends"]["reconciled"]["p_chips_bind"][str(y)]) < 0.0005, (y, rec0[str(y)])
    assert abs(rh(rec0["2027"], 4) - ML["base"]["2027"]["reconciled"]) < 1e-9 and abs(rh(rec0["2028"], 4) - ML["base"]["2028"]["reconciled"]) < 1e-9

    # ---- 2) fiber draws, and the check against fiber_check.py ----
    F = fiber_draws(P, OB, CH, N, SEED)
    k_chain = tf_scale(F, F["chain_g"])
    valid = {}
    for nm, sc in (("bottom_up", {y: 1.0 for y in F["YRS"]}), ("trendforce_intensity", k_chain)):
        a26 = anchor26(F, F["chain_us"], sc)
        _, st = us_fiber(F, F["chain_us"], sc, a26, place="own", carry=False)
        valid[nm] = {}
        for y in ("2027", "2028"):
            got = {"p_ceiling_below_chips_us": rh(st[y]["p_cap"], 3), "us_gw_cut_mean": rh(np.mean(st[y]["short_gw"]), 2),
                   "us_gw_cut_p90": rh(np.percentile(st[y]["short_gw"], 90), 2)}
            want = {key: FC["by_year"][y][nm][key] for key in got}
            assert got == want, (nm, y, got, want)
            valid[nm][y] = got

    # ---- 3) the fiber test in each world ----
    def gw_dict(arr):
        return {str(y): arr[:, t_of[str(y)]] for y in YEARS}

    ours_us, ours_g = gw_dict(cu_w["ours"]), gw_dict(cg_w["ours"])
    one = {y: 1.0 for y in F["YRS"]}
    k_ours = tf_scale(F, ours_g)
    A26_bu, A26_tf = anchor26(F, ours_us, one), anchor26(F, ours_us, k_ours)
    pa_o = pai_w["ours"]
    raw = {}

    def run_case(key, sc, a26, place, carry=True, detail=True):
        cu_new, stats = {}, {}
        for c in CW:
            d = gw_dict(cu_w[c])
            a = anchor26(F, d, sc) if a26 is None else a26          # None: each world's own 2026 anchor (sensitivity)
            new, st = us_fiber(F, {y: d[y] for y in ("2026", "2027", "2028", "2029")}, sc, a, place=place, carry=carry)
            arr = cu_w[c].copy()
            for y in ("2027", "2028", "2029"):
                arr[:, t_of[y]] = new[y]
            cu_new[c] = arr
            stats[c] = st
        cl, cl6 = cells(cu_new), cells(cu_new, 6)
        raw[key] = {str(y): blend(cl6, str(y)) for y in YEARS}
        res_ = {"reconciled": {y: rh(v, 4) for y, v in raw[key].items()}, "ours_ours": {str(y): cl[str(y)]["ours"]["ours"] for y in YEARS},
                "points_by_chip_path": {y: {c: rh(100 * RW["chips"][c] * sum(wp * (cl6[y][p][c] - base6[y][p][c]) for p, wp in RW["power"].items()), 2)
                                            for c in CW} for y in ("2027", "2028")}}
        if not detail:
            return res_
        o_old, o_new = cu_w["ours"], cu_new["ours"]
        flips = {}
        for y in ("2027", "2028", "2029"):
            t = t_of[y]
            was, now = o_old[:, t] - pa_o[:, t] < 0, o_new[:, t] - pa_o[:, t] < 0
            flips[y] = {"power_to_chips": rh(np.mean(~was & now), 3), "chips_to_power": rh(np.mean(was & ~now), 3)}
        cum0 = np.minimum(np.cumsum(o_old, axis=1), np.cumsum(pa_o, axis=1))
        cum1 = np.minimum(np.cumsum(o_new, axis=1), np.cumsum(pa_o, axis=1))
        en0, en1 = np.diff(cum0, axis=1, prepend=0.0), np.diff(cum1, axis=1, prepend=0.0)
        so = stats["ours"]
        res_.update({
            "cells": cl,
            "ours_world_fiber": {y: {"p_fiber_short": rh(so[y]["p_cap"], 3), "us_gw_short_mean": rh(np.mean(so[y]["short_gw"]), 2),
                                     "us_gw_wait_mean": rh(np.mean(so[y]["wait_gw"]), 2), "us_gw_wait_p90": rh(np.percentile(so[y]["wait_gw"], 90), 2),
                                     "ceiling_us_gw": pct3(so[y]["ceiling_gw"], 1)} for y in ("2027", "2028")},
            "wait_mean_by_chip_path": {c: {y: rh(np.mean(stats[c][y]["wait_gw"]), 2) for y in ("2027", "2028")} for c in CW},
            "p_fiber_short_by_chip_path": {c: {y: rh(stats[c][y]["p_cap"], 3) for y in ("2027", "2028")} for c in CW},
            "flips_ours_ours": flips,
            "energized_change_mean_gw_ours_ours": {y: rh(np.mean(en1[:, t_of[y]] - en0[:, t_of[y]]), 2) for y in ("2027", "2028", "2029")},
            "energized_end_2028_change_mean_gw_ours_ours": rh(np.mean(cum1[:, t_of["2028"]] - cum0[:, t_of["2028"]]), 2),
        })
        return res_

    INT = {"bottom_up": (one, A26_bu), "trendforce_intensity": (k_ours, A26_tf)}
    cases = {}
    for nm, (sc, a26) in INT.items():
        for place in ("own", "queue"):
            key = "%s|%s" % (nm, place)
            cases[key] = run_case(key, sc, a26, place)
            print(key, cases[key]["reconciled"], cases[key]["ours_ours"], flush=True)
    # each year's test on its own (as WP63): no carry of chips or owed fiber; 2027 is the same by construction
    nocarry = {nm: run_case(nm + "|own|no_carry", sc, a26, "own", carry=False, detail=False) for nm, (sc, a26) in INT.items()}
    for nm in INT:
        assert nocarry[nm]["reconciled"]["2027"] == cases[nm + "|own"]["reconciled"]["2027"]
    # each chip path's own 2026 anchor (its 2027 halls' fiber bought ahead in 2026 counts as served)
    anchor_own = {nm: run_case(nm + "|own|anchor_per_world", sc, None, "own", detail=False) for nm, (sc, a26) in INT.items()}

    # one fiber-adjusted reading: the four cases weighted
    CAL = P["calibration_wp64"]
    CWT = CAL["case_weights"]
    assert abs(sum(CWT["intensity"].values()) - 1) < 1e-12 and abs(sum(CWT["placement"].values()) - 1) < 1e-12
    wts = {"%s|%s" % (nm, pl): CWT["intensity"][nm] * CWT["placement"][pl] for nm in INT for pl in ("own", "queue")}
    weighted = {"weights": CWT, "reconciled": {str(y): rh(sum(w * raw[k_][str(y)] for k_, w in wts.items()), 4) for y in YEARS},
                "ours_ours": {str(y): rh(sum(w * cases[k_]["ours_ours"][str(y)] for k_, w in wts.items()), 3) for y in YEARS},
                "energized_end_2028_change_mean_gw_ours_ours": rh(sum(w * cases[k_]["energized_end_2028_change_mean_gw_ours_ours"] for k_, w in wts.items()), 2)}

    # sweep: fiber per GW in 2027-2028 times g (2026 unchanged), bottom-up anchor
    nd_o = need_dc_world(F, ours_g)
    dc_growth_ours = float(np.median(nd_o["2027"] / nd_o["2026"]))
    dc_growth_tf = float(np.median(F["tf_dc"]["2027"] / F["tf_dc"]["2026"]))
    sweep = {"basis": CAL["sweep_basis"], "own": {}, "queue": {}}
    for g in CAL["sweep_extra_growth_2027"]:
        sc = {"2026": 1.0, "2027": float(g), "2028": float(g)}
        for pl in ("own", "queue"):
            r = run_case("sweep|%s|%s" % (pl, g), sc, A26_bu, pl, detail=False)
            sweep[pl][str(g)] = {"2027": r["reconciled"]["2027"], "2028": r["reconciled"]["2028"],
                                 "world_dc_fiber_growth_2027_p50": rh(g * dc_growth_ours, 2)}
        if g == 1.0:
            for pl in ("own", "queue"):
                assert sweep[pl][str(g)]["2027"] == cases["bottom_up|" + pl]["reconciled"]["2027"]

    def crossing(pl, y="2027"):
        gs = [float(g) for g in CAL["sweep_extra_growth_2027"]]
        vs = [raw["sweep|%s|%s" % (pl, g)][y] for g in CAL["sweep_extra_growth_2027"]]
        if vs[0] >= 0.5:
            return {"g": None, "note": "above one half at the lowest g (%s)" % gs[0]}
        for (g0, v0), (g1, v1) in zip(zip(gs, vs), zip(gs[1:], vs[1:])):
            if v0 < 0.5 <= v1:
                gx = g0 + (0.5 - v0) * (g1 - g0) / (v1 - v0)
                return {"g": rh(gx, 2), "world_dc_fiber_growth_2027_p50": rh(gx * dc_growth_ours, 2)}
        return {"g": None, "note": "below one half at the highest g (%s)" % gs[-1]}

    sweep["turns_2027_to_chips"] = {pl: crossing(pl) for pl in ("own", "queue")}
    sweep["turns_2028_to_chips"] = {pl: crossing(pl, "2028") for pl in ("own", "queue")}
    sweep["world_dc_fiber_growth_2027_p50"] = {"ours": rh(dc_growth_ours, 2), "trendforce": rh(dc_growth_tf, 2)}

    # ---- 4) named checks on fiber per GW ----
    fw = CAL["fairwater_wisconsin"]
    site = [r for r in SD["sites"] if r.get("name") == "Microsoft Fairwater Wisconsin"]
    assert len(site) == 1 and site[0]["e26"] == fw["site_mw_2026"], site
    km = fw["earth_circumference_km"] * fw["times_around_earth"]
    acc = fw["accelerators_2026_k"] * 1000.0
    gw = fw["site_mw_2026"] / 1000.0
    ours_acc = pct3(F["intra"]["2026"] / F["acc_m"]["2026"], 1)
    ours_gw = pct3(F["intra"]["2026"], 2)
    assert ours_acc == FC["by_year"]["2026"]["intra_dc_fkm_per_accelerator"], (ours_acc, FC["by_year"]["2026"]["intra_dc_fkm_per_accelerator"])
    fpc = fw["fibers_per_cable_if_cable_km"]
    fair = {"fiber_km_stated": rh(km, 0), "if_strand_km": {"fkm_per_accelerator": rh(km / acc, 2), "m_fkm_per_gw": rh(km / 1e6 / gw, 2)}}
    for f in fpc:
        fair["if_cable_km_%d_fibers" % f] = {"fkm_per_accelerator": rh(km * f / acc, 1), "m_fkm_per_gw": rh(km * f / 1e6 / gw, 2)}
    fair["ours_2026_fkm_per_accelerator"] = ours_acc
    fair["ours_2026_m_fkm_per_gw_inside_halls"] = ours_gw
    fair["read"] = ("Read as strand-km, Fairwater has about %s fkm per accelerator (%sM fkm per GW), below our P10 (%s); read as cable-km "
                    "of %s-%s fibers a cable, it has %s-%s, at or above our P90 (%s). The statement brackets our range on both sides and does "
                    "not narrow it [I]." % (fair["if_strand_km"]["fkm_per_accelerator"], fair["if_strand_km"]["m_fkm_per_gw"], ours_acc[0],
                                            fpc[0], fpc[-1], fair["if_cable_km_%d_fibers" % fpc[0]]["fkm_per_accelerator"],
                                            fair["if_cable_km_%d_fibers" % fpc[-1]]["fkm_per_accelerator"], ours_acc[2]))
    co = CAL["corning_per_gpu"]
    fpa = {y: [int(v) for v in pct3(F["fibers_per_acc"][y], 0)] for y in F["YRS"]}
    fps = {y: [int(v) for v in pct3(F["fibers_per_acc_spares"][y], 0)] for y in F["YRS"]}
    km_acc = {y: pct3(F["intra"][y] / F["acc_m"][y], 1) for y in F["YRS"]}
    per_acc = {y: F["intra"][y] / F["acc_m"][y] for y in F["YRS"]}
    g_ours_28 = rh(np.median(per_acc["2028"] / per_acc["2026"]), 2)
    g_ours_27 = rh(np.median(per_acc["2027"] / per_acc["2026"]), 2)
    g_tf_28 = rh(np.median(k_ours["2028"] * per_acc["2028"] / (k_ours["2026"] * per_acc["2026"])), 2)
    g_tf_27 = rh(np.median(k_ours["2027"] * per_acc["2027"] / (k_ours["2026"] * per_acc["2026"])), 2)
    g_f = rh(np.median(F["fibers_per_acc_spares"]["2028"] / F["fibers_per_acc_spares"]["2026"]), 2)
    corning = {"corning_scale_out_fibers_per_gpu": co["scale_out_fibers_per_gpu"], "corning_all_optical_fibers_per_gpu": co["all_optical_fibers_per_gpu"],
               "corning_content_growth_by_2028": co["content_growth_by_2028"],
               "ours_fibers_per_accelerator_without_spares": fpa, "ours_fibers_per_accelerator_with_spares": fps,
               "ours_fkm_per_accelerator_inside_halls": km_acc,
               "growth_fkm_per_accelerator_p50": {"ours_2026_2027": g_ours_27, "ours_2026_2028": g_ours_28,
                                                  "trendforce_case_2026_2027": g_tf_27, "trendforce_case_2026_2028": g_tf_28},
               "ours_growth_2026_2028_fibers_per_accelerator_p50": g_f}
    corning["read"] = ("Our links give about %d fibers per accelerator in 2026 before spare fibers (%d with spares), for scale-out, front-end and "
                       "storage together; Corning's 16 per GPU is scale-out alone, so the two agree [I]. Our fiber-km per accelerator rises "
                       "%sx from 2026 to 2028 (fibers %sx; the rest is longer links and optical scale-up), a little above Corning's %s-%sx "
                       "for optical content per GPU. TrendForce's shares imply %sx by 2027 and %sx by 2028, well above both: we read them "
                       "as holding fiber bought ahead and other data-center building, and weight that case at %s [I]." % (
                           fpa["2026"][1], fps["2026"][1], g_ours_28, g_f, co["content_growth_by_2028"][0], co["content_growth_by_2028"][1],
                           g_tf_27, g_tf_28, pc(CWT["intensity"]["trendforce_intensity"])))

    # ---- outputs ----
    lin = FC["call_link"]
    ob, oq = cases["bottom_up|own"], cases["bottom_up|queue"]
    tb, tq = cases["trendforce_intensity|own"], cases["trendforce_intensity|queue"]
    four = [ob, oq, tb, tq]
    r27 = [c["reconciled"]["2027"] for c in four]
    r28 = [c["reconciled"]["2028"] for c in four]
    word = "more" if ob["reconciled"]["2027"] > lin["bottom_up"]["reconciled_2027_linear_read"] else "less"
    dir28 = ("toward chips in every case" if min(r28) > rec0["2028"] else "both ways")
    wp = ob["wait_mean_by_chip_path"]
    pts = ob["points_by_chip_path"]["2027"]
    line_ours = rh(lin["points_per_gw_2027"] * lin["bottom_up"]["us_gw_cut_mean"], 1)
    verdict = (
        "Counting fiber moves 2027 toward chips %s than WP63's straight line said, and moves 2028 %s [E]. Inside the gap model's own "
        "draws, on our bottom-up fiber per GW, the 2027 reconciled chance that chips bind goes from %s to %s when the shortfall falls on the "
        "year's own installs (the line said %s), and to %s when buyers put this year's halls first and the shortfall falls on fiber bought "
        "ahead for 2028. At TrendForce's data-center shares it goes to %s and %s (the line said %s). The line read only our chip path, and "
        "there it was about right (%s points against %s). But fiber caps every chip path, and caps hardest the paths with the most chips: "
        "on the money x1.3 and at-capacity paths %s and %s GW of US chips wait on average in 2027 (%s GW on ours), and those two paths add "
        "%s points. In 2028 the chance goes to %s-%s (from %s): the chips that wait arrive, but 2028 owes the fiber they lack and has its "
        "own shortfall. Weighted (bottom-up %s, TrendForce %s; each placement half), fiber puts 2027 at %s and 2028 at %s, against %s and "
        "%s without fiber: about a coin toss in 2027 instead of a lean to power. The chips that wait cost about %s GW of energized US AI load "
        "by the end of 2028 on our path (mean, weighted); they arrive in 2029, which has no fiber test here." % (
            word, dir28, pc(rec0["2027"]), pc(ob["reconciled"]["2027"]), pc(lin["bottom_up"]["reconciled_2027_linear_read"]),
            pc(oq["reconciled"]["2027"]), pc(tb["reconciled"]["2027"]), pc(tq["reconciled"]["2027"]),
            pc(lin["trendforce_intensity"]["reconciled_2027_linear_read"]),
            rh(pts["ours"], 1), line_ours,
            rh(wp["money_x1_3"]["2027"], 1), rh(wp["at_capacity"]["2027"], 1), rh(wp["ours"]["2027"], 1),
            rh(pts["money_x1_3"] + pts["at_capacity"], 1),
            pc(min(r28)), pc(max(r28)), pc(rec0["2028"]),
            pc(CWT["intensity"]["bottom_up"]), pc(CWT["intensity"]["trendforce_intensity"]),
            pc(weighted["reconciled"]["2027"]), pc(weighted["reconciled"]["2028"]), pc(rec0["2027"]), pc(rec0["2028"]),
            rh(-weighted["energized_end_2028_change_mean_gw_ours_ours"], 1)))
    tq_ = sweep["turns_2027_to_chips"]["queue"]
    to_ = sweep["turns_2027_to_chips"]["own"]
    reading_rule = (
        "The 2026 anchor fixes the level of fiber per GW, so the test turns on how fast fiber per GW and the data-center build grow after "
        "2026 against fiber output. Watch the growth of data-center fiber demand in 2027 (TrendForce, CRU) and preform and draw starts. "
        "When the shortfall falls on the year's own installs, 2027 is past one half already on our path (%s). When buyers put this "
        "year's halls first, 2027 turns to chips if fiber per GW in 2027 runs about %s%% above our path, that is if world data-center "
        "fiber demand grows about %sx in 2027 (our path %sx; TrendForce's shares %sx). New preform lines that lift 2027-2028 output more than "
        "about 15%% a year, or a data-center share at or under our path, keep fiber a price story." % (
            pc(ob["reconciled"]["2027"]), int(rh(100 * (tq_["g"] - 1), 0)), tq_.get("world_dc_fiber_growth_2027_p50"),
            sweep["world_dc_fiber_growth_2027_p50"]["ours"], sweep["world_dc_fiber_growth_2027_p50"]["trendforce"]))
    caveats = [
        "Fiber per GW is known within about 2x either way; the named checks (Fairwater, Corning) bracket it and do not narrow it. The level matters less than its growth after 2026, because the 2026 anchor fixes the level.",
        "Where the shortfall falls drives the 2027 answer: on the year's own installs it moves 2027 by %s points (bottom-up) and %s (TrendForce); on fiber bought ahead first, by %s and %s." % (
            rh(100 * (raw["bottom_up|own"]["2027"] - rec0["2027"]), 1), rh(100 * (raw["trendforce_intensity|own"]["2027"] - rec0["2027"]), 1),
            rh(100 * (raw["bottom_up|queue"]["2027"] - rec0["2027"]), 1), rh(100 * (raw["trendforce_intensity|queue"]["2027"] - rec0["2027"]), 1)),
        "Not counted as valves: fewer spare fibers, more copper and higher lane rates, Chinese makers' plants outside China, and US cable makers buying bare fiber abroad. Each makes a cap less likely than shown.",
        "The 2026 anchor is set on our chip path and kept in every world. If each chip path keeps its own (its 2027 halls' fiber bought ahead in 2026 counts as served), 2027 is %s (bottom-up) and %s (TrendForce): the answer does not turn on this choice." % (
            pc(anchor_own["bottom_up"]["reconciled"]["2027"]), pc(anchor_own["trendforce_intensity"]["reconciled"]["2027"])),
        "Power does not depend on chips in the gap model, so chips that wait for fiber do not free power for other users; idle power waits for them.",
        "Fiber is booked on the chip side, with the rest of the chip supply chain (cabling is IT spend, about %s%% of the IT price per GW in 2027). A draw where fiber holds chips below power counts as chips binding: power is not the limit there, and the chips wait for cabling, not for wafers or money. Booked as hall fit-out on the power side, the same shortfall would lean the call toward power; the energized GW would not change." % (
            rh(100 * FC["cost"]["2027"]["share_of_it_price_per_gw"][1], 1)),
        "Chips that wait join the next year's installs (with the fiber they lack). If instead each year is tested on its own (WP63's reading), 2028 is %s (bottom-up) and %s (TrendForce); 2027 is the same." % (
            pc(nocarry["bottom_up"]["reconciled"]["2028"]), pc(nocarry["trendforce_intensity"]["reconciled"]["2028"])),
        "2029 gets the 2028 chips that waited, with no fiber test: if fiber is still short in 2029, 2029 leans less to power than shown.",
        "A check only: fiber is not a cap in the gap model, and the call's numbers do not include it. This run replaces WP63's straight-line read.",
    ]
    conviction = ("Medium that counting fiber leans 2027 and 2028 toward chips on the reconciled view (all four cases move both years that way). "
                  "Low on the size: 2027 runs from %s to %s across the four cases, and where the shortfall falls matters as much as fiber per GW." % (
                      pc(min(r27)), pc(max(r27))))
    res = {
        "_about": "WP64 (2026-12-19): the US fiber ceiling of WP63 inside the gap model's own draws, in the 20 reconciliation worlds, with chips that wait carried into the next year; and named checks on fiber per GW. A check; not a cap in the gap model.",
        "basis": {"draws": N, "fiber_seed": SEED, "gap_model": "model/gap_model_v4.py head (to the reconciliation grid); base asserted against model/results/gap_results_v4.json; all 100 stored cells (5 power x 4 chip paths x 5 years) asserted against recon/out/recon.json",
                  "reads": ["supply/optics/inputs/fiber_inputs.json", "supply/optics/out/optics_balance.json", "chain/out/chain.json (step6_gw: the check against fiber_check)",
                            "supply/optics/out/fiber_check.json (check and the straight-line read)", "recon/out/recon.json (cells and weights)",
                            "supply/money/out/money_ladder.json (base reconciled)", "sites/out/site_detail.json (Fairwater Wisconsin)"],
                  "weights": RW,
                  "anchor_and_scale": "The 2026 anchor (US share of non-Chinese output) and TrendForce's scale are set per draw on our chip path and kept in every world.",
                  "placement": {"own": "the shortfall falls on the year's own installs (WP63's reading)", "queue": "the shortfall falls first on fiber bought ahead for next year's halls"},
                  "carry": "chips that wait leave the year and join the next; the fiber they lack is owed next year; 2029 gets the 2028 chips that waited, with no fiber test"},
        "check_against_fiber_check": valid,
        "base_reconciled": {y: rh(v, 4) for y, v in rec0.items()},
        "base_ours_ours": {str(y): base_cells[str(y)]["ours"]["ours"] for y in YEARS},
        "straight_line_read_2027_wp63": {"bottom_up": lin["bottom_up"]["reconciled_2027_linear_read"], "trendforce_intensity": lin["trendforce_intensity"]["reconciled_2027_linear_read"]},
        "cases": cases, "no_carry": nocarry, "anchor_per_world": anchor_own, "weighted": weighted, "sweep": sweep,
        "named_checks": {"fairwater_wisconsin": fair, "corning": corning},
        "verdict": verdict, "reading_rule": reading_rule, "caveats": caveats, "conviction": conviction,
    }
    os.makedirs(out_dir, exist_ok=True)
    with open(os.path.join(out_dir, "fiber_gap_run.json"), "w") as f:
        json.dump(res, f, indent=1, ensure_ascii=False)
        f.write("\n")

    # ---- markdown ----
    L = ["# Fiber inside the gap model: the 20 reconciliation worlds, 2027-2029 (WP64)", "",
         "A check, not a cap in the gap model. Generated by supply/optics/fiber_gap_run.py (%s draws; fiber seed %s). The base and all 100 stored world cells are asserted; fed the chip chain's draws, the fiber test gives fiber_check.py's results exactly." % (format(N, ","), SEED), "",
         "## Verdict", "", verdict, "",
         "## Reconciled chance that chips bind", "",
         "| Case | 2027 | 2028 | 2029 |", "|---|---|---|---|",
         "| Base (no fiber test) | %s | %s | %s |" % tuple(pc(rec0[y]) for y in ("2027", "2028", "2029")),
         "| WP63 straight-line read, bottom-up / TrendForce | %s / %s | no read | no read |" % (pc(lin["bottom_up"]["reconciled_2027_linear_read"]), pc(lin["trendforce_intensity"]["reconciled_2027_linear_read"]))]
    names = {"bottom_up|own": "Bottom-up fiber per GW, shortfall on own installs", "bottom_up|queue": "Bottom-up, shortfall on fiber bought ahead first",
             "trendforce_intensity|own": "TrendForce's shares, shortfall on own installs", "trendforce_intensity|queue": "TrendForce's shares, shortfall on fiber bought ahead first"}
    for key, nm in names.items():
        L.append("| %s | %s | %s | %s |" % (nm, *(pc(cases[key]["reconciled"][y]) for y in ("2027", "2028", "2029"))))
    L.append("| Weighted (bottom-up %s, TrendForce %s; placements half each) | %s | %s | %s |" % (
        pc(CWT["intensity"]["bottom_up"]), pc(CWT["intensity"]["trendforce_intensity"]), *(pc(weighted["reconciled"][y]) for y in ("2027", "2028", "2029"))))
    L += ["", "## Our own world (our power, our chips)", "",
          "| Case | P(chips bind) 2027 / 2028 / 2029 | US GW that wait, mean 2027 (P90) | 2028 (P90) | Draws that flip to chips, 2027 | Energized US AI GW by end-2028, change (mean) |", "|---|---|---|---|---|---|",
          "| Base | %s / %s / %s | - | - | - | - |" % tuple(pc(base_cells[y]["ours"]["ours"]) for y in ("2027", "2028", "2029"))]
    for key, nm in names.items():
        cs = cases[key]
        L.append("| %s | %s / %s / %s | %s (%s) | %s (%s) | %s | %s |" % (
            nm, *(pc(cs["ours_ours"][y]) for y in ("2027", "2028", "2029")),
            cs["ours_world_fiber"]["2027"]["us_gw_wait_mean"], cs["ours_world_fiber"]["2027"]["us_gw_wait_p90"],
            cs["ours_world_fiber"]["2028"]["us_gw_wait_mean"], cs["ours_world_fiber"]["2028"]["us_gw_wait_p90"],
            pc(cs["flips_ours_ours"]["2027"]["power_to_chips"]), cs["energized_end_2028_change_mean_gw_ours_ours"]))
    L += ["", "## US chips that wait for fiber, mean GW by chip path (shortfall on own installs)", "",
          "| Chip path | Bottom-up 2027 | Bottom-up 2028 | TrendForce 2027 | TrendForce 2028 |", "|---|---|---|---|---|"]
    for c in CW:
        L.append("| %s | %s | %s | %s | %s |" % (c, ob["wait_mean_by_chip_path"][c]["2027"], ob["wait_mean_by_chip_path"][c]["2028"],
                                                 tb["wait_mean_by_chip_path"][c]["2027"], tb["wait_mean_by_chip_path"][c]["2028"]))
    L += ["", "## Sweep: fiber per GW in 2027-2028 times g (bottom-up anchor)", "", sweep["basis"], "",
          "| g | World data-center fiber growth 2027 (P50) | 2027, own installs | 2027, bought ahead first | 2028, own installs | 2028, bought ahead first |", "|---|---|---|---|---|---|"]
    for g in CAL["sweep_extra_growth_2027"]:
        a, b = sweep["own"][str(g)], sweep["queue"][str(g)]
        L.append("| %s | %sx | %s | %s | %s | %s |" % (g, a["world_dc_fiber_growth_2027_p50"], pc(a["2027"]), pc(b["2027"]), pc(a["2028"]), pc(b["2028"])))
    L += ["", "2027 turns to chips: own installs %s; bought ahead first %s. TrendForce's shares imply world data-center fiber growth of %sx in 2027 (our path %sx)." % (
        json.dumps(to_), json.dumps(tq_), sweep["world_dc_fiber_growth_2027_p50"]["trendforce"], sweep["world_dc_fiber_growth_2027_p50"]["ours"]),
          "", "## Named checks on fiber per GW", "", "- Fairwater Wisconsin: " + fair["read"], "- Corning: " + corning["read"], "",
          "## Reading rule", "", reading_rule, "", "## Caveats", ""] + ["- " + c for c in caveats] + ["", "## Conviction", "", conviction, ""]
    with open(os.path.join(out_dir, "fiber_gap_run.md"), "w") as f:
        f.write("\n".join(L))
    print(json.dumps({"base": res["base_reconciled"], "weighted": weighted, "nocarry": nocarry, "anchor_own": anchor_own,
                      "points": {k_: v["points_by_chip_path"] for k_, v in cases.items()}}, indent=0))
    print(verdict)
    print(reading_rule)


if __name__ == "__main__":
    main()
