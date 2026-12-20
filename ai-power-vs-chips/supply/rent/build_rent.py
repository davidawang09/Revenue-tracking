#!/usr/bin/env python3
"""
WS23 (2026-12-13): economic rent by link of the AI build. Memory links (standard DRAM, HBM, NAND) from WS24.

Question: which links earn more than a normal margin, how much, and how does that move with the
bottlenecks in the ledger (catalog/out/bottleneck_ledger.json)?

Method
  1. Rent now. For each link, rent = revenue x (operating margin now - normal margin), or
     (price now - normal price) x quantity, on the annualized run rate of the latest reported quarter
     (mostly Q3 2026 x 4). Each input is a (P10, P50, P90) triple; draws are independent across inputs.
  2. Rent path 2027-2030 (a rule, not a forecast). Each year the pricing power on NEW business (spot
     index, 2026 = 1) is multiplied by a factor set by the link's state that year (binds, tight, loose).
     Reported rent = rent now x volume index x reported multiplier, where the reported multiplier blends
     prices locked by contract cover with the spot index. The volume index counts from the run rate of now.
     The money, chip and power drivers grow from the 2026 AVERAGE, so a part measured on the latest quarter's
     run rate is first restated to the 2026 average (its run_rate_over_2026 factor), then grown (WP72,
     2026-12-19; before, those parts grew from the run rate at the 2026-average growth, which counted the
     2026 ramp twice). A link may lead its driver (lead_years f; WP74, 2026-12-19): the volume of year y follows
     (1 - f) x the driver of y + f x the driver of y + 1, against the base path's 2026 value (2026 is measured); the
     cooling-gear and contractor links lead the power build by half a year, as makers ship the gear and contractors do
     the work before the power comes on. Order-book links (turbines) ramp to the margin
     in the order book. Leases carry the yield of the year they were signed.
  3. The price valve. When money sets the chip count (2028-2030), a price cut buys more chips with the
     same money; the script sizes that against the chips-against-power gap.

     Since WS24 a link can give its bits sold year by year (vol_path) and its rent per unit for a year
     (mult_override); the memory links take both from supply/dram: WS24 for 2027-2028, WS25 for 2029-2030
     (since 2026-12-18; before, the rule set 2029-2030). In the years listed in contracts_in_override, the
     override already holds the contract prices, so no volume is locked at the 2026 price.
     Each link has its own random stream; links of one market share part of the pricing draw (z_group).

Reads: inputs/rent_inputs.json; model/results/gap_results_v4.json; supply/money/out/money_balance.json;
catalog/out/bottleneck_ledger.json; supply/credit/out/credit_balance.json; supply/dram/out/dram_balance.json.
Run from ai-power-vs-chips/:
  python3 supply/rent/build_rent.py supply/rent/inputs/rent_inputs.json supply/rent/out/rent_balance.json
"""
import json
import os
import sys
import zlib

import numpy as np
from decimal import Decimal, ROUND_HALF_UP
import os as _os, sys as _sys  # noqa: E401  WP109: one rounding rule for every script
_sys.path.insert(0, _os.path.join(_os.path.dirname(_os.path.abspath(__file__)), "..", "..", "lib"))
from hround import hround, hq  # noqa: E402  (lib/hround.py: round half-up on a tie, as the doc does)

inp_path, out_path = sys.argv[1:3]
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, "..", "..")
P = json.load(open(inp_path))
GAP = json.load(open(os.path.join(ROOT, "model", "results", "gap_results_v4.json")))
MONEY = json.load(open(os.path.join(ROOT, "supply", "money", "out", "money_balance.json")))
LEDGER = json.load(open(os.path.join(ROOT, "catalog", "out", "bottleneck_ledger.json")))
CREDIT = json.load(open(os.path.join(ROOT, "supply", "credit", "out", "credit_balance.json")))
_dp = os.path.join(ROOT, "supply", "dram", "out", "dram_balance.json")
DRAM = json.load(open(_dp)) if os.path.exists(_dp) else None      # WS24: the memory links' 2027-2028 inputs are checked against it

N = int(P["draws"])
SEED = int(P["seed"])
Z90 = 1.2816
YRS = [int(y) for y in P["years"]]
RULE = P["rule"]


def tp(z, lo, med, hi):
    """Two-piece normal (linear) from (p10, p50, p90)."""
    return med + np.where(z < 0, z * (med - lo) / Z90, z * (hi - med) / Z90)


class _RL(list):
    """P10, P50, P90 as stored (rounded); .raw keeps them at six decimals for rent_balance_raw.json (WP76)."""


class _RF(float):
    """A number as stored (rounded); .raw keeps it at six decimals for rent_balance_raw.json (WP76)."""


def _rf(x, nd, raw=None):
    v = _RF(hround(float(x), nd))
    v.raw = hround(float(x if raw is None else raw), 6)
    v.full = float(x if raw is None else raw)          # WP109: unrounded, for a later step that weights or divides it
    return v


def _raw(o):
    """The output with each rounded value replaced by its six-decimal value (WP76)."""
    if isinstance(o, _RL):
        return list(o.raw)
    if isinstance(o, _RF):
        return o.raw
    if isinstance(o, dict):
        return {k: _raw(v) for k, v in o.items()}
    if isinstance(o, list):
        return [_raw(v) for v in o]
    return o


def q(x, nd=1):
    p10, p50, p90 = np.percentile(x, [10, 50, 90])
    out = _RL([hround(float(p10), nd), hround(float(p50), nd), hround(float(p90), nd)])
    out.raw = [hround(float(v), 6) for v in (p10, p50, p90)]
    out.full = [float(p10), float(p50), float(p90)]   # WP109: unrounded, for a later step that divides by it
    return out


# ---------- volume drivers (P50 paths from the models) ----------
base = {r["year"]: r for r in GAP["base"]}
chips_global = {y: base[y]["chip_global"][1] for y in YRS}
power_us = {y: base[y]["power_ai"][1] for y in YRS}
gap_p50 = {y: base[y]["gap"][1] for y in YRS}
idle_power_end = {y: base[y]["idle_power_end"][1] for y in YRS}

W21 = MONEY["ws21_2029_2030"]
gw_plat, price = {}, {}
for y in YRS:
    src_g = MONEY["money_gw_by_platform"] if str(y) in MONEY["money_gw_by_platform"] else W21["money_gw_by_platform"]
    src_p = MONEY["price_per_facility_gw_b"] if ("nvidia_%d" % y) in MONEY["price_per_facility_gw_b"] else W21["price_per_facility_gw_b"]
    gw_plat[y] = {k: src_g[str(y)][k][1] for k in ("nvidia", "custom", "amd")}
    price[y] = {k: src_p["%s_%d" % (k, y)][1] for k in ("nvidia", "custom", "amd")}
