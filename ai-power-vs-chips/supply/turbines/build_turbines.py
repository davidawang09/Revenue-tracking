"""WS7: gas turbines, engines and fuel cells by maker, 2026-2028 (2026-12-11); WS20 extends it to 2029-2030 (2026-12-13).

Question: can the makers of on-site power equipment deliver the on-site (behind-the-meter, BTM) nameplate
that gap model v4.2 assumes for US AI data centers (new nameplate 3.75 / 12 / 21 GW at p50 in 2026-2028)?
And how much grid-side gas can the EIA-860M pipeline bring on line in 2027-2028?

Method (per Monte Carlo draw):
  Supply lens
    D[m, y]  = output[m, y] x US data-center share[m, y]      (GW of nameplate delivered to US DC sites)
    D[y]     = sum over makers; D[2025] = sum of the class estimates
    lag      : deliveries spread evenly in a year energize lambda years later (0-2 years):
               lambda <= 1: energized[y] = (1 - lambda) x D[y] + lambda x D[y-1]
               lambda 1-2 : energized[y] = (2 - lambda) x D[y-1] + (lambda - 1) x D[y-2]
               plus heavy-duty frames energized[y]; lambda is solved in each draw so that 2026 = actual 2026 adds
  Project lens
    P[y]     = sum over named projects (heavy-duty frames included) and a long tail, nameplate energized in y;
               each drawn on z = 0.6 x common execution factor + 0.8 x own factor
  Blend      = 0.5 x supply lens + 0.5 x project lens (same draw)
  Compare with the model's btm_np[y]; facility load = nameplate / overbuild (1.5, 1.35-1.65).
  Grid gas   = EIA-860M under construction x completion + not started x share that can still make the year.
  WS20 (2029-2030; its draws come after every WS7 draw): supply lens at about the 2028 US shares (ceiling); orders lens =
               supply lens x (booked share + fill x open share); project lens = frames + named campuses + long tail;
               base = 0.5 x orders lens + 0.5 x project lens. Checks: cumulative nameplate and gas burn vs outside views.

Usage: python3 -I supply/turbines/build_turbines.py supply/turbines/inputs/turbines_inputs.json \
           supply/turbines/out/turbines_balance.json
"""
import json, math, sys
import numpy as np
import os as _os, sys as _sys  # noqa: E401  WP109: one rounding rule for every script
_sys.path.insert(0, _os.path.join(_os.path.dirname(_os.path.abspath(__file__)), "..", "..", "lib"))
from hround import hround  # noqa: E402  (lib/hround.py: round half-up on a tie, as the doc does)

inp_path, out_path = sys.argv[1:3]
P = json.load(open(inp_path))
N = int(P["draws"])
rng = np.random.default_rng(int(P["seed"]))
YEARS = ["2026", "2027", "2028"]
Z90 = 1.2816


def two_piece(z, med, p10, p90):
    """Log-space two-piece draw (same form as model/gap_model_v4.py)."""
    sl = math.log(med / p10) / Z90
    sh = math.log(p90 / med) / Z90
    return med * np.exp(np.where(z < 0, z * sl, z * sh))


def two_piece_lin(z, med, p10, p90):
    return med + np.where(z < 0, z * (med - p10) / Z90, z * (p90 - med) / Z90)


def draw_pos(z, rng3):
    med, p10, p90 = rng3
    return np.clip(two_piece_lin(z, med, p10, p90), 0.0, None)


def pct(x, nd=2):
    """[p10, p50, p90]"""
    return [hround(float(v), nd) for v in np.percentile(x, [10, 50, 90])]


def corr_z(common, loading):
    return loading * common + math.sqrt(1 - loading**2) * rng.standard_normal(N)


def ar_years(rho, k=3):
    z = np.empty((k, N))
    z[0] = rng.standard_normal(N)
    for t in range(1, k):
        z[t] = rho * z[t - 1] + math.sqrt(1 - rho**2) * rng.standard_normal(N)
    return z


