"""WP60 (2026-12-19): who pays in the end - OpenAI's and Anthropic's 2026-2028 compute bills against their revenue and cash.

Question: about 37-40% of the AI chips that our money view buys in 2026-2028 serve OpenAI or Anthropic (WS18 shares).
Their hosts (Oracle, Microsoft, Amazon, Alphabet, the neoclouds, SpaceX/xAI) are paid by the labs, and the labs pay from
revenue and new money. Can the two labs' own plans pay the compute bill that our money view implies for them? If not,
how much of the 2027-2028 money falls away, and how much does the call move? What should the labs' results show?

Method ([E] except the reported revenues, burns, capacity and commitments, which are [F, secondary]):
1) Purchases for a lab by host and year = the host's money GW (P50, money_balance.json) x the lab's share of the host's
   chips (WS18 funder shares, drawn; the 2027-2028 shares also for 2026).
2) Live GW in a year = live at the end of 2025 + earlier purchases (those of the year before at the after-year share)
   + the year's purchases x the in-year share.
3) Bill (cash) = rented live GW x the host's rent per GW-year (WP59 contract values, scaled by the vintage's IT cost)
   + for chips the lab buys itself: the price in the year bought (the cash part) and the hosting opex while live; the
   financed part pays the 10%, 5-year break-even rent while live.
4) What a lab can pay = (revenue + cash burn) x the compute share of its cash spend (plan triangles).
5) Coverage = what the lab can pay / the bill. 2026 is the calibration year: per draw, the lab's spend is scaled so its
   2026 coverage is 1 (the 2026 bill was paid). With a fixed compute share the scaled coverage is the growth of the
   lab's spend from 2026 over the growth of its bill: a growth test, free of the 2026 level errors.
6) Money link: (bill - scaled spend) / the year's average cash cost per live GW = the excess live GW. The hosts cut that
   many GW of the lab's purchases in the same year (spare capacity replaces new buys one for one), spread over hosts by
   the lab's purchases with each, x the host's pass-through; 2027 first, then 2028 with the 2027 excess removed.
   Money factor = 1 - cut / money GW (P50).
7) Cases through the chip inputs (model/chip_inputs_v4.py) and the gap model (model/gap_model_v4.py) on their own draws
   (common random numbers), as in WP58-WP59. Both bases are reproduced exactly (checked); nothing is written to the
   model's results.
8) The revenue each lab needs in 2028 for a scaled coverage of 1 at its planned burn: the signpost.

Usage: python3 -I supply/money/lab_payer_check.py supply/money/inputs/lab_payer_inputs.json supply/money/out
(run from ai-power-vs-chips/). Writes lab_payer_check.json and lab_payer_check.md.
"""
import json
import os
import sys
from decimal import Decimal, ROUND_HALF_UP

import numpy as np
import os as _os, sys as _sys  # noqa: E401  WP109: one rounding rule for every script
_sys.path.insert(0, _os.path.join(_os.path.dirname(_os.path.abspath(__file__)), "..", "..", "lib"))
from hround import hq  # noqa: E402  (lib/hround.py: round half-up on a tie, as the doc does)

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
YRS = ("2026", "2027", "2028")
DIRECT = ("OpenAI (direct)", "Anthropic (direct)")


def rh(x, nd=2):
    q = Decimal(1).scaleb(-nd)
    return float(hq(Decimal(repr(float(x))), q))


def pc(x, sign=False):
    """A share as a whole percent, rounded half up."""
    d = hq(Decimal(repr(float(x))) * 100, Decimal(1))
    return ("%+d%%" if sign else "%d%%") % int(d)


def pct3(x, nd=2):
    return [rh(np.percentile(x, p), nd) for p in (10, 50, 90)]


def tri_u(u, lo, mode, hi):
    lo, mode, hi = float(lo), float(mode), float(hi)
    if hi <= lo:
        return np.full_like(u, lo, dtype=float)
    c = (mode - lo) / (hi - lo)
    return np.where(u < c, lo + np.sqrt(u * (hi - lo) * (mode - lo)), hi - np.sqrt((1 - u) * (hi - lo) * (hi - mode)))


def crf(r, n):
    return r / (1.0 - (1.0 + r) ** (-n))


def J(rel):
    return json.load(open(os.path.join(ROOT, rel)))


