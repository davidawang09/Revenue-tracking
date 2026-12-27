#!/usr/bin/env python3
"""WP126: the 2028 DRAM price response to the chip-tool slip: Micron's FY2028-FY2030 EPS and return.

WP125 (supply/dram/tool_slip_check.py) took every maker's 2028 DRAM wafer adds out of the memory balance and ran the
memory check, but it held the 2027-2028 prices at their TrendForce-guide paths (inputs). So the slip showed in 2028
only as a balance, and Micron's FY2028 EPS did not move: a low side. This check lets the base 2028 price respond to
the smaller 2028 surplus, by the rule of the signals check (WP48, supply/dram/signals_check.py): the price fall that
clears a surplus s is s / e at the exit (4Q28 on the 2027 average), with e the price elasticity of demand.

Method (model output, E):
1) Surplus: 2028 standard DRAM supply over the bits wanted, at the P50 (raw), for the stored run and for the two
   ways the makers share the slip (WP125): HBM held (no new HBM wafers in 2028) and HBM first (HBM wafers grow as
   planned, out of standard DRAM). The 2028 balance does not depend on the prices or on whether the adds come a
   year late, so one run of each sharing mode gives it; it must equal WP125's stored balance.
2) Response: in the base price path, each 2028 quarter's fall from the path's own 2027 average is scaled by
       F = 1 - (s_stored - s_case) / (e * X),
   with X the base path's exit fall at the P50 (1 - 4Q28 P50 / 2027-average P50). At the base path's own elasticity
   e0 = s_stored / X (the signals check reads 0.382 from the stored values), F = s_case / s_stored; the WS24 rule's
   band, e = 0.3 to 0.5, gives the range. A quarter at or above the 2027 average does not change; F = 1 gives the
   stored path. The quarters keep their shape, so the 2028 average fall scales by F too. Only the base path
   responds: the bear and makers' paths stay as stored (WS25's bear and makers' cases start from them), so the
   four-world result is a low side. HBM prices are yearly contracts (inputs) and do not respond.
3) Run: build_dram.py with WP125's slip patches and the price response (in memory only; no new draws, so every
   draw is the stored run's), then street_check.py on the case's whole balance (prices, 2027-2028 volumes and rent
   per bit, 2029-2030 blocks) with the stored cost per bit. A price-only view keeps the 2027-2028 volumes as stored.
   The memory-tax factor on the money ceiling (the money model's memory_tax case, a case only) is read from the run.

A check: it changes no stored output, and the call numbers do not move.

Usage: python3 -I supply/dram/tool_price_check.py supply/dram/out
(run from ai-power-vs-chips/, after supply/dram/tool_slip_check.py; about four minutes).
Writes tool_price_check.json and tool_price_check.md.
"""
import contextlib
import copy
import io
import json
import os
import sys
from decimal import Decimal

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "lib"))
from hround import hq, hround, hset  # noqa: E402  (lib/hround.py: round half-up on a tie, as the doc does)

CASES = ("hbm_held_lost", "hbm_held_delayed", "hbm_first_lost", "hbm_first_delayed")
SETUP = {"hbm_held_lost": (0.0, False, True), "hbm_held_delayed": (0.0, True, True),
         "hbm_first_lost": (0.0, False, False), "hbm_first_delayed": (0.0, True, False)}   # keep_2028, delay, HBM held
SHARE = {"hbm_held_lost": "held", "hbm_held_delayed": "held", "hbm_first_lost": "first", "hbm_first_delayed": "first"}
LABEL = {"stored": "Model as stored", "hbm_held_lost": "HBM held, adds lost", "hbm_held_delayed": "HBM held, adds a year late",
         "hbm_first_lost": "HBM first, adds lost", "hbm_first_delayed": "HBM first, adds a year late"}
E_BAND = (0.3, 0.5)                              # the WS24 rule's price elasticity of demand (signals check)
MU = ("base", "bear", "makers", "half")          # the memory check's cases
Y25 = (2029, 2030)
FYS = ("FY2028", "FY2029", "FY2030")
Q28 = ("1Q28", "2Q28", "3Q28", "4Q28")
HURDLE = 0.10
SINK = "tool_price_sink.json"                    # build_dram.py's output goes to memory under this name
BLENDS = ("inside_view", "reconciled", "outside_view", "equal_weights")
YG = ("2028", "2029", "2030")

DRAM_PATCHES = (                                  # WP125's slip patches, and the WP126 price response
    ('        e[y] = e[y - 1] + np.maximum(d(s["add_%d" % y]), 0.0)\n',
     '        e[y] = e[y - 1] + np.maximum(d(s["add_%d" % y]), 0.0) * (__KEEP28__ if y == 2028 else 1.0)\n'),
    ('g_hw28 = d(H["wafer_growth_2028"])\n',
     'g_hw28 = d(H["wafer_growth_2028"])\n'
     'if __HBM_HELD__ and __KEEP28__ < 1.0:\n'
     '    g_hw28 = np.where(g_hw28 > 1.0, 1.0 + __KEEP28__ * (g_hw28 - 1.0), g_hw28)\n'),
    ('            a = add25[m][y] * (1.0 - XW["deferral_weight"][m] * D_["defer"] * inten[y])\n',
     '            a = add25[m][y] * (1.0 - XW["deferral_weight"][m] * D_["defer"] * inten[y])\n'
     '            if __DELAY__ and y == 2029:                           # WP125: the slipped adds arrive in full\n'
     '                a = a + __SLIPPED__[m]\n'),
    ('        plan[y] = plan[y - 1] * D_["plan_g"]\n',
     '        plan[y] = (__PLAN28__ if (__DELAY__ and y == 2029) else plan[y - 1]) * D_["plan_g"]\n'),
    ('            W[y] = (sup[2028] if y == 2029 else sold[2029]) * D_["mk_g"]\n',
     '            if __MK_ANCHOR__ is None or fix:\n'
     '                W[y] = (sup[2028] if y == 2029 else sold[2029]) * D_["mk_g"]\n'
     '            else:                                                 # WP125: demand as stored (a supply slip is not less demand)\n'
     '                W[y] = __MK_ANCHOR__[y - 1] * D_["mk_g"]\n'),
    ('        idx = path(qoq)\n',
     '        idx = path(qoq)\n'
     '        if __PRICE_F__ is not None and prod == "standard_dram" and name == "base":   # WP126: the 2028 fall scaled by F\n'
     '            a27_ = yr_avg(idx, 2027)\n'
     '            for k_ in ("1Q28", "2Q28", "3Q28", "4Q28"):\n'
     '                idx[k_] = np.where(idx[k_] < a27_, idx[k_] + (1.0 - __PRICE_F__) * (a27_ - idx[k_]), idx[k_])\n'),
)
STREET_PATCHES = (
    ('D = J("supply/dram/out/dram_balance.json")\n', 'D = __D__\n'),
    ('\n\n\ndef price_from_rent(',
     '\nif __K__ is not None:                         # WP125: the stored cost per bit\n'
     '    K = {p_: dict(v_) for p_, v_ in __K__.items()}\n\n\ndef price_from_rent('),
)


