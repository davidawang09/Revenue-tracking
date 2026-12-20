"""WS12: US share of global AI chips, 2026-2030 (2026-12-12).

Question: what share of the world's new AI chips (our scope: all vendors except Huawei and Cambricon, facility-GW
basis) lands in the US each year? Gap model v4.3 uses 0.75 / 0.72 / 0.69 / 0.67 / 0.65 (p50, 2026-2030), an estimate
with no direct measure behind it.

Method (per Monte Carlo draw; inputs with sources in supply/us_share/inputs/us_share_inputs.json):
  2026 anchor  Epoch AI chip imports (customs data, 16 destinations, net of re-exports): US share of chip power in
               2026 H1, world less China domestic production = 0.786 (extract_epoch_imports.py). Measurement sd 1.5
               points. H2 2026 (61% of the year's chips) sits 0-4 points lower (Gulf, Korea, Europe sites start).
               Less chips kept in Taiwan and undeclared non-US arrivals, which customs data cannot see.
  2027-2028    Buyer model: WS4c chip GW by buyer (money_balance.json, medians, lognormal mix noise) x each buyer's
               US share. One factor scales every buyer's non-US part so that the 2026 buyer mix equals the 2026
               anchor. Then (a) the mix moves to the buyers that grow fastest, (b) each buyer moves some GW abroad
               (named projects), and (c) an ex-US acceleration takes extra points from all buyers (SemiAnalysis:
               ex-US build-out sharply accelerating in 2027, gaining a lot of share in 2028).
  2029-2030    2028 less 0.5-3.5 points a year (WS12 extension; kept as gap_model_cases.us_share_ws12).
  Cases        china_reopens (China buys H200/B30A-class chips at scale), ex_us_surge (top of the ex-US range).

WS22 (2026-12-13): 2029-2030 replaced by two lenses, run after all WS12 draws (same seed, so WS12 outputs do not
change). Inputs: us_share_inputs.json "ws22_2029_2030".
  Buyer lens   WS21 money GW by buyer for 2029-2030 (money_balance.json money_gw_by_buyer_p50), lognormal mix noise
               (sd 0.15, AR(1) 0.7 from each buyer's 2028 draw). Each buyer's US share = its 2028 share less named
               moves abroad (m2029, m2030 cumulative), then a net ex-US term in signed points: sovereign and inference
               abroad (+), US backlash after the midterms (+), BIS remote-access rule and the China halt (-), Gulf
               security (-), pull of idle US power (-). Checks: 10-K long-lived assets (US share of the FY25-FY26
               increase 62-92%), Synergy, Epoch chip-import flows (US 78.6% in 2026 H1).
  Region lens  nonUS/US ratio from each draw's 2028, moved each year by the JLL 2026 regional growth (AMER 17%, APAC
               12%, EMEA 10% a year to 2030; US 90% of AMER; China part of APAC taken out) and a +/- error term.
  Base         0.5 x buyer lens + 0.5 x region lens, per draw.
  Cases        ex_us_surge (2029-2030 only), policy_tight, china_reopens, ledger_lens (outside view: 12-region AI
               capacity ledger scaled from 2026), plus a tornado on the 2030 p50.

Draws are two-piece normal on (p10, p50, p90); points are clipped at zero and shares to [0, 1].
Usage: python3 -I supply/us_share/build_us_share.py supply/us_share/inputs/us_share_inputs.json \
           supply/us_share/inputs/epoch_imports_extract.json supply/us_share/out/us_share_balance.json
Reads: supply/money/out/money_balance.json (WS4c buyer GW), model/results/chip_inputs_v4.json (global chips).
"""
import json
import os
import sys

import numpy as np
import os as _os, sys as _sys  # noqa: E401  WP109: one rounding rule for every script
_sys.path.insert(0, _os.path.join(_os.path.dirname(_os.path.abspath(__file__)), "..", "..", "lib"))
from hround import hround  # noqa: E402  (lib/hround.py: round half-up on a tie, as the doc does)

inp_path, ext_path, out_path = sys.argv[1:4]
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, "..", "..")
P = json.load(open(inp_path))
EXT = json.load(open(ext_path))
MONEY = json.load(open(os.path.join(ROOT, "supply", "money", "out", "money_balance.json")))
CI = json.load(open(os.path.join(ROOT, "model", "results", "chip_inputs_v4.json")))

