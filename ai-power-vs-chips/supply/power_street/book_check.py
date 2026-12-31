#!/usr/bin/env python3
"""
WP77 (2026-12-19): the book check. One view across the ten names that the market checks cover: what a buyer earns a
year at today's price on our map, against one 10% hurdle.

Question: of the names we checked against their prices (Nvidia, Broadcom, Vertiv, GE Vernova, Siemens Energy,
Constellation, Vistra, Talen, NRG, Micron), which clear 10% a year on our P50 map with no scarcity rent after our
path, which clear it only if the rent lasts, and which do not clear it even then? Which readings hold in all four
worlds, and which pairs hold in all of them?

Method
  1. One measure: the buyer's return a year at today's price, the discount rate at which the value on our path equals
     the price. Each check solves it on its own construction (book_inputs.json, "construction"), for k = 0 (no rent
     after the path) and for the last path year's rent kept for good: k = 1, or for the plant owners k = 0.9 (the rent
     model's 2030 P50 held; their k is a share of the rent at the cap). The return needs no discount rate as an input.
  2. Three groups against the hurdle (I): clears with no rent after the path (k = 0 at or above 10%); clears only if
     the rent lasts (k = 0 below 10%, kept at or above); does not clear even if the rent is kept for good.
  3. Range on our map at k = 0: our P10 and P90 (Vertiv: the AI-share range of its link; GE Vernova and Siemens Energy:
     the turbine path; the plant owners: none, because the collar locks the rent to May 2030; Micron: the bear and
     makers cases).
  4. Worlds: the probability-weighted mean of the four world returns and the worst world, at k = 0 and kept. Nvidia and
     Broadcom split all four worlds; Vertiv splits power arrives / power is slow (both money worlds in each); Micron
     takes the rent model's memory case in each world. The turbine and plant-owner links have the same rent in all four
     worlds in the rent model (checked here: within world_flat_tolerance in 2027, 2028 and 2030), so their world
     returns equal P50.
  5. k for 10%: the share of the last path year's rent that the price needs kept for a 10% return, from each check.
  6. Pairs (I): name A beats name B in every world, at k = 0 and kept, by at least the smallest gap shown. Where both
     names have a company view (Nvidia and Broadcom: their outlooks; Vertiv: its frame's end point; GE Vernova and
     Siemens Energy: their own margins), the pair is also read on the company views, and on the cross case (A on our
     path, B on its own view), which is the way the pair fails.
  7. Prices older than stale_days at as_of are flagged; a deciding return within near_hurdle of 10% is flagged (both
     ends included, tested in exact decimals on the stored 4-decimal returns: WP150) and listed in on_the_hurdle.
  8. Entry levels (WP78): each check's value per share at the 10% hurdle. The buy level is the value with no rent after
     our path (k = 0) on our P50: at or below it a buyer earns at least 10% a year with no rent after the path. The
     walk-away level is the value with the rent kept: above it the buyer earns less than 10% even if the rent is kept
     for good. Also the probability-weighted level over the four worlds and the worst world's level, at k = 0. The
     levels do not depend on the price; the groups from the levels must match the groups from the returns. The move to
     a level is level / price - 1, from the raw levels (4 places in each check's JSON), rounded half-up once.
  9. The hurdle band (WP79): the groups and the levels at hurdles of 8-12% a year (book_inputs.json, "hurdle_band"),
     from each check's value per share on our P50 at each hurdle. A name's group changes at its two returns: it clears
     with no rent up to its k = 0 return and clears only if the rent lasts up to its kept return. The groups from the
     levels at each hurdle must match the groups from the returns; at 10% the band gives the entry levels and groups
     above. A name holds if its group is the same at every hurdle of the band (and of the inner band, 9-11%). The
     change of a level from 10% to 8% and to 12% is from the raw levels, rounded half-up once.
  Numbers shown are each check's display values (rounded half-up once from its raw values); the points that a
  return depends on the rent lasting are the difference of the two shown returns.

Labels: every return, k and range is E (from the check outputs); the groups, the pairs and the stances are I.
Reads: supply/power_street/inputs/book_inputs.json; supply/power_street/out/{nvda,avgo,vrt,turbine,ipp}_check.json;
supply/dram/out/street_check.json; supply/rent/out/rent_balance.json (world weights and the rent by world).
Writes: supply/power_street/out/book_check.json and supply/power_street/out/book_check.md.
Run from ai-power-vs-chips/:  python3 -I supply/power_street/book_check.py
"""
import itertools
import json
import os
from datetime import date
from decimal import Decimal, ROUND_HALF_UP
import os as _os, sys as _sys  # noqa: E401  WP109: one rounding rule for every script
_sys.path.insert(0, _os.path.join(_os.path.dirname(_os.path.abspath(__file__)), "..", "..", "lib"))
from hround import hq, hround  # noqa: E402  (lib/hround.py: round half-up on a tie, as the doc does)

ROOT = os.getcwd()


def J(p):
    with open(os.path.join(ROOT, p), encoding="utf-8") as f:
        return json.load(f)


def r(x, n=3):
    return float(hq(Decimal(repr(float(x))), Decimal(1).scaleb(-n)))


def pct1(x):
    """A shown return (already rounded once by its check) as text with one decimal."""
    return "%.1f%%" % x


IN = J("supply/power_street/inputs/book_inputs.json")
VRT_IN = J("supply/power_street/inputs/vrt_street.json")      # WP150: for the label of Vertiv's price
H = IN["hurdle"]


def near_h(v, h):
    """WP150: is a stored return within near_hurdle of a hurdle? Both ends are included and the test is in exact decimals
    of the stored 4-decimal values. (A float test called 0.0995 not near 0.10 at near_hurdle 0.0005, because 0.10 - 0.0995
    is 0.0005000000000000004 in binary floats: the result at the edge was an accident.)"""
    return abs(Decimal(str(v)) - Decimal(str(h))) <= Decimal(str(IN["near_hurdle"]))


AS_OF = date.fromisoformat(IN["as_of"])
RB = J("supply/rent/out/rent_balance.json")
WORLDS = list(RB["worlds"]["worlds"])
P_WORLD = {w: RB["worlds"]["worlds"][w]["p_world"] for w in WORLDS}
WNAME = {w: RB["worlds"]["worlds"][w]["name"] for w in WORLDS}
CHK = {k: J("supply/power_street/out/%s_check.json" % k) for k in ("nvda", "avgo", "vrt", "turbine", "ipp")}
MEM = J("supply/dram/out/street_check.json")
checks = {}


def world_flat(link):
    """Spread of the rent model's P50 rent across the four worlds, by year: max / min - 1."""
    bl = RB["worlds"]["by_link"][link]
    return {y: v["max_b"] / v["min_b"] - 1 for y, v in bl.items()}