class Stored(float):
    """A store that keeps the raw value it came from (WP108): json writes the stored value; the markdown rounds once
    from .raw."""
    __slots__ = ("raw",)


def rh(x, nd=3):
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


def gx(x, nd):
    """A number with nd decimals, rounded half up once from the raw value; a store on a rounding edge (its last kept
    digit a 5 at nd + 1 decimals, e.g. an EPS of 169.15 shown at one decimal) shows one more decimal (WP106, WP108)."""
    st = Decimal(repr(float(x)))
    if (st * Decimal(10) ** nd) % 1 == Decimal("0.5"):
        nd += 1
    return str(hq(Decimal(repr(float(getattr(x, "raw", x)))), Decimal(1).scaleb(-nd)))


def med(a):
    return float(np.percentile(a, 50))              # as the memory model's triples (q) take the P50


def pmed(a):
    return float(np.median(a))                      # as the memory model's med() (quarterly P50s, margins)


def J(rel):
    with open(os.path.join(ROOT, rel), encoding="utf-8") as f:
        return json.load(f)


class _Keep(io.StringIO):
    """A text sink that keeps its text after close (the scripts write their outputs through open())."""

    def close(self):
        pass


def _opener(sinks):
    def _open(path, mode="r", *a, **k):
        if "w" in mode or "a" in mode:
            s = _Keep()
            sinks[os.path.basename(str(path))] = s
            return s
        return open(path, mode, *a, **k)
    return _open


def patched(path, patches):
    src = open(path, encoding="utf-8").read()
    for old, new in patches:
        assert src.count(old) == 1, (path, old[:60])
        src = src.replace(old, new)
    return src


def exec_head(path, mark, ns):
    """Run a script's source up to (not including) the line mark, in ns (as supply/hbm/hbm_gap_run.py does)."""
    src = open(path, encoding="utf-8").read()
    assert src.count(mark) == 1, (path, mark)
    exec(compile(src[:src.index(mark)], path, "exec"), ns)
    return ns


def memory_tax_raw(ns):
    """build_dram.py's first-order memory-tax factor on the 2028 money GW, before its rounding (for_money_case)."""
    h = ns["hyp_spend_share"][2028]
    c = ns["case_raw"]["2028"]
    return h * c["hyperscalers"] + (1 - h) * c["others"]


def gap_step(scales):
    """The memory-tax channel in the gap model (as supply/hbm/hbm_gap_run.py runs it): the low chip world of the
    reconciliation and the gap model's memory_tax case, with the 2028 money ceiling x the chip inputs' stored 2028
    memory-tax factor x scale (scale = the case's first-order factor / the stored one). Returns, per label: the 2028
    chip triple, the low world's cells (six decimals, as the reconciliation weights them), the four blends and the
    memory_tax case's share of runs in which chips are the limit (raw), 2028-2030."""
    CIR = J("model/results/chip_inputs_v4.json")
    RC = J("recon/out/recon.json")
    GR = J("model/results/gap_results_v4.json")
    plan_path = os.path.join(ROOT, "supply/accelerators/out/plan_2027.json")
    old_argv = sys.argv
    sys.argv = ["chip_inputs_v4.py", plan_path, os.path.join(ROOT, "supply/hbm/out/hbm_balance.json"),
                os.path.join(ROOT, "model/inputs/chip_inputs_v4.json"), os.path.join(ROOT, "model/results/_never_written.json")]
    try:
        with contextlib.redirect_stdout(io.StringIO()):
            C = exec_head(os.path.join(ROOT, "model/chip_inputs_v4.py"), 'with open(out_path, "w") as f:',
                          {"__file__": os.path.join(ROOT, "model/chip_inputs_v4.py"), "__name__": "chip_inputs_head"})
    finally:
        sys.argv = old_argv
    tri = C["triple"]
    mt28 = float(C["mt"]["2028"])
    assert tri(C["chip28"]) == CIR["chip28"]
    tri28 = {k: tri(np.minimum(C["cap28"], C["money28"] * mt28 * sc)) for k, sc in scales.items()}
    assert tri28["stored"] == CIR["low_2027"]["chip28"] == CIR["memory_tax"]["chip28"]
    with contextlib.redirect_stdout(io.StringIO()):
        G = exec_head(os.path.join(ROOT, "model/gap_model_v4.py"), "RECON_GRID = None",
                      {"__file__": os.path.join(ROOT, "model/gap_model_v4.py"), "__name__": "gap_model_head"})
    for a, b in zip(G["out"]["base"], GR["base"]):
        for key in ("chip_us", "power_ai", "gap", "p_chips_bind"):
            assert a[key] == b[key], (a["year"], key)
    t_of = {str(y): t for t, y in enumerate(G["YEARS"])}
    CI = G["CI"]
    sap = G["scen"]["sa_like_power"]
    PW = {"sa_like": dict(grid=sap["grid"], btm_np=sap["btm_np"]), "ours": {}, "gov_pace": dict(grid=G["GOV_GRID"]),
          "pace_25gw": dict(power_mult=G["RECON_PM"]["recon_power_25gw_pace"]),
          "pace_17gw": dict(power_mult=G["RECON_PM"]["recon_power_17gw_pace"])}
    GC = GR["recon_grid"]["cells"]
    pai = {}
    for p in PW:
        r = G["simulate"](G["variant"](**PW[p]))
        pai[p] = r["power_ai"]
        del r
    rho = CI["rho_chip27_chip28"]
    out = {}
    for k in scales:
        r = G["simulate"](G["variant"](**PW["ours"], chip27=tuple(CI["low_2027"]["chip27"]), chip28=tuple(tri28[k]), rho28=rho))
        assert np.array_equal(r["power_ai"], pai["ours"])               # power does not depend on chips
        cu = r["chip_us"]
        del r
        c6 = {y: {p: hset(float((cu[:, t_of[y]] - pai[p][:, t_of[y]] < 0).mean()), 6) for p in PW} for y in YG}
        if k == "stored":                                                  # every stored low-world cell comes back
            for y in YG:
                for p in PW:
                    assert c6[y][p] == GC[p]["low"][t_of[y]]["raw6"]["p_chips_bind"], (y, p)
        bl = {}
        for b in BLENDS:
            w = RC["blends"][b]["weights"]
            bl[b] = {y: sum(wp * sum(w["chips"][c] * (c6[y][p] if c == "low" else GC[p][c][t_of[y]]["raw6"]["p_chips_bind"])
                                     for c in w["chips"]) for p, wp in w["power"].items()) for y in YG}
        if k == "stored":
            for b in BLENDS:
                for y in YG:
                    assert hround(bl[b][y], 3) == RC["blends"][b]["p_chips_bind"][y], (b, y)
        r = G["simulate"](G["variant"](chip27=tuple(CI["memory_tax"]["chip27"]), chip28=tuple(tri28[k])))
        pm = {y: float((r["gap"][:, t_of[y]] < 0).mean()) for y in YG}
        cm = {y: float(np.median(r["chip_us"][:, t_of[y]])) for y in YG}
        del r
        if k == "stored":
            st = {str(row["year"]): row for row in GR["scenarios"]["memory_tax"]}
            for y in YG:
                assert hround(pm[y], 3) == st[y]["p_chips_bind"], (y, pm[y])
        out[k] = {"chip28_low": tri28[k], "cells_low": c6, "blends": bl, "memory_tax_case_p": pm, "memory_tax_case_chip_us_p50": cm}
    base_p = {str(row["year"]): row["p_chips_bind"] for row in GR["base"]}
    return out, mt28, base_p


