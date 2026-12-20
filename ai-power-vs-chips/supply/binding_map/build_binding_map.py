"""WS0: the binding map (2026-12-11). Reads the outputs of the chip model, the gap model and workstreams 1-9 and lines
up every link of the chain from wafers to energized US AI sites, 2026-2028, on one scale: the link's ceiling divided
by the flow it must carry (1.0 = the link binds). Adds, per year, the share of model draws where each link sets the US
AI additions (gap model who_binds; v4.3 from 2026-12-12) and what waits at year end (idle chips or idle power, with carry-over).

No new random draws. Ratios use medians (ceiling p10/p50/p90 over the flow p50), so they show headroom at the middle;
the binding shares and P(binds) come from the per-draw models and carry the joint uncertainty.

Usage: python3 -I supply/binding_map/build_binding_map.py <repo dir ai-power-vs-chips> supply/binding_map/out
"""
import json, os, sys
from decimal import Decimal, ROUND_HALF_UP
import os as _os, sys as _sys  # noqa: E401  WP109: one rounding rule for every script
_sys.path.insert(0, _os.path.join(_os.path.dirname(_os.path.abspath(__file__)), "..", "..", "lib"))
from hround import hround, hq  # noqa: E402  (lib/hround.py: round half-up on a tie, as the doc does)

root, out_dir = sys.argv[1], sys.argv[2]


def load(rel):
    with open(os.path.join(root, rel)) as f:
        return json.load(f)


CI = load("model/results/chip_inputs_v4.json")
GR = load("model/results/gap_results_v4.json")
OP = load("supply/optics/out/optics_balance.json")
RK = load("supply/racks/out/racks_balance.json")
HB = load("supply/hbm/out/hbm_balance.json")
PL = load("supply/accelerators/out/plan_2027.json")
TX = load("supply/transformers/out/transformers_balance.json")
LB = load("supply/labor/out/labor_balance.json")
TB = load("supply/turbines/out/turbines_balance.json")
MO = load("supply/money/out/money_balance.json")
SB = load("supply/standby/out/standby_balance.json")
GS = load("supply/gas/out/gas_balance.json")

YRS = ("2026", "2027", "2028")
base = {str(r["year"]): r for r in GR["base"]}
gov = {str(r["year"]): r for r in GR["scenarios"]["power_at_gov_pace"]}


# realized global chips on the count basis (chip TDP x 1.9), the basis of every chip ceiling here; gap model v4.6+ also
# reports chip_global on the WS15 facility basis (x f_global, ~1.00), used only in the results block
chips_global = {y: base[y].get("chip_global_count", base[y]["chip_global"]) for y in YRS}
chips_global_fac = {y: base[y]["chip_global"] for y in YRS}
p27 = CI["chip27_parts"]


def ratio(ceiling, flow_p50):
    return [hround(c / flow_p50, 2) for c in ceiling]


def link(lid, side, name, owner, unit, by_year, note, label="E"):
    return {"id": lid, "side": side, "name": name, "who": owner, "unit": unit, "label": label, "note": note,
            "by_year": by_year}


def chip_cell(ceiling, y, p_binds=None, p_below=None, extra=None):
    flow = chips_global[y][1]
    # WP109: these ceilings are 2-decimal stores read from model/results/chip_inputs_v4.json. Rounding them again
    # at a tie would follow the store, not the raw value, so this line keeps Python's round() until the raw-store
    # check (WP110) gives it raw values.
    d = {"ceiling_p10_p50_p90": [round(c, 1) for c in ceiling], "flow_p50": flow, "ratio_p10_p50_p90": ratio(ceiling, flow)}
    if p_binds is not None:
        d["p_sets_us_additions"] = p_binds
    if p_below is not None:
        d["p_below_flow"] = p_below
    if extra:
        d.update(extra)
    return d


wb = GR["who_binds"]
wbb = {str(r["year"]): r for r in wb["base"]}
wbw = {str(r["year"]): r for r in wb["weighted"]}


def binds(key, y):
    return {"base": wbb[y].get(key), "weighted_70_30": wbw[y].get(key)}


