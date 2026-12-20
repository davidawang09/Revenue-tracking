"""WS16 (2026-12-12): on-site derates and the bridge-to-grid double count.

Usage: python3 -I supply/bridge_to_grid/build_bridge.py <bridge_inputs.json> <turbines_balance.json> <out.json>

1) ob = nameplate / facility peak load at the site, by technology: (1 + spare) / (hot-day derate x altitude derate x
   part-load margin x (1 - auxiliaries)). Draws are comonotonic across technologies (one uniform per component), so
   the fleet range keeps our common uncertainty. The fleet ob per year is the nameplate-weighted harmonic mean over the
   energized mix: WS7 maker deliveries by class, lagged 11.2 months, plus WS7 heavy-duty frames (2029-2030: WS20 orders-lens
   deliveries by class and WS20 frames, since model v4.9; before that the 2028 mix with frames at 0.28).
2) Bridge double count: each block of on-site nameplate is a bridge with probability b; a bridge switches to a grid
   hookup (or a permanent on-site plant) after a lognormal lag; a share k of the switched equipment stays (backup,
   peaking, grid resource) or leaves the AI market. Then the new hookup is counted again although the site's load does
   not grow: double count = switched load x k. Equipment that moves (1 - k) powers new AI load that no maker delivery
   counts, so it offsets. phi[s][t] = share of cohort s on-site load double counted in year t.
Outputs feed gap model v4.7 (gap_model_cases.ws16).
"""
import json, math, sys
import numpy as np
import os as _os, sys as _sys  # noqa: E401  WP109: one rounding rule for every script
_sys.path.insert(0, _os.path.join(_os.path.dirname(_os.path.abspath(__file__)), "..", "..", "lib"))
from hround import hround  # noqa: E402  (lib/hround.py: round half-up on a tie, as the doc does)

inp, tb_path, out_path = sys.argv[1], sys.argv[2], sys.argv[3]
I = json.load(open(inp))
TB = json.load(open(tb_path))
N = int(I["draws"])
rng = np.random.default_rng(int(I["seed"]))
YEARS = I["years"]
TECH = ["hs_recips", "ms_recips", "aeros", "igts", "fuel_cells", "heavy_duty"]
COMP = ["spare", "hot_day", "altitude", "part_load", "aux"]

def tri_u(u, lo, mode, hi):
    """Triangular quantile at uniform u."""
    lo, mode, hi = float(lo), float(mode), float(hi)
    if hi <= lo:
        return np.full_like(u, lo)
    c = (mode - lo) / (hi - lo)
    return np.where(u < c, lo + np.sqrt(u * (hi - lo) * (mode - lo)), hi - np.sqrt((1 - u) * (hi - lo) * (hi - mode)))

def tri(lo_mode_hi, n=N, u=None):
    if not isinstance(lo_mode_hi, (list, tuple)):
        return np.full(n, float(lo_mode_hi))
    u = rng.random(n) if u is None else u
    return tri_u(u, *lo_mode_hi)

def pct(x, q=(10, 50, 90), nd=3):
    return [hround(float(v), nd) for v in np.percentile(x, q)]

def lognorm_params(p10, p50, p90):
    s_lo = math.log(p50 / p10) / 1.2816
    s_hi = math.log(p90 / p50) / 1.2816
    return math.log(p50), 0.5 * (s_lo + s_hi)

# ---------- 1) ob by technology (comonotonic component draws) ----------
U = {c: rng.random(N) for c in COMP}
ob_tech = {}
for t in TECH:
    p = I["technologies"][t]
    sp = tri_u(U["spare"], *p["spare"])
    hd = tri_u(1 - U["hot_day"], *p["hot_day"])        # high u = harsh: low derate factor
    al = tri_u(1 - U["altitude"], *p["altitude"])
    pl = tri_u(1 - U["part_load"], *p["part_load"])
    ax = tri_u(U["aux"], *p["aux"])
    ob_tech[t] = (1 + sp) / (hd * al * pl * (1 - ax))

# energized mix by year: WS7 deliveries by class lagged (lambda = 11.2 / 12), plus frames
SL = TB["supply_lens"]
lam = SL["lag_months_p10_p50_p90"][1] / 12.0
cls = SL["by_class"]
deliv = {y: {"hs_recips": cls["hs_recips"][y][1], "ms_recips": cls["ms_recips"][y][1], "aeros": cls["aeros"][y][1],
             "igts": cls["igts"][y][1], "fuel_cells": cls["fuel_cells"][y][1]} for y in ("2026", "2027", "2028")}
