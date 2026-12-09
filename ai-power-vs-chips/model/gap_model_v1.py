"""US AI chip-fillable GW vs power-ready GW, 2026-2030. Facility basis (IT x PUE).
Gap = chips - power. Gap > 0: power binds. Gap < 0: chips bind.
All inputs are analyst estimates built from cited anchors (see doc). Monte Carlo with a Gaussian copula."""
import json, math, os
import numpy as np

YEARS = [2026, 2027, 2028, 2029, 2030]
N = 200_000
rng = np.random.default_rng(20261206)

def two_piece(z, med, p10, p90):
    """Split lognormal: median med, 10th pct p10, 90th pct p90."""
    sl = math.log(med / p10) / 1.2816
    sh = math.log(p90 / med) / 1.2816
    return med * np.exp(np.where(z < 0, z * sl, z * sh))

def two_piece_lin(z, med, p10, p90):
    """Split normal (for shares and factors)."""
    return med + np.where(z < 0, z * (med - p10) / 1.2816, z * (p90 - med) / 1.2816)

def ar1(n_years, rho, n):
    """Standard normals correlated across years (AR(1))."""
    z = np.empty((n, n_years))
    z[:, 0] = rng.standard_normal(n)
    for t in range(1, n_years):
        z[:, t] = rho * z[:, t - 1] + math.sqrt(1 - rho**2) * rng.standard_normal(n)
    return z

# ---------- common shocks ----------
RHO_YEARS = 0.7     # persistence of each driver across years
RHO_CP = 0.3        # chips vs power co-movement (shared demand and capital cycle)
z_chip = ar1(5, RHO_YEARS, N)
z_pow_common = ar1(5, RHO_YEARS, N)
z_pow = RHO_CP * z_chip + math.sqrt(1 - RHO_CP**2) * z_pow_common
z_share = ar1(5, 0.8, N)
z_prov = ar1(5, 0.8, N)
z_btm = RHO_CP * z_chip + math.sqrt(1 - RHO_CP**2) * ar1(5, RHO_YEARS, N)
z_ob = rng.standard_normal(N)
z_ai = ar1(5, 0.8, N)
z_reuse = ar1(5, 0.8, N)

# ---------- chip side (global, facility GW of new accelerators per year) ----------
chip_global = np.empty((N, 5))
chip_global[:, 0] = two_piece(z_chip[:, 0], 28.0, 24.0, 32.5)   # 2026: Nvidia ~17.5, custom ASIC ~9.5, AMD ~1.4
chip_global[:, 1] = two_piece(z_chip[:, 1], 44.0, 37.0, 53.0)   # 2027: Nvidia ~25, ASIC ~16, AMD ~3
growth = {2: (1.22, 1.05, 1.38), 3: (1.20, 1.02, 1.35), 4: (1.16, 0.98, 1.30)}
z_g = ar1(5, 0.5, N)
for t, (m, lo, hi) in growth.items():
    chip_global[:, t] = chip_global[:, t - 1] * two_piece(0.6 * z_chip[:, t] + 0.8 * z_g[:, t], m, lo, hi)

us_share = [(0.75, 0.71, 0.79), (0.73, 0.67, 0.78), (0.71, 0.64, 0.77), (0.70, 0.62, 0.76), (0.69, 0.60, 0.76)]
prov = [(1.00, 0.97, 1.00), (0.96, 0.90, 1.00), (0.93, 0.85, 1.00), (0.91, 0.82, 1.00), (0.90, 0.80, 1.00)]
chip_us = np.empty((N, 5))
for t in range(5):
    s = np.clip(two_piece_lin(z_share[:, t], *us_share[t]), 0.5, 0.85)
    p = np.clip(two_piece_lin(z_prov[:, t], *prov[t]), 0.75, 1.0)
    chip_us[:, t] = chip_global[:, t] * s * p

# ---------- power side (US, facility GW switched on per year) ----------
grid = [(16.5, 14, 19), (21, 15, 29), (23.5, 16, 33), (26, 17, 37), (28.5, 18, 41)]
btm_np = [(3.75, 2.8, 5.0), (9.5, 5.5, 14.5), (15, 8, 24), (20, 10, 32), (25, 12, 40)]
ai_share = [(0.85, 0.79, 0.90), (0.87, 0.81, 0.92), (0.89, 0.83, 0.94), (0.89, 0.83, 0.94), (0.89, 0.83, 0.94)]
reuse = [(0.8, 0.4, 1.2), (1.2, 0.6, 1.8), (1.5, 0.7, 2.4), (1.8, 0.8, 3.0), (2.2, 1.0, 3.5)]
overbuild = np.clip(two_piece_lin(z_ob, 1.50, 1.35, 1.65), 1.25, 1.8)