# ---------------- common factors ----------------
zc_out = ar_years(0.8)            # industry-wide output factor (castings, labor, test stands)
zc_exec = ar_years(0.7)           # execution factor for US sites (permits, gas pipes, electrical gear, labor)
zc_share = np.empty((3, N))       # US data-center demand pull, linked to execution at 0.5
for t in range(3):
    zc_share[t] = corr_z(zc_exec[t], 0.5)

# ---------------- supply lens ----------------
C = P["classes"]
D = {y: np.zeros(N) for y in YEARS}
D_class = {c: {y: np.zeros(N) for y in YEARS} for c in C}
maker_rows = []
zlast = {}                        # each maker's 2028 output and share factors, carried into WS20 (no extra draws)
for c, cv in C.items():
    for m, mv in cv["makers"].items():
        zo = ar_years(0.8)
        zs = ar_years(0.8)
        row = {"maker": m, "class": c}
        for i, y in enumerate(YEARS):
            out = draw_pos(0.3 * zc_out[i] + math.sqrt(1 - 0.09) * zo[i], mv["output_gw"][y])
            sh = np.clip(two_piece_lin(0.6 * zc_share[i] + 0.8 * zs[i], *mv["us_dc_share"][y]), 0.0, 1.0)
            d = out * sh
            D[y] += d
            D_class[c][y] += d
            row[y] = {"output_gw_p10_p50_p90": pct(out), "us_dc_share_p50": hround(float(np.median(sh)), 2),
                      "us_dc_deliveries_gw_p10_p50_p90": pct(d)}
        maker_rows.append(row)
        zlast[m] = (zo[2], zs[2])

D25 = np.zeros(N)
for c, cv in C.items():
    D25 += draw_pos(corr_z(zc_share[0], 0.5), cv["deliveries_2025_us_dc"])

HDP = {k: v for k, v in P["heavy_duty_btm_energized_gw"]["projects"].items()}
HD = {y: np.zeros(N) for y in YEARS}
hd_rows = []
for k, v in HDP.items():
    zo = rng.standard_normal((3, N))
    row = {"project": k}
    for i, y in enumerate(YEARS):
        x = draw_pos(0.6 * zc_exec[i] + 0.8 * zo[i], v[y])
        HD[y] += x
        row[y] = pct(x)
    hd_rows.append(row)

A26 = np.clip(two_piece_lin(rng.standard_normal(N), *P["actual_2026_adds_gw"]["value"]), 0.5, None)
D24 = draw_pos(corr_z(zc_share[0], 0.5), P["deliveries_2024_us_dc_total"]["value"])
lo, hi = P["lag"]["clip_years"]
target = A26 - HD["2026"]
d26, eps = D["2026"], 1e-6
lam_a = np.where(d26 - D25 > eps, (d26 - target) / np.maximum(d26 - D25, eps), 0.0)        # lag <= 1 year
lam_b = 1.0 + np.where(D25 - D24 > eps, (D25 - target) / np.maximum(D25 - D24, eps), 1.0)  # lag 1-2 years
lam_raw = np.where(target >= D25, lam_a, lam_b)
lam = np.clip(lam_raw, lo, hi)
clipped_share = float(np.mean((lam_raw < lo) | (lam_raw > hi)))


def energized(lm, d0, dm1, dm2):
    return np.where(lm <= 1, (1 - lm) * d0 + lm * dm1, (2 - lm) * dm1 + (lm - 1) * dm2)


E = {}
E["2026"] = energized(lam, D["2026"], D25, D24) + HD["2026"]
E["2027"] = energized(lam, D["2027"], D["2026"], D25) + HD["2027"]
E["2028"] = energized(lam, D["2028"], D["2027"], D["2026"]) + HD["2028"]
over_2026 = D["2026"] / np.maximum(target, 0.2)
waiting_end26 = np.where(lam <= 1, lam * D["2026"], D["2026"] + (lam - 1) * D25)   # delivered, not yet energized

# ---------------- project lens ----------------
R = {k: v for k, v in P["projects_2027_2028"]["rows"].items()}
L = float(P["execution_shock"]["loading"])
PL = {"2027": HD["2027"].copy(), "2028": HD["2028"].copy()}
proj_rows = []
for k, v in R.items():
    row = {"project": k}
    for y, i in (("2027", 1), ("2028", 2)):
        x = draw_pos(L * zc_exec[i] + math.sqrt(1 - L**2) * rng.standard_normal(N), v[y])
        PL[y] += x
        row[y] = pct(x)
    proj_rows.append(row)