chain = []
# ---------------- chip chain (global facility GW of new accelerators) ----------------
chain.append(link("logic", "chips", "N3/N2 logic wafers", "TSMC", "global facility GW",
                  {"2027": chip_cell(p27["logic_ceiling_gw_p10_p50_p90"], "2027", binds("logic", "2027"), p27["p_logic_below_purchases"]),
                   "2028": chip_cell(CI["logic_2028"]["ceiling_gw_p10_p50_p90"], "2028", binds("logic", "2028"))},
                  "WS4b: AI N3/N2 wafer starts x facility kW per wafer; 2026 chips are a count, so no 2026 ceiling"))
chain.append(link("cowos", "chips", "CoWoS packaging", "TSMC, OSATs", "global facility GW",
                  {"2027": chip_cell(p27["cowos_ceiling_gw_p10_p50_p90"], "2027", binds("cowos", "2027")),
                   "2028": chip_cell(HB["check_2028"]["packaging_capacity_gw_p10_p50_p90"], "2028")},
                  "WS2: CoWoS + EMIB wafers for accelerators x GW per wafer"))
chain.append(link("hbm", "chips", "HBM memory", "SK hynix, Samsung, Micron", "global facility GW",
                  {"2027": chip_cell(p27["hbm_ceiling_with_part_of_8hi_lever_gw_p10_p50_p90"], "2027", binds("hbm", "2027")),
                   "2028": chip_cell(HB["check_2028"]["gw_cap_if_12hi_kept_p10_p50_p90"], "2028")},
                  "WS3: bits by maker / content per GW; 2027 with part of the 8-high lever, 2028 with 12-high kept"))
chain.append(link("substrates", "chips", "ABF substrates, T-glass", "Ibiden, Unimicron, Nittobo", "global facility GW",
                  {"2027": chip_cell(p27["substrate_ceiling_gw_p10_p50_p90"], "2027", binds("substrates", "2027"), p27["p_substrate_below_purchases"]),
                   "2028": chip_cell(CI["substrate_2028"]["ceiling_gw_p10_p50_p90"], "2028", binds("substrates", "2028"))},
                  "WS4: 2026 output x growth of AI-grade substrate and T-glass supply / change in substrate load per GW"))
chain.append(link("optics", "chips", "Optics (800G-equivalent)", "Innolight, Eoptolink, Coherent, Lumentum", "global facility GW",
                  {y: chip_cell(OP["by_year"][y]["optics_ceiling_gw_p10_p50_p90"], y, None, OP["by_year"][y]["p_optics_below_chips"]) for y in YRS},
                  "WS5: module forecasts x AI share / ports per GW; side check, not in the min()"))
chain.append(link("racks", "chips", "Rack assembly (ODM slots)", "Foxconn, Quanta, Wistron", "global facility GW",
                  {y: chip_cell(RK["by_year"][y]["odm"]["odm_ceiling_gw_p10_p50_p90"], y, None, RK["by_year"][y]["odm"]["p_odm_short"]) for y in ("2027", "2028")},
                  "WS6: ODM rack slots vs racks needed; side check, not in the min()"))
lc = RK["liquid_cooling"]
need27 = RK["by_year"]["2027"]["liquid_gw_p10_p50_p90"]
chain.append(link("cooling", "chips", "Liquid cooling (CDUs, cold plates)", "Vertiv, Schneider, CoolIT", "global liquid-cooled GW",
                  {"2027": {"ceiling_p10_p50_p90": lc["cooling_supply_2027_gw_p10_p50_p90"], "flow_p50": need27[1],
                            "ratio_p10_p50_p90": ratio(lc["cooling_supply_2027_gw_p10_p50_p90"], need27[1]),
                            "p_below_flow": lc["p_cooling_short_2027"],
                            "short_gw_p50_p90_if_short": lc["short_2027_gw_p50_p90_if_short"],
                            "us_power_headroom_gw_p50": lc["us_power_headroom_2027_gw_p50"]},
                   **({"2028": {"ceiling_p10_p50_p90": lc["cooling_supply_2028_gw_p10_p50_p90"],
                                "flow_p50": lc["liquid_gw_needed_2028_p10_p50_p90"][1],
                                "ratio_p10_p50_p90": ratio(lc["cooling_supply_2028_gw_p10_p50_p90"], lc["liquid_gw_needed_2028_p10_p50_p90"][1]),
                                "p_below_flow": lc["p_cooling_short_2028"],
                                "short_gw_p50_p90_if_short": lc["short_2028_gw_p50_p90_if_short"]}}
                      if "cooling_supply_2028_gw_p10_p50_p90" in lc else {})},
                  "WS6: a cooling squeeze delays halls (power side), not chip output; flow = liquid-cooled GW needed"))
