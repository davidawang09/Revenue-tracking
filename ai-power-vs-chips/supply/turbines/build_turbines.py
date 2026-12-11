"""WS7: gas turbines, engines and fuel cells by maker, 2026-2028 (2026-12-11).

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

Usage: python3 -I supply/turbines/build_turbines.py supply/turbines/inputs/turbines_inputs.json \
           supply/turbines/out/turbines_balance.json
"""
import json, math, sys
import numpy as np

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
    return [round(float(v), nd) for v in np.percentile(x, [10, 50, 90])]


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
            row[y] = {"output_gw_p10_p50_p90": pct(out), "us_dc_share_p50": round(float(np.median(sh)), 2),
                      "us_dc_deliveries_gw_p10_p50_p90": pct(d)}
        maker_rows.append(row)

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
        "p_blend_below_model_p50": round(float(np.mean(B[y] < m50)), 3),
        "blend_minus_model_p50_nameplate_gw_p50": round(float(np.median(B[y]) - m50), 2),
        "blend_minus_model_p50_facility_gw_p50": round(float(np.median((B[y] - m50) / ob)), 2),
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
    grid[y] = {"planned_all_gw": round(pl["cc"] + pl["ct_ic"], 2), "under_construction_gw": round(uc["cc"] + uc["ct_ic"], 2),
               "not_started_gw": round(pl["cc"] + pl["ct_ic"] - uc["cc"] - uc["ct_ic"], 2),
               "realistic_gw_p10_p50_p90": pct(real), "realistic_share_of_plan_p50": round(float(np.median(real)) / (pl["cc"] + pl["ct_ic"]), 2)}

ush = np.clip(two_piece_lin(rng.standard_normal(N), *U["us_share_of_hd_shipments"]), 0.2, 0.8)
arr = {}
for y in YEARS:
    s = two_piece_lin(rng.standard_normal(N), *U["global_hd_and_medium_shipments_gw"][y])
    arr[y] = pct(s * ush)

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
        "p_lag_over_12_months": round(float(np.mean(lam > 1)), 3),
        "draws_with_lag_clipped": round(clipped_share, 3),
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
        "onsite_ws7": {"btm_np": {y: [round(float(np.median(B[y])), 1), round(float(np.percentile(B[y], 10)), 1),
                                      round(float(np.percentile(B[y], 90)), 1)] for y in YEARS},
                       "_note": "[p50, p10, p90] new on-site nameplate; 2029-2030 left at the base."},
        "onsite_tracker_pace": P["tracker_pace_case"]["btm_np"],
    },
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
print("lag months:", pct(lam * 12, 1), "P(>12m):", round(float(np.mean(lam > 1)), 3), "clipped:", round(clipped_share, 3),
      "D26/energized26:", pct(over_2026), "waiting end-2026:", pct(waiting_end26))
print("HD energized:", {y: pct(HD[y]) for y in YEARS})
print("grid gas:", grid)
print("US turbine arrivals:", arr)
print("onsite_ws7:", res["gap_model_cases"]["onsite_ws7"]["btm_np"])