def read_money(cid):
    d, D = CHK[cid], CHK[cid]["display"]
    P = d["paths"]
    return {
        "price": d["company"]["price"], "price_date": d["company"]["price_date"], "price_label": "F2", "currency": "$",
        "k0": P["money"]["irr_k0"], "kept": P["money"]["irr_k1"],
        "k0_pct": D["irr_pct"]["money"]["k0"], "kept_pct": D["irr_pct"]["money"]["k1"], "kept_k": 1.0,
        "range": [P["money_p10"]["irr_k0"], P["money_p90"]["irr_k0"]],
        "range_pct": [D["irr_pct"]["money_p10"]["k0"], D["irr_pct"]["money_p90"]["k0"]],
        "range_basis": "our money path P10 to P90, k = 0",
        "worlds": {w: {"k0": d["worlds_irr"][w]["irr_k0"], "kept": d["worlds_irr"][w]["irr_k1"]} for w in WORLDS},
        "worlds_pct": {w: {"k0": D["irr_pct"]["w_" + w]["k0"], "kept": D["irr_pct"]["w_" + w]["k1"]} for w in WORLDS},
        "world_p_check": {w: d["worlds_irr"][w]["p_world"] for w in WORLDS},
        "weighted": {"k0": d["worlds_weighted_irr"]["irr_k0"], "kept": d["worlds_weighted_irr"]["irr_k1"]},
        "weighted_pct": {"k0": D["worlds_weighted_irr_pct"]["k0"], "kept": D["worlds_weighted_irr_pct"]["k1"]},
        "world_basis": "the check's four worlds",
        "k_hurdle": P["money"]["k_at_hurdle"], "k_hurdle_disp": D["k_at_10pct"]["money"], "k_scale": "the 2030 rent",
        "company": {"k0": P["outlook"]["irr_k0"], "kept": P["outlook"]["irr_k1"]},
        "company_pct": {"k0": D["irr_pct"]["outlook"]["k0"], "kept": D["irr_pct"]["outlook"]["k1"]},
        "company_basis": "the company's own outlook",
    }


def read_vrt():
    d, D = CHK["vrt"], CHK["vrt"]["display"]
    P = d["paths"]
    grp = d["rent_model"]["world_groups"]
    of = {w: g for g, ws in grp.items() for w in ws}
    checks["vrt_world_groups_cover_the_four_worlds_with_their_weights"] = (
        set(of) == set(WORLDS) and all(abs(d["rent_model"]["world_prob"][g] - sum(P_WORLD[w] for w in ws)) < 1e-9 for g, ws in grp.items()))
    return {
        "price": d["company"]["price"], "price_date": d["company"]["price_date"],
        "price_label": VRT_IN["company"]["price"]["label"], "currency": "$",     # WP150: the input's label (was a typed E)
        "k0": P["lead"]["irr_k0"], "kept": P["lead"]["irr_k1"],
        "k0_pct": D["irr_pct"]["lead"]["k0"], "kept_pct": D["irr_pct"]["lead"]["k1"], "kept_k": 1.0,
        "range": [P["lead_ai_p10"]["irr_k0"], P["lead_ai_p90"]["irr_k0"]],
        "range_pct": [D["irr_pct"]["lead_ai_p10"]["k0"], D["irr_pct"]["lead_ai_p90"]["k0"]],
        "range_basis": "the link's AI share 45% to 75%, k = 0",
        "worlds": {w: {"k0": P[of[w]]["irr_k0"], "kept": P[of[w]]["irr_k1"]} for w in WORLDS},
        "worlds_pct": {w: {"k0": D["irr_pct"][of[w]]["k0"], "kept": D["irr_pct"][of[w]]["k1"]} for w in WORLDS},
        "world_p_check": dict(P_WORLD),
        "weighted": {"k0": d["worlds_weighted_irr"]["irr_k0"], "kept": d["worlds_weighted_irr"]["irr_k1"]},
        "weighted_pct": {"k0": D["worlds_weighted_irr_pct"]["k0"], "kept": D["worlds_weighted_irr_pct"]["k1"]},
        "world_basis": "power arrives / power is slow (both money worlds in each)",
        "k_hurdle": P["lead"]["k_at_hurdle"], "k_hurdle_disp": D["k_at_10pct"]["lead"], "k_scale": "the 2030 excess margin",
        "company": {"k0": P["frame_end"]["irr_k0"], "kept": P["frame_end"]["irr_k1"]},
        "company_pct": {"k0": D["irr_pct"]["frame_end"]["k0"], "kept": D["irr_pct"]["frame_end"]["k1"]},
        "company_basis": "Vertiv's frame, end point ($26.5B of 2030 sales at 27%)",
    }


def flat_worlds(k0, kept, k0_pct, kept_pct):
    return ({w: {"k0": k0, "kept": kept} for w in WORLDS}, {w: {"k0": k0_pct, "kept": kept_pct} for w in WORLDS})


def read_turbine(co, nm):
    d, D = CHK["turbine"], CHK["turbine"]["display"][co]
    res = d[co]
    irr, ip = res["irr"], D["irr_pct"]
    w, wp = flat_worlds(irr["ours_p50"]["k0"], irr["ours_p50"]["k1"], ip["ours_p50"]["k0"], ip["ours_p50"]["k1"])
    return {
        "price": res["cases"]["ours_p50"]["price"], "price_date": nm["price_date"], "price_label": nm["price_label"],
        "currency": "$" if co == "gev" else "EUR ",
        "k0": irr["ours_p50"]["k0"], "kept": irr["ours_p50"]["k1"],
        "k0_pct": ip["ours_p50"]["k0"], "kept_pct": ip["ours_p50"]["k1"], "kept_k": 1.0,
        "range": [irr["ours_p10"]["k0"], irr["ours_p90"]["k0"]], "range_pct": [ip["ours_p10"]["k0"], ip["ours_p90"]["k0"]],
        "range_basis": "our turbine path P10 to P90, k = 0",
        "worlds": w, "worlds_pct": wp, "world_p_check": dict(P_WORLD),
        "weighted": {"k0": irr["ours_p50"]["k0"], "kept": irr["ours_p50"]["k1"]},
        "weighted_pct": {"k0": ip["ours_p50"]["k0"], "kept": ip["ours_p50"]["k1"]},
        "world_basis": "the same in all four worlds (the rent model's turbine rent)",
        "k_hurdle": res["k_at_10pct"]["ours_p50"], "k_hurdle_disp": D["k_at_10pct"]["ours_p50"], "k_scale": "the 2030 rent",
        "company": {"k0": irr["company"]["k0"], "kept": irr["company"]["k1"]},
        "company_pct": {"k0": ip["company"]["k0"], "kept": ip["company"]["k1"]},
        "company_basis": "the company's own margins",
    }