chain.append(link("plans", "chips", "Vendor build plans", "Nvidia, Google, Amazon, AMD", "global facility GW",
                  {"2027": chip_cell(p27["vendor_plan_gw_p10_p50_p90"], "2027", binds("purchases", "2027"), None,
                                     {"after_execution_p10_p50_p90": p27["after_execution_gw_p10_p50_p90"]}),
                   "2028": {"range_low_high": HB["check_2028"]["vendor_plans_gw_low_high"], "flow_p50": chips_global["2028"][1],
                            "ratio_low_high": ratio(HB["check_2028"]["vendor_plans_gw_low_high"], chips_global["2028"][1])}},
                  "WS2: plans by vendor; 2027 'binds' share = purchases (plan x execution x demand shock) set the level"))
chain.append(link("money", "chips", "Money (what buyers can pay for)", "Hyperscalers, Oracle, neoclouds, labs; their lenders",
                  "global facility GW",
                  {"2026": chip_cell(MO["money_gw"]["2026"], "2026", None, None, {"calibrated_to_2026_shipments": True}),
                   "2027": chip_cell(MO["money_gw"]["2027"], "2027", binds("money", "2027"), p27["p_money_below_purchases"]),
                   "2028": chip_cell(MO["money_gw"]["2028"], "2028", binds("money", "2028"), MO["y2028"]["p_money_below_capacity"])},
                  "WS4c: buyer capex x AI IT share x platform mix / IT price per facility GW, calibrated on 2026"))

# ---------------- power chain (US facility GW) ----------------
grid = {y: base[y]["grid"] for y in YRS}
total_on = {y: base[y]["total_on"] for y in YRS}
chain.append(link("grid", "power", "Grid connections (utility adds)", "Utilities, ISOs (PJM, ERCOT, MISO, SERC, SPP, WECC)", "US facility GW",
                  {y: {"supply_p10_p50_p90": grid[y]} for y in YRS},
                  "Gap model grid adds = WS11, since v4.3 (supply/grid: PJM peaks, ERCOT, MISO, SERC, SPP, WECC, NY/NE; meters cross-check)"))
chain.append(link("onsite", "power", "On-site plants (load served)", "GE Vernova, Caterpillar, Bloom, Wartsila", "US facility GW",
                  {y: {"supply_p10_p50_p90": base[y]["btm_load"],
                       "ws7_check_load_p10_p50_p90": TB["comparison"][y]["ws7_blend_facility_load_gw_p10_p50_p90"]} for y in YRS},
                  "Gap model on-site load, as since v4.7 (nameplate / WS16 overbuild by year, 1.39-1.44 in 2026-2028; the bridge double count, 0.07-0.26 GW, comes off total power); WS7 maker-output and project check"))
lpt = TX["lpt_balance"]
g26 = TX["lpt_balance_given_2026"]
chain.append(link("transformers", "power", "HV transformers and switchgear", "Hitachi Energy, Siemens Energy, GE Vernova, HD Hyundai",
                  "US facility GW of grid load",
                  {y: {"ceiling_p10_p50_p90": lpt[y]["grid_load_lpt_can_serve_gw"], "flow_p50": grid[y][1],
                       "ratio_p10_p50_p90": ratio(lpt[y]["grid_load_lpt_can_serve_gw"], grid[y][1]),
                       "p_binds": (lpt[y]["p_dc_need_above_max_share"] if y != "2026" else None),
                       "p_binds_given_2026": (g26[y]["p_dc_need_above_max_share"] if y in g26 else None)} for y in YRS},
                  "WS8: grid load the data-center share of large-transformer supply can serve; side check (hv_gear_binds case); 2026 taken as observed, P(binds) for 2027-2028 given 2026"))
dfte = LB["demand_fte"]
lab = {}
for y in YRS:
    need, cap = dfte[y]["total"], dfte[y]["cap_thousand"][1]
    rr = [cap / need[2], cap / need[1], cap / need[0]]          # WP109: the raw ratios; the pool below rounds once from rr
    r = [hround(x, 2) for x in rr]
    lab[y] = {"cap_thousand_fte_p50": cap, "need_thousand_fte_p10_p50_p90": need, "ratio_p10_p50_p90": r,
              "power_on_gw_pool_can_carry_p50": hround(total_on[y][1] * rr[1], 1), "flow_p50": total_on[y][1],
              "p_binds": LB["balance"]["p_bind"].get(y)}
