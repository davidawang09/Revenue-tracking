"""WS15: facility power per accelerator, product by product (Monte Carlo).

Usage: python3 -I build_facility_power.py INPUTS_JSON EPOCH_ROLLUP_JSON RACKS_INPUTS_JSON OUT_JSON

Inputs
  INPUTS_JSON        inputs/facility_power_inputs.json (rack power, outside-rack IT, peak PUE, owner mix, sources)
  EPOCH_ROLLUP_JSON  supply/accelerators/out/epoch_rollup.json (2026 chip GW by product, TDP basis)
  RACKS_INPUTS_JSON  supply/racks/inputs/racks_inputs.json (2027-2028 chip GW mix by product, WS2 plan p50)

Method
  The gap model turns chips into facility GW with a fixed 1.9 x chip TDP. Here, for each product p:
    m_p = r_p x o_p x PUE_p        (facility W per W of the chip TDP that the chip model counts)
    r_p   = in-rack kW per package (rack power / packages: CPUs, NICs, switch trays, fans, PSU losses) / TDP basis
    o_p   = IT outside the rack (scale-out network, storage, management) per W of in-rack IT
    PUE_p = design peak PUE at the sites that take p, blended by owner type (hyperscaler vs other)
  m_t = sum_p w_p,t x m_p with w = each year's chip-GW mix; the US mix tilts the global mix by each family's US
  share. f_t = m_t / 1.9 is the factor on the gap model's chip GW (model v4.6). 2029-2030 carry the 2028 mix.
  Copula: one shared factor for peak PUE (rho from the inputs) and one for in-rack overhead; IT outside the rack and
  the owner mix are shared across products; the same draws hold across years.
  Writes m and f by year, per-product kW per package, a bridge (rack and network at PUE 1.2, then PUE), family
  contributions, Epoch's two bases, site checks and the gap-model inputs.
"""
import json
import math
import sys

import numpy as np
import os as _os, sys as _sys  # noqa: E401  WP109: one rounding rule for every script
_sys.path.insert(0, _os.path.join(_os.path.dirname(_os.path.abspath(__file__)), "..", "..", "lib"))
from hround import hround  # noqa: E402  (lib/hround.py: round half-up on a tie, as the doc does)

inp_path, rollup_path, racks_path, out_path = sys.argv[1:5]
I = json.load(open(inp_path))
RU = json.load(open(rollup_path))
RK = json.load(open(racks_path))

YEARS = I["years"]
N = int(I["draws"])
BASIS = float(I["basis_multiplier"])
rng = np.random.default_rng(int(I["seed"]))
P = I["products"]


def ncdf(z):
    """Standard normal CDF (Abramowitz-Stegun 7.1.26, error < 2e-7)."""
    x = np.abs(z) / math.sqrt(2.0)
    t = 1.0 / (1.0 + 0.3275911 * x)
    y = 1.0 - (((((1.061405429 * t - 1.453152027) * t) + 1.421413741) * t - 0.284496736) * t + 0.254829592) * t * np.exp(-x * x)
    return np.clip(0.5 * (1.0 + np.sign(z) * y), 1e-12, 1 - 1e-12)


def tri_u(r, u):
    """Inverse CDF of a triangular (lo, mode, hi) at u."""
    lo, mode, hi = (float(v) for v in r)
    if hi <= lo:
        return np.full(u.shape, lo)
    c = (mode - lo) / (hi - lo)
    return np.where(u < c, lo + np.sqrt(u * (hi - lo) * (mode - lo)), hi - np.sqrt((1 - u) * (hi - lo) * (hi - mode)))


def mixz(common, rho):
    return rho * common + math.sqrt(1 - rho * rho) * rng.standard_normal(N)


def pct(x, nd=3):
    return [hround(float(v), nd) for v in np.percentile(x, [10, 50, 90])]


def model_triple(x, nd=4):
    p10, p50, p90 = np.percentile(x, [10, 50, 90])
    return [hround(float(p50), nd), hround(float(p10), nd), hround(float(p90), nd)]


def rank_corr(a, b):
    ra = np.argsort(np.argsort(a)); rb = np.argsort(np.argsort(b))
    rs = float(np.corrcoef(ra, rb)[0, 1])
    return hround(2 * math.sin(math.pi * rs / 6), 3)  # Spearman -> Pearson on normal scores


# --- 1. Chip-GW mix by year (TDP-basis shares) ----------------------------------------------------------------------
mix = {}
m26 = I["mix"]["2026"]
w = {}
for name, key in m26["map"].items():
    w[key] = w.get(key, 0.0) + float(RU["by_year_product"]["2026"][name]["chip_gw"])