def read_ipp(co):
    d = CHK["ipp"]
    c, D = d["companies"][co], d["display"]["companies"][co]
    irr, ip = c["irr"], D["irr_pct"]
    kept_k = d["paths"]["ours_p50"]["k"]
    w, wp = flat_worlds(irr["k0"], irr["ours_p50"], ip["k0"], ip["ours_p50"])
    return {
        "price": c["price"], "price_date": c["price_date"], "price_label": "F2", "currency": "$",
        "k0": irr["k0"], "kept": irr["ours_p50"], "k0_pct": ip["k0"], "kept_pct": ip["ours_p50"], "kept_k": kept_k,
        "range": [irr["k0"], irr["k0"]], "range_pct": [ip["k0"], ip["k0"]],
        "range_basis": "none at k = 0: the collar locks the rent to May 2030 (after it, our P10-P90 is k = 0.5-1.5)",
        "kept_range_pct": [ip["ours_p10"], ip["ours_p90"]],
        "worlds": w, "worlds_pct": wp, "world_p_check": dict(P_WORLD),
        "weighted": {"k0": irr["k0"], "kept": irr["ours_p50"]}, "weighted_pct": {"k0": ip["k0"], "kept": ip["ours_p50"]},
        "world_basis": "the same in all four worlds (the rent model's capacity rent)",
        "k_hurdle": c["k_at_hurdle"], "k_hurdle_disp": D["k_at_10pct"], "k_scale": "the rent at the cap (our P50 keeps 0.9)",
        "k_reading": c["k_reading"],
        "stake_ai_pct": D["stake_ai_pct"], "stake_pct": D["stake_pct"],
        "company": None, "company_pct": None, "company_basis": "the check is on the company's own cash-flow guides",
    }


def read_memory(nm):
    B = MEM["fiscal_2029_2030"]["buyer_return_at_price"]
    D = B["display_pct"]
    bc, bw = B["by_case"], B["by_world"]
    return {
        "price": B["price"], "price_date": nm["price_date"], "price_label": nm["price_label"], "currency": "$",
        "k0": bc["base"]["normal"], "kept": bc["base"]["hold"],
        "k0_pct": D["by_case"]["base"]["normal"], "kept_pct": D["by_case"]["base"]["hold"], "kept_k": 1.0,
        "range": [bc["bear"]["normal"], bc["makers"]["normal"]],
        "range_pct": [D["by_case"]["bear"]["normal"], D["by_case"]["makers"]["normal"]],
        "range_basis": "the bear case to the makers' case, k = 0 (cases, not quantiles)",
        "worlds": {w: {"k0": bw[w]["normal"], "kept": bw[w]["hold"]} for w in WORLDS},
        "worlds_pct": {w: {"k0": D["by_world"][w]["normal"], "kept": D["by_world"][w]["hold"]} for w in WORLDS},
        "world_p_check": {w: bw[w]["p_world"] for w in WORLDS},
        "weighted": {"k0": B["worlds_weighted"]["normal"]["weighted_mean"], "kept": B["worlds_weighted"]["hold"]["weighted_mean"]},
        "weighted_pct": {"k0": D["worlds_weighted"]["normal"]["weighted_mean"], "kept": D["worlds_weighted"]["hold"]["weighted_mean"]},
        "weighted_value_pct": {"k0": D["worlds_weighted"]["normal"]["of_weighted_value"], "kept": D["worlds_weighted"]["hold"]["of_weighted_value"]},
        "world_basis": "the rent model's memory case in each world",
        "k_hurdle": B["k_at_10pct"]["base"], "k_hurdle_disp": D["k_at_10pct"]["base"], "k_scale": "the FY2030 rent (EPS above normal)",
        "company": None, "company_pct": None, "company_basis": "no company view of FY2030 in hand",
    }


def levels_of(nm):
    """WP78: entry levels from the check: the value per share at the 10% hurdle with no rent after the path (k = 0) on our
    P50, by world and probability-weighted, and with the rent kept. raw: 4 places from the check's JSON; shown: the check's
    display values (rounded half-up once from its raw values)."""
    c = nm["check"]
    if c in ("nvda", "avgo", "vrt"):
        d = CHK[c]
        lr, ds = d["levels_at_hurdle"], d["display"]
        p50 = "lead" if c == "vrt" else "money"
        if c == "vrt":
            of = {w: g for g, ws in d["rent_model"]["world_groups"].items() for w in ws}
        else:
            of = {w: "w_" + w for w in WORLDS}
        raw = {"k0": lr["per_share"][p50]["k0"], "kept": lr["per_share"][p50]["k1"],
               "worlds_k0": {w: lr["per_share"][of[w]]["k0"] for w in WORLDS}, "weighted_k0": lr["worlds_weighted"]["k0"]}
        shown = {"k0": ds["levels"][p50]["k0"], "kept": ds["levels"][p50]["k1"],
                 "worlds_k0": {w: ds["levels"][of[w]]["k0"] for w in WORLDS}, "weighted_k0": ds["levels_worlds_weighted"]["k0"]}
    elif c == "turbine":
        lr = CHK["turbine"][nm["co"]]["levels_at_hurdle"]["ours_p50"]
        ds = CHK["turbine"]["display"][nm["co"]]["levels"]["ours_p50"]
        raw = {"k0": lr["k0"], "kept": lr["k1"], "worlds_k0": {w: lr["k0"] for w in WORLDS}, "weighted_k0": lr["k0"]}
        shown = {"k0": ds["k0"], "kept": ds["k1"], "worlds_k0": {w: ds["k0"] for w in WORLDS}, "weighted_k0": ds["k0"]}
    elif c == "ipp":
        lr = CHK["ipp"]["levels_at_hurdle"]["per_share"][nm["co"]]
        ds = CHK["ipp"]["display"]["companies"][nm["co"]]["levels"]
        raw = {"k0": lr["k0"], "kept": lr["ours_p50"], "worlds_k0": {w: lr["k0"] for w in WORLDS}, "weighted_k0": lr["k0"]}
        shown = {"k0": ds["k0"], "kept": ds["ours_p50"], "worlds_k0": {w: ds["k0"] for w in WORLDS}, "weighted_k0": ds["k0"]}
    else:
        lv = MEM["fiscal_2029_2030"]["buyer_return_at_price"]["levels_at_hurdle"]
        ds = lv["display"]
        raw = {"k0": lv["by_case"]["base"]["normal"], "kept": lv["by_case"]["base"]["hold"],
               "worlds_k0": {w: lv["by_world"][w]["normal"] for w in WORLDS}, "weighted_k0": lv["worlds_weighted"]["normal"]}
        shown = {"k0": ds["by_case"]["base"]["normal"], "kept": ds["by_case"]["base"]["hold"],
                 "worlds_k0": {w: ds["by_world"][w]["normal"] for w in WORLDS}, "weighted_k0": ds["worlds_weighted"]["normal"]}
    raw["worst_k0"] = min(raw["worlds_k0"].values())
    raw["worst_world"] = min(WORLDS, key=lambda w: raw["worlds_k0"][w])
    shown["worst_k0"] = min(shown["worlds_k0"].values())      # half-up rounding keeps the order, so this is the worst level shown
    return {"lv": raw, "lv_disp": shown}


