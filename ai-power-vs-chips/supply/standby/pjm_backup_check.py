"""DOE's backup-generator orders in PJM, and a PJM backup rule on the standby balance (WP43, 2026-12-18).

In 2026 DOE gave PJM five emergency orders under Federal Power Act section 202(c) that let it call on
backup generators at data centers before rolling blackouts. On 16 December 2026 PJM asked for a firm
tool to curtail new large loads or send them to backup power. This check asks: if new PJM AI
grid-connected load must bring backup, what happens to the WP32 balance of standby generators?

Method: run supply/standby/build_standby.py up to its output section (same seed, same 40,000 draws),
check that the base equals supply/standby/out/standby_balance.json, then raise the cover only for
PJM's share of US grid-connected power switched on in the year (chain/out/chain.json), times the
share of the year a rule is in force. A rule is a floor: a draw whose base cover is already higher keeps it. Cases: grid rules (cover 0.5-0.8), one-to-one (1.0-1.4), and
one-to-one with batteries taking part of the added cover. Reads only; changes no model output.

WP44 (2026-12-18) adds, without changing the WP43 cases: PJM's two FERC filings of 16 November 2026 (ride-through
rules after a 3.9 GW load transfer to on-site generators on 22 July 2026; interruptible interim service for large
loads from 16 March 2027 if accepted), a sensitivity with the rule in force from that date, and the share of US AI
grid adds that Virginia's generator rules (Tier 4 for new permits; no diesel demand response) touch, with
what Tier 4 controls add per kW of set.

Run: python3 -I supply/standby/pjm_backup_check.py supply/standby/inputs/pjm_backup_inputs.json supply/standby/out
Writes: <out>/pjm_backup_check.json, <out>/pjm_backup_check.md
"""
import datetime as dt
import json
import os
import sys

import numpy as np

import os as _os, sys as _sys  # noqa: E401  WP109: one rounding rule for every script
_sys.path.insert(0, _os.path.join(_os.path.dirname(_os.path.abspath(__file__)), "..", "..", "lib"))
from hround import hround  # noqa: E402  (lib/hround.py: round half-up on a tie, as the doc does)

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
MARK = "\nout = {\n"


def load_model(path):
    """Run the standby model's source up to the line that builds its output (no files written)."""
    with open(path, encoding="utf-8") as fh:
        src = fh.read()
    assert src.count(MARK) == 1, "the standby model's output marker moved"
    head = src[: src.index(MARK)]
    ns = {"__file__": path, "__name__": "standby_head"}
    exec(compile(head, path, "exec"), ns)
    return ns


def J(rel):
    with open(os.path.join(ROOT, rel), encoding="utf-8") as fh:
        return json.load(fh)