spend_plat = {y: {k: gw_plat[y][k] * price[y][k] for k in gw_plat[y]} for y in YRS}
ai_it_spend = {y: sum(spend_plat[y].values()) for y in YRS}
blended = {y: ai_it_spend[y] / sum(gw_plat[y].values()) for y in YRS}
SH = float(P["valve"]["nvidia_share_of_cluster_it"])
DRV = {
    "chips_global": {y: chips_global[y] / chips_global[2026] for y in YRS},
    "power_us": {y: power_us[y] / power_us[2026] for y in YRS},
    "nvidia_rev": {y: spend_plat[y]["nvidia"] / spend_plat[2026]["nvidia"] for y in YRS},
    "custom_spend": {y: spend_plat[y]["custom"] / spend_plat[2026]["custom"] for y in YRS},
    "flat": {y: 1.0 for y in YRS},
}



def drv_at(F, y):
    """The driver for year y against the base path's 2026 (= 1). WP74: with lead_years f, the volume of year y follows the
    driver half a year on, (1 - f) x P(y) + f x P(y + 1), over the base path's (1 - f) x P(2026) + f x P(2027): the 2026
    volume is measured, so every world counts from the same base. P(2031) carries the 2029-2030 growth (E)."""
    src = {int(k): float(v) for k, v in F["drv_path"].items()} if "drv_path" in F else DRV[F["driver"]]
    f = float(F.get("lead_years", 0.0))
    if not f:
        return src[y]
    nxt = src[y + 1] if (y + 1) in src else src[y] * src[y] / src[y - 1]
    b = DRV[F["driver"]]
    return ((1.0 - f) * src[y] + f * nxt) / ((1.0 - f) * b[2026] + f * b[2027])


# ledger state by link id and year (to print beside the state used for rent)
led = {}
for r in LEDGER["rows"]:
    led.setdefault(r["link_id"], {})[r["year"]] = {"ratio": r.get("headroom_ratio_p50"), "status": r.get("status")}


def factor(z, state, cls):
    if state in ("capped",):
        return np.ones(N)
    key = state if state in ("binds", "tight") else "loose_" + cls
    return tp(z, *RULE[key])


def run(over=None):
    """One pass over all links. over = {link id: {forward key: value}} changes forward inputs for a case.
    Every pass starts from the same seed, so cases differ only by what was changed."""
    over = over or {}
    rng = np.random.default_rng(SEED)   # replaced per link below: each link has its own stream (seed + link id),
                                        # so a change to one link's inputs does not move the draws of the others

    def draw(trip):
        return tp(rng.standard_normal(N), *trip)

    def part_rent(p):
        t = p["type"]
        if t == "margin":
            return draw(p["revenue"]) * (draw(p["margin_now"]) - draw(p["margin_normal"]))
        if t == "price":
            return (draw(p["price_now"]) - draw(p["price_normal"])) * p["qty"] * p["factor"]
        if t == "yield":
            return draw(p["excess_yield"]) * draw(p["cost_per_mw"]) * draw(p["stock_gw"])
        if t == "direct":
            return draw(p["rent"])
        raise ValueError(t)

    out_links, rent_draws, ai_draws, grp, meas_all = [], {}, {}, {}, np.zeros(N)
    zg = {}                                  # shared pricing draws: links of one market move together (z_group)
    for L in P["links"]:
        rng = np.random.default_rng([SEED, zlib.crc32(L["id"].encode())])
        F = dict(L["forward"])
        F.update(over.get(L["id"], {}))
        parts, tot, meas = [], np.zeros(N), np.zeros(N)
        rr_parts = []                        # WP72: parts measured on the latest quarter's run rate
        for p in L["parts"]:
            r = part_rent(p)
            tot = tot + r
            if p.get("measured"):
                meas = meas + r
            if "run_rate_over_2026" in p:
                rr_parts.append((r, p["run_rate_over_2026"]))
            parts.append({"who": p["who"], "rent_b": q(r), "measured": bool(p.get("measured")), "label": p["label"], "basis": p["basis"],
                          **({"run_rate_over_2026": p["run_rate_over_2026"]} if "run_rate_over_2026" in p else {})})
        meas_all = meas_all + meas
        # WP72: rent now restated to the 2026 average (the base the money, chip and power drivers grow from).
        # A fixed factor per part (its range is in the inputs): each such part's forward rent is the old one / factor.
        tot_2026 = tot.copy()
        for r_, f_ in rr_parts:
            tot_2026 = tot_2026 - r_ + r_ / float(f_)
        nz = np.abs(tot) > 1e-9
        rr_ratio = np.where(nz, tot_2026 / np.where(nz, tot, 1.0), 1.0)
        ai = draw(L["ai_share"])
        z = rng.standard_normal(N)           # one draw per link: a link that prices well keeps doing so
        if F.get("z_group"):
            rho = float(F.get("z_rho", 0.6))
            if F["z_group"] not in zg:
                zg[F["z_group"]] = np.random.default_rng([SEED, zlib.crc32(("group:" + F["z_group"]).encode())]).standard_normal(N)
            z = np.sqrt(rho) * zg[F["z_group"]] + np.sqrt(1.0 - rho) * z
        cls = F["class"]
        st = F["status"]
        path, spot_p, rep_p, vol_p, lock_p = {2026: tot}, {2026: 1.0}, {2026: 1.0}, {2026: 1.0}, {}

        if F["driver"] == "lease_stock":
            # leases: each year's deliveries carry the yield of the year they were signed
            sign = {2025: np.ones(N), 2026: np.ones(N)}
            for y in range(2027, YRS[-1] + 1):
                sign[y] = sign[y - 1] * factor(z, st[str(y)], cls)
            ls = draw(F["lease_share"])
            stock0 = tot / tot                # index: the 2026 stock = 1
            p0 = L["parts"][0]
            add_scale = p0["stock_gw"][1]     # GW of IT in the 2026 stock (P50)
            eff = np.ones(N)                  # stock weighted by the yield multiplier of its signing year
            stock = np.ones(N)
            pw_path = {y: (F["power_path"][str(y)] if "power_path" in F else power_us[y]) for y in YRS}   # world cases
            for y in YRS[1:]:
                add = ls * pw_path[y] / F["facility_to_it"] / add_scale
                stock = stock + add
                eff = eff + add * sign[y - F["sign_lead_years"]]
                path[y] = tot * eff
                spot_p[y] = float(np.median(sign[y]))
                rep_p[y] = float(np.median(eff / stock))
                vol_p[y] = float(np.median(stock))
        else:
            start = draw(F["start_mult"]) if "start_mult" in F else np.ones(N)
            cover = draw(F["cover"])
            B = draw(F["backlog_mult"]) if "backlog_mult" in F else None
            spot = B.copy() if B is not None else start.copy()
            g = draw(F["own_growth"]) if F["driver"] == "own" else None
            zv = rng.standard_normal(N) if "vol_path" in F else None   # volume path given year by year (WS24 memory links)
            for y in YRS[1:]:
                n = y - 2026
                if "mult_override" in F and str(y) in F["mult_override"]:
                    spot = tp(z, *F["mult_override"][str(y)])
                else:
                    spot = spot * factor(z, st[str(y)], cls)
                if B is not None:
                    ramp = 1.0 + (B - 1.0) * min(1.0, n / float(F["ramp_years"]))
                    w = np.clip((n - cover) / 2.0, 0, 1)
                    rep = (1 - w) * ramp + w * spot
                    lock_p[y] = float(np.median(1 - w))
                else:
                    locked = F.get("lock_cap", 1.0) * np.clip(1.0 - n / cover, 0, 1)
                    if str(y) in F.get("contracts_in_override", ()) and str(y) in F.get("mult_override", {}):
                        locked = np.zeros(N)      # WS25: the override's price already holds the contract floor
                    rep = locked * 1.0 + (1 - locked) * spot
                    lock_p[y] = float(np.median(locked))
                if zv is not None and str(y) in F["vol_path"]:
                    vol = tp(zv, *F["vol_path"][str(y)])
                else:
                    if g is not None:
                        vol = g ** n
                    else:
                        dv = drv_at(F, y)   # world cases give their own path; WP74: a link may lead its driver
                        vol = (1.0 + ai * (dv - 1.0)) * rr_ratio    # WP72: grown from the 2026 average, counted against now
                path[y] = tot * vol * rep
                # order-book links: the index is against 2026 ORDER prices, not against today's income statement
                spot_p[y] = float(np.median(spot / B)) if B is not None else float(np.median(spot))
                rep_p[y] = float(np.median(rep))
                vol_p[y] = float(np.median(vol))

        rent_draws[L["id"]] = path
        ai_draws[L["id"]] = {y: path[y] * ai for y in YRS}
        grp.setdefault(L["group"], {y: np.zeros(N) for y in YRS})
        for y in YRS:
            grp[L["group"]][y] = grp[L["group"]][y] + path[y]
        out_links.append({
            "id": L["id"], "name": L["name"], "who": L["who"], "side": L["side"], "group": L["group"],
            "ledger_ids": L["ledger_ids"],
            "rent_now_b": q(tot), "rent_now_measured_b": q(meas), "rent_now_in_ai_bill_b": q(tot * ai),
            "rent_now_on_2026_average_b": q(tot_2026),
            "revenue_now_p50_b": (_rf(sum(p["revenue"][1] for p in L["parts"]), 1)
                                  if all(p["type"] == "margin" for p in L["parts"]) else None),
            "ai_share": L["ai_share"], "ai_share_basis": L["ai_share_basis"], "parts": parts,
            "state_used": {str(y): st.get(str(y)) for y in YRS[1:]},
            "ledger_state": {i: {str(y): led.get(i, {}).get(y) for y in YRS if led.get(i, {}).get(y)} for i in L["ledger_ids"]},
            "class": cls, "forward_basis": F["basis"],
            **({"lead_years": F["lead_years"]} if F.get("lead_years") else {}),
            "rent_path_b": {str(y): q(path[y]) for y in YRS},
            "rent_path_in_ai_bill_b": {str(y): q(path[y] * ai) for y in YRS},
            "spot_index_p50": {str(y): _rf(spot_p[y], 2) for y in YRS},
            "reported_multiplier_p50": {str(y): _rf(rep_p[y], 2) for y in YRS},
            "volume_index_p50": {str(y): _rf(vol_p[y], 2) for y in YRS},
            "locked_share_p50": {str(y): _rf(lock_p[y], 2) for y in YRS[1:] if y in lock_p},
            "years_set_by_ws24": sorted(F.get("mult_override", {}).keys()) if F.get("ws24") else [],
        })
    return out_links, rent_draws, ai_draws, grp, meas_all