def run_dram(keep, delay, held, slipped, plan28, mk_anchor=None, price_f=None):
    """build_dram.py with the slip patches and the price response; returns (namespace, output dict)."""
    path = os.path.join(HERE, "build_dram.py")
    src = patched(path, DRAM_PATCHES)
    sinks = {}
    ns = {"__name__": "build_dram_wp126", "__file__": path, "open": _opener(sinks),
          "__KEEP28__": float(keep), "__DELAY__": bool(delay), "__HBM_HELD__": bool(held), "__SLIPPED__": slipped,
          "__PLAN28__": plan28, "__MK_ANCHOR__": mk_anchor, "__PRICE_F__": price_f}
    sink_path = os.path.join(HERE, "out", SINK)
    argv = sys.argv
    sys.argv = [path, os.path.join(HERE, "inputs", "dram_inputs.json"), sink_path]
    try:
        with contextlib.redirect_stdout(io.StringIO()):
            exec(compile(src, path, "exec"), ns)
    finally:
        sys.argv = argv
    assert not os.path.exists(sink_path)
    return ns, json.loads(sinks[SINK].getvalue())


def run_street(D, K):
    """street_check.py on the balance D (and, when K is given, that cost per bit); returns (namespace, json, md)."""
    path = os.path.join(HERE, "street_check.py")
    src = patched(path, STREET_PATCHES)
    sinks = {}
    ns = {"__name__": "street_check_wp126", "__file__": path, "open": _opener(sinks), "__D__": D, "__K__": K}
    with contextlib.redirect_stdout(io.StringIO()):
        exec(compile(src, path, "exec"), ns)
    return ns, json.loads(sinks["street_check.json"].getvalue()), sinks["street_check.md"].getvalue()


def group_at(k0, kept, h=HURDLE):
    return "clears" if k0 >= h else ("only_if_rent_lasts" if kept >= h else "does_not_clear")


def same_stored(a, b, path=""):
    """Every number of b equals a's (a: the stored file); returns the first difference or None."""
    if isinstance(a, dict):
        if not isinstance(b, dict) or set(a) != set(b):
            return path or "/"
        for k in a:
            d = same_stored(a[k], b[k], path + "/" + str(k))
            if d:
                return d
        return None
    if isinstance(a, list):
        if not isinstance(b, list) or len(a) != len(b):
            return path
        for i, (x, y) in enumerate(zip(a, b)):
            d = same_stored(x, y, "%s[%d]" % (path, i))
            if d:
                return d
        return None
    return None if a == b else path


def surplus28(ns):
    """2028 standard DRAM supply over the bits wanted (per draw)."""
    return ns["ratio"][2028] - 1.0


def price_rows(ns):
    """The base price path in 2028 and standard DRAM rent in 2028 from one run (raw values, stored once)."""
    a27, a28, idx = ns["rent_mult"]["standard_dram_base"]
    c0, n0 = ns["cn"]["standard_dram"]
    cd = ns["cd"]
    r28 = (a28 * (1 - n0) - c0 * (1 - cd) ** 2.0) / ((1 - n0) - c0)
    rr = ns["SR"]["q3_2026_run_rate_vs_2026_average"]["standard_dram"]
    ship = ns["std_ship"][2028]
    return {
        "index_by_quarter_p50": {k: rh(pmed(idx[k]), 3) for k in Q28},
        "avg_2027_vs_3q26_p50": rh(med(a27), 3),
        "avg_2028_vs_3q26_p50": rh(med(a28), 3),
        "avg_2028_vs_avg_2027_p50": rh(med(a28 / a27), 3),
        "exit_2028_vs_3q26_p50": rh(med(idx["4Q28"]), 3),
        "rent_per_bit_2028_vs_now_p50": rh(med(r28), 2),
        "operating_margin_2028_p50": rh(pmed(1 - c0 * (1 - cd) ** 2.0 / a28), 3),
        "bits_sold_index_2028_p50": rh(med(ship), 3),
        "dram_rent_2028_vs_now_joint_p50": rh(med(ship / rr * r28), 2),
    }