ROWS = {}
for nm in IN["names"]:
    if nm["check"] in ("nvda", "avgo"):
        x = read_money(nm["check"])
    elif nm["check"] == "vrt":
        x = read_vrt()
    elif nm["check"] == "turbine":
        x = read_turbine(nm["co"], nm)
    elif nm["check"] == "ipp":
        x = read_ipp(nm["co"])
    else:
        x = read_memory(nm)
    x.update({k: nm[k] for k in ("ticker", "name", "side", "layer", "rent_link", "construction", "hurt_most", "next_test", "next_test_when",
                                 "next_test_month", "stance", "section", "stance_short", "test_short")})
    if "price_note" in nm:
        x["price_note"] = nm["price_note"]
    x.update(levels_of(nm))
    ROWS[nm["id"]] = x

# ------------------------------------------------------------------ groups, worlds, pairs
GROUPS = [("clears", "Clears 10% with no rent after the path"),
          ("only_if_rent_lasts", "Clears 10% only if the rent lasts"),
          ("does_not_clear", "Does not clear 10% even if the rent is kept for good")]
for i, x in ROWS.items():
    x["group"] = "clears" if x["k0"] >= H else ("only_if_rent_lasts" if x["kept"] >= H else "does_not_clear")
    x["points_from_rent_lasting"] = r(x["kept_pct"] - x["k0_pct"], 1)
    wk = {w: x["worlds"][w]["k0"] for w in WORLDS}
    x["worst_world"] = min(wk, key=wk.get)
    x["best_world"] = max(wk, key=wk.get)
    if wk[x["worst_world"]] == wk[x["best_world"]]:
        x["worst_label"] = x["best_label"] = "the same in all four"
    elif i == "vrt":
        x["worst_label"], x["best_label"] = "power is slow", "power arrives"
    else:
        x["worst_label"], x["best_label"] = WNAME[x["worst_world"]], WNAME[x["best_world"]]
    x["world_spread_k0_pct"] = r(x["worlds_pct"][x["best_world"]]["k0"] - x["worlds_pct"][x["worst_world"]]["k0"], 1)
    x["price_age_days"] = (AS_OF - date.fromisoformat(x["price_date"])).days
    x["price_stale"] = x["price_age_days"] > IN["stale_days"]
    x["on_the_line"] = near_h(x["k0"], H) or near_h(x["kept"], H)
ORDER = sorted(ROWS, key=lambda i: ([g for g, _ in GROUPS].index(ROWS[i]["group"]), -ROWS[i]["k0"], -ROWS[i]["kept"]))
for n, i in enumerate(ORDER, 1):
    ROWS[i]["rank"] = n
# WP78: entry levels against the price. The move to a level is level / price - 1, from the raw levels, rounded half-up once.
LV_KEYS = ("k0", "kept", "weighted_k0", "worst_k0")
for i, x in ROWS.items():
    lv, pr = x["lv"], x["price"]
    x["level_group"] = "clears" if pr <= lv["k0"] else ("only_if_rent_lasts" if pr <= lv["kept"] else "does_not_clear")
    x["move_pct"] = {k: r(100 * (lv[k] / pr - 1), 0) for k in LV_KEYS}
# WP79: the hurdle band. Each check's value per share on our P50 at hurdles of 8-12% a year, k = 0 and kept. The group
# at hurdle h follows from the two returns and must match the group from the levels at h.
HB = IN["hurdle_band"]
HB_KEYS = ["%.2f" % h for h in HB]
HB_10 = "%.2f" % H
HB_INNER = [hk for hk, h in zip(HB_KEYS, HB) if IN["hurdle_band_inner"][0] - 1e-9 <= h <= IN["hurdle_band_inner"][1] + 1e-9]
GROUP_SHORT = {"clears": "clears", "only_if_rent_lasts": "needs rent", "does_not_clear": "misses"}


def band_of(nm):
    """WP79: the levels at each hurdle of the band, k = 0 and kept: raw (4 places in each check's JSON) and shown (each
    check's display values, rounded half-up once from its raw values)."""
    c = nm["check"]
    if c in ("nvda", "avgo", "vrt"):
        d, ds, kk = CHK[c]["levels_by_hurdle"]["per_share"], CHK[c]["display"]["levels_by_hurdle"], "k1"
    elif c == "turbine":
        d, ds, kk = CHK["turbine"][nm["co"]]["levels_by_hurdle"], CHK["turbine"]["display"][nm["co"]]["levels_by_hurdle"], "k1"
    elif c == "ipp":
        d = CHK["ipp"]["levels_by_hurdle"]["per_share"][nm["co"]]
        ds, kk = CHK["ipp"]["display"]["companies"][nm["co"]]["levels_by_hurdle"], "ours_p50"
    else:
        lb = MEM["fiscal_2029_2030"]["buyer_return_at_price"]["levels_by_hurdle"]
        d = {h: {"k0": v["normal"], "kept": v["hold"]} for h, v in lb["base"].items()}
        ds = {h: {"k0": v["normal"], "kept": v["hold"]} for h, v in lb["display"].items()}
        kk = "kept"
    return ({h: {"k0": d[h]["k0"], "kept": d[h][kk]} for h in HB_KEYS},
            {h: {"k0": ds[h]["k0"], "kept": ds[h][kk]} for h in HB_KEYS})


def group_at(k0, kept, h):
    return "clears" if k0 >= h else ("only_if_rent_lasts" if kept >= h else "does_not_clear")


NM_BY_ID = {nm["id"]: nm for nm in IN["names"]}
for i, x in ROWS.items():
    x["hb"], x["hb_disp"] = band_of(NM_BY_ID[i])
    x["hb_group"] = {hk: group_at(x["k0"], x["kept"], h) for hk, h in zip(HB_KEYS, HB)}
    x["hb_group_levels"] = {hk: ("clears" if x["price"] <= x["hb"][hk]["k0"] else
                                 ("only_if_rent_lasts" if x["price"] <= x["hb"][hk]["kept"] else "does_not_clear")) for hk in HB_KEYS}
    x["hb_holds"] = len(set(x["hb_group"].values())) == 1
    x["hb_holds_inner"] = len({x["hb_group"][hk] for hk in HB_INNER}) == 1
    x["hb_level_change_pct"] = {k: [r(100 * (x["hb"][HB_KEYS[0]][k] / x["hb"][HB_10][k] - 1), 0),
                                    r(100 * (x["hb"][HB_KEYS[-1]][k] / x["hb"][HB_10][k] - 1), 0)] for k in ("k0", "kept")}
    x["hb_move_pct"] = {hk: {k: r(100 * (x["hb"][hk][k] / x["price"] - 1), 0) for k in ("k0", "kept")} for hk in HB_KEYS}