out_links, rent_draws, ai_draws, grp, meas_all = run()

# ---------- pool ----------
pool = {y: sum(rent_draws[k][y] for k in rent_draws) for y in YRS}
pool_ai = {y: sum(ai_draws[k][y] for k in ai_draws) for y in YRS}
side = {s: {y: sum(rent_draws[L["id"]][y] for L in P["links"] if L["side"] == s) for y in YRS} for s in ("chips", "power")}
side_ai = {s: {y: sum(ai_draws[L["id"]][y] for L in P["links"] if L["side"] == s) for y in YRS} for s in ("chips", "power")}
for o in out_links:
    o["share_of_pool_p50"] = {str(y): _rf(np.median(rent_draws[o["id"]][y] / pool[y]), 3) for y in YRS}
    o["share_of_ai_part_p50"] = {str(y): _rf(np.median(ai_draws[o["id"]][y] / pool_ai[y]), 3) for y in YRS}

# AI IT spend at the Q3 2026 run rate: Nvidia data-center revenue x4 / Nvidia's share of its clusters' IT /
# Nvidia clusters' share of 2026 AI IT spend (WS4c)
nv_now = [p for L in P["links"] if L["id"] == "nvidia" for p in L["parts"]][0]["revenue"][1]
nv_cluster_share = spend_plat[2026]["nvidia"] / ai_it_spend[2026]
ai_it_run_rate = nv_now / SH / nv_cluster_share
chips_ai_now = side_ai["chips"][2026]

# ---------- price valve ----------
V = P["valve"]
us_share = {2028: V["us_share_2028"], 2029: None, 2030: None}
US = json.load(open(os.path.join(ROOT, "supply", "us_share", "out", "us_share_balance.json")))
try:
    c22 = US["gap_model_cases"]["us_share_ws22"]
    us_share[2029] = float(c22["2029"][0]) if isinstance(c22["2029"], list) else float(c22["2029"])
    us_share[2030] = float(c22["2030"][0]) if isinstance(c22["2030"], list) else float(c22["2030"])
except Exception:
    us_share[2029], us_share[2030] = 0.689, 0.683
