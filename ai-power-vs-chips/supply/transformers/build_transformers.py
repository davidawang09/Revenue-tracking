"""WS8: transformers and switchgear for US data-center power, 2026-2028 (2026-12-11).

Question: do transformers and switchgear cap the US AI power path in gap model v4.3 (v4.2 until 2026-12-12; re-run on the WS11 grid path)
(grid-connected facility GW 17 / 25 / 27 and on-site nameplate 3.9 / 12.2 / 21.8 GW in 2026-2028)?

Method (per Monte Carlo draw):
  Drivers   grid GW (model base, 2026-2029, AR(1) 0.8 across years); on-site nameplate energized (WS7 blend),
            split into gas engines, aero/industrial turbines, fuel cells and heavy-duty frames; grid gas (EIA-860M).
  Need      HV class (large power transformers, LPT, ~100 MVA and up):
              campus main transformers  = MVA/MW x grid load served / unit MVA
              utility network units      = MVA/MW x grid load served / unit MVA
              grid-gas GSUs              = 1.15 MVA/MW x grid gas / unit MVA
              frame GSUs (on-site)       = 1.15 MVA/MW x frames / unit MVA
            "grid load served" by year-t deliveries = (1-h) x grid[t] + h x grid[t+1]  (h = HV lead share)
            Medium class: aero/industrial and engine GSUs (share that needs a step-up) / unit MVA.
            MV/LV class: unit substations = MVA/MW x facility load / unit MVA; fuel-cell pad-mounts.
            Switchgear: MV breakers (unit-sub feeds, generator breakers, mains), LV line-ups, HV breakers.
  Supply    US LPT supply (units): 2026 level, growth to 2027-2028, less China if EO 14421 blocks (p = 0.5).
            Non-data-center LPT demand: 2026 = supply / (1 - shortage) - data-center need; grows 0-10%/yr.
  Tests     data-center share of LPT supply; overall shortage; P(data-center need > max share x supply)
            and the GW of grid load left without HV units in that case.
  Also      order-by dates from lead times; Census pool growth (M3 35C, FT-900) vs need growth.

Usage: python3 -I supply/transformers/build_transformers.py supply/transformers/inputs/transformers_inputs.json \
           supply/transformers/out/transformers_balance.json
Reads: supply/turbines/out/turbines_balance.json (WS7) and supply/transformers/inputs/census_extract.json.
"""
import datetime as dt
import json
import math
import os
import sys

import numpy as np
import os as _os, sys as _sys  # noqa: E401  WP109: one rounding rule for every script
_sys.path.insert(0, _os.path.join(_os.path.dirname(_os.path.abspath(__file__)), "..", "..", "lib"))
from hround import hround  # noqa: E402  (lib/hround.py: round half-up on a tie, as the doc does)

inp_path, out_path = sys.argv[1:3]
HERE = os.path.dirname(os.path.abspath(__file__))
P = json.load(open(inp_path))
WS7 = json.load(open(os.path.join(HERE, "..", "turbines", "out", "turbines_balance.json")))
CEN = json.load(open(os.path.join(HERE, "inputs", "census_extract.json")))
N = int(P["draws"])
rng = np.random.default_rng(int(P["seed"]))
YEARS = ["2026", "2027", "2028"]
YALL = ["2026", "2027", "2028", "2029"]
Z90 = 1.2816


def two_piece(z, med, p10, p90):
    """Log-space two-piece draw (same form as model/gap_model_v4.py)."""
    sl = math.log(med / p10) / Z90
    sh = math.log(p90 / med) / Z90
    return med * np.exp(np.where(z < 0, z * sl, z * sh))


def two_piece_lin(z, med, p10, p90):
    return med + np.where(z < 0, z * (med - p10) / Z90, z * (p90 - med) / Z90)


def pct(x, nd=1):
    return [hround(float(v), nd) for v in np.percentile(x, [10, 50, 90])]


def ar_years(rho, k):
    z = np.empty((k, N))
    z[0] = rng.standard_normal(N)
    for t in range(1, k):
        z[t] = rho * z[t - 1] + math.sqrt(1 - rho ** 2) * rng.standard_normal(N)
    return z


