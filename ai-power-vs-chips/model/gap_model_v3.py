"""v3 (2026-12-09): v2 base unchanged, plus scenarios from government and grid-operator data.
New: grid_mult (scales grid-connected power only, not BTM); scenarios 'ercot_pause_mid2027' (ERCOT/PUCT filings)
and 'power_at_gov_pace' (EIA-861M meters and EIA STEO Dec 2026 imply a slower grid build than grid-operator forecasts).
v2 notes follow.
v2 (2026-12-08): US AI chip-fillable GW vs power-ready GW, 2026-2030. Facility basis (IT x PUE 1.2).
Gap = chips - power. Gap > 0: power binds. Gap < 0: chips bind.
Changes vs v1: SemiAnalysis Nov 13 accelerator cut (2028 global deployments 50.5 -> 38.0 GW),
SA US datacenter views (2027 ~34-38 GW IT due, 2028 62.2 GW IT planned), BTM ramp (75 GW firm orders,
OEM capacity ~19 GW by 2028 per Jefferies), US share falls faster (ex-US build gains share in 2028).
All inputs are analyst estimates built from cited anchors (see doc). Monte Carlo with a Gaussian copula.
Common random numbers across scenarios, so scenario deltas are not noise."""
import json, math, os
import numpy as np
import os as _os, sys as _sys  # noqa: E401  WP109: one rounding rule for every script
_sys.path.insert(0, _os.path.join(_os.path.dirname(_os.path.abspath(__file__)), "..", "lib"))
from hround import hround  # noqa: E402  (lib/hround.py: round half-up on a tie, as the doc does)


class Stored(float):
    """WP109: a stored share that keeps its unrounded value. json writes the stored value; a weighted view rounds
    once from the raw shares, not from the stores (two 3-decimal stores can sum to a tie that the raw value is not on)."""
    __slots__ = ("raw",)


def stored(x, nd):
    s = Stored(hround(x, nd)); s.raw = float(x); return s


def raw(x): return getattr(x, "raw", x)

YEARS = [2026, 2027, 2028, 2029, 2030]
N = 200_000
rng = np.random.default_rng(20261208)

def two_piece(z, med, p10, p90):
    sl = math.log(med / p10) / 1.2816
    sh = math.log(p90 / med) / 1.2816
    return med * np.exp(np.where(z < 0, z * sl, z * sh))

def two_piece_lin(z, med, p10, p90):
    return med + np.where(z < 0, z * (med - p10) / 1.2816, z * (p90 - med) / 1.2816)

def ar1(n_years, rho, n):
    z = np.empty((n, n_years))
    z[:, 0] = rng.standard_normal(n)
    for t in range(1, n_years):
        z[:, t] = rho * z[:, t - 1] + math.sqrt(1 - rho**2) * rng.standard_normal(n)
    return z

RHO_YEARS, RHO_CP = 0.7, 0.3
Z = {}
Z["chip"] = ar1(5, RHO_YEARS, N)
Z["pow"] = RHO_CP * Z["chip"] + math.sqrt(1 - RHO_CP**2) * ar1(5, RHO_YEARS, N)
Z["share"] = ar1(5, 0.8, N)
Z["prov"] = ar1(5, 0.8, N)
Z["btm"] = RHO_CP * Z["chip"] + math.sqrt(1 - RHO_CP**2) * ar1(5, RHO_YEARS, N)
Z["ob"] = rng.standard_normal(N)
Z["ai"] = ar1(5, 0.8, N)
Z["reuse"] = ar1(5, 0.8, N)
Z["g"] = ar1(5, 0.5, N)

BASE = dict(
    chip26=(28.0, 24.0, 32.5),     # global facility GW of new accelerators: Nvidia ~17.5, ASIC ~9.5, AMD ~1.4
    chip27=(44.0, 37.0, 53.0),     # Nvidia ~25, ASIC ~16, AMD ~3; SA/Patel ~40 GW IT (=48 facility) sits inside the range
    growth={2: (1.05, 0.88, 1.25), 3: (1.08, 0.90, 1.28), 4: (1.08, 0.90, 1.28)},  # 2028 median 46 = SA post-cut 38 IT x 1.2
    us_share=[(0.75, 0.71, 0.79), (0.72, 0.66, 0.77), (0.69, 0.62, 0.75), (0.67, 0.59, 0.74), (0.65, 0.56, 0.73)],
    prov=[(1.00, 0.97, 1.00), (0.96, 0.90, 1.00), (0.93, 0.85, 1.00), (0.91, 0.82, 1.00), (0.90, 0.80, 1.00)],
    grid=[(17, 15, 19.5), (25, 18, 33), (27, 18, 37), (29, 19, 41), (31, 20, 45)],
    btm_np=[(3.75, 2.8, 5.0), (12, 7, 18), (21, 12, 32), (26, 14, 40), (30, 15, 46)],
    ai_share=[(0.85, 0.79, 0.90), (0.88, 0.82, 0.93), (0.89, 0.83, 0.94), (0.89, 0.83, 0.94), (0.89, 0.83, 0.94)],
    reuse=[(0.8, 0.4, 1.2), (1.2, 0.6, 1.8), (1.5, 0.7, 2.4), (1.8, 0.8, 3.0), (2.2, 1.0, 3.5)],
    power_mult=[1, 1, 1, 1, 1],
    grid_mult=[1, 1, 1, 1, 1],
)