w["other_2026"] = float(m26["other_2026_facility_gw"]) / BASIS
mix[2026] = w
for y in (2027, 2028):
    g = RK["gw_mix"][str(y)]
    mp = I["mix"]["2027"]["map"]
    mix[y] = {mp[k]: float(v) for k, v in g.items()}
mix[2029] = dict(mix[2028]); mix[2030] = dict(mix[2028])
for y in YEARS:
    s = sum(mix[y].values())
    mix[y] = {k: v / s for k, v in mix[y].items()}

FAMS = ("nvidia", "amd", "tpu", "trn", "other_asic")

# --- 2. Draws -------------------------------------------------------------------------------------------------------
# in-rack ratio r_p (shared factor + product spread)
zr = rng.standard_normal(N)
r = {}
for k, p in P.items():
    u = ncdf(mixz(zr, float(I["r_rho_common"])))
    if "pkg_kw" in p:
        r[k] = tri_u(p["pkg_kw"], u) * 1000.0 / float(p["tdp_basis_w"])
    else:
        r[k] = tri_u(p["r"], u)
# IT outside the rack (one draw shared by all products)
uo = ncdf(rng.standard_normal(N))
OR = I["outside_rack"]
o = {"gpu": tri_u(OR["gpu"], uo), "tpu": tri_u(OR["tpu"], uo)}
# design peak PUE by owner group (shared factor), the same draw in every year plus a drift
PU = I["pue_peak"]
zp = rng.standard_normal(N)
pue0 = {g: tri_u(PU[g]["tri"], ncdf(mixz(zp, float(PU["rho_common"])))) for g in ("google", "amazon", "hyper", "other")}


def pue(g, t):
    return pue0[g] + float(PU["drift"][g][t])


# owner mix (share at non-hyperscaler sites), one shared draw
uw = ncdf(rng.standard_normal(N))
OS = I["owner_other_share"]


def other_share(fam_or_key, y):
    if fam_or_key == "other_2026":
        return tri_u(OS["other_2026"], uw)
    yy = str(min(y, 2028))
    return tri_u(OS[fam_or_key][yy], uw)


# family weight spread (lognormal, kept across years) and US share by family
zf = {f: rng.standard_normal(N) for f in FAMS}
SIG = I["mix"]["family_weight_sigma"]
US = I["us_share_by_family"]
us_u = {k: ncdf(rng.standard_normal(N)) for k in US if not k.startswith("_")}
us = {k: tri_u(US[k], us_u[k]) for k in us_u}


def us_of(k):
    if k in us:
        return us[k]
    return us[P[k]["family"]]


def pue_of(k, t, y, mode="base"):
    """Blended design peak PUE for product k in year index t. mode: base | pue_1_2 | all_other."""
    fam = P[k]["family"]
    if mode == "pue_1_2":
        return np.full(N, 1.2)
    if fam == "tpu":
        return pue("google", t)
    if fam == "trn":
        return pue("amazon", t)
    if mode == "all_other":
        return pue("other", t)
    if fam in ("nvidia", "amd"):
        s = other_share(fam, y)
        return (1 - s) * pue("hyper", t) + s * pue("other", t)
    own = P[k].get("pue_owner", "mix")
    if own == "hyper":
        return pue("hyper", t)
    if own == "other":
        return pue("other", t)
    s = other_share("other_2026", y)
    return (1 - s) * pue("hyper", t) + s * pue("other", t)


def o_of(k):
    return o[OR["families"][P[k]["family"]]]


# --- 3. m and f by year ---------------------------------------------------------------------------------------------
res = {}
for t, y in enumerate(YEARS):
    sig = float(SIG.get(str(min(y, 2028)), SIG["2028"]))
    ff = {f: np.exp(sig * zf[f] - sig * sig / 2) for f in FAMS}
    keys = list(mix[y].keys())
    wg = np.array([mix[y][k] * ff[P[k]["family"]] for k in keys])           # global weights (unnormalized), N per row
    wu = np.array([mix[y][k] * ff[P[k]["family"]] * us_of(k) for k in keys])  # US weights
    wg /= wg.sum(axis=0); wu /= wu.sum(axis=0)
    mp = {}; mp12 = {}; mpo = {}; ro = {}
    for k in keys:
        ro[k] = r[k] * o_of(k)
        mp[k] = ro[k] * pue_of(k, t, y)
        mp12[k] = ro[k] * 1.2
        mpo[k] = ro[k] * pue_of(k, t, y, "all_other")
    M = np.array([mp[k] for k in keys]); M12 = np.array([mp12[k] for k in keys]); MO = np.array([mpo[k] for k in keys])
    RO = np.array([ro[k] for k in keys])
    m_us = (wu * M).sum(axis=0); m_gl = (wg * M).sum(axis=0)
    res[y] = dict(keys=keys, wu=wu, wg=wg, M=M, m_us=m_us, m_gl=m_gl, m_us_12=(wu * M12).sum(axis=0),
                  m_us_other=(wu * MO).sum(axis=0), ro_us=(wu * RO).sum(axis=0),
                  pue_us=(wu * M).sum(axis=0) / (wu * RO).sum(axis=0))