def rv(rng3, lin=True, lo=None, hi=None):
    """One draw per Monte Carlo path from [p50, p10, p90]."""
    med, p10, p90 = rng3
    z = rng.standard_normal(N)
    x = two_piece_lin(z, med, p10, p90) if lin else two_piece(z, med, p10, p90)
    if lo is not None or hi is not None:
        x = np.clip(x, lo, hi)
    return x


D = P["drivers"]
R = P["ratios"]
rho = D["year_to_year_correlation"]

# ---------------- drivers ----------------
zg = ar_years(rho, 4)
grid = {y: two_piece(zg[i], *D["grid_gw"][y]) for i, y in enumerate(YALL)}

blend = WS7["comparison"]
hd = WS7["heavy_duty_btm"]["energized_gw_p10_p50_p90"]
grp = WS7["supply_lens"]["by_group"]
zb = ar_years(rho, 4)
btm_np, frames, eng, turb, fc = {}, {}, {}, {}, {}
for i, y in enumerate(YALL):
    if y == "2029":
        btm_np[y] = two_piece(zb[i], *D["btm_np_2029_gw"])
        fr = frames["2028"] * btm_np[y] / np.maximum(btm_np["2028"], 1e-6)
        shares_y = "2028"
    else:
        p10, p50, p90 = blend[y]["ws7_blend_p10_p50_p90"]
        btm_np[y] = two_piece(zb[i], p50, p10, p90)
        h10, h50, h90 = hd[y]
        zf = 0.6 * zb[i] + 0.8 * rng.standard_normal(N)
        fr = np.clip(two_piece_lin(zf, h50, max(h10, 1e-3), h90), 0.0, None)
        shares_y = y
    frames[y] = np.minimum(fr, 0.6 * btm_np[y])
    rest = btm_np[y] - frames[y]
    m = np.array([grp[g][shares_y][1] for g in ("gas_engines", "aero_and_industrial_turbines", "fuel_cells")])
    noise = np.exp(0.15 * rng.standard_normal((3, N)))
    w = (m[:, None] * noise)
    w = w / w.sum(axis=0)
    eng[y], turb[y], fc[y] = rest * w[0], rest * w[1], rest * w[2]

ob = np.clip(two_piece_lin(rng.standard_normal(N), *D["btm_overbuild"]), 1.25, 1.8)
zgas = ar_years(0.7, 4)
gas = {y: np.clip(two_piece_lin(zgas[i], *D["grid_gas_gw"][y]), 0.5, None) for i, y in enumerate(YALL)}

# ---------------- ratios (one draw per path) ----------------
r_mpt = rv(R["mpt_mva_per_mw_grid"], lo=1.0)
u_mpt = rv(R["mpt_unit_mva"], lin=False)
r_net = rv(R["network_mva_per_mw_grid"], lo=0.0)
u_net = rv(R["network_unit_mva"], lin=False)
r_gsu = rv(R["gsu_mva_per_mw"], lo=1.0)
u_gas = rv(R["grid_gas_gsu_unit_mva"], lin=False)
u_frame = rv(R["frame_gsu_unit_mva"], lin=False)
s_aero = rv(R["aero_share_needing_gsu"], lo=0.0, hi=1.0)
u_aero = rv(R["aero_gsu_unit_mva"], lin=False)
s_recip = rv(R["recip_share_needing_gsu"], lo=0.0, hi=1.0)
u_recip = rv(R["recip_gsu_unit_mva"], lin=False)
r_us = rv(R["unit_sub_mva_per_mw_facility"], lo=1.0)
u_us = rv(R["unit_sub_mva"], lin=False)
r_fc = rv(R["fuel_cell_padmount_mva_per_mw"], lo=0.9)
u_fc = rv(R["fuel_cell_padmount_unit_mva"], lin=False)
mvb_per_us = rv(R["mv_breakers_per_unit_sub"], lo=0.9)
recip_mw = rv(R["recip_unit_mw"], lin=False)
turb_mw = rv(R["turbine_unit_mw"], lin=False)
hvb_mpt = rv(R["hv_breakers_per_mpt"], lo=1.0)
hvb_other = rv(R["hv_breakers_per_network_or_gsu"], lo=1.0)
h_hv = np.clip(two_piece_lin(rng.standard_normal(N), R["timing"]["hv_next_year_share"], 0.3, 0.8), 0.0, 1.0)
h_gas = R["timing"]["grid_gas_next_year_share"]
h_mv = R["timing"]["mv_next_year_share"]