def exec_head(path, mark, ns):
    src = open(path, encoding="utf-8").read()
    i = src.index(mark)
    exec(compile(src[:i], path, "exec"), ns)
    return ns


def main(inp_path, out_dir):
    P = json.load(open(inp_path))
    CH = J("supply/chains/inputs/chains_inputs.json")
    MI = J("supply/money/inputs/money_inputs.json")
    MB = J("supply/money/out/money_balance.json")
    BK = J("supply/money/out/backlog_check.json")
    GR = J("supply/credit/out/gpu_rent_check.json")
    N = int(P["draws"])
    rng = np.random.default_rng(int(P["seed"]))
    labs = P["labs"]
    FS = CH["funder_shares"]
    by = MB["money_gw_by_buyer_p50"]
    tot = {y: sum(by[y].values()) for y in YRS}
    price = MB["price_per_facility_gw_b"]
    itm = GR["it_cost"]["b_per_facility_gw_mode"]
    vf = {y: itm[y] / itm["2027"] for y in YRS}
    R = P["rent"]
    D = P["direct"]
    T = P["timing"]
    PL = P["plans"]
    PT = P["pass_through"]

    # who serves whom: (host, lab) pairs with a WS18 share
    serve = {L: [b for b in FS if not b.startswith("_") and L in FS[b]] for L in labs}
    for L in labs:
        for b in serve[L]:
            assert b in by["2027"], b
            assert b in PT, b

    # common draws, in a fixed order
    U = {}
    for L in labs:
        for b in serve[L]:
            U[("share", b, L)] = rng.random(N)
    for k in ("lam", "mu", "it", "rent", "opex"):
        U[k] = rng.random(N)
    for L in labs:
        for k in ("base", "rev26", "rev2728", "burn26", "burn2728", "share", "drift"):
            U[(k, L)] = rng.random(N)
    for b in DIRECT:
        U[("fin", b)] = rng.random(N)
    for b in PT:
        if b != "basis":
            U[("pt", b)] = rng.random(N)

    share = {(b, L): tri_u(U[("share", b, L)], *FS[b][L]) for L in labs for b in serve[L]}
    lam = tri_u(U["lam"], *T["live_share_in_purchase_year"])
    mu = tri_u(U["mu"], *T["live_share_in_year_after"])
    opex = tri_u(U["opex"], *GR["opex"]["b_per_facility_gw_yr_p10_p50_p90"])
    rate = {s: tri_u(U["rent"], *BK["sellers"][s]["revenue_b_per_gw_yr_p10_p50_p90"]) for s in set(R["host_rate"].values())}
    host_rate = {b: rate[R["host_rate"][b]] for b in R["host_rate"]}
    base_rate = {L: sum(w * host_rate[h] for h, w in R["base_host_mix"][L].items()) * vf["2026"] for L in labs}
    base = {L: tri_u(U[("base", L)], *P["base_live_end_2025_gw"][L]) for L in labs}

    # chips the labs buy themselves: price per facility GW by platform mix (P50 shares), cash and financed parts
    dprice, be_rent, fin = {}, {}, {}
    for b in DIRECT:
        fin[b] = tri_u(U[("fin", b)], *D["financed_share"][b])
        for y in YRS:
            cu = MI["buyers"][b]["custom_share"][y][1]
            am = MI["buyers"][b]["amd_share"][y][1]
            nv = 1.0 - cu - am
            pr = (nv * tri_u(U["it"], *price["nvidia_%s" % y]) + cu * tri_u(U["it"], *price["custom_%s" % y])
                  + am * tri_u(U["it"], *price["amd_%s" % y]))
            dprice[(b, y)] = pr
            be_rent[(b, y)] = pr * crf(float(D["rate"]), int(D["years"])) + opex

    # plans
    rev, burn, csh = {}, {}, {}
    for L in labs:
        pl = PL[L]
        s26 = tri_u(U[("share", L)], *pl["compute_share_of_cash_spend"])
        dr = tri_u(U[("drift", L)], *pl["compute_share_change_2026_to_2028"])
        for i, y in enumerate(YRS):
            u_r = U[("rev26", L)] if y == "2026" else U[("rev2728", L)]
            u_b = U[("burn26", L)] if y == "2026" else U[("burn2728", L)]
            rev[(L, y)] = tri_u(u_r, *pl["revenue_b"][y])
            burn[(L, y)] = tri_u(u_b, *pl["burn_b"][y])
            csh[(L, y)] = np.clip(s26 + dr * i / 2.0, 0.3, 0.95)

    def adds_of(L):
        return {b: {y: share[(b, L)] * by[y][b] for y in YRS} for b in serve[L]}

    def bill_of(L, adds):
        """Cash bill and average live GW per year for lab L, given purchases by host and year."""
        bill, live = {}, {}
        for i, y in enumerate(YRS):
            lv = base[L].copy()
            bl = base[L] * base_rate[L]
            for b, a in adds.items():
                for j, yp in enumerate(YRS[:i + 1]):
                    w = lam if j == i else (mu if j == i - 1 else 1.0)
                    g = a[yp] * w
                    lv = lv + g
                    if b in DIRECT:
                        bl = bl + g * (fin[b] * be_rent[(b, yp)] + (1.0 - fin[b]) * opex)
                        if j == i:
                            bl = bl + a[yp] * (1.0 - fin[b]) * dprice[(b, yp)]
                    else:
                        bl = bl + g * host_rate[b] * vf[yp]
            bill[y], live[y] = bl, lv
        return bill, live

    def envelope(L, cap=None, floor=None):
        e = {}
        for y in YRS:
            bu = burn[(L, y)]
            if cap and y in cap:
                bu = np.minimum(bu, float(cap[y]))
            if floor and y in floor:
                bu = np.maximum(bu, float(floor[y]))
            e[y] = (rev[(L, y)] + bu) * csh[(L, y)]
        return e

    def excess_path(L, adds, env):
        """Excess GW and money cut (GW) in 2027 and 2028 for lab L; spend env per year."""
        out = {}
        a = {b: dict(v) for b, v in adds.items()}
        for y in ("2027", "2028"):
            bl, lv = bill_of(L, a)
            cost = bl[y] / lv[y]
            short = np.maximum(0.0, bl[y] - env[y])
            at = sum(a[b][y] for b in a)
            ex = np.minimum(at, short / cost)
            cut = np.zeros(N)
            for b in a:
                exb = ex * a[b][y] / at
                cut = cut + exb * ptd[b]
                a[b][y] = a[b][y] - exb
            out[y] = {"excess": ex, "cut": cut, "adds": at, "short": short, "bill": bl[y]}
        return out

    ptd = {b: tri_u(U[("pt", b)], *PT[b]) for b in PT if b != "basis"}

    LAB = {}
    cut_cal = {y: np.zeros(N) for y in ("2027", "2028")}
    cut_raw = {y: np.zeros(N) for y in ("2027", "2028")}
    ex_cal = {y: np.zeros(N) for y in ("2027", "2028")}
    adds_all = {y: np.zeros(N) for y in YRS}
    bill_all = {y: np.zeros(N) for y in YRS}
    env_all = {y: np.zeros(N) for y in YRS}
    envc_all = {y: np.zeros(N) for y in YRS}
    kcal = {}
    for L in labs:
        adds = adds_of(L)
        bill, live = bill_of(L, adds)
        env = envelope(L)
        kcal[L] = bill["2026"] / env["2026"]
        envc = {y: env[y] * kcal[L] for y in YRS}
        cov = {y: env[y] / bill[y] for y in YRS}
        covc = {y: envc[y] / bill[y] for y in YRS}
        xp = excess_path(L, adds, envc)
        xr = excess_path(L, adds, env)
        for y in ("2027", "2028"):
            cut_cal[y] += xp[y]["cut"]
            cut_raw[y] += xr[y]["cut"]
            ex_cal[y] += xp[y]["excess"]
        at = {y: sum(adds[b][y] for b in adds) for y in YRS}
        for y in YRS:
            adds_all[y] += at[y]
            bill_all[y] += bill[y]
            env_all[y] += env[y]
            envc_all[y] += envc[y]
        # revenue needed in 2028 for a scaled coverage of 1 at the planned burn; burn needed at the planned revenue
        rneed = {y: bill[y] / (csh[(L, y)] * kcal[L]) - burn[(L, y)] for y in ("2027", "2028")}
        bneed = {y: bill[y] / (csh[(L, y)] * kcal[L]) - rev[(L, y)] for y in ("2027", "2028")}
        direct = [b for b in adds if b in DIRECT][0]
        LAB[L] = {
            "purchases_gw_p50_by_host": {y: {b: rh(np.median(adds[b][y]), 2) for b in adds} for y in YRS},
            "purchases_gw_p10_p50_p90": {y: pct3(at[y], 2) for y in YRS},
            "share_of_money_gw_p50": {y: rh(np.median(at[y]) / tot[y], 3) for y in YRS},
            "live_gw_p10_p50_p90": {y: pct3(live[y], 1) for y in YRS},
            "bill_b_p10_p50_p90": {y: pct3(bill[y], 0) for y in YRS},
            "bill_cash_price_own_chips_b_p50": {y: rh(np.median(adds[direct][y] * (1.0 - fin[direct]) * dprice[(direct, y)]), 1)
                                                for y in YRS},
            "cash_cost_per_live_gw_b_p50": {y: rh(np.median(bill[y] / live[y]), 2) for y in YRS},
            "can_pay_b_p10_p50_p90": {y: pct3(env[y], 0) for y in YRS},
            "spend_b_p50": {y: rh(np.median(rev[(L, y)] + burn[(L, y)]), 0) for y in YRS},
            "bill_growth_2026_2028_p50": rh(np.median(bill["2028"] / bill["2026"]), 2),
            "spend_growth_2026_2028_p50": rh(np.median((rev[(L, "2028")] + burn[(L, "2028")]) / (rev[(L, "2026")] + burn[(L, "2026")])), 2),
            "coverage_raw_p10_p50_p90": {y: pct3(cov[y], 2) for y in YRS},
            "coverage_scaled_p10_p50_p90": {y: pct3(covc[y], 2) for y in ("2027", "2028")},
            "p_scaled_coverage_below_1": {y: rh(np.mean(covc[y] < 1.0), 3) for y in ("2027", "2028")},
            "spend_scale_2026_p10_p50_p90": pct3(kcal[L], 2),
            "excess_gw_p10_p50_p90": {y: pct3(xp[y]["excess"], 2) for y in ("2027", "2028")},
            "money_cut_gw_p10_p50_p90": {y: pct3(xp[y]["cut"], 2) for y in ("2027", "2028")},
            "revenue_needed_b_p10_p50_p90": {y: pct3(rneed[y], 0) for y in ("2027", "2028")},
            "revenue_plan_b_mode": {y: PL[L]["revenue_b"][y][1] for y in ("2027", "2028")},
            "revenue_needed_over_plan_mode_p50": {y: rh(np.median(rneed[y]) / PL[L]["revenue_b"][y][1], 2) for y in ("2027", "2028")},
            "burn_needed_b_p10_p50_p90": {y: pct3(bneed[y], 0) for y in ("2027", "2028")},
            "burn_plan_b_mode": {y: PL[L]["burn_b"][y][1] for y in ("2027", "2028")},
        }
        LAB[L]["_draws"] = {"cov": cov, "covc": covc, "bill": bill, "env": env, "envc": envc}

    both_cov = {y: env_all[y] / bill_all[y] for y in YRS}
    both_covc = {y: envc_all[y] / bill_all[y] for y in YRS}
    f = {y: 1.0 - cut_cal[y] / tot[y] for y in ("2027", "2028")}

    # cases with a burn cap (no new money) or a burn floor (new money), median cut
    cap_case = {}
    for cname, cz in P["cases"].items():
        if cname == "basis" or not ("burn_cap_b" in cz or "burn_floor_b" in cz):
            continue
        cc = {y: np.zeros(N) for y in ("2027", "2028")}
        for L in labs:
            adds = adds_of(L)
            bill, live = bill_of(L, adds)
            env = envelope(L, cz.get("burn_cap_b", {}).get(L), cz.get("burn_floor_b", {}).get(L))
            envc = {y: env[y] * kcal[L] for y in YRS}
            xp = excess_path(L, adds, envc)
            for y in ("2027", "2028"):
                cc[y] += xp[y]["cut"]
        cap_case[cname] = cc

    # cases through the chip inputs and the gap model (common random numbers), as in WP58-WP59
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
        src = cap_case[cname] if cname in cap_case else (cut_raw if cz["cut"] == "raw" else cut_cal)
        k27 = float(np.percentile(src["2027"], cz["pct"]))
        k28 = float(np.percentile(src["2028"], cz["pct"]))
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

    # checks against reported figures
    ck = P["checks"]
    A = LAB["Anthropic"]["_draws"]
    O_ = LAB["OpenAI"]["_draws"]
    ant_12m = 0.25 * A["bill"]["2026"] + 0.75 * A["bill"]["2027"]
    ant_dir = "Anthropic (direct)"
    adds_a = adds_of("Anthropic")
    ant_rent26 = A["bill"]["2026"] - adds_a[ant_dir]["2026"] * (1.0 - fin[ant_dir]) * dprice[(ant_dir, "2026")]
    oai_sum = O_["bill"]["2026"] + O_["bill"]["2027"] + O_["bill"]["2028"]
    oai_env_sum = O_["env"]["2026"] + O_["env"]["2027"] + O_["env"]["2028"]
    checks = {
        "anthropic_bill_12m_to_2027_09_b_p10_p50_p90": pct3(ant_12m, 0),
        "anthropic_commitments_12m_over_our_bill_p50": rh(ck["anthropic_commitments_12m_to_2027_09_b"] / np.median(ant_12m), 2),
        "anthropic_2026_bill_without_own_chip_purchases_b_p50": rh(np.median(ant_rent26), 1),
        "anthropic_epoch_q3_2026_rate_over_that_p50": rh(ck["anthropic_compute_q3_2026_annual_b"] / np.median(ant_rent26), 2),
        "openai_bill_2026_2028_b_p10_p50_p90": pct3(oai_sum, 0),
        "openai_can_pay_2026_2028_b_p10_p50_p90": pct3(oai_env_sum, 0),
        "openai_ft_compute_2026_2030_b": ck["openai_compute_2026_2030_b"],
        "openai_bill_2026_2028_share_of_ft_five_years_p50": rh(np.median(oai_sum) / ck["openai_compute_2026_2030_b"], 2),
        "lab_share_of_money_gw_p50": {y: rh(np.median(adds_all[y]) / tot[y], 3) for y in YRS},
        "pre_2026_capacity_bill_2028_b_p50": rh(np.median(sum(base[L] * base_rate[L] for L in labs)), 0),
    }

    out = {
        "_about": P["_about"],
        "inputs": os.path.relpath(os.path.abspath(inp_path), ROOT),
        "labs": {L: {k: v for k, v in LAB[L].items() if k != "_draws"} for L in labs},
        "both_labs": {
            "purchases_gw_p10_p50_p90": {y: pct3(adds_all[y], 2) for y in YRS},
            "money_gw_p50_all_buyers": {y: rh(tot[y], 2) for y in YRS},
            "bill_b_p10_p50_p90": {y: pct3(bill_all[y], 0) for y in YRS},
            "can_pay_b_p10_p50_p90": {y: pct3(env_all[y], 0) for y in YRS},
            "coverage_raw_p10_p50_p90": {y: pct3(both_cov[y], 2) for y in YRS},
            "coverage_scaled_p10_p50_p90": {y: pct3(both_covc[y], 2) for y in ("2027", "2028")},
            "p_scaled_coverage_below_1": {y: rh(np.mean(both_covc[y] < 1.0), 3) for y in ("2027", "2028")},
            "excess_gw_p10_p50_p90": {y: pct3(ex_cal[y], 2) for y in ("2027", "2028")},
            "money_cut_gw_p10_p50_p90": {y: pct3(cut_cal[y], 2) for y in ("2027", "2028")},
            "money_cut_raw_gw_p10_p50_p90": {y: pct3(cut_raw[y], 2) for y in ("2027", "2028")},
            "money_factor_p10_p50_p90": {y: pct3(f[y], 4) for y in ("2027", "2028")},
        },
        "cases": {"base": {"2027": bas["2027"], "2028": bas["2028"]}, "cases": cases},
        "wp57_link_2028": {"p_chips_limit_money_caps": caps28, "p_chips_limit_money_ample": ample28,
                           "pts_per_10pts_off_ample_weight": rh(10 * (caps28 - ample28), 1)},
        "checks": checks,
        "observed": P["observed"],
        "sources": P["sources"],
    }
    out.update(texts(out))
    os.makedirs(out_dir, exist_ok=True)
    with open(os.path.join(out_dir, "lab_payer_check.json"), "w") as fh:
        json.dump(out, fh, indent=1)
    with open(os.path.join(out_dir, "lab_payer_check.md"), "w") as fh:
        fh.write(markdown(out))
    return out