deliv["2025"] = {k: v * SL["us_dc_deliveries_gw_p10_p50_p90"]["2025"][1] / sum(deliv["2026"].values()) for k, v in deliv["2026"].items()}
LAST = 2028
if "ws20" in TB:                       # WS20 (model v4.9): 2029-2030 deliveries by class from the orders lens
    oc = TB["ws20"]["orders_lens"]["by_class"]
    for y in ("2029", "2030"):
        deliv[y] = {k: oc[k][y][1] for k in ("hs_recips", "ms_recips", "aeros", "igts", "fuel_cells")}
    LAST = 2030
frames = I["frames_energized_gw_p50"]
btm_np = I["model_btm_np"]["p50_p10_p90"]
mix = {}
for i, y in enumerate(YEARS):
    yy = str(min(y, LAST))
    prev = str(min(y, LAST) - 1)
    en = {k: (1 - lam) * deliv[yy][k] + lam * deliv[prev][k] for k in deliv[yy]}
    tot_nf = sum(en.values())
    fr_share = frames[str(y)] / btm_np[i][0] if str(y) in frames else 0.28
    fr_share = min(fr_share, 0.4)
    m = {k: (1 - fr_share) * v / tot_nf for k, v in en.items()}
    m["heavy_duty"] = fr_share
    mix[y] = m

def fleet_ob(m):
    return 1.0 / sum(m[t] / ob_tech[t] for t in TECH)

ob_year = {y: fleet_ob(mix[y]) for y in YEARS}

# ---------- 2) bridge double count ----------
B = I["bridge"]
lag_scale = np.exp(0.2 * rng.standard_normal(N))     # common epistemic shift of all switch lags
z_b = rng.random(N); z_k = rng.random(N)             # comonotonic b and k across rows

def row_terms(r, b_add=0.0, lscale=1.0, k_override=None):
    b = np.clip(tri(r["b"], u=z_b) + b_add, 0.0, 1.0) if isinstance(r["b"], list) else np.full(N, min(1.0, max(0.0, r["b"] + b_add)))
    k = tri(k_override if k_override is not None else r["k"], u=z_k)
    mu, sg = lognorm_params(*r["lag"])
    return b, k, mu + np.log(lag_scale * lscale), sg

def _erf(x):
    """Abramowitz-Stegun 7.1.26 (max error 1.5e-7), vectorized."""
    sg = np.sign(x); x = np.abs(x)
    t = 1.0 / (1.0 + 0.3275911 * x)
    y = 1.0 - (((((1.061405429 * t - 1.453152027) * t) + 1.421413741) * t - 0.284496735) * t + 0.254829592) * t * np.exp(-x * x)
    return sg * y

def F_lag(x, mu, sg):
    if np.isscalar(x) and x <= 0:
        return np.zeros(N)
    z = (np.log(np.maximum(x, 1e-9)) - mu) / sg
    return 0.5 * (1.0 + _erf(z / math.sqrt(2.0)))

def switch_share(mu, sg, s_year, t_year):
    a = t_year - s_year - 0.5
    hi = F_lag(a + 1.0, mu, sg) if a + 1.0 > 0 else np.zeros(N)
    lo = F_lag(a, mu, sg) if a > 0 else np.zeros(N)
    return np.clip(hi - lo, 0, 1)

def cohort_rows(cohort):
    """Rows with nameplate shares (arrays) for cohort 2026 / 2027 / 2028 / 2029 / 2030."""
    if cohort == 2026:
        rows = B["cohort_2026"]["rows"]
        sh = []
        for r in rows:
            sh.append(None if r["share"] == "rest" else tri(r["share"]))
        rest = np.clip(1 - sum(s for s in sh if s is not None), 0.05, 1)
        sh = [rest if s is None else s for s in sh]
        tot = sum(sh)
        return [(r, s / tot) for r, s in zip(rows, sh)]
    if cohort in (2027, 2028):
        rows = B["cohort_2027_2028"]["rows"]
        key = "np27" if cohort == 2027 else "np28"
        tot = sum(r[key] for r in rows)
        return [(r, np.full(N, r[key] / tot)) for r in rows if r[key] > 0]
    agg = dict(B["cohort_2029_2030"]); agg["name"] = "2029-2030 adds"
    return [(agg, np.ones(N))]