# ---------------- need by year ----------------
need = {}
for i, y in enumerate(YEARS):
    yn = YALL[i + 1]
    g_served = (1 - h_hv) * grid[y] + h_hv * grid[yn]
    gas_served = (1 - h_gas) * gas[y] + h_gas * gas[yn]
    fac_y = grid[y] + btm_np[y] / ob
    fac_n = grid[yn] + btm_np[yn] / ob
    fac_served = (1 - h_mv) * fac_y + h_mv * fac_n
    mva = dict(
        mpt=r_mpt * 1000 * g_served,
        network=r_net * 1000 * g_served,
        grid_gas_gsu=r_gsu * 1000 * gas_served,
        frame_gsu=r_gsu * 1000 * frames[y],
        aero_gsu=r_gsu * 1000 * turb[y] * s_aero,
        recip_gsu=r_gsu * 1000 * eng[y] * s_recip,
        unit_sub=r_us * 1000 * fac_served,
        fuel_cell_padmount=r_fc * 1000 * fc[y],
    )
    units = dict(
        mpt=mva["mpt"] / u_mpt,
        network=mva["network"] / u_net,
        grid_gas_gsu=mva["grid_gas_gsu"] / u_gas,
        frame_gsu=mva["frame_gsu"] / u_frame,
        aero_gsu=mva["aero_gsu"] / u_aero,
        recip_gsu=mva["recip_gsu"] / u_recip,
        unit_sub=mva["unit_sub"] / u_us,
        fuel_cell_padmount=mva["fuel_cell_padmount"] / u_fc,
    )
    lpt_dc_procured = units["mpt"] + units["frame_gsu"]
    lpt_utility_procured = units["network"] + units["grid_gas_gsu"]
    lpt_total = lpt_dc_procured + lpt_utility_procured
    mv_breakers = (units["unit_sub"] * mvb_per_us + units["mpt"]
                   + 1000 * eng[y] / recip_mw + 1000 * turb[y] / turb_mw)
    hv_breakers = units["mpt"] * hvb_mpt + (units["network"] + units["grid_gas_gsu"] + units["frame_gsu"]) * hvb_other
    need[y] = dict(mva=mva, units=units, lpt_dc_procured=lpt_dc_procured, lpt_utility_procured=lpt_utility_procured,
                   lpt_total=lpt_total, mv_breakers=mv_breakers, lv_lineups=units["unit_sub"] * R["lv_lineups_per_unit_sub"],
                   hv_breakers=hv_breakers, g_served=g_served, fac_served=fac_served,
                   lpt_per_grid_gw=(r_mpt * 1000 / u_mpt + r_net * 1000 / u_net))

# ---------------- LPT supply ----------------
L = P["lpt_supply"]
S = {}
S["2026"] = two_piece(rng.standard_normal(N), *L["supply_2026_units"])
g27 = two_piece_lin(rng.standard_normal(N), *L["supply_growth"]["2027"])
g28 = two_piece_lin(rng.standard_normal(N), *L["supply_growth"]["2028"])
S_pre = {"2026": S["2026"].copy()}
S_pre["2027"] = S["2026"] * (1 + g27)
S_pre["2028"] = S_pre["2027"] * (1 + g28)
E = L["eo14421"]
block = rng.random(N) < E["p_block"]
cs = np.clip(two_piece_lin(rng.standard_normal(N), *E["china_share_of_lpt_supply"]), 0.0, 0.3)
S["2027"] = S_pre["2027"] * (1 - block * cs * E["share_lost_if_blocked"]["2027"])
S["2028"] = S_pre["2028"] * (1 - block * cs * E["share_lost_if_blocked"]["2028"])
sh26 = np.clip(two_piece_lin(rng.standard_normal(N), *L["shortage_2026"]), 0.02, 0.4)
dem26 = S["2026"] / (1 - sh26)
non_dc = {"2026": np.maximum(dem26 - need["2026"]["lpt_total"], 0.3 * dem26)}
gnd = np.clip(two_piece_lin(rng.standard_normal(N), *L["non_dc_demand_growth"]), -0.05, None)
non_dc["2027"] = non_dc["2026"] * (1 + gnd)
non_dc["2028"] = non_dc["2027"] * (1 + gnd)
smax = np.clip(two_piece_lin(rng.standard_normal(N), *L["dc_max_share_of_lpt_supply"]), 0.1, 0.7)