HB_COUNTS = {hk: {g: sum(1 for x in ROWS.values() if x["hb_group"][hk] == g) for g, _ in GROUPS} for hk in HB_KEYS}
HB_ON_A_LINE = [[i, hk, k] for i, x in ROWS.items() for hk, h in zip(HB_KEYS, HB) for k in ("k0", "kept")
                if near_h(x[k], h)]
# WP150: the names with a deciding return on the 10% hurdle, as [name, return]: a flag on the state of the prices, not a test
ON_THE_HURDLE = [[i, k] for i, x in ROWS.items() for k in ("k0", "kept") if near_h(x[k], H)]


def beats(a, b):
    """a beats b in every world at k = 0 and kept: the smallest gap (shown values), or None."""
    A, B = ROWS[a], ROWS[b]
    if not all(A["worlds"][w][k] > B["worlds"][w][k] for w in WORLDS for k in ("k0", "kept")):
        return None
    return {k: r(min(A["worlds_pct"][w][k] - B["worlds_pct"][w][k] for w in WORLDS), 1) for k in ("k0", "kept")} | {
        "max_k0": r(max(A["worlds_pct"][w]["k0"] - B["worlds_pct"][w]["k0"] for w in WORLDS), 1)}


PAIRS = []
for a, b in itertools.permutations(ROWS, 2):
    g = beats(a, b)
    if g is None:
        continue
    A, B = ROWS[a], ROWS[b]
    p = {"long": a, "short": b, "same_side": A["side"] == B["side"], "same_layer": A["layer"] == B["layer"],
         "same_link": A["rent_link"] == B["rent_link"],
         "min_gap_pct": {"k0": g["k0"], "kept": g["kept"]}, "max_gap_k0_pct": g["max_k0"]}
    if A["company"] and B["company"]:
        p["company_views_pct"] = {k: r(A["company_pct"][k] - B["company_pct"][k], 1) for k in ("k0", "kept")}
        p["cross_case_pct"] = {k: r(A[k + "_pct"] - B["company_pct"][k], 1) for k in ("k0", "kept")}
        p["holds_on_company_views"] = all(A["company"][k] > B["company"][k] for k in ("k0", "kept"))
        p["fails_on_cross_case"] = any(B["company"][k] > A[k] for k in ("k0", "kept"))
    PAIRS.append(p)
KEY_PAIRS = [("nvda", "avgo"), ("sie", "gev"), ("vst", "ceg"), ("tln", "ceg"), ("nvda", "vrt"), ("avgo", "vrt")]


def why_not(a, b):
    """A key pair that does not hold in every world (WP148): the worlds and cases where a does not beat b, and the
    smallest and largest gap by case (shown values, as beats() gives them)."""
    A, B = ROWS[a], ROWS[b]
    gaps = {k: [A["worlds_pct"][w][k] - B["worlds_pct"][w][k] for w in WORLDS] for k in ("k0", "kept")}
    return {"fails_in": [[w, k] for w in WORLDS for k in ("k0", "kept") if not A["worlds"][w][k] > B["worlds"][w][k]],
            "holds_in_every_world_by_case": {k: all(A["worlds"][w][k] > B["worlds"][w][k] for w in WORLDS) for k in ("k0", "kept")},
            "gap_pct": {k: {"min": r(min(gaps[k]), 1), "max": r(max(gaps[k]), 1)} for k in ("k0", "kept")}}


key_pairs = []
for a, b in KEY_PAIRS:
    p = next((q for q in PAIRS if q["long"] == a and q["short"] == b), None)
    key_pairs.append({"long": a, "short": b, "holds_in_every_world": p is not None, "pair": p,
                      "not_in_every_world": None if p is not None else why_not(a, b)})

# ------------------------------------------------------------------ checks
checks["every_name_read"] = len(ROWS) == len(IN["names"]) and len({x["ticker"] for x in ROWS.values()}) == len(ROWS)
checks["kept_above_k0_for_every_name"] = all(x["kept"] > x["k0"] for x in ROWS.values())
checks["kept_above_k0_in_every_world"] = all(x["worlds"][w]["kept"] > x["worlds"][w]["k0"] for x in ROWS.values() for w in WORLDS)


def k_side_ok(x):
    k, kk = x["k_hurdle"], x["kept_k"]
    return {"clears": k <= 0, "only_if_rent_lasts": 0 < k <= kk, "does_not_clear": k > kk}[x["group"]]


checks["group_agrees_with_k_at_the_hurdle"] = all(k_side_ok(x) for x in ROWS.values())
checks["shown_returns_match_the_raw_values"] = all(
    abs(x[k + "_pct"] - 100 * x[k]) <= 0.051 for x in ROWS.values() for k in ("k0", "kept")) and all(
    abs(x["worlds_pct"][w][k] - 100 * x["worlds"][w][k]) <= 0.051 for x in ROWS.values() for w in WORLDS for k in ("k0", "kept"))
checks["world_weights_sum_to_one_and_match_the_checks"] = abs(sum(P_WORLD.values()) - 1) < 1e-9 and all(
    abs(x["world_p_check"][w] - P_WORLD[w]) < 1e-9 for x in ROWS.values() for w in WORLDS)
checks["weighted_mean_inside_the_world_range"] = all(
    min(x["worlds"][w][k] for w in WORLDS) - 1e-4 <= x["weighted"][k] <= max(x["worlds"][w][k] for w in WORLDS) + 1e-4
    for x in ROWS.values() for k in ("k0", "kept"))
FLAT = {link: world_flat(link) for link in sorted({x["rent_link"] for x in ROWS.values() if "same in all four" in x["world_basis"]})}
checks["world_flat_links_are_flat_in_the_rent_model"] = all(v <= IN["world_flat_tolerance"] for d in FLAT.values() for v in d.values())
# WP150: the state of the prices is not a test (it was: 'no deciding return on the hurdle'). The test is that the two
# lists of returns on the 10% hurdle agree: the names flagged here and the band's list at 10%
checks["wp150_names_on_the_hurdle_agree_with_the_band_list"] = (
    sorted(i for i, x in ROWS.items() if x["on_the_line"]) == sorted({i for i, _ in ON_THE_HURDLE})
    and sorted(ON_THE_HURDLE) == sorted([i, k] for i, hk, k in HB_ON_A_LINE if hk == HB_10))
checks["next_tests_not_before_as_of"] = all(x["next_test_month"] >= IN["as_of"][:7] for x in ROWS.values())
checks["range_brackets_p50_at_k0"] = all(x["range"][0] - 1e-9 <= x["k0"] <= x["range"][1] + 1e-9 for x in ROWS.values())
checks["pairs_are_strict_in_every_world"] = all(p["min_gap_pct"]["k0"] >= 0 and p["min_gap_pct"]["kept"] >= 0 for p in PAIRS)
checks["wp78_groups_from_the_levels_match_the_returns"] = all(x["level_group"] == x["group"] for x in ROWS.values())
checks["wp78_lowest_level_in_the_worst_return_world"] = all(
    x["lv"]["worlds_k0"][x["lv"]["worst_world"]] == x["lv"]["worlds_k0"][x["worst_world"]] for x in ROWS.values())