def texts(o):
    OA, AN, BL = o["labs"]["OpenAI"], o["labs"]["Anthropic"], o["both_labs"]
    cs, bs = o["cases"]["cases"], o["cases"]["base"]
    p50 = cs["p50"]
    ls = o["checks"]["lab_share_of_money_gw_p50"]
    c27, c28 = BL["coverage_scaled_p10_p50_p90"]["2027"], BL["coverage_scaled_p10_p50_p90"]["2028"]
    k27, k28 = BL["money_cut_gw_p10_p50_p90"]["2027"], BL["money_cut_gw_p10_p50_p90"]["2028"]
    b27, b28 = bs["2027"]["p_chips_bind"], bs["2028"]["p_chips_bind"]
    n27, n28 = p50["2027"]["p_chips_bind"], p50["2028"]["p_chips_bind"]
    m = o["both_labs"]["money_gw_p50_all_buyers"]
    verdict = (
        "[I] OpenAI's and Anthropic's own plans pay for most of our 2027 lab build and for about three quarters of our 2028 lab build. "
        "%s-%s of the chips our money buys in 2027-2028 serve the two labs (WS18 shares). On our money view their compute bills grow "
        "%.1fx (OpenAI) and %.1fx (Anthropic) from 2026 to 2028, to about $%dB and $%dB; their plans grow spend (revenue plus cash burn) "
        "%.1fx and %.1fx. Scaled so that each lab's 2026 bill is paid, the plans cover %.2f of the two labs' 2027 bill (%.2f-%.2f) and "
        "%.2f of the 2028 bill (%.2f-%.2f). OpenAI is short in both years (%.2f and %.2f); Anthropic pays for 2027 (%.2f) but not for 2028 "
        "(%.2f): its plan takes burn to about zero in 2028 while its own TPU purchases rise by more than half. If the hosts cut purchases for "
        "the capacity the labs cannot pay for, our money falls %.1f GW in 2027 (%s) and %.1f GW in 2028 (%s; %.1f-%.1f GW), and the base "
        "chance that chips bind rises %.1f points in 2027 (%s to %s) and %.1f points in 2028 (%s to %s). This supports money capping chips "
        "(our base); it flips no year."
        % (pc(ls["2027"])[:-1], pc(ls["2028"]), rh(OA["bill_growth_2026_2028_p50"], 1), rh(AN["bill_growth_2026_2028_p50"], 1),
           OA["bill_b_p10_p50_p90"]["2028"][1], AN["bill_b_p10_p50_p90"]["2028"][1],
           rh(OA["spend_growth_2026_2028_p50"], 1), rh(AN["spend_growth_2026_2028_p50"], 1),
           c27[1], c27[0], c27[2], c28[1], c28[0], c28[2],
           OA["coverage_scaled_p10_p50_p90"]["2027"][1], OA["coverage_scaled_p10_p50_p90"]["2028"][1],
           AN["coverage_scaled_p10_p50_p90"]["2027"][1], AN["coverage_scaled_p10_p50_p90"]["2028"][1],
           rh(k27[1], 1), pc(k27[1] / m["2027"]), rh(k28[1], 1), pc(k28[1] / m["2028"]), rh(k28[0], 1), rh(k28[2], 1),
           p50["2027_delta"]["p_chips_bind_pts"], pc(b27), pc(n27), p50["2028_delta"]["p_chips_bind_pts"], pc(b28), pc(n28)))
    verdict2 = (
        "[I] The plans pay for our 2028 lab build only if 2028 revenue reaches about $%dB at OpenAI (plan about $%dB) and $%dB at "
        "Anthropic (plan about $%dB), or if the labs raise and burn about $%dB and $%dB in 2028 (plans about $%dB and $%dB). Revenue has "
        "run ahead of plan before (OpenAI raised its 2026 revenue about 16%% during the year), and new money (OpenAI's IPO, targeted for "
        "2027) cuts the 2028 money loss to %.1f GW. "
        "We keep the call and the 45%% money-ample weight until the labs' 2027 results show which way it goes."
        % (OA["revenue_needed_b_p10_p50_p90"]["2028"][1], OA["revenue_plan_b_mode"]["2028"],
           AN["revenue_needed_b_p10_p50_p90"]["2028"][1], AN["revenue_plan_b_mode"]["2028"],
           OA["burn_needed_b_p10_p50_p90"]["2028"][1], AN["burn_needed_b_p10_p50_p90"]["2028"][1],
           OA["burn_plan_b_mode"]["2028"], AN["burn_plan_b_mode"]["2028"], rh(cs["new_money"]["cut_gw"]["2028"], 1)))
    reading = [
        "[I] OpenAI, 2027: our money view needs about $%dB of 2027 revenue at the planned $%dB burn (plan about $%dB), or about $%dB of "
        "burn at the planned revenue. Its IPO (targeted for the first half of 2027) and the revenue in its filing are the test. Revenue on a "
        "path toward $%dB, or a raise that funds a burn near $%dB, pays for our OpenAI build; a burn held near $%dB supports the cut "
        "(%.1f GW of money in 2027 and %.1f GW in 2028 at P50)."
        % (OA["revenue_needed_b_p10_p50_p90"]["2027"][1], OA["burn_plan_b_mode"]["2027"], OA["revenue_plan_b_mode"]["2027"],
           OA["burn_needed_b_p10_p50_p90"]["2027"][1], OA["revenue_needed_b_p10_p50_p90"]["2027"][1], OA["burn_needed_b_p10_p50_p90"]["2027"][1],
           OA["burn_plan_b_mode"]["2027"], rh(OA["money_cut_gw_p10_p50_p90"]["2027"][1], 1), rh(OA["money_cut_gw_p10_p50_p90"]["2028"][1], 1)),
        "[I] Anthropic, 2028: its first annual report as a public company (for 2026, due by about the end of March 2027) gives the "
        "commitments by year, the compute share and the cash. Guidance for 2028 revenue near $%dB, or a plan to keep burning about $%dB "
        "in 2028, pays for our 2028 build; a plan that holds burn near zero supports the cut (%.1f GW of 2028 money at P50)."
        % (AN["revenue_needed_b_p10_p50_p90"]["2028"][1], AN["burn_needed_b_p10_p50_p90"]["2028"][1], rh(AN["money_cut_gw_p10_p50_p90"]["2028"][1], 1)),
        "[I] Each 10 points taken off the money-ample weight adds %.1f points to the reconciled 2028 chance that chips are the limit "
        "(WP57). This test argues for less weight on the money-ample side; we keep 45%% until the labs' 2027 results show whether they "
        "beat their plans again." % o["wp57_link_2028"]["pts_per_10pts_off_ample_weight"],
    ]
    ck = o["checks"]
    caveats = [
        "[E] The labs' shares of each buyer's chips are WS18's (set for 2027-2028); 2026 uses the same shares.",
        "[E] The 2026 scaling assumes that the 2026 ratio of the labs' spend to our bill holds. If part of the 2026 gap is short-term compute "
        "bought at a premium (half of Anthropic's Q3 compute), the scaling is too harsh for 2027-2028: without it the 2028 cut is %.1f GW, "
        "not %.1f GW." % (rh(cs["raw_p50"]["cut_gw"]["2028"], 1), rh(p50["cut_gw"]["2028"], 1)),
        "[E] The plans are the labs' own, reported second hand. OpenAI's 2028 figures are our path between its 2027 plan and the FT's "
        "2030 figure; Anthropic's 2027 figures lie between its 2026 run rate and its 2028 projection.",
        "[E] One for one: a GW of capacity that a lab cannot pay for replaces a GW of new purchases in the same year. Hosts may instead "
        "carry the capacity idle, or re-let it at lower rents (WP58).",
        "[E] Rents are WP59's contract values (its P10-P90 used as a range). The labs' deals may carry discounts, prepayments or "
        "equity-for-compute terms that change the cash timing.",
        "[F, secondary] / [E] Anthropic's amended S-1 lists $69.8B due in the 12 months to September 2027: %s of our bill for that "
        "period ($%dB at P50); short-term compute fits the rest." % (pc(ck["anthropic_commitments_12m_over_our_bill_p50"]),
                                                                ck["anthropic_bill_12m_to_2027_09_b_p10_p50_p90"][1]),
        "[E] Capacity live before 2026 is kept through 2028 at the 2026 rent. If those older contracts run off by 2028, the two labs' "
        "2028 bill falls by up to $%dB (P50), %s of it." % (ck["pre_2026_capacity_bill_2028_b_p50"],
                                                         pc(ck["pre_2026_capacity_bill_2028_b_p50"] / BL["bill_b_p10_p50_p90"]["2028"][1])),
    ]
    conviction = ("Low-medium. The plans are reported second hand and change often (OpenAI's 2026 burn ran 80%% above plan); the shares "
                  "and the 2026 scaling are our estimates. The direction (the labs' plans pay for less than our 2028 lab build) holds in "
                  "%s of draws within the plan ranges and in all six cases; the size (%.1f-%.1f GW of 2028 money) does not."
                  % ("more than 99%" if BL["p_scaled_coverage_below_1"]["2028"] > 0.99 else pc(BL["p_scaled_coverage_below_1"]["2028"]),
                     rh(min(c["cut_gw"]["2028"] for c in cs.values()), 1),
                     rh(max(c["cut_gw"]["2028"] for c in cs.values()), 1)))
    return {"verdict": [verdict, verdict2], "reading_rule": reading, "caveats": caveats, "conviction": conviction}