def ws25_rows(ns):
    """The WS25 base case for 2029-2030 from one run (raw values, stored once)."""
    o = ns["R25"]["base"]
    rr = ns["SR"]["q3_2026_run_rate_vs_2026_average"]
    return {
        "dram_price_with_lta_floor_p50": {str(y): rh(med(o["pav"][y]), 3) for y in Y25},
        "dram_price_change_vs_year_before_p50": {str(y): rh(med(o["p"][y] / o["p"][y - 1] - 1), 3) for y in Y25},
        "dram_rent_per_bit_vs_now_p50": {str(y): rh(med(o["rpb"][y]), 2) for y in Y25},
        "dram_rent_vs_now_joint_p50": {str(y): rh(med(o["sold"][y] / rr["standard_dram"] * o["rpb"][y]), 2) for y in Y25},
        "dram_bits_sold_index_p50": {str(y): rh(med(o["sold"][y]), 3) for y in Y25},
        "hbm_price_vs_2026_p50": {str(y): rh(med(o["asp_h"][y]), 2) for y in Y25},
        "year_end_wafers_k_wpm_p50": {str(y): rh(med(o["endy"][y]), 0) for y in Y25},
        "deferral_intensity_p50": {str(y): rh(med(o["inten"][y]), 3) for y in Y25},
    }


def micron_rows(ns):
    """Micron's EPS, buyer's returns and values at 10% from one street_check run (raw, stored once)."""
    RAW, NORMAL, TERM, IRR, IRR_W = ns["RAW"], ns["NORMAL"], ns["TERM"], ns["IRR"], ns["IRR_W"]
    LEVELS, LEVEL_W, WC = ns["LEVELS"], ns["LEVEL_W"], ns["WORLD_CASE"]
    out = {
        "eps": {c: {k: rh(RAW[c][k], 2) for k in FYS} for c in MU},
        "eps_at_normal_margins": {c: {k: rh(NORMAL[c][k], 2) for k in ("FY2029", "FY2030")} for c in MU},
        "buyer_return": {c: {a: rh(IRR[c][a], 4) for a in ("normal", "hold")} for c in MU},
        "buyer_return_worlds": {a: {k: rh(v, 4) for k, v in d.items()} for a, d in IRR_W.items()},
        "world_case": dict(WC),
        "share_of_fy2030_rent_kept_for_10pct": {c: rh((TERM[c] - NORMAL[c]["FY2030"]) / (RAW[c]["FY2030"] - NORMAL[c]["FY2030"]), 4)
                                                for c in MU},
        "value_per_share_at_10pct": {**{c: {a: rh(LEVELS[c][a], 2) for a in ("normal", "hold")} for c in MU},
                                     "worlds_weighted": {a: rh(v, 2) for a, v in LEVEL_W.items()}},
        "price": rh(ns["p_after"], 2),
    }
    out["group_at_10pct"] = {"base": group_at(IRR["base"]["normal"], IRR["base"]["hold"]),
                             "worlds_weighted": group_at(IRR_W["normal"]["weighted_mean"], IRR_W["hold"]["weighted_mean"])}
    return out


