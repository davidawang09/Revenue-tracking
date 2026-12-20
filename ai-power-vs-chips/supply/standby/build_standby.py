"""Standby generators for data centers: made against needed, 2026-2030 (WP32, 2026-12-18).

Need = facility power added in the year (the gap model v4.11 for the US; the gap model's chips
outside the US; two rows outside the model) x MW of standby generator nameplate per MW of
facility power ("cover"), plus US replacement. Supply = each maker's 2026 data-center genset
revenue / price, grown by year, split US / rest of world. Three cases for the US AI grid-connected
cover: today's designs (base), grid rules that make large loads curtailable, and a return to the
traditional one-to-one cover. Reads only; changes no model output.

Run: python3 -I supply/standby/build_standby.py   (no arguments; 40,000 draws; about a second)
Writes: supply/standby/out/standby_balance.json, supply/standby/out/standby_table.md
"""
import json
import math
import os
from decimal import ROUND_HALF_UP, Decimal

import numpy as np
import os as _os, sys as _sys  # noqa: E401  WP109: one rounding rule for every script
_sys.path.insert(0, _os.path.join(_os.path.dirname(_os.path.abspath(__file__)), "..", "..", "lib"))
from hround import hq  # noqa: E402  (lib/hround.py: round half-up on a tie, as the doc does)

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
YEARS = [2026, 2027, 2028, 2029, 2030]
SEED = 2026121832
N = 40000


def J(rel):
    with open(os.path.join(ROOT, rel), encoding="utf-8") as fh:
        return json.load(fh)


def r(x, nd=1):
    """Round half up (the doc's rule), from the shortest decimal form of the float."""
    if x is None:
        return None
    q = Decimal(1).scaleb(-nd)
    return float(hq(Decimal(repr(float(x))), q))


def trip(a, nd=1):
    q = np.percentile(a, [10, 50, 90])
    return [r(v, nd) for v in q]


def tri_q(u, rg):
    """Triangular quantile at u (so one draw can share a quantile across years)."""
    lo, mo, hi = (float(v) for v in rg)
    if hi <= lo:
        return np.full_like(u, mo)
    c = (mo - lo) / (hi - lo)
    return np.where(u < c, lo + np.sqrt(u * (hi - lo) * (mo - lo)), hi - np.sqrt((1 - u) * (hi - lo) * (hi - mo)))


def split_normal(z, p10, p50, p90):
    k = 1.2815515655446004
    lo = (p50 - p10) / k
    hi = (p90 - p50) / k
    return np.where(z < 0, p50 + z * lo, p50 + z * hi)


IN = J("supply/standby/inputs/standby_inputs.json")
GAP = J("model/results/gap_results_v4.json")
BASE = {row["year"]: row for row in GAP["base"]}
rng = np.random.default_rng(SEED)


def gap_draws(key, rho=0.5):
    """Draws of a gap-model line for each year, sharing a factor across years (as the chain does)."""
    zc = rng.standard_normal(N)
    out = {}
    for y in YEARS:
        z = math.sqrt(rho) * zc + math.sqrt(1 - rho) * rng.standard_normal(N)
        p10, p50, p90 = BASE[y][key]
        out[y] = np.maximum(split_normal(z, p10, p50, p90), 0.0)
    return out


grid = gap_draws("grid")
btm = gap_draws("btm_load")
chip_global = gap_draws("chip_global", rho=0.8)
ai_share = {y: np.clip(split_normal(rng.standard_normal(N), *BASE[y]["ai_share"]), 0.0, 1.0) for y in YEARS}

# US chips scale with the global draw (the US share is the gap model's P50 ratio in each year)
chip_us = {y: chip_global[y] * BASE[y]["chip_us"][1] / BASE[y]["chip_global"][1] for y in YEARS}
outside = {y: np.maximum(chip_global[y] - chip_us[y], 0.0) for y in YEARS}

C = IN["coverage"]
u_cov = {k: rng.uniform(0, 1, N) for k in ("ai", "onsite", "trad", "nonus", "case")}
cov = {
    "us_ai_grid": tri_q(u_cov["ai"], C["us_ai_grid"]["range"]),
    "us_ai_onsite": tri_q(u_cov["onsite"], C["us_ai_onsite"]["range"]),
    "traditional": tri_q(u_cov["trad"], C["traditional"]["range"]),
    "non_us_ai": tri_q(u_cov["nonus"], C["non_us_ai"]["range"]),
    "case_grid_rules": tri_q(u_cov["case"], C["case_grid_rules"]["range"]),
    "case_full_backup": tri_q(u_cov["case"], C["case_full_backup"]["range"]),
}
repl = tri_q(rng.uniform(0, 1, N), IN["replacement_gw_per_year_us"]["range"])
u_nonus = rng.uniform(0, 1, N)
u_china = rng.uniform(0, 1, N)
nonus_nonai = {y: tri_q(u_nonus, IN["non_us_non_ai_facility_gw"][str(y)]) for y in YEARS}
china_ai = {y: tri_q(u_china, IN["china_domestic_ai_facility_gw"][str(y)]) for y in YEARS}