def phi_matrix(b_add=0.0, lscale=1.0, k_override=None):
    """phi[s][t]: share of cohort-s on-site load double counted in year t (s = 2026..2029, t = s+1..2030), and the
    switched share before k (for the moved / kept split)."""
    phi, sw = {}, {}
    for s in YEARS[:-1]:
        rows = cohort_rows(s)
        terms = [(row_terms(r, b_add, lscale, k_override), sh) for r, sh in rows]
        for t in YEARS:
            if t <= s:
                continue
            acc = np.zeros(N); acc_sw = np.zeros(N)
            for (b, k, mu, sg), sh in terms:
                f = switch_share(mu, sg, s, t)
                acc_sw += sh * b * f
                acc += sh * b * f * k
            phi[(s, t)] = acc; sw[(s, t)] = acc_sw
    return phi, sw

def base_dc(b_add=0.0, lscale=1.0, k_override=None):
    """Double count from the end-2025 base (absolute facility GW) by year, and switched GW before k."""
    out = {t: np.zeros(N) for t in YEARS}; outsw = {t: np.zeros(N) for t in YEARS}
    for r in B["cohort_2025_base"]["rows"]:
        np_ = tri(r["np"]); ob = tri(r["ob"])
        b, k, mu, sg = row_terms(r, b_add, lscale, k_override)
        for t in YEARS:
            f = switch_share(mu, sg, 2025, t)
            outsw[t] += np_ / ob * b * f
            out[t] += np_ / ob * b * f * k
    return out, outsw

phi, sw = phi_matrix()
bdc, bsw = base_dc()

# model-path loads (on the model's btm_np distribution, with the WS16 ob): for the double count in GW
zb = rng.standard_normal(N)
def two_piece(z, med, p10, p90):
    sl = math.log(med / p10) / 1.2816; sh = math.log(p90 / med) / 1.2816
    return med * np.exp(np.where(z < 0, z * sl, z * sh))
load = {y: two_piece(zb, *btm_np[i]) / ob_year[y] for i, y in enumerate(YEARS)}
load_v46 = {y: two_piece(zb, *btm_np[i]) / 1.5 for i, y in enumerate(YEARS)}
dc = {}; swgw = {}
for t in YEARS:
    acc = bdc[t].copy(); acc2 = bsw[t].copy()
    for s in YEARS:
        if (s, t) in phi:
            acc += load[s] * phi[(s, t)]; acc2 += load[s] * sw[(s, t)]
    dc[t] = acc; swgw[t] = acc2

def cases():
    res = {}
    for name, c in I["cases"].items():
        ph, _ = phi_matrix(b_add=c.get("b_add", 0.0), lscale=c.get("lag_scale", 1.0), k_override=c.get("k"))
        bd, _ = base_dc(b_add=c.get("b_add", 0.0), lscale=c.get("lag_scale", 1.0), k_override=c.get("k"))
        res[name] = {"phi": {f"{s}-{t}": [hround(float(np.percentile(v, 50)), 4), hround(float(np.percentile(v, 10)), 4),
                                          hround(float(np.percentile(v, 90)), 4)] for (s, t), v in ph.items()},
                     "base_dc": [[hround(float(np.percentile(bd[t], 50)), 3), hround(float(np.percentile(bd[t], 10)), 3),
                                  hround(float(np.percentile(bd[t], 90)), 3)] for t in YEARS],
                     "note": c["note"]}
        dcc = {}
        for t in YEARS:
            acc = bd[t].copy()
            for s in YEARS:
                if (s, t) in ph:
                    acc += load[s] * ph[(s, t)]
            dcc[t] = pct(acc, nd=2)
        res[name]["dc_gw_p10_p50_p90"] = {str(t): dcc[t] for t in YEARS}
    return res

CASES = cases()