out = {
    "_about": I["_about"],
    "draws": N, "seed": int(I["seed"]), "basis_multiplier": BASIS,
    "mix_p50_weights": {str(y): {k: hround(v, 4) for k, v in sorted(mix[y].items(), key=lambda kv: -kv[1])} for y in YEARS[:3]},
    "by_year": {},
}
for y in YEARS:
    R = res[y]
    fam_contrib = {}
    for f in FAMS:
        idx = [i for i, k in enumerate(R["keys"]) if P[k]["family"] == f]
        if not idx:
            continue
        wsum = R["wu"][idx].sum(axis=0)
        msum = (R["wu"][idx] * R["M"][idx]).sum(axis=0)
        fam_contrib[f] = {"us_weight_p50": hround(float(np.median(wsum)), 3),
                          "m_p50": hround(float(np.median(msum / np.maximum(wsum, 1e-9))), 3),
                          "pull_vs_1_9_p50": hround(float(np.median(msum - BASIS * wsum)), 3)}
    out["by_year"][str(y)] = {
        "m_us": pct(R["m_us"]), "m_global": pct(R["m_gl"]),
        "f_us": pct(R["m_us"] / BASIS), "f_global": pct(R["m_gl"] / BASIS),
        "p_f_us_above_1": hround(float((R["m_us"] > BASIS).mean()), 3),
        "it_over_tdp_us": pct(R["ro_us"]), "peak_pue_us": pct(R["pue_us"]),
        "bridge_p50": {"basis": BASIS, "rack_and_network_at_pue_1_2": hround(float(np.median(R["m_us_12"])), 3),
                       "with_peak_pue": hround(float(np.median(R["m_us"])), 3)},
        "m_us_if_all_gpu_sites_at_other_pue": pct(R["m_us_other"]),
        "families": fam_contrib,
    }

# --- 4. Per-product facility kW per package (at the product's 2027 owner mix, or 2026 if not in 2027) -------------------
prod = {}
for k, p in P.items():
    y = 2027 if k in mix[2027] else 2026
    t = YEARS.index(y)
    tdp = float(p.get("tdp_basis_w", 1000.0))
    fac_kw = r[k] * tdp / 1000.0 * o_of(k) * pue_of(k, t, y)
    prod[k] = {"name": p["name"], "tdp_basis_w": tdp, "in_rack_kw_per_pkg": pct(r[k] * tdp / 1000.0, 2),
               "r_in_rack_over_tdp": pct(r[k], 3), "it_kw_per_pkg": pct(r[k] * tdp / 1000.0 * o_of(k), 2),
               "facility_kw_per_pkg": pct(fac_kw, 2), "m_facility_over_tdp": pct(r[k] * o_of(k) * pue_of(k, t, y), 3),
               "basis_1_9_kw_per_pkg": hround(BASIS * tdp / 1000.0, 2), "year_owner_mix": y, "label": p["label"]}
out["products"] = prod
out["components"] = {"outside_rack_gpu": pct(o["gpu"]), "outside_rack_tpu": pct(o["tpu"]),
                     "peak_pue_2026": {g: pct(pue0[g]) for g in pue0},
                     "nvidia_other_share_2027": pct(other_share("nvidia", 2027))}

# --- 5. Epoch's bases and the gap-model inputs ----------------------------------------------------------------------
EB = I["epoch_basis"]
epoch_site = float(EB["site_it_over_tdp"]) * float(EB["site_pue"])
out["epoch"] = {"flat_m": float(EB["flat"]), "flat_f": hround(float(EB["flat"]) / BASIS, 3),
                "site_m": hround(epoch_site, 3), "site_f": hround(epoch_site / BASIS, 3),
                "note": "Epoch's flat 2.5 x TDP and its site method (IT 1.74 x TDP, US peak PUE 1.282) applied to all chips."}