# ---------------- blend and model ----------------
B = {"2026": A26.copy(), "2027": 0.5 * E["2027"] + 0.5 * PL["2027"], "2028": 0.5 * E["2028"] + 0.5 * PL["2028"]}
MB = P["model_btm_np"]
Mz = rng.standard_normal(N)
M = {y: two_piece(Mz, *MB[y]) for y in YEARS}
ob = np.clip(two_piece_lin(rng.standard_normal(N), *P["overbuild"]["value"]), 1.25, 1.8)

comp = {}
for y in YEARS:
    m50 = MB[y][0]
    comp[y] = {
        "model_btm_np_p10_p50_p90": [MB[y][1], MB[y][0], MB[y][2]],
        "supply_lens_p10_p50_p90": pct(E[y]),
        "project_lens_p10_p50_p90": pct(PL[y]) if y in PL else None,
        "ws7_blend_p10_p50_p90": pct(B[y]),
        "p_blend_below_model_p50": hround(float(np.mean(B[y] < m50)), 3),
        "blend_minus_model_p50_nameplate_gw_p50": hround(float(np.median(B[y]) - m50), 2),
        "blend_minus_model_p50_facility_gw_p50": hround(float(np.median((B[y] - m50) / ob)), 2),
        "ws7_blend_facility_load_gw_p10_p50_p90": pct(B[y] / ob),
    }

# ---------------- grid side: EIA-860M gas ----------------
U = P["us_grid_gas_eia860m"]
zu = corr_z(zc_exec[1], 0.5)
comp_uc = np.clip(two_piece_lin(zu, 0.9, 0.8, 0.97), 0.6, 1.0)
grid = {}
for y in ("2027", "2028"):
    pl, uc, sh = U["planned_all"][y], U["planned_under_construction"][y], U["share_not_yet_started_that_can_still_make_the_year"][y]
    zs = corr_z(zu, 0.7)
    s_cc = np.clip(two_piece_lin(zs, *sh["cc"]), 0, 1)
    s_ct = np.clip(two_piece_lin(zs, *sh["ct_ic"]), 0, 1)
    real = comp_uc * (uc["cc"] + uc["ct_ic"]) + s_cc * (pl["cc"] - uc["cc"]) + s_ct * (pl["ct_ic"] - uc["ct_ic"])
    grid[y] = {"planned_all_gw": hround(pl["cc"] + pl["ct_ic"], 2), "under_construction_gw": hround(uc["cc"] + uc["ct_ic"], 2),
               "not_started_gw": hround(pl["cc"] + pl["ct_ic"] - uc["cc"] - uc["ct_ic"], 2),
               "realistic_gw_p10_p50_p90": pct(real), "realistic_share_of_plan_p50": hround(float(np.median(real)) / (pl["cc"] + pl["ct_ic"]), 2)}

ush = np.clip(two_piece_lin(rng.standard_normal(N), *U["us_share_of_hd_shipments"]), 0.2, 0.8)
arr = {}
for y in YEARS:
    s = two_piece_lin(rng.standard_normal(N), *U["global_hd_and_medium_shipments_gw"][y])
    arr[y] = pct(s * ush)

# ---------------- WS20: 2029-2030 (2026-12-13). Every draw below comes after all WS7 draws, so 2026-2028 do not change ----
W = P["ws20_2029_2030"]
Y2 = ["2029", "2030"]


def ar_next(prev, rho):
    return rho * prev + math.sqrt(1 - rho**2) * rng.standard_normal(N)