# ---------- checks against anchors ----------
checks = {
    "hs_recips_vs_frontier": {"model_p10_p50_p90": pct(ob_tech["hs_recips"]), "anchor": "Frontier 2.3 GW / (1.4 GW IT x 1.4-1.5 peak PUE) = 1.10-1.17; full 2.58 GW permit 1.23-1.32 (Fs, SemiAnalysis)"},
    "ms_recips_vs_example1": {"model_p10_p50_p90": pct(ob_tech["ms_recips"]), "anchor": "26 x 11 MW engines for 200 MW all-in = 1.43 (Fs, SemiAnalysis)"},
    "aeros_vs_example2": {"model_p10_p50_p90": pct(ob_tech["aeros"]), "anchor": "9 x 30 MW for 200 MW = 1.35 at ISO; 10-11 aeros in hot climates = 1.5-1.65 (Fs, SemiAnalysis)"},
    "igts_vs_socrates": {"model_p10_p50_p90": pct(ob_tech["igts"]), "anchor": "Socrates South 306 MW for 200 MW = 1.53, Ohio (Fs, SemiAnalysis)"},
    "fuel_cells": {"model_p10_p50_p90": pct(ob_tech["fuel_cells"]), "anchor": "Bloom: ISO rating at average project-life output, -20 to 45 C, <2,000 m (F)"},
    "heavy_duty": {"model_p10_p50_p90": pct(ob_tech["heavy_duty"]), "anchor": "two plants, or smaller units, a battery or a grid tie as backup (Fs, SemiAnalysis)"},
    "fleet_vs_mix_check": {"model_2026_p10_p50_p90": pct(ob_year[2026]),
                           "anchor_range": [hround(I["mix_check"]["nameplate_per_it"] / x, 3) for x in I["mix_check"]["btm_peak_pue"][::-1]],
                           "note": I["mix_check"]["_note"]},
}

def r3(x):
    return [hround(float(v), 3) for v in x]