# ---------------- results ----------------
out = dict(_about=__doc__.strip().splitlines()[0], draws=N, seed=int(P["seed"]),
           _units="units per year (delivered), MVA or GVA as named; GW of facility load; [p10, p50, p90]")
drv = {}
for y in YEARS:
    drv[y] = dict(grid_gw=pct(grid[y]), btm_np_gw=pct(btm_np[y]), frames_gw=pct(frames[y], 2),
                  engines_gw=pct(eng[y]), turbines_gw=pct(turb[y]), fuel_cells_gw=pct(fc[y], 2),
                  grid_gas_gw=pct(gas[y]), grid_load_served_by_hv_deliveries_gw=pct(need[y]["g_served"]),
                  facility_load_served_by_mv_deliveries_gw=pct(need[y]["fac_served"]))
out["drivers"] = drv

tab = {}
for y in YEARS:
    n = need[y]
    tab[y] = dict(
        gva={k: pct(v / 1000) for k, v in n["mva"].items()},
        units={k: pct(v, 0) for k, v in n["units"].items()},
        lpt_units_dc_procured=pct(n["lpt_dc_procured"], 0),
        lpt_units_utility_procured=pct(n["lpt_utility_procured"], 0),
        lpt_units_total=pct(n["lpt_total"], 0),
        lpt_units_per_grid_gw=pct(n["lpt_per_grid_gw"]),
        mv_breakers=pct(n["mv_breakers"], 0),
        lv_lineups=pct(n["lv_lineups"], 0),
        hv_breakers=pct(n["hv_breakers"], 0),
    )
out["need"] = tab

bal = {}
for y in YEARS:
    n = need[y]
    dc = n["lpt_total"]
    tot_dem = dc + non_dc[y]
    short = np.clip((tot_dem - S[y]) / tot_dem, -1, 1)
    dc_share = dc / S[y]
    cap_units = smax * S[y]
    gap_units = dc - cap_units
    binds = gap_units > 0
    gsu_units = n["units"]["grid_gas_gsu"] + n["units"]["frame_gsu"]
    grid_cap_gw = np.maximum(cap_units - gsu_units, 0) / n["lpt_per_grid_gw"]
    grid_short_gw = np.where(binds, np.minimum(gap_units / n["lpt_per_grid_gw"], n["g_served"]), 0.0)
    bal[y] = dict(
        lpt_supply_units=pct(S[y], 0),
        lpt_supply_units_without_eo14421=pct(S_pre[y], 0),
        non_dc_lpt_demand_units=pct(non_dc[y], 0),
        dc_driven_need_units=pct(dc, 0),
        dc_driven_share_of_supply=pct(dc_share, 3),
        overall_shortage_share=pct(short, 3),
        p_dc_need_above_max_share=hround(float(binds.mean()), 3),
        grid_load_lpt_can_serve_gw=pct(grid_cap_gw),
        grid_load_served_by_deliveries_gw=pct(n["g_served"]),
        grid_gw_without_hv_units_if_binding=pct(grid_short_gw[binds]) if binds.any() else None,
        grid_gw_without_hv_units_mean=hround(float(grid_short_gw.mean()), 2),
        p_eo14421_cuts_supply=hround(float(block.mean()), 3) if y != "2026" else 0.0,
    )
out["lpt_balance"] = bal

# Calibration on 2026: the model takes 2026 grid adds as observed, so 2026 deliveries were enough.
# Keep the draws where the 2026 data-center need fits under the max share, and read 2027-2028 on them.
short_deliv = {}
for y in YEARS:
    n = need[y]
    gap_units = n["lpt_total"] - smax * S[y]
    short_deliv[y] = np.where(gap_units > 0, np.minimum(gap_units / n["lpt_per_grid_gw"], n["g_served"]), 0.0)