fus = [res[y]["m_us"] / BASIS for y in YEARS]
fgl = [res[y]["m_gl"] / BASIS for y in YEARS]
rho = [rank_corr(fus[0], fus[1]), rank_corr(fus[1], fus[2]), 1.0, 1.0]
out["gap_model_cases"] = {
    "_note": "f = facility W per W of chip TDP / 1.9, as (p50, p10, p90) per year 2026-2030 for gap model v4.6. f_us multiplies US chips and f_global global chips; rho_years = correlation of the f draws between consecutive years (normal scores); 2029-2030 carry 2028.",
    "fac_ws15": {"f_us": [model_triple(x) for x in fus], "f_global": [model_triple(x) for x in fgl], "rho_years": rho},
    "pue_1_2": {"f_us": [model_triple(res[y]["m_us_12"] / BASIS) for y in YEARS]},
    "all_gpu_sites_other_pue": {"f_us": [model_triple(res[y]["m_us_other"] / BASIS) for y in YEARS]},
    "global_mix_for_us": {"f_us": [model_triple(x) for x in fgl]},
    "epoch_flat": {"f_const": hround(float(EB["flat"]) / BASIS, 4)},
    "epoch_site": {"f_const": hround(epoch_site / BASIS, 4)},
    "prov_deep": {"prov": I["cases"]["prov_deep"]},
    "prov_1": {"prov": I["cases"]["prov_1"]},
}

# --- 6. Site checks -------------------------------------------------------------------------------------------------
checks = []
for s in I["site_checks"]:
    k = s["product"]; tdp = float(P[k].get("tdp_basis_w", 1000.0))
    it_mw = s["chips"] * r[k] * tdp / 1000.0 * o_of(k) / 1000.0
    rack_mw = s["chips"] * r[k] * tdp / 1000.0 / 1000.0
    pu = pue(s["owner"], 0) if s["owner"] in ("google", "amazon", "hyper", "other") else pue("other", 0)
    fac_mw = it_mw * pu
    row = {"site": s["site"], "chips": s["chips"], "disclosed_mw": s["mw"], "disclosed_basis": s["mw_basis"],
           "model_in_rack_mw": pct(rack_mw, 3 if s["chips"] < 1000 else 0), "model_it_mw": pct(it_mw, 3 if s["chips"] < 1000 else 0),
           "model_facility_mw": pct(fac_mw, 3 if s["chips"] < 1000 else 0),
           "basis_1_9_facility_mw": hround(s["chips"] * tdp * BASIS / 1e6, 3 if s["chips"] < 1000 else 0),
           "epoch_flat_facility_mw": hround(s["chips"] * tdp * float(EB["flat"]) / 1e6, 3 if s["chips"] < 1000 else 0),
           "note": s["note"]}
    if s.get("pue_site"):
        row["model_facility_mw_at_site_pue"] = pct(it_mw * float(s["pue_site"]), 3 if s["chips"] < 1000 else 0)
    if s["mw_basis"] == "IT":
        row["model_it_vs_disclosed_p50"] = hround(float(np.median(it_mw)) / s["mw"] - 1, 3)
    elif s["mw_basis"] == "rack":
        row["model_rack_vs_disclosed_p50"] = hround(float(np.median(rack_mw)) / s["mw"] - 1, 3)
    elif s["mw_basis"] == "cooling":
        row["model_it_vs_cooling_p50"] = hround(float(np.median(it_mw)) / s["mw"] - 1, 3)
    elif s["mw_basis"] == "facility":
        row["model_facility_vs_disclosed_p50"] = hround(float(np.median(fac_mw)) / s["mw"] - 1, 3)
        if s.get("pue_site"):
            row["model_facility_at_site_pue_vs_disclosed_p50"] = hround(float(np.median(it_mw)) * float(s["pue_site"]) / s["mw"] - 1, 3)
    else:
        row["model_facility_vs_floor_p50"] = hround(float(np.median(fac_mw)) / s["mw"] - 1, 3)
    checks.append(row)
out["site_checks"] = checks
out["prov_evidence"] = I["prov_evidence"]
out["sources"] = I["sources"]

with open(out_path, "w") as f:
    json.dump(out, f, indent=1)

print("year  m_us p10/50/90          f_us                  f_global              P(f_us>1)  IT/TDP   peak PUE  bridge(1.9 -> PUE1.2 -> peak)")
for y in YEARS:
    b = out["by_year"][str(y)]
    print(y, b["m_us"], b["f_us"], b["f_global"], b["p_f_us_above_1"], b["it_over_tdp_us"][1], b["peak_pue_us"][1],
          b["bridge_p50"]["rack_and_network_at_pue_1_2"], b["bridge_p50"]["with_peak_pue"])
for y in YEARS[:3]:
    print(y, "families", out["by_year"][str(y)]["families"])
print("rho_years", rho, "| Epoch flat f", out["epoch"]["flat_f"], "site f", out["epoch"]["site_f"])
for k, v in prod.items():
    print(f"  {k:11s} in-rack {v['in_rack_kw_per_pkg']} kW  r {v['r_in_rack_over_tdp']}  facility {v['facility_kw_per_pkg']} kW  m {v['m_facility_over_tdp']}  (1.9 basis {v['basis_1_9_kw_per_pkg']})")
for c in checks:
    print(" ", {k: v for k, v in c.items() if k != "note"})