# Supply: one price draw for all Western makers; each maker's revenue, growth and US share drawn once
price = tri_q(rng.uniform(0, 1, N), IN["price_usd_b_per_gw"]["range"])
makers = []
for m in IN["makers"]:
    rev = tri_q(rng.uniform(0, 1, N), m["dc_revenue_usd_b_2026"]["range"])
    pf = tri_q(rng.uniform(0, 1, N), m["price_factor"]) if "price_factor" in m else 1.0
    gw = {2026: rev / (price * pf)}
    u_g = rng.uniform(0, 1, N)
    for y in YEARS[1:]:
        gw[y] = gw[y - 1] * tri_q(u_g, m["growth"][str(y)])
    us = tri_q(rng.uniform(0, 1, N), m["us_share"])
    makers.append({"maker": m["maker"], "gw": gw, "us": {y: gw[y] * us for y in YEARS}})

supply_global = {y: sum(m["gw"][y] for m in makers) for y in YEARS}
supply_us = {y: sum(m["us"][y] for m in makers) for y in YEARS}


def need_us(y, cov_ai):
    a = ai_share[y]
    return grid[y] * (a * cov_ai + (1 - a) * cov["traditional"]) + btm[y] * cov["us_ai_onsite"] + repl


def need_non_us(y):
    return outside[y] * cov["non_us_ai"] + nonus_nonai[y] * cov["traditional"] + china_ai[y] * cov["non_us_ai"]


CASES = {"base": cov["us_ai_grid"], "grid_rules": cov["case_grid_rules"], "full_backup": cov["case_full_backup"]}
res = {}
for y in YEARS:
    nu = {k: need_us(y, v) for k, v in CASES.items()}
    nn = need_non_us(y)
    row = {
        "need_us_gw": {k: trip(v) for k, v in nu.items()},
        "need_us_parts_p50": {
            "ai_grid": r(np.median(grid[y] * ai_share[y] * cov["us_ai_grid"])),
            "non_ai_grid": r(np.median(grid[y] * (1 - ai_share[y]) * cov["traditional"])),
            "on_site": r(np.median(btm[y] * cov["us_ai_onsite"])),
            "replacement": r(np.median(repl)),
        },
        "need_outside_us_gw": trip(nn),
        "need_global_gw_base": trip(nu["base"] + nn),
        "supply_global_gw": trip(supply_global[y]),
        "supply_us_gw": trip(supply_us[y]),
        "supply_by_maker_gw_p50": {m["maker"]: [r(np.median(m["gw"][y])), r(np.median(m["us"][y]))] for m in makers},
        "ratio_us": {k: trip(supply_us[y] / v, 2) for k, v in nu.items()},
        "p_short_us": {k: r(float(np.mean(supply_us[y] < v)), 3) for k, v in nu.items()},
        "ratio_global_base": trip(supply_global[y] / (nu["base"] + nn), 2),
        "p_short_global_base": r(float(np.mean(supply_global[y] < nu["base"] + nn)), 3),
        "ai_grid_gw_waiting_for_sets": {},
    }
    # If short, the AI grid-connected power that cannot get its sets in the year (facility GW)
    for k, v in nu.items():
        cv = CASES[k] * ai_share[y]
        gap_gw = np.maximum(v - supply_us[y], 0.0) / np.maximum(cv, 1e-6)
        gap_gw = np.minimum(gap_gw, grid[y])
        row["ai_grid_gw_waiting_for_sets"][k] = {"p50": r(np.median(gap_gw)), "p90": r(np.percentile(gap_gw, 90)), "mean": r(float(np.mean(gap_gw)))}
    res[str(y)] = row

# The installed-base check: US need 2026-2030 against the 55 GW base of 2024
cum_need_base = sum(need_us(y, cov["us_ai_grid"]) for y in YEARS)
cum_need_full = sum(need_us(y, cov["case_full_backup"]) for y in YEARS)
# The cover at which US supply just meets the need, by year (P50 of the draws)
breakeven_cover = {}
for y in YEARS:
    a = ai_share[y]
    rest = grid[y] * (1 - a) * cov["traditional"] + btm[y] * cov["us_ai_onsite"] + repl
    be = (supply_us[y] - rest) / np.maximum(grid[y] * a, 1e-6)
    breakeven_cover[str(y)] = trip(be, 2)

