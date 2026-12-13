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
     Reported rent = 2026 rent x volume index x reported multiplier, where the reported multiplier blends
     prices locked by contract cover with the spot index. Order-book links (turbines) ramp to the margin
     in the order book. Leases carry the yield of the year they were signed.
  3. The price valve. When money sets the chip count (2028-2030), a price cut buys more chips with the
     same money; the script sizes that against the chips-against-power gap.

     Since WS24 a link can give its bits sold year by year (vol_path) and its rent per unit for a year
     (mult_override); the memory links take both from supply/dram for 2027-2028, and the rule applies after.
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


def q(x, nd=1):
    p10, p50, p90 = np.percentile(x, [10, 50, 90])
    return [round(float(p10), nd), round(float(p50), nd), round(float(p90), nd)]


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
        for p in L["parts"]:
            r = part_rent(p)
            tot = tot + r
            if p.get("measured"):
                meas = meas + r
            parts.append({"who": p["who"], "rent_b": q(r), "measured": bool(p.get("measured")), "label": p["label"], "basis": p["basis"]})
        meas_all = meas_all + meas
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
            for y in YRS[1:]:
                add = ls * power_us[y] / F["facility_to_it"] / add_scale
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
                    rep = locked * 1.0 + (1 - locked) * spot
                    lock_p[y] = float(np.median(locked))
                if zv is not None and str(y) in F["vol_path"]:
                    vol = tp(zv, *F["vol_path"][str(y)])
                else:
                    vol = g ** n if g is not None else 1.0 + ai * (DRV[F["driver"]][y] - 1.0)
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
            "revenue_now_p50_b": (round(sum(p["revenue"][1] for p in L["parts"]), 1)
                                  if all(p["type"] == "margin" for p in L["parts"]) else None),
            "ai_share": L["ai_share"], "ai_share_basis": L["ai_share_basis"], "parts": parts,
            "state_used": {str(y): st.get(str(y)) for y in YRS[1:]},
            "ledger_state": {i: {str(y): led.get(i, {}).get(y) for y in YRS if led.get(i, {}).get(y)} for i in L["ledger_ids"]},
            "class": cls, "forward_basis": F["basis"],
            "rent_path_b": {str(y): q(path[y]) for y in YRS},
            "rent_path_in_ai_bill_b": {str(y): q(path[y] * ai) for y in YRS},
            "spot_index_p50": {str(y): round(spot_p[y], 2) for y in YRS},
            "reported_multiplier_p50": {str(y): round(rep_p[y], 2) for y in YRS},
            "volume_index_p50": {str(y): round(vol_p[y], 2) for y in YRS},
            "locked_share_p50": {str(y): round(lock_p[y], 2) for y in YRS[1:] if y in lock_p},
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
    o["share_of_pool_p50"] = {str(y): round(float(np.median(rent_draws[o["id"]][y] / pool[y])), 3) for y in YRS}
    o["share_of_ai_part_p50"] = {str(y): round(float(np.median(ai_draws[o["id"]][y] / pool_ai[y])), 3) for y in YRS}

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
        "ai_it_spend_p50_b": round(ai_it_spend[y], 0), "nvidia_cluster_spend_p50_b": round(nv_cluster, 0),
        "blended_price_per_gw_b": round(blended[y], 1), "us_share": us_share[y], "gap_gw_p50": gap_p50[y],
        "memory_share_of_ai_it_bill": mem_share,
        "idle_power_end_gw_p50": idle_power_end[y],
        "cases": {k: {"freed_b": round(v, 0),
                      "extra_global_gw": round(v / (ai_it_spend[y] - v) * sum(gw_plat[y].values()), 1),
                      "extra_us_gw": round(v / (ai_it_spend[y] - v) * sum(gw_plat[y].values()) * us_share[y], 1),
                      "share_of_gap_closed": round(v / (ai_it_spend[y] - v) * sum(gw_plat[y].values()) * us_share[y] / abs(gap_p50[y]), 2)}
                  for k, v in cases.items()},
    }

# ---------- memo rows ----------
M = P["memo"]
co = M["compute_owners"]
co_gain = sum(p["revenue"] * (p["margin_now"] - p["margin_year_ago"]) for p in co["parts"])
nc = M["neocloud"]
memo = {
    "compute_owners": {"who": co["who"], "label": co["label"],
                       "operating_margin_gain_vs_year_ago_b": round(co_gain, 1),
                       "parts": co["parts"], "price_evidence": co["price_evidence"],
                       "note": "Margin change against a year ago x annualized revenue; not against a normal margin, and scale explains part of it. Not in the pool."},
    "neocloud": {"who": nc["who"], "label": nc["label"],
                 "adj_operating_income_q_b": round(nc["revenue_q"] * nc["adj_operating_margin"], 3),
                 "net_interest_q_b": nc["net_interest_q"],
                 "interest_cover_x": round(nc["revenue_q"] * nc["adj_operating_margin"] / nc["net_interest_q"], 2),
                 "adj_operating_margin": nc["adj_operating_margin"], "adj_operating_margin_year_ago": nc["adj_operating_margin_year_ago"],
                 "note": nc["note"]},
}