def simulate(p):
    cg = np.empty((N, 5))
    cg[:, 0] = two_piece(Z["chip"][:, 0], *p["chip26"])
    cg[:, 1] = two_piece(Z["chip"][:, 1], *p["chip27"])
    for t, (m, lo, hi) in p["growth"].items():
        cg[:, t] = cg[:, t - 1] * two_piece(0.6 * Z["chip"][:, t] + 0.8 * Z["g"][:, t], m, lo, hi)
    cu = np.empty((N, 5))
    for t in range(5):
        s = np.clip(two_piece_lin(Z["share"][:, t], *p["us_share"][t]), 0.5, 0.85)
        v = np.clip(two_piece_lin(Z["prov"][:, t], *p["prov"][t]), 0.75, 1.0)
        cu[:, t] = cg[:, t] * s * v
    ob = np.clip(two_piece_lin(Z["ob"], 1.50, 1.35, 1.65), 1.25, 1.8)
    grid = np.empty((N, 5)); btm = np.empty((N, 5)); tot = np.empty((N, 5)); pai = np.empty((N, 5))
    for t in range(5):
        grid[:, t] = two_piece(Z["pow"][:, t], *p["grid"][t]) * p["power_mult"][t] * p["grid_mult"][t]
        btm[:, t] = two_piece(Z["btm"][:, t], *p["btm_np"][t]) / ob * p["power_mult"][t]
        tot[:, t] = grid[:, t] + btm[:, t]
    prev = np.full(N, 12.4)
    for t in range(5):
        g = np.clip(tot[:, t] / prev, 0.8, 2.5)
        a = np.clip(two_piece_lin(Z["ai"][:, t], *p["ai_share"][t]), 0.7, 0.97)
        r = np.clip(two_piece(Z["reuse"][:, t], *p["reuse"][t]), 0, None)
        pai[:, t] = tot[:, t] * a * g ** (2 / 12) + r
        prev = tot[:, t]
    return dict(chip_global=cg, chip_us=cu, grid=grid, btm=btm, total_on=tot, power_ai=pai, gap=cu - pai)

def pct(x):
    return [hround(float(v), 1) for v in np.percentile(x, [10, 50, 90])]

def summarize(r):
    cum = np.cumsum(r["gap"], axis=1)
    rows = []
    for t, y in enumerate(YEARS):
        rows.append(dict(year=y, chip_global=pct(r["chip_global"][:, t]), chip_us=pct(r["chip_us"][:, t]),
                         grid=pct(r["grid"][:, t]), btm_load=pct(r["btm"][:, t]), total_on=pct(r["total_on"][:, t]),
                         power_ai=pct(r["power_ai"][:, t]), gap=pct(r["gap"][:, t]), cum_gap=pct(cum[:, t]),
                         p_chips_bind=stored(float((r["gap"][:, t] < 0).mean()), 3),
                         btm_share_of_new=hround(float(np.median(r["btm"][:, t] / r["total_on"][:, t])), 2)))
    return rows

out = {"years": YEARS, "base": summarize(simulate(BASE)), "scenarios": {}}

def variant(**kw):
    p = json.loads(json.dumps({k: v for k, v in BASE.items() if k != "growth"}))
    p["growth"] = dict(BASE["growth"])
    p.update(kw)
    return p