checks["wp78_kept_level_above_the_k0_level"] = all(x["lv"]["kept"] > x["lv"]["k0"] for x in ROWS.values())
checks["wp78_weighted_level_inside_the_world_range"] = all(
    min(x["lv"]["worlds_k0"].values()) - 1e-3 <= x["lv"]["weighted_k0"] <= max(x["lv"]["worlds_k0"].values()) + 1e-3 for x in ROWS.values())
checks["wp78_shown_levels_match_the_raw"] = all(abs(x["lv_disp"][k] - x["lv"][k]) <= 0.5 + 1e-6 for x in ROWS.values() for k in LV_KEYS)
checks["wp79_band_groups_from_the_levels_match_the_returns"] = all(x["hb_group_levels"] == x["hb_group"] for x in ROWS.values())
checks["wp79_band_at_the_hurdle_gives_the_entry_levels_and_groups"] = HB_10 in HB_KEYS and all(
    abs(x["hb"][HB_10][k] - x["lv"][k]) < 1.5e-4 for x in ROWS.values() for k in ("k0", "kept")) and all(
    x["hb_group"][HB_10] == x["group"] for x in ROWS.values())
checks["wp79_band_levels_fall_as_the_hurdle_rises"] = all(
    x["hb"][a][k] > x["hb"][b][k] for x in ROWS.values() for a, b in zip(HB_KEYS, HB_KEYS[1:]) for k in ("k0", "kept"))
checks["wp79_band_moves_at_the_hurdle_equal_the_entry_level_moves"] = all(
    x["hb_move_pct"][HB_10][k] == x["move_pct"][k] for x in ROWS.values() for k in ("k0", "kept"))
checks["wp79_band_kept_level_above_the_k0_level"] = all(x["hb"][hk]["kept"] > x["hb"][hk]["k0"] for x in ROWS.values() for hk in HB_KEYS)
checks["wp79_band_shown_levels_match_the_raw"] = all(
    abs(x["hb_disp"][hk][k] - x["hb"][hk][k]) <= 0.5 + 1e-6 for x in ROWS.values() for hk in HB_KEYS for k in ("k0", "kept"))
checks["wp79_inner_band_inside_the_band_and_a_name_that_holds_holds_inside"] = (
    set(HB_INNER) <= set(HB_KEYS) and HB_10 in HB_INNER and all(x["hb_holds_inner"] for x in ROWS.values() if x["hb_holds"]))
failed = [k for k, v in checks.items() if not v]

# ------------------------------------------------------------------ outputs
group_of = {g: [i for i in ORDER if ROWS[i]["group"] == g] for g, _ in GROUPS}
stale = [i for i in ORDER if ROWS[i]["price_stale"]]
side_worlds = {}
for side in ("chips", "power"):
    ids = [i for i in ORDER if ROWS[i]["side"] == side]
    side_worlds[side] = {w: r(sum(ROWS[i]["worlds_pct"][w]["k0"] for i in ids) / len(ids), 1) for w in WORLDS}
worst_world_count = {w: sum(1 for i in ROWS if ROWS[i]["worst_world"] == w and ROWS[i]["world_spread_k0_pct"] > 0) for w in WORLDS}

KEEP = ("rank", "ticker", "name", "side", "layer", "rent_link", "group", "price", "currency", "price_date", "price_label", "price_age_days",
        "price_stale", "k0", "kept", "kept_k", "range", "range_basis", "worlds", "weighted", "world_basis", "worst_world", "worst_label", "best_world", "best_label",
        "k_hurdle", "k_scale", "company", "company_basis", "construction", "hurt_most", "next_test", "next_test_when", "next_test_month",
        "stance", "section", "on_the_line", "stance_short", "test_short", "lv", "level_group", "move_pct",
        "hb", "hb_group", "hb_holds", "hb_holds_inner", "hb_level_change_pct", "hb_move_pct")
OUT = {
    "_about": "WP77 (2026-12-19): one view across the ten names of the market checks: the buyer's return a year at today's price on "
              "our map, k = 0 and kept, against a 10% hurdle; by world; pairs that hold in every world. WP78 adds the entry levels "
              "(lv: the value per share at the hurdle; move_pct: the price move to each level). WP79 adds the hurdle band (hb: the "
              "levels at 8-12%; hb_group: the group at each hurdle). See book_check.py. "
              "Returns E (from the check outputs); groups, pairs and stances I.",
    "as_of": IN["as_of"], "hurdle": H, "hurdle_basis": IN["hurdle_basis"],
    "world_weights": P_WORLD, "world_names": WNAME,
    "names": {i: {k: ROWS[i][k] for k in KEEP if k in ROWS[i]} for i in ORDER},
    "groups": {g: {"text": t, "names": group_of[g]} for g, t in GROUPS},
    "pairs_every_world": PAIRS, "key_pairs": key_pairs,
    "world_flat_links": {link: {y: r(v, 4) for y, v in d.items()} for link, d in FLAT.items()},
    "stale_prices": stale,
    "hurdle_band": {"_about": "WP79: the groups at hurdles of 8-12% a year from the two returns (checked against the levels at "
                              "each hurdle); holds: the group is the same at every hurdle of the band; holds_inner: the same "
                              "at 9-11%. Groups I; levels E.",
                    "hurdles": HB, "inner": IN["hurdle_band_inner"], "basis": IN["hurdle_band_basis"],
                    "counts": HB_COUNTS, "holds": [i for i in ORDER if ROWS[i]["hb_holds"]],
                    "moves": [i for i in ORDER if not ROWS[i]["hb_holds"]],
                    "holds_inner": [i for i in ORDER if ROWS[i]["hb_holds_inner"]], "on_a_line": HB_ON_A_LINE},
    "display": {
        "_about": "The numbers the doc and the summary report show: each check's display values (rounded half-up once from its raw "
                  "values); points and gaps are differences of the shown values.",
        "rows": [{"id": i, "rank": ROWS[i]["rank"], "ticker": ROWS[i]["ticker"], "name": ROWS[i]["name"], "group": ROWS[i]["group"],
                  "price": ROWS[i]["price"], "currency": ROWS[i]["currency"], "price_date": ROWS[i]["price_date"],
                  "price_stale": ROWS[i]["price_stale"],
                  "k0_pct": ROWS[i]["k0_pct"], "kept_pct": ROWS[i]["kept_pct"], "points_from_rent_lasting": ROWS[i]["points_from_rent_lasting"],
                  "range_pct": ROWS[i]["range_pct"], "weighted_pct": ROWS[i]["weighted_pct"],
                  "worst_world": ROWS[i]["worst_world"], "worst_label": ROWS[i]["worst_label"],
                  "worst_pct": ROWS[i]["worlds_pct"][ROWS[i]["worst_world"]],
                  "best_world": ROWS[i]["best_world"], "best_label": ROWS[i]["best_label"],
                  "best_pct": ROWS[i]["worlds_pct"][ROWS[i]["best_world"]],
                  "range_locked": ROWS[i]["range"][0] == ROWS[i]["range"][1],
                  "world_spread_k0_pct": ROWS[i]["world_spread_k0_pct"], "worlds_pct": ROWS[i]["worlds_pct"],
                  "k_hurdle": ROWS[i]["k_hurdle_disp"], "k_scale": ROWS[i]["k_scale"],
                  "company_pct": ROWS[i]["company_pct"], "next_test_when": ROWS[i]["next_test_when"],
                  "levels": ROWS[i]["lv_disp"], "move_pct": ROWS[i]["move_pct"],
                  "band_levels": ROWS[i]["hb_disp"], "band_groups": ROWS[i]["hb_group"], "band_holds": ROWS[i]["hb_holds"],
                  "band_holds_inner": ROWS[i]["hb_holds_inner"], "band_level_change_pct": ROWS[i]["hb_level_change_pct"],
                  "band_move_pct": ROWS[i]["hb_move_pct"]}
                 | ({"kept_range_pct": ROWS[i]["kept_range_pct"]} if "kept_range_pct" in ROWS[i] else {})
                 | ({"stake_ai_pct": ROWS[i]["stake_ai_pct"]} if "stake_ai_pct" in ROWS[i] else {})
                 | ({"weighted_value_pct": ROWS[i]["weighted_value_pct"]} if "weighted_value_pct" in ROWS[i] else {})
                 for i in ORDER],
        "side_mean_k0_by_world_pct": side_worlds,
        "worst_world_count": worst_world_count,
        "band_counts": HB_COUNTS,
    },
    "on_the_hurdle": ON_THE_HURDLE, "checks": checks, "checks_failed": failed,
}
os.makedirs(os.path.join(ROOT, "supply/power_street/out"), exist_ok=True)
with open(os.path.join(ROOT, "supply/power_street/out/book_check.json"), "w", encoding="utf-8") as f:
    json.dump(OUT, f, indent=1, ensure_ascii=False)