zc_out2 = {"2029": ar_next(zc_out[2], 0.8)}
zc_out2["2030"] = ar_next(zc_out2["2029"], 0.8)
zc_exec2 = {"2029": ar_next(zc_exec[2], 0.7)}
zc_exec2["2030"] = ar_next(zc_exec2["2029"], 0.7)
zc_share2 = {y: corr_z(zc_exec2[y], 0.5) for y in Y2}
# demand factor for orders placed in 2027-2028 (fill of open slots, long tail): tied to the 2028 demand pull
zd = {"2029": 0.6 * zc_share[2] + 0.8 * rng.standard_normal(N)}
zd["2030"] = ar_next(zd["2029"], 0.8)

# supply lens (ceiling): maker output x US data-center share, about at the 2028 shares
D2 = {y: np.zeros(N) for y in Y2}
D2_class = {c: {y: np.zeros(N) for y in Y2} for c in C}
maker_rows2 = []
for c, cv in C.items():
    for m in cv["makers"]:
        w = W["makers"][m]
        zo_p, zs_p = zlast[m]
        row = {"maker": m, "class": c}
        for y in Y2:
            zo_p = ar_next(zo_p, 0.8)
            zs_p = ar_next(zs_p, 0.8)
            out = draw_pos(0.3 * zc_out2[y] + math.sqrt(1 - 0.09) * zo_p, w["output_gw"][y])
            sh = np.clip(two_piece_lin(0.6 * zc_share2[y] + 0.8 * zs_p, *w["us_dc_share"][y]), 0.0, 1.0)
            d = out * sh
            D2[y] += d
            D2_class[c][y] += d
            row[y] = {"output_gw_p10_p50_p90": pct(out), "us_dc_share_p50": hround(float(np.median(sh)), 2),
                      "us_dc_capacity_gw_p10_p50_p90": pct(d)}
        maker_rows2.append(row)

HD2 = {y: np.zeros(N) for y in Y2}
hd_rows2 = []
for k, v in W["heavy_duty_frames"]["projects"].items():
    row = {"project": k}
    for y in Y2:
        x = draw_pos(0.6 * zc_exec2[y] + 0.8 * rng.standard_normal(N), v[y])
        HD2[y] += x
        row[y] = pct(x)
    hd_rows2.append(row)

E2 = {"2029": energized(lam, D2["2029"], D["2028"], D["2027"]) + HD2["2029"],
      "2030": energized(lam, D2["2030"], D2["2029"], D["2028"]) + HD2["2030"]}

# orders lens: slots booked by December 2026 plus the share of open slots that orders placed in 2027-2028 fill
zb = {"2029": rng.standard_normal(N)}
zb["2030"] = ar_next(zb["2029"], 0.8)
bk = {y: np.clip(two_piece_lin(zb[y], *W["booked_share_of_us_dc_capacity"][y]), 0.0, 1.0) for y in Y2}


def orders(fill_rng):
    fl = {y: np.clip(two_piece_lin(zd[y], *fill_rng), 0.0, 1.0) for y in Y2}
    taken = {y: bk[y] + fl[y] * (1 - bk[y]) for y in Y2}
    Do = {y: D2[y] * taken[y] for y in Y2}
    Eo = {"2029": energized(lam, Do["2029"], D["2028"], D["2027"]) + HD2["2029"],
          "2030": energized(lam, Do["2030"], Do["2029"], D["2028"]) + HD2["2030"]}
    return fl, taken, Do, Eo


fill, taken, Dord, Eord = orders(W["fill_of_open_slots"]["value"])
Dord_class = {c: {y: D2_class[c][y] * taken[y] for y in Y2} for c in C}

# project lens: frames + named campuses (execution factor) + long tail (demand factor)
PL2 = {y: HD2[y].copy() for y in Y2}
NAMED2 = {y: np.zeros(N) for y in Y2}
TAIL2 = {y: np.zeros(N) for y in Y2}
proj_rows2 = []
for k, v in W["projects"]["rows"].items():
    row = {"project": k, "driver": v["driver"]}
    for y in Y2:
        if v["driver"] == "demand":
            x = draw_pos(0.7 * zd[y] + math.sqrt(1 - 0.49) * rng.standard_normal(N), v[y])
            TAIL2[y] += x
        else:
            x = draw_pos(L * zc_exec2[y] + math.sqrt(1 - L**2) * rng.standard_normal(N), v[y])
            NAMED2[y] += x
        PL2[y] += x
        row[y] = pct(x)
    proj_rows2.append(row)