ok26 = short_deliv["2026"] <= 0
cond = dict(_note="Draws where 2026 deliveries fit (2026 grid adds are taken as observed).",
            share_of_draws_kept=hround(float(ok26.mean()), 3))
# shortfall by power-on year: delivery-year shortfall splits (1-h) to the same year and h to the next
lost = {}
prev = np.zeros(N)
for y in YEARS:
    lost[y] = (1 - h_hv) * short_deliv[y] + prev
    prev = h_hv * short_deliv[y]
for y in ("2027", "2028"):
    n = need[y]
    b = (n["lpt_total"] > smax * S[y])
    frac = lost[y] / grid[y]
    cond[y] = dict(
        p_dc_need_above_max_share=hround(float(b[ok26].mean()), 3),
        dc_driven_share_of_supply=pct((n["lpt_total"] / S[y])[ok26], 3),
        grid_gw_lost_in_power_on_year_mean=hround(float(lost[y][ok26].mean()), 2),
        grid_gw_lost_in_power_on_year_p90=hround(float(np.percentile(lost[y][ok26], 90)), 2),
        grid_share_lost_mean=hround(float(frac[ok26].mean()), 3),
        grid_share_lost_p90=hround(float(np.percentile(frac[ok26], 90)), 3),
        grid_share_lost_p95=hround(float(np.percentile(frac[ok26], 95)), 3),
        p_bind_if_eo14421_blocks=hround(float(b[ok26 & block].mean()), 3),
        p_bind_if_not_blocked=hround(float(b[ok26 & ~block].mean()), 3),
        grid_share_lost_if_binding=pct(frac[ok26 & b], 3) if (ok26 & b).any() else None,
        grid_gw_lost_if_binding=pct(lost[y][ok26 & b], 2) if (ok26 & b).any() else None,
    )
out["lpt_balance_given_2026"] = cond
out["lpt_balance_unconditional_power_on_loss"] = {
    y: dict(mean_gw=hround(float(lost[y].mean()), 2), p90_gw=hround(float(np.percentile(lost[y], 90)), 2)) for y in YEARS}
bind_any = ok26 & ((need["2027"]["lpt_total"] > smax * S["2027"]) | (need["2028"]["lpt_total"] > smax * S["2028"]))
loss_if = {y: float(np.median((lost[y] / grid[y])[bind_any])) for y in ("2027", "2028")}
out["gap_model_cases"] = dict(
    _note="grid_mult for gap model v4.3 (2026-2030), draws calibrated on 2026. hv_gear_binds: the world where data-center "
          "need for large transformers passes the max share of US supply in 2027 or 2028 (probability below); grid adds "
          "cut by the median share of grid power-on lost in those draws. hv_gear_mean: mean loss over all draws.",
    p_binds_2027_or_2028=hround(float(bind_any[ok26].mean() / ok26.mean()), 3),
    hv_gear_binds=dict(grid_mult=[1.0, hround(1 - loss_if["2027"], 3), hround(1 - loss_if["2028"], 3), 1.0, 1.0]),
    hv_gear_mean=dict(grid_mult=[1.0, hround(1 - cond["2027"]["grid_share_lost_mean"], 3),
                                 hround(1 - cond["2028"]["grid_share_lost_mean"], 3), 1.0, 1.0]),
)
out["lpt_balance_sensitivity"] = {}
for s_fixed in (0.25, 0.30, 0.35, 0.45):
    row = {}
    for y in YEARS:
        n = need[y]
        row[y] = hround(float((n["lpt_total"] > s_fixed * S[y]).mean()), 3)
    out["lpt_balance_sensitivity"]["p_bind_at_max_share_%.2f" % s_fixed] = row
row = {}
for y in YEARS:
    n = need[y]
    row[y] = hround(float((n["lpt_total"] > smax * S_pre[y]).mean()), 3)
out["lpt_balance_sensitivity"]["p_bind_no_eo14421"] = row