# ------------------------------------------------------------------ markdown
def money(x):
    return "%s%s" % (x["currency"], ("%.2f" % x["price"]))


L = ["# One view across the checked names: the buyer's return at today's price on our map (as of %s)" % IN["as_of"], "",
     "Reads the six market-check outputs (supply/power_street/out/*_check.json and supply/dram/out/street_check.json). Returns are E, "
     "each check's display value (rounded half-up once from its raw value); the groups, pairs and stances are I. "
     "Source: supply/power_street/book_check.py.", "",
     "k = 0: no scarcity rent after our path. Kept: the last path year's rent kept for good (k = 1; for the plant owners k = 0.9, "
     "the rent model's 2030 P50, as their k is a share of the rent at the cap). Hurdle: %.0f%% for all ten names. %s" % (100 * H, IN["hurdle_basis"]), ""]
for g, t in GROUPS:
    L += ["## %s" % t, "", "| Rank | Name | Price (date) | Return, k = 0 / kept | Range at k = 0 | Worlds, weighted (worst), k = 0 | k for 10% | Next dated test |",
          "|---|---|---|---|---|---|---|---|"]
    for i in group_of[g]:
        x = ROWS[i]
        rng = ("none (locked to May 2030)" if x["range"][0] == x["range"][1]
               else "%s to %s" % (pct1(x["range_pct"][0]), pct1(x["range_pct"][1])))
        wst = ("%s (the same in all four)" % pct1(x["weighted_pct"]["k0"]) if x["worst_label"] == "the same in all four"
               else "%s (%s: %s)" % (pct1(x["weighted_pct"]["k0"]), x["worst_label"], pct1(x["worlds_pct"][x["worst_world"]]["k0"])))
        L.append("| %d | %s (%s) | %s (%s%s) | %s / %s | %s | %s | %.2f | %s |" % (
            x["rank"], x["name"], x["ticker"], money(x), x["price_date"], ", old" if x["price_stale"] else "",
            pct1(x["k0_pct"]), pct1(x["kept_pct"]), rng, wst, x["k_hurdle_disp"], x["next_test_when"]))
    L.append("")
L += ["## Entry levels at %.0f%% (WP78)" % (100 * H), "",
      "The value per share at the hurdle, from each check. At or below the buy level (k = 0, our P50) a buyer earns at least "
      "%.0f%% a year with no rent after our path; above the walk-away level (the rent kept) the buyer earns less than %.0f%% even "
      "if the rent is kept for good. The levels do not depend on the price. Move: the price change to reach the level, rounded "
      "once from the raw levels." % (100 * H, 100 * H), "",
      "| Name | Price | Buy level, k = 0: P50 (weighted; worst world) | Move to the buy level | Walk-away level, rent kept | Move to the walk-away level |",
      "|---|---|---|---|---|---|"]
for i in ORDER:
    x = ROWS[i]
    cu, sh = x["currency"], x["lv_disp"]
    L.append("| %s | %s | %s%s (%s%s; %s%s) | %+d%% | %s%s | %+d%% |" % (
        x["name"], money(x), cu, "{:,.0f}".format(sh["k0"]), cu, "{:,.0f}".format(sh["weighted_k0"]), cu, "{:,.0f}".format(sh["worst_k0"]),
        x["move_pct"]["k0"], cu, "{:,.0f}".format(sh["kept"]), x["move_pct"]["kept"]))
L += ["", "## The hurdle band (WP79)", "",
      "The groups and the levels at hurdles of %s a year. %s A name's group changes at its two returns: it clears with no "
      "rent up to its k = 0 return and clears only if the rent lasts up to its kept return. Holds: the same group at every "
      "hurdle of the band (in brackets: at 9-11%%). Level change: from 10%% to 8%% and to 12%%, from the raw levels." % (
          " / ".join("%.0f%%" % (100 * h) for h in HB), IN["hurdle_band_basis"]), "",
      "| Name | Price | Return, k = 0 / kept | Group at %s | Buy level at 8%% / 10%% / 12%% | Walk-away level at 8%% / 10%% / 12%% | "
      "Buy level change, 10%% to 8%% / 12%% | Holds (9-11%%) |" % " / ".join("%.0f%%" % (100 * h) for h in HB),
      "|---|---|---|---|---|---|---|---|"]