N = int(P["draws"])
rng = np.random.default_rng(int(P["seed"]))
Z90 = 1.2816
YRS = ["2026", "2027", "2028"]


def tp(z, lo, med, hi):
    """Two-piece normal (linear) from (p10, p50, p90)."""
    return med + np.where(z < 0, z * (med - lo) / Z90, z * (hi - med) / Z90)


def pts(z, trip):
    return np.clip(tp(z, *trip), 0, None) / 100.0


def q(x, nd=3):
    p10, p50, p90 = np.percentile(x, [10, 50, 90])
    return [hround(float(p10), nd), hround(float(p50), nd), hround(float(p90), nd)]


# ---------------- 2026 anchor ----------------
A = P["anchor_2026"]
m = EXT["by_period"][A["measured_h1_key"]]["us_share_power_ex_china_domestic"] + A["measurement_sd"] * rng.standard_normal(N)
h2 = pts(rng.standard_normal(N), A["h2_shift_pts"])
tw = pts(rng.standard_normal(N), A["taiwan_retained_pts"])
ud = pts(rng.standard_normal(N), A["undeclared_pts"])
w1 = A["h1_weight_of_year"]
s26 = np.clip(w1 * m + (1 - w1) * (m - h2) - tw - ud, 0, 1)

# ---------------- buyer model ----------------
B = {k: v for k, v in P["buyers"].items() if not k.startswith("_") and isinstance(v, dict)}
names = list(B)
gw_p50 = MONEY["money_gw_by_buyer_p50"]
sd = P["buyers"]["mix_sd"]
gw = {}
for b in names:
    z = np.empty((N, 3))
    z[:, 0] = rng.standard_normal(N)
    for t in (1, 2):
        z[:, t] = 0.7 * z[:, t - 1] + np.sqrt(1 - 0.49) * rng.standard_normal(N)
    gw[b] = np.stack([gw_p50[y][b] * np.exp(sd * z[:, t] - sd * sd / 2) for t, y in enumerate(YRS)], axis=1)
tot = sum(gw[b] for b in names)
w = {b: gw[b] / tot for b in names}
s0, mv27, mv28 = {}, {}, {}
for b in names:
    s0[b] = np.clip(tp(rng.standard_normal(N), *B[b]["us_2026"]), 0, 1)
    zm = rng.standard_normal(N)                      # one draw for both years: a buyer that moves more in 2027 moves more in 2028
    mv27[b], mv28[b] = pts(zm, B[b]["move_2027"]), pts(zm, B[b]["move_2028"])
us_buyers = [b for b in names if B[b]["us_2026"][1] > 0]  # China (US chips) stays non-US
W26 = sum(w[b][:, 0] for b in us_buyers)
U26 = sum(w[b][:, 0] * (1 - s0[b]) for b in us_buyers)
mix26 = sum(w[b][:, 0] * s0[b] for b in us_buyers)  # buyer mix before calibration
k = np.clip((W26 - s26) / U26, 0.2, 3.0)            # scales every buyer's non-US part so the 2026 mix = the anchor
zA = rng.standard_normal(N)
acc = {"2027": pts(zA, P["ex_us_acceleration_pts"]["2027"]), "2028": pts(zA, P["ex_us_acceleration_pts"]["2028"])}


def share(t, moves=True, accel=True, china_gw=None):
    mv = {1: mv27, 2: mv28}.get(t)
    tot_t = tot[:, t] + (china_gw if china_gw is not None else 0)
    s = 0
    for b in us_buyers:
        sb = 1 - k * (1 - s0[b] + (mv[b] if (moves and mv) else 0))
        s = s + gw[b][:, t] / tot_t * np.clip(sb, 0, 1)
    if accel and t > 0:
        s = s - acc[YRS[t]] * sum(gw[b][:, t] for b in us_buyers) / tot_t
    return np.clip(s, 0, 1)