# ---------- ledger notes (joined by catalog/build_catalog.py) ----------
by_id = {o["id"]: o for o in out_links}


def fb(v):
    """$B for a ledger note: whole numbers from 10, one decimal below (half-up)."""
    q = Decimal("1") if abs(v) >= 10 else Decimal("0.1")
    return str(Decimal(repr(float(v))).quantize(q, rounding=ROUND_HALF_UP))


def note(o):
    a, b, c = o["rent_now_b"]
    p28, p30 = o["rent_path_b"]["2028"][1], o["rent_path_b"]["2030"][1]
    if b < 0.05:
        return "%s: no excess margin now, and none by the rule in 2028 or 2030" % o["name"]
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
        "group_p50_b": {g: {str(y): round(float(np.median(v[y])), 1) for y in (2027, 2028, 2030)} for g, v in gp.items()},
        "group_share_p50": {g: {str(y): round(float(np.median(v[y] / pl[y])), 3) for y in (2027, 2028, 2030)} for g, v in gp.items()},
    }

# ---------- checks ----------
cr = CREDIT["idle_power"]
checks = {
    "ai_it_spend_q3_2026_run_rate_b": round(ai_it_run_rate, 0),
    "nvidia_cluster_share_of_ai_it_spend_2026": round(nv_cluster_share, 3),
    "chip_side_rent_in_ai_bill_now_b": q(chips_ai_now),
    "chip_side_rent_in_ai_bill_share_of_ai_it_spend": round(float(np.median(chips_ai_now)) / ai_it_run_rate, 3),
    "nvidia_excess_share_of_its_revenue": round(nv_excess_pts, 3),
    "power_side_rent_now_b": q(side["power"][2026]),
    "power_side_share_of_pool_now": round(float(np.median(side["power"][2026] / pool[2026])), 3),
    "power_side_share_of_ai_part_now": round(float(np.median(side_ai["power"][2026] / pool_ai[2026])), 3),
    "measured_share_of_pool_now": round(float(np.median(meas_all / pool[2026])), 3),
    "developer_rent_2030_b": by_id["shells"]["rent_path_b"]["2030"],
    "ws17_idle_power_cash_charges_2030_b": cr["2030"]["cases"]["base"]["cash_fixed_charges_b"],
    "ws17_idle_power_built_end_2030_gw": cr["2030"]["idle_end_gw_built"],
    "drivers_p50": {k: {str(y): round(v[y], 2) for y in YRS} for k, v in DRV.items()},
    "ai_it_spend_p50_b": {str(y): round(ai_it_spend[y], 0) for y in YRS},
    "gw_by_platform_p50": {str(y): gw_plat[y] for y in YRS},
}

# WS24: the memory links' 2027-2028 volume and rent-per-bit inputs are copied by hand from supply/dram; check them
if DRAM:
    fr = DRAM["for_rent_model"]
    match, rev = {}, {}
    for L in P["links"]:
        w = L["forward"].get("ws24")
        if not w:
            continue
        em = fr["rent_per_bit_vs_now"][w["product"]][w.get("path", "base")]
        ev = fr["volume_vs_3q26_run_rate"][w["product"]]
        match[L["id"]] = all(L["forward"]["mult_override"][y] == em[y] and L["forward"]["vol_path"][y] == ev[y] for y in ("2027", "2028"))
        r0 = sum(p["revenue"][1] for p in L["parts"])
        pi = fr["price_index_year_average_vs_3q26_p50"][w["product"]]
        rev[L["id"]] = {y: round(r0 * L["forward"]["vol_path"][y][1] * pi[y], 0) for y in ("2027", "2028")}
        rev[L["id"]]["now"] = round(r0, 0)
    ov = fr["outside_revenue_2027"]
    checks["ws24_inputs_match"] = match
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
        "by_group_p50_b": {g: {str(y): round(float(np.median(v[y])), 1) for y in YRS} for g, v in grp.items()},
        "group_share_p50": {g: {str(y): round(float(np.median(v[y] / pool[y])), 3) for y in YRS} for g, v in grp.items()},
    },
    "rent_links": out_links,
    "links": links_for_ledger,
    "cases": case_out,
    "valve": valve,
    "memo": memo,
    "checks": checks,
}
os.makedirs(os.path.dirname(out_path), exist_ok=True)
with open(out_path, "w") as fh:
    json.dump(res, fh, indent=1)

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