for i in ORDER:
    x = ROWS[i]
    cu, sh = x["currency"], x["hb_disp"]
    L.append("| %s | %s | %s / %s | %s | %s | %s | %+d%% / %+d%% | %s (%s) |" % (
        x["name"], money(x), pct1(x["k0_pct"]), pct1(x["kept_pct"]), " / ".join(GROUP_SHORT[x["hb_group"][hk]] for hk in HB_KEYS),
        " / ".join(cu + "{:,.0f}".format(sh[hk]["k0"]) for hk in (HB_KEYS[0], HB_10, HB_KEYS[-1])),
        " / ".join(cu + "{:,.0f}".format(sh[hk]["kept"]) for hk in (HB_KEYS[0], HB_10, HB_KEYS[-1])),
        x["hb_level_change_pct"]["k0"][0], x["hb_level_change_pct"]["k0"][1],
        "yes" if x["hb_holds"] else "no", "yes" if x["hb_holds_inner"] else "no"))
L += ["", "Names by group at each hurdle (clears / clears only if the rent lasts / does not clear): %s." % "; ".join(
    "%.0f%% %s" % (100 * h, "/".join(str(HB_COUNTS[hk][g]) for g, _ in GROUPS)) for hk, h in zip(HB_KEYS, HB)),
      "Hold their group across the band: %s. Across 9-11%%: %s. Returns within %.2f points of a hurdle of the band: %s." % (
          ", ".join(ROWS[i]["name"] for i in ORDER if ROWS[i]["hb_holds"]),
          ", ".join(ROWS[i]["name"] for i in ORDER if ROWS[i]["hb_holds_inner"]), 100 * IN["near_hurdle"],
          "; ".join("%s (%s, %s%%, against %.0f%%)" % (
              ROWS[i]["name"], {"k0": "no rent after the path", "kept": "rent kept"}[k],
              "{:.2f}".format(Decimal(str(ROWS[i][k])) * 100), 100 * float(hk)) for i, hk, k in HB_ON_A_LINE) if HB_ON_A_LINE else "none")]
L += ["", "## By world, k = 0", "", "| Name | " + " | ".join("%s (%.1f%%)" % (w, hround(100 * P_WORLD[w], 1)) for w in WORLDS) + " | Weighted | Basis |",
      "|---|" + "---|" * (len(WORLDS) + 2)]
for i in ORDER:
    x = ROWS[i]
    L.append("| %s | %s | %s | %s |" % (x["name"], " | ".join(pct1(x["worlds_pct"][w]["k0"]) for w in WORLDS), pct1(x["weighted_pct"]["k0"]),
                                       x["world_basis"]))
L += ["", "Mean of the chip-side names by world, k = 0: %s; power-side names: %s." % (
    ", ".join("%s %s" % (w, pct1(v)) for w, v in side_worlds["chips"].items()),
    ", ".join("%s %s" % (w, pct1(v)) for w, v in side_worlds["power"].items())),
      "Micron, the return on the probability-weighted value (not the mean of the returns): %s at k = 0, %s kept." % (
          pct1(ROWS["mu"]["weighted_value_pct"]["k0"]), pct1(ROWS["mu"]["weighted_value_pct"]["kept"])), "",
      "## Pairs that hold in every world (I)", "",
      "A beats B in all four worlds, at k = 0 and kept, within the same layer of the chain (all pairs across layers are in the JSON). "
      "Smallest gap by world (points), and the gap on the companies' own views where both have one.", "",
      "| Long | Short | Smallest gap, k = 0 / kept | Largest gap, k = 0 | On the company views, k = 0 / kept | Cross case: long on our path, short on its own view |",
      "|---|---|---|---|---|---|"]
for p in PAIRS:
    if not p["same_layer"]:
        continue
    cv = p.get("company_views_pct")
    cc = p.get("cross_case_pct")
    L.append("| %s | %s | %.1f / %.1f | %.1f | %s | %s |" % (
        ROWS[p["long"]]["name"], ROWS[p["short"]]["name"], p["min_gap_pct"]["k0"], p["min_gap_pct"]["kept"], p["max_gap_k0_pct"],
        "%.1f / %.1f" % (cv["k0"], cv["kept"]) if cv else "n/a", "%.1f / %.1f" % (cc["k0"], cc["kept"]) if cc else "n/a"))
L += ["", "## Stances (I) and constructions", ""]
for i in ORDER:
    x = ROWS[i]
    L.append("- %s: %s. Construction: %s. Hurt most: %s. Next test: %s (%s)." % (
        x["name"], x["stance"], x["construction"], x["hurt_most"], x["next_test"], x["next_test_when"]))
L += ["", ("Prices older than %d days at %s: %s." % (IN["stale_days"], IN["as_of"], ", ".join("%s (%s)" % (ROWS[i]["name"], ROWS[i]["price_date"]) for i in stale))
           if stale else "No price is older than %d days at %s." % (IN["stale_days"], IN["as_of"])),
      "Rent by world in the rent model, max / min - 1 (the links taken as the same in all four worlds): %s." % "; ".join(
          "%s %s" % (link, ", ".join("%s %.1f%%" % (y, 100 * v) for y, v in d.items())) for link, d in FLAT.items()),
      "", "Checks failed: %d %s" % (len(failed), failed)]
with open(os.path.join(ROOT, "supply/power_street/out/book_check.md"), "w", encoding="utf-8") as f:
    f.write("\n".join(L) + "\n")

for i in ORDER:
    x = ROWS[i]
    print("%2d %-15s %-20s k0 %5.1f kept %5.1f range %s weighted %s worst %s %s k10 %s%s" % (
        x["rank"], x["name"], x["group"], x["k0_pct"], x["kept_pct"], x["range_pct"], x["weighted_pct"], x["worst_world"],
        x["worlds_pct"][x["worst_world"]], x["k_hurdle_disp"], " OLD PRICE" if x["price_stale"] else ""))
print("pairs (same layer):", [(p["long"], p["short"], p["min_gap_pct"], p.get("company_views_pct"), p.get("cross_case_pct")) for p in PAIRS if p["same_layer"]])
print("side means k0 by world:", side_worlds)
print("entry levels (k0 P50 / weighted / worst / kept; move to k0 and kept):",
      {i: [ROWS[i]["lv_disp"][k] for k in ("k0", "weighted_k0", "worst_k0", "kept")] + [ROWS[i]["move_pct"]["k0"], ROWS[i]["move_pct"]["kept"]]
       for i in ORDER})
print("hurdle band (groups at 8-12%; holds; buy / walk-away levels at 8 / 10 / 12%):",
      {i: [[GROUP_SHORT[ROWS[i]["hb_group"][hk]] for hk in HB_KEYS], ROWS[i]["hb_holds"],
           [ROWS[i]["hb_disp"][hk]["k0"] for hk in (HB_KEYS[0], HB_10, HB_KEYS[-1])],
           [ROWS[i]["hb_disp"][hk]["kept"] for hk in (HB_KEYS[0], HB_10, HB_KEYS[-1])]] for i in ORDER})
print("counts by hurdle:", HB_COUNTS)
print("returns within %.2f points of a hurdle: at 10%%" % (100 * IN["near_hurdle"]), ON_THE_HURDLE, "| in the band", HB_ON_A_LINE)
print("checks failed %d" % len(failed), failed)