chain.append(link("labor", "power", "Electricians", "Contractors (Quanta, MYR, EMCOR, Rosendin)", "US facility GW of power-on",
                  lab, "WS9: max share of construction electricians / data-center need; side check (labor_binds case)"))
# WP32 (2026-12-18): two side checks, not in the gap model
sby = SB["by_year"]
chain.append(link("standby", "power", "Standby generators (US)", "Cummins, Caterpillar, Rolls-Royce mtu, Generac, Rehlko", "US GW of standby sets",
                  {y: {"ceiling_p10_p50_p90": sby[y]["supply_us_gw"], "flow_p50": sby[y]["need_us_gw"]["base"][1],
                       "ratio_p10_p50_p90": sby[y]["ratio_us"]["base"], "p_below_flow": sby[y]["p_short_us"]["base"],
                       "grid_rules": {"ratio_p10_p50_p90": sby[y]["ratio_us"]["grid_rules"], "p_short": sby[y]["p_short_us"]["grid_rules"]},
                       "one_to_one": {"ratio_p10_p50_p90": sby[y]["ratio_us"]["full_backup"], "p_short": sby[y]["p_short_us"]["full_backup"]}} for y in YRS},
                  "WP32: US output of standby sets / sets needed at today's cover (about 0.35 MW of sets per MW of AI grid load; traditional halls 1.15); side check, not in the gap model; grid-rule and one-to-one cover held as cases"))
gh = GS["checks"]["eia_dry_growth_over_ai_gas_growth"]
chain.append(link("gas", "power", "Gas for AI power (US)", "Producers and pipelines (EQT, Expand, Energy Transfer, Kinder Morgan, Williams)", "Bcf/d of growth",
                  {y: {"ceiling_p10_p50_p90": [GS["steo_2026_12"]["dry_production_growth_bcfd"][y]] * 3,
                       "flow_p50": (GS["by_year"][y]["gas_total_bcfd"] if y == "2026" else GS["checks"]["ai_gas_growth_2027_bcfd"])[1],
                       "flow_p10_p50_p90": (GS["by_year"][y]["gas_total_bcfd"] if y == "2026" else GS["checks"]["ai_gas_growth_2027_bcfd"]),
                       "ratio_p10_p50_p90": gh[y]} for y in YRS if y in gh},
                  "WP32: EIA's growth in US dry gas output (December 2026 outlook; none for 2028) / growth in gas burned for AI halls; side check; national supply is ample, the risk is regional (Southwest short until Q4 2029)"))

# ---------------- results ----------------
us_chips = {y: base[y]["chip_us"] for y in YRS}
power_ai = {y: base[y]["power_ai"] for y in YRS}
result = {y: {"chips_global_p10_p50_p90": chips_global_fac[y], "chips_global_count_basis_p10_p50_p90": chips_global[y], "us_chips_p10_p50_p90": us_chips[y],
              "usable_power_for_ai_p10_p50_p90": power_ai[y],
              "power_over_us_chips_p50": hround(power_ai[y][1] / us_chips[y][1], 2),
              "p_chips_bind": base[y]["p_chips_bind"], "p_chips_bind_weighted": GR["weighted"][y],
              "energized_p10_p50_p90": base[y]["energized"], "cum_energized_p10_p50_p90": base[y]["cum_energized"],
              "idle_chips_end_p10_p50_p90": base[y]["idle_chips_end"], "idle_power_end_p10_p50_p90": base[y]["idle_power_end"],
              "p_idle_power_end": base[y]["p_idle_power_end"], "p_idle_power_end_weighted": GR["idle_power_end_weighted"][y],
              "gov_pace": {"energized_p10_p50_p90": gov[y]["energized"], "cum_gap_p10_p50_p90": gov[y]["cum_gap"],
                           "p_idle_power_end": gov[y]["p_idle_power_end"]}} for y in YRS}

# ---------------- who binds (share of draws that set the year's US AI additions) ----------------
groups = {"power": ("power",), "money": ("money",), "substrates": ("substrates",), "logic": ("logic",),
          "chip supply 2026 (count)": ("chips_2026_supply",), "purchases, HBM, CoWoS": ("purchases", "hbm", "cowos")}


def grouped(row):
    return {g: hround(sum(row.get(k, 0) or 0 for k in ks), 3) for g, ks in groups.items()}


