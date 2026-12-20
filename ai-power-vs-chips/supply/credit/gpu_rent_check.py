"""WP58 (2026-12-18): GPU rents against the unit economics of a rented GB300, and the money read-through.

Question: multiyear rents for Nvidia's newest GPUs fell in late November 2026 (about 10% in November for B300 and
GB300 contracts; 20% or more for some multiyear rates), while the H100 index kept rising. At what rent does a new
GB300 earn its cost of capital, by who funds it? How much of the buyer's room over Nvidia's price is left? Does the
fall threaten the 2027-2028 vintages? And if it cuts neocloud capex in 2027-2028, how much does the call move?

Method:
1) Break-even rent per GB300-hour = (IT cost per facility GW x CRF(rate, life) + opex per facility GW-year)
   / (GB300 per facility GW x 8,760 h). IT cost per facility GW = Nvidia revenue per facility GW / Nvidia's share of
   cluster IT (money_inputs.json, the money model's own price inputs). Opex = lease (credit_inputs.json: rent per IT
   kW-month on IT kW = facility kW / PUE) + power (EIA industrial price x load factor) + other opex. Contracts are
   take-or-pay, so every hour is billed. A table at the modes by named funding rate and life; a Monte Carlo with the
   neocloud funding rate and life drawn from the credit model's ranges (triangular, as the credit model draws them).
2) The buyer's room: the most a buyer can pay for the cluster's IT at a given rent and still earn its cost of
   capital, against the IT cost in our money inputs.
3) The 2027 and 2028 vintages per facility GW (IT cost from the money inputs), against what a GB300 earns per GW at
   the rent levels; with the chain's throughput per MW (Rubin against GB300), the fall in the price per token that
   the 2027 vintage can take before it stops earning its cost of capital.
4) Money cases: a cut in neocloud capex x the neoclouds' share of the money GW (P50) = a factor on the money ceilings
   in 2027 and 2028. The chip inputs (model/chip_inputs_v4.py) and the gap model (model/gap_model_v4.py) are run on
   their own draws (common random numbers) with only the money ceilings changed. Both bases are reproduced exactly
   (checked); nothing is written to the model's results.

Usage: python3 -I supply/credit/gpu_rent_check.py supply/credit/inputs/gpu_rent_inputs.json supply/credit/out
(run from ai-power-vs-chips/). Writes gpu_rent_check.json and gpu_rent_check.md.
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
HOURS = 8760.0


def rh(x, nd=2):
    q = Decimal(1).scaleb(-nd)
    return float(hq(Decimal(repr(float(x))), q))


def pc(x, sign=False):
    """A share as a whole percent, rounded half up (Decimal, so 0.565 gives 57%)."""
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
    """Capital recovery factor: the level yearly payment that repays 1 at rate r over n years."""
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
    CI = J("supply/credit/inputs/credit_inputs.json")
    MB = J("supply/money/out/money_balance.json")
    CH = J("chain/inputs/chain_inputs.json")
    N = int(P["draws"])
    rng = np.random.default_rng(int(P["seed"]))

    g = P["gpu"]
    gpus_per_gw = 1e6 / (g["chip_tdp_kw"] * g["facility_factor"])
    gpu_hours_per_gw_b = gpus_per_gw * HOURS / 1e9          # billions of GPU-hours per facility GW-year

    nv = MI["price_per_facility_gw"]["nvidia"]
    share_m = nv["share_of_cluster_it"][1]
    it_mode = {y: nv["rev_per_gw"][y][1] / share_m for y in ("2026", "2027", "2028")}

    idle = CI["idle_power"]
    lease_m = idle["rent_usd_per_kw_it_month"][1] * 12 * 1e6 / idle["pue_peak"][1] / 1e9
    op = P["opex"]
    power_m = op["power_usd_per_kwh"][1] * op["load_factor"][1] * 1e6 * HOURS / 1e9
    other_m = op["other_b_per_gw_yr"][1]
    opex_m = lease_m + power_m + other_m
    ic = CI["idle_chips"]
    credit_opex = ic["rev_per_facility_gw_yr_b"][1] * (1 - ic["ebitda_margin"][1])

    def be_rent(it_b, opex_b, r, n):
        return (it_b * crf(r, n) + opex_b) / gpu_hours_per_gw_b

    # 1) table at the modes
    rates = P["capital"]["named_rates"]
    lives = (4, 5, 6)
    table = {k: {str(n): rh(be_rent(it_mode["2026"], opex_m, r, n)) for n in lives} for k, r in rates.items()}

    # Monte Carlo (own uniforms, in a fixed order)
    U = {k: rng.random(N) for k in ("rev", "share", "lease", "pue", "price", "load", "other", "life", "rate")}
    it26 = tri_u(U["rev"], *nv["rev_per_gw"]["2026"]) / tri_u(U["share"], *nv["share_of_cluster_it"])
    lease = tri_u(U["lease"], *idle["rent_usd_per_kw_it_month"]) * 12 * 1e6 / tri_u(U["pue"], *idle["pue_peak"]) / 1e9
    power = tri_u(U["price"], *op["power_usd_per_kwh"]) * tri_u(U["load"], *op["load_factor"]) * 1e6 * HOURS / 1e9
    other = tri_u(U["other"], *op["other_b_per_gw_yr"])
    opex = lease + power + other
    life = tri_u(U["life"], *P["capital"]["life_years"])
    r_neo = tri_u(U["rate"], *CI["idle_chips"]["fin_rate"]["neo"])
    be_neo = (it26 * crf(r_neo, life) + opex) / gpu_hours_per_gw_b
    be_bs = (it26 * crf(rates["backstopped_ddtl"], life) + opex) / gpu_hours_per_gw_b
    be_hi = (it26 * crf(rates["coreweave_bonds_nov26"], life) + opex) / gpu_hours_per_gw_b

    # 2) rent levels: revenue per GW, the share of draws that miss, the buyer's room over the IT cost
    levels = {}
    for k, rent in P["rent_levels_usd_per_gpu_hr"].items():
        rev = rent * gpu_hours_per_gw_b
        room = {}
        for rk in ("backstopped_ddtl", "neocloud_p50", "coreweave_bonds_nov26"):
            mx = (rev - opex_m) / crf(rates[rk], 5)
            room[rk] = {"max_it_b_per_gw": rh(mx, 1), "room_vs_it_cost": rh(mx / it_mode["2026"] - 1, 3)}
        levels[k] = {"usd_per_gpu_hr": rent, "revenue_b_per_facility_gw_yr": rh(rev),
                     "p_miss_neocloud_funding": rh(float((be_neo > rent).mean()), 3),
                     "p_miss_backstopped_funding": rh(float((be_bs > rent).mean()), 3),
                     "p_miss_at_coreweave_bond_yield": rh(float((be_hi > rent).mean()), 3),
                     "buyer_room_5yr": room}

    # 3) vintages per facility GW, and the fall in price per token the 2027 vintage can take
    tk = CH["tokens"]["tokens_per_s_per_mw_m"]
    rubin_m = tk["rubin"]["range"][1]
    gb300_m = P["vintage"]["gb300_tokens_per_s_per_mw_m"]
    ratio = rubin_m / gb300_m
    vint, be_raw = {}, {}          # WP109: be_raw keeps the break-even revenues unrounded for the token-price falls
    for y in ("2026", "2027", "2028"):
        be10 = it_mode[y] * crf(rates["neocloud_p50"], 5) + opex_m
        be18 = it_mode[y] * crf(rates["coreweave_bonds_nov26"], 5) + opex_m
        be_raw[y] = (be10, be18)
        vint[y] = {"it_cost_b_per_facility_gw": rh(it_mode[y], 1),
                   "break_even_revenue_b_per_gw_yr_10pct_5yr": rh(be10),
                   "break_even_revenue_b_per_gw_yr_17_9pct_5yr": rh(be18),
                   "gb300_equivalent_rent_10pct_5yr": rh(be10 / gpu_hours_per_gw_b)}
    tok_fall = {}
    for k in ("after_20pct", "after_35pct"):
        rev = P["rent_levels_usd_per_gpu_hr"][k] * gpu_hours_per_gw_b
        tok_fall[k] = {"rubin_revenue_b_per_gw_yr_same_token_price": rh(rev * ratio, 1),
                       "max_token_price_fall_10pct": rh(1 - be_raw["2027"][0] / (rev * ratio), 3),
                       "max_token_price_fall_17_9pct": rh(1 - be_raw["2027"][1] / (rev * ratio), 3)}

    # 4) money cases through the chip inputs and the gap model (common random numbers)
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
    keys = ("chip_us", "power_ai", "gap", "cum_gap", "p_chips_bind", "idle_power_end", "p_idle_power_end")
    for a, b in zip(base_rows, ref):
        for k in keys:
            assert a[k] == b[k], (a["year"], k, a[k], b[k])

    def variant(**kw):
        base = G["BASE"]
        p = json.loads(json.dumps({k: v for k, v in base.items() if k != "growth"}))
        p["growth"] = dict(base["growth"])
        p.update(kw)
        return p

    by = MB["money_gw_by_buyer_p50"]
    share = {y: by[y]["Neoclouds"] / sum(v for v in by[y].values()) for y in ("2027", "2028")}
    cols = ("chip_us", "power_ai", "gap", "p_chips_bind", "idle_power_end")
    years = G["YEARS"]
    base_out = {str(years[t]): {k: base_rows[t][k] for k in cols} for t in (1, 2)}
    cases = {}
    for name, cz in P["money_cases"]["cases"].items():
        f27 = 1 - cz["2027"] * share["2027"]
        f28 = 1 - cz["2028"] * share["2028"]
        c27 = np.minimum.reduce([C["purchases"], C["hbm_cap"], C["cowos_cap"], C["sub_cap"], C["logic_cap"], C["money27"] * f27])
        c28 = np.minimum(C["cap28"], C["money28"] * f28)
        t27, t28 = C["triple"](c27), C["triple"](c28)
        rows = G["summarize"](G["simulate"](variant(chip27=tuple(t27), chip28=tuple(t28))))
        c = {"note": cz["note"], "money_factor": {"2027": rh(f27, 4), "2028": rh(f28, 4)},
             "chip27_p50_p10_p90": t27, "chip28_p50_p10_p90": t28}
        for t in (1, 2):
            y = str(years[t])
            r = rows[t]
            b = base_out[y]
            c[y] = {k: r[k] for k in cols}
            c[y + "_delta"] = {"chip_us_p50": rh(r["chip_us"][1] - b["chip_us"][1], 1),
                               "gap_p50": rh(r["gap"][1] - b["gap"][1], 1),
                               "p_chips_bind_pts": rh(100 * (r["p_chips_bind"] - b["p_chips_bind"]), 1),
                               "idle_power_end_p50": rh(r["idle_power_end"][1] - b["idle_power_end"][1], 1)}
        cases[name] = c

    # WP57 link: the reconciled odds as a straight line in the money-ample weight (chain.json)
    ml = J("chain/out/chain.json")["step8_tokens"]["money_link"]
    y28 = ml["by_year"]["2028"]
    caps28, ample28 = y28["p_chips_limit_money_caps_chips"], y28["p_chips_limit_money_ample"]

    out = {
        "_about": P["_about"],
        "inputs": os.path.relpath(os.path.abspath(inp_path), ROOT),
        "gpu": {"name": g["name"], "per_facility_gw": rh(gpus_per_gw, 0), "gpu_hours_b_per_gw_yr": rh(gpu_hours_per_gw_b, 4)},
        "it_cost": {"b_per_facility_gw_2026_p10_p50_p90": pct3(it26, 1), "b_per_facility_gw_mode": {y: rh(v, 2) for y, v in it_mode.items()},
                    "usd_per_gb300_mode": rh(it_mode["2026"] * 1e9 / gpus_per_gw, -2)},
        "opex": {"b_per_facility_gw_yr_p10_p50_p90": pct3(opex, 2),
                 "at_modes_b": {"lease": rh(lease_m), "power": rh(power_m), "other": rh(other_m), "total": rh(opex_m)},
                 "usd_per_gpu_hr_at_modes": rh(opex_m / gpu_hours_per_gw_b),
                 "credit_model_implied_b": rh(credit_opex), "credit_model_implied_usd_per_gpu_hr": rh(credit_opex / gpu_hours_per_gw_b)},
        "break_even_usd_per_gpu_hr_at_modes": table,
        "break_even_usd_per_gpu_hr_mc": {"neocloud_funding": pct3(be_neo), "backstopped_ddtl": pct3(be_bs),
                                         "coreweave_bond_yield": pct3(be_hi)},
        "rent_levels": levels,
        "vintages": vint,
        "rubin_over_gb300_tokens_per_mw": rh(ratio, 2),
        "token_price_room_2027_vintage": tok_fall,
        "money_cases": {"neocloud_share_of_money_gw_p50": {y: rh(v, 3) for y, v in share.items()},
                        "base": base_out, "cases": cases, "basis": P["money_cases"]["basis"]},
        "wp57_link_2028": {"p_chips_limit_money_caps": caps28, "p_chips_limit_money_ample": ample28,
                           "pts_per_10pts_off_ample_weight": rh(10 * (caps28 - ample28), 1)},
        "observed": P["observed"],
        "sources": P["sources"],
    }

    L5 = levels
    nb = cases["neo_p10_path"]
    # Nvidia's backstop floor protects the lender, not the owner: debt service cover at the floor for a loan of
    # loan_share x the IT cost at the backstopped rate over 5 years (level payments)
    ln = P["capital"]["backstop_loan_share"]
    fl = P["rent_levels_usd_per_gpu_hr"]["nvidia_backstop_floor"]
    dscr_floor = (fl * gpu_hours_per_gw_b - opex_m) / (ln * it_mode["2026"] * crf(rates["backstopped_ddtl"], 5))
    out["backstop_floor"] = {"usd_per_gpu_hr": fl, "loan_share": ln, "debt_service_cover_5yr": rh(dscr_floor, 2),
                             "equity_return_at_floor": "below zero at every funding rate in the table"}
    out["verdict"] = (
        "[I] The fall in Blackwell rents fits the call and moves it little. At our 2026 cluster price (${it:.1f}B per facility GW, "
        "about ${gpu:,.0f} per GB300) a new GB300 earns its cost of capital at ${bs:.2f} an hour on backstopped debt (5.9%, "
        "5 years), ${n10:.2f} at the neocloud P50 rate (10%) and ${cw:.2f} at CoreWeave's bond yield (17.9%). The 6-year rate "
        "before the fall ($4.00) cleared all three. After a 20% fall ($3.20) the new GB300 misses its cost of capital in "
        "{b20} of draws on backstopped money, {n20} at a neocloud's own cost of capital and {c20} at CoreWeave's bond "
        "yield; after 35% ($2.60), in {b35}, {n35} and {c35}. Nvidia's floor (${fl:.2f}) covers the lender (debt "
        "service cover {ds:.2f}x on a {ln} loan) but not the owner. Before the fall a buyer at 10% could pay {r40} over "
        "our cluster price; at $3.20, {r32}; at $2.60, {r26}. Even neocloud capex at its P10 in 2027 and 2028 moves "
        "the chance that chips are the limit by {d27:+.1f} points in 2027 and {d28:+.1f} in 2028 (base model). The 2027 vintage "
        "is not at risk from the GB300 rent: at the chain's throughput (Rubin {rat:.1f}x GB300 per MW) it clears 10% money "
        "unless the price per token falls more than {tf} from today's GB300 rate.").format(
        it=it_mode["2026"], gpu=it_mode["2026"] * 1e9 / gpus_per_gw, bs=table["backstopped_ddtl"]["5"],
        n10=table["neocloud_p50"]["5"], cw=table["coreweave_bonds_nov26"]["5"],
        b20=pc(L5["after_20pct"]["p_miss_backstopped_funding"]), n20=pc(L5["after_20pct"]["p_miss_neocloud_funding"]),
        c20=pc(L5["after_20pct"]["p_miss_at_coreweave_bond_yield"]),
        b35=pc(L5["after_35pct"]["p_miss_backstopped_funding"]), n35=pc(L5["after_35pct"]["p_miss_neocloud_funding"]),
        c35=pc(L5["after_35pct"]["p_miss_at_coreweave_bond_yield"]), fl=fl, ds=dscr_floor, ln=pc(ln),
        r40=pc(L5["gb300_6yr_fixed_before"]["buyer_room_5yr"]["neocloud_p50"]["room_vs_it_cost"], True),
        r32=pc(L5["after_20pct"]["buyer_room_5yr"]["neocloud_p50"]["room_vs_it_cost"], True),
        r26=pc(L5["after_35pct"]["buyer_room_5yr"]["neocloud_p50"]["room_vs_it_cost"], True),
        d27=nb["2027_delta"]["p_chips_bind_pts"], d28=nb["2028_delta"]["p_chips_bind_pts"],
        rat=ratio, tf=pc(tok_fall["after_20pct"]["max_token_price_fall_10pct"]))
    out["reading_rule"] = [
        "[I] 2027: the model has {i26} GW of US chips waiting for power at the end of 2026 and {i27} GW at the end of 2027 (P50, "
        "credit model). As that stock gets power, rentable supply grows, so GB300 and B300 rents should keep easing through 2027. "
        "If 1-year and multiyear Blackwell rents rise back above the $4.00 6-year rate, either power is later than our 28.8 GW "
        "or tokens are scarce (the money-ample side of WP57).".format(
            i26=J("supply/credit/out/credit_balance.json")["idle_chips"]["2026"]["idle_stock_end_gw"][1],
            i27=J("supply/credit/out/credit_balance.json")["idle_chips"]["2027"]["idle_stock_end_gw"][1]),
        "[I] 2028: multiyear GB300 rents that stay below about ${n10:.2f} (the neocloud break-even at 10%, 5 years) for two quarters "
        "would push neocloud orders to backstopped deals and toward the P10 of our neocloud capex; that supports money caps "
        "chips (our base). Each 10 points taken off the money-ample weight adds about {pp:.1f} points to the reconciled chance "
        "that chips are the limit in 2028 (WP57).".format(n10=table["neocloud_p50"]["5"], pp=10 * (caps28 - ample28)),
        "[I] Nvidia: GPU rents are the price that funds Nvidia's price. The buyer's room over our cluster price (at 10% money, "
        "5 years) went from {r40} at $4.00 to {r32} at $3.20. Below about ${n10:.2f} the room is gone for the levered "
        "buyers (neoclouds and SpaceX/xAI, {lev} of the 2028 money GW).".format(
            r40=pc(L5["gb300_6yr_fixed_before"]["buyer_room_5yr"]["neocloud_p50"]["room_vs_it_cost"], True),
            r32=pc(L5["after_20pct"]["buyer_room_5yr"]["neocloud_p50"]["room_vs_it_cost"], True), n10=table["neocloud_p50"]["5"],
            lev=pc(MB["funding_split_of_gw"]["2028"]["Neoclouds and SpaceX/xAI (levered)"])),
    ]
    out["caveats"] = [
        "[E] Nobody publishes the new 6-year GB300 rate. The rent levels apply the reported falls to the $4.00 6-year rate.",
        "[E] The IT cost is the 2026 Nvidia cluster price per facility GW from our money inputs; a buyer who paid less (an "
        "earlier or bigger order) has a lower break-even.",
        "[E] No value at the end of the economic life, and every contracted hour billed. A residual value lowers the break-even; "
        "short contracts with idle hours raise it.",
        "[E] The opex here (${o:.2f}B per facility GW-year at the modes) is below the credit model's revenue x (1 - margin) "
        "(${c:.2f}B), which also carries short contracts at lower use. At the credit model's figure the break-evens rise by "
        "${d:.2f} an hour.".format(o=opex_m, c=credit_opex, d=(credit_opex - opex_m) / gpu_hours_per_gw_b),
        "[F, secondary] The 20% and 30-40% falls rest on one report and one executive; SemiAnalysis's 10% is a monthly index "
        "figure. Older chips (H100) kept rising into December.",
    ]

    os.makedirs(out_dir, exist_ok=True)
    with open(os.path.join(out_dir, "gpu_rent_check.json"), "w") as f:
        json.dump(out, f, indent=1)

    M = ["# GPU rents against the unit economics of a rented GB300 (WP58, 2026-12-18)", "", out["verdict"], "",
         "Break-even rent, $ per GB300-hour, at the modes (IT ${:.1f}B per facility GW; opex ${:.2f}B per facility GW-year: "
         "lease {:.2f}, power {:.2f}, other {:.2f})".format(it_mode["2026"], opex_m, lease_m, power_m, other_m), "",
         "| Funding | Rate | 4 years | 5 years | 6 years |", "|---|---|---|---|---|"]
    for k, r in rates.items():
        M.append("| {} | {:.1%} | {} | {} | {} |".format(k.replace("_", " "), r, *[("%.2f" % table[k][str(n)]) for n in lives]))
    M += ["", "Monte Carlo (life 4-6 years): neocloud funding {} ; backstopped {} ; CoreWeave bond yield {} (P10, P50, P90).".format(
        out["break_even_usd_per_gpu_hr_mc"]["neocloud_funding"], out["break_even_usd_per_gpu_hr_mc"]["backstopped_ddtl"],
        out["break_even_usd_per_gpu_hr_mc"]["coreweave_bond_yield"]), "",
          "| Rent level | $ per GPU-hour | Revenue, $B per facility GW-year | Misses, neocloud funding | Misses, backstopped | Buyer room at 10%, 5 years |",
          "|---|---|---|---|---|---|"]
    for k, v in levels.items():
        M.append("| {} | {:.2f} | {:.2f} | {} | {} | {} |".format(
            k.replace("_", " "), v["usd_per_gpu_hr"], v["revenue_b_per_facility_gw_yr"], pc(v["p_miss_neocloud_funding"]),
            pc(v["p_miss_backstopped_funding"]), pc(v["buyer_room_5yr"]["neocloud_p50"]["room_vs_it_cost"], True)))
    M += ["", "| Vintage | IT, $B per facility GW | Break-even revenue at 10%, 5 years | At 17.9% | As a GB300 rent |", "|---|---|---|---|---|"]
    for y, v in vint.items():
        M.append("| {} | {:.1f} | {:.2f} | {:.2f} | {:.2f} |".format(y, v["it_cost_b_per_facility_gw"],
                                                                    v["break_even_revenue_b_per_gw_yr_10pct_5yr"],
                                                                    v["break_even_revenue_b_per_gw_yr_17_9pct_5yr"],
                                                                    v["gb300_equivalent_rent_10pct_5yr"]))
    M += ["", "Money cases (base model; neocloud share of the money GW at P50: 2027 {:.1%}, 2028 {:.1%}):".format(share["2027"], share["2028"]), "",
          "| Case | Year | Money factor | US chips P50 (GW) | Gap P50 (GW) | P(chips the limit) | Change (points) |", "|---|---|---|---|---|---|---|"]
    for y in ("2027", "2028"):
        b = base_out[y]
        M.append("| Base | {} | 1 | {} | {} | {:.1%} | 0 |".format(y, b["chip_us"][1], b["gap"][1], b["p_chips_bind"]))
    for name, c in cases.items():
        for y in ("2027", "2028"):
            M.append("| {} | {} | {} | {} | {} | {:.1%} | {:+.1f} |".format(name.replace("_", " "), y, c["money_factor"][y],
                                                                          c[y]["chip_us"][1], c[y]["gap"][1], c[y]["p_chips_bind"],
                                                                          c[y + "_delta"]["p_chips_bind_pts"]))
    M += ["", "Reading rule:"] + ["- " + x for x in out["reading_rule"]]
    M += ["", "Observed:"] + ["- {} [{}]: {}".format(o["item"], o["label"], o["value"]) for o in P["observed"]]
    M += ["", "Caveats:"] + ["- " + x for x in out["caveats"]]
    with open(os.path.join(out_dir, "gpu_rent_check.md"), "w") as f:
        f.write("\n".join(M) + "\n")
    print(out["verdict"])
    print("table", json.dumps(table))
    print("mc", json.dumps(out["break_even_usd_per_gpu_hr_mc"]))
    for k, v in levels.items():
        print(k, json.dumps(v))
    print("vintages", json.dumps(vint), "ratio", ratio, json.dumps(tok_fall))
    for name, c in cases.items():
        print(name, c["money_factor"], c["2027_delta"], c["2028_delta"])


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