B2 = {y: 0.5 * Eord[y] + 0.5 * PL2[y] for y in Y2}

# cases
LF = W["cases"]["low_fill"]
fill_lo, taken_lo, Dord_lo, Eord_lo = orders(LF["fill"])
B2_lo = {y: 0.5 * Eord_lo[y] + 0.5 * (PL2[y] - (1 - LF["tail_mult"]) * TAIL2[y]) for y in Y2}

# check: cumulative on-site nameplate and gas burn at end-2030
G = W["gas_burn_check"]
cum = {"2028": G["base_2025_gw"] + B["2026"] + B["2027"] + B["2028"]}
cum["2029"] = cum["2028"] + B2["2029"]
cum["2030"] = cum["2029"] + B2["2030"]
ob2 = np.clip(two_piece_lin(rng.standard_normal(N), *W["ob_2029_2030"]["value"]), 1.25, 1.8)
util = np.clip(two_piece_lin(rng.standard_normal(N), *G["utilization"]), 0.4, 0.95)
hr = two_piece_lin(rng.standard_normal(N), *G["heat_rate_btu_per_kwh_hhv"])
BCFD = 24.0 * 1e6 / (G["btu_per_cf"] * 1e9)                     # Bcf/d per GW of average burn per Btu/kWh
burn = {y: cum[y] / ob2 * util * hr * BCFD for y in ("2028", "2029", "2030")}
OV = W["outside_views"]
rys = OV["rystad"]["risked_onsite_gas_bcfd_2030"]
rys_np = rys / (float(np.median(util)) * float(np.median(hr)) * BCFD) * float(np.median(ob2))

comp2 = {}
for i, y in zip((3, 4), Y2):
    m50 = P["model_btm_np"][y][0] if y in P["model_btm_np"] else None
    comp2[y] = {
        "model_btm_np_v4_8_p10_p50_p90": [P["model_btm_np"][y][1], P["model_btm_np"][y][0], P["model_btm_np"][y][2]] if m50 else None,
        "supply_lens_p10_p50_p90": pct(E2[y]), "orders_lens_p10_p50_p90": pct(Eord[y]), "project_lens_p10_p50_p90": pct(PL2[y]),
        "ws20_blend_p10_p50_p90": pct(B2[y]),
        "p_blend_below_v4_8_p50": hround(float(np.mean(B2[y] < m50)), 3) if m50 else None,
        "blend_minus_v4_8_p50_nameplate_gw_p50": hround(float(np.median(B2[y]) - m50), 2) if m50 else None,
        "ws20_blend_facility_load_gw_p10_p50_p90": pct(B2[y] / ob2),
    }