S = {y: share(t) for t, y in enumerate(YRS)}
S_mix = {y: share(t, moves=False, accel=False) for t, y in enumerate(YRS)}
S_mv = {y: share(t, moves=True, accel=False) for t, y in enumerate(YRS)}
zl = rng.standard_normal((N, 2))
l29 = pts(zl[:, 0], P["later_years_pts_per_year"])
l30 = pts(0.7 * zl[:, 0] + np.sqrt(0.51) * zl[:, 1], P["later_years_pts_per_year"])
S["2029"] = np.clip(S["2028"] - l29, 0, 1)
S["2030"] = np.clip(S["2029"] - l30, 0, 1)

# ---------------- cases ----------------
C = P["cases"]
cz = rng.standard_normal(N)
china = {y: np.clip(tp(cz, *C["china_reopens"]["china_gw"][y]), 0, None) for y in ("2027", "2028")}
S_cn = {"2026": S["2026"], "2027": share(1, china_gw=china["2027"]), "2028": share(2, china_gw=china["2028"])}
S_cn["2029"] = np.clip(S_cn["2028"] - l29, 0, 1)
S_cn["2030"] = np.clip(S_cn["2029"] - l30, 0, 1)
S_sg = {y: (np.clip(S[y] - C["ex_us_surge"]["extra_pts"].get(y, 0) / 100, 0, 1)) for y in S}

# global chips (chip model medians) to show the GW behind each share
G = {"2026": CI["chip26"][0], "2027": CI["chip27"][0], "2028": CI["chip28"][0]}
YALL = ["2026", "2027", "2028", "2029", "2030"]


def triple(x):
    p10, p50, p90 = np.percentile(x, [10, 50, 90])
    return [hround(float(p50), 3), hround(float(p10), 3), hround(float(p90), 3)]


old = P["model_v4_3_us_share"]
out = {
    "_about": "WS12 (2026-12-12): US share of global AI chips (all vendors except Huawei and Cambricon), facility-GW "
              "basis. p10 / p50 / p90 lists unless noted. 2026 anchored to Epoch AI chip imports (customs data), "
              "2027-2028 from the WS4c buyer mix with moves abroad and an ex-US acceleration, 2029-2030 extended.",
    "draws": N, "seed": int(P["seed"]),
    "measured": {k: EXT["by_period"][k] for k in ("2024", "2025", "2025H2", "2026H1")},
    "top_destinations_2026H1": EXT["top_destinations_2026H1_power_ex_china_domestic"],
    "anchor_2026": {"measured_h1": EXT["by_period"]["2026H1"]["us_share_power_ex_china_domestic"],
                    "h2_shift_pts": q(h2 * 100, 2), "taiwan_pts": q(tw * 100, 2), "undeclared_pts": q(ud * 100, 2),
                    "us_share_2026": q(s26)},
    "buyer_model": {
        "mix_2026_before_calibration": q(mix26),
        "nonus_scale_factor_k": q(k),
        "us_share_mix_only": {y: q(S_mix[y]) for y in YRS},
        "us_share_mix_and_moves": {y: q(S_mv[y]) for y in YRS},
        "ex_us_acceleration_pts": {y: q(acc[y] * 100, 2) for y in ("2027", "2028")},
        "effects_p50_pts_vs_2026": {y: {"mix": hround(float(np.median(S_mix[y] - S["2026"])) * 100, 2),
                                         "moves": hround(float(np.median(S_mv[y] - S_mix[y])) * 100, 2),
                                         "acceleration": hround(float(np.median(S[y] - S_mv[y])) * 100, 2)}
                                    for y in ("2027", "2028")},
        "buyers_p50": {b: {"gw_p50": [gw_p50[y][b] for y in YRS],
                           "weight_p50": [hround(float(np.median(w[b][:, t])), 3) for t in range(3)],
                           "us_share_2026_calibrated_p50": hround(float(np.median(np.clip(1 - k * (1 - s0[b]), 0, 1))), 3)
                           if b in us_buyers else 0.0}
                       for b in names},
    },
    "us_share": {y: q(S[y]) for y in YALL},
    "p_below_v4_3_p50": {y: hround(float((S[y] < old[i][0]).mean()), 3) for i, y in enumerate(YALL)},
    "cases": {"china_reopens": {"china_gw": {y: q(china[y], 2) for y in china}, "us_share": {y: q(S_cn[y]) for y in YALL}},
              "ex_us_surge": {"us_share": {y: q(S_sg[y]) for y in YALL}}},
    "non_us_gw_at_chip_model_p50": {y: hround(G[y] * (1 - float(np.median(S[y]))), 2) for y in ("2026", "2027", "2028")},
    "gap_model_cases": {
        "_note": "us_share (p50, p10, p90) per year 2026-2030 for gap model v4.4. us_share_v4_3 = the v4.3 path.",
        "us_share_ws12": [triple(S[y]) for y in YALL],
        "us_share_china_reopens": [triple(S_cn[y]) for y in YALL],
        "us_share_ex_us_surge": [triple(S_sg[y]) for y in YALL],
        "us_share_v4_3": old,
    },
}
# ---------------- WS22 (2026-12-13): 2029-2030 by buyer and by region ----------------
# Drawn after every WS12 draw (common random numbers), so 2026-2028 and the WS12 outputs do not change.
W22 = P["ws22_2029_2030"]
GW21 = MONEY["ws21_2029_2030"]["money_gw_by_buyer_p50"]
MONEY21_P50 = {y: MONEY["ws21_2029_2030"]["money_gw_p10_p50_p90"][y][1] for y in ("2029", "2030")}
Y22 = ("2029", "2030")
rmix = W22["rho_mix"]
gw2 = {}
for b in names:
    z28 = (np.log(gw[b][:, 2] / gw_p50["2028"][b]) + sd * sd / 2) / sd   # each buyer's 2028 mix noise
    z29 = rmix * z28 + np.sqrt(1 - rmix ** 2) * rng.standard_normal(N)
    z30 = rmix * z29 + np.sqrt(1 - rmix ** 2) * rng.standard_normal(N)
    gw2[b] = np.stack([GW21["2029"][b] * np.exp(sd * z29 - sd * sd / 2),
                       GW21["2030"][b] * np.exp(sd * z30 - sd * sd / 2)], axis=1)
