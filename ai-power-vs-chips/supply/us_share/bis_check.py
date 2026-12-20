"""WP41 (2026-12-18): BIS remote-access rule, 2027-2028 sensitivity of the US gap.

Question: WS12 set the 2027-2028 US share of global AI chips before the BIS interim final rule on remote access
(issued 16 Nov 2026, published 19 Nov 2026). The rule puts advanced-chip exports to Malaysia, Indonesia, Singapore,
Thailand and Brazil under case-by-case licenses for buyers whose parent is not in the US. If some of the chips that
would have gone there go to US sites instead, the US share rises. How much does that move the 2027-2028 gap and the
chance that chips bind?

Method: run the gap model's own draws (model/gap_model_v4.py, everything above `R_BASE = simulate(BASE)`, which only
reads inputs and makes draws; nothing is written) for the base and for cases that add points to the US share in 2027
and 2028 (p50, p10 and p90 alike; 2026 and 2029-2030 unchanged). Common random numbers, so deltas are not noise. The
base must match model/results/gap_results_v4.json exactly (checked).

Usage: python3 -I supply/us_share/bis_check.py supply/us_share/inputs/bis_check_inputs.json supply/us_share/out
(run from ai-power-vs-chips/). Writes bis_check.json and bis_check.md.
"""
import json
import os
import sys
from decimal import Decimal, ROUND_HALF_UP
import os as _os, sys as _sys  # noqa: E401  WP109: one rounding rule for every script
_sys.path.insert(0, _os.path.join(_os.path.dirname(_os.path.abspath(__file__)), "..", "..", "lib"))
from hround import hround, hq  # noqa: E402  (lib/hround.py: round half-up on a tie, as the doc does)

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
MARK = "R_BASE = simulate(BASE)"


def rh(x, nd=1):
    q = Decimal(1).scaleb(-nd)
    return float(hq(Decimal(repr(float(x))), q))


def load_model(path):
    src = open(path, encoding="utf-8").read()
    i = src.index(MARK)
    head = src[:i]
    ns = {"__file__": path, "__name__": "gap_model_head"}
    exec(compile(head, path, "exec"), ns)
    return ns


def variant(ns, **kw):
    base = ns["BASE"]
    p = json.loads(json.dumps({k: v for k, v in base.items() if k != "growth"}))
    p["growth"] = dict(base["growth"])
    p.update(kw)
    return p