nvl = [o for o in out_links if o["id"] == "nvidia"][0]
nv_excess_pts = float(np.median(rent_draws["nvidia"][2026])) / nv_now          # share of Nvidia revenue that is rent
_ms = V["memory_share_of_ai_it_bill"]
valve = {}
for y in (2028, 2030):
    mem_share = _ms[str(y)][1] if isinstance(_ms, dict) else _ms[1]     # by year since WS24
    nv_cluster = spend_plat[y]["nvidia"]
    cases = {
        "nvidia_price_minus_10pct": SH * 0.10 * nv_cluster,
        "nvidia_excess_margin_to_normal": SH * nv_excess_pts * nv_cluster,
        "memory_price_halves": mem_share * 0.5 * ai_it_spend[y],
    }
    cases["nvidia_to_normal_and_memory_halves"] = cases["nvidia_excess_margin_to_normal"] + cases["memory_price_halves"]
    valve[str(y)] = {
        "ai_it_spend_p50_b": _rf(ai_it_spend[y], 0), "nvidia_cluster_spend_p50_b": _rf(nv_cluster, 0),
        "blended_price_per_gw_b": _rf(blended[y], 1), "us_share": us_share[y], "gap_gw_p50": gap_p50[y],
        "memory_share_of_ai_it_bill": mem_share,
        "idle_power_end_gw_p50": idle_power_end[y],
        "cases": {k: {"freed_b": _rf(v, 0),
                      "extra_global_gw": _rf(v / (ai_it_spend[y] - v) * sum(gw_plat[y].values()), 1),
                      "extra_us_gw": _rf(v / (ai_it_spend[y] - v) * sum(gw_plat[y].values()) * us_share[y], 1),
                      "share_of_gap_closed": _rf(v / (ai_it_spend[y] - v) * sum(gw_plat[y].values()) * us_share[y] / abs(gap_p50[y]), 2)}
                  for k, v in cases.items()},
    }

# ---------- memo rows ----------
M = P["memo"]
co = M["compute_owners"]
co_gain = sum(p["revenue"] * (p["margin_now"] - p["margin_year_ago"]) for p in co["parts"])
nc = M["neocloud"]
memo = {
    "compute_owners": {"who": co["who"], "label": co["label"],
                       "operating_margin_gain_vs_year_ago_b": _rf(co_gain, 1),
                       "parts": co["parts"], "price_evidence": co["price_evidence"],
                       "note": "Margin change against a year ago x annualized revenue; not against a normal margin, and scale explains part of it. Not in the pool."},
    "neocloud": {"who": nc["who"], "label": nc["label"],
                 "adj_operating_income_q_b": _rf(nc["revenue_q"] * nc["adj_operating_margin"], 3),
                 "net_interest_q_b": nc["net_interest_q"],
                 "interest_cover_x": _rf(nc["revenue_q"] * nc["adj_operating_margin"] / nc["net_interest_q"], 2),
                 "adj_operating_margin": nc["adj_operating_margin"], "adj_operating_margin_year_ago": nc["adj_operating_margin_year_ago"],
                 "note": nc["note"]},
}

# ---------- memo: generator-set makers (WP36) ----------
# The makers of standby sets (WP32's standby link) earn margin above normal on all their sales; part of it comes from
# data centers. Not in the pool (Caterpillar's power generation holds Solar turbines, which the turbines link names,
# and the segments sell outside data centers too). The forward takes each maker's unit growth from the WP32 inputs and
# sets the rent per unit by the rent model's rule, the state coming from the US standby ratio of each cover case.
sg = M.get("standby_gensets")
if sg:
    SBI = json.load(open(os.path.join(ROOT, "supply", "standby", "inputs", "standby_inputs.json")))
    SBB = json.load(open(os.path.join(ROOT, "supply", "standby", "out", "standby_balance.json")))
    # WP43: cases named pjm_* come from the PJM backup-rule check, which runs on WP32's own draws
    PJMB = None
    if any(c.startswith("pjm_") for c in sg["forward"]["cases"]):
        PJMB = json.load(open(os.path.join(ROOT, "supply", "standby", "out", "pjm_backup_check.json")))
    grow = {m["maker"]: m["growth"] for m in SBI["makers"]}
    rs = np.random.default_rng([SEED, zlib.crc32(b"memo:standby_gensets")])
    sg_tot, sg_dc, sg_dc_by, sg_parts = np.zeros(N), np.zeros(N), {}, []
    for p in sg["parts"]:
        z4 = rs.standard_normal((4, N))
        r = tp(z4[0], *p["revenue"]) * (tp(z4[1], *p["margin_now"]) - tp(z4[2], *p["margin_normal"]))
        d = r * tp(z4[3], *p["dc_share"])
        sg_tot = sg_tot + r
        sg_dc = sg_dc + d
        sg_dc_by[p["maker"]] = d
        sg_parts.append({"who": p["who"], "rent_now_b": q(r, 2), "data_center_part_b": q(d, 2), "label": p["label"], "basis": p["basis"]})
    zf = rs.standard_normal(N)       # one pricing draw for the group: a market that prices well keeps doing so

    def sb_state(ratio):
        """The bottleneck ledger's thresholds (catalog/build_catalog.py status())."""
        if ratio <= 1.02:
            return "binds"
        return "tight" if ratio < 1.25 else "loose"

    sg_fwd = {}
    for case in sg["forward"]["cases"]:
        idx, row = np.ones(N), {}
        for y in (2027, 2028):
            if case.startswith("pjm_"):
                by = PJMB["cases"][case]["by_year"][str(y)]
                ratio, p_short = by["ratio_us"][1], by["p_short_us"]
            else:
                by = SBB["by_year"][str(y)]
                ratio, p_short = by["ratio_us"][case][1], by["p_short_us"][case]
            st = sb_state(ratio)
            idx = idx * factor(zf, st, sg["forward"]["class"])
            vol = {m: float(np.prod([grow[m][str(yy)][1] for yy in range(2027, y + 1)])) for m in sg_dc_by}
            v = sum(sg_dc_by[m] * vol[m] for m in sg_dc_by) * idx
            row[str(y)] = {"ratio_us_p50": ratio, "p_short_us": p_short, "state": st,
                           "rent_per_unit_index_p50": hround(float(np.median(idx)), 2),
                           "unit_growth_p50_by_maker": {m: hround(vol[m], 2) for m in vol},
                           "data_center_rent_b": q(v, 2)}
        sg_fwd[case] = row
    # cross-check: the makers' output against need, 2026-2028 summed (P50s added; global, all makers)
    sup3 = sum(SBB["by_year"][str(y)]["supply_global_gw"][1] for y in (2026, 2027, 2028))
    need3 = {c: sum(SBB["by_year"][str(y)]["need_outside_us_gw"][1] + SBB["by_year"][str(y)]["need_us_gw"][c][1] for y in (2026, 2027, 2028))
             for c in sg["forward"]["cases"] if not c.startswith("pjm_")}
    memo["standby_gensets"] = {
        "who": sg["who"], "label": sg["label"],
        "rent_now_b": q(sg_tot, 2), "data_center_part_b": q(sg_dc, 2),
        "p50_against_power_side_rent_now": _rf(float(np.median(sg_tot)) / float(np.median(side["power"][2026])), 3),   # ratio of P50s
        "parts": sg_parts,
        "forward_data_center_b": sg_fwd,
        "check_supply_vs_need_2026_2028_gw": {"supply_global_sum_p50": hround(sup3, 1),
                                              "need_global_sum_p50": {c: hround(v, 1) for c, v in need3.items()},
                                              "supply_over_need": {c: hround(sup3 / v, 2) for c, v in need3.items()},
                                              "us_cover_at_which_supply_meets_need_p50": {y: SBB["cover_at_which_us_supply_meets_need"][y][1] for y in ("2026", "2027", "2028")},
                                              "base_cover_us_ai_grid_p50": SBI["coverage"]["us_ai_grid"]["range"][1]},
        "not_measured": sg["not_measured"],
        "note": "Excess margin over a normal margin on the Q3 2026 run rate; a proxy margin for three of the four makers. "
                "The forward keeps the margin rule of the pool: binds raises the rent per unit about 15% a year, loose cuts it about 13%; "
                "it does not scale with the depth of a shortage, so full_backup equals grid_rules in price. Not in the pool.",
    }