# growth the suppliers must deliver to data centers (need growth year on year)
gr = {}
for a, b in (("2026", "2027"), ("2027", "2028")):
    gr[b] = dict(
        lpt_units=pct(need[b]["lpt_total"] / need[a]["lpt_total"] - 1, 3),
        unit_sub_gva=pct(need[b]["mva"]["unit_sub"] / need[a]["mva"]["unit_sub"] - 1, 3),
        mv_breakers=pct(need[b]["mv_breakers"] / need[a]["mv_breakers"] - 1, 3),
        medium_gsu_units=pct((need[b]["units"]["aero_gsu"] + need[b]["units"]["recip_gsu"]) /
                             (need[a]["units"]["aero_gsu"] + need[a]["units"]["recip_gsu"]) - 1, 3),
    )
out["need_growth"] = gr

m3 = CEN["m3_electrical_equipment"]
ft = CEN["ft900_imports_end_use"]
out["census_pool"] = dict(
    _note="US$ nominal, seasonally adjusted. M3 35C = domestic output of electrical equipment (NAICS 3353). FT-900 end-use imports.",
    m3_shipments_growth_jan_oct_2026=m3["shipments_growth_jan_oct_2026"],
    m3_new_orders_growth_jan_oct_2026=m3["new_orders_growth_jan_oct_2026"],
    m3_unfilled_orders_oct_2026_musd=m3["unfilled_oct_2026"],
    m3_unfilled_orders_growth_yoy=hround(m3["unfilled_oct_2026"] / m3["unfilled_oct_2025"] - 1, 4),
    m3_unfilled_orders_dec_2019_musd=m3["unfilled_dec_2019"],
    m3_backlog_months_2019=m3["annual"]["2019"]["backlog_months_last"],
    m3_backlog_months_oct_2026=m3["annual"]["2026"]["backlog_months_last"],
    m3_shipments_2019_musd=m3["annual"]["2019"]["shipments_sum"],
    m3_shipments_2025_musd=m3["annual"]["2025"]["shipments_sum"],
    imports_generators_transformers_annual_musd=ft["annual"]["Generators, accessories"],
    imports_electric_apparatus_annual_musd=ft["annual"]["Electric apparatus"],
    imports_ytd_growth_oct_2026=ft["ytd_growth"],
)

# order-by dates (latest order date for power-on at the date given)
def qtr(d):
    return "%d-Q%d" % (d.year, (d.month - 1) // 3 + 1)


ob_rows = []
for c in P["lead_times_weeks"]["classes"]:
    row = dict(cls=c["class"], lead_weeks_p50_p10_p90=c["lead"], install_weeks=c["install"])
    for label, d in (("power_on_2027_12", dt.date(2027, 12, 31)), ("power_on_2028_06", dt.date(2028, 6, 30)),
                     ("power_on_2028_12", dt.date(2028, 12, 31))):
        med, lo, hi = c["lead"]
        row[label] = dict(order_by_short_lead=qtr(d - dt.timedelta(weeks=lo + c["install"])),
                          order_by_median_lead=qtr(d - dt.timedelta(weeks=med + c["install"])),
                          order_by_long_lead=qtr(d - dt.timedelta(weeks=hi + c["install"])))
    ob_rows.append(row)
out["order_by"] = ob_rows

# headline check numbers
out["headline"] = dict(
    lpt_need_2026_vs_all_us_lpt_demand_2019=pct(need["2026"]["lpt_total"] / L["units_2019_consumption"], 2),
    lpt_need_2027_vs_us_domestic_capacity_2019=pct(need["2027"]["lpt_total"] / L["domestic_capacity_2019"], 2),
)

json.dump(out, open(out_path, "w"), indent=1)
print(json.dumps(dict(drivers=out["drivers"], need={y: dict(lpt=tab[y]["lpt_units_total"], dc=tab[y]["lpt_units_dc_procured"],
                                                             util=tab[y]["lpt_units_utility_procured"],
                                                             unit_sub=tab[y]["units"]["unit_sub"], mvb=tab[y]["mv_breakers"],
                                                             hvb=tab[y]["hv_breakers"], gva=tab[y]["gva"],
                                                             med_gsu=(tab[y]["units"]["aero_gsu"], tab[y]["units"]["recip_gsu"]))
                                                      for y in YEARS},
                      balance=bal, sens=out["lpt_balance_sensitivity"], growth=gr, headline=out["headline"]), indent=1))
