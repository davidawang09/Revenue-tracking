"""WP63 (2026-12-19): optical fiber, cable and connectivity for AI data centers, 2026-2028.

Question: the world's fiber is short in 2026 (TrendForce: 180M fiber-km short at 92% capacity use; spot prices
2.8-5x 2025; shortage to at least 2028). Can fiber cap the GW our chips need? What share of the world's fiber does the
AI build take, what do fiber and connectivity cost per GW against the IT bill, how many US GW can slip on lead times,
and is the fiber market short enough to keep the makers' rent rising (for the rent memo)?

Method ([E] unless the inputs label a value [F] or [F, secondary]):
1) Chips: global non-China and US AI chips in facility GW from the chip chain (step 6), drawn with a year-to-year
   correlation; China's domestic AI chips and data centers without AI chips are added for the world test.
2) Fiber per GW inside the hall, bottom-up: optical port-ends per facility GW from the optics balance (WS5), two ends a
   link, fibers per 800G-equivalent link, mean link length, a structured-cabling factor; plus optical scale-up from 2027.
   Fiber between data centers (metro and long-haul) per GW is added for AI chips.
3) Lead: fiber bought in a year serves that year's chips and part of the next year's.
4) Supply: world output in 2026 from TrendForce's demand less its shortfall, grown by preform and draw additions; the
   non-Chinese share from Huatai's 2025 shares. Wanted demand outside data centers from TrendForce's 2026 split.
5) Tests: (a) world: data-center uses against the largest share of world output they can take by outbidding the rest;
   (b) US: the US AI build against the share of non-Chinese output it can take. Each gives a fiber ceiling in GW and the
   chance that it falls below the chips. A second intensity case scales our fiber per GW to TrendForce's data-center
   shares (18-20% of 2026 demand, 30-35% of 2027).
6) Cost: fiber and connectivity per GW against the blended IT price per GW (money balance), with a price shock; the
   market this implies against Corning's Enterprise run rate.
7) Schedule: US GW built by buyers without multi-year fiber deals that slip into the next year, against the 1.8 GW of US
   chips that would turn 2027's reconciled view to chips (money_ladder.json room).
8) For the rent memo: the market ratio (world output / wanted demand) and its state on the ledger thresholds, and the
   growth of the fiber the data centers get.

Usage: python3 -I supply/optics/fiber_check.py supply/optics/inputs/fiber_inputs.json supply/optics/out
(run from ai-power-vs-chips/). Writes fiber_check.json and fiber_check.md.
"""
import json
import math
import os
import sys
from decimal import Decimal, ROUND_HALF_UP

import numpy as np
import os as _os, sys as _sys  # noqa: E401  WP109: one rounding rule for every script
_sys.path.insert(0, _os.path.join(_os.path.dirname(_os.path.abspath(__file__)), "..", "..", "lib"))
from hround import hq  # noqa: E402  (lib/hround.py: round half-up on a tie, as the doc does)

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
Z90 = 1.2816


def J(rel):
    return json.load(open(os.path.join(ROOT, rel)))


class Stored(float):
    """WP108: a store that keeps the raw value it came from. json writes the stored value and the sums below use it
    as before; the markdown rounds once from .raw (0.405 from 0.40456 is 40.5%, not 41%)."""
    __slots__ = ("raw",)


def rh(x, nd=2):
    q = Decimal(1).scaleb(-nd)
    s = Stored(float(hq(Decimal(repr(float(x))), q)))
    s.raw = getattr(x, "raw", float(x))
    return s


def _raw(x):
    """The raw value behind a store (WP108), as a Decimal."""
    return Decimal(repr(float(getattr(x, "raw", x))))


def pc(x):
    """A share as a whole percent, rounded half up once from the raw value (WP108). A share whose store sits on a
    rounding edge (x.5% as stored) shows one decimal (the WP105 rule, as the report shows it)."""
    d = Decimal(repr(float(getattr(x, "raw", x)))) * 100
    if abs(Decimal(repr(float(x))) * 100) % 1 == Decimal("0.5"):
        return "%s%%" % hq(d, Decimal("0.1"))
    return "%d%%" % int(hq(d, Decimal(1)))


def pct3(x, nd=1):
    v = [rh(np.percentile(x, p), nd) for p in (10, 50, 90)]
    return [int(a) for a in v] if nd == 0 else v


def pc1(x):
    """A share as a percent with one decimal, rounded half up once from the raw value (WP108)."""
    return "%s%%" % hq(_raw(x) * 100, Decimal("0.1"))


def tp(z, lo, med, hi):
    """Two-piece normal (linear) from (p10, p50, p90)."""
    lo, med, hi = float(lo), float(med), float(hi)
    return med + np.where(z < 0, z * (med - lo) / Z90, z * (hi - med) / Z90)


def state(ratio):
    """The bottleneck ledger's thresholds (catalog/build_catalog.py status())."""
    if ratio <= 1.02:
        return "binds"
    return "tight" if ratio < 1.25 else "loose"