who = {"base": {y: grouped(wbb[y]) for y in YRS}, "weighted_70_30": {y: grouped(wbw[y]) for y in YRS},
       "power_at_gov_pace": {str(r["year"]): grouped(r) for r in wb["power_at_gov_pace"]}}
top = {k: {y: max(v[y].items(), key=lambda kv: kv[1])[0] for y in YRS} for k, v in who.items()}

out = {
    "_about": "WS0 binding map (2026-12-11; reads the current gap model results: v4.11 since 2026-12-13, whose 2026-2028 rows last moved in v4.9): each link's ceiling over the flow it must carry, 2026-2028, and which link "
              "sets US AI additions. Chip links in global facility GW of new accelerators on the count basis (chip TDP x 1.9; WS15 puts "
              "the facility basis within ~1% of it); power links in US facility GW.",
    "label_note": "Ceilings and ratios are estimates [E] built from the workstream outputs named in each note; binding "
                  "shares are model results [E]; the 70/30 weights are ours.",
    "sources": ["model/results/chip_inputs_v4.json", "model/results/gap_results_v4.json",
                "supply/optics/out/optics_balance.json", "supply/racks/out/racks_balance.json",
                "supply/hbm/out/hbm_balance.json", "supply/accelerators/out/plan_2027.json",
                "supply/transformers/out/transformers_balance.json", "supply/labor/out/labor_balance.json",
                "supply/turbines/out/turbines_balance.json", "supply/money/out/money_balance.json",
                "supply/standby/out/standby_balance.json", "supply/gas/out/gas_balance.json"],
    "chain": chain, "result": result, "who_binds": who, "top_binding_link": top,
}
os.makedirs(out_dir, exist_ok=True)
with open(os.path.join(out_dir, "binding_map.json"), "w") as f:
    json.dump(out, f, indent=1)

# ---------------- markdown table ----------------


def pct(x):
    """Percent, half-up from the stored share; a share exactly on a rounding edge (0.325) shows one more decimal (32.5)."""
    v = Decimal(repr(float(x))) * 100
    nd = 1 if v % 1 == Decimal("0.5") else 0
    return str(hq(v, Decimal(1).scaleb(-nd)))


def fmt_cell(c):
    if not c:
        return "-"
    if "ratio_p10_p50_p90" in c:
        r = c["ratio_p10_p50_p90"]
        s = f"{r[1]:.2f}x ({r[0]:.2f}-{r[2]:.2f})"
    elif "ratio_low_high" in c:
        r = c["ratio_low_high"]
        s = f"{r[0]:.2f}-{r[1]:.2f}x (plans)"
    elif "supply_p10_p50_p90" in c:
        v = c["supply_p10_p50_p90"]
        return f"{v[1]} GW ({v[0]}-{v[2]})"
    else:
        return "-"
    p = c.get("p_sets_us_additions")
    if p and p.get("weighted_70_30") is not None:
        s += f"; sets level {pct(p['weighted_70_30'])}%"
    elif c.get("p_binds") is not None:
        s += f"; P(binds) {pct(c.get('p_binds_given_2026') or c['p_binds'])}%"
    elif c.get("p_below_flow") is not None:
        s += f"; P(short) {pct(c['p_below_flow'])}%"
    return s


lines = ["| Link | Who | 2026 | 2027 | 2028 |", "|---|---|---|---|---|"]
for l in chain:
    lines.append(f"| {l['name']} | {l['who']} | " + " | ".join(fmt_cell(l["by_year"].get(y)) for y in YRS) + " |")
for k, lab_ in (("energized_p10_p50_p90", "Energized US AI GW (carry-over)"), ("idle_power_end_p10_p50_p90", "Idle power at year end, GW"),
                ("idle_chips_end_p10_p50_p90", "Idle chips at year end, GW")):
    lines.append(f"| {lab_} | | " + " | ".join(f"{result[y][k][1]} ({result[y][k][0]}-{result[y][k][2]})" for y in YRS) + " |")
lines.append("| Link that most often sets additions (70/30) | | " + " | ".join(top["weighted_70_30"][y] for y in YRS) + " |")
with open(os.path.join(out_dir, "binding_map_table.md"), "w") as f:
    f.write("\n".join(lines) + "\n")
print("\n".join(lines))
print("who binds (70/30):", json.dumps(who["weighted_70_30"]))
print("who binds (base):", json.dumps(who["base"]))