def main(out_dir):
    assert os.path.abspath(os.getcwd()) == ROOT, "run from ai-power-vs-chips/"
    D0 = J("supply/dram/out/dram_balance.json")
    S0 = J("supply/dram/out/street_check.json")
    T0 = J("supply/dram/out/tool_slip_check.json")
    G0 = J("supply/dram/out/signals_check.json")
    with open(os.path.join(ROOT, "supply/dram/out/street_check.md"), encoding="utf-8") as f:
        M0 = f.read()

    # ---- the stored balance and the stored memory check, through the patches ----
    ns0, d0 = run_dram(1.0, False, False, {}, None)
    diff = same_stored(D0, d0)
    assert diff is None, "stored balance differs at %s" % diff
    nss, s0, m0 = run_street(copy.deepcopy(D0), None)
    diff = same_stored(S0, s0)
    assert diff is None, "stored memory check differs at %s" % diff
    assert m0 == M0, "stored memory check md differs"
    K0 = {p: dict(v) for p, v in nss["K"].items()}
    planned28 = {m: ns0["ebm"][m][2028] - ns0["ebm"][m][2027] for m in ns0["ebm"]}
    plan28 = ns0["plan_i"][2028]
    mk_anchor = {2028: ns0["sup"][2028], 2029: ns0["R25"]["makers"]["sold"][2029]}
    slipped = {m: v for m, v in planned28.items()}            # keep_2028 = 0: all of the planned adds slip

    # ---- the rule: surplus by sharing mode, the base path's exit fall and elasticity ----
    s_st = med(surplus28(ns0))
    a27_0, a28_0, idx0 = ns0["rent_mult"]["standard_dram_base"]
    X = 1.0 - med(idx0["4Q28"]) / med(a27_0)
    e0 = s_st / X
    s_case, probe = {}, {}
    for share, case in (("held", "hbm_held_lost"), ("first", "hbm_first_lost")):
        keep, delay, held = SETUP[case]
        nsp, _ = run_dram(keep, delay, held, slipped, plan28, mk_anchor)
        s_case[share] = med(surplus28(nsp))
        probe[share] = nsp
        # the 2028 balance equals WP125's stored balance for this sharing mode
        assert rh(s_case[share], 3) == T0["cases"][case]["dram_2028"]["supply_over_wanted_p10_p50_p90"][1], (share, s_case[share])
        assert rh(float((nsp["ratio"][2028] < 1).mean()), 3) == T0["cases"][case]["dram_2028"]["p_short"]
    elas = {"e_low": E_BAND[0], "e0": e0, "e_high": E_BAND[1]}
    F = {share: {k: 1.0 - (s_st - s_case[share]) / (e * X) for k, e in elas.items()} for share in s_case}
    for share in F:
        for k, f in F[share].items():
            assert 0.0 < f < 1.0, (share, k, f)
        assert abs(F[share]["e0"] - s_case[share] / s_st) < 1e-12
    # the signals check reads e0 from the stored values (supply over wanted 0.119, 4Q28 0.83, 2027 average 1.205)
    e0_stored = G0["price_2028"]["base_implied_elasticity"]
    assert abs(e0 - e0_stored) < 0.005, (e0, e0_stored)

    # ---- stored rows (the same functions on the stored run) ----
    res = {"stored": {"price_2028": price_rows(ns0), "ws25_base": ws25_rows(ns0), "micron": micron_rows(nss),
                      "memory_tax_first_order_2028": D0["for_money_case"]["first_order_factor_on_money_gw"]["2028"]}}
    st_p = res["stored"]["price_2028"]
    sp_ = D0["prices"]["standard_dram_base"]
    for k in Q28:
        assert st_p["index_by_quarter_p50"][k] == sp_["index_by_quarter_p50"][k], k
    assert st_p["avg_2028_vs_3q26_p50"] == sp_["avg_2028_vs_3q26"][1] and st_p["avg_2028_vs_avg_2027_p50"] == sp_["avg_2028_vs_avg_2027"][1]
    assert st_p["rent_per_bit_2028_vs_now_p50"] == sp_["rent_per_bit_2028_vs_now"][1]
    assert st_p["operating_margin_2028_p50"] == sp_["operating_margin_2028_p50"]
    assert res["stored"]["micron"]["eps"]["base"]["FY2028"] == S0["micron"]["cases"]["base"]["fiscal_years"]["FY2028"]["eps"]

    # ---- the cases ----
    street_failed, price_only = {}, {}
    fo0 = memory_tax_raw(ns0)
    assert rh(fo0, 3) == D0["for_money_case"]["first_order_factor_on_money_gw"]["2028"]
    fo = {}
    for case in CASES:
        keep, delay, held = SETUP[case]
        share = SHARE[case]
        res[case] = {"sharing": share, "keep_2028": keep, "delay_to_2029": delay, "hbm_wafers_held_2028": held, "by_elasticity": {}}
        for ek in ("e_low", "e0", "e_high"):
            f = F[share][ek]
            ns, dd = run_dram(keep, delay, held, slipped, plan28, mk_anchor, price_f=f)
            # the price response moves prices only: the 2028 balance is the probe's
            assert med(surplus28(ns)) == s_case[share]
            fo[(case, ek)] = memory_tax_raw(ns)
            assert rh(fo[(case, ek)], 3) == dd["for_money_case"]["first_order_factor_on_money_gw"]["2028"]
            nsm, sm, mm = run_street(dd, K0)
            street_failed["%s/%s" % (case, ek)] = list(sm["checks_failed"])
            row = {"elasticity": rh(elas[ek], 3), "F": rh(f, 3), "price_2028": price_rows(ns), "ws25_base": ws25_rows(ns),
                   "micron": micron_rows(nsm),
                   "memory_tax_first_order_2028": dd["for_money_case"]["first_order_factor_on_money_gw"]["2028"],
                   "hbm_bits_sold_index_2028_p50": rh(med(ns["hbm_ship"][2028]), 2)}
            res[case]["by_elasticity"][ek] = row
            if ek == "e0":
                # price only: the 2027-2028 volumes as stored (bits sold and volume against the run rate)
                Dp = copy.deepcopy(dd)
                for key in ("volume_vs_3q26_run_rate", "bits_sold_index_2026_average_1"):
                    Dp["for_rent_model"][key] = copy.deepcopy(D0["for_rent_model"][key])
                nsq, sq, _ = run_street(Dp, K0)
                street_failed["%s/e0_price_only" % case] = list(sq["checks_failed"])
                price_only[case] = micron_rows(nsq)

    # ---- checks ----
    checks = {"stored_balance_reproduced": True, "stored_memory_check_reproduced": True,
              "slip_balance_equals_wp125": True, "e0_matches_the_signals_check": True}
    # the street check's own checks: only the two that tie the cost path to the case may fail (the cost per bit is
    # held at the stored base, so the case's rent per bit is not the base's)
    allowed = {"base_case_reproduces_rent_per_bit", "case_rent_per_bit_within_10pct_of_ws25"}
    checks["memory_check_failures_by_case"] = street_failed
    checks["memory_check_failures_only_the_cost_path"] = all(set(v) <= allowed for v in street_failed.values())
    assert checks["memory_check_failures_only_the_cost_path"], street_failed
    # a smaller surplus gives a smaller 2028 fall: the 2028 average rises against the stored, more at a lower
    # elasticity, and more with HBM first (the smaller surplus)
    def avg28(c, ek):
        return res[c]["by_elasticity"][ek]["price_2028"]["avg_2028_vs_avg_2027_p50"].raw
    checks["price_2028_rises_with_the_slip"] = all(avg28(c, ek) > st_p["avg_2028_vs_avg_2027_p50"].raw for c in CASES for ek in elas)
    checks["price_2028_order_e_low_above_e0_above_e_high"] = all(avg28(c, "e_low") > avg28(c, "e0") > avg28(c, "e_high") for c in CASES)
    checks["price_2028_hbm_first_above_hbm_held"] = all(avg28("hbm_first_lost", ek) > avg28("hbm_held_lost", ek) for ek in elas)
    assert checks["price_2028_rises_with_the_slip"] and checks["price_2028_order_e_low_above_e0_above_e_high"]
    assert checks["price_2028_hbm_first_above_hbm_held"]
    # the lost and late cases share 2028: the same 2028 price and the same FY2028 EPS
    checks["lost_and_late_share_2028"] = all(
        res[a]["by_elasticity"][ek]["price_2028"] == res[b]["by_elasticity"][ek]["price_2028"]
        for a, b in (("hbm_held_lost", "hbm_held_delayed"), ("hbm_first_lost", "hbm_first_delayed")) for ek in elas)
    assert checks["lost_and_late_share_2028"]

    # ---- the memory-tax channel: the 2028 call (a case only; the base money ceiling has no memory tax) ----
    for a, b in (("hbm_held_lost", "hbm_held_delayed"), ("hbm_first_lost", "hbm_first_delayed")):
        for ek in elas:
            assert fo[(a, ek)] == fo[(b, ek)]                              # lost and late share 2028
    labels = {"stored": None, **{"%s_%s" % (sh, ek): ("hbm_%s_lost" % sh, ek) for sh in ("held", "first") for ek in elas}}
    scales = {k: (1.0 if v is None else fo[v] / fo0) for k, v in labels.items()}
    for k, v in scales.items():
        assert v <= 1.0, (k, v)                                            # a higher 2028 price taxes the money more
    gap, mt28, base_p = gap_step(scales)
    rec0 = gap["stored"]["blends"]["reconciled"]["2028"]
    checks["memory_tax_raises_the_2028_share"] = all(gap[k]["blends"]["reconciled"]["2028"] >= rec0 for k in gap)
    assert checks["memory_tax_raises_the_2028_share"]
    checks["inside_view_has_no_low_world"] = all(gap[k]["blends"]["inside_view"] == gap["stored"]["blends"]["inside_view"] for k in gap)
    assert checks["inside_view_has_no_low_world"]
    mtc = {
        "basis": "The reconciliation's low chip world (10%% of the reconciled weight) and the gap model's memory_tax case "
                 "take the 2028 money ceiling x the chip inputs' 2028 memory-tax factor (stored %s, the money model's "
                 "case over its base); here that factor x (the case's first-order factor / the stored one, from "
                 "build_dram.py). Other worlds and ceilings as stored; the base (our money, no memory tax) does not "
                 "change." % mt28,
        "first_order_factor_2028": {k: rh(fo0 if v is None else fo[v], 3) for k, v in labels.items()},
        "chip_inputs_factor_2028": {k: rh(mt28 * scales[k], 3) for k in labels},
        "low_world_chip28_p50_p10_p90": {k: gap[k]["chip28_low"] for k in labels},
        "low_world_cells_6dp": {k: gap[k]["cells_low"] for k in labels},
        "blends": {k: {b: {y: rh(v, 3) for y, v in gap[k]["blends"][b].items()} for b in BLENDS} for k in labels},
        "memory_tax_case_p_chips_bind": {k: {y: rh(v, 3) for y, v in gap[k]["memory_tax_case_p"].items()} for k in labels},
        "memory_tax_case_chip_us_p50_gw": {k: {y: rh(v, 1) for y, v in gap[k]["memory_tax_case_chip_us_p50"].items()} for k in labels},
        "base_p_chips_bind": base_p,
    }

    # ---- moves against the stored run and against WP125 (the slip with the 2028 price held) ----
    st_m = res["stored"]["micron"]
    moves = {}
    for case in CASES:
        m = res[case]["by_elasticity"]["e0"]["micron"]
        w125 = T0["cases"][case]["micron"]
        moves[case] = {
            "fy2028_eps_base": {"stored": st_m["eps"]["base"]["FY2028"], "wp125": w125["eps"]["base"]["FY2028"],
                                "wp126": m["eps"]["base"]["FY2028"], "price_only": price_only[case]["eps"]["base"]["FY2028"]},
            "base_k0": {"stored": st_m["buyer_return"]["base"]["normal"], "wp125": w125["buyer_return"]["base"]["normal"],
                        "wp126": m["buyer_return"]["base"]["normal"], "price_only": price_only[case]["buyer_return"]["base"]["normal"]},
            "weighted_k0": {"stored": st_m["buyer_return_worlds"]["normal"]["weighted_mean"],
                            "wp125": w125["buyer_return_worlds"]["normal"]["weighted_mean"],
                            "wp126": m["buyer_return_worlds"]["normal"]["weighted_mean"]},
            "value_at_10pct_base_k0": {"stored": st_m["value_per_share_at_10pct"]["base"]["normal"],
                                       "wp125": w125["value_per_share_at_10pct"]["base"]["normal"],
                                       "wp126": m["value_per_share_at_10pct"]["base"]["normal"]},
        }
    OUT = {
        "_about": "WP126 (2026-12-21): the 2028 DRAM price response to the chip-tool slip of WP125, by the signals "
                  "check's rule (WP48), through the memory balance (WS24/WS25) to Micron's EPS and buyer's return. See "
                  "supply/dram/tool_price_check.py. Model output (E); a check that feeds no model. P50 = the median of "
                  "the draws.",
        "as_of": S0["as_of"],               # WP142: the date follows the memory check, whose price it reads
        "basis": {"memory_balance": "supply/dram/build_dram.py on its own seeds (100,000 draws; source changed in memory only: "
                                    "WP125's slip patches and the base path's 2028 fall scaled by F)",
                  "memory_check": "supply/dram/street_check.py with the case's whole balance and the stored cost per bit",
                  "rule": "F = 1 - (s_stored - s_case) / (e * X): each 2028 quarter's fall from the path's 2027 average "
                          "scaled by F (base path only); e0 = s_stored / X gives F = s_case / s_stored",
                  "not_responding": "the bear and makers' price paths (so the four-world result is a low side) and HBM "
                                    "prices (yearly contracts, inputs)",
                  "hurdle": HURDLE},
        "rule": {"surplus_2028_p50": {"stored": rh(s_st, 4), "hbm_held": rh(s_case["held"], 4), "hbm_first": rh(s_case["first"], 4)},
                 "base_exit_fall_p50": rh(X, 4), "base_implied_elasticity": rh(e0, 3),
                 "signals_check_implied_elasticity": e0_stored, "elasticity_band": list(E_BAND),
                 "F": {share: {k: rh(v, 3) for k, v in F[share].items()} for share in F}},
        "cases": res,
        "price_only_e0": price_only,
        "moves_e0": moves,
        "memory_tax_channel": mtc,
        "street_fy2028_eps_range": G0["micron_fy2028_street_range"],
        "checks": checks,
    }
    os.makedirs(out_dir, exist_ok=True)
    with open(os.path.join(out_dir, "tool_price_check.json"), "w", encoding="utf-8") as f:
        json.dump(OUT, f, indent=1)
        f.write("\n")

    # ---- markdown ----
    R = OUT["rule"]
    L = ["# The 2028 DRAM price response to the chip-tool slip (WP126)", "",
         "Model output (E). As of %s. Source: `supply/dram/tool_price_check.py`. WP125's cases " % S0["as_of"]
         + "(`supply/dram/tool_slip_check.md`) with the base 2028 DRAM price let respond to the smaller 2028 surplus.", "",
         "Rule (signals check, WP48): the fall that clears a 2028 surplus s is s / e at the exit (4Q28 on the 2027 "
         "average). Each 2028 quarter's fall in the base path is scaled by F = 1 - (s_stored - s_case) / (e x X), X "
         "the base path's exit fall. Only the base path responds; the bear and makers' paths and HBM prices stay as "
         "stored, so the four-world result is a low side. The cost per bit is the stored one.", "",
         "| | Stored | HBM held | HBM first |", "| --- | --- | --- | --- |",
         "| 2028 supply over wanted bits, P50 | %s | %s | %s |" % (pc(R["surplus_2028_p50"]["stored"], 2),
                                                                 pc(R["surplus_2028_p50"]["hbm_held"], 2), pc(R["surplus_2028_p50"]["hbm_first"], 2)),
         "| F at e = %s / %s (base path's own) / %s | 1 | %s / %s / %s | %s / %s / %s |" % (
             gx(E_BAND[0], 1), gx(R["base_implied_elasticity"], 3), gx(E_BAND[1], 1),
             gx(R["F"]["held"]["e_low"], 3), gx(R["F"]["held"]["e0"], 3), gx(R["F"]["held"]["e_high"], 3),
             gx(R["F"]["first"]["e_low"], 3), gx(R["F"]["first"]["e0"], 3), gx(R["F"]["first"]["e_high"], 3)), "",
         "Base exit fall X = %s; the base path's own elasticity e0 = %s (the signals check reads %s from the stored "
         "values)." % (pc(R["base_exit_fall_p50"], 1), gx(R["base_implied_elasticity"], 3), gx(e0_stored, 3)), "",
         "## 2028: the base DRAM price at e0", "",
         "| Case | 2028 average / 2027 average | 2028 average (3Q26 = 1) | 4Q28 | Rent per bit 2028 (now = 1) | DRAM rent 2028 (now = 1) | Bits sold 2028 (2026 = 1) |",
         "| --- | --- | --- | --- | --- | --- | --- |"]

    def prow(lbl, p):
        return "| %s | %s | %s | %s | %s | %s | %s |" % (
            lbl, gx(p["avg_2028_vs_avg_2027_p50"], 3), gx(p["avg_2028_vs_3q26_p50"], 3), gx(p["exit_2028_vs_3q26_p50"], 3),
            gx(p["rent_per_bit_2028_vs_now_p50"], 2), gx(p["dram_rent_2028_vs_now_joint_p50"], 2), gx(p["bits_sold_index_2028_p50"], 3))
    L.append(prow(LABEL["stored"], st_p))
    for c in ("hbm_held_lost", "hbm_first_lost"):
        L.append(prow(LABEL[c].replace(", adds lost", ""), res[c]["by_elasticity"]["e0"]["price_2028"]))
    L += ["", "The lost and late cases are the same in 2028.", "",
          "## 2029-2030: the WS25 base case at e0", "",
          "| Case | DRAM price 2029 / 2030 (3Q26 = 1) | Change 2029 / 2030 | Rent per bit 2029 / 2030 | DRAM rent 2029 / 2030 (now = 1) | Year-end wafers 2029 (k wpm) | Deferral 2029 |",
          "| --- | --- | --- | --- | --- | --- | --- |"]

    def wrow(lbl, w):
        return "| %s | %s / %s | %s / %s | %s / %s | %s / %s | %s | %s |" % (
            lbl, gx(w["dram_price_with_lta_floor_p50"]["2029"], 3), gx(w["dram_price_with_lta_floor_p50"]["2030"], 3),
            pc(w["dram_price_change_vs_year_before_p50"]["2029"], 1), pc(w["dram_price_change_vs_year_before_p50"]["2030"], 1),
            gx(w["dram_rent_per_bit_vs_now_p50"]["2029"], 2), gx(w["dram_rent_per_bit_vs_now_p50"]["2030"], 2),
            gx(w["dram_rent_vs_now_joint_p50"]["2029"], 2), gx(w["dram_rent_vs_now_joint_p50"]["2030"], 2),
            gx(w["year_end_wafers_k_wpm_p50"]["2029"], 0), pc(w["deferral_intensity_p50"]["2029"], 0))
    L.append(wrow(LABEL["stored"], res["stored"]["ws25_base"]))
    for c in CASES:
        L.append(wrow(LABEL[c], res[c]["by_elasticity"]["e0"]["ws25_base"]))
    L += ["", "## Micron at e0 (price %s; hurdle 10%% a year)" % gx(st_m["price"], 2), "",
          "| Case | EPS FY2028 / FY2029 / FY2030 (base) | Return, base: k0 / kept | Return, four worlds: k0 / kept | Value at 10%, base: k0 / kept | Group at 10% (base) |",
          "| --- | --- | --- | --- | --- | --- |"]

    def mrow(lbl, m):
        return "| %s | %s / %s / %s | %s / %s | %s / %s | %s / %s | %s |" % (
            lbl, gx(m["eps"]["base"]["FY2028"], 1), gx(m["eps"]["base"]["FY2029"], 1), gx(m["eps"]["base"]["FY2030"], 1),
            pc(m["buyer_return"]["base"]["normal"], 1), pc(m["buyer_return"]["base"]["hold"], 1),
            pc(m["buyer_return_worlds"]["normal"]["weighted_mean"], 1), pc(m["buyer_return_worlds"]["hold"]["weighted_mean"], 1),
            gx(m["value_per_share_at_10pct"]["base"]["normal"], 0), gx(m["value_per_share_at_10pct"]["base"]["hold"], 0),
            m["group_at_10pct"]["base"].replace("_", " "))
    L.append(mrow(LABEL["stored"], st_m))
    for c in CASES:
        L.append(mrow(LABEL[c], res[c]["by_elasticity"]["e0"]["micron"]))
    L += ["", "k0: the buyer's return a year at the price with no rent after FY2030; kept: with the FY2030 EPS held. "
          "Four worlds: the memory check's cases weighted by the rent model's world odds (only the base case responds "
          "here). The Street's FY2028 EPS range is %s to %s." % (gx(G0["micron_fy2028_street_range"][0], 2),
                                                                 gx(G0["micron_fy2028_street_range"][1], 2)), "",
          "## Against WP125 and the elasticity band", "",
          "| Case | FY2028 EPS: stored / WP125 / WP126 / price only | Base k0: stored / WP125 / WP126 / price only | Base k0 at e = %s / e0 / %s | FY2028 EPS at e = %s / e0 / %s |" % (
              gx(E_BAND[0], 1), gx(E_BAND[1], 1), gx(E_BAND[0], 1), gx(E_BAND[1], 1)),
          "| --- | --- | --- | --- | --- |"]
    for c in CASES:
        mv = moves[c]
        be = res[c]["by_elasticity"]
        L.append("| %s | %s / %s / %s / %s | %s / %s / %s / %s | %s / %s / %s | %s / %s / %s |" % (
            LABEL[c], gx(mv["fy2028_eps_base"]["stored"], 1), gx(mv["fy2028_eps_base"]["wp125"], 1),
            gx(mv["fy2028_eps_base"]["wp126"], 1), gx(mv["fy2028_eps_base"]["price_only"], 1),
            pc(mv["base_k0"]["stored"], 1), pc(mv["base_k0"]["wp125"], 1), pc(mv["base_k0"]["wp126"], 1), pc(mv["base_k0"]["price_only"], 1),
            pc(be["e_low"]["micron"]["buyer_return"]["base"]["normal"], 1), pc(be["e0"]["micron"]["buyer_return"]["base"]["normal"], 1),
            pc(be["e_high"]["micron"]["buyer_return"]["base"]["normal"], 1),
            gx(be["e_low"]["micron"]["eps"]["base"]["FY2028"], 1), gx(be["e0"]["micron"]["eps"]["base"]["FY2028"], 1),
            gx(be["e_high"]["micron"]["eps"]["base"]["FY2028"], 1)))
    L += ["", "Price only: the 2027-2028 volumes as stored (with HBM held, fewer HBM bits are sold in 2028; with HBM "
          "first, fewer standard DRAM bits).", "",
          "Memory-tax factor on the money ceiling, 2028 (the money model's memory_tax case, a case only): stored %s; at "
          "e0 %s (HBM held) and %s (HBM first)." % (
              gx(res["stored"]["memory_tax_first_order_2028"], 3),
              gx(res["hbm_held_lost"]["by_elasticity"]["e0"]["memory_tax_first_order_2028"], 3),
              gx(res["hbm_first_lost"]["by_elasticity"]["e0"]["memory_tax_first_order_2028"], 3)), "",
          "## The memory-tax channel: the 2028 call", "",
          "A higher 2028 DRAM price takes more of each buyer's money (WS24's memory tax). The reconciliation's low chip "
          "world (10%% of the reconciled weight) and the gap model's memory_tax case take the 2028 money ceiling x the "
          "chip inputs' memory-tax factor (stored %s); here that factor x (the case's first-order factor / the stored "
          "one). Our money world has no memory tax, so the base and the inside view do not move." % gx(mt28, 3), "",
          "| Case | First-order factor 2028 | Chip inputs' factor 2028 | Low world 2028 chips P50 (global GW) | Reconciled 2028 | Outside view 2028 | Equal weights 2028 | Memory-tax case 2028 (our power) |",
          "| --- | --- | --- | --- | --- | --- | --- | --- |"]
    LBL = {"stored": "Model as stored", "held_e_low": "HBM held, e = 0.3", "held_e0": "HBM held, e0", "held_e_high": "HBM held, e = 0.5",
           "first_e_low": "HBM first, e = 0.3", "first_e0": "HBM first, e0", "first_e_high": "HBM first, e = 0.5"}
    for k in ("stored", "held_e_low", "held_e0", "held_e_high", "first_e_low", "first_e0", "first_e_high"):
        bl_ = mtc["blends"][k]
        L.append("| %s | %s | %s | %s | %s | %s | %s | %s |" % (
            LBL[k], gx(mtc["first_order_factor_2028"][k], 3), gx(mtc["chip_inputs_factor_2028"][k], 3),
            gx(mtc["low_world_chip28_p50_p10_p90"][k][0], 2), pc(bl_["reconciled"]["2028"], 1), pc(bl_["outside_view"]["2028"], 1),
            pc(bl_["equal_weights"]["2028"], 1), pc(mtc["memory_tax_case_p_chips_bind"][k]["2028"], 1)))
    L += ["", "Base model 2028 (our power, our chips, no memory tax): %s. Reconciled 2029 / 2030 at e0: %s / %s (HBM held) "
          "and %s / %s (HBM first), against %s / %s as stored." % (
              pc(base_p["2028"], 1), pc(mtc["blends"]["held_e0"]["reconciled"]["2029"], 1), pc(mtc["blends"]["held_e0"]["reconciled"]["2030"], 1),
              pc(mtc["blends"]["first_e0"]["reconciled"]["2029"], 1), pc(mtc["blends"]["first_e0"]["reconciled"]["2030"], 1),
              pc(mtc["blends"]["stored"]["reconciled"]["2029"], 1), pc(mtc["blends"]["stored"]["reconciled"]["2030"], 1)), "",
          "Checks: the stored balance and the stored memory check come back exactly through the patches; each sharing "
          "mode's 2028 balance equals WP125's; e0 is within 0.005 of the signals check's; the memory check fails no "
          "check but one that ties the cost path to the case (the cost per bit is held at the stored base): %s in "
          "%d of the %d runs." % (", ".join(sorted(set(x for v in street_failed.values() for x in v))) or "none",
                                   sum(1 for v in street_failed.values() if v), len(street_failed)), ""]
    with open(os.path.join(out_dir, "tool_price_check.md"), "w", encoding="ascii") as f:
        f.write("\n".join(L))
    for c in CASES:
        r_ = res[c]["by_elasticity"]["e0"]
        print(c, "F", r_["F"], "| avg28/avg27", r_["price_2028"]["avg_2028_vs_avg_2027_p50"],
              "| EPS FY28", r_["micron"]["eps"]["base"]["FY2028"], "| base k0/kept", r_["micron"]["buyer_return"]["base"]["normal"],
              r_["micron"]["buyer_return"]["base"]["hold"], "| weighted k0", r_["micron"]["buyer_return_worlds"]["normal"]["weighted_mean"],
              "| level", r_["micron"]["value_per_share_at_10pct"]["base"]["normal"], "| group", r_["micron"]["group_at_10pct"]["base"])


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    main(sys.argv[1])