def markdown(o):
    L = ["# Lab payer check (WP60)", ""]
    L += o["verdict"]
    L += ["", "| Lab | Year | Purchases GW (P50) | Live GW (P50) | Bill $B (P10-P50-P90) | Can pay $B (P50) | Coverage raw | Coverage scaled |",
          "|---|---|---|---|---|---|---|---|"]
    for lab, d in o["labs"].items():
        for y in YRS:
            sc = d["coverage_scaled_p10_p50_p90"].get(y)
            L.append("| %s | %s | %.2f | %.1f | %d-%d-%d | %d | %.2f | %s |" % (
                lab, y, d["purchases_gw_p10_p50_p90"][y][1], d["live_gw_p10_p50_p90"][y][1],
                d["bill_b_p10_p50_p90"][y][0], d["bill_b_p10_p50_p90"][y][1], d["bill_b_p10_p50_p90"][y][2],
                d["can_pay_b_p10_p50_p90"][y][1], d["coverage_raw_p10_p50_p90"][y][1],
                ("%.2f (%.2f-%.2f)" % (sc[1], sc[0], sc[2])) if sc else "1 (scaled)"))
    BL = o["both_labs"]
    L += ["", "Both labs: " + json.dumps(BL), "", "Cases (base model, P50 change):", "",
          "| Case | Cut 2027 GW | Cut 2028 GW | Chips bind 2027 (pts) | Chips bind 2028 (pts) | US chips 2028 P50 (GW) | Idle power end-2028 P50 (GW) |",
          "|---|---|---|---|---|---|---|"]
    for cname, c in o["cases"]["cases"].items():
        L.append("| %s | %.2f | %.2f | %+.1f | %+.1f | %+.1f | %+.1f |" % (
            c["note"], c["cut_gw"]["2027"], c["cut_gw"]["2028"], c["2027_delta"]["p_chips_bind_pts"],
            c["2028_delta"]["p_chips_bind_pts"], c["2028_delta"]["chip_us_p50"], c["2028_delta"]["idle_power_end_p50"]))
    L += ["", "Reading rule:"] + ["- " + r for r in o["reading_rule"]]
    L += ["", "Checks: " + json.dumps(o["checks"]), "", "Caveats:"] + ["- " + c for c in o["caveats"]]
    L += ["", "Conviction: " + o["conviction"], "", "Observed:"]
    for ob in o["observed"]:
        L.append("- %s: %s (%s; [%s]; %s)" % (ob["item"], ob["value"], ob["as_of"], ob["label"], ob["source"]))
    L += ["", "Sources:"] + ["- %s: %s" % (k, v) for k, v in o["sources"].items()]
    return "\n".join(L) + "\n"


if __name__ == "__main__":
    o = main(sys.argv[1], sys.argv[2])
    for L, d in o["labs"].items():
        print(L)
        for k, v in d.items():
            if k != "purchases_gw_p50_by_host":
                print("  ", k, json.dumps(v))
    print("BOTH", json.dumps(o["both_labs"], indent=0))
    for cname, c in o["cases"]["cases"].items():
        print(cname, json.dumps(c["cut_gw"]), json.dumps(c["money_factor"]), json.dumps(c["2027_delta"]), json.dumps(c["2028_delta"]))
    print("checks", json.dumps(o["checks"]))