grid_s = np.empty((N, 5)); btm_load = np.empty((N, 5)); total_on = np.empty((N, 5)); pow_ai = np.empty((N, 5))
for t in range(5):
    grid_s[:, t] = two_piece(z_pow[:, t], *grid[t])
    btm_load[:, t] = two_piece(z_btm[:, t], *btm_np[t]) / overbuild
    total_on[:, t] = grid_s[:, t] + btm_load[:, t]
# install lag: chips shipped in year t are energized ~2 months later -> credit (1+g)^(2/12)
prev_total = np.full(N, 12.4)  # 2025 switched-on estimate (BNEF ~10 GW grid record + ~2 GW BTM/bridge)
for t in range(5):
    g = np.clip(total_on[:, t] / prev_total, 0.8, 2.5)
    lag = g ** (2 / 12)
    a = np.clip(two_piece_lin(z_ai[:, t], *ai_share[t]), 0.7, 0.97)
    r = np.clip(two_piece(z_reuse[:, t], *reuse[t]), 0, None)
    pow_ai[:, t] = total_on[:, t] * a * lag + r
    prev_total = total_on[:, t]

gap = chip_us - pow_ai
cum_gap = np.cumsum(gap, axis=1)

def pct(x):
    return [round(float(v), 1) for v in np.percentile(x, [10, 50, 90])]

out = {"years": YEARS, "rows": []}
for t, y in enumerate(YEARS):
    out["rows"].append({
        "year": y,
        "chip_global_p10_p50_p90": pct(chip_global[:, t]),
        "chip_us_p10_p50_p90": pct(chip_us[:, t]),
        "grid_p10_p50_p90": pct(grid_s[:, t]),
        "btm_load_p10_p50_p90": pct(btm_load[:, t]),
        "switched_on_total_p10_p50_p90": pct(total_on[:, t]),
        "power_ai_p10_p50_p90": pct(pow_ai[:, t]),
        "gap_p10_p50_p90": pct(gap[:, t]),
        "cum_gap_p10_p50_p90": pct(cum_gap[:, t]),
        "p_chips_bind": round(float((gap[:, t] < 0).mean()), 3),
        "gap_share_of_chips_p50": round(float(np.median(gap[:, t] / chip_us[:, t])), 3),
    })

# Scenario checks: SemiAnalysis-like power (2027 = 38 GW IT x 1.2) and BNEF-like power (~14 GW/yr)
semi_2027_total = 38 * 1.2
bnef_2027_total = 14.0
for name, tot in [("semianalysis_like_2027", semi_2027_total), ("bnef_like_2027", bnef_2027_total)]:
    p = tot * 0.87 * (tot / 19.0) ** (2 / 12) + 1.2
    out[name] = {"power_ai": round(p, 1), "gap_vs_base_chips": round(float(np.median(chip_us[:, 1])) - p, 1)}

with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "results", "gap_results_v1.json"), "w") as f:
    json.dump(out, f, indent=1)

print(f"{'yr':<5}{'chips US p10/50/90':<22}{'power AI p10/50/90':<22}{'gap p10/50/90':<22}{'cum gap p50':<12}{'P(chips bind)':<14}{'gap/chips'}")
for r in out["rows"]:
    print(f"{r['year']:<5}{str(r['chip_us_p10_p50_p90']):<22}{str(r['power_ai_p10_p50_p90']):<22}{str(r['gap_p10_p50_p90']):<22}{r['cum_gap_p10_p50_p90'][1]:<12}{r['p_chips_bind']:<14}{r['gap_share_of_chips_p50']}")
print()
for r in out["rows"]:
    print(r["year"], "global chips", r["chip_global_p10_p50_p90"], "grid", r["grid_p10_p50_p90"], "btm load", r["btm_load_p10_p50_p90"], "total on", r["switched_on_total_p10_p50_p90"])
print(out["semianalysis_like_2027"], out["bnef_like_2027"])