# ---------- memo: fiber, cable and connectivity makers (WP63) ----------
# The makers of fiber, cable and data-center connectivity earn margin above normal; most of it now comes from data
# centers. Not in the pool (the optics link holds transceivers and lasers; these makers also sell to telecom). The
# forward takes the growth of the fiber data centers get from the fiber check and sets the rent per fiber-km by the
# rent model's rule, the state coming from the world fiber market (output over wanted demand) in each case.
fm = M.get("fiber_makers")
if fm:
    FCK = json.load(open(os.path.join(ROOT, "supply", "optics", "out", "fiber_check.json")))
    rf = np.random.default_rng([SEED, zlib.crc32(b"memo:fiber_makers")])
    fm_tot, fm_dc, fm_parts = np.zeros(N), np.zeros(N), []
    for p in fm["parts"]:
        z4 = rf.standard_normal((4, N))
        r = tp(z4[0], *p["revenue"]) * (tp(z4[1], *p["margin_now"]) - tp(z4[2], *p["margin_normal"]))
        d = r * tp(z4[3], *p["dc_share"])
        fm_tot = fm_tot + r
        fm_dc = fm_dc + d
        fm_parts.append({"who": p["who"], "rent_now_b": q(r, 2), "data_center_part_b": q(d, 2), "label": p["label"], "basis": p["basis"]})
    zf2 = rf.standard_normal(N)      # one pricing draw for the group
    fm_fwd = {}
    for case in fm["forward"]["cases"]:
        idx, row = np.ones(N), {}
        for y in (2027, 2028):
            fr = FCK["for_rent"][str(y)]
            if case == "trendforce":
                ratio, st, vol = fr["trendforce_case_market_ratio_p50"], fr["trendforce_case_state"], fr["trendforce_case_dc_fiber_served_index_p50"]
            else:
                ratio, st, vol = fr["market_ratio_p50"], fr["state"], fr["dc_fiber_served_index_p50"]
            idx = idx * factor(zf2, st, fm["forward"]["class"])
            v = fm_dc * vol * idx
            row[str(y)] = {"market_ratio_p50": ratio, "state": st, "rent_per_fkm_index_p50": hround(float(np.median(idx)), 2),
                           "dc_fiber_served_index_p50": vol, "data_center_rent_b": q(v, 2)}
        fm_fwd[case] = row
    optics_now = [o for o in out_links if o["id"] == "optics"][0]["rent_now_b"].full[1]
    memo["fiber_makers"] = {
        "who": fm["who"], "label": fm["label"],
        "rent_now_b": q(fm_tot, 2), "data_center_part_b": q(fm_dc, 2),
        "p50_against_optics_rent_now": _rf(float(np.median(fm_tot)) / optics_now, 3),   # ratio of P50s
        "parts": fm_parts,
        "forward_data_center_b": fm_fwd,
        "not_measured": fm["not_measured"],
        "note": "Excess margin over a normal margin on the latest run rate; proxy margins (Corning segment net income, Fujikura "
                "company operating margin, Prysmian segment adjusted EBITDA). The forward keeps the margin rule of the pool: "
                "binds raises the rent per fiber-km about 15% a year; it does not scale with the depth of the shortage. Not in the pool.",
    }

# ---------- ledger notes (joined by catalog/build_catalog.py) ----------
by_id = {o["id"]: o for o in out_links}


def fb(v):
    """$B for a ledger note: whole numbers from 10, one decimal below (half-up)."""
    q = Decimal("1") if abs(v) >= 10 else Decimal("0.1")
    return str(hq(Decimal(repr(float(v))), q))


def note(o):
    a, b, c = o["rent_now_b"]
    p28, p30 = o["rent_path_b"]["2028"][1], o["rent_path_b"]["2030"][1]
    if b < 0.05:
        return "%s: no excess margin now, and none by the rule in 2028 or 2030" % o["name"]
    if "2030" in o["years_set_by_ws24"]:
        return "%s: rent now about $%sB a year (%s-%s); 2027 $%sB and 2028 $%sB on the WS24 bits and prices, 2029 $%sB and 2030 $%sB on the WS25 balance; rent per bit %.2fx in 2028 and %.2fx in 2030 (now = 1)" % (
            o["name"], fb(b), fb(a), fb(c), fb(o["rent_path_b"]["2027"][1]), fb(p28), fb(o["rent_path_b"]["2029"][1]), fb(p30),
            o["spot_index_p50"]["2028"], o["spot_index_p50"]["2030"])
    if "2028" in o["years_set_by_ws24"]:
        return "%s: rent now about $%sB a year (%s-%s); 2027 $%sB and 2028 $%sB on the WS24 bits and prices, 2030 $%sB by the rule; rent per bit %.2fx in 2028 (3Q26 = 1)" % (
            o["name"], fb(b), fb(a), fb(c), fb(o["rent_path_b"]["2027"][1]), fb(p28), fb(p30), o["spot_index_p50"]["2028"])
    return "%s: rent now about $%sB a year (%s-%s); 2028 $%sB, 2030 $%sB by the rule; new-business pricing index %.2f in 2028 (2026 = 1)" % (
        o["name"], fb(b), fb(a), fb(c), fb(p28), fb(p30), o["spot_index_p50"]["2028"])


ledger_notes = {}
for o in out_links:
    for i in o["ledger_ids"]:
        ledger_notes.setdefault(i, []).append(note(o))
