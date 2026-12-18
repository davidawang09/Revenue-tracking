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

Run: python3 -I supply/standby/pjm_backup_check.py supply/standby/inputs/pjm_backup_inputs.json supply/standby/out
Writes: <out>/pjm_backup_check.json, <out>/pjm_backup_check.md
"""
import datetime as dt
import json
import os
import sys

import numpy as np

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

    def case_cover(y, case):
        s = in_force[y] * share[y]
        c_pjm = np.maximum(cov[case["cover"]], base_cov)  # a rule is a floor: a site that carries more keeps it
        if "battery_share_of_added_cover" in case:
            rng_b = np.random.default_rng(case["battery_seed"])
            bat = tri_q(rng_b.uniform(0, 1, N), case["battery_share_of_added_cover"])
            c_pjm = base_cov + (c_pjm - base_cov) * (1.0 - bat)
        return s * c_pjm + (1.0 - s) * base_cov

    out_cases = {}
    for name, case in P["cases"].items():
        rows = {}
        for y in YEARS:
            cv = case_cover(y, case)
            nu = need_us(y, cv)
            short = np.maximum(nu - supply_us[y], 0.0)
            wait = np.minimum(short / np.maximum(cv * ai_share[y], 1e-6), grid[y])
            rows[str(y)] = {
                "pjm_share_of_rule": r(in_force[y] * share[y], 3),
                "need_us_gw": trip(nu),
                "added_need_gw": trip(nu - base_need[y]),
                "ratio_us": trip(supply_us[y] / nu, 2),
                "p_short_us": r(float(np.mean(supply_us[y] < nu)), 3),
                "sets_short_gw": {"p50": r(np.median(short)), "p90": r(np.percentile(short, 90)), "mean": r(float(np.mean(short)))},
                "ai_grid_gw_waiting_for_sets": {"p50": r(np.median(wait)), "p90": r(np.percentile(wait, 90)), "mean": r(float(np.mean(wait)))},
            }
        out_cases[name] = {"about": case["about"], "label": case["label"], "by_year": rows}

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
    os.makedirs(out_dir, exist_ok=True)
    with open(os.path.join(out_dir, "pjm_backup_check.json"), "w", encoding="utf-8") as fh:
        json.dump(out, fh, indent=1, ensure_ascii=False)
        fh.write("\n")

    def f(x, nd=1):
        return f"{x:,.{nd}f}"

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
    with open(os.path.join(out_dir, "pjm_backup_check.md"), "w", encoding="utf-8") as fh:
        fh.write("\n".join(L))
    print("\n".join(L))


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