def main():
    inp, out_dir = sys.argv[1], sys.argv[2]
    P = json.load(open(inp))
    N, SEED = int(P["draws"]), int(P["seed"])
    YRS = P["years"]
    Y4 = YRS + [str(int(YRS[-1]) + 1)]
    rng = np.random.default_rng(SEED)
    CH = J("chain/out/chain.json")["step6_gw"]
    OB = J("supply/optics/out/optics_balance.json")
    MB = J("supply/money/out/money_balance.json")
    ML = J("supply/money/out/money_ladder.json")

    # ---- 1) chips, correlated across years ----
    rho = float(P["chips"]["year_rho"])
    zc, prev = {}, None
    for y in Y4:
        e = rng.standard_normal(N)
        zc[y] = e if prev is None else rho * prev + math.sqrt(1 - rho * rho) * e
        prev = zc[y]
    gw_g = {y: np.maximum(tp(zc[y], *CH[y]["chip_global"]), 0.0) for y in Y4}
    gw_us = {y: np.maximum(tp(zc[y], *CH[y]["chip_us"]), 0.0) for y in Y4}
    zch = rng.standard_normal(N)
    china = {y: np.maximum(tp(zch, *P["china_ai_gw"][y]), 0.0) for y in Y4}
    NA = P["non_ai_dc_gw"]
    nonai = {y: np.maximum(tp(rng.standard_normal(N), *NA["each_year"]), 0.0) for y in YRS}
    nonai_rel = np.clip(tp(rng.standard_normal(N), *NA["intensity_vs_ai"]), 0.05, 1.5)

    # ---- 2) fiber per GW ----
    ID = P["intra_dc"]
    z_pe, z_f, z_l = rng.standard_normal(N), rng.standard_normal(N), rng.standard_normal(N)
    ks = np.maximum(tp(rng.standard_normal(N), *ID["structured_factor"]), 1.0)
    OS = ID["optical_scale_up"]
    z_os = rng.standard_normal(N)
    os_f = np.maximum(tp(rng.standard_normal(N), *OS["fibers_per_accelerator"]), 0.0)
    os_km = np.maximum(tp(rng.standard_normal(N), *OS["km"]), 0.0)
    dci = np.maximum(tp(rng.standard_normal(N), *P["dci_m_fkm_per_gw"]), 0.0)
    pe, fpl, lkm, links_fkm, osu, intra, inten, acc_m = {}, {}, {}, {}, {}, {}, {}, {}
    for y in YRS:
        pe[y] = np.maximum(tp(z_pe, *OB["by_year"][y]["intensity_m_800geq_per_gw_p10_p50_p90"]), 0.0)   # M port-ends per GW
        fpl[y] = np.maximum(tp(z_f, *ID["fibers_per_link_800geq"][y]), 2.0)
        lkm[y] = np.maximum(tp(z_l, *ID["link_km"][y]), 0.02)
        acc_m[y] = 1000.0 / CH[y]["kw_per_accelerator"] / 1000.0       # M accelerators per facility GW (1e6 kW / kW each / 1e6)
        links_fkm[y] = pe[y] / 2.0 * fpl[y] * lkm[y] * ks
        sh = np.clip(tp(z_os, *OS["share_of_accelerators"][y]), 0.0, 1.0)
        osu[y] = acc_m[y] * sh * os_f * os_km
        intra[y] = links_fkm[y] + osu[y]
        inten[y] = intra[y] + dci

    # ---- 3) lead ----
    s = np.clip(tp(rng.standard_normal(N), *P["lead"]["same_year_share"]), 0.3, 1.0)
    nxt = {y: str(int(y) + 1) for y in YRS}
    gb_g = {y: s * gw_g[y] + (1 - s) * gw_g[nxt[y]] for y in YRS}
    gb_us = {y: s * gw_us[y] + (1 - s) * gw_us[nxt[y]] for y in YRS}
    gb_ch = {y: s * china[y] + (1 - s) * china[nxt[y]] for y in YRS}
    need_g = {y: inten[y] * gb_g[y] for y in YRS}             # non-China AI, M fkm
    need_us = {y: inten[y] * gb_us[y] for y in YRS}
    need_ch = {y: inten[y] * gb_ch[y] for y in YRS}
    need_na = {y: intra[y] * nonai_rel * nonai[y] for y in YRS}
    need_dc = {y: need_g[y] + need_ch[y] + need_na[y] for y in YRS}

    # ---- 4) supply and wanted demand ----
    S = P["supply"]
    out = {}
    out["2026"] = np.maximum(tp(rng.standard_normal(N), *S["world_output_2026_m_fkm"]), 1.0)
    z_g7, z_g8 = rng.standard_normal(N), rng.standard_normal(N)
    out["2027"] = out["2026"] * np.maximum(tp(z_g7, *S["growth"]["2027"]), 0.9)
    out["2028"] = out["2027"] * np.maximum(tp(z_g8, *S["growth"]["2028"]), 0.9)
    ncs = np.clip(tp(rng.standard_normal(N), *S["non_china_share_of_output"]), 0.25, 0.7)
    out_nc = {y: out[y] * ncs for y in YRS}
    TD = P["top_down"]
    dc26 = rng.uniform(*TD["dc_share_2026"], N)
    dc27 = rng.uniform(*TD["dc_share_2027"], N)
    d27 = np.maximum(tp(rng.standard_normal(N), *TD["world_demand_growth_2027"]), 0.9)
    gnd = np.maximum(tp(rng.standard_normal(N), *S["non_dc_demand_growth"]), 0.8)
    nondc = {y: TD["world_demand_2026_m_fkm"] * (1 - dc26) * gnd ** (int(y) - 2026) for y in YRS}
    CL = P["claimable_share"]

    # TrendForce intensity case: scale every data-center use so the total matches TrendForce's data-center share
    tf_dc = {"2026": TD["world_demand_2026_m_fkm"] * dc26, "2027": TD["world_demand_2026_m_fkm"] * d27 * dc27}
    k = {"2026": tf_dc["2026"] / need_dc["2026"], "2027": tf_dc["2027"] / need_dc["2027"]}
    k["2028"] = k["2027"]

    AN = P["anchor_2026"]
    dus = [np.clip(tp(rng.standard_normal(N), *AN["us_share_points_per_year"]), 0.0, None) for _ in range(2)]
    dw = [np.clip(tp(rng.standard_normal(N), *AN["world_share_points_per_year"]), 0.0, None) for _ in range(2)]
    CAP = float(AN["cap"])
    TOL = 1e-9

    def tests(scale):
        """World and US tests at a fiber-per-GW scale (1 = bottom-up). Anchor: each draw's 2026 share is served; the
        share data-center uses can take then rises by the points other users give up each year."""
        sc = {y: (scale[y] if isinstance(scale, dict) else scale) for y in YRS}
        s_us26 = need_us["2026"] * sc["2026"] / out_nc["2026"]
        s_w26 = need_dc["2026"] * sc["2026"] / out["2026"]
        nadd = {"2026": 0, "2027": 1, "2028": 2}
        res = {}
        for y in YRS:
            kk = sc[y]
            ng, nu, nc_, nn = need_g[y] * kk, need_us[y] * kk, need_ch[y] * kk, need_na[y] * kk
            nd = ng + nc_ + nn
            it = inten[y] * kk
            wanted = nondc[y] + nd
            c_us = np.minimum(s_us26 + sum(dus[:nadd[y]]), np.maximum(CAP, s_us26))
            c_w = np.minimum(s_w26 + sum(dw[:nadd[y]]), np.maximum(CAP, s_w26))
            ceil_g = np.maximum(c_w * out[y] - nc_ - nn, 0.0) / it
            ceil_us = c_us * out_nc[y] / it
            cut_us = np.maximum(gb_us[y] - ceil_us, 0.0)
            cut_us = np.where(cut_us > TOL * gb_us[y], cut_us, 0.0)
            res[y] = {
                "need_dc_total_m_fkm": nd, "need_nonchina_ai_m_fkm": ng, "need_us_ai_m_fkm": nu,
                "share_of_world_output": nd / out[y], "us_share_of_non_china_output": nu / out_nc[y],
                "claim_world": c_w, "claim_us": c_us,
                "p_world_short": float(np.mean(nd > c_w * out[y] * (1 + TOL))),
                "p_us_short": float(np.mean(nu > c_us * out_nc[y] * (1 + TOL))),
                "ceiling_nonchina_gw": ceil_g, "ceiling_us_gw": ceil_us,
                "p_ceiling_below_chips_world": float(np.mean(ceil_g < gb_g[y] * (1 - TOL))),
                "p_ceiling_below_chips_us": float(np.mean(ceil_us < gb_us[y] * (1 - TOL))),
                "us_gw_cut_mean": float(np.mean(cut_us)), "us_gw_cut_p90": float(np.percentile(cut_us, 90)),
                "cut_us": cut_us, "market_ratio": out[y] / wanted, "wanted_m_fkm": wanted,
            }
        return res

    base = tests(1.0)
    tfc = tests(k)

    # sensitivity: fixed claimable shares
    sens = {}
    for name, sc in (("bottom_up", 1.0), ("trendforce", k)):
        sens[name] = {}
        for y in YRS:
            kk = sc[y] if isinstance(sc, dict) else sc
            nd, nu = need_dc[y] * kk, need_us[y] * kk
            sens[name][y] = {
                "world": {pc(c): rh(np.mean(nd > c * out[y]), 3) for c in CL["world"]},
                "us": {pc(c): rh(np.mean(nu > c * out_nc[y]), 3) for c in CL["us_of_non_china"]},
            }

    # ---- 6) cost ----
    C = P["cost"]
    z_b = rng.standard_normal(N)
    allin = np.maximum(tp(rng.standard_normal(N), *C["intra_dc_all_in_usd_per_fkm"]), 10.0)
    dcip = np.maximum(tp(rng.standard_normal(N), *C["dci_usd_per_fkm"]), 2.0)
    zp = rng.standard_normal(N)
    cost = {}
    for y in YRS:
        bare = np.maximum(tp(z_b, *C["bare_fiber_usd_per_fkm"][y]), 1.0)
        bare_in = np.minimum(bare, allin)
        bare_dci = np.minimum(bare, dcip)
        per_gw = (intra[y] * allin + dci * dcip) / 1000.0                       # $B per facility GW
        shock = (intra[y] * (bare_in * C["shock_bare_fiber_multiple"] + (allin - bare_in) * C["shock_connectivity_multiple"])
                 + dci * (bare_dci * C["shock_bare_fiber_multiple"] + (dcip - bare_dci) * C["shock_connectivity_multiple"])) / 1000.0
        price = np.maximum(tp(zp, *MB["blended_price_per_gw_b"][y]), 1.0)
        market = per_gw * gw_g[y]
        cost[y] = {
            "per_gw_b": pct3(per_gw, 2), "share_of_it_price_per_gw": pct3(per_gw / price, 4),
            "shock_extra_per_gw_b": pct3(shock - per_gw, 2), "shock_extra_share_of_it_price": pct3((shock - per_gw) / price, 4),
            "nonchina_ai_market_b": pct3(market, 1), "bare_fiber_share_of_all_in_p50": rh(np.median(bare_in / allin), 3),
            "optics_per_gw_b_ws5": OB["dollars"][y]["optics_b_per_facility_gw_p10_p50_p90"],
            "it_price_per_gw_b": MB["blended_price_per_gw_b"][y],
        }
    corning_check = {
        "enterprise_run_rate_b": P["corning"]["enterprise_run_rate_b"],
        "corning_enterprise_over_our_2026_market_p50": rh(P["corning"]["enterprise_run_rate_b"] / cost["2026"]["nonchina_ai_market_b"][1], 2),
        "note": "Corning's Enterprise sales hold non-AI enterprise and cloud cabling and exclude long-haul cable; a ratio near 0.4-0.7 fits a leading but not sole supplier [I]",
    }

    # ---- 7) schedule ----
    SC = P["schedule"]
    sb = np.clip(tp(rng.standard_normal(N), *SC["small_buyer_share_us_gw"]), 0.0, 0.6)
    ps = np.clip(tp(rng.standard_normal(N), *SC["p_slip"]), 0.0, 1.0)
    sf = np.clip(tp(rng.standard_normal(N), *SC["slip_fraction_of_year"]), 0.0, 1.0)
    room = ML["room"]["reconciled_2027_to_chips"]
    slip = {y: gw_us[y] * sb * ps * sf for y in YRS}
    schedule = {y: {"us_gw_moved_to_next_year": pct3(slip[y], 2)} for y in YRS}
    schedule["against_2027_room"] = {
        "us_chips_change_that_turns_2027_to_chips_gw": room["us_chips_change_gw"],
        "slip_2027_p50_share_of_room": rh(np.median(slip["2027"]) / abs(room["us_chips_change_gw"]), 2),
        "slip_2027_p90_share_of_room": rh(np.percentile(slip["2027"], 90) / abs(room["us_chips_change_gw"]), 2),
        "note": "A slip leaves chips waiting for cabling: it moves usable US chips from 2027 into 2028, which leans 2027 toward chips (the IT side binds). The 2027 room is the cut in US chips at which the reconciled chance that chips bind crosses one half (WP62)",
    }

    # ---- 7b) link to the call: a linear read of WP62's room (2027 only) ----
    # The supply cut is the call-relevant effect: chips wait for fiber. The lead-time slip happens every year (about the
    # same GW leave 2027 for 2028 as arrive from 2026), so its net effect on 2027 is the change in the slip, shown apart.
    # A 2027 cut moves chips into 2028, where they need fiber too, so there is no read on 2028's call. Slope from
    # money_ladder.json: 2027 crosses one half at -1.8 GW of US chips. A linear read; the cut sits in draws with many
    # chips, where power binds, so the true move in the chance that chips bind is likely larger than this read.
    rec27 = ML["base"]["2027"]["reconciled"]
    slope27 = (0.5 - rec27) / abs(room["us_chips_change_gw"])
    net_slip27 = slip["2027"] - slip["2026"]
    call_link = {"net_slip_2027_us_gw": pct3(net_slip27, 2), "reconciled_2027_base": rec27,
                 "points_per_gw_2027": rh(100 * slope27, 2)}
    for nm, rs in (("bottom_up", base), ("trendforce_intensity", tfc)):
        cm = float(np.mean(rs["2027"]["cut_us"]))
        call_link[nm] = {"us_gw_cut_mean": rh(cm, 2), "us_gw_cut_p90": rh(np.percentile(rs["2027"]["cut_us"], 90), 2),
                         "reconciled_2027_linear_read": rh(min(0.99, rec27 + slope27 * cm), 3)}
    call_link["note"] = ("Linear read of WP62's room (money_ladder.json): 2027 moves %s points toward chips per GW of US chips "
                         "that wait for fiber. Lead-time slips leave 2027 and arrive from 2026 in about equal GW (net %s GW, P50). "
                         "A 2027 cut moves chips into 2028, where they need fiber too, so there is no read on 2028's call." % (
                             rh(100 * slope27, 2), pct3(net_slip27, 2)[1]))

    # ---- 8) for the rent memo ----
    served = {y: np.minimum(need_dc[y], base[y]["claim_world"] * out[y]) for y in YRS}
    served_tf = {y: np.minimum(need_dc[y] * k[y], tfc[y]["claim_world"] * out[y]) for y in YRS}
    for_rent = {}
    for y in YRS:
        r50 = float(np.median(base[y]["market_ratio"]))
        t50 = float(np.median(tfc[y]["market_ratio"]))
        for_rent[y] = {"market_ratio_p50": rh(r50, 2), "state": state(r50),
                       "p_market_short": rh(np.mean(base[y]["market_ratio"] <= 1.02), 3),
                       "dc_fiber_served_index_p50": rh(np.median(served[y] / served["2026"]), 2),
                       "trendforce_case_market_ratio_p50": rh(t50, 2), "trendforce_case_state": state(t50),
                       "trendforce_case_dc_fiber_served_index_p50": rh(np.median(served_tf[y] / served_tf["2026"]), 2)}

    # ---- outputs ----
    def yr(res, y):
        r = res[y]
        return {
            "need_dc_total_m_fkm": pct3(r["need_dc_total_m_fkm"], 0),
            "need_nonchina_ai_m_fkm": pct3(r["need_nonchina_ai_m_fkm"], 0),
            "need_us_ai_m_fkm": pct3(r["need_us_ai_m_fkm"], 0),
            "share_of_world_output": pct3(r["share_of_world_output"], 3),
            "us_share_of_non_china_output": pct3(r["us_share_of_non_china_output"], 3),
            "p_world_short": rh(r["p_world_short"], 3), "p_us_short": rh(r["p_us_short"], 3),
            "ceiling_nonchina_gw": pct3(r["ceiling_nonchina_gw"], 1), "ceiling_us_gw": pct3(r["ceiling_us_gw"], 1),
            "p_ceiling_below_chips_world": rh(r["p_ceiling_below_chips_world"], 3),
            "p_ceiling_below_chips_us": rh(r["p_ceiling_below_chips_us"], 3),
            "us_gw_cut_mean": rh(r["us_gw_cut_mean"], 2), "us_gw_cut_p90": rh(r["us_gw_cut_p90"], 2),
            "wanted_world_m_fkm": pct3(r["wanted_m_fkm"], 0), "market_ratio": pct3(r["market_ratio"], 2),
        }

    by_year = {}
    for y in YRS:
        by_year[y] = {
            "chips_gw_global": CH[y]["chip_global"], "chips_gw_us": CH[y]["chip_us"],
            "gw_served_global": pct3(gb_g[y], 1), "gw_served_us": pct3(gb_us[y], 1),
            "port_ends_m_per_gw_ws5": OB["by_year"][y]["intensity_m_800geq_per_gw_p10_p50_p90"],
            "intra_dc_m_fkm_per_gw": pct3(intra[y], 2), "optical_scale_up_m_fkm_per_gw": pct3(osu[y], 3),
            "dci_m_fkm_per_gw": pct3(dci, 2), "total_m_fkm_per_gw": pct3(inten[y], 2),
            "intra_dc_fkm_per_accelerator": pct3(intra[y] / acc_m[y], 1),
            "world_output_m_fkm": pct3(out[y], 0), "non_china_output_m_fkm": pct3(out_nc[y], 0),
            "bottom_up": yr(base, y), "trendforce_intensity": yr(tfc, y),
        }
    top_down = {
        "trendforce_dc_m_fkm": {"2026": pct3(tf_dc["2026"], 0), "2027": pct3(tf_dc["2027"], 0)},
        "our_dc_total_m_fkm": {y: pct3(need_dc[y], 0) for y in ("2026", "2027")},
        "scale_to_match_trendforce": {"2026": pct3(k["2026"], 2), "2027": pct3(k["2027"], 2)},
        "note": "The scale is TrendForce's data-center fiber over our bottom-up total (inside halls, between data centers, China's AI and non-AI halls). Above 1, TrendForce sees more fiber per GW than our links, lengths and spares give, or counts fiber bought ahead of later halls.",
    }

    b7, b8 = base["2027"], base["2028"]
    t7, t8 = tfc["2027"], tfc["2028"]
    cb, ct = call_link["bottom_up"], call_link["trendforce_intensity"]
    verdict = (
        "Fiber is a price and lead-time bottleneck now and a second-rank GW risk for the US build in 2027 [I]. The world stays "
        "short of fiber to 2028 (output over wanted demand %s in 2027 and %s in 2028, P50), so prices stay high and telecom and "
        "broadband builds wait. On our bottom-up fiber per GW, the US build needs %s of non-Chinese fiber output in 2027 (%s in "
        "2026); taking 2026 as served and letting other users give up about 10 points a year, as they did in 2026, fiber caps US "
        "chips in %s of draws in 2027 and %s in 2028. Chips then wait for fiber: %s GW of US chips in 2027 on average (P90 %s); "
        "read on WP62's room, the 2027 reconciled chance that chips are the limit goes from %s to about %s. At TrendForce's "
        "data-center shares (fiber per GW %sx ours in 2027) the cap comes in %s of draws in 2027 and %s GW wait on average, "
        "enough to turn 2027 to chips (about %s). Lead times of up to a year hit buyers without multi-year deals, but the GW "
        "that slip out of each year are about the GW that slip in. Price does not stop builds: fiber and connectivity are about "
        "%s of the IT price per GW in 2027, and 5x bare fiber adds about %s." % (
            pct3(b7["market_ratio"], 2)[1], pct3(b8["market_ratio"], 2)[1],
            pc(np.median(b7["us_share_of_non_china_output"])), pc(np.median(base["2026"]["us_share_of_non_china_output"])),
            pc(b7["p_ceiling_below_chips_us"]), pc(b8["p_ceiling_below_chips_us"]),
            rh(cb["us_gw_cut_mean"], 1), rh(cb["us_gw_cut_p90"], 1),
            pc(rec27), pc(cb["reconciled_2027_linear_read"]),
            rh(np.median(k["2027"]), 1), pc(t7["p_ceiling_below_chips_us"]), rh(ct["us_gw_cut_mean"], 1),
            pc(ct["reconciled_2027_linear_read"]),
            pc1(cost["2027"]["share_of_it_price_per_gw"][1]), pc1(cost["2027"]["shock_extra_share_of_it_price"][1])))
    reading_rule = (
        "Watch three things. (1) TrendForce's or CRU's 2027 data-center share: at or under the bottom-up path (about 28% of world "
        "output) fiber stays a price story; a 30-35% share of demand that holds into 2027 deliveries makes it a 2027 GW risk for "
        "the US build. (2) Preform and draw starts: a line takes 18-24 months, so more than about 15% a year of new world output "
        "in 2027-2028 turns the market from short to tight. (3) Corning's Optical Communications margin and Fujikura's operating "
        "margin: a fall while volumes grow means the rent passes to buyers.")
    caveats = [
        "Fiber per GW is bottom-up from WS5's port counts with estimated fibers per link, lengths and spares; TrendForce's shares imply 1.2x ours in 2026 and 1.6x in 2027. TrendForce's shares are world figures and may hold more Chinese building and fiber bought ahead than ours; scaling the US build by them is the harsh reading.",
        "The 2026 anchor assumes the 2026 build got its fiber. If some 2026 halls waited, the 2026 share is lower than our need and the later tests are a little easier.",
        "World output is TrendForce's demand less its shortfall; Chinese makers' stated capacities sum to more. The non-Chinese share is Huatai's 2025 fiber share.",
        "Not counted as valves: fewer spare fibers in trunk cables (cutting the structured factor from 1.35 to 1.1 cuts fiber per GW by about a fifth), more copper and higher lane rates, and Chinese makers' plants outside China. Each makes a cap less likely than the test shows.",
        "Connectivity products (high-density trunks, MPO/MMC connectors, small-diameter fiber) can be shorter than glass; Corning reported tight supply of its newest high-density products. This check counts fiber-km, not connector capacity.",
        "Corning's Enterprise run rate alone is about %sx our 2026 market, so our dollars per GW are likely low; at 2.5x, fiber and connectivity are still about 2%% of the IT price per GW." % corning_check["corning_enterprise_over_our_2026_market_p50"],
        "A check only: fiber is not a cap in the gap model, and the call numbers do not change. The link to the call is a linear read of WP62's room. Germanium (GeCl4) is a cost risk if China's US ban returns after 2027-01-27.",
    ]
    conviction = ("High that fiber prices and lead times stay tight to 2028 (TrendForce, CRU, Corning, the Chinese makers and the "
                  "broadband builders all say so). Medium-low that fiber stays a price story for the US build in 2027: the answer "
                  "turns on fiber per GW, which we know to within about 2x either way. Low on the size of the 2027 GW effect.")
    res = {
        "_about": "WP63 (2026-12-19): fiber, cable and connectivity for AI data centers, 2026-2028. A check; not a cap in the gap model.",
        "basis": {"draws": N, "seed": SEED, "inputs": os.path.relpath(inp, ROOT) if os.path.isabs(inp) else inp,
                  "reads": ["chain/out/chain.json (step6_gw)", "supply/optics/out/optics_balance.json (port-ends per GW, optics $ per GW)",
                            "supply/money/out/money_balance.json (blended IT price per GW)", "supply/money/out/money_ladder.json (2027 room)"],
                  "unit": P["unit"]},
        "by_year": by_year, "top_down": top_down,
        "sensitivity_p_short_at_fixed_claimable_share": sens,
        "anchor_2026": {"basis": P["anchor_2026"]["_basis"],
                        "us_points_per_year_p10_p50_p90": pct3(dus[0], 3), "world_points_per_year_p10_p50_p90": pct3(dw[0], 3),
                        "us_claim_share": {y: pct3(base[y]["claim_us"], 3) for y in YRS},
                        "world_claim_share": {y: pct3(base[y]["claim_world"], 3) for y in YRS}},
        "cost": cost, "corning_check": corning_check, "schedule": schedule, "call_link": call_link, "for_rent": for_rent,
        "verdict": verdict, "reading_rule": reading_rule, "caveats": caveats, "conviction": conviction,
    }
    os.makedirs(out_dir, exist_ok=True)
    with open(os.path.join(out_dir, "fiber_check.json"), "w") as f:
        json.dump(res, f, indent=1, ensure_ascii=False)
        f.write("\n")

    # ---- markdown ----
    L = ["# Fiber, cable and connectivity for AI data centers, 2026-2028 (WP63)", "",
         "A check, not a cap in the gap model. Generated by supply/optics/fiber_check.py (%s draws, seed %s). Units: million fiber-km (M fkm); facility GW." % (format(N, ","), SEED), "",
         "## Verdict", "", verdict, "",
         "## By year (bottom-up fiber per GW)", "",
         "| | 2026 | 2027 | 2028 |", "|---|---|---|---|"]

    def row(label, f):
        L.append("| %s | %s |" % (label, " | ".join(f(y) for y in YRS)))

    def t3(v):
        return "%s (%s-%s)" % (v[1], v[0], v[2])

    row("Chips, non-China (GW)", lambda y: t3(CH[y]["chip_global"]))
    row("Chips, US (GW)", lambda y: t3(CH[y]["chip_us"]))
    row("Fiber per GW inside halls (M fkm)", lambda y: t3(by_year[y]["intra_dc_m_fkm_per_gw"]))
    row("Fiber per accelerator inside halls (fkm)", lambda y: t3(by_year[y]["intra_dc_fkm_per_accelerator"]))
    row("Fiber per GW with links between sites (M fkm)", lambda y: t3(by_year[y]["total_m_fkm_per_gw"]))
    row("Data-center need, world (M fkm)", lambda y: t3(by_year[y]["bottom_up"]["need_dc_total_m_fkm"]))
    row("US AI need (M fkm)", lambda y: t3(by_year[y]["bottom_up"]["need_us_ai_m_fkm"]))
    row("World output (M fkm)", lambda y: t3(by_year[y]["world_output_m_fkm"]))
    row("Non-Chinese output (M fkm)", lambda y: t3(by_year[y]["non_china_output_m_fkm"]))
    row("Output over wanted demand", lambda y: t3(by_year[y]["bottom_up"]["market_ratio"]))
    row("Data centers' share of world output", lambda y: t3([pc(v) for v in by_year[y]["bottom_up"]["share_of_world_output"]]))
    row("US AI share of non-Chinese output", lambda y: t3([pc(v) for v in by_year[y]["bottom_up"]["us_share_of_non_china_output"]]))
    row("US share that other users leave to the US build (2026 = served)", lambda y: t3([pc(v) for v in res["anchor_2026"]["us_claim_share"][y]]))
    row("P(fiber caps non-China AI chips)", lambda y: "anchor" if y == "2026" else pc(by_year[y]["bottom_up"]["p_ceiling_below_chips_world"]))
    row("P(fiber caps US AI chips)", lambda y: "anchor" if y == "2026" else pc(by_year[y]["bottom_up"]["p_ceiling_below_chips_us"]))
    row("US GW cut by fiber, mean (P90)", lambda y: "anchor" if y == "2026" else "%s (%s)" % (by_year[y]["bottom_up"]["us_gw_cut_mean"], by_year[y]["bottom_up"]["us_gw_cut_p90"]))
    L += ["", "## TrendForce intensity case", "",
          "Our fiber per GW scaled so the world data-center total matches TrendForce's shares (2026: 18-20%% of 577M fkm; 2027: 30-35%% of demand). Scale P50: %s (2026), %s (2027); 2028 keeps the 2027 scale." % (
              top_down["scale_to_match_trendforce"]["2026"][1], top_down["scale_to_match_trendforce"]["2027"][1]), "",
          "| | 2026 | 2027 | 2028 |", "|---|---|---|---|"]
    row("Data centers' share of world output", lambda y: t3([pc(v) for v in by_year[y]["trendforce_intensity"]["share_of_world_output"]]))
    row("US AI share of non-Chinese output", lambda y: t3([pc(v) for v in by_year[y]["trendforce_intensity"]["us_share_of_non_china_output"]]))
    row("P(fiber caps non-China AI chips)", lambda y: "anchor" if y == "2026" else pc(by_year[y]["trendforce_intensity"]["p_ceiling_below_chips_world"]))
    row("P(fiber caps US AI chips)", lambda y: "anchor" if y == "2026" else pc(by_year[y]["trendforce_intensity"]["p_ceiling_below_chips_us"]))
    row("US GW cut by fiber, mean (P90)", lambda y: "anchor" if y == "2026" else "%s (%s)" % (by_year[y]["trendforce_intensity"]["us_gw_cut_mean"], by_year[y]["trendforce_intensity"]["us_gw_cut_p90"]))
    L += ["", "## Link to the call (2027, linear read of WP62's room)", "", "| Case | US GW that wait for fiber, mean (P90) | 2027 reconciled chance chips bind: base, with fiber |", "|---|---|---|"]
    for nm in ("bottom_up", "trendforce_intensity"):
        cl = call_link[nm]
        L.append("| %s | %s (%s) | %s, %s |" % (nm, cl["us_gw_cut_mean"], cl["us_gw_cut_p90"], pc(rec27), pc(cl["reconciled_2027_linear_read"])))
    L += ["", call_link["note"]]
    L += ["", "## Sensitivity: P(short) at fixed shares, without the 2026 anchor", "",
          "| Case | Year | World at %s of output | US at %s of non-Chinese output |" % (" / ".join(pc(c) for c in CL["world"]), " / ".join(pc(c) for c in CL["us_of_non_china"])), "|---|---|---|---|"]
    for name in ("bottom_up", "trendforce"):
        for y in YRS:
            w, u = sens[name][y]["world"], sens[name][y]["us"]
            L.append("| %s | %s | %s | %s |" % (name, y, " / ".join(pc(v) for v in w.values()), " / ".join(pc(v) for v in u.values())))
    L += ["", "## Cost", "", "| | 2026 | 2027 | 2028 |", "|---|---|---|---|"]
    row("Fiber and connectivity per GW ($B)", lambda y: t3(cost[y]["per_gw_b"]))
    row("Share of the IT price per GW", lambda y: t3([pc1(v) for v in cost[y]["share_of_it_price_per_gw"]]))
    row("Extra at 5x bare fiber, connectivity +30% ($B per GW)", lambda y: t3(cost[y]["shock_extra_per_gw_b"]))
    row("Extra as a share of the IT price", lambda y: t3([pc1(v) for v in cost[y]["shock_extra_share_of_it_price"]]))
    row("Optics per GW, WS5 ($B)", lambda y: t3(cost[y]["optics_per_gw_b_ws5"]))
    row("Non-China AI market ($B)", lambda y: t3(cost[y]["nonchina_ai_market_b"]))
    L += ["", "Corning's Enterprise run rate ($%sB) over our 2026 market (P50): %s. %s" % (
        corning_check["enterprise_run_rate_b"], corning_check["corning_enterprise_over_our_2026_market_p50"], corning_check["note"]), "",
          "## Schedule", ""]
    for y in YRS:
        L.append("- %s: US GW moved into the next year %s (P50), %s-%s (P10-P90)." % (
            y, schedule[y]["us_gw_moved_to_next_year"][1], schedule[y]["us_gw_moved_to_next_year"][0], schedule[y]["us_gw_moved_to_next_year"][2]))
    L += ["- Against the 2027 room (%s GW of US chips): P50 %s, P90 %s of it." % (
        room["us_chips_change_gw"], pc(schedule["against_2027_room"]["slip_2027_p50_share_of_room"]), pc(schedule["against_2027_room"]["slip_2027_p90_share_of_room"])),
          "", "## For the rent memo", ""]
    for y in YRS:
        fr = for_rent[y]
        L.append("- %s: output over wanted demand %s (P50), state %s; data-center fiber served %sx 2026." % (y, fr["market_ratio_p50"], fr["state"], fr["dc_fiber_served_index_p50"]))
    L += ["", "## Reading rule", "", reading_rule, "", "## Caveats", ""] + ["- " + c for c in caveats] + ["", "## Conviction", "", conviction, ""]
    with open(os.path.join(out_dir, "fiber_check.md"), "w") as f:
        f.write("\n".join(L))
    print(json.dumps({y: {"intra": by_year[y]["intra_dc_m_fkm_per_gw"], "total": by_year[y]["total_m_fkm_per_gw"],
                          "need_dc": by_year[y]["bottom_up"]["need_dc_total_m_fkm"], "out": by_year[y]["world_output_m_fkm"],
                          "ratio": by_year[y]["bottom_up"]["market_ratio"], "share": by_year[y]["bottom_up"]["share_of_world_output"],
                          "p_world": by_year[y]["bottom_up"]["p_ceiling_below_chips_world"], "p_us": by_year[y]["bottom_up"]["p_ceiling_below_chips_us"],
                          "tf_p_us": by_year[y]["trendforce_intensity"]["p_ceiling_below_chips_us"],
                          "tf_share_us": by_year[y]["trendforce_intensity"]["us_share_of_non_china_output"]} for y in YRS}, indent=0))
    print("top_down", json.dumps(top_down))
    print("cost27", json.dumps(cost["2027"]))
    print("corning", json.dumps(corning_check))
    print("schedule", json.dumps(schedule))
    print("for_rent", json.dumps(for_rent))
    print(verdict)


if __name__ == "__main__":
    main()
