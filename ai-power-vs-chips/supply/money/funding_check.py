"""WP61 (2026-12-19): can the five big cloud buyers fund our 2027-2028 capex?

Question: Alphabet, Amazon, Microsoft, Meta and Oracle buy about 63% of the AI chips in our 2027-2028 money view
(money_balance.json, funding split). Their capex on our view (money_inputs.json capex_b) runs ahead of their operating
cash flow. Can they fund it from cash flow, cash on hand, new debt within rating limits and new stock? If bond and stock
markets shut, how much can they not fund? And if they choose to hold free cash flow at zero instead, how much of our
money falls away, and how much does the call move?

Method ([E] except the reported cash flows, balances, payouts and raises, which are [F, secondary], and Epoch AI's
series, which are [F]):
1) Capex by company and year from the money view's triangles, drawn with its structure (one capex-cycle factor per year,
   2028 carrying year_rho of 2027, company noise also carried). Microsoft's capex includes finance leases: only its cash
   share is paid in the year.
2) Operating cash flow (OCF) by company and year: our triangles, anchored on the 2026 results, S&P Global's 2027 estimates
   and the LSEG consensus; a common OCF factor per year loads on the capex-cycle factor (more AI spend, more cloud revenue).
3) Need = cash capex + dividends + the buybacks the company keeps - OCF: the outside money needed in the year.
4) Ability: each year the need is met by contracted money (Meta's forward stock sale, Oracle's vendor financing), then net
   debt up to the company's limit (net debt cap x that year's OCF), then new stock; what is left cannot be funded and is cut
   from capex. Closed: no new bonds or stock in 2027-2028; cash above an operating floor is the only buffer.
5) Choice (the 'fcf' cases): the four IG companies fund capex and dividends from OCF alone (buybacks first go to zero), or
   close half of that gap; Oracle builds at its guided pace.
6) Money link: a capex cut removes the same share of the company's P50 money GW (money_balance.json). Cases through the chip
   inputs (model/chip_inputs_v4.py) and the gap model (model/gap_model_v4.py) on their own draws (common random numbers), as
   in WP58-WP60. Both bases are reproduced exactly (checked); nothing is written to the model's results.
7) Checks: the 2026 need against what the five raised in 2026; our 2027 capex and free cash flow against S&P Global; our
   OCF and free cash flow against the LSEG consensus and Epoch AI's trend; our 2028 OCF against the WS21 range; the share
   of capex paid with outside money against FactSet's 32%.

Usage: python3 -I supply/money/funding_check.py supply/money/inputs/funding_inputs.json supply/money/out
(run from ai-power-vs-chips/). Writes funding_check.json and funding_check.md.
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
YRS = ("2026", "2027", "2028")
FWD = ("2027", "2028")
_erf = np.vectorize(math.erf)


def rh(x, nd=2):
    q = Decimal(1).scaleb(-nd)
    return float(hq(Decimal(repr(float(x))), q))


def pc(x, sign=False):
    """A share as a whole percent, rounded half up."""
    d = hq(Decimal(repr(float(x))) * 100, Decimal(1))
    return ("%+d%%" if sign else "%d%%") % int(d)


def pct3(x, nd=1):
    return [rh(np.percentile(x, p), nd) for p in (10, 50, 90)]


def bn(x):
    """$B with a thousands separator and a leading minus."""
    v = int(rh(x, 0))
    return ("-$%sB" if v < 0 else "$%sB") % format(abs(v), ",")


def ncdf(z):
    return 0.5 * (1.0 + _erf(z / math.sqrt(2.0)))


def tri_u(u, lo, mode, hi):
    lo, mode, hi = float(lo), float(mode), float(hi)
    if hi <= lo:
        return np.full(np.shape(u), lo, dtype=float)
    c = (mode - lo) / (hi - lo)
    return np.where(u < c, lo + np.sqrt(u * (hi - lo) * (mode - lo)), hi - np.sqrt((1 - u) * (hi - lo) * (hi - mode)))


def J(rel):
    return json.load(open(os.path.join(ROOT, rel)))


def exec_head(path, mark, ns):
    src = open(path, encoding="utf-8").read()
    i = src.index(mark)
    exec(compile(src[:i], path, "exec"), ns)
    return ns


def main(inp_path, out_dir):
    P = json.load(open(inp_path))
    MI = J("supply/money/inputs/money_inputs.json")
    MB = J("supply/money/out/money_balance.json")
    N = int(P["draws"])
    rng = np.random.default_rng(int(P["seed"]))
    CO = P["companies"]
    IG = [c for c in CO if c != "Oracle"]
    by = MB["money_gw_by_buyer_p50"]
    tot = {y: sum(by[y].values()) for y in YRS}
    for c in CO:
        assert c in MI["buyers"] and c in by["2027"], c
    rc, ry = float(MI["cycle_rho"]), float(MI["year_rho"])
    OC = P["ocf_corr"]
    kl, w, yo = float(OC["capex_link"]), float(OC["company_common"]), float(OC["year"])

    def n():
        return rng.standard_normal(N)

    # ---- capex: the money view's structure (cycle factor per year, persistence 2027 -> 2028) ----
    cyc = {"2026": n(), "2027": n()}
    cyc["2028"] = ry * cyc["2027"] + math.sqrt(1 - ry ** 2) * n()
    capex = {}
    for c in CO:
        e27 = n()
        e = {"2026": n(), "2027": e27, "2028": ry * e27 + math.sqrt(1 - ry ** 2) * n()}
        for y in YRS:
            u = ncdf(math.sqrt(rc) * cyc[y] + math.sqrt(1 - rc) * e[y])
            capex[(c, y)] = tri_u(u, *MI["buyers"][c]["capex_b"][y])

    # ---- operating cash flow: common factor linked to the capex cycle, company noise, carried 2027 -> 2028 ----
    g27 = n()
    g = {"2027": g27, "2028": yo * g27 + math.sqrt(1 - yo ** 2) * n()}
    f = {y: kl * cyc[y] + math.sqrt(1 - kl ** 2) * g[y] for y in FWD}
    ocf = {}
    for c in CO:
        ocf[(c, "2026")] = tri_u(rng.random(N), *P["ocf_b"][c]["2026"])
        h27 = n()
        h = {"2027": h27, "2028": yo * h27 + math.sqrt(1 - yo ** 2) * n()}
        for y in FWD:
            u = ncdf(math.sqrt(w) * f[y] + math.sqrt(1 - w) * h[y])
            ocf[(c, y)] = tri_u(u, *P["ocf_b"][c][y])

    # ---- other draws (independent) ----
    cs = {c: (tri_u(rng.random(N), *P["cash_share_of_capex"][c]) if c in P["cash_share_of_capex"] else np.ones(N)) for c in CO}
    div, bfl, eq, oth = {}, {}, {}, {}
    for c in CO:
        div[(c, "2026")] = np.full(N, float(P["dividends_b"][c]["2026"]))
        bfl[(c, "2026")] = np.full(N, float(P["buybacks_2026_b"][c]))
        ub = rng.random(N)
        for y in FWD:
            div[(c, y)] = tri_u(rng.random(N), *P["dividends_b"][c][y])
            bfl[(c, y)] = tri_u(ub, *P["buyback_floor_b"][c])
            eq[(c, y)] = tri_u(rng.random(N), *P["equity_b"][c][y])
            oth[(c, y)] = (tri_u(rng.random(N), *P["other_funding_b"][c][y]) if c in P["other_funding_b"] else np.zeros(N))
    ceq = {(c, y): float(P["equity_b"]["committed"].get(c, {}).get(y, 0.0)) for c in CO for y in FWD}
    cash0 = {c: tri_u(rng.random(N), *P["cash_end_2026_b"][c]) for c in CO}
    debt0 = {c: tri_u(rng.random(N), *P["debt_end_2026_b"][c]) for c in CO}
    floor = {c: tri_u(rng.random(N), *P["cash_floor_b"][c]) for c in CO}
    cap = {c: tri_u(rng.random(N), *P["net_debt_cap_x_ocf"][c]) for c in CO}
    u_pl = rng.random(N)
    oplan = {y: tri_u(u_pl, *P["oracle_plan_capex_b"][y]) for y in FWD}

    ccap = {(c, y): capex[(c, y)] * cs[c] for c in CO for y in YRS}
    need = {(c, y): ccap[(c, y)] + div[(c, y)] + bfl[(c, y)] - ocf[(c, y)] for c in CO for y in YRS}

    def gw_cut(c, y, cut_cash):
        return by[y][c] * np.minimum(1.0, np.maximum(0.0, cut_cash) / ccap[(c, y)])

    # ---- ability: contracted money, then net debt to the limit, then new stock ----
    def ability(adj=None):
        """adj: optional {(company, year): $B taken off operating cash flow}."""
        res, ndp = {c: {} for c in CO}, {}
        for c in CO:
            nd = debt0[c] - cash0[c]
            for y in FWD:
                a = adj.get((c, y), 0.0) if adj else 0.0
                o_y = ocf[(c, y)] - a
                short = need[(c, y)] + a - oth[(c, y)] - np.minimum(ceq[(c, y)], eq[(c, y)])
                room = np.maximum(0.0, cap[c] * o_y - nd)
                d_used = np.minimum(np.maximum(short, 0.0), room)
                e_left = np.maximum(0.0, eq[(c, y)] - np.minimum(ceq[(c, y)], eq[(c, y)]))
                e_used = np.minimum(np.maximum(short - d_used, 0.0), e_left)
                unf = np.maximum(0.0, short - d_used - e_used)
                nd = nd + np.where(short > 0, d_used, short)
                res[c][y] = {"unf": unf, "room": room, "d_used": d_used, "e_used": e_used}
                ndp[(c, y)] = nd
        return res, ndp

    abil, nd_path = ability()

    # ---- closed: no new bonds or stock (buybacks stop); cash above the floor is the buffer ----
    clos = {c: {} for c in CO}
    for c in CO:
        cash = cash0[c].copy()
        for y in FWD:
            short = need[(c, y)] - bfl[(c, y)] - oth[(c, y)] - ceq[(c, y)]
            avail = np.maximum(0.0, cash - floor[c])
            used = np.minimum(np.maximum(short, 0.0), avail)
            unf = np.maximum(0.0, short - used)
            cash = cash - np.where(short > 0, used, short)
            clos[c][y] = {"unf": unf, "avail": avail}

    # ---- cuts in GW per case kind ----
    def cuts(kind, years=FWD, share=1.0):
        out = {y: np.zeros(N) for y in FWD}
        by_co = {c: {y: np.zeros(N) for y in FWD} for c in CO}
        for c in CO:
            for y in FWD:
                if kind == "ability":
                    k = gw_cut(c, y, abil[c][y]["unf"])
                elif kind == "closed":
                    k = gw_cut(c, y, clos[c][y]["unf"])
                elif kind == "oracle_plan":
                    k = (by[y][c] * np.maximum(0.0, capex[(c, y)] - oplan[y]) / capex[(c, y)]) if c == "Oracle" else np.zeros(N)
                elif kind == "fcf":
                    if y not in years:
                        k = np.zeros(N)
                    elif c == "Oracle":
                        k = by[y][c] * np.maximum(0.0, capex[(c, y)] - oplan[y]) / capex[(c, y)]
                    else:
                        k = gw_cut(c, y, share * (ccap[(c, y)] + div[(c, y)] - ocf[(c, y)]))
                else:
                    raise ValueError(kind)
                by_co[c][y] = k
                out[y] = out[y] + k
        return out, by_co

    # ---- per company and totals ----
    COMP = {}
    for c in CO:
        d = {
            "money_gw_p50": {y: by[y][c] for y in YRS},
            "capex_mode_b": {y: MI["buyers"][c]["capex_b"][y][1] for y in YRS},
            "capex_b_p10_p50_p90": {y: pct3(capex[(c, y)], 0) for y in YRS},
            "cash_capex_b_p50": {y: rh(np.median(ccap[(c, y)]), 0) for y in YRS},
            "ocf_b_p10_p50_p90": {y: pct3(ocf[(c, y)], 0) for y in YRS},
            "payouts_b_p50": {y: rh(np.median(div[(c, y)] + bfl[(c, y)]), 1) for y in YRS},
            "fcf_b_p10_p50_p90": {y: pct3(ocf[(c, y)] - ccap[(c, y)], 0) for y in YRS},
            "need_b_p10_p50_p90": {y: pct3(need[(c, y)], 0) for y in YRS},
            "capex_over_ocf_p50": {y: rh(np.median(ccap[(c, y)] / ocf[(c, y)]), 2) for y in YRS},
            "cash_above_floor_end_2026_b_p50": rh(np.median(np.maximum(0.0, cash0[c] - floor[c])), 0),
            "net_debt_end_2026_b_p50": rh(np.median(debt0[c] - cash0[c]), 0),
            "debt_room_b_p50": {y: rh(np.median(abil[c][y]["room"]), 0) for y in FWD},
            "net_debt_end_2028_b_p10_p50_p90": pct3(nd_path[(c, "2028")], 0),
            "net_debt_to_ocf_2028_p50": rh(np.median(nd_path[(c, "2028")] / ocf[(c, "2028")]), 2),
            "ability_unfunded_b_p50_p90": {y: [rh(np.percentile(abil[c][y]["unf"], 50), 1), rh(np.percentile(abil[c][y]["unf"], 90), 1)] for y in FWD},
            "ability_p_unfunded": {y: rh(np.mean(abil[c][y]["unf"] > 0.05), 3) for y in FWD},
            "closed_unfunded_b_p50_p90": {y: [rh(np.percentile(clos[c][y]["unf"], 50), 1), rh(np.percentile(clos[c][y]["unf"], 90), 1)] for y in FWD},
            "closed_p_unfunded": {y: rh(np.mean(clos[c][y]["unf"] > 0.05), 3) for y in FWD},
        }
        COMP[c] = d

    def ssum(dct, y, cos=CO):
        return sum(dct[(c, y)] for c in cos)

    five = {
        "capex_b_p10_p50_p90": {y: pct3(ssum(capex, y), 0) for y in YRS},
        "cash_capex_b_p10_p50_p90": {y: pct3(ssum(ccap, y), 0) for y in YRS},
        "ocf_b_p10_p50_p90": {y: pct3(ssum(ocf, y), 0) for y in YRS},
        "fcf_b_p10_p50_p90": {y: pct3(ssum(ocf, y) - ssum(ccap, y), 0) for y in YRS},
        "payouts_b_p50": {y: rh(np.median(ssum(div, y) + ssum(bfl, y)), 0) for y in YRS},
        "need_b_p10_p50_p90": {y: pct3(ssum(need, y), 0) for y in YRS},
        "need_2027_2028_b_p10_p50_p90": pct3(ssum(need, "2027") + ssum(need, "2028"), 0),
        "need_share_of_cash_capex_p50": {y: rh(np.median(ssum(need, y) / ssum(ccap, y)), 3) for y in FWD},
        "need_ig4_b_p10_p50_p90": {y: pct3(ssum(need, y, IG), 0) for y in FWD},
        "cash_above_floor_end_2026_b_p50": rh(np.median(sum(np.maximum(0.0, cash0[c] - floor[c]) for c in CO)), 0),
        "capex_over_ocf_p50": {y: rh(np.median(ssum(ccap, y) / ssum(ocf, y)), 2) for y in YRS},
        "money_gw_p50": {y: rh(sum(by[y][c] for c in CO), 2) for y in YRS},
        "money_gw_p50_all_buyers": {y: rh(tot[y], 2) for y in YRS},
        "share_of_money_gw": {y: rh(sum(by[y][c] for c in CO) / tot[y], 3) for y in YRS},
    }

    kinds = {}
    for cname, cz in P["cases"].items():
        if cname == "basis":
            continue
        key = (cz["kind"], tuple(cz.get("years", FWD)), float(cz.get("share", 1.0)))
        if key not in kinds:
            kinds[key] = cuts(cz["kind"], tuple(cz.get("years", FWD)), float(cz.get("share", 1.0)))

    # cut by company (P50 and P90 GW) for the main kinds
    cut_tbl = {}
    for label, key in (("ability", ("ability", FWD, 1.0)), ("closed", ("closed", FWD, 1.0)),
                       ("fcf_zero_2027_2028", ("fcf", ("2027", "2028"), 1.0))):
        if key in kinds:
            tot_k, byc = kinds[key]
            cut_tbl[label] = {"total_gw_p10_p50_p90": {y: pct3(tot_k[y], 2) for y in FWD},
                              "by_company_gw_p50": {c: {y: rh(np.median(byc[c][y]), 2) for y in FWD} for c in CO},
                              "p_any_cut": {y: rh(np.mean(tot_k[y] > 0.005), 3) for y in FWD}}

    # ---- cases through the chip inputs and the gap model (common random numbers), as in WP58-WP60 ----
    old_argv = sys.argv
    sys.argv = ["chip_inputs_v4.py", os.path.join(ROOT, "supply/accelerators/out/plan_2027.json"),
                os.path.join(ROOT, "supply/hbm/out/hbm_balance.json"), os.path.join(ROOT, "model/inputs/chip_inputs_v4.json"),
                os.path.join(ROOT, "model/results/_never_written.json")]
    try:
        C = exec_head(os.path.join(ROOT, "model/chip_inputs_v4.py"), 'with open(out_path, "w") as f:',
                      {"__file__": os.path.join(ROOT, "model/chip_inputs_v4.py"), "__name__": "chip_inputs_head"})
    finally:
        sys.argv = old_argv
    CIR = J("model/results/chip_inputs_v4.json")
    assert C["triple"](C["chip27"]) == CIR["chip27"], (C["triple"](C["chip27"]), CIR["chip27"])
    assert C["triple"](C["chip28"]) == CIR["chip28"], (C["triple"](C["chip28"]), CIR["chip28"])
    G = exec_head(os.path.join(ROOT, "model/gap_model_v4.py"), "R_BASE = simulate(BASE)",
                  {"__file__": os.path.join(ROOT, "model/gap_model_v4.py"), "__name__": "gap_model_head"})
    base_rows = G["summarize"](G["simulate"](G["BASE"]))
    ref = J("model/results/gap_results_v4.json")["base"]
    for a, b in zip(base_rows, ref):
        for k in ("chip_us", "power_ai", "gap", "cum_gap", "p_chips_bind", "idle_power_end", "p_idle_power_end"):
            assert a[k] == b[k], (a["year"], k, a[k], b[k])

    def variant(**kw):
        bp = G["BASE"]
        p = json.loads(json.dumps({k: v for k, v in bp.items() if k != "growth"}))
        p["growth"] = dict(bp["growth"])
        p.update(kw)
        return p

    cols = ("chip_us", "power_ai", "gap", "p_chips_bind", "idle_power_end")
    years = G["YEARS"]
    t27, t28 = years.index(2027), years.index(2028)
    bas = {yy: {k: base_rows[t][k] for k in cols} for yy, t in (("2027", t27), ("2028", t28))}
    cases = {}
    for cname, cz in P["cases"].items():
        if cname == "basis":
            continue
        tot_k, _ = kinds[(cz["kind"], tuple(cz.get("years", FWD)), float(cz.get("share", 1.0)))]
        k27 = float(np.percentile(tot_k["2027"], cz["pct"]))
        k28 = float(np.percentile(tot_k["2028"], cz["pct"]))
        f27 = 1.0 - k27 / tot["2027"]
        f28 = 1.0 - k28 / tot["2028"]
        c27 = np.minimum.reduce([C["purchases"], C["hbm_cap"], C["cowos_cap"], C["sub_cap"], C["logic_cap"], C["money27"] * f27])
        c28 = np.minimum(C["cap28"], C["money28"] * f28)
        tr27, tr28 = C["triple"](c27), C["triple"](c28)
        rows = G["summarize"](G["simulate"](variant(chip27=tuple(tr27), chip28=tuple(tr28))))
        cd = {"note": cz["note"], "cut_gw": {"2027": rh(k27, 2), "2028": rh(k28, 2)},
              "money_factor": {"2027": rh(f27, 4), "2028": rh(f28, 4)},
              "chip27_p50_p10_p90": tr27, "chip28_p50_p10_p90": tr28}
        for yy, t in (("2027", t27), ("2028", t28)):
            r = rows[t]
            cd[yy] = {k: r[k] for k in cols}
            cd[yy + "_delta"] = {"chip_us_p50": rh(r["chip_us"][1] - bas[yy]["chip_us"][1], 1),
                                 "gap_p50": rh(r["gap"][1] - bas[yy]["gap"][1], 1),
                                 "p_chips_bind_pts": rh(100 * (r["p_chips_bind"] - bas[yy]["p_chips_bind"]), 1),
                                 "idle_power_end_p50": rh(r["idle_power_end"][1] - bas[yy]["idle_power_end"][1], 1)}
        cases[cname] = cd

    ml = J("chain/out/chain.json")["step8_tokens"]["money_link"]["by_year"]["2028"]
    caps28, ample28 = ml["p_chips_limit_money_caps_chips"], ml["p_chips_limit_money_ample"]

    # ---- the 2027 cases in the reconciled view (WP57 grouping). The reconciliation runs the gap model on five power paths and four
    # chip paths. A case lowers our chip path's US P50 by d GW; under each power path its chance moves along the line from the recon's
    # 'ours' chip path to its 'low' path (linear in US chip GW, clipped to 0-1). The 'low' and money-ample paths and all weights are
    # kept. Check: under our power path the line gives close to the case's own gap-model run. ----
    RC = J("recon/out/recon.json")
    RW, MX, CP = RC["blends"]["reconciled"]["weights"], RC["p_chips_bind_by_world"], RC["worlds"]["paths"]["chip_us_p50"]
    MX = RC.get("p_chips_bind_by_world_6dp") or MX      # WP111: the six-decimal run shares, so the weighted views round once
    ml27 = J("chain/out/chain.json")["step8_tokens"]["money_link"]["by_year"]["2027"]
    w_amp = RW["chips"]["money_x1_3"] + RW["chips"]["at_capacity"]
    wl, wo = RW["chips"]["low"], RW["chips"]["ours"]
    p_low27 = sum(RW["power"][pk] * MX["2027"][pk]["low"] for pk in RW["power"])

    def recon27(d_us):
        t = -d_us / (CP["ours"][1] - CP["low"][1])
        by_pk = {pk: min(1.0, max(0.0, MX["2027"][pk]["ours"] + t * (MX["2027"][pk]["low"] - MX["2027"][pk]["ours"]))) for pk in RW["power"]}
        caps = (wl * p_low27 + wo * sum(RW["power"][pk] * by_pk[pk] for pk in RW["power"])) / (wl + wo)
        return (1 - w_amp) * caps + w_amp * ml27["p_chips_limit_money_ample"], caps, by_pk["ours"]

    assert abs(recon27(0.0)[0] - ml27["p_chips_limit_reconciled"]) < 0.002, (recon27(0.0)[0], ml27["p_chips_limit_reconciled"])
    rec27 = {"basis": ("E. WP57 grouping of the reconciliation (recon/out/recon.json): our chip path's US P50 falls by the case's 2027 change; "
                       "under each power path the chance moves along the line from the 'ours' to the 'low' chip path (US P50 %.1f and "
                       "%.1f GW); the 'low' and money-ample paths and all weights are kept." % (CP["ours"][1], CP["low"][1])),
             "now": ml27["p_chips_limit_reconciled"], "money_caps_side_now": ml27["p_chips_limit_money_caps_chips"],
             "money_ample_side": ml27["p_chips_limit_money_ample"], "by_case": {}}
    for cname, cd in cases.items():
        d_us = cd["2027_delta"]["chip_us_p50"]
        if d_us == 0:
            continue
        p_rec, caps, p_line_ours = recon27(d_us)
        rec27["by_case"][cname] = {"us_chips_2027_change_gw": d_us, "p_chips_limit_reconciled": rh(p_rec, 3),
                                   "money_caps_side": rh(caps, 3),
                                   "check_our_power_path": {"line": rh(p_line_ours, 3), "gap_model": cd["2027"]["p_chips_bind"]}}

    # ---- WP60 link: if the hosts build anyway and the labs pay only what their plans allow, the hosts' 2028 cash flow falls ----
    LP = J("supply/money/out/lab_payer_check.json")
    lab_adj = {}
    lab_short = {}
    for L, d in LP["labs"].items():
        sh = d["bill_b_p10_p50_p90"]["2028"][1] * max(0.0, 1.0 - d["coverage_scaled_p10_p50_p90"]["2028"][1])
        hosts = d["purchases_gw_p50_by_host"]["2028"]
        tot_h = sum(hosts.values())
        lab_short[L] = {"shortfall_b_p50": rh(sh, 0), "share_with_five": rh(sum(hosts.get(c, 0.0) for c in CO) / tot_h, 3)}
        for c in CO:
            lab_adj[(c, "2028")] = lab_adj.get((c, "2028"), 0.0) + sh * hosts.get(c, 0.0) / tot_h
    abil_l, nd_l = ability(lab_adj)
    k_l = sum(gw_cut(c, "2028", abil_l[c]["2028"]["unf"]) for c in CO)
    wp60_link = {
        "labs": lab_short,
        "five_2028_cash_flow_hit_b": rh(sum(lab_adj.values()), 0),
        "by_company_b": {c: rh(lab_adj.get((c, "2028"), 0.0), 1) for c in CO},
        "need_2028_with_hit_b_p50": rh(np.median(ssum(need, "2028") + sum(lab_adj.values())), 0),
        "ability_cut_2028_gw_p50_p90": [rh(np.percentile(k_l, 50), 2), rh(np.percentile(k_l, 90), 2)],
        "basis": ("E. Each lab's 2028 shortfall is WP60's P50 bill x (1 - its P50 scaled coverage); the part with the five follows the "
                  "lab's 2028 purchases by host. Taken off the hosts' 2028 operating cash flow; the ability test is run again."),
    }

    # ---- checks ----
    SP, LS, EP = P["sp_2027"], P["lseg_2027"], P["epoch_trend"]
    ep_ocf27 = sum(v for k, v in EP["ocf_q"].items() if k.startswith("2027"))
    ep_cap27 = sum(v for k, v in EP["capex_q"].items() if k.startswith("2027"))
    ls_ocf27 = LS["ocf_2025_b"] + LS["ocf_change_2025_2027_b"]
    ls_cap27 = LS["capex_2025_b"] + LS["capex_change_2025_2027_b"]
    w21 = MI["ws21_2029_2030"]["big5_ocf_2028_b"]
    raised = P["raised_2026"]["five_total_b"]
    need26 = ssum(need, "2026")
    checks = {
        "sp_2027_capex_b": {c: {"sp": SP["capex_b"][c], "ours_p10_p50_p90": (pct3(ccap[(c, "2027")], 0) if c == "Microsoft" else COMP[c]["capex_b_p10_p50_p90"]["2027"]),
                                "ours_basis": "cash capex" if c == "Microsoft" else "capex"} for c in CO},
        "sp_2027_capex_sum_b": {"sp": sum(SP["capex_b"].values()), "ours_p50": rh(np.median(ssum(capex, "2027", [c for c in CO if c != "Microsoft"]) + ccap[("Microsoft", "2027")]), 0)},
        "sp_2027_fcf_b": {c: {"sp": SP["fcf_b"][c], "ours_p10_p50_p90": COMP[c]["fcf_b_p10_p50_p90"]["2027"]} for c in SP["fcf_b"]},
        "lseg_2027_ocf_b": {"lseg": rh(ls_ocf27, 1), "ours_p10_p50_p90": five["ocf_b_p10_p50_p90"]["2027"]},
        "lseg_2027_cash_capex_b": {"lseg": rh(ls_cap27, 1), "ours_p10_p50_p90": five["cash_capex_b_p10_p50_p90"]["2027"]},
        "lseg_2027_fcf_b": {"lseg": rh(ls_ocf27 - ls_cap27, 1), "ours_p10_p50_p90": five["fcf_b_p10_p50_p90"]["2027"]},
        "epoch_trend_2027_b": {"ocf": rh(ep_ocf27, 1), "cash_capex": rh(ep_cap27, 1), "capex_over_ocf": rh(ep_cap27 / ep_ocf27, 2),
                               "ours_capex_over_ocf_p50": five["capex_over_ocf_p50"]["2027"]},
        "ws21_big5_ocf_2028_b": {"ws21": w21, "ours_p10_p50_p90": five["ocf_b_p10_p50_p90"]["2028"]},
        "need_2026_b_p10_p50_p90": pct3(need26, 0),
        "raised_2026_b": raised,
        "cash_built_2026_b_p50": rh(raised[1] - np.median(need26), 0),
        "factset_debt_share_of_capex": P["factset_debt_share"]["value"],
        "microsoft_fcf_2027_positive_share": rh(np.mean(ocf[("Microsoft", "2027")] - ccap[("Microsoft", "2027")] > 0), 3),
        "oracle_capex_over_plan_b_p50": {y: rh(np.median(capex[("Oracle", y)] - oplan[y]), 0) for y in FWD},
        "oracle_p_capex_above_plan": {y: rh(np.mean(capex[("Oracle", y)] > oplan[y]), 3) for y in FWD},
        "wp60_link_2028": wp60_link,
    }

    out = {
        "_about": P["_about"],
        "inputs": os.path.relpath(os.path.abspath(inp_path), ROOT),
        "companies": COMP,
        "five": five,
        "cuts": cut_tbl,
        "cases": {"base": {"2027": bas["2027"], "2028": bas["2028"]}, "cases": cases},
        "wp57_link_2028": {"p_chips_limit_money_caps": caps28, "p_chips_limit_money_ample": ample28,
                           "pts_per_10pts_off_ample_weight": rh(10 * (caps28 - ample28), 1)},
        "reconciled_2027": rec27,
        "checks": checks,
        "observed": P["observed"],
        "sources": P["sources"],
    }
    out.update(texts(out))
    os.makedirs(out_dir, exist_ok=True)
    with open(os.path.join(out_dir, "funding_check.json"), "w") as fh:
        json.dump(out, fh, indent=1)
    with open(os.path.join(out_dir, "funding_check.md"), "w") as fh:
        fh.write(markdown(out))
    return out


def texts(o):
    F5, CM, CK = o["five"], o["companies"], o["checks"]
    cs, bs = o["cases"]["cases"], o["cases"]["base"]
    ab, cl, c9 = cs["ability_p50"], cs["closed_p50"], cs["closed_p90"]
    a9 = cs["ability_p90"]
    z28, z2, h28 = cs["fcf_zero_2028"], cs["fcf_zero_2027_2028"], cs["fcf_half_2028"]
    nd = F5["need_b_p10_p50_p90"]
    m = F5["money_gw_p50_all_buyers"]
    b27, b28 = bs["2027"]["p_chips_bind"], bs["2028"]["p_chips_bind"]
    raised = CK["raised_2026_b"]
    sp = CK["sp_2027_capex_b"]
    W6 = CK["wp60_link_2028"]
    r1 = lambda x: rh(x, 1)
    clos_by = o["cuts"]["closed"]["by_company_gw_p50"]

    def lead(y):
        r = sorted(((v[y], c) for c, v in clos_by.items() if v[y] > 0.005), reverse=True)
        return " and ".join(c for _, c in r) if r else "none"

    def gw0(x):
        return "nil" if x < 0.05 else "%.1f GW" % r1(x)

    verdict = (
        "[I] The five big cloud buyers can fund our 2027-2028 capex; whether they choose to is the open question. Alphabet, Amazon, "
        "Microsoft, Meta and Oracle buy %s of the chips in our 2027 money view, and their capex on our view runs ahead of their "
        "operating cash flow. After dividends and the buybacks they keep, they need about $%dB of outside money in 2027 (P10-P90 "
        "$%d-%dB) and $%dB in 2028 ($%d-%dB): %s and %s of their cash capex, against 32%% paid with new debt in the 12 months to June "
        "2026. They raised about $%dB of bonds and stock in 2026 against a 2026 need of about $%dB, so they enter 2027 with about $%dB "
        "of cash above operating needs. With debt held to rating limits, the money they cannot raise is %s in 2027 and %s in 2028 at "
        "P50 (%s and %s at P90, Oracle). With bond and stock markets shut for both years, it is %.1f GW and %.1f GW (P90 %.1f GW and "
        "%.1f GW; 2027: %s; 2028: %s). The balance sheets do not cap chips."
        % (pc(F5["share_of_money_gw"]["2027"]), nd["2027"][1], nd["2027"][0], nd["2027"][2], nd["2028"][1], nd["2028"][0], nd["2028"][2],
           pc(F5["need_share_of_cash_capex_p50"]["2027"]), pc(F5["need_share_of_cash_capex_p50"]["2028"]),
           raised[1], CK["need_2026_b_p10_p50_p90"][1], F5["cash_above_floor_end_2026_b_p50"],
           gw0(ab["cut_gw"]["2027"]), gw0(ab["cut_gw"]["2028"]), gw0(a9["cut_gw"]["2027"]), gw0(a9["cut_gw"]["2028"]),
           r1(cl["cut_gw"]["2027"]), r1(cl["cut_gw"]["2028"]), r1(c9["cut_gw"]["2027"]), r1(c9["cut_gw"]["2028"]),
           lead("2027"), lead("2028")))
    verdict2 = (
        "[I] Choice is the risk. If the four IG names pay for capex and dividends from operating cash flow alone in 2028 (buybacks to "
        "zero, no new money) and Oracle builds at its guided pace, our 2028 money falls %.1f GW (%s) and the base chance that chips "
        "bind rises %.1f points (%s to %s); half that discipline takes %.1f GW. If they do it in 2027 as well, our 2027 money falls "
        "%.1f GW (%s) and the 2027 chance rises %.1f points (%s to %s). The signals so far run the other way: Alphabet and Amazon guide "
        "2027 capex up 'significantly' and 'meaningfully'; Alphabet and Meta stopped buybacks and sold stock rather than cut capex; "
        "Microsoft guides positive free cash flow for FY2027 and Oracle from the second half of FY2028. In the base model no case flips "
        "a year. In the reconciled view the 2027 case would take the 2027 chance that chips are the limit from %s to about %s, so the "
        "2027 lean would turn to chips (2028 already leans to chips). We keep the call and the 45%% money-ample weight; 2028 capex "
        "guidance (from the second half of 2027) is the test."
        % (r1(z28["cut_gw"]["2028"]), pc(z28["cut_gw"]["2028"] / m["2028"]), z28["2028_delta"]["p_chips_bind_pts"], pc(b28),
           pc(z28["2028"]["p_chips_bind"]), r1(h28["cut_gw"]["2028"]), r1(z2["cut_gw"]["2027"]), pc(z2["cut_gw"]["2027"] / m["2027"]),
           z2["2027_delta"]["p_chips_bind_pts"], pc(b27), pc(z2["2027"]["p_chips_bind"]),
           pc(o["reconciled_2027"]["now"]), pc(o["reconciled_2027"]["by_case"]["fcf_zero_2027_2028"]["p_chips_limit_reconciled"])))
    verdict3 = (
        "[F, secondary] / [I] Our 2027 capex for the five (%s, Microsoft on a cash basis) matches S&P Global's pre-Q3 estimate "
        "(%s) in total but not in mix: Alphabet %s against %s, Meta %s against %s. It is about %s above the July LSEG "
        "consensus, which had the five's 2027 free cash flow near zero; ours is %s before payouts (P50)."
        % (bn(CK["sp_2027_capex_sum_b"]["ours_p50"]), bn(CK["sp_2027_capex_sum_b"]["sp"]), bn(sp["Alphabet"]["ours_p10_p50_p90"][1]),
           bn(sp["Alphabet"]["sp"]), bn(sp["Meta"]["ours_p10_p50_p90"][1]), bn(sp["Meta"]["sp"]),
           bn(rh(CK["lseg_2027_cash_capex_b"]["ours_p10_p50_p90"][1] - CK["lseg_2027_cash_capex_b"]["lseg"], -1)),
           bn(F5["fcf_b_p10_p50_p90"]["2027"][1])))
    modes = {c: CM[c]["capex_mode_b"]["2027"] for c in CM}
    reading = [
        "[I] Q4 2026 calls (late January to early February 2027): 2027 capex guides at or above our modes (Alphabet $%dB, Amazon $%dB, "
        "Microsoft $%dB incl. finance leases, Meta $%dB) with buybacks still off support our view and its funding. A guide that holds "
        "capex near operating cash flow after dividends points to the 2027 choice case (%.1f GW)."
        % (modes["Alphabet"], modes["Amazon"], modes["Microsoft"], modes["Meta"], r1(z2["cut_gw"]["2027"])),
        "[I] Issuance in the first half of 2027: our view needs about $%dB of outside money in 2027. Use of Meta's $60B at-the-market "
        "program, more Alphabet stock or bonds, and Amazon's bond pace show the money arriving. A quiet half with no capex cut means "
        "cash on hand is paying, as our 'closed' case allows." % nd["2027"][1],
        "[I] Oracle: capex in its third and fourth FY2027 quarters (reported about March and June 2027) against its $61-71B a year "
        "pace. Our $%dB calendar medians sit above that pace (by about $%dB in 2027 and $%dB in 2028 at P50); customer-provided hardware "
        "may buy the difference outside Oracle's capex. Oracle at its pace takes %.1f GW off our 2027 money and %.1f GW off 2028."
        % (CM["Oracle"]["capex_mode_b"]["2027"], CK["oracle_capex_over_plan_b_p50"]["2027"], CK["oracle_capex_over_plan_b_p50"]["2028"],
           r1(cs["oracle_plan"]["cut_gw"]["2027"]), r1(cs["oracle_plan"]["cut_gw"]["2028"])),
        "[I] Ratings: a negative outlook at Meta (AA-) or a cut at Oracle below BBB- makes the debt limits bind earlier. Our 'ability' "
        "case already holds Oracle near 2.5x net debt to operating cash flow.",
    ]
    caveats = [
        "[E] The operating cash flow paths are ours, anchored on the 2026 results, S&P Global's 2027 estimates and the LSEG consensus. "
        "A 10%% miss on the five's 2027 cash flow moves the 2027 need by about $%dB; it does not change who can fund."
        % rh(F5["ocf_b_p10_p50_p90"]["2027"][1] / 10.0, 0),
        "[E] Leases are left out on both sides. Microsoft's capex includes finance leases, of which we count 80% as cash in the year; "
        "its $329.1B of signed data-centre leases, and the partner-funded campuses of Meta and Oracle, move building costs off the "
        "balance sheet. The chips are mostly paid in cash, so the money view does not change.",
        "[E] The debt limits (net debt of 1.0x operating cash flow for the AA-class names, 0.8x for Meta, 2.5x for Oracle) are ours. "
        "They decide the 'ability' case only for Oracle.",
        "[I] WP60 link: if the hosts build anyway and OpenAI and Anthropic pay only what their plans allow, the five's 2028 operating "
        "cash flow falls by about $%dB, the 2028 need rises to about $%dB, and the money the five cannot raise stays at %s (P50; %s at "
        "P90). If the hosts cut the build instead, that is WP60's cut, not an extra one."
        % (W6["five_2028_cash_flow_hit_b"], W6["need_2028_with_hit_b_p50"], gw0(W6["ability_cut_2028_gw_p50_p90"][0]),
           gw0(W6["ability_cut_2028_gw_p50_p90"][1])),
        "[E] A capex cut removes the same share of a company's AI chips. A company that cuts non-AI capex first (offices, general "
        "servers, fibre) loses fewer chips; one that cuts AI first loses more.",
        "[F, secondary] Sources differ on Microsoft: one summary of S&P Global says all six have negative free operating cash flow in "
        "2026 and 2027; another says Microsoft stays positive, as Microsoft itself guides for FY2027.",
    ]
    conviction = ("High that the five can fund our 2027-2028 capex: with markets shut the money they cannot raise is %.1f GW or less "
                  "in each year at P90, and they pre-funded 2027 in 2026. Medium-low on the choice: holding free cash flow at zero "
                  "in 2028 (%.1f GW) needs capex cuts that neither the companies' signals so far nor S&P Global (no recovery in free "
                  "cash flow before 2029) point to, but it is a real path if returns on the 2026-2027 build disappoint."
                  % (r1(max(c9["cut_gw"].values())), r1(z28["cut_gw"]["2028"])))
    return {"verdict": [verdict, verdict2, verdict3], "reading_rule": reading, "caveats": caveats, "conviction": conviction}


def markdown(o):
    L = ["# Hyperscaler funding check (WP61)", ""]
    L += o["verdict"]
    L += ["", "| Company | Year | Capex $B (P50) | Cash capex | OCF $B (P10 / P50 / P90) | Payouts | FCF $B (P50) | Need $B (P10 / P50 / P90) | Money GW (P50) |",
          "|---|---|---|---|---|---|---|---|---|"]
    for c, d in o["companies"].items():
        for y in YRS:
            L.append("| %s | %s | %d | %d | %d / %d / %d | %.1f | %d | %d / %d / %d | %.2f |" % (
                c, y, d["capex_b_p10_p50_p90"][y][1], d["cash_capex_b_p50"][y],
                d["ocf_b_p10_p50_p90"][y][0], d["ocf_b_p10_p50_p90"][y][1], d["ocf_b_p10_p50_p90"][y][2],
                d["payouts_b_p50"][y], d["fcf_b_p10_p50_p90"][y][1],
                d["need_b_p10_p50_p90"][y][0], d["need_b_p10_p50_p90"][y][1], d["need_b_p10_p50_p90"][y][2], d["money_gw_p50"][y]))
    L += ["", "| Company | Cash above floor end-2026 $B | Net debt end-2026 $B | Debt room 2027 $B | Net debt / OCF 2028 | Ability unfunded 2027 / 2028 $B (P90) | Closed unfunded 2027 / 2028 $B (P50; P90) |",
          "|---|---|---|---|---|---|---|"]
    for c, d in o["companies"].items():
        L.append("| %s | %d | %d | %d | %.2f | %.1f / %.1f | %.1f / %.1f; %.1f / %.1f |" % (
            c, d["cash_above_floor_end_2026_b_p50"], d["net_debt_end_2026_b_p50"], d["debt_room_b_p50"]["2027"],
            d["net_debt_to_ocf_2028_p50"], d["ability_unfunded_b_p50_p90"]["2027"][1], d["ability_unfunded_b_p50_p90"]["2028"][1],
            d["closed_unfunded_b_p50_p90"]["2027"][0], d["closed_unfunded_b_p50_p90"]["2028"][0],
            d["closed_unfunded_b_p50_p90"]["2027"][1], d["closed_unfunded_b_p50_p90"]["2028"][1]))
    L += ["", "Five: " + json.dumps(o["five"]), "", "Cuts: " + json.dumps(o["cuts"]), "", "Cases (base model, P50 change):", "",
          "| Case | Cut 2027 GW | Cut 2028 GW | Chips bind 2027 (pts) | Chips bind 2028 (pts) | US chips 2028 P50 (GW) | Idle power end-2028 P50 (GW) |",
          "|---|---|---|---|---|---|---|"]
    for cname, c in o["cases"]["cases"].items():
        L.append("| %s | %.2f | %.2f | %+.1f | %+.1f | %+.1f | %+.1f |" % (
            c["note"], c["cut_gw"]["2027"], c["cut_gw"]["2028"], c["2027_delta"]["p_chips_bind_pts"],
            c["2028_delta"]["p_chips_bind_pts"], c["2028_delta"]["chip_us_p50"], c["2028_delta"]["idle_power_end_p50"]))
    R7 = o["reconciled_2027"]
    L += ["", "Reconciled 2027 (WP57 grouping; now %.3f): " % R7["now"]
          + "; ".join("%s %+.1f GW -> %.3f (line at our power path %.3f, gap model %.3f)"
                      % (k, v["us_chips_2027_change_gw"], v["p_chips_limit_reconciled"], v["check_our_power_path"]["line"],
                         v["check_our_power_path"]["gap_model"]) for k, v in R7["by_case"].items())]
    L += ["", "Reading rule:"] + ["- " + r for r in o["reading_rule"]]
    L += ["", "Checks: " + json.dumps(o["checks"]), "", "Caveats:"] + ["- " + c for c in o["caveats"]]
    L += ["", "Conviction: " + o["conviction"], "", "Observed:"]
    for ob in o["observed"]:
        L.append("- %s: %s (%s; [%s]; %s)" % (ob["item"], ob["value"], ob["as_of"], ob["label"], ob["source"]))
    L += ["", "Sources:"] + ["- %s: %s" % (k, v) for k, v in o["sources"].items()]
    return "\n".join(L) + "\n"


if __name__ == "__main__":
    o = main(sys.argv[1], sys.argv[2])
    for c, d in o["companies"].items():
        print(c)
        for k, v in d.items():
            print("  ", k, json.dumps(v))
    print("FIVE", json.dumps(o["five"]))
    print("CUTS", json.dumps(o["cuts"]))
    for cname, c in o["cases"]["cases"].items():
        print(cname, json.dumps(c["cut_gw"]), json.dumps(c["money_factor"]), json.dumps(c["2027_delta"]), json.dumps(c["2028_delta"]))
    print("checks", json.dumps(o["checks"]))
    print()
    for t in o["verdict"] + o["reading_rule"] + o["caveats"] + [o["conviction"]]:
        print("-", t)