v28 = valve["2028"]["cases"]
ledger_notes["money"] = ["Buyers pay the rent: about %.0f%% of the AI IT bill at the Q3 2026 run rate is supplier rent. When money sets the chip count, a 10%% cut in Nvidia's price adds about %.1f GW of US chips in 2028 (%.0f%% of the gap)" % (
    100 * float(np.median(chips_ai_now)) / ai_it_run_rate, v28["nvidia_price_minus_10pct"]["extra_us_gw"], 100 * v28["nvidia_price_minus_10pct"]["share_of_gap_closed"])]
if "standby_gensets" in memo:
    sgm = memo["standby_gensets"]
    ledger_notes.setdefault("standby", []).append(
        "Generator-set makers (memo, not in the pool): margin above normal about $%sB a year (%s-%s), about $%sB of it on data-center sales; "
        "the data-center part in 2028 is $%sB at the base cover (the rule cuts price on a loose market) and $%sB at the grid-rules cover (binds)" % (
            fb(sgm["rent_now_b"][1]), fb(sgm["rent_now_b"][0]), fb(sgm["rent_now_b"][2]), fb(sgm["data_center_part_b"][1]),
            fb(sgm["forward_data_center_b"]["base"]["2028"]["data_center_rent_b"][1]),
            fb(sgm["forward_data_center_b"]["grid_rules"]["2028"]["data_center_rent_b"][1])))
if "fiber_makers" in memo:
    fmm = memo["fiber_makers"]
    ledger_notes.setdefault("optics", []).append(
        "Fiber, cable and connectivity makers (memo, not in the pool): margin above normal about $%sB a year (%s-%s), about $%sB of it "
        "on data-center sales; the data-center part in 2028 is $%sB on our fiber per GW and $%sB at TrendForce's data-center shares "
        "(the world fiber market stays short in both)" % (
            fb(fmm["rent_now_b"][1]), fb(fmm["rent_now_b"][0]), fb(fmm["rent_now_b"][2]), fb(fmm["data_center_part_b"][1]),
            fb(fmm["forward_data_center_b"]["base"]["2028"]["data_center_rent_b"][1]),
            fb(fmm["forward_data_center_b"]["trendforce"]["2028"]["data_center_rent_b"][1])))
links_for_ledger = {i: {"ledger_note": "; ".join(v)} for i, v in ledger_notes.items()}

# ---------- cases: what moves the pool ----------
CASES = P["cases"]
case_out = {}
for name, c in CASES.items():
    ol, rd, ad, gp, _ = run(c["over"])
    pl = {y: sum(rd[k][y] for k in rd) for y in YRS}
    case_out[name] = {
        "what": c["what"],
        "pool_b": {str(y): q(pl[y]) for y in (2027, 2028, 2030)},
        "group_p50_b": {g: {str(y): _rf(np.median(v[y]), 1) for y in (2027, 2028, 2030)} for g, v in gp.items()},
        "group_share_p50": {g: {str(y): _rf(np.median(v[y] / pl[y]), 3) for y in (2027, 2028, 2030)} for g, v in gp.items()},
    }