ws20_out = {
    "_about": "WS20 (2026-12-13): new US on-site nameplate for AI data centers energized in 2029 and 2030, GW per year. "
              "Supply lens = maker output x US data-center share (about the 2028 shares), lagged like WS7; orders lens = the "
              "supply lens x (booked share + fill x open share); project lens = frames + named campuses + long tail. "
              "Base = 0.5 x orders lens + 0.5 x project lens (same draw). Percentiles [p10, p50, p90].",
    "supply_lens": {
        "us_dc_capacity_gw_p10_p50_p90": {y: pct(D2[y]) for y in Y2},
        "by_class": {c: {y: pct(D2_class[c][y]) for y in Y2} for c in C},
        "by_group": {g: {y: pct(sum(D2_class[c][y] for c in cs)) for y in Y2}
                     for g, cs in (("gas_engines", ("hs_recips", "ms_recips")), ("aero_and_industrial_turbines", ("aeros", "igts")),
                                   ("fuel_cells", ("fuel_cells",)))},
        "energized_gw_p10_p50_p90": {y: pct(E2[y]) for y in Y2},
        "makers": maker_rows2,
    },
    "orders_lens": {
        "booked_share_p10_p50_p90": {y: pct(bk[y]) for y in Y2},
        "fill_of_open_slots_p10_p50_p90": {y: pct(fill[y]) for y in Y2},
        "share_of_capacity_taken_p10_p50_p90": {y: pct(taken[y]) for y in Y2},
        "us_dc_deliveries_gw_p10_p50_p90": {y: pct(Dord[y]) for y in Y2},
        "by_class": {c: {y: pct(Dord_class[c][y]) for y in Y2} for c in C},
        "energized_gw_p10_p50_p90": {y: pct(Eord[y]) for y in Y2},
    },
    "heavy_duty": {"energized_gw_p10_p50_p90": {y: pct(HD2[y]) for y in Y2}, "projects": hd_rows2},
    "project_lens": {"energized_gw_p10_p50_p90": {y: pct(PL2[y]) for y in Y2},
                     "named_non_frame_gw_p10_p50_p90": {y: pct(NAMED2[y]) for y in Y2},
                     "long_tail_gw_p10_p50_p90": {y: pct(TAIL2[y]) for y in Y2}, "rows": proj_rows2},
    "blend_gw_p10_p50_p90": {y: pct(B2[y]) for y in Y2},
    "sum_2029_2030_gw_p10_p50_p90": pct(B2["2029"] + B2["2030"]),
    "comparison": comp2,
    "cumulative_onsite_nameplate_end_year_gw_p10_p50_p90": {y: pct(cum[y]) for y in cum},
    "gas_burn_check": {
        "bcfd_if_all_run_p10_p50_p90": {y: pct(burn[y]) for y in burn},
        "onsite_load_end_2030_gw_p10_p50_p90": pct(cum["2030"] / ob2),
        "rystad_risked_bcfd_2030": rys,
        "nameplate_implied_by_rystad_gw": hround(rys_np, 1),
        "enverus_incremental_bcfd_2030": OV["enverus"]["incremental_gas_bcfd_2030"],
        "note": "Upper bound: all on-site nameplate runs as the site's main supply at the stated utilization. Bridge plants that "
                "switch to the grid and stay as backup burn less (WS16: about 3 GW of facility load switched by 2030, p50).",
    },
    "low_fill_case": {"fill_p10_p50_p90": {y: pct(fill_lo[y]) for y in Y2}, "blend_gw_p10_p50_p90": {y: pct(B2_lo[y]) for y in Y2}},
    "outside_views": OV,
}