tot2 = sum(gw2[b] for b in names)
usgw2 = sum(gw2[b] for b in us_buyers)
MV = W22["moves"]
zmv = {b: rng.standard_normal(N) for b in us_buyers}             # one draw per buyer for both years
NX = W22["net_ex_us"]
rx = NX["rho_years"]
zcomp = {}
for c in NX["components"]:
    za = rng.standard_normal(N)
    zcomp[c] = (za, rx * za + np.sqrt(1 - rx ** 2) * rng.standard_normal(N))
RL = W22["region_lens"]
zc = rng.standard_normal(N)
ze = rng.standard_normal(N)
ze2 = RL["rho_years"] * ze + np.sqrt(1 - RL["rho_years"] ** 2) * rng.standard_normal(N)
zchina22 = rng.standard_normal(N)
LG = {r: v for r, v in W22["ledger"].items() if not r.startswith("_")}
zled = {}
for r in LG:
    a = rng.standard_normal(N)
    zled[r] = (a, 0.5 * a + np.sqrt(0.75) * rng.standard_normal(N))
Z1 = np.full(N, 1.2816)


def moves22(fix=None):
    """Per-buyer moves after 2028 (fractions): m29, m30 (cumulative). fix = None, 'p10' or 'p90'."""
    m29, m30 = {}, {}
    for b in us_buyers:
        z = zmv[b] if fix is None else (-Z1 if fix == "p10" else Z1)
        m29[b], m30[b] = pts(z, MV[b]["m2029"]), pts(z, MV[b]["m2030"])
    return m29, m30


def net22(fix=None):
    """Net ex-US term (fractions, signed): 2029 and cumulative 2030, plus each component. fix = {component: 'p10'|'p90'}."""
    n29, n30, parts = np.zeros(N), np.zeros(N), {}
    for c, v in NX["components"].items():
        za, zb = zcomp[c]
        f = (fix or {}).get(c)
        if f is not None:
            za = zb = (-Z1 if f == "p10" else Z1)
        a29, a30 = v["sign"] * pts(za, v["pts"]), v["sign"] * pts(zb, v["pts"])
        parts[c] = (a29, a29 + a30)
        n29, n30 = n29 + a29, n30 + a29 + a30
    return n29, n30, parts