def main(inp_path, out_dir):
    P = json.load(open(inp_path))
    model_path = os.path.join(ROOT, P["model"])
    ns = load_model(model_path)
    base_rows = ns["summarize"](ns["simulate"](ns["BASE"]))
    ref = json.load(open(os.path.join(ROOT, P["base_results"])))["base"]
    keys = ("chip_us", "power_ai", "gap", "cum_gap", "p_chips_bind", "idle_power_end", "p_idle_power_end")
    for a, b in zip(base_rows, ref):
        for k in keys:
            assert a[k] == b[k], (a["year"], k, a[k], b[k])

    share = [list(x) for x in ns["BASE"]["us_share"]]   # (p50, p10, p90) by year 2026-2030
    years = ns["YEARS"]
    out = {
        "_about": P["_about"],
        "inputs": os.path.relpath(os.path.abspath(inp_path), ROOT),
        "base_reproduced": True,
        "base_us_share_p50": {str(y): share[t][0] for t, y in enumerate(years)},
        "rule_facts": P["rule_facts"],
        "cases": {},
    }

    def row(rs, t):
        r = rs[t]
        return {k: r[k] for k in ("chip_global", "chip_us", "power_ai", "gap", "cum_gap", "p_chips_bind",
                                  "idle_power_end", "p_idle_power_end")}

    out["base"] = {str(years[t]): row(base_rows, t) for t in (1, 2)}
    for name, pts in P["cases_pts"].items():
        sh = [list(x) for x in share]
        for t in (1, 2):
            sh[t] = [hround(v + pts / 100.0, 4) for v in sh[t]]
        rows = ns["summarize"](ns["simulate"](variant(ns, us_share=[tuple(x) for x in sh])))
        c = {"shift_pts": pts, "us_share_p50": {str(years[t]): sh[t][0] for t in (1, 2)}}
        for t in (1, 2):
            y = str(years[t])
            b, r = row(base_rows, t), row(rows, t)
            c[y] = r
            c[y + "_delta"] = {
                "chip_us_p50": rh(r["chip_us"][1] - b["chip_us"][1]),
                "gap_p50": rh(r["gap"][1] - b["gap"][1]),
                "p_chips_bind_pts": rh(100 * (r["p_chips_bind"] - b["p_chips_bind"]), 1),
                "cum_gap_p50": rh(r["cum_gap"][1] - b["cum_gap"][1]),
                "idle_power_end_p50": rh(r["idle_power_end"][1] - b["idle_power_end"][1]),
                "p_idle_power_end_pts": rh(100 * (r["p_idle_power_end"] - b["p_idle_power_end"]), 1),
            }
        out["cases"][name] = c

    # the opposite direction, for scale: the model's ex_us_surge case (-3 / -6 points), from the saved results
    sur = json.load(open(os.path.join(ROOT, P["base_results"])))["scenarios"]["ex_us_surge"]
    out["for_scale_ex_us_surge"] = {str(r["year"]): {"p_chips_bind": r["p_chips_bind"], "gap": r["gap"],
                                                      "chip_us": r["chip_us"]} for r in sur if r["year"] in (2027, 2028)}
    cen = out["cases"]["central"]
    bnd = out["cases"]["whole_region"]
    b27, b28 = out["base"]["2027"], out["base"]["2028"]
    out["verdict"] = (
        "[I] Small. At the central case (+{c:.1f} points of global chip GW to US sites) 2027 US chip demand rises "
        "{d27:.1f} GW at P50 and the chance that chips bind falls from {p0:.0%} to {p1:.0%}; 2028 from {q0:.0%} to "
        "{q1:.0%}. Even the bound (every chip bound for Malaysia, Indonesia, Thailand and Brazil comes to the US: "
        "+{w:.1f} points) leaves chips binding in {pb27:.0%} of 2027 runs and {pb28:.0%} of 2028 runs. The rule "
        "points the same way as the US-share risk the doc already flags (the model's US share is more likely too "
        "low than too high), but it does not change the call.").format(
            c=cen["shift_pts"], d27=cen["2027_delta"]["chip_us_p50"], p0=b27["p_chips_bind"],
            p1=cen["2027"]["p_chips_bind"], q0=b28["p_chips_bind"], q1=cen["2028"]["p_chips_bind"],
            w=bnd["shift_pts"], pb27=bnd["2027"]["p_chips_bind"], pb28=bnd["2028"]["p_chips_bind"])
    out["caveats"] = [
        "[E] The non-US-parent share (0.5) and the share redirected to US sites (0.5) are estimates; nobody publishes "
        "either. The whole-region case is an upper bound, not a forecast.",
        "[I] If the stopped chips are simply not bought (money falls with them), US chips do not rise and the gap "
        "does not move; that is the zero case.",
        "[E] 2029-2030 are unchanged here: WS22 already carries the rule (-1.0 point in 2029, -2.07 cumulative in "
        "2030, P50, in the net term).",
    ]

    os.makedirs(out_dir, exist_ok=True)
    with open(os.path.join(out_dir, "bis_check.json"), "w") as f:
        json.dump(out, f, indent=1)

    L = ["# BIS remote-access rule: 2027-2028 sensitivity (WP41, 2026-12-18)", "",
         out["verdict"], "",
         "| Case | Points to US | Year | US chips P50 (GW) | Gap P50 (GW) | P(chips bind) | Idle power at year end P50 (GW) |",
         "|---|---|---|---|---|---|---|"]
    for t in ("2027", "2028"):
        b = out["base"][t]
        L.append("| Base | 0 | {} | {} | {} | {:.0%} | {} |".format(t, b["chip_us"][1], b["gap"][1],
                                                                   b["p_chips_bind"], b["idle_power_end"][1]))
    for name, c in out["cases"].items():
        for t in ("2027", "2028"):
            r = c[t]
            L.append("| {} | +{} | {} | {} | {} | {:.0%} | {} |".format(name.replace("_", " "), c["shift_pts"], t,
                                                                      r["chip_us"][1], r["gap"][1],
                                                                      r["p_chips_bind"], r["idle_power_end"][1]))
    L += ["", "Rule facts: " + out["rule_facts"], "", "Caveats:"] + ["- " + x for x in out["caveats"]]
    with open(os.path.join(out_dir, "bis_check.md"), "w") as f:
        f.write("\n".join(L) + "\n")
    print(out["verdict"])
    for name, c in out["cases"].items():
        print(name, c["shift_pts"], c["2027_delta"], c["2028_delta"])


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