out = {
    "_about": "WS16 balance: on-site ob (nameplate / facility peak load at the site) by technology and year, and the bridge-to-grid double count, for gap model v4.7. Percentiles are [p10, p50, p90] unless a key says otherwise. Built by supply/bridge_to_grid/build_bridge.py.",
    "draws": N, "seed": I["seed"],
    "ob_by_tech_p10_p50_p90": {t: pct(ob_tech[t]) for t in TECH},
    "mix_by_year": {str(y): {k: hround(v, 3) for k, v in mix[y].items()} for y in YEARS},
    "ob_by_year_p10_p50_p90": {str(y): pct(ob_year[y]) for y in YEARS},
    "ob_v4_6": I["model_btm_np"]["ob_v4_6"],
    "onsite_load_gw": {str(y): {"v4_6_ob_1_5": pct(load_v46[y], nd=2), "ws16": pct(load[y], nd=2),
                                "delta_p50": hround(float(np.median(load[y] - load_v46[y])), 2)} for y in YEARS},
    "double_count_gw": {str(t): {"p10_p50_p90": pct(dc[t], nd=2), "switched_before_k": pct(swgw[t], nd=2),
                                 "from_2025_base": pct(bdc[t], nd=2)} for t in YEARS},
    "double_count_cum_2030_gw": pct(sum(dc[t] for t in YEARS), nd=2),
    "net_onsite_change_gw_p50": {str(y): hround(float(np.median(load[y] - load_v46[y] - dc[y])), 2) for y in YEARS},
    "bridge_share_by_cohort_p50": {},
    "phi_p50": {f"{s}-{t}": hround(float(np.median(v)), 4) for (s, t), v in phi.items()},
    "checks": checks,
    "cases": CASES,
    "gap_model_cases": {
        "_note": "ws16: ob per year as (p50, p10, p90), drawn with the model's Z['ob'] (one draw per run, all years); phi[s-t] = share of cohort-s on-site load (facility GW, after ob) double counted in year t, as (p50, p10, p90), drawn with one Z['dc'] per run; base_dc = double count from on-site load running at end-2025, GW by year (p50, p10, p90). The model subtracts the double count from the year's total power before the lag shift and the AI share.",
        "ws16": {
            "ob": [[hround(float(np.percentile(ob_year[y], 50)), 3), hround(float(np.percentile(ob_year[y], 10)), 3),
                    hround(float(np.percentile(ob_year[y], 90)), 3)] for y in YEARS],
            "phi": {f"{s}-{t}": [hround(float(np.percentile(v, 50)), 4), hround(float(np.percentile(v, 10)), 4),
                                 hround(float(np.percentile(v, 90)), 4)] for (s, t), v in phi.items()},
            "base_dc": [[hround(float(np.percentile(bdc[t], 50)), 3), hround(float(np.percentile(bdc[t], 10)), 3),
                         hround(float(np.percentile(bdc[t], 90)), 3)] for t in YEARS],
        },
        "bridge_fast": {"phi": CASES["bridge_fast"]["phi"], "base_dc": CASES["bridge_fast"]["base_dc"]},
        "bridge_slow": {"phi": CASES["bridge_slow"]["phi"], "base_dc": CASES["bridge_slow"]["base_dc"]},
        "all_bridges_move": {"phi": CASES["all_bridges_move"]["phi"], "base_dc": CASES["all_bridges_move"]["base_dc"]},
        "most_bridges": {"phi": CASES["most_bridges"]["phi"], "base_dc": CASES["most_bridges"]["base_dc"]},
    },
    "sources": {
        "semianalysis_onsite_gas": "https://newsletter.semianalysis.com/p/how-ai-labs-are-solving-the-power",
        "semianalysis_40gw": "https://newsletter.semianalysis.com/p/us-grid-constraints-towards-40gw",
        "utilitydive_conduit": "https://www.utilitydive.com/news/conduit-power-bridge-power-texas-data-center-engie/759759/",
        "utilitydive_epe_meta": "https://www.utilitydive.com/news/texas-puc-approves-el-paso-electrics-500m-gas-plant-to-serve-meta-data-ce/876401/",
        "tomshardware_xai_southaven": "https://www.tomshardware.com/tech-industry/big-tech/spacexai-says-it-will-remove-all-69-of-its-unpermitted-turbine-power-generators-but-expects-process-to-take-a-year-trailer-mounted-generators-to-be-replaced-by-1-2gw-power-plant",
        "ercot_batch_zero_audit": "https://www.ercot.com/files/docs/2026/12/10/Batch_Zero_Verification_and_Audit_Report_2026-12-10-.pdf",
        "pjm_board_letter_20260116": "https://www.pjm.com/-/media/DotCom/about-pjm/who-we-are/public-disclosures/2026/20260116-pjm-board-letter-re-results-of-the-cifp-process-large-load-additions.pdf",
        "pjm_2026_load_forecast_b9b": "gov/out/pjm_b9b.json (PJM 2026 Load Forecast, Table B-9b)",
        "epa_nsps_kkkka_fact_sheet": "https://www.epa.gov/system/files/documents/2026-01/final-rule_fact-sheet-nsps-stationary-combustion-turbines_0.pdf",
        "aep_ohio_fuel_cells": "https://www.aep.com/news/stories/view/10262/",
        "bloom_datasheet_2025": "https://www.bloomenergy.com/wp-content/uploads/bloom-energy-server-datasheet-2025.pdf",
        "cleanview_btm": "https://cleanview.co/reports/behind-the-meter-data-centers",
        "erock_bridge_to_grid": "https://www.latitudemedia.com/news/enchanted-rock-is-selling-utilities-on-flexible-data-center-connection/",
        "chevron_kilby": "https://worldoil.com/news/2026/6/22/chevron-signs-20-year-microsoft-power-deal-for-west-texas-ai-project/",
    },
}
for s in YEARS[:-1]:
    rows = cohort_rows(s)
    bsh = sum(sh * tri(r["b"], u=z_b) if isinstance(r["b"], list) else sh * r["b"] for r, sh in rows)
    out["bridge_share_by_cohort_p50"][str(s)] = hround(float(np.median(bsh)), 3)
json.dump(out, open(out_path, "w"), indent=1)

print("ob by tech p10/p50/p90:")
for t in TECH:
    print(f"  {t:<11}{pct(ob_tech[t])}")
print("fleet ob by year:", {y: pct(ob_year[y]) for y in YEARS})
print("mix:", {y: {k: hround(v, 2) for k, v in mix[y].items()} for y in YEARS})
print("on-site load v4.6 vs WS16 (p50):", {y: (hround(float(np.median(load_v46[y])), 2), hround(float(np.median(load[y])), 2)) for y in YEARS})
print("double count GW p10/p50/p90:", {t: pct(dc[t], nd=2) for t in YEARS})
print("switched before k p50:", {t: hround(float(np.median(swgw[t])), 2) for t in YEARS})
print("net on-site change p50:", out["net_onsite_change_gw_p50"])
print("bridge share by cohort p50:", out["bridge_share_by_cohort_p50"])
print("cum double count to 2030:", out["double_count_cum_2030_gw"])
for n, c in CASES.items():
    print("case", n, c["dc_gw_p10_p50_p90"])
print("checks:", json.dumps(checks)[:900])