def buyer_lens(m=None, net=None, china=None):
    m29, m30 = m if m is not None else moves22()
    n29, n30 = (net if net is not None else net22()[:2])
    out_s = {}
    for t, y in enumerate(Y22):
        T = tot2[:, t] + (china[y] if china is not None else 0)
        s = 0
        for b in us_buyers:
            mb = m29[b] if t == 0 else m30[b]
            s = s + gw2[b][:, t] / T * np.clip(1 - k * (1 - s0[b] + mv28[b] + mb), 0, 1)
        s = s - (acc["2028"] + (n29 if t == 0 else n30)) * usgw2[:, t] / T
        out_s[y] = np.clip(s, 0, 1)
    return out_s


cshare = np.clip(tp(zc, *RL["china_share_of_apac_adds"]), 0, 1)


def _adds(r, y):
    g = RL["cagr_2025_2030"][r]
    return RL["base_2025_gw"][r] * ((1 + g) ** (y - 2025) - (1 + g) ** (y - 2026))


def _flows(y, cs):
    ua = RL["us_share_of_amer"]
    return ua * _adds("AMER", y), (1 - ua) * _adds("AMER", y) + _adds("EMEA", y) + (1 - cs) * _adds("APAC", y)


JLL_MULT = {}
for y in (2029, 2030):
    u1, n1 = _flows(y, cshare)
    u0, n0 = _flows(y - 1, cshare)
    JLL_MULT[str(y)] = (n1 / n0) / (u1 / u0)


def region_lens(fix=None, china=None):
    e1 = ze if fix is None else (-Z1 if fix == "p10" else Z1)
    e2 = ze2 if fix is None else e1
    x29, x30 = tp(e1, *RL["extra_pts_per_year"]) / 100, tp(e2, *RL["extra_pts_per_year"]) / 100
    r28 = (1 - S["2028"]) / np.clip(S["2028"], 1e-6, 1)
    r29 = r28 * JLL_MULT["2029"] * (1 + x29)
    r30 = r29 * JLL_MULT["2030"] * (1 + x30)
    o = {"2029": 1 / (1 + r29), "2030": 1 / (1 + r30)}
    if china is not None:   # China's US-chip purchases are extra non-US flows on top of the buyer total
        o = {y: o[y] * tot2[:, t] / (tot2[:, t] + china[y]) for t, y in enumerate(Y22)}
    return o


WB = W22["blend_weight_buyer"]


def blend(sb, sr):
    return {y: WB * sb[y] + (1 - WB) * sr[y] for y in Y22}


SB22 = buyer_lens()
SR22 = region_lens()
S22 = blend(SB22, SR22)

# effects in the buyer lens, P50 points vs WS12's 2028 share
_m0 = {b: np.zeros(N) for b in us_buyers}
_n0 = (np.zeros(N), np.zeros(N))
_mix = buyer_lens(m=(_m0, _m0), net=_n0)
_mov = buyer_lens(net=_n0)
eff22 = {y: {"mix": hround(float(np.median(_mix[y] - S["2028"])) * 100, 2),
             "moves": hround(float(np.median(_mov[y] - _mix[y])) * 100, 2),
             "net_ex_us": hround(float(np.median(SB22[y] - _mov[y])) * 100, 2)} for y in Y22}
_n29, _n30, _parts = net22()
comp_p50 = {c: {"2029": hround(float(np.median(v[0])) * 100, 2), "2030_cum": hround(float(np.median(v[1])) * 100, 2)}
            for c, v in _parts.items()}

# cases
fx_surge = {c: ("p90" if v["sign"] > 0 else "p10") for c, v in NX["components"].items()}
fx_tight = {c: ("p10" if v["sign"] > 0 else "p90") for c, v in NX["components"].items()}
S22_surge = blend(buyer_lens(m=moves22("p90"), net=net22(fx_surge)[:2]), region_lens("p90"))
S22_tight = blend(buyer_lens(m=moves22("p10"), net=net22(fx_tight)[:2]), region_lens("p10"))
CG = W22["cases"]["china_reopens_gw"]
china22 = {y: np.clip(tp(zchina22, *CG[y]), 0, None) for y in Y22}
S22_cn = blend(buyer_lens(china=china22), region_lens(china=china22))