# ---------- worlds (WORKPLAN row 31 (a), 2026-12-18): rent in the four worlds of the reconciliation ----------
# Volume: each world's P50 paths = weighted mean of its cells' medians (gap results, recon_grid; reconciled weights
# from recon/inputs/outside_reports.json). Chip volume is less the US orders that buyers defer when chips wait for
# power (credit model views, mean GW). Status [E]: where power is slow, the power links stay one step tighter from 2028
# and the chip links one step looser (chips wait for power, so buyers cut orders); where money is ample, the chip links
# stay one step tighter from 2028. 2027 keeps the base states (2027 is mostly contracted). Memory: the makers' case
# (shortage to 2030) where money is ample and power arrives; TrendForce's bear case (turn in 4Q27) where money caps chips
# and power is slow; the base elsewhere. Generation owners keep the capacity-market rule. A scenario tool, like the
# rule itself: not a forecast. All worlds use the same draws (common random numbers).
STEPS = ["loose", "tight", "binds"]
CHIP_LINKS = ("tsmc", "substrates", "optics", "racks", "nvidia", "custom_asic")
POWER_LINKS = ("cooling_electrical", "turbines", "transformers", "shells", "labor_contractors")
MEM_CASE = {"ample_arrives": "memory_shortage_to_2030", "caps_slow": "memory_turns_in_4q27"}
_rp = os.path.join(ROOT, "recon", "inputs", "outside_reports.json")
worlds_out = None
if GAP.get("recon_grid") and os.path.exists(_rp):
    RO = json.load(open(_rp))
    RW = RO["weights"]["reconciled"]
    FW = RO["four_worlds"]
    CVW = CREDIT.get("views", {}).get("worlds", {})
    cells = GAP["recon_grid"]["cells"]
    base_lnk = {L["id"]: L for L in P["links"]}

    def shift(state, k):
        if state not in STEPS:          # capped / open (generation owners): set by the capacity-market rule
            return state
        return STEPS[max(0, min(2, STEPS.index(state) + k))]

    worlds_out = {"basis": "Rent by link in the four worlds of the reconciliation (recon/). Volume: each world's P50 chip and "
                           "power paths (weighted mean of its cells' medians in the gap model's recon_grid, reconciled weights), "
                           "chips less the US orders that buyers defer when chips wait for power (credit model views). Status "
                           "[E]: power slow -> power links one step tighter from 2028 and chip links one step looser; money "
                           "ample -> chip links one step tighter from 2028; 2027 as in the base. Memory: makers' case where "
                           "money is ample and power arrives, TrendForce's bear case where money caps chips and power is slow. "
                           "Same draws in every world.", "worlds": {}}
    wdraws = {}
    for wd in FW["worlds"]:
        kp, kc = FW["power"][wd["power"]], FW["chips"][wd["chips"]]
        wts = {(a, b): RW["power"][a] * RW["chips"][b] for a in kp for b in kc
               if RW["power"].get(a, 0) * RW["chips"].get(b, 0) > 0}
        tw = sum(wts.values())
        rows = {c: {r["year"]: r for r in cells[c[0]][c[1]]} for c in wts}
        chip_w = {y: sum(w * rows[c][y]["chip_global"][1] for c, w in wts.items()) / tw for y in YRS}
        pow_w = {y: sum(w * rows[c][y]["power_ai"][1] for c, w in wts.items()) / tw for y in YRS}
        dfr = {y: float(CVW.get(wd["id"], {}).get("idle_chips", {}).get(str(y), {}).get("mean_orders_deferred_gw") or 0.0) for y in YRS}
        chip_b = {y: chip_w[y] - dfr[y] for y in YRS}
        ratio = {y: chip_b[y] / chips_global[y] for y in YRS}
        drv = {"chips_global": {str(y): chip_b[y] / chips_global[2026] for y in YRS},
               "nvidia_rev": {str(y): DRV["nvidia_rev"][y] * ratio[y] for y in YRS},
               "custom_spend": {str(y): DRV["custom_spend"][y] * ratio[y] for y in YRS},
               "power_us": {str(y): pow_w[y] / power_us[2026] for y in YRS}}
        ch = (1 if wd["chips"] == "ample" else 0) + (-1 if wd["power"] == "slow" else 0)
        pw = 1 if wd["power"] == "slow" else 0
        over = {}
        for lid, L in base_lnk.items():
            F0 = L["forward"]
            o = {}
            if F0["driver"] in drv:
                o["drv_path"] = drv[F0["driver"]]
            if F0["driver"] == "lease_stock":
                o["power_path"] = {str(y): pow_w[y] for y in YRS}
            k = ch if lid in CHIP_LINKS else (pw if lid in POWER_LINKS else 0)
            if k:
                o["status"] = {**F0["status"], **{str(y): shift(F0["status"][str(y)], k) for y in (2028, 2029, 2030)}}
            if o:
                over[lid] = o
        mc = MEM_CASE.get(wd["id"])
        if mc:
            for lid, o in CASES[mc]["over"].items():
                over[lid] = {**over.get(lid, {}), **o}
        ol, rd, ad, gpw, _ = run(over)
        pl = {y: sum(rd[k][y] for k in rd) for y in YRS}
        p_world = sum(RW["power"].get(a, 0) for a in kp) * sum(RW["chips"].get(b, 0) for b in kc)
        wdraws[wd["id"]] = (p_world, pl, rd)
        worlds_out["worlds"][wd["id"]] = {
            "name": wd["name"], "p_world": hround(p_world, 4), "memory_case": mc or "base",
            "chip_status_shift_2028_2030": ch, "power_status_shift_2028_2030": pw,
            "drivers_p50": {k: {y: _rf(v, 2) for y, v in d.items()} for k, d in drv.items()},
            "chip_global_p50_gw": {str(y): _rf(chip_w[y], 1) for y in YRS},
            "chip_global_bought_gw": {str(y): _rf(chip_b[y], 1) for y in YRS},
            "power_ai_p50_gw": {str(y): _rf(pow_w[y], 1) for y in YRS},
            "orders_deferred_mean_gw": {str(y): _rf(dfr[y], 2) for y in YRS},
            "pool_b": {str(y): q(pl[y]) for y in YRS},
            "by_side_p50_b": {s_: {str(y): _rf(np.median(sum(rd[L["id"]][y] for L in P["links"] if L["side"] == s_)), 1)
                                   for y in YRS} for s_ in ("chips", "power")},
            "by_link_p50_b": {lid: {str(y): _rf(np.median(rd[lid][y]), 1) for y in YRS} for lid in rd},
            "group_p50_b": {g: {str(y): _rf(np.median(v[y]), 1) for y in YRS} for g, v in gpw.items()},
            "status_used": {o_["id"]: o_["state_used"] for o_ in ol},
        }
    # link by link across the worlds: P50 in each world, the probability-weighted mean of those, min and max
    pws = {w: worlds_out["worlds"][w]["p_world"] for w in worlds_out["worlds"]}
    rob = {}
    for lid in base_lnk:
        r_ = {}
        for y in (2027, 2028, 2030):
            vals = {w: worlds_out["worlds"][w]["by_link_p50_b"][lid][str(y)] for w in worlds_out["worlds"]}
            r_[str(y)] = {"by_world_p50_b": vals,
                          "weighted_b": _rf(sum(vals[w].full * pws[w] for w in vals) / sum(pws.values()), 1,
                                            raw=sum(vals[w].full * pws[w] for w in vals) / sum(pws.values())),
                          "min_b": _rf(min(vals.values()), 1, raw=min(v_.raw for v_ in vals.values())),
                          "max_b": _rf(max(vals.values()), 1, raw=max(v_.raw for v_ in vals.values())),
                          "base_p50_b": _rf(np.median(rent_draws[lid][y]), 1)}
        rob[lid] = r_
    worlds_out["by_link"] = rob
    # the pool across worlds: each draw takes one world with p_world (own stream); the same draws in every world
    _ids = list(wdraws)
    _cw = np.cumsum([wdraws[w][0] for w in _ids])
    _cw = _cw / _cw[-1]
    _pick = np.minimum(np.searchsorted(_cw, np.random.default_rng([SEED, 31]).random(N), side="right"), len(_ids) - 1)
    mix = {y: np.zeros(N) for y in YRS}
    for i_, w in enumerate(_ids):
        sel = _pick == i_
        for y in YRS:
            mix[y][sel] = wdraws[w][1][y][sel]
    worlds_out["pool_reconciled_b"] = {str(y): q(mix[y]) for y in YRS}
    worlds_out["pool_base_b"] = {str(y): q(pool[y]) for y in YRS}

# ---------- checks ----------
cr = CREDIT["idle_power"]
checks = {
    "ai_it_spend_q3_2026_run_rate_b": _rf(ai_it_run_rate, 0),
    "nvidia_cluster_share_of_ai_it_spend_2026": _rf(nv_cluster_share, 3),
    "chip_side_rent_in_ai_bill_now_b": q(chips_ai_now),
    "chip_side_rent_in_ai_bill_share_of_ai_it_spend": _rf(float(np.median(chips_ai_now)) / ai_it_run_rate, 3),
    "nvidia_excess_share_of_its_revenue": _rf(nv_excess_pts, 3),
    "power_side_rent_now_b": q(side["power"][2026]),
    "power_side_share_of_pool_now": _rf(np.median(side["power"][2026] / pool[2026]), 3),
    "power_side_share_of_ai_part_now": _rf(np.median(side_ai["power"][2026] / pool_ai[2026]), 3),
    "measured_share_of_pool_now": _rf(np.median(meas_all / pool[2026]), 3),
    "developer_rent_2030_b": by_id["shells"]["rent_path_b"]["2030"],
    "ws17_idle_power_cash_charges_2030_b": cr["2030"]["cases"]["base"]["cash_fixed_charges_b"],
    "ws17_idle_power_built_end_2030_gw": cr["2030"]["idle_end_gw_built"],
    "drivers_p50": {k: {str(y): _rf(v[y], 2) for y in YRS} for k, v in DRV.items()},
    "ai_it_spend_p50_b": {str(y): _rf(ai_it_spend[y], 0) for y in YRS},
    "gw_by_platform_p50": {str(y): gw_plat[y] for y in YRS},
}

