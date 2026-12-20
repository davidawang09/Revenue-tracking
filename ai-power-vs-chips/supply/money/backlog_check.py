"""WP59 (2026-12-18): the five cloud sellers' contracted backlog (RPO) against our 2027-2028 money.

Question: Microsoft, Alphabet (Google Cloud), Amazon (AWS), Oracle and CoreWeave hold about $2.6T of contracted backlog.
How much of the capacity that our money buys for them in 2026-2028 is already sold under contract? Do new bookings
keep pace with the 2028 build? If bookings stay at the latest quarter's pace, how much does the call move? What net
backlog adds per quarter should the next results show?

Method (all [E] except the reported backlogs, revenues and the Oracle-OpenAI contract, which are [F, secondary]):
1) AI backlog per seller = the backlog a year ago x its AI share then + the 12-month change x the AI share of the change.
2) Contract value per facility GW over the term T (by platform, 2027 vintage) = (IT cost per facility GW x CRF(10%, T)
   + opex per facility GW-year) x markup x T. IT costs: money_balance.json; opex: gpu_rent_check.json (WP58); the markup
   is anchored on Oracle-OpenAI ($300B, 4.5 GW, about 5 years) and the GB300 rents. Each seller's value per GW blends the
   platforms by its 2027 mix in GW (money_inputs.json, P50 shares and prices).
3) Capacity sold = AI backlog / contract value per GW (full-term equivalents). The contracted build = money GW by buyer
   (P50, money_balance.json) x the contracted share of the seller's AI capacity (CoreWeave: x its share of neocloud money).
4) Bookings: AI gross bookings = the change in AI backlog + AI revenue recognized; for Oracle's latest quarter, its
   reported new contracts. GW booked per year = bookings / contract value per GW; the 12-month pace and the latest
   quarter's pace (x4).
5) Coverage of the 2028 build: flow k (the main measure) = GW booked a year at a pace / the 2028 contracted build;
   upper-bound k = (capacity sold beyond the 2026-2027 build + one year of bookings at a pace) / the 2028 contracted
   build. Cases: the 2028 money ceiling x (1 + (k - 1) x contracted 2028 GW / money GW 2028), through the
   chip inputs (model/chip_inputs_v4.py) and the gap model (model/gap_model_v4.py) on their own draws (common random
   numbers). Both bases are reproduced exactly (checked); nothing is written to the model's results.
6) Signpost: the five sellers' net backlog adds per quarter that would sell the 2028 contracted build within a year.

Usage: python3 -I supply/money/backlog_check.py supply/money/inputs/backlog_inputs.json supply/money/out
(run from ai-power-vs-chips/). Writes backlog_check.json and backlog_check.md.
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


def rh(x, nd=2):
    q = Decimal(1).scaleb(-nd)
    return float(hq(Decimal(repr(float(x))), q))


def pc(x, sign=False):
    """A share as a whole percent, rounded half up."""
    d = hq(Decimal(repr(float(x))) * 100, Decimal(1))
    return ("%+d%%" if sign else "%d%%") % int(d)


def pct3(x, nd=2):
    return [rh(np.percentile(x, p), nd) for p in (10, 50, 90)]


def wb(x):
    """$B as a whole number with commas, rounded half up once; a value exactly on
    a rounding edge (x.5) shows one decimal, so CoreWeave's AI backlog of $132.5B
    does not read $133B, above its whole backlog (WP106)."""
    d = Decimal(repr(float(x)))
    nd = 1 if abs(d) % 1 == Decimal("0.5") else 0
    return "{:,.{}f}".format(hq(d, Decimal(1).scaleb(-nd)), nd)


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
    MI = J("supply/money/inputs/money_inputs.json")
    MB = J("supply/money/out/money_balance.json")
    GR = J("supply/credit/out/gpu_rent_check.json")
    N = int(P["draws"])
    rng = np.random.default_rng(int(P["seed"]))
    cv = P["contract_value"]
    vy = cv["vintage"]
    rate = float(cv["rate"])
    price = MB["price_per_facility_gw_b"]
    by = MB["money_gw_by_buyer_p50"]
    tot = {y: sum(by[y].values()) for y in YRS}

    # common draws, in a fixed order
    U = {k: rng.random(N) for k in ("it", "opex", "markup", "growth")}
    it = {p: tri_u(U["it"], *price["%s_%s" % (p, vy)]) for p in ("nvidia", "custom", "amd")}
    opex = tri_u(U["opex"], *GR["opex"]["b_per_facility_gw_yr_p10_p50_p90"])
    mk = tri_u(U["markup"], *cv["markup"])
    gfac = tri_u(U["growth"], *cv["revenue_growth_factor_12m"])

    S_OUT, A = {}, {}
    for name, S in P["sellers"].items():
        u = {k: rng.random(N) for k in ("ago", "chg", "rev", "con", "term", "buyer", "resold")}
        ser = S["series_b"]
        B, Bq, By = ser[S["latest"]], ser[S["quarter_ago"]], ser[S["year_ago"]]
        d12, dq = B - By, B - Bq
        s_ago = tri_u(u["ago"], *S["ai_share_year_ago"])
        s_chg = tri_u(u["chg"], *S["ai_share_of_change"])
        ai_stock = By * s_ago + d12 * s_chg
        ai_rev_q = tri_u(u["rev"], *S["ai_revenue_q_b"])
        T = tri_u(u["term"], *S["term_years"])
        bu = MI["buyers"][S["money_buyer"]]
        cs, ams = bu["custom_share"][vy][1], bu["amd_share"][vy][1]
        gw = {"nvidia": (1 - cs - ams) / price["nvidia_" + vy][1], "custom": cs / price["custom_" + vy][1],
              "amd": ams / price["amd_" + vy][1]}
        w = {p: v / sum(gw.values()) for p, v in gw.items()}
        V = sum(w[p] * (it[p] * crf(rate, T) + opex) * mk * T for p in w)    # $B of contract per facility GW
        R = V / T                                                             # $B per facility GW-year
        resold = tri_u(u["resold"], *S["resold_neocloud_contract_b"]) / V if "resold_neocloud_contract_b" in S else 0.0
        gw_stock = ai_stock / V - resold
        g12 = d12 * s_chg + 4 * ai_rev_q * gfac
        gq_net = dq * s_chg + ai_rev_q
        gq = S["gross_new_contracts_q_b"] * s_chg if "gross_new_contracts_q_b" in S else gq_net
        gw12, gwq, gwq_net = g12 / V - resold, 4 * gq / V, 4 * gq_net / V
        sb = tri_u(u["buyer"], *S["share_of_buyer_money"]) if "share_of_buyer_money" in S else 1.0
        con = tri_u(u["con"], *S["contracted_share_of_ai_gw"])
        add = {y: by[y][S["money_buyer"]] * sb * con for y in YRS}
        surplus = gw_stock - add["2026"] - add["2027"]
        A[name] = dict(B=B, d12=d12, dq=dq, ai_stock=ai_stock, s_chg=s_chg, ai_rev_q=ai_rev_q, V=V, R=R, gw_stock=gw_stock,
                       g12=g12, gq=gq, gw12=gw12, gwq=gwq, gwq_net=gwq_net, add=add, surplus=surplus)
        S_OUT[name] = {
            "what": S["what"], "as_of": S["latest"], "backlog_b": B, "change_12m_b": rh(d12, 1), "change_q_b": rh(dq, 1),
            "ai_backlog_b_p10_p50_p90": pct3(ai_stock, 4), "ai_share_p50": rh(np.median(ai_stock / B), 3),
            "platform_mix_gw_2027": {p: rh(v, 3) for p, v in w.items()},
            "contract_value_b_per_gw_p10_p50_p90": pct3(V, 1), "revenue_b_per_gw_yr_p10_p50_p90": pct3(R, 2),
            "gw_sold_p10_p50_p90": pct3(gw_stock, 1),
            "resold_neocloud_gw_p50": rh(np.median(resold), 2) if "resold_neocloud_contract_b" in S else 0.0,
            "contracted_build_gw_p50": {y: rh(np.median(add[y]), 2) for y in YRS},
            "sold_beyond_2026_2027_build_gw_p10_p50_p90": pct3(surplus, 1),
            "ai_bookings_12m_b_p10_p50_p90": pct3(g12, 0), "ai_bookings_latest_q_b_p10_p50_p90": pct3(gq, 0),
            "gw_booked_per_yr_12m_pace_p10_p50_p90": pct3(gw12, 1), "gw_booked_per_yr_latest_q_pace_p10_p50_p90": pct3(gwq, 1),
            "k_flow_2028_latest_q_pace_p50": rh(np.median(gwq / add["2028"]), 2),
            "k_flow_2028_12m_pace_p50": rh(np.median(gw12 / add["2028"]), 2),
            "k_upper_2028_latest_q_pace_p50": rh(np.median((surplus + gwq) / add["2028"]), 2),
            "basis": S["basis"]}

    def tsum(key, y=None):
        return sum((A[n][key][y] if y else A[n][key]) for n in A)

    B_all = sum(A[n]["B"] for n in A)
    d12_all, dq_all = sum(A[n]["d12"] for n in A), sum(A[n]["dq"] for n in A)
    ai_all, gw_all = tsum("ai_stock"), tsum("gw_stock")
    add_all = {y: tsum("add", y) for y in YRS}
    sur_all = tsum("surplus")
    gw12_all, gwq_all, gwq_net_all = tsum("gw12"), tsum("gwq"), tsum("gwq_net")
    k_q, k_12 = gwq_all / add_all["2028"], gw12_all / add_all["2028"]
    k_qu = (sur_all + gwq_all) / add_all["2028"]
    k_q_net = gwq_net_all / add_all["2028"]
    cover_2627 = gw_all / (add_all["2026"] + add_all["2027"])
    V_avg = sum(A[n]["gw_stock"] * A[n]["V"] for n in A) / gw_all
    rev_q_all = tsum("ai_rev_q")
    s_bar = sum(A[n]["d12"] * A[n]["s_chg"] for n in A) / d12_all
    need_gross_q = add_all["2028"] / 4 * V_avg
    need_net_q = (need_gross_q - rev_q_all) / s_bar
    per_100b = 100 / V_avg
    v_nv = (it["nvidia"] * crf(rate, 5) + opex) * mk * 5
    v_cu = (it["custom"] * crf(rate, 5) + opex) * mk * 5

    # cases through the chip inputs and the gap model (common random numbers), as in WP58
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
        base = G["BASE"]
        p = json.loads(json.dumps({k: v for k, v in base.items() if k != "growth"}))
        p["growth"] = dict(base["growth"])
        p.update(kw)
        return p

    cols = ("chip_us", "power_ai", "gap", "p_chips_bind", "idle_power_end")
    years = G["YEARS"]
    t28 = years.index(2028)
    b28 = {k: base_rows[t28][k] for k in cols}
    add28_p50 = float(np.median(add_all["2028"]))
    cases = {}
    for cname, cz in P["cases"].items():
        if cname == "basis":
            continue
        kk = float(np.percentile(k_qu if cz["k"] == "upper" else (k_q if cz["pace"] == "q3" else k_12), cz["pct"]))
        f28 = 1 + (kk - 1) * add28_p50 / tot["2028"]
        c28 = np.minimum(C["cap28"], C["money28"] * f28)
        tr = C["triple"](c28)
        rows = G["summarize"](G["simulate"](variant(chip28=tuple(tr))))
        r = rows[t28]
        cases[cname] = {"note": cz["note"], "k_kind": cz["k"], "k": rh(kk, 3), "money_factor_2028": rh(f28, 4), "chip28_p50_p10_p90": tr,
                        "2028": {k: r[k] for k in cols},
                        "2028_delta": {"chip_us_p50": rh(r["chip_us"][1] - b28["chip_us"][1], 1),
                                       "gap_p50": rh(r["gap"][1] - b28["gap"][1], 1),
                                       "p_chips_bind_pts": rh(100 * (r["p_chips_bind"] - b28["p_chips_bind"]), 1),
                                       "idle_power_end_p50": rh(r["idle_power_end"][1] - b28["idle_power_end"][1], 1)}}

    ml = J("chain/out/chain.json")["step8_tokens"]["money_link"]["by_year"]["2028"]
    caps28, ample28 = ml["p_chips_limit_money_caps_chips"], ml["p_chips_limit_money_ample"]

    out = {
        "_about": P["_about"],
        "inputs": os.path.relpath(os.path.abspath(inp_path), ROOT),
        "sellers": S_OUT,
        "five_sellers": {
            "backlog_b": rh(B_all, 1), "change_12m_b": rh(d12_all, 1), "change_latest_q_b": rh(dq_all, 1),
            "change_per_q_avg_12m_b": rh(d12_all / 4, 2),
            "ai_backlog_b_p10_p50_p90": pct3(ai_all, 4), "ai_share_p50": rh(np.median(ai_all / B_all), 3),
            "gw_sold_p10_p50_p90": pct3(gw_all, 1),
            "contracted_build_gw_p10_p50_p90": {y: pct3(add_all[y], 1) for y in YRS},
            "money_gw_p50_all_buyers": {y: rh(tot[y], 2) for y in YRS},
            "contracted_share_of_money_gw_p50": {y: rh(np.median(add_all[y]) / tot[y], 3) for y in YRS},
            "cover_of_2026_2027_build_p10_p50_p90": pct3(cover_2627, 2),
            "sold_beyond_2026_2027_build_gw_p10_p50_p90": pct3(sur_all, 1),
            "gw_booked_per_yr_12m_pace_p10_p50_p90": pct3(gw12_all, 1),
            "gw_booked_per_yr_latest_q_pace_p10_p50_p90": pct3(gwq_all, 1),
            "gw_booked_per_yr_latest_q_pace_oracle_net_of_removals_p10_p50_p90": pct3(gwq_net_all, 1),
            "k_flow_2028_latest_q_pace_p10_p50_p90": pct3(k_q, 2), "k_flow_2028_12m_pace_p10_p50_p90": pct3(k_12, 2),
            "k_flow_2028_latest_q_pace_oracle_net_p10_p50_p90": pct3(k_q_net, 2),
            "k_upper_2028_latest_q_pace_p10_p50_p90": pct3(k_qu, 2),
            "p_k_flow_below_1_latest_q_pace": rh(float((k_q < 1).mean()), 3), "p_k_flow_below_1_12m_pace": rh(float((k_12 < 1).mean()), 3),
            "p_k_flow_below_1_latest_q_pace_oracle_net": rh(float((k_q_net < 1).mean()), 3),
            "change_latest_q_b_four_without_oracle": rh(dq_all - A["Oracle"]["dq"], 1),
            "contract_value_b_per_gw_avg_p10_p50_p90": pct3(V_avg, 1),
            "gw_per_100b_of_ai_bookings_p10_p50_p90": pct3(per_100b, 2),
            "contract_value_5yr_b_per_gw_nvidia_custom_p50": [rh(np.median(v_nv), 1), rh(np.median(v_cu), 1)],
            "contract_per_dollar_of_it_5yr_nvidia_custom_p50": [rh(np.median(v_nv / it["nvidia"]), 2), rh(np.median(v_cu / it["custom"]), 2)],
            "ai_revenue_q_b_p10_p50_p90": pct3(rev_q_all, 0),
            "signpost_net_adds_needed_per_q_b_p10_p50_p90": pct3(need_net_q, 0),
        },
        "cases": {"base_2028": b28, "cases": cases, "basis": P["cases"]["basis"]},
        "wp57_link_2028": {"p_chips_limit_money_caps": caps28, "p_chips_limit_money_ample": ample28,
                           "pts_per_10pts_off_ample_weight": rh(10 * (caps28 - ample28), 1)},
        "observed": P["observed"],
        "sources": P["sources"],
    }
    F = out["five_sellers"]
    out["checks"] = {
        "oracle_openai_b_per_gw_yr": rh(300 / 4.5 / 5, 2),
        "revenue_b_per_gw_yr_nvidia_5yr_p50": rh(np.median(v_nv) / 5, 2),
        "ai_revenue_vs_contracted_gw_in_service": "AI revenue of about ${:.0f}B a quarter at about ${:.1f}B per GW-year is "
        "{:.1f} GW of contracted AI capacity in service (P50)".format(np.median(rev_q_all), np.median(V_avg / 5),
                                                                     np.median(rev_q_all * 4 / (V_avg / 5))),
    }
    ms, cz = S_OUT["Microsoft"], out["cases"]["cases"]
    cnt = {y: np.median(add_all[y]) for y in YRS}
    x = dict(
        B=wb(B_all), aish=pc(F["ai_share_p50"]), aib=wb(F["ai_backlog_b_p10_p50_p90"][1]), d12=rh(d12_all, 0),
        vnv=F["contract_value_5yr_b_per_gw_nvidia_custom_p50"][0], vcu=F["contract_value_5yr_b_per_gw_nvidia_custom_p50"][1],
        gw=F["gw_sold_p10_p50_p90"][1], cov=F["cover_of_2026_2027_build_p10_p50_p90"][1],
        b2627=rh(np.median(add_all["2026"] + add_all["2027"]), 1),
        sur=F["sold_beyond_2026_2027_build_gw_p10_p50_p90"][1], p12=F["gw_booked_per_yr_12m_pace_p10_p50_p90"][1],
        pq=F["gw_booked_per_yr_latest_q_pace_p10_p50_p90"][1], b28=rh(cnt["2028"], 1),
        k12=F["k_flow_2028_12m_pace_p10_p50_p90"][1], kq=F["k_flow_2028_latest_q_pace_p10_p50_p90"][1],
        pk1=pc(F["p_k_flow_below_1_latest_q_pace"]), dq=cz["q3_pace_p50"]["2028_delta"]["p_chips_bind_pts"],
        dq10=cz["q3_pace_p10"]["2028_delta"]["p_chips_bind_pts"],
        d12p=cz["pace_12m_p50"]["2028_delta"]["p_chips_bind_pts"], c12=cz["pace_12m_p50"]["2028_delta"]["chip_us_p50"],
        msq=ms["gw_booked_per_yr_latest_q_pace_p10_p50_p90"][1], msb=ms["contracted_build_gw_p50"]["2028"],
        need=F["signpost_net_adds_needed_per_q_b_p10_p50_p90"], dqa=rh(dq_all, 0), dq4=rh(F["change_latest_q_b_four_without_oracle"], 0),
        avg=rh(d12_all / 4, 0), pp=out["wp57_link_2028"]["pts_per_10pts_off_ample_weight"],
        cs28=pc(F["contracted_share_of_money_gw_p50"]["2028"]), pqn=F["gw_booked_per_yr_latest_q_pace_oracle_net_of_removals_p10_p50_p90"][1],
        kqn=F["k_flow_2028_latest_q_pace_oracle_net_p10_p50_p90"][1], rs=ms["resold_neocloud_gw_p50"],
        msh=pc(by["2028"]["Microsoft"] / tot["2028"]), per100=F["gw_per_100b_of_ai_bookings_p10_p50_p90"][1],
        cpd=F["contract_per_dollar_of_it_5yr_nvidia_custom_p50"][0])
    out["verdict"] = (
        "[I] The cloud backlog supports our 2027-2028 money for the five cloud sellers; it shows no shortfall. "
        "Microsoft, Alphabet, Amazon, Oracle and CoreWeave held ${B}B of contracted backlog at their latest quarter, "
        "{aish} of it AI (${aib}B), up ${d12:,.0f}B in 12 months. At contract values built from our own costs "
        "(${vnv:.0f}B per GW for 5 years of Nvidia capacity, ${vcu:.0f}B for custom chips) the AI backlog pays for {gw:.1f} GW "
        "on full contracts: {cov:.2f}x the {b2627:.1f} GW that our money builds for these sellers under contract in 2026-2027, "
        "so {sur:.1f} GW is already sold into 2028. Net adds slowed to ${dqa:.0f}B in the latest quarter from ${avg:.0f}B a quarter "
        "over the year. Bookings ran at {p12:.1f} GW a year over 12 months and {pq:.1f} GW a year in "
        "the latest quarter, against a 2028 contracted build of {b28:.1f} GW ({k12:.2f}x and {kq:.2f}x). At the latest pace the "
        "chance that chips are the limit in 2028 moves {dq:+.1f} points (base model; {dq10:+.1f} at the P10 of that pace); back "
        "at the 12-month pace, {d12p:+.1f} points, with {c12:+.1f} GW of US chips. So the risk this test shows for 2028 is on the "
        "money-ample side. Microsoft is the weak seller: its RPO was flat "
        "in the latest quarter and it books about {msq:.1f} GW a year against a {msb:.1f} GW contracted 2028 build.").format(**x)
    out["reading_rule"] = [
        "[I] Signpost: net backlog adds of about ${n1:.0f}B a quarter across the five sellers (${n0:.0f}-{n2:.0f}B) keep bookings "
        "level with the 2028 contracted build. The latest quarter added ${dqa:.0f}B (the four without Oracle ${dq4:.0f}B; Oracle "
        "-$26B net, with $42B of new contracts). Two more quarters below about ${n0:.0f}B support money short of the 2028 build "
        "for these sellers (our base: money caps chips). Two quarters back near the 12-month average (${avg:.0f}B) support the "
        "money-ample side, where power is more often the limit in 2028.".format(n0=x["need"][0], n1=x["need"][1], n2=x["need"][2], **x),
        "[I] Read Microsoft on its own ({msh} of the 2028 money GW). If its commercial RPO stays flat for two more quarters, its "
        "2028 AI capex goes to its own use (Copilot, its own models) or falls short of our money.".format(**x),
        "[I] Each 10 points moved onto the money-ample weight takes about {pp:.1f} points off the reconciled 2028 chance that chips "
        "are the limit (WP57); 2028 changes to power only at a money-ample weight of {be:.0%}, against {w:.0%} now.".format(
            be=J("chain/out/chain.json")["step8_tokens"]["money_link"]["by_year"]["2028"]["money_ample_weight_for_one_half"],
            w=J("chain/out/chain.json")["step8_tokens"]["money_link"]["weights"]["money_ample"], **x),
        "[I] Rule of thumb: $100B of AI bookings pays for about {per100:.2f} GW on full contracts; each $1 of Nvidia cluster capex "
        "sold to a third party needs about ${cpd:.2f} of 5-year contracts.".format(**x),
    ]
    out["caveats"] = [
        "[E] The test covers the contracted part of the five sellers' build, {cs28} of the 2028 money GW. Meta, SpaceX/xAI, the "
        "labs' own chips, sovereign buyers, other neoclouds and the sellers' own use are outside it.".format(**x),
        "[E] Full-term equivalents: older contracts have fewer years left, so the stock understates the GW in service under "
        "contract; part of the stock also pays for chips bought before 2026, which the 2026-2027 build leaves out. The two "
        "errors run in opposite directions.",
        "[E] Contract value per GW rests on our IT costs and a markup anchored on Oracle-OpenAI and the GB300 rents; an error of "
        "10% in it moves every GW figure here by about 10%.",
        "[E] A seller that books more than its contracted build (Alphabet, Amazon) may sell more of the same capacity to others "
        "instead of building more, so k above 1 is an upper bound on extra money.",
        "[F, secondary] Oracle's -$26B includes contracts removed under the November remote-access rule. Counted as negative "
        "bookings, the latest quarter books {pqn:.1f} GW a year (k {kqn:.2f}).".format(**x),
        "[E] Microsoft rents neocloud capacity (Nscale, Nebius, IREN, CoreWeave) to serve part of its backlog; {rs:.1f} GW comes "
        "off Microsoft's GW sold and its 12-month bookings so that capacity is not counted twice.".format(**x),
    ]
    out["conviction"] = ("Medium-low. The backlogs are reported; the AI shares, contracted shares and contract values are our "
                         "estimates (each about +/-15-25%). The test covers a third of the 2028 money.")

    os.makedirs(out_dir, exist_ok=True)
    with open(os.path.join(out_dir, "backlog_check.json"), "w") as f:
        json.dump(out, f, indent=1)

    M = ["# The five cloud sellers' backlog against our 2027-2028 money (WP59, 2026-12-18)", "", out["verdict"], "",
         "| Seller | As of | Backlog $B | 12-month change | Latest quarter | AI part P50 | GW sold P50 | Contracted build 2026 / 2027 / 2028 GW | Sold beyond 2026-27 build | GW booked a year: 12-month pace / latest quarter | Flow k 2028: latest quarter / 12-month |",
         "|---|---|---|---|---|---|---|---|---|---|---|"]
    for n, s in S_OUT.items():
        cb = s["contracted_build_gw_p50"]
        M.append("| {} | {} | {} | {:+.1f} | {:+.1f} | {} | {} | {} / {} / {} | {} | {} / {} | {} / {} |".format(
            n, s["as_of"], s["backlog_b"], s["change_12m_b"], s["change_q_b"], wb(s["ai_backlog_b_p10_p50_p90"][1]),
            s["gw_sold_p10_p50_p90"][1], cb["2026"], cb["2027"], cb["2028"], s["sold_beyond_2026_2027_build_gw_p10_p50_p90"][1],
            s["gw_booked_per_yr_12m_pace_p10_p50_p90"][1], s["gw_booked_per_yr_latest_q_pace_p10_p50_p90"][1],
            s["k_flow_2028_latest_q_pace_p50"], s["k_flow_2028_12m_pace_p50"]))
    M += ["", "Five sellers: " + json.dumps(F), "", "Cases (2028, base model):", "",
          "| Case | k | Money factor 2028 | US chips P50 (GW) | Gap P50 (GW) | P(chips the limit) | Change (points) | Idle power end-2028 P50 |",
          "|---|---|---|---|---|---|---|---|",
          "| Base | - | 1 | {} | {} | {:.1%} | 0 | {} |".format(b28["chip_us"][1], b28["gap"][1], b28["p_chips_bind"], b28["idle_power_end"][1])]
    for cname, c in cases.items():
        M.append("| {} | {} | {} | {} | {} | {:.1%} | {:+.1f} | {} |".format(
            cname.replace("_", " "), c["k"], c["money_factor_2028"], c["2028"]["chip_us"][1], c["2028"]["gap"][1],
            c["2028"]["p_chips_bind"], c["2028_delta"]["p_chips_bind_pts"], c["2028"]["idle_power_end"][1]))
    M += ["", "Reading rule:"] + ["- " + r for r in out["reading_rule"]]
    M += ["", "Caveats:"] + ["- " + r for r in out["caveats"]] + ["", "Conviction: " + out["conviction"]]
    M += ["", "Checks: " + json.dumps(out["checks"]), "", "Observed:"]
    M += ["- {} [{}]: {}".format(o["item"], o["label"], o["value"]) for o in P["observed"]]
    with open(os.path.join(out_dir, "backlog_check.md"), "w") as f:
        f.write("\n".join(M) + "\n")
    for n, s in S_OUT.items():
        print(n, json.dumps({k: v for k, v in s.items() if k not in ("basis", "what")}))
    print("FIVE", json.dumps(F, indent=0))
    for cname, c in cases.items():
        print(cname, c["k"], c["money_factor_2028"], json.dumps(c["2028_delta"]))
    print("checks", json.dumps(out["checks"]))
    print(out["verdict"])
    for r in out["reading_rule"] + out["caveats"]:
        print("-", r)


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
