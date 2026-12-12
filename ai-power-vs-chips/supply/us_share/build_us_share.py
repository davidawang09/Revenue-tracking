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
  2029-2030    2028 less 0.5-3.5 points a year.
  Cases        china_reopens (China buys H200/B30A-class chips at scale), ex_us_surge (top of the ex-US range).

Draws are two-piece normal on (p10, p50, p90); points are clipped at zero and shares to [0, 1].
Usage: python3 -I supply/us_share/build_us_share.py supply/us_share/inputs/us_share_inputs.json \
           supply/us_share/inputs/epoch_imports_extract.json supply/us_share/out/us_share_balance.json
Reads: supply/money/out/money_balance.json (WS4c buyer GW), model/results/chip_inputs_v4.json (global chips).
"""
import json
import os
import sys

import numpy as np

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
    return [round(float(p10), nd), round(float(p50), nd), round(float(p90), nd)]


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
    return [round(float(p50), 3), round(float(p10), 3), round(float(p90), 3)]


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
        "effects_p50_pts_vs_2026": {y: {"mix": round(float(np.median(S_mix[y] - S["2026"])) * 100, 2),
                                         "moves": round(float(np.median(S_mv[y] - S_mix[y])) * 100, 2),
                                         "acceleration": round(float(np.median(S[y] - S_mv[y])) * 100, 2)}
                                    for y in ("2027", "2028")},
        "buyers_p50": {b: {"gw_p50": [gw_p50[y][b] for y in YRS],
                           "weight_p50": [round(float(np.median(w[b][:, t])), 3) for t in range(3)],
                           "us_share_2026_calibrated_p50": round(float(np.median(np.clip(1 - k * (1 - s0[b]), 0, 1))), 3)
                           if b in us_buyers else 0.0}
                       for b in names},
    },
    "us_share": {y: q(S[y]) for y in YALL},
    "p_below_v4_3_p50": {y: round(float((S[y] < old[i][0]).mean()), 3) for i, y in enumerate(YALL)},
    "cases": {"china_reopens": {"china_gw": {y: q(china[y], 2) for y in china}, "us_share": {y: q(S_cn[y]) for y in YALL}},
              "ex_us_surge": {"us_share": {y: q(S_sg[y]) for y in YALL}}},
    "non_us_gw_at_chip_model_p50": {y: round(G[y] * (1 - float(np.median(S[y]))), 2) for y in ("2026", "2027", "2028")},
    "gap_model_cases": {
        "_note": "us_share (p50, p10, p90) per year 2026-2030 for gap model v4.4. us_share_v4_3 = the v4.3 path.",
        "us_share_ws12": [triple(S[y]) for y in YALL],
        "us_share_china_reopens": [triple(S_cn[y]) for y in YALL],
        "us_share_ex_us_surge": [triple(S_sg[y]) for y in YALL],
        "us_share_v4_3": old,
    },
}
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