# tornado on the 2030 base P50
base30 = float(np.median(S22["2030"]))
torn = []
for lab, lo_fn, hi_fn in [
    ("Moves abroad by buyer (p10 / p90)", lambda: blend(buyer_lens(m=moves22("p10")), SR22), lambda: blend(buyer_lens(m=moves22("p90")), SR22)),
] + [(f"Net term: {c} (p10 / p90)",
      (lambda c=c: blend(buyer_lens(net=net22({c: "p10"})[:2]), SR22)),
      (lambda c=c: blend(buyer_lens(net=net22({c: "p90"})[:2]), SR22))) for c in NX["components"]] + [
    ("Region lens: extra AI term e (p10 / p90)", lambda: blend(SB22, region_lens("p10")), lambda: blend(SB22, region_lens("p90"))),
]:
    lo, hi = float(np.median(lo_fn()["2030"])), float(np.median(hi_fn()["2030"]))
    torn.append({"input": lab, "us_share_2030_at_p10": hround(lo, 4), "us_share_2030_at_p90": hround(hi, 4),
                 "swing_pts": hround(abs(hi - lo) * 100, 2)})
torn.sort(key=lambda r: -r["swing_pts"])

# ledger lens (outside view): non-US chips grow with the ledger of non-US AI capacity from the 2026 WS12 split
L26, L30, led_p50 = 0, 0, {}
for r, v in LG.items():
    a26 = np.clip(tp(zled[r][0], *v["2026"]), 0, None)
    a30 = np.clip(tp(zled[r][1], *v["2030"]), 0, None)
    L26, L30 = L26 + a26, L30 + a30
    led_p50[r] = {"2026": v["2026"][1], "2030": v["2030"][1]}
nonus26 = CI["chip26"][0] * (1 - S["2026"])
L29 = L26 + 0.75 * (L30 - L26)
SL22 = {"2029": np.clip(1 - nonus26 * L29 / L26 / MONEY21_P50["2029"], 0, 1),
        "2030": np.clip(1 - nonus26 * L30 / L26 / MONEY21_P50["2030"], 0, 1)}

ws22_out = {
    "_about": "WS22 (2026-12-13): US share of global AI chips in 2029-2030 = mean of a buyer lens (WS21 GW by buyer x each "
              "buyer's US share, less a net ex-US term) and a region lens (JLL regional supply growth applied to the "
              "WS12 2028 split). Both start from each WS12 2028 draw; 2026-2028 do not change. p10 / p50 / p90 lists.",
    "us_share": {y: q(S22[y]) for y in Y22},
    "buyer_lens": {y: q(SB22[y]) for y in Y22},
    "region_lens": {y: q(SR22[y]) for y in Y22},
    "ws12_extension": {y: q(S[y]) for y in Y22},
    "ws12_2028": q(S["2028"]),
    "jll_flow_ratio_multiplier_p50": {y: hround(float(np.median(JLL_MULT[y])), 4) for y in Y22},
    "effects_buyer_lens_p50_pts_vs_2028": eff22,
    "net_ex_us_components_p50_pts": comp_p50,
    "net_ex_us_total_p50_pts": {"2029": hround(float(np.median(_n29)) * 100, 2), "2030_cum": hround(float(np.median(_n30)) * 100, 2)},
    "tornado_2030_p50": {"base_p50": hround(base30, 4), "rows": torn},
    "buyer_gw_p50": {y: {b: GW21[y][b] for b in names} for y in Y22},
    "non_us_gw_at_money_p50": {
        lab: {y: hround(MONEY21_P50[y] * (1 - float(np.median(x[y]))), 2) for y in Y22}
        for lab, x in (("ws22", S22), ("buyer_lens", SB22), ("region_lens", SR22), ("ws12_extension", S))},
    "money_gw_p50": MONEY21_P50,
    "ledger": {"by_region_p50_gw": led_p50, "total_2026": q(L26, 2), "total_2030": q(L30, 2),
               "ratio_2030_2026": q(L30 / L26, 2), "non_us_chips_2026_gw": q(nonus26, 2),
               "us_share_ledger_lens": {y: q(SL22[y]) for y in Y22}},
    "cases": {"ex_us_surge": {y: q(S22_surge[y]) for y in Y22}, "policy_tight": {y: q(S22_tight[y]) for y in Y22},
              "china_reopens": {"china_gw": {y: q(china22[y], 2) for y in Y22}, "us_share": {y: q(S22_cn[y]) for y in Y22}},
              "ledger_lens": {y: q(SL22[y]) for y in Y22}},
    "p_above_ws12_extension_p50": {y: hround(float((S22[y] > np.median(S[y])).mean()), 3) for y in Y22},
    "outside_views": W22["outside_views"],
}
out["ws22_2029_2030"] = ws22_out
out["_about"] = out["_about"] + " WS22 (2026-12-13) builds 2029-2030 by buyer and by region (ws22_2029_2030; gap_model_cases us_share_ws22)."
_w12 = [triple(S[y]) for y in ("2026", "2027", "2028")]
_cn12 = [triple(S_cn[y]) for y in ("2026", "2027", "2028")]
out["gap_model_cases"]["_note_ws22"] = ("us_share_ws22* = WS12 for 2026-2028 + WS22 for 2029-2030 (gap model v4.11). "
                                        "us_share_ws12 keeps WS12's 2029-2030 extension (v4.10).")