# 1) SA pre-cut chips: 2028 global 50.5 GW IT x 1.2 = 60.6 facility -> growth 1.38 vs 2027 median 44
g_pre = dict(BASE["growth"]); g_pre[2] = (1.38, 1.18, 1.58)
# 2) Texas freeze: TX ~30% of US 2028 adds (SA); assume half of that slips a year -> 2028 power x0.85, 2029 x1.05
# 3) SA-like power: haircut removed (2027 36 GW IT, 2028 62.2 GW IT, x1.2, split grid/BTM as SA, BTM >50% from 2028)
# 4) Gerstner-like build: 2027 power x0.75
# 5) Chips up: Nvidia/ASIC beat (2027 +10%, 2028 growth 1.15)
scen = {
    "sa_precut_chips": variant(growth=g_pre),
    "texas_freeze": variant(power_mult=[1, 1, 0.85, 1.05, 1]),
    "sa_like_power": variant(grid=[(17, 15, 19.5), (30, 24, 36), (36, 28, 44), (38, 29, 48), (40, 30, 52)],
                             btm_np=[(3.75, 2.8, 5.0), (19, 13, 25), (56, 40, 72), (60, 42, 80), (64, 44, 86)]),
    "gerstner_like_build": variant(power_mult=[1, 0.75, 0.9, 1, 1]),
    "chips_up": variant(chip27=(48.4, 40.7, 58.3), growth={2: (1.15, 0.97, 1.35), 3: (1.08, 0.90, 1.28), 4: (1.08, 0.90, 1.28)}),
    # 6) ERCOT pause to mid-2027 (PUCT 59142, ERCOT board 2026-09-11): ~3.9 GW expected in Q4 2026 and 6.6 GW of finished
    #    loads wait; assume ~2 GW of 2026 and ~3 GW of 2027 US grid adds slip, with ~2 GW catch-up in 2028.
    "ercot_pause_mid2027": variant(grid_mult=[0.88, 0.88, 1.07, 1, 1]),
    # 7) Power at the government pace: grid adds 25-30% below base in 2026-27 and 15-20% below after. Anchors: EIA-861M
    #    commercial load +7.0 GW avg in the year to Sep 2026; EIA STEO Dec 2026 +6.7 GW (2026) and +4.1 GW (2027).
    "power_at_gov_pace": variant(grid_mult=[0.75, 0.70, 0.80, 0.85, 0.85]),
}
for name, p in scen.items():
    rows = summarize(simulate(p))
    out["scenarios"][name] = [{k: r[k] for k in ("year", "chip_us", "power_ai", "gap", "cum_gap", "p_chips_bind")} for r in rows]

# point checks against published numbers (deterministic, at model medians)
b = out["base"]
out["checks"] = {
    "sa_2028_chips_global_facility": 38.0 * 1.2, "model_2028_chips_global_p50": b[2]["chip_global"][1],
    "sa_2027_us_dc_facility": 36 * 1.2, "model_2027_total_on_p50": b[1]["total_on"][1],
    "sa_2028_us_dc_facility": 62.2 * 1.2, "model_2028_total_on_p50": b[2]["total_on"][1],
    "bnef_like_2027": 14.0,
}
# Scenario-weighted 2027-2028 view: 70% base, 30% power at the government pace (our weights, an estimate)
w = {"base": 0.7, "power_at_gov_pace": 0.3}
gp = {r["year"]: r for r in out["scenarios"]["power_at_gov_pace"]}
# WP109: the weighted view rounds once, from the raw run shares (raw()), not from their 3-decimal stores
out["weighted"] = {str(r["year"]): hround(w["base"] * raw(r["p_chips_bind"]) + w["power_at_gov_pace"] * raw(gp[r["year"]]["p_chips_bind"]), 3) for r in out["base"]}
out["weights"] = w
with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "results", "gap_results_v3.json"), "w") as f:
    json.dump(out, f, indent=1)

print(f"{'yr':<5}{'chips global':<20}{'chips US':<20}{'grid':<20}{'btm load':<18}{'power AI':<20}{'gap':<22}{'cum p50':<9}{'P(chips)':<9}btm/new")
for r in b:
    print(f"{r['year']:<5}{str(r['chip_global']):<20}{str(r['chip_us']):<20}{str(r['grid']):<20}{str(r['btm_load']):<18}{str(r['power_ai']):<20}{str(r['gap']):<22}{r['cum_gap'][1]:<9}{r['p_chips_bind']:<9}{r['btm_share_of_new']}")
print()
for name, rows in out["scenarios"].items():
    print(f"{name:<22}", "  ".join(f"{r['year']}: gap {r['gap'][1]:>5} P {r['p_chips_bind']:.2f}" for r in rows[:3]), "| cum28", rows[2]["cum_gap"][1])
print(out["checks"])
print("weighted P(chips bind):", out["weighted"])