def main(inp_path, out_dir):
    with open(inp_path, encoding="utf-8") as fh:
        P = json.load(fh)
    ns = load_model(os.path.join(ROOT, P["standby_model"]))
    ref = J(P["standby_results"])
    YEARS, r, trip, cov = ns["YEARS"], ns["r"], ns["trip"], ns["cov"]
    grid, ai_share, supply_us, need_us, res = ns["grid"], ns["ai_share"], ns["supply_us"], ns["need_us"], ns["res"]
    tri_q, N = ns["tri_q"], ns["N"]

    # 1. The base must equal the published WP32 file
    for y in YEARS:
        a, b = res[str(y)], ref["by_year"][str(y)]
        for k in ("need_us_gw", "supply_us_gw", "ratio_us", "p_short_us", "ai_grid_gw_waiting_for_sets"):
            assert a[k] == b[k], (y, k, a[k], b[k])

    # 2. PJM's share of US grid-connected power switched on, from the chain
    reg = J(P["chain_results"])["step7_power"]["grid_by_region"]
    key = P["pjm_region_key"]
    share = {y: reg[key][str(y)][1] / sum(v[str(y)][1] for v in reg.values()) for y in YEARS}
    in_force = {y: float(P["rule_in_force_share"][str(y)]) for y in YEARS}

    base_cov = cov["us_ai_grid"]
    base_need = {y: need_us(y, base_cov) for y in YEARS}

    def case_cover(y, case, inf=None):
        s = (in_force if inf is None else inf)[y] * share[y]
        c_pjm = np.maximum(cov[case["cover"]], base_cov)  # a rule is a floor: a site that carries more keeps it
        if "battery_share_of_added_cover" in case:
            rng_b = np.random.default_rng(case["battery_seed"])
            bat = tri_q(rng_b.uniform(0, 1, N), case["battery_share_of_added_cover"])
            c_pjm = base_cov + (c_pjm - base_cov) * (1.0 - bat)
        return s * c_pjm + (1.0 - s) * base_cov

    def case_rows(case, inf):
        rows = {}
        for y in YEARS:
            cv = case_cover(y, case, inf)
            nu = need_us(y, cv)
            short = np.maximum(nu - supply_us[y], 0.0)
            wait = np.minimum(short / np.maximum(cv * ai_share[y], 1e-6), grid[y])
            rows[str(y)] = {
                "pjm_share_of_rule": r(inf[y] * share[y], 3),
                "need_us_gw": trip(nu),
                "added_need_gw": trip(nu - base_need[y]),
                "ratio_us": trip(supply_us[y] / nu, 2),
                "p_short_us": r(float(np.mean(supply_us[y] < nu)), 3),
                "sets_short_gw": {"p50": r(np.median(short)), "p90": r(np.percentile(short, 90)), "mean": r(float(np.mean(short)))},
                "ai_grid_gw_waiting_for_sets": {"p50": r(np.median(wait)), "p90": r(np.percentile(wait, 90)), "mean": r(float(np.mean(wait)))},
            }
        return rows

    out_cases = {}
    for name, case in P["cases"].items():
        out_cases[name] = {"about": case["about"], "label": case["label"], "by_year": case_rows(case, in_force)}

    # WP44: the rule in force from a filed date (the share of that year left, then all later years)
    out_sens = {}
    for sname, sens in P.get("sensitivities", {}).items():
        d0 = dt.date.fromisoformat(sens["from_date"])
        inf_s = {}
        for y in YEARS:
            if y < d0.year:
                inf_s[y] = in_force[y]
            elif y == d0.year:
                inf_s[y] = ((dt.date(y, 12, 31) - d0).days + 1) / ((dt.date(y, 12, 31) - dt.date(y, 1, 1)).days + 1)
            else:
                inf_s[y] = 1.0
        out_sens[sname] = {"about": sens["about"], "label": sens["label"], "from_date": sens["from_date"],
                           "rule_in_force_share": {str(y): r(inf_s[y], 3) for y in YEARS},
                           "cases": {name: {"by_year": case_rows(case, inf_s)} for name, case in P["cases"].items()}}

    # WP44: the part of US AI grid adds that Virginia's generator rules touch (Dominion zone)
    va_rows = {}
    if "virginia" in P:
        for ys, dom in P["virginia"]["dominion_share_of_pjm_dc_growth"].items():
            y = int(ys)
            va_ai = grid[y] * ai_share[y] * share[y] * dom
            sets_base = va_ai * base_cov
            sets_one = va_ai * np.maximum(cov["case_full_backup"], base_cov)
            va_rows[ys] = {
                "share_of_us_ai_grid_adds": r(share[y] * dom, 3),
                "ai_grid_adds_gw": trip(va_ai),
                "sets_gw_today_cover": trip(sets_base),
                "sets_gw_one_to_one": trip(sets_one),
                "share_of_us_need_today_cover": r(float(np.median(sets_base / base_need[y])), 3),
            }

    # WP44: what Tier 4 controls add to a set, and to Virginia's sets (permits applied for from 1 July 2026)
    t4 = None
    if "tier4_aftertreatment" in P:
        T = P["tier4_aftertreatment"]
        per_kw = [c / (m * 1000.0) for c, m in zip(T["usd_per_engine"], T["set_mw"])]
        p50_price = 1000.0 * ns["IN"]["price_usd_b_per_gw"]["range"][1]
        t4 = {"usd_per_kw": [r(x, 0) for x in per_kw], "share_of_p50_set_price": [r(x / p50_price, 2) for x in per_kw],
              "p50_set_price_usd_per_kw": r(p50_price, 0), "basis": T["basis"], "label": T["label"], "virginia_usd_m_p50": {}}
        if "virginia" in P:
            for ys, dom in P["virginia"]["dominion_share_of_pjm_dc_growth"].items():
                y = int(ys)
                va_ai = grid[y] * ai_share[y] * share[y] * dom
                t4["virginia_usd_m_p50"][ys] = {
                    "today_cover": r(float(np.median(va_ai * base_cov)) * per_kw[1], 0),
                    "one_to_one": r(float(np.median(va_ai * np.maximum(cov["case_full_backup"], base_cov))) * per_kw[1], 0)}

    base_rows = {}
    for y in YEARS:
        short = np.maximum(base_need[y] - supply_us[y], 0.0)
        base_rows[str(y)] = {
            "pjm_share_of_us_grid_adds": r(share[y], 3),
            "pjm_ai_grid_adds_gw_p50": r(np.median(grid[y] * ai_share[y] * share[y])),
            "need_us_gw": ref["by_year"][str(y)]["need_us_gw"]["base"],
            "supply_us_gw": ref["by_year"][str(y)]["supply_us_gw"],
            "p_short_us": ref["by_year"][str(y)]["p_short_us"]["base"],
            "p_short_us_us_wide_grid_rules": ref["by_year"][str(y)]["p_short_us"]["grid_rules"],
            "p_short_us_us_wide_one_to_one": ref["by_year"][str(y)]["p_short_us"]["full_backup"],
            "sets_short_gw": {"p50": r(np.median(short)), "p90": r(np.percentile(short, 90)), "mean": r(float(np.mean(short)))},
        }

    days = 0
    for o in P["orders_pjm_2026"]:
        d0 = dt.date.fromisoformat(o["first_day"])
        d1 = dt.date.fromisoformat(o["last_day"])
        o_days = (d1 - d0).days + 1
        days += o_days
    out = {
        "_about": "WP43 (2026-12-18): a PJM rule that makes new large loads bring backup, run on the WP32 standby model's own draws. The base equals supply/standby/out/standby_balance.json (asserted). Cases raise the cover only for PJM's share of US grid-connected power switched on in the year, times the share of the year the rule is in force. GW of generator nameplate a year; triples are [P10, P50, P90]. Changes no model output.",
        "basis": {"inputs": os.path.relpath(inp_path, ROOT) if os.path.isabs(inp_path) else inp_path, "standby_model": P["standby_model"], "seed": ns["SEED"], "draws": N,
                  "rule_in_force_share": P["rule_in_force_share"], "base_matches_wp32": True},
        "base": base_rows,
        "cases": out_cases,
        "doe_orders_pjm_2026": {"count": len(P["orders_pjm_2026"]), "days_in_force": days,
                                "orders": [o["order"] for o in P["orders_pjm_2026"]]},
        "doe_unused_backup_gw_us": P["doe_unused_backup_gw_us"],
        "installed_us_dc_diesel_2024_gw": ref["us_need_2026_2030_gw"]["installed_us_dc_diesel_2024_gw"],
        "us_need_2026_2030_gw": ref["us_need_2026_2030_gw"],
        "label_note": "Order facts are [F] (DOE and PJM pages read). The rule, its timing and the covers are [E]. The effect on makers is [I].",
    }
    if "wp44_filed_services" in P:
        ev = P["pjm_load_transfer_events"]
        big = max(ev, key=lambda e: e["mw"])
        out["wp44"] = {
            "_about": "WP44 (2026-12-18): PJM's FERC filings of 16 November 2026 (ER27-522 ride-through; ER27-531 interim and non-firm services and Fast Energization), the load transfers to on-site generators, a sensitivity with the rule in force from the filed date, and the part of US AI grid adds that Virginia's generator rules touch. The WP43 cases above do not change.",
            "filed_services": P["wp44_filed_services"],
            "pjm_existing_computational_load_gw": P["pjm_existing_computational_load_gw"],
            "pjm_load_transfer_events": ev,
            "largest_transfer_share_of_existing_load": r(big["mw"] / (1000.0 * P["pjm_existing_computational_load_gw"]), 2),
            "sensitivities": out_sens,
            "virginia": {"basis": P["virginia"]["basis"], "rules": P["virginia"]["rules"], "label": P["virginia"]["label"], "by_year": va_rows},
            "tier4_aftertreatment": t4,
            "label_note": "Filing, event and law facts are [F] or [F, secondary] as their sources say. The sensitivity and the Virginia reach are [E]. What they mean for makers is [I].",
        }
    os.makedirs(out_dir, exist_ok=True)
    with open(os.path.join(out_dir, "pjm_backup_check.json"), "w", encoding="utf-8") as fh:
        json.dump(out, fh, indent=1, ensure_ascii=False)
        fh.write("\n")

    def f(x, nd=1):
        return f"{hround(x, nd):,.{nd}f}"

    def tr(t, nd=1):
        return f"{f(t[1], nd)} ({f(t[0], nd)}-{f(t[2], nd)})"

    def pc(x):
        return f(x * 100, 0) + "%"

    L = ["# A PJM backup rule on the standby-generator balance (WP43)", "",
         "GW of generator nameplate a year; P50 (P10-P90). The base is WP32's (today's designs). Written by supply/standby/pjm_backup_check.py.", "",
         f"DOE gave PJM {len(P['orders_pjm_2026'])} backup-generator orders in 2026, in force on {days} days. DOE says more than {P['doe_unused_backup_gw_us']} GW of unused backup generation remains available nationwide; WP32 uses {out['installed_us_dc_diesel_2024_gw']} GW of US data-center diesel installed in 2024.", "",
         "| | " + " | ".join(str(y) for y in YEARS) + " |", "|---|" + "---:|" * len(YEARS)]
    L.append("| PJM share of US grid adds | " + " | ".join(pc(base_rows[str(y)]["pjm_share_of_us_grid_adds"]) for y in YEARS) + " |")
    L.append("| PJM AI grid adds, GW (P50) | " + " | ".join(f(base_rows[str(y)]["pjm_ai_grid_adds_gw_p50"]) for y in YEARS) + " |")
    L.append("| Share of the year a rule is in force | " + " | ".join(pc(in_force[y]) for y in YEARS) + " |")
    L.append("| US supply | " + " | ".join(tr(base_rows[str(y)]["supply_us_gw"]) for y in YEARS) + " |")
    L.append("| US need, base | " + " | ".join(tr(base_rows[str(y)]["need_us_gw"]) for y in YEARS) + " |")
    L.append("| P(US short), base | " + " | ".join(pc(base_rows[str(y)]["p_short_us"]) for y in YEARS) + " |")
    labels = {"pjm_grid_rules": "PJM grid rules", "pjm_one_to_one": "PJM one-to-one", "pjm_one_to_one_with_batteries": "PJM one-to-one, batteries take part"}
    for name, lab in labels.items():
        rows = out_cases[name]["by_year"]
        L.append(f"| Added need, {lab} | " + " | ".join(tr(rows[str(y)]["added_need_gw"]) for y in YEARS) + " |")
        L.append(f"| US supply / need, {lab} | " + " | ".join(tr(rows[str(y)]["ratio_us"], 2) for y in YEARS) + " |")
        L.append(f"| P(US short), {lab} | " + " | ".join(pc(rows[str(y)]["p_short_us"]) for y in YEARS) + " |")
        L.append(f"| Sets short, {lab} (P50; P90) | " + " | ".join(f(rows[str(y)]["sets_short_gw"]["p50"]) + "; " + f(rows[str(y)]["sets_short_gw"]["p90"]) for y in YEARS) + " |")
        L.append(f"| AI grid power waiting for sets, {lab} (P50; P90) | " + " | ".join(
            f(rows[str(y)]["ai_grid_gw_waiting_for_sets"]["p50"]) + "; " + f(rows[str(y)]["ai_grid_gw_waiting_for_sets"]["p90"]) for y in YEARS) + " |")
    L.append("| P(US short), US-wide grid rules (WP32) | " + " | ".join(pc(base_rows[str(y)]["p_short_us_us_wide_grid_rules"]) for y in YEARS) + " |")
    L.append("| P(US short), US-wide one-to-one (WP32) | " + " | ".join(pc(base_rows[str(y)]["p_short_us_us_wide_one_to_one"]) for y in YEARS) + " |")
    L += ["", "DOE orders to PJM in 2026:", "", "| Order | Days | Event |", "|---|---:|---|"]
    for o in P["orders_pjm_2026"]:
        d0 = dt.date.fromisoformat(o["first_day"])
        d1 = dt.date.fromisoformat(o["last_day"])
        L.append(f"| {o['order']} ({o['first_day']} to {o['last_day']}) | {(d1 - d0).days + 1} | {o['event']} |")
    L.append("")
    if "wp44" in out:
        w = out["wp44"]
        fs = w["filed_services"]
        L += ["## PJM's filings of 16 November 2026, the load transfers and the permit limits (WP44)", "",
              f"PJM already serves about {w['pjm_existing_computational_load_gw']} GW of computational load. Load moved off the grid to on-site generators in "
              + ", ".join(f"{e['date']} ({f(e['mw'] / 1000.0)} GW)" for e in w["pjm_load_transfer_events"])
              + f"; the largest was {pc(w['largest_transfer_share_of_existing_load'])} of the existing load. Ride-through rules ({fs['ride_through_filing']}) are asked from {fs['ride_through_effective_requested']}; "
              f"interim and non-firm services ({fs['services_filing']}) from {fs['services_effective_requested']}; Fast Energization opens in {fs['fast_energization_first_window']} and its first cycle ends in {fs['fast_energization_first_cycle_ends']}.", ""]
        for sname, sv in w["sensitivities"].items():
            L += [f"Sensitivity: the rule in force from {sv['from_date']} ({pc(sv['rule_in_force_share']['2027'])} of 2027; WP43 uses {pc(in_force[2027])}). 2028 onward does not change.", "",
                  "| Case | P(US short) 2027, WP43 | P(US short) 2027, from the filed date | US supply / need P50 2027, WP43 | Same, from the filed date |", "|---|---:|---:|---:|---:|"]
            for name, lab in labels.items():
                a = out_cases[name]["by_year"]["2027"]
                b = sv["cases"][name]["by_year"]["2027"]
                L.append(f"| {lab} | {pc(a['p_short_us'])} | {pc(b['p_short_us'])} | {f(a['ratio_us'][1], 2)} | {f(b['ratio_us'][1], 2)} |")
            L.append("")
        if w["virginia"]["by_year"]:
            L += ["Virginia (Dominion zone): the part of US AI grid adds that Virginia's generator rules touch (Tier 4-equivalent limits for permits applied for from 1 July 2026; no diesel demand response).", "",
                  "| Year | Share of US AI grid adds | AI grid adds, GW | Sets at today's cover, GW | Sets at one-to-one cover, GW | Share of US need at today's cover |", "|---|---:|---:|---:|---:|---:|"]
            for ys, v in w["virginia"]["by_year"].items():
                L.append(f"| {ys} | {pc(v['share_of_us_ai_grid_adds'])} | {tr(v['ai_grid_adds_gw'])} | {tr(v['sets_gw_today_cover'])} | {tr(v['sets_gw_one_to_one'])} | {pc(v['share_of_us_need_today_cover'])} |")
            L.append("")
        t = w.get("tier4_aftertreatment")
        if t:
            u, sh = t["usd_per_kw"], t["share_of_p50_set_price"]
            va = t["virginia_usd_m_p50"]
            L += [f"Tier 4 controls add ${f(u[1], 0)} per kW to a set (${f(u[0], 0)}-{f(u[2], 0)}), {pc(sh[1])} of the standby model's P50 price of ${f(t['p50_set_price_usd_per_kw'], 0)} per kW ({pc(sh[0])}-{pc(sh[2])}). "
                  + "On Virginia's sets (P50) that is " + "; ".join(f"{ys}: ${f(v['today_cover'], 0)}M at today's cover, ${f(v['one_to_one'], 0)}M at one-to-one" for ys, v in va.items()) + ".", ""]
    with open(os.path.join(out_dir, "pjm_backup_check.md"), "w", encoding="utf-8") as fh:
        fh.write("\n".join(L))
    print("\n".join(L))


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