out = {
    "_about": "WP32 (2026-12-18): standby generators for data centers, made against needed, 2026-2030, GW of generator nameplate a year. Need: the gap model's grid and on-site power switched on (v4.11) split by its AI share, the chips outside the US, two rows outside the model, x the cover (MW of sets per MW of facility power) + US replacement. Supply: maker data-center genset revenue / price x growth, split by US share. Triples are [P10, P50, P90]. Changes no model output. See supply/standby/build_standby.py.",
    "basis": {"seed": SEED, "draws": N, "inputs": "supply/standby/inputs/standby_inputs.json", "gap_model": "model/results/gap_results_v4.json (v4.11)",
              "cover_p50": {k: r(np.median(v), 2) for k, v in cov.items()}},
    "by_year": res,
    "cover_at_which_us_supply_meets_need": breakeven_cover,
    "us_need_2026_2030_gw": {"base": trip(cum_need_base, 0), "full_backup": trip(cum_need_full, 0), "installed_us_dc_diesel_2024_gw": 55},
    "label_note": "Need and supply are [E] built on [F, secondary] maker statements; see _sources in the inputs.",
}
os.makedirs(os.path.join(ROOT, "supply/standby/out"), exist_ok=True)
with open(os.path.join(ROOT, "supply/standby/out/standby_balance.json"), "w", encoding="utf-8") as fh:
    json.dump(out, fh, indent=1, ensure_ascii=False)
    fh.write("\n")


def f(x, nd=1):
    return f"{x:,.{nd}f}"


def tr(t, nd=1):
    return f"{f(t[1], nd)} ({f(t[0], nd)}-{f(t[2], nd)})"


L = ["# Standby generators for data centers, made against needed, 2026-2030 (WP32)", "",
     "GW of generator nameplate a year; P50 (P10-P90). Written by supply/standby/build_standby.py.", "",
     "| | " + " | ".join(str(y) for y in YEARS) + " |", "|---|" + "---:|" * len(YEARS)]
L.append("| US need, today's designs | " + " | ".join(tr(res[str(y)]["need_us_gw"]["base"]) for y in YEARS) + " |")
L.append("| ... AI grid-connected | " + " | ".join(f(res[str(y)]["need_us_parts_p50"]["ai_grid"]) for y in YEARS) + " |")
L.append("| ... non-AI grid-connected | " + " | ".join(f(res[str(y)]["need_us_parts_p50"]["non_ai_grid"]) for y in YEARS) + " |")
L.append("| ... on-site power sites | " + " | ".join(f(res[str(y)]["need_us_parts_p50"]["on_site"]) for y in YEARS) + " |")
L.append("| ... replacement | " + " | ".join(f(res[str(y)]["need_us_parts_p50"]["replacement"]) for y in YEARS) + " |")
L.append("| US need, grid rules (cover 0.5-0.8) | " + " | ".join(tr(res[str(y)]["need_us_gw"]["grid_rules"]) for y in YEARS) + " |")
L.append("| US need, one-to-one cover | " + " | ".join(tr(res[str(y)]["need_us_gw"]["full_backup"]) for y in YEARS) + " |")
L.append("| US supply | " + " | ".join(tr(res[str(y)]["supply_us_gw"]) for y in YEARS) + " |")
for k, lab in (("base", "today's designs"), ("grid_rules", "grid rules"), ("full_backup", "one-to-one cover")):
    L.append(f"| US supply / need, {lab} | " + " | ".join(tr(res[str(y)]["ratio_us"][k], 2) for y in YEARS) + " |")
    L.append(f"| P(US short), {lab} | " + " | ".join(f(res[str(y)]["p_short_us"][k] * 100, 0) + "%" for y in YEARS) + " |")
L.append("| AI grid power waiting for sets, one-to-one cover (P50; P90) | " + " | ".join(
    f(res[str(y)]["ai_grid_gw_waiting_for_sets"]["full_backup"]["p50"]) + "; " + f(res[str(y)]["ai_grid_gw_waiting_for_sets"]["full_backup"]["p90"]) for y in YEARS) + " |")
L.append("| Cover at which US supply meets need | " + " | ".join(tr(breakeven_cover[str(y)], 2) for y in YEARS) + " |")
L.append("| Need outside the US | " + " | ".join(tr(res[str(y)]["need_outside_us_gw"]) for y in YEARS) + " |")
L.append("| World supply | " + " | ".join(tr(res[str(y)]["supply_global_gw"]) for y in YEARS) + " |")
L.append("| World supply / need, today's designs | " + " | ".join(tr(res[str(y)]["ratio_global_base"], 2) for y in YEARS) + " |")
L += ["", "Supply by maker (world; US), GW, P50:", "", "| Maker | " + " | ".join(str(y) for y in YEARS) + " |", "|---|" + "---:|" * len(YEARS)]
for m in makers:
    L.append(f"| {m['maker']} | " + " | ".join(f(res[str(y)]['supply_by_maker_gw_p50'][m['maker']][0]) + "; " + f(res[str(y)]['supply_by_maker_gw_p50'][m['maker']][1]) for y in YEARS) + " |")
L += ["", f"US need 2026-2030: {tr(out['us_need_2026_2030_gw']['base'], 0)} GW at today's designs and {tr(out['us_need_2026_2030_gw']['full_backup'], 0)} GW at one-to-one cover, against 55 GW of US data-center diesel installed in 2024.", ""]
with open(os.path.join(ROOT, "supply/standby/out/standby_table.md"), "w", encoding="utf-8") as fh:
    fh.write("\n".join(L))
print("\n".join(L))