# WS24 and WS25: the memory links' volume and rent-per-bit inputs are copied by hand from supply/dram; check them
if DRAM:
    fr = DRAM["for_rent_model"]
    f25 = fr.get("ws25")
    match, match25, rev = {}, {}, {}
    for L in P["links"]:
        w = L["forward"].get("ws24")
        if not w:
            continue
        em = fr["rent_per_bit_vs_now"][w["product"]][w.get("path", "base")]
        ev = fr["volume_vs_3q26_run_rate"][w["product"]]
        match[L["id"]] = all(L["forward"]["mult_override"][y] == em[y] and L["forward"]["vol_path"][y] == ev[y] for y in ("2027", "2028"))
        r0 = sum(p["revenue"][1] for p in L["parts"])
        pi = fr["price_index_year_average_vs_3q26_p50"][w["product"]]
        rev[L["id"]] = {y: hround(r0 * L["forward"]["vol_path"][y][1] * pi[y], 0) for y in ("2027", "2028")}
        rev[L["id"]]["now"] = hround(r0, 0)
        if f25:
            pr_ = w["product"]
            match25[L["id"]] = all(L["forward"]["mult_override"].get(y) == f25["rent_per_bit_vs_now"][pr_]["base"][y]
                                   and L["forward"]["vol_path"].get(y) == f25["volume_vs_3q26_run_rate"][pr_]["base"][y] for y in ("2029", "2030"))
            w25 = DRAM["ws25_2029_2030"]
            pi25 = {"standard_dram": w25["standard_dram"]["price_vs_3q26"]["base"], "nand": w25["nand"]["price_vs_3q26"],
                    "hbm": w25["hbm"]["asp_vs_2026"]["base"]}[pr_]
            for y in ("2029", "2030"):
                rev[L["id"]][y] = hround(r0 * L["forward"]["vol_path"][y][1] * pi25[y][1], 0)
    ov = fr["outside_revenue_2027"]
    checks["ws24_inputs_match"] = match
    checks["ws25_inputs_match"] = match25
    checks["memory_revenue_implied_b"] = rev
    checks["memory_revenue_2027_against_trendforce"] = {
        "dram_with_hbm_implied_b": rev["memory_dram"]["2027"] + rev["memory_hbm"]["2027"], "dram_trendforce_b": ov["dram_2027_b"],
        "nand_implied_b": rev["memory_nand"]["2027"], "nand_trendforce_b": ov["nand_2027_b"],
        "note": "Implied = revenue at the 3Q26 run rate x bits sold x the year-average price index (no lock). The links leave out Nanya, Winbond and YMTC (a few percent). TrendForce: " + ov["label"]}

res = {
    "_about": P["_about"],
    "basis": {"draws": N, "seed": int(P["seed"]), "run_rate": "latest reported quarter x 4 (mostly Q3 2026)", "unit": "$B a year",
              "fx_note": P["fx_note"], "rule": RULE, "gap_model": GAP.get("version", "v4.11")},
    "pool": {
        "total_b": {str(y): q(pool[y]) for y in YRS},
        "in_ai_bill_b": {str(y): q(pool_ai[y]) for y in YRS},
        "by_side_b": {s: {str(y): q(side[s][y]) for y in YRS} for s in side},
        "by_side_in_ai_bill_b": {s: {str(y): q(side_ai[s][y]) for y in YRS} for s in side_ai},
        "by_group_b": {g: {str(y): q(v[y]) for y in YRS} for g, v in grp.items()},
        "by_group_p50_b": {g: {str(y): _rf(np.median(v[y]), 1) for y in YRS} for g, v in grp.items()},
        "group_share_p50": {g: {str(y): _rf(np.median(v[y] / pool[y]), 3) for y in YRS} for g, v in grp.items()},
    },
    "rent_links": out_links,
    "links": links_for_ledger,
    "cases": case_out,
    "worlds": worlds_out,
    "valve": valve,
    "memo": memo,
    "checks": checks,
}
os.makedirs(os.path.dirname(out_path), exist_ok=True)
with open(out_path, "w") as fh:
    json.dump(res, fh, indent=1)
# WP76: the same structure with the rounded values at six decimals, for the doc generators only
# (each shown number is then rounded once, half-up, from the raw value). Scripts that compute read out_path.
with open(os.path.splitext(out_path)[0] + "_raw.json", "w") as fh:
    json.dump(_raw(res), fh, indent=1)

print("link                  now P10/P50/P90      measured   in AI bill   2027    2028    2029    2030   spot28  share26 share30")
for o in out_links:
    rp = o["rent_path_b"]
    print("%-20s %6.1f %6.1f %6.1f   %7.1f   %8.1f   %6.1f  %6.1f  %6.1f  %6.1f   %5.2f   %5.1f%%  %5.1f%%" % (
        o["id"], *o["rent_now_b"], o["rent_now_measured_b"][1], o["rent_now_in_ai_bill_b"][1],
        rp["2027"][1], rp["2028"][1], rp["2029"][1], rp["2030"][1], o["spot_index_p50"]["2028"],
        100 * o["share_of_pool_p50"]["2026"], 100 * o["share_of_pool_p50"]["2030"]))
print("pool total", {y: res["pool"]["total_b"][str(y)] for y in YRS})
print("in AI bill", {y: res["pool"]["in_ai_bill_b"][str(y)] for y in YRS})
print("by side", json.dumps(res["pool"]["by_side_b"]))
print("group share", json.dumps(res["pool"]["group_share_p50"]))
print("checks", json.dumps({k: v for k, v in checks.items() if k not in ("drivers_p50", "gw_by_platform_p50")}))
print("drivers", json.dumps(checks["drivers_p50"]))
print("valve", json.dumps(valve))
print("group P50", json.dumps(res["pool"]["by_group_p50_b"]))
for k, v in case_out.items():
    print("case %-26s pool 2028 %s 2030 %s | group 2030 %s" % (k, v["pool_b"]["2028"], v["pool_b"]["2030"], json.dumps({g: x["2030"] for g, x in v["group_p50_b"].items()})))
print("memo", json.dumps({k: {kk: vv for kk, vv in v.items() if kk not in ("parts", "price_evidence", "note")} for k, v in memo.items()}))

if worlds_out:
    print("worlds: pool P50 2027 / 2028 / 2030 and by side 2028 (chips | power)")
    for k, v in worlds_out["worlds"].items():
        print("  %-14s p %.3f pool %s %s %s | 2028 %s | %s" % (k, v["p_world"], v["pool_b"]["2027"][1], v["pool_b"]["2028"][1], v["pool_b"]["2030"][1],
              v["by_side_p50_b"]["chips"]["2028"], v["by_side_p50_b"]["power"]["2028"]))
    print("  reconciled pool", worlds_out["pool_reconciled_b"], "base", worlds_out["pool_base_b"])
    for lid, r in worlds_out["by_link"].items():
        print("  %-20s 2028 %s  | 2030 %s" % (lid, json.dumps(r["2028"]["by_world_p50_b"]), json.dumps(r["2030"]["by_world_p50_b"])))