out["gap_model_cases"]["us_share_ws22"] = _w12 + [triple(S22[y]) for y in Y22]
out["gap_model_cases"]["us_share_ws22_buyer_lens"] = _w12 + [triple(SB22[y]) for y in Y22]
out["gap_model_cases"]["us_share_ws22_region_lens"] = _w12 + [triple(SR22[y]) for y in Y22]
out["gap_model_cases"]["us_share_ws22_ex_us_surge"] = _w12 + [triple(S22_surge[y]) for y in Y22]   # surge in 2029-2030 only
out["gap_model_cases"]["us_share_ws22_policy_tight"] = _w12 + [triple(S22_tight[y]) for y in Y22]
out["gap_model_cases"]["us_share_ws22_china_reopens"] = _cn12 + [triple(S22_cn[y]) for y in Y22]
out["gap_model_cases"]["us_share_ws22_ledger_lens"] = _w12 + [triple(SL22[y]) for y in Y22]

json.dump(out, open(out_path, "w"), indent=1)
print("anchor 2026:", out["anchor_2026"])
print("buyer mix 2026 before calibration:", out["buyer_model"]["mix_2026_before_calibration"], "k:", out["buyer_model"]["nonus_scale_factor_k"])
print("effects vs 2026 (pts):", out["buyer_model"]["effects_p50_pts_vs_2026"])
for y in YALL:
    print(y, "WS12", out["us_share"][y], "| v4.3", old[YALL.index(y)], "| P(below v4.3 p50)", out["p_below_v4_3_p50"][y],
          "| china_reopens", out["cases"]["china_reopens"]["us_share"][y], "| ex_us_surge", out["cases"]["ex_us_surge"]["us_share"][y])
print("non-US GW at chip-model p50:", out["non_us_gw_at_chip_model_p50"])
for b, v in out["buyer_model"]["buyers_p50"].items():
    print(f"  {b:28s} GW {v['gw_p50']} weight {v['weight_p50']} US 2026 (calibrated) {v['us_share_2026_calibrated_p50']}")
ws = out["ws22_2029_2030"]
print("WS22 2029-2030 US share (p10, p50, p90):", ws["us_share"], "| buyer", ws["buyer_lens"], "| region", ws["region_lens"])
print("  WS12 extension:", ws["ws12_extension"], "| 2028:", ws["ws12_2028"], "| JLL multiplier:", ws["jll_flow_ratio_multiplier_p50"])
print("  effects (buyer lens, pts vs 2028):", ws["effects_buyer_lens_p50_pts_vs_2028"])
print("  net components p50 pts:", ws["net_ex_us_components_p50_pts"], "total", ws["net_ex_us_total_p50_pts"])
print("  non-US GW at money p50:", ws["non_us_gw_at_money_p50"])
print("  ledger:", ws["ledger"]["total_2026"], ws["ledger"]["total_2030"], ws["ledger"]["ratio_2030_2026"], ws["ledger"]["us_share_ledger_lens"])
print("  cases:", {k: (v["us_share"] if "us_share" in v else v) for k, v in ws["cases"].items()})
for r in ws["tornado_2030_p50"]["rows"]:
    print("  tornado", r)
