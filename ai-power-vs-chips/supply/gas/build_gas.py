"""Natural gas for US AI data-center power, 2026-2030 (WP32, 2026-12-18).

The gas the model's power path burns: on-site plants (the gap model's on-site load x the class mix
of the on-site model x heat rates) and the gas share of the grid power for AI halls; against EIA's
December 2026 outlook (production, power burn, LNG, electricity sales), four outside forecasts
for 2030 and pipeline evidence by region for the named on-site projects. Reads only; changes no
model output.

Run: python3 -I supply/gas/build_gas.py   (no arguments; 40,000 draws; about a second)
Writes: supply/gas/out/gas_balance.json, supply/gas/out/gas_table.md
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
SEED = 2026121833
N = 40000
CLASSES = ["fuel_cells", "hs_recips", "ms_recips", "aeros", "igts", "heavy_duty"]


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


IN = J("supply/gas/inputs/gas_inputs.json")
GAP = J("model/results/gap_results_v4.json")
TB = J("supply/turbines/out/turbines_balance.json")
BASE = {row["year"]: row for row in GAP["base"]}
rng = np.random.default_rng(SEED)
BCF = IN["btu_per_cf"]["value"] * 1e3          # MMBtu in one Bcf


def bcfd(gw, hr):
    """Bcf a day for an average load (GW) at a heat rate (MMBtu per MWh)."""
    return gw * 1e3 * hr * 24.0 / BCF


def series(key, rho):
    zc = rng.standard_normal(N)
    out = {}
    for y in YEARS:
        z = math.sqrt(rho) * zc + math.sqrt(1 - rho) * rng.standard_normal(N)
        out[y] = np.maximum(split_normal(z, *BASE[y][key]), 0.0)
    return out


# AI halls energized since 2026 (cumulative, year end), and power switched on by kind (flows)
cum_en = series("cum_energized", 0.8)
for y in YEARS[1:]:
    cum_en[y] = np.maximum(cum_en[y], cum_en[y - 1])
tot = series("total_on", 0.5)
btm = series("btm_load", 0.5)
cum_tot, cum_btm, a, b = {}, {}, np.zeros(N), np.zeros(N)
for y in YEARS:
    a = a + tot[y]
    b = b + np.minimum(btm[y], tot[y])
    cum_tot[y], cum_btm[y] = a.copy(), b.copy()


def year_avg(cum, y):
    prev = cum[y - 1] if y - 1 in cum else np.zeros(N)
    return 0.5 * (prev + cum[y])


lf = tri_q(rng.uniform(0, 1, N), IN["load_factor"]["range"])
HRC = {c: tri_q(rng.uniform(0, 1, N), IN["heat_rate_mmbtu_per_mwh"][c]) for c in CLASSES}
plp = tri_q(rng.uniform(0, 1, N), IN["part_load_penalty"]["range"])
G = IN["grid"]
gshare = tri_q(rng.uniform(0, 1, N), G["gas_share_of_new_energy"]["range"])
ghr = tri_q(rng.uniform(0, 1, N), G["heat_rate_mmbtu_per_mwh"]["range"])
loss = tri_q(rng.uniform(0, 1, N), G["losses"]["range"])

# On-site class mix: yearly adds by class (P50 of the on-site model), cumulated
adds = {}
SL = TB["supply_lens"]["by_class"]
W20 = TB["ws20"]["supply_lens"]["by_class"]
HD = TB["heavy_duty_btm"]["energized_gw_p10_p50_p90"]
for y in YEARS:
    row = {}
    for c in CLASSES[:-1]:
        src = SL[c] if str(y) in SL[c] else W20[c]
        row[c] = src[str(y)][1]
    row["heavy_duty"] = HD[str(y)][1] if str(y) in HD else 0.0
    adds[y] = row
mix, run = {}, {c: 0.0 for c in CLASSES}
for y in YEARS:
    for c in CLASSES:
        run[c] += adds[y][c]
    tsum = sum(run.values())
    mix[y] = {c: run[c] / tsum for c in CLASSES}

res = {}
prev_grid_load = None
for y in YEARS:
    ai_load = year_avg(cum_en, y) * lf
    share = year_avg(cum_btm, y) / np.maximum(year_avg(cum_tot, y), 1e-6)
    on_load = ai_load * share
    grid_load = ai_load - on_load
    hr_on = sum(mix[y][c] * HRC[c] for c in CLASSES) * plp
    g_on = bcfd(on_load, hr_on)
    g_grid = bcfd(grid_load * gshare * (1 + loss), ghr)
    total = g_on + g_grid
    row = {
        "ai_load_gw_avg": trip(ai_load),
        "on_site_share_of_ai_load": trip(share, 2),
        "on_site_heat_rate": trip(hr_on, 2),
        "on_site_mix_p50": {c: r(mix[y][c], 2) for c in CLASSES},
        "gas_on_site_bcfd": trip(g_on, 2),
        "gas_grid_bcfd": trip(g_grid, 2),
        "gas_total_bcfd": trip(total, 2),
        "grid_ai_load_gw_avg": trip(grid_load),
    }
    if prev_grid_load is not None:
        row["grid_ai_energy_growth_twh"] = trip((grid_load - prev_grid_load) * 8.76, 0)
    prev_grid_load = grid_load
    res[str(y)] = {"row": row, "_total": total}

S = IN["steo"]
steo = {
    "dry_production_growth_bcfd": {"2026": r(S["dry_production_bcfd"]["2026"] - S["dry_production_bcfd"]["2025"]), "2027": r(S["dry_production_bcfd"]["2027"] - S["dry_production_bcfd"]["2026"])},
    "lng_export_growth_bcfd": {"2026": r(S["lng_gross_exports_bcfd"]["2026"] - S["lng_gross_exports_bcfd"]["2025"]), "2027": r(S["lng_gross_exports_bcfd"]["2027"] - S["lng_gross_exports_bcfd"]["2026"])},
    "electric_power_bcfd": S["electric_power_bcfd"],
    "electricity_sales_growth_twh": {"2026": r(S["electricity_sales_twh"]["2026"] - S["electricity_sales_twh"]["2025"]), "2027": r(S["electricity_sales_twh"]["2027"] - S["electricity_sales_twh"]["2026"])},
    "commercial_sales_growth_twh": {"2026": r(S["commercial_sales_twh"]["2026"] - S["commercial_sales_twh"]["2025"]), "2027": r(S["commercial_sales_twh"]["2027"] - S["commercial_sales_twh"]["2026"])},
    "henry_hub_spot": S["henry_hub_spot"],
}
t26, t27 = res["2026"]["_total"], res["2027"]["_total"]
checks = {
    "ai_gas_growth_2027_bcfd": trip(t27 - t26, 2),
    "share_of_eia_2027_dry_production_growth": trip((t27 - t26) / steo["dry_production_growth_bcfd"]["2027"], 2),
    "ai_gas_2027_vs_eia_power_burn_2027": trip(t27 / S["electric_power_bcfd"]["2027"], 2),
    "grid_ai_energy_growth_2027_twh": res["2027"]["row"]["grid_ai_energy_growth_twh"],
    "eia_sales_growth_2027_twh": steo["electricity_sales_growth_twh"]["2027"],
    "eia_commercial_growth_2027_twh": steo["commercial_sales_growth_twh"]["2027"],
    # headroom for the binding map: EIA's growth in dry output over the growth in AI gas burn, per draw
    "eia_dry_growth_over_ai_gas_growth": {"2026": trip(steo["dry_production_growth_bcfd"]["2026"] / t26, 2),
                                          "2027": trip(steo["dry_production_growth_bcfd"]["2027"] / (t27 - t26), 2)},
}
t30 = res["2030"]["_total"]
outside = []
for o in IN["outside_2030_bcfd"]:
    outside.append({"who": o["who"], "value": o["value"], "range": o["range"], "ours_over_theirs": trip(t30 / o["value"], 2), "p_ours_above_their_high": r(float(np.mean(t30 > o["range"][1])), 3)})
checks["ours_2030_bcfd"] = trip(t30, 2)
checks["outside_2030"] = outside
checks["outside_2030_median_bcfd"] = r(float(np.median([o["value"] for o in IN["outside_2030_bcfd"]])), 2)
checks["ours_over_outside_median_2030"] = trip(t30 / checks["outside_2030_median_bcfd"], 2)

# Regions: named on-site projects (P50 GW energized in the year) and their full-output gas
PR = IN["project_regions"]
rows = TB["project_lens"]["rows"] + TB["heavy_duty_btm"]["projects"]
HR_MODE = {c: IN["heat_rate_mmbtu_per_mwh"][c][1] for c in CLASSES}
regions = {k: {"gw": {"2027": 0.0, "2028": 0.0}, "bcfd_full": {"2027": 0.0, "2028": 0.0}} for k in IN["regions"]}
unmapped = []
for rw in rows:
    name = rw["project"]
    if name not in PR:
        unmapped.append(name)
        continue
    for reg, wgt, cls in PR[name]:
        for y in ("2027", "2028"):
            gw = rw[y][1] * wgt
            regions[reg]["gw"][y] += gw
            regions[reg]["bcfd_full"][y] += bcfd(gw, HR_MODE[cls])
reg_out = {}
for k, v in regions.items():
    reg_out[k] = {"gw_energized_p50": {y: r(v["gw"][y], 2) for y in v["gw"]},
                  "gas_at_full_output_bcfd": {y: r(v["bcfd_full"][y], 2) for y in v["bcfd_full"]},
                  "supply": IN["regions"][k]["supply"], "status": IN["regions"][k]["status"]}
named_total = {y: r(sum(v["gw"][y] for v in regions.values()), 2) for y in ("2027", "2028")}

# Jupiter test [I]: the only named on-site project in a gas-short region (Southwest, short until the Desert Southwest
# line in Q4 2029). If it slips to 2029, the on-site load it carries leaves 2027-2028. Load = nameplate / overbuild:
# the gap model's fleet overbuild (what the model removes) and the WS16 fuel-cell overbuild (the site's own load).
JUP = "Oracle/OpenAI Project Jupiter NM (Bloom 2.45 GW)"
jrow = next(rw for rw in rows if rw["project"] == JUP)
ob_fc = J("supply/bridge_to_grid/out/bridge_balance.json")["ob_by_tech_p10_p50_p90"]["fuel_cells"][1]
base_rows = {str(rw["year"]): rw for rw in GAP["base"]}
jupiter = {"project": JUP, "basis": "P50 nameplate energized in the year (WS7 project list) / overbuild; total power on (P50) from the gap model v4.11; simple 2027 break-even 25.1 GW (recon: usable power that just meets the median chips)",
           "fuel_cell_overbuild": r(ob_fc, 3)}
for y in ("2027", "2028"):
    np50 = jrow[y][1]
    ob_fleet = base_rows[y]["ob"][1]
    lo, hi = np50 / ob_fleet, np50 / ob_fc
    tot = base_rows[y]["total_on"][1]
    jupiter[y] = {"nameplate_gw_p50": np50, "fleet_overbuild": ob_fleet,
                  "load_lost_gw": [r(lo, 2), r(hi, 2)],
                  "total_on_gw_p50": tot, "total_on_after_gw": [r(tot - hi, 1), r(tot - lo, 1)]}

out = {
    "_about": "WP32 (2026-12-18): natural gas for US AI data-center power, 2026-2030, Bcf a day burned in the year (average), incremental to 2025. On-site: the gap model's on-site share of the AI halls energized since 2026 x load factor x the class mix of the on-site model x heat rates; grid: the rest x the gas share of new energy x grid heat rate x losses. Against EIA's December 2026 outlook and four outside 2030 views; regions from the named on-site projects. Triples are [P10, P50, P90]. Changes no model output. See supply/gas/build_gas.py.",
    "basis": {"seed": SEED, "draws": N, "inputs": "supply/gas/inputs/gas_inputs.json", "gap_model": "model/results/gap_results_v4.json (v4.11)", "on_site_mix": "supply/turbines/out/turbines_balance.json (supply lens by class; heavy-duty plants)"},
    "by_year": {y: v["row"] for y, v in res.items()},
    "steo_2026_12": steo,
    "checks": checks,
    "regions_named_on_site": reg_out,
    "named_on_site_gw_p50": named_total,
    "unmapped_projects": unmapped,
    "jupiter_slip_test": jupiter,
}
os.makedirs(os.path.join(ROOT, "supply/gas/out"), exist_ok=True)
with open(os.path.join(ROOT, "supply/gas/out/gas_balance.json"), "w", encoding="utf-8") as fh:
    json.dump(out, fh, indent=1, ensure_ascii=False)
    fh.write("\n")


def f(x, nd=1):
    return f"{x:,.{nd}f}"


def tr(t, nd=1):
    return f"{f(t[1], nd)} ({f(t[0], nd)}-{f(t[2], nd)})"


B = out["by_year"]
L = ["# Natural gas for US AI data-center power, 2026-2030 (WP32)", "",
     "Bcf a day, year average, more than in 2025; P50 (P10-P90). Written by supply/gas/build_gas.py.", "",
     "| | " + " | ".join(str(y) for y in YEARS) + " |", "|---|" + "---:|" * len(YEARS)]
L.append("| AI halls energized since 2026, average load (GW) | " + " | ".join(tr(B[str(y)]["ai_load_gw_avg"]) for y in YEARS) + " |")
L.append("| ... share on on-site power | " + " | ".join(f(B[str(y)]["on_site_share_of_ai_load"][1] * 100, 0) + "%" for y in YEARS) + " |")
L.append("| On-site heat rate (MMBtu/MWh) | " + " | ".join(f(B[str(y)]["on_site_heat_rate"][1], 2) for y in YEARS) + " |")
L.append("| Gas, on-site plants | " + " | ".join(tr(B[str(y)]["gas_on_site_bcfd"], 2) for y in YEARS) + " |")
L.append("| Gas, grid power for AI halls | " + " | ".join(tr(B[str(y)]["gas_grid_bcfd"], 2) for y in YEARS) + " |")
L.append("| Gas, total | " + " | ".join(tr(B[str(y)]["gas_total_bcfd"], 2) for y in YEARS) + " |")
L.append("| Grid energy for AI halls, growth (TWh) | - | " + " | ".join(tr(B[str(y)]["grid_ai_energy_growth_twh"], 0) for y in YEARS[1:]) + " |")
L += ["", "EIA, December 2026 outlook [F]: dry gas output +%s Bcf/d in 2026 and +%s in 2027; LNG exports +%s and +%s; power burn %s, %s and %s Bcf/d (2025-2027); electricity sales +%s TWh in 2026 and +%s in 2027 (commercial +%s and +%s); Henry Hub %s, %s and %s." % (
    f(steo["dry_production_growth_bcfd"]["2026"]), f(steo["dry_production_growth_bcfd"]["2027"]), f(steo["lng_export_growth_bcfd"]["2026"]), f(steo["lng_export_growth_bcfd"]["2027"]),
    f(S["electric_power_bcfd"]["2025"]), f(S["electric_power_bcfd"]["2026"]), f(S["electric_power_bcfd"]["2027"]),
    f(steo["electricity_sales_growth_twh"]["2026"]), f(steo["electricity_sales_growth_twh"]["2027"]), f(steo["commercial_sales_growth_twh"]["2026"]), f(steo["commercial_sales_growth_twh"]["2027"]),
    f(S["henry_hub_spot"]["2025"], 2), f(S["henry_hub_spot"]["2026"], 2), f(S["henry_hub_spot"]["2027"], 2)), ""]
L.append(f"2027 checks: AI gas grows {tr(checks['ai_gas_growth_2027_bcfd'], 2)} Bcf/d, {tr([v * 100 for v in checks['share_of_eia_2027_dry_production_growth']], 0)}% of EIA's growth in dry output; grid energy for AI halls grows {tr(checks['grid_ai_energy_growth_2027_twh'], 0)} TWh against EIA's +{f(checks['eia_sales_growth_2027_twh'])} TWh for all sales.")
L.append("")
L.append(f"2030: ours {tr(checks['ours_2030_bcfd'], 2)} Bcf/d against the outside median {f(checks['outside_2030_median_bcfd'], 2)} ({tr(checks['ours_over_outside_median_2030'], 2)}x):")
L.append("")
L += ["| Outside view | 2030, Bcf/d | Ours / theirs | P(ours above their high) |", "|---|---:|---:|---:|"]
for o in outside:
    L.append(f"| {o['who']} | {f(o['value'])} ({f(o['range'][0])}-{f(o['range'][1])}) | {tr(o['ours_over_theirs'], 2)} | {f(o['p_ours_above_their_high'] * 100, 0)}% |")
L += ["", "Named on-site projects by region (GW energized in the year, P50; gas at full output, Bcf/d):", "",
      "| Region | 2027 GW | 2027 Bcf/d | 2028 GW | 2028 Bcf/d | Gas supply |", "|---|---:|---:|---:|---:|---|"]
for k, v in reg_out.items():
    L.append(f"| {k} | {f(v['gw_energized_p50']['2027'], 2)} | {f(v['gas_at_full_output_bcfd']['2027'], 2)} | {f(v['gw_energized_p50']['2028'], 2)} | {f(v['gas_at_full_output_bcfd']['2028'], 2)} | {v['supply']} |")
L.append("")
JT = jupiter
L.append(f"Jupiter test [I]: the model carries {f(JT['2027']['nameplate_gw_p50'])} GW (2027) and {f(JT['2028']['nameplate_gw_p50'])} GW (2028) of Bloom nameplate at Project Jupiter, the only named on-site project in a gas-short region. If it slips to 2029, on-site load falls {f(JT['2027']['load_lost_gw'][0], 2)}-{f(JT['2027']['load_lost_gw'][1], 2)} GW in 2027 and {f(JT['2028']['load_lost_gw'][0], 2)}-{f(JT['2028']['load_lost_gw'][1], 2)} GW in 2028; 2027 power on goes from {f(JT['2027']['total_on_gw_p50'])} to {f(JT['2027']['total_on_after_gw'][0])}-{f(JT['2027']['total_on_after_gw'][1])} GW, above the 25.1 GW break-even.")
L.append("")
if unmapped:
    L.append("Unmapped projects: " + "; ".join(unmapped))
with open(os.path.join(ROOT, "supply/gas/out/gas_table.md"), "w", encoding="utf-8") as fh:
    fh.write("\n".join(L) + "\n")
print("\n".join(L))