# ---------------- output ----------------
res = {
    "_about": "WS7 balance: US on-site gas and fuel-cell nameplate for AI data centers (GW of nameplate, new per year), "
              "from maker output (supply lens) and named projects (project lens), vs gap model v4.2 btm_np. "
              "Percentiles are [p10, p50, p90]. Built by supply/turbines/build_turbines.py.",
    "draws": N, "seed": int(P["seed"]),
    "supply_lens": {
        "us_dc_deliveries_gw_p10_p50_p90": {"2025": pct(D25), **{y: pct(D[y]) for y in YEARS}},
        "by_class": {c: {y: pct(D_class[c][y]) for y in YEARS} for c in C},
        "by_group": {g: {y: pct(sum(D_class[c][y] for c in cs)) for y in YEARS}
                     for g, cs in (("gas_engines", ("hs_recips", "ms_recips")), ("aero_and_industrial_turbines", ("aeros", "igts")),
                                   ("fuel_cells", ("fuel_cells",)))},
        "us_dc_deliveries_2024_gw_p10_p50_p90": pct(D24),
        "lag_months_p10_p50_p90": pct(lam * 12, 1),
        "p_lag_over_12_months": hround(float(np.mean(lam > 1)), 3),
        "draws_with_lag_clipped": hround(clipped_share, 3),
        "deliveries_2026_over_energized_2026_p10_p50_p90": pct(over_2026),
        "delivered_not_energized_end_2026_gw_p10_p50_p90": pct(waiting_end26),
        "energized_gw_p10_p50_p90": {y: pct(E[y]) for y in YEARS},
        "makers": maker_rows,
    },
    "heavy_duty_btm": {"energized_gw_p10_p50_p90": {y: pct(HD[y]) for y in YEARS}, "projects": hd_rows},
    "project_lens": {"energized_gw_p10_p50_p90": {y: pct(PL[y]) for y in PL}, "rows": proj_rows},
    "actual_2026_adds_gw_p10_p50_p90": pct(A26),
    "comparison": comp,
    "gap_model_cases": {
        "onsite_ws7": {"btm_np": {y: [hround(float(np.median(B[y])), 1), hround(float(np.percentile(B[y], 10)), 1),
                                      hround(float(np.percentile(B[y], 90)), 1)] for y in YEARS},
                       "_note": "[p50, p10, p90] new on-site nameplate; 2029-2030 left at the base."},
        "onsite_tracker_pace": P["tracker_pace_case"]["btm_np"],
        "onsite_ws20": {"btm_np": {y: [hround(float(np.median(B2[y])), 1), hround(float(np.percentile(B2[y], 10)), 1),
                                       hround(float(np.percentile(B2[y], 90)), 1)] for y in Y2},
                        "_note": "WS20 base for 2029-2030: [p50, p10, p90] new on-site nameplate (0.5 x orders lens + 0.5 x project lens)."},
        "onsite_ws20_supply_ceiling": {"btm_np": {y: [hround(float(np.median(E2[y])), 1), hround(float(np.percentile(E2[y], 10)), 1),
                                                      hround(float(np.percentile(E2[y], 90)), 1)] for y in Y2},
                                       "_note": "Supply lens alone: US data centers take every slot at about the 2028 shares."},
        "onsite_ws20_low_fill": {"btm_np": {y: [hround(float(np.median(B2_lo[y])), 1), hround(float(np.percentile(B2_lo[y], 10)), 1),
                                                hround(float(np.percentile(B2_lo[y], 90)), 1)] for y in Y2},
                                 "_note": LF["basis"]},
        "onsite_outside_views": {"btm_np": W["cases"]["outside_views"]["btm_np"], "_note": W["cases"]["outside_views"]["basis"]},
    },
    "ws20": ws20_out,
    "grid_gas_eia860m": grid,
    "us_heavy_and_medium_turbine_arrivals_gw_p10_p50_p90": arr,
    "trackers": P["trackers"],
}
json.dump(res, open(out_path, "w"), indent=1)

print("year  model_p50  supply(p10/p50/p90)        project(p10/p50/p90)       blend(p10/p50/p90)        P(blend<model p50)")
for y in YEARS:
    c = comp[y]
    print(y, MB[y][0], c["supply_lens_p10_p50_p90"], c["project_lens_p10_p50_p90"], c["ws7_blend_p10_p50_p90"], c["p_blend_below_model_p50"])
print("US DC deliveries:", {"2025": pct(D25), **{y: pct(D[y]) for y in YEARS}})
print("lag months:", pct(lam * 12, 1), "P(>12m):", hround(float(np.mean(lam > 1)), 3), "clipped:", hround(clipped_share, 3),
      "D26/energized26:", pct(over_2026), "waiting end-2026:", pct(waiting_end26))
print("HD energized:", {y: pct(HD[y]) for y in YEARS})
print("grid gas:", grid)
print("US turbine arrivals:", arr)
print("onsite_ws7:", res["gap_model_cases"]["onsite_ws7"]["btm_np"])
print("WS20 supply lens:", {y: pct(E2[y]) for y in Y2}, "orders lens:", {y: pct(Eord[y]) for y in Y2},
      "project lens:", {y: pct(PL2[y]) for y in Y2})
print("WS20 blend:", {y: pct(B2[y]) for y in Y2}, "low fill:", {y: pct(B2_lo[y]) for y in Y2})
print("WS20 US DC capacity:", {y: pct(D2[y]) for y in Y2}, "orders deliveries:", {y: pct(Dord[y]) for y in Y2},
      "HD:", {y: pct(HD2[y]) for y in Y2}, "named:", {y: pct(NAMED2[y]) for y in Y2}, "tail:", {y: pct(TAIL2[y]) for y in Y2})
print("cumulative nameplate:", {y: pct(cum[y]) for y in cum}, "gas burn Bcf/d:", {y: pct(burn[y]) for y in burn},
      "Rystad-implied nameplate:", hround(rys_np, 1))
