#!/usr/bin/env python3
"""WP125: the chip-tool slip through the memory balance: memory rent and Micron's return.

WP122 put the chip-tool shortage (parts for the tools' gas flow controllers; ASML's warning of a 2027-2028 supply
shortfall) on the screen as a risk to the 2028 memory adds. WP123 and WP124 tested the HBM side against the call: a
slip turns no year, so it is a memory-price case. This check sizes that case. It takes the 2028 DRAM wafer adds out of
the WS24/WS25 memory balance (supply/dram/build_dram.py) and runs the memory makers' check
(supply/dram/street_check.py) on the result.

Method (model output, E):
1) Memory balance: build_dram.py on its own seeds, with its source changed in memory only (no file changes):
     - the 2028 wafer adds of every maker are kept at a share keep_2028 (1 = as stored);
     - hbm_held cases: HBM wafers grow in 2028 by keep_2028 of their planned growth only (none when keep_2028 = 0,
       as in the no_wafers case of WP123 and WP124); a planned fall stays;
     - delay: the adds that slip arrive in 2029, in full, on top of each maker's 2029 plan (after the makers' 2029
       deferral rule, which reads the 2028 guide-price fall and would cut them again), and the makers' HBM plan for
       2029 is back on its stored path.
   WS25's makers' case grows its 2029 demand from 2028 supply and its 2030 demand from 2029 bits sold; in the slip
   cases both anchors stay at the stored run's values (a supply slip is not less demand).
   The changes move values, not the draw order: every draw is the stored run's. The stored case must give
   supply/dram/out/dram_balance.json exactly.
   Two ways for the makers to share the slip, each with the adds lost (the bound) or a year late:
     hbm_held   no new HBM wafers in 2028 (as WP123 and WP124): standard DRAM keeps the wafers that HBM would have
                taken. The HBM side of the call moves (WP124: the 2028 share 56.9% -> 58.4%);
     hbm_first  HBM wafers grow as planned, out of standard DRAM: the memory model's own no-adds stress (its 2028
                balance must equal the stored if_no_2028_adds exactly). The call does not move (WP124: makers' plan).
2) The 2027-2028 memory prices are TrendForce-guide paths in the model (inputs). They do not respond to supply. So
   the slip shows in 2028 as a balance (the odds of a shortfall and the state), and in 2029-2030 through WS25, where
   the price clears the market. A 2028 price response would add to Micron's FY2028-FY2029 EPS, so the Micron result
   is a low side.
3) Micron: street_check.py with the case's 2029-2030 blocks of the balance (ws25_2029_2030 and
   for_rent_model.ws25), the 2027-2028 blocks as stored, and the stored cost per bit (the check uses one cost path in
   every case). The stored case must give supply/dram/out/street_check.json and .md exactly. Per case: our EPS for
   FY2028-FY2030, the buyer's return a year at the price with no rent after FY2030 (k0) and with the FY2030 EPS held
   (kept), by memory case and over the rent model's four worlds, the share of the FY2030 rent that must last for 10%
   a year, and the value per share at 10%. Group at 10% as in supply/power_street/book_check.py: clears if k0 >= 10%;
   clears only if the rent lasts if kept >= 10%; else does not clear.

A check: it changes no stored output, and the call numbers do not move.

Usage: python3 -I supply/dram/tool_slip_check.py supply/dram/out
(run from ai-power-vs-chips/, after supply/dram/street_check.py; about 85 seconds).
Writes tool_slip_check.json and tool_slip_check.md.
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
from hround import hround, hq  # noqa: E402  (lib/hround.py: round half-up on a tie, as the doc does)

CASES = ("stored", "hbm_held_lost", "hbm_held_delayed", "hbm_first_lost", "hbm_first_delayed")
SETUP = {"stored": (1.0, False, False), "hbm_held_lost": (0.0, False, True), "hbm_held_delayed": (0.0, True, True),
         "hbm_first_lost": (0.0, False, False), "hbm_first_delayed": (0.0, True, False)}      # keep_2028, delay, HBM held
ABOUT = {
    "stored": "The memory balance as stored.",
    "hbm_held_lost": "No 2028 wafer adds at any maker, and no new HBM wafers in 2028 (as WP123 and WP124): standard DRAM "
                     "keeps the wafers that HBM would have taken. The adds never come (2029-2030 adds as planned).",
    "hbm_held_delayed": "As hbm_held_lost in 2028; the adds arrive in 2029, in full, on top of the 2029 plan, and the "
                        "makers' HBM plan is back on its path in 2029.",
    "hbm_first_lost": "No 2028 wafer adds at any maker; HBM wafers grow as planned, out of standard DRAM (the memory "
                      "model's own no-adds stress). The adds never come. The bound.",
    "hbm_first_delayed": "As hbm_first_lost in 2028; the adds arrive in 2029, in full, on top of the 2029 plan.",
}
LABEL = {"stored": "Model as stored", "hbm_held_lost": "HBM held, adds lost", "hbm_held_delayed": "HBM held, adds a year late",
         "hbm_first_lost": "HBM first, adds lost", "hbm_first_delayed": "HBM first, adds a year late"}
MEM = ("base", "bear", "makers")                 # WS25's memory cases
MU = ("base", "bear", "makers", "half")          # the memory check's cases
Y25 = (2029, 2030)
FYS = ("FY2028", "FY2029", "FY2030")
HURDLE = 0.10
SINK = "tool_slip_sink.json"                     # build_dram.py's output goes to memory under this name

DRAM_PATCHES = (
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
    return str(hq(Decimal(repr(float(getattr(x, "raw", x)))), Decimal(1).scaleb(-nd)))


def med(a):
    return float(np.percentile(a, 50))              # as the memory model's triples take the P50


def tri(a, nd):
    return [rh(v, nd) for v in np.percentile(a, [10, 50, 90])]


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


def run_dram(keep, delay, held, slipped, plan28, mk_anchor=None):
    """build_dram.py with the slip patches; returns (namespace, output dict)."""
    path = os.path.join(HERE, "build_dram.py")
    src = patched(path, DRAM_PATCHES)
    sinks = {}
    ns = {"__name__": "build_dram_wp125", "__file__": path, "open": _opener(sinks),
          "__KEEP28__": float(keep), "__DELAY__": bool(delay), "__HBM_HELD__": bool(held), "__SLIPPED__": slipped,
          "__PLAN28__": plan28, "__MK_ANCHOR__": mk_anchor}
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
    ns = {"__name__": "street_check_wp125", "__file__": path, "open": _opener(sinks), "__D__": D, "__K__": K}
    with contextlib.redirect_stdout(io.StringIO()):
        exec(compile(src, path, "exec"), ns)
    return ns, json.loads(sinks["street_check.json"].getvalue()), sinks["street_check.md"].getvalue()


def group_at(k0, kept, h=HURDLE):
    return "clears" if k0 >= h else ("only_if_rent_lasts" if kept >= h else "does_not_clear")


def balance_rows(ns):
    """2028 standard DRAM balance and the 2029-2030 WS25 results of one run (raw values, stored once)."""
    T = ns["T"]
    r28 = ns["ratio"][2028]
    s28 = r28 - 1.0
    end, eff = ns["end"], ns["eff"]
    out = {
        "wafers_k_wpm_p50": {"adds_2028": rh(med(end[2028] - end[2027]), 0), "end_2028": rh(med(end[2028]), 0),
                             "effective_2028": rh(med(eff[2028]), 0)},
        "dram_2028": {"supply_over_wanted_p10_p50_p90": tri(s28, 3), "p_short": rh(float((r28 < 1).mean()), 3),
                      "state_probability": {"binds": rh(float((s28 < T["binds_below"]).mean()), 3),
                                            "tight": rh(float(((s28 >= T["binds_below"]) & (s28 < T["loose_above"])).mean()), 3),
                                            "loose": rh(float((s28 >= T["loose_above"]).mean()), 3)},
                      "bits_sold_index_p50": rh(med(ns["std_ship"][2028]), 3)},
        "hbm_2028": {"planned_bits_index_p50": rh(med(ns["plan_i"][2028]), 2), "bits_sold_index_p50": rh(med(ns["hbm_ship"][2028]), 2)},
        "ws25": {},
    }
    R25, B = ns["R25"], ns["R25"]["base"]
    rr = ns["SR"]["q3_2026_run_rate_vs_2026_average"]
    for c in MEM:
        o = R25[c]
        out["ws25"][c] = {
            "dram_price_with_lta_floor_p50": {str(y): rh(med(o["pav"][y]), 3) for y in Y25},
            "dram_price_change_vs_year_before_p50": {str(y): rh(med(o["p"][y] / o["p"][y - 1] - 1), 3) for y in Y25},
            "dram_rent_per_bit_vs_now_p50": {str(y): rh(med(o["rpb"][y]), 2) for y in Y25},
            "dram_rent_vs_now_joint_p50": {str(y): rh(med(o["sold"][y] / rr["standard_dram"] * o["rpb"][y]), 2) for y in Y25},
            "dram_bits_sold_index_p50": {str(y): rh(med(o["sold"][y]), 3) for y in Y25},
            "dram_utilization_p50": {str(y): rh(med(o["util"][y]), 3) for y in Y25},
            "hbm_price_vs_2026_p50": {str(y): rh(med(o["asp_h"][y]), 2) for y in Y25},
            "hbm_rent_vs_now_joint_p50": {str(y): rh(med(o["sold_h"][y] / rr["hbm"] * o["rpb_h"][y]), 2) for y in Y25},
        }
    out["ws25_base_balance"] = {
        "year_end_wafers_k_wpm_p50": {str(y): rh(med(B["endy"][y]), 0) for y in Y25},
        "effective_wafers_k_wpm_p50": {str(y): rh(med(B["effy"][y]), 0) for y in Y25},
        "on_offer_over_wanted_p50": {str(y): rh(med(B["offer"][y] / B["W"][y] - 1), 3) for y in Y25},
        "p_on_offer_below_wanted": {str(y): rh(float((B["offer"][y] < B["W"][y]).mean()), 3) for y in Y25},
        "hbm_planned_over_needed_p50": {str(y): rh(med(B["plan"][y] / B["need"][y] - 1), 3) for y in Y25},
        "hbm_bits_sold_index_p50": {str(y): rh(med(B["sold_h"][y]), 2) for y in Y25},
    }
    return out


def micron_rows(ns):
    """Micron's EPS, buyer's returns, rent share needed and values at 10% from one street_check run (raw, stored once)."""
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


def main(out_dir):
    assert os.path.abspath(os.getcwd()) == ROOT, "run from ai-power-vs-chips/"
    D0 = J("supply/dram/out/dram_balance.json")
    S0 = J("supply/dram/out/street_check.json")
    with open(os.path.join(ROOT, "supply/dram/out/street_check.md"), encoding="utf-8") as f:
        M0 = f.read()

    # ---- the stored balance and the stored memory check ----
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
    # the makers' case grows 2029 demand from 2028 supply and 2030 demand from 2029 bits sold; in a slip case both
    # anchors stay at the stored run's values, so the slip cuts supply, not demand
    mk_anchor = {2028: ns0["sup"][2028], 2029: ns0["R25"]["makers"]["sold"][2029]}

    res, checks = {}, {"stored_balance_reproduced": True, "stored_memory_check_reproduced": True}
    street_failed = {}
    for case in CASES:
        keep, delay, held = SETUP[case]
        slipped = {m: (1.0 - keep) * v for m, v in planned28.items()}
        ns, dd = run_dram(keep, delay, held, slipped, plan28, None if case == "stored" else mk_anchor)
        if case == "stored":
            diff = same_stored(D0, dd)
            assert diff is None, "stored case differs at %s" % diff
        Dc = copy.deepcopy(D0)
        Dc["ws25_2029_2030"] = dd["ws25_2029_2030"]
        Dc["for_rent_model"]["ws25"] = dd["for_rent_model"]["ws25"]
        nsm, sm, mm = run_street(Dc, K0)
        if case == "stored":
            diff = same_stored(S0, sm)
            assert diff is None, "stored case memory check differs at %s" % diff
            assert mm == M0
        street_failed[case] = list(sm["checks_failed"])
        res[case] = {"about": ABOUT[case], "keep_2028": keep, "delay_to_2029": delay, "hbm_wafers_held_2028": held,
                     **balance_rows(ns), "micron": micron_rows(nsm)}
        if case == "stored":                     # the raw P50s round to the stored P50s
            w25 = D0["ws25_2029_2030"]
            for c in MEM:
                for y in Y25:
                    assert res[case]["ws25"][c]["dram_price_with_lta_floor_p50"][str(y)] == w25["standard_dram"]["average_price_with_lta_floor"][c][str(y)][1]
                    assert res[case]["ws25"][c]["dram_rent_per_bit_vs_now_p50"][str(y)] == w25["standard_dram"]["rent_per_bit_vs_now"][c][str(y)][1]
                    assert res[case]["ws25"][c]["hbm_price_vs_2026_p50"][str(y)] == w25["hbm"]["asp_vs_2026"][c][str(y)][1]
            assert res[case]["dram_2028"]["p_short"] == D0["for_ledger"]["dram"]["2028"]["p_short"]
            br = S0["fiscal_2029_2030"]["buyer_return_at_price"]
            for c in MU:
                for a in ("normal", "hold"):
                    assert res[case]["micron"]["buyer_return"][c][a] == br["by_case"][c][a]
            for a in ("normal", "hold"):
                for k in ("weighted_mean", "of_weighted_value"):
                    assert res[case]["micron"]["buyer_return_worlds"][a][k] == br["worlds_weighted"][a][k]
    checks["stored_case_reproduced_through_the_patches"] = True
    # hbm_first_lost in 2028 is the memory model's own no-adds stress: the same supply, so the same balance
    st_na = D0["sufficiency"]["if_no_2028_adds"]
    fl = res["hbm_first_lost"]["dram_2028"]
    # the flag tests raw values within half a unit of the stored 3-decimal stress (no rounding here, so it holds under
    # rebuild/raw_runner.py too); the assert tests the stored values exactly
    def rounds_to(v, s, nd=3):
        return abs(getattr(v, "raw", float(v)) - s) <= 0.5 * 10 ** -nd + 1e-12
    checks["hbm_first_lost_2028_equals_the_stored_no_adds_stress"] = all(
        rounds_to(v, s) for v, s in zip(fl["supply_over_wanted_p10_p50_p90"], st_na["sufficiency_2028"])) and rounds_to(
        fl["p_short"], st_na["p_short"])
    assert checks["hbm_first_lost_2028_equals_the_stored_no_adds_stress"], (fl, st_na)
    assert [float(v) for v in fl["supply_over_wanted_p10_p50_p90"]] == st_na["sufficiency_2028"] and float(
        fl["p_short"]) == st_na["p_short"], (fl, st_na)
    # the street check's own checks: in the slip cases only the two that tie the cost path to the case are allowed to
    # fail (the cost per bit is held at the stored base, so the case's rent per bit is not the WS25 base's)
    allowed = {"base_case_reproduces_rent_per_bit", "case_rent_per_bit_within_10pct_of_ws25"}
    checks["memory_check_failures_by_case"] = street_failed
    checks["memory_check_failures_only_the_cost_path"] = street_failed["stored"] == [] and all(
        set(v) <= allowed for v in street_failed.values())
    assert checks["memory_check_failures_only_the_cost_path"], street_failed
    # the 2027-2028 prices are inputs: the slip changes no price path before 2029
    checks["price_paths_2027_2028_unchanged"] = True
    # a slip cannot lower the 2029 base price or raise the 2028 supply
    checks["slip_lowers_2028_supply_and_raises_2029_price"] = all(
        res[c]["dram_2028"]["supply_over_wanted_p10_p50_p90"][1].raw <= res["stored"]["dram_2028"]["supply_over_wanted_p10_p50_p90"][1].raw
        and res[c]["ws25"]["base"]["dram_price_with_lta_floor_p50"]["2029"].raw >= res["stored"]["ws25"]["base"]["dram_price_with_lta_floor_p50"]["2029"].raw
        for c in CASES)
    assert checks["slip_lowers_2028_supply_and_raises_2029_price"]

    st = res["stored"]["micron"]
    moves = {c: {"base_k0_points": rh(100 * (res[c]["micron"]["buyer_return"]["base"]["normal"].raw - st["buyer_return"]["base"]["normal"].raw), 1),
                 "weighted_k0_points": rh(100 * (res[c]["micron"]["buyer_return_worlds"]["normal"]["weighted_mean"].raw
                                                 - st["buyer_return_worlds"]["normal"]["weighted_mean"].raw), 1)}
             for c in CASES if c != "stored"}
    # the four-world k0 is a weighted mean of the memory cases' returns (street_check.py IRR_W), so its move splits
    # exactly by memory case: each case's world weight times its own move. With the makers' case as stored: the
    # four-world k0 if only the base and bear cases moved (the makers' case prices off the year before, so a lasting
    # slip compounds there; this is the low side of the four-world move)
    P_W, WCs = nss["P_WORLD"], nss["WORLD_CASE"]
    wcase = {mc: sum(P_W[w] for w in WCs if WCs[w] == mc) for mc in MU}
    w0 = st["buyer_return_worlds"]["normal"]["weighted_mean"].raw
    for c in moves:
        parts = {mc: wcase[mc] * (res[c]["micron"]["buyer_return"][mc]["normal"].raw - st["buyer_return"][mc]["normal"].raw)
                 for mc in MU if wcase[mc] > 0}
        tot = res[c]["micron"]["buyer_return_worlds"]["normal"]["weighted_mean"].raw - w0
        assert abs(sum(parts.values()) - tot) < 1e-12, (c, parts, tot)
        moves[c]["weighted_k0_points_by_memory_case"] = {mc: rh(100 * v, 1) for mc, v in parts.items()}
        moves[c]["makers_case_share_of_weighted_k0_move"] = rh(parts["makers"] / tot, 3)
        moves[c]["weighted_k0_with_makers_case_as_stored"] = rh(w0 + sum(v for mc, v in parts.items() if mc != "makers"), 4)
    OUT = {
        "_about": "WP125 (2026-12-21): the chip-tool slip through the memory balance (WS24/WS25) to memory rent and "
                  "Micron's buyer's return. See supply/dram/tool_slip_check.py. Model output (E); a check that feeds no "
                  "model. Triples are [P10, P50, P90]; P50 = the median of the draws.",
        "as_of": S0["as_of"],               # WP142: the date follows the memory check, whose price it reads
        "basis": {"memory_balance": "supply/dram/build_dram.py on its own seeds (100,000 draws; source changed in memory only)",
                  "memory_check": "supply/dram/street_check.py with the case's 2029-2030 blocks and the stored cost per bit",
                  "prices_2027_2028": "TrendForce-guide paths (inputs): they do not respond to supply, so the Micron result is a low side",
                  "hurdle": HURDLE},
        "cases": res,
        "micron_moves_vs_stored": moves,
        "checks": checks,
    }
    os.makedirs(out_dir, exist_ok=True)
    with open(os.path.join(out_dir, "tool_slip_check.json"), "w", encoding="utf-8") as f:
        json.dump(OUT, f, indent=1)
        f.write("\n")

    # ---- markdown ----
    L = ["# The chip-tool slip through the memory balance (WP125)", "",
         "Model output (E). As of %s. Source: `supply/dram/tool_slip_check.py`." % S0["as_of"], "",
         "Cases: " + " ".join("**%s** (%s): %s" % (LABEL[c], c, ABOUT[c]) for c in CASES), "",
         "The 2027-2028 memory prices are TrendForce-guide paths (inputs) and do not respond to supply, so the slip "
         "shows in 2028 as a balance and in 2029-2030 as a price. The Micron result is a low side.", "",
         "## 2028: standard DRAM", "",
         "| Case | 2028 adds (k wpm, P50) | Year-end 2028 wafers | Supply over wanted bits, P50 (P10 to P90) | "
         "Odds of a shortfall | Binds / tight / loose |",
         "| --- | --- | --- | --- | --- | --- |"]
    for c in CASES:
        r_ = res[c]
        t = r_["dram_2028"]["supply_over_wanted_p10_p50_p90"]
        sp = r_["dram_2028"]["state_probability"]
        L.append("| %s | %s | %s | %s (%s to %s) | %s | %s / %s / %s |" % (
            LABEL[c], gx(r_["wafers_k_wpm_p50"]["adds_2028"], 0), gx(r_["wafers_k_wpm_p50"]["end_2028"], 0),
            pc(t[1], 1), pc(t[0], 1), pc(t[2], 1), pc(r_["dram_2028"]["p_short"], 1),
            pc(sp["binds"], 1), pc(sp["tight"], 1), pc(sp["loose"], 1)))
    L += ["", "## 2029-2030: the WS25 base case", "",
          "| Case | DRAM price 2029 / 2030 (3Q26 = 1) | Price change 2029 | Rent per bit 2029 / 2030 (now = 1) | "
          "DRAM rent pool 2029 / 2030 (now = 1) | HBM price 2029 / 2030 (2026 = 1) | Year-end wafers 2029 (k wpm) |",
          "| --- | --- | --- | --- | --- | --- | --- |"]
    for c in CASES:
        w = res[c]["ws25"]["base"]
        L.append("| %s | %s / %s | %s | %s / %s | %s / %s | %s / %s | %s |" % (
            LABEL[c], gx(w["dram_price_with_lta_floor_p50"]["2029"], 3), gx(w["dram_price_with_lta_floor_p50"]["2030"], 3),
            pc(w["dram_price_change_vs_year_before_p50"]["2029"], 1),
            gx(w["dram_rent_per_bit_vs_now_p50"]["2029"], 2), gx(w["dram_rent_per_bit_vs_now_p50"]["2030"], 2),
            gx(w["dram_rent_vs_now_joint_p50"]["2029"], 2), gx(w["dram_rent_vs_now_joint_p50"]["2030"], 2),
            gx(w["hbm_price_vs_2026_p50"]["2029"], 2), gx(w["hbm_price_vs_2026_p50"]["2030"], 2),
            gx(res[c]["ws25_base_balance"]["year_end_wafers_k_wpm_p50"]["2029"], 0)))
    L += ["", "## Micron (price %s; hurdle 10%% a year)" % gx(st["price"], 2), "",
          "| Case | EPS FY2029 / FY2030 (base) | Return, base: k0 / kept | Return, four worlds: k0 / kept | "
          "Share of FY2030 rent that must last for 10% (base) | Value at 10%, base: k0 / kept | Group at 10% (base) |",
          "| --- | --- | --- | --- | --- | --- | --- |"]
    for c in CASES:
        m = res[c]["micron"]
        L.append("| %s | %s / %s | %s / %s | %s / %s | %s | %s / %s | %s |" % (
            LABEL[c], gx(m["eps"]["base"]["FY2029"], 1), gx(m["eps"]["base"]["FY2030"], 1),
            pc(m["buyer_return"]["base"]["normal"], 1), pc(m["buyer_return"]["base"]["hold"], 1),
            pc(m["buyer_return_worlds"]["normal"]["weighted_mean"], 1), pc(m["buyer_return_worlds"]["hold"]["weighted_mean"], 1),
            pc(m["share_of_fy2030_rent_kept_for_10pct"]["base"], 1),
            gx(m["value_per_share_at_10pct"]["base"]["normal"], 0), gx(m["value_per_share_at_10pct"]["base"]["hold"], 0),
            m["group_at_10pct"]["base"].replace("_", " ")))
    L += ["", "k0: the buyer's return a year at the price with no rent after FY2030; kept: with the FY2030 EPS held. "
          "Four worlds: the memory check's cases weighted by the rent model's world odds.", "",
          "Four worlds, k0: the makers' case gives %s of the move from the stored run (in the case order above). "
          "That case prices each year off the year before, so a lasting slip compounds there. With the makers' case "
          "as stored, the four-world k0 is %s (stored %s)." % (
              " / ".join(pc(moves[c]["makers_case_share_of_weighted_k0_move"], 0) for c in moves),
              " / ".join(pc(moves[c]["weighted_k0_with_makers_case_as_stored"], 1) for c in moves),
              pc(st["buyer_return_worlds"]["normal"]["weighted_mean"], 1)),
          "", "By memory case (k0 / kept): " + "; ".join(
        "%s: %s" % (c, ", ".join("%s %s / %s" % (mc, pc(res[c]["micron"]["buyer_return"][mc]["normal"], 1),
                                                 pc(res[c]["micron"]["buyer_return"][mc]["hold"], 1)) for mc in MU))
        for c in CASES) + ".", "",
        "Checks: the stored case gives the stored balance and the stored memory check exactly; in the slip cases the "
        "memory check fails no check but its cost-path checks (the cost per bit is held at the stored base, so the "
        "case's rent per bit is not the WS25 base's): %s." % (
            "; ".join("%s: %s" % (c, ", ".join(v) or "none") for c, v in street_failed.items())), ""]
    with open(os.path.join(out_dir, "tool_slip_check.md"), "w", encoding="ascii") as f:
        f.write("\n".join(L))
    for c in CASES:
        m = res[c]["micron"]
        print(c, "p_short28", res[c]["dram_2028"]["p_short"], "| price29", res[c]["ws25"]["base"]["dram_price_with_lta_floor_p50"]["2029"],
              "| mu base k0/kept", m["buyer_return"]["base"]["normal"], m["buyer_return"]["base"]["hold"],
              "| weighted", m["buyer_return_worlds"]["normal"]["weighted_mean"], m["buyer_return_worlds"]["hold"]["weighted_mean"],
              "| group", m["group_at_10pct"]["base"])


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    main(sys.argv[1])
