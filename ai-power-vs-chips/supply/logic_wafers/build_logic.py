"""WS4b: TSMC N3 and N2 logic wafers for AI accelerators, 2026-2028, and the GW they can carry.

Usage (from ai-power-vs-chips/):
  python3 -I supply/logic_wafers/build_logic.py supply/logic_wafers/inputs/logic_inputs.json \
      supply/accelerators/inputs/plans_2027.json supply/accelerators/out/epoch_rollup.json \
      supply/logic_wafers/out/logic_balance.json [OVERRIDES_JSON]

Method (facility GW on the model's basis: chip TDP x ~1.9)
  1. Monthly N3 and N2 wafer starts, 2025-2028: straight lines through reported anchors. Anchors are drawn
     with a shared factor (rho 0.7) and kept non-decreasing.
  2. AI share of N3 and N2 starts (accelerators, their host CPUs and networking): straight lines through
     mid-year values (SemiAnalysis for 2026 and 2027).
  3. Chips counted in year Y use the wafers started `lag` months earlier (3-6 months).
  4. Need: packages / packages per wafer as the trackers count them (Morgan Stanley, SemiAnalysis), plus the
     N3 silicon around each package (host CPUs, switches, NICs, optical DSPs).
  5. Calibration on 2026: AI N3 starts in the 2026 window against the need of the chips Epoch counts in 2026.
     Part of the excess is real need (the trackers' per-wafer figures run high), part is work in progress for
     2027; the split is uncertain (calibration_weight).
  6. 2027 ceiling: the GW the AI N3 and N2 wafers can carry at the WS2 plan's product mix. Blackwell on 4nm
     is not capped by N3.
  7. 2028 ceiling: AI N3 + N2 wafers / wafers per GW (2027 mix, with a change in kW per wafer).
An optional OVERRIDES_JSON replaces input blocks (used by run_sensitivity.py).
"""
import json
import math
import sys

import numpy as np
import os as _os, sys as _sys  # noqa: E401  WP109: one rounding rule for every script
_sys.path.insert(0, _os.path.join(_os.path.dirname(_os.path.abspath(__file__)), "..", "..", "lib"))
from hround import hround  # noqa: E402  (lib/hround.py: round half-up on a tie, as the doc does)

inp_path, plans_path, epoch_path, out_path = sys.argv[1:5]
P = json.load(open(inp_path))
if len(sys.argv) > 5:
    for k, v in json.load(open(sys.argv[5])).items():
        P[k] = v
PL = json.load(open(plans_path))
EP = json.load(open(epoch_path))
N = int(P["draws"])
rng = np.random.default_rng(int(P["seed"]))
_erf = np.vectorize(math.erf)
MONTHS = 48  # 2025-01 .. 2028-12


def phi(z):
    return 0.5 * (1 + _erf(z / math.sqrt(2)))


def tri_u(u, r):
    lo, mode, hi = (float(x) for x in r)
    if hi == lo:
        return np.full(np.shape(u), lo)
    c = (mode - lo) / (hi - lo)
    return np.where(u < c, lo + np.sqrt(u * (hi - lo) * (mode - lo)), hi - np.sqrt((1 - u) * (hi - lo) * (hi - mode)))


def tri(r, n=N):
    return tri_u(rng.random(n), r)


def pct(x, nd=2):
    return [hround(float(v), nd) for v in np.percentile(x, [10, 50, 90])]


def month_index(key):
    y, m = key.split("-")
    return (int(y) - 2025) * 12 + int(m) - 1


def path_from_anchors(block, rho=0.7):
    """N x MONTHS array of monthly wafer starts (k) through drawn anchors."""
    keys = sorted(k for k in block if not k.startswith("_"))
    xs = np.array([month_index(k) for k in keys], dtype=float)
    zc = rng.standard_normal(N)
    vals = np.column_stack([tri_u(phi(rho * zc + math.sqrt(1 - rho * rho) * rng.standard_normal(N)), block[k]["range"]) for k in keys])
    vals = np.maximum.accumulate(vals, axis=1)
    out = np.empty((N, MONTHS))
    for m in range(MONTHS):
        if m <= xs[0]:
            out[:, m] = vals[:, 0]
        elif m >= xs[-1]:
            out[:, m] = vals[:, -1]
        else:
            j = int(np.searchsorted(xs, m)) - 1
            w = (m - xs[j]) / (xs[j + 1] - xs[j])
            out[:, m] = vals[:, j] * (1 - w) + vals[:, j + 1] * w
    return out


def share_path(block):
    """N x MONTHS array of shares through mid-year values (mid-year = month index 5.5, 17.5, ...)."""
    keys = sorted(k for k in block if not k.startswith("_"))
    xs = np.array([(int(k) - 2025) * 12 + 5.5 for k in keys])
    vals = np.column_stack([tri(block[k]["range"]) for k in keys])
    out = np.empty((N, MONTHS))
    for m in range(MONTHS):
        if m <= xs[0]:
            out[:, m] = vals[:, 0]
        elif m >= xs[-1]:
            out[:, m] = vals[:, -1]
        else:
            j = int(np.searchsorted(xs, m)) - 1
            w = (m - xs[j]) / (xs[j + 1] - xs[j])
            out[:, m] = vals[:, j] * (1 - w) + vals[:, j + 1] * w
    return out


def window_sum(series, start):
    """Sum of a monthly series over [start, start + 12) months, per draw; start may be fractional."""
    cs = np.concatenate([np.zeros((N, 1)), np.cumsum(series, axis=1)], axis=1)

    def cum_at(t):
        t = np.clip(t, 0, MONTHS)
        i = np.floor(t).astype(int)
        frac = t - i
        i2 = np.minimum(i, MONTHS - 1)
        return cs[np.arange(N), i] + frac * series[np.arange(N), i2] * (i < MONTHS)

    return cum_at(start + 12) - cum_at(start)


# ---------------- supply ----------------
n3 = path_from_anchors(P["n3_kwpm_anchors"])
n2 = path_from_anchors(P["n2_kwpm_anchors"])
s3 = share_path(P["ai_share_n3_midyear"])
s2 = share_path(P["ai_share_n2_midyear"])
lag = tri(P["lag_months"]["range"])
ai3 = n3 * s3
ai2 = n2 * s2

cal_year = {y: (y - 2025) * 12 for y in (2025, 2026, 2027, 2028)}
n3_year = {y: n3[:, cal_year[y]:cal_year[y] + 12].sum(axis=1) for y in (2025, 2026, 2027, 2028)}
n2_year = {y: n2[:, cal_year[y]:cal_year[y] + 12].sum(axis=1) for y in (2025, 2026, 2027, 2028)}
ai3_year = {y: ai3[:, cal_year[y]:cal_year[y] + 12].sum(axis=1) for y in (2026, 2027, 2028)}
win3 = {y: window_sum(ai3, cal_year[y] - lag) for y in (2026, 2027, 2028)}
win2 = {y: window_sum(ai2, cal_year[y] - lag) for y in (2026, 2027, 2028)}

# TrendForce accelerator-only share: 5% (mid-2025) to 36% (mid-2026), held after
acc_s = share_path({"2025": {"range": [0.04, 0.05, 0.06]}, "2026": {"range": P["accelerator_share_n3_2026"]["range"]}})
acc_win26 = window_sum(n3 * acc_s, cal_year[2026] - lag)

PPW = P["packages_per_logic_wafer"]
ATT = P["attach_n3_wafers_per_package"]
ppw = {k: tri(v["range"]) for k, v in PPW.items() if not k.startswith("_")}
att = {k: tri(v["range"]) for k, v in ATT.items() if not k.startswith("_")}
att2_amd = tri(P["attach_n2_wafers_per_package"]["AMD"]["range"])

# ---------------- 2026 calibration ----------------
e26 = EP["by_year_product"]["2026"]
u26 = {k: (v["units_m"] if isinstance(v, dict) else 0.0) for k, v in (e26.items() if isinstance(e26, dict) else ((r["product"], r) for r in e26))}
noise26 = tri([0.92, 1.0, 1.08])
others26 = tri(PL["others_2026"]["units_m"])


def u(name):
    return u26.get(name, 0.0) * 1e3 * noise26  # thousands of packages


acc26 = (u("Google TPU v7") / ppw["TPU v7"] + u("Google TPU v8i") / ppw["TPU 8i"] + u("Amazon Trainium3") / ppw["Trainium3"]
         + u("Nvidia R200") / ppw["R200"] + (u("AMD MI355X") + u("AMD MI350X")) / ppw["MI355X"]
         + u("AMD Instinct MI450") / ppw["MI450-series N3 part"] + others26 * 1e3 / ppw["Other ASICs 2026"])
google26 = u("Google TPU v7") + u("Google TPU v8i") + u("Google TPU v6e")
amazon26 = u("Amazon Trainium2") + u("Amazon Trainium3")
amd26 = sum(u(k) for k in u26 if k.startswith("AMD"))
blackwell26 = u("Nvidia B300") + u("Nvidia B200")
attach26 = (u("Nvidia R200") * att["Nvidia Rubin"] + blackwell26 * att["Nvidia Blackwell"] + google26 * att["Google TPU"]
            + amazon26 * att["Amazon Trainium"] + amd26 * att["AMD"] + others26 * 1e3 * att["Other ASICs"])
need26 = acc26 + attach26
k_implied = win3[2026] / need26
k_tf = acc_win26 / acc26
wcal = tri(P["calibration_weight"]["range"])
k_cal = 1 + wcal * (k_implied - 1)
gw_n3_26 = sum(u26.get(k, 0) * EP["by_year_product"]["2026"][k].get("facility_gw_ours", 0) / max(u26.get(k, 1e-9), 1e-9)
               for k in ("Google TPU v7", "Google TPU v8i", "Amazon Trainium3", "Nvidia R200", "AMD MI355X", "AMD MI350X", "AMD Instinct MI450"))

# ---------------- 2027 plan need ----------------
mult = tri(PL["multiplier_chip_to_facility"]["range"])
zc = rng.standard_normal(N)


def tri_corr(r, rho=0.6):
    z = rho * zc + math.sqrt(1 - rho * rho) * rng.standard_normal(N)
    return tri_u(phi(z), r)


name_map = {"B300": "B200/B300", "VR300 (Rubin Ultra)": "VR300 (Rubin Ultra)", "R200": "R200", "TPU 8t": "TPU 8t",
            "TPU v7 (tail)": "TPU v7", "TPU 8i": "TPU 8i", "Trainium4": "Trainium4", "Trainium3": "Trainium3",
            "MI355X (tail)": "MI355X", "MTIA 400/500": "MTIA 400/500", "Maia 200/300": "Maia 200/300",
            "OpenAI and other XPUs": "OpenAI and other XPUs"}
attach_key = {"Nvidia": None, "Google": "Google TPU", "Amazon": "Amazon Trainium", "AMD": "AMD", "Other ASICs": "Other ASICs"}
trn4_n2 = rng.random(N) < float(P["trainium4_on_n2_prob"])

gw_n4 = np.zeros(N); gw_n3 = np.zeros(N); gw_both = np.zeros(N); gw_n2 = np.zeros(N)
need3 = np.zeros(N); need2 = np.zeros(N); acc3_27 = np.zeros(N); att3_27 = np.zeros(N)
plan_gw = np.zeros(N)
by_vendor = {}
for vname, v in PL["vendors"].items():
    units = tri_corr(v["units_m"]) * 1e3  # thousands
    shares, rest = {}, None
    for pname, p in v["products"].items():
        if p["share"] == "rest":
            rest = pname
        else:
            shares[pname] = tri(p["share"])
    shares[rest] = 1.0 - sum(shares.values())
    v_gw = np.zeros(N); v_n3 = np.zeros(N); v_n2 = np.zeros(N)
    for pname, p in v["products"].items():
        uu = units * shares[pname]
        gw = uu * tri(p["tdp_w"]) / 1e6 * mult  # k packages x kW -> GW
        v_gw += gw
        if pname == "MI450-series":
            a3 = uu / ppw["MI450-series N3 part"]; a2 = uu / ppw["MI450-series N2 part"]
            gw_both += gw; v_n3 += a3; v_n2 += a2; acc3_27 += a3; need2 += a2
        elif pname == "B300":
            gw_n4 += gw
        elif pname == "Trainium4":
            a = uu / ppw["Trainium4"]
            gw_n2 += np.where(trn4_n2, gw, 0); gw_n3 += np.where(trn4_n2, 0, gw)
            need2 += np.where(trn4_n2, a, 0); acc3_27 += np.where(trn4_n2, 0, a)
            v_n3 += np.where(trn4_n2, 0, a); v_n2 += np.where(trn4_n2, a, 0)
        else:
            a = uu / ppw[name_map[pname]]
            gw_n3 += gw; acc3_27 += a; v_n3 += a
        # system silicon
        if vname == "Nvidia":
            ak = "Nvidia Blackwell" if pname == "B300" else "Nvidia Rubin"
        else:
            ak = attach_key[vname]
        at = uu * att[ak]
        att3_27 += at; v_n3 += at
        if vname == "AMD":
            need2 += uu * att2_amd; v_n2 += uu * att2_amd
    plan_gw += v_gw
    by_vendor[vname] = {"facility_gw_p10_p50_p90": pct(v_gw), "n3_k_wafers_p10_p50_p90": pct(v_n3, 0), "n2_k_wafers_p10_p50_p90": pct(v_n2, 0)}
need3 = acc3_27 + att3_27

carry = tri(P["die_bank_carry"]["range"])
bank26 = carry * (1 - wcal) * np.clip(win3[2026] - need26, 0, None)  # k wafers of banked 2026 dies shipped in 2027
sup3_27 = win3[2027] + bank26
sup2_27 = win2[2027]
ygain = tri(P["yield_gain_2027"]["range"])
valve = tri(P["blackwell_valve_gw"]["range"])


def ceiling(kc, yg, vv):
    """GW the AI N3 and N2 wafers carry at the plan's mix; accelerator dies yield yg x the 2026 tracker figures."""
    n3_eff = (acc3_27 / yg + att3_27) * kc
    n2_eff = np.maximum(need2, 1e-6) * kc / yg
    q3 = sup3_27 / n3_eff
    q2 = sup2_27 / n2_eff
    n3_part = gw_n3 * q3 + gw_both * np.minimum(q3, q2) + gw_n2 * q2
    short = np.clip((gw_n3 + gw_both + gw_n2) - n3_part, 0, None)
    return gw_n4 + n3_part + np.minimum(vv, short), q3, n3_eff, n2_eff


logic27, r3, need3_eff, need2_eff = ceiling(k_cal, ygain, valve)
r2 = sup2_27 / need2_eff
_sup_keep = sup3_27
sup3_27 = win3[2027]
logic27_trackers, _, _, _ = ceiling(1.0, 1.0, 0.0)
logic27_full_cal, _, _, _ = ceiling(k_implied, 1.0, 0.0)
sup3_27 = _sup_keep
logic27_no_cal, _, _, _ = ceiling(1.0, ygain, valve)
n3_dep_gw = gw_n3 + gw_both + gw_n2
kw_per_wafer_27 = n3_dep_gw * 1e6 / ((need3_eff + need2_eff) * 1e3)  # facility kW per all-in AI wafer

def rank_corr(a, b):
    ra = np.argsort(np.argsort(a)); rb = np.argsort(np.argsort(b))
    return hround(float(np.corrcoef(ra, rb)[0, 1]), 3)


# ---------------- 2028 ----------------
kwg = tri(P["kw_per_wafer_growth_2028"]["range"])
wafers_28 = win3[2028] + win2[2028]
logic28 = tri(P["n4_gw_2028"]["range"]) + wafers_28 * 1e3 * kw_per_wafer_27 * kwg / 1e6

out = {
    "basis": {"draws": N, "seed": P["seed"], "unit": "global facility GW of accelerators (chip TDP x ~1.9); wafers in thousands of 300 mm starts",
              "inputs": inp_path, "plans": plans_path, "epoch": epoch_path},
    "supply": {
        "n3_k_wafers_by_year_p10_p50_p90": {y: pct(n3_year[y], 0) for y in n3_year},
        "n2_k_wafers_by_year_p10_p50_p90": {y: pct(n2_year[y], 0) for y in n2_year},
        "ai_n3_k_wafers_by_calendar_year_p10_p50_p90": {y: pct(ai3_year[y], 0) for y in ai3_year},
        "ai_n3_k_wafers_for_year_shipments_p10_p50_p90": {y: pct(win3[y], 0) for y in win3},
        "ai_n2_k_wafers_for_year_shipments_p10_p50_p90": {y: pct(win2[y], 0) for y in win2},
        "n3_kwpm_dec_p10_p50_p90": {y: pct(n3[:, cal_year[y] + 11], 0) for y in (2025, 2026, 2027, 2028)},
        "n2_kwpm_dec_p10_p50_p90": {y: pct(n2[:, cal_year[y] + 11], 0) for y in (2025, 2026, 2027, 2028)},
        "lag_months_p10_p50_p90": pct(lag, 1),
    },
    "calibration_2026": {
        "need_accelerators_k_wafers_p10_p50_p90": pct(acc26, 0),
        "need_attach_k_wafers_p10_p50_p90": pct(attach26, 0),
        "need_total_k_wafers_p10_p50_p90": pct(need26, 0),
        "ai_n3_starts_in_window_k_p10_p50_p90": pct(win3[2026], 0),
        "k_implied_sa_share_p10_p50_p90": pct(k_implied),
        "accelerator_starts_in_window_tf_share_k_p10_p50_p90": pct(acc_win26, 0),
        "k_implied_tf_accelerators_p10_p50_p90": pct(k_tf),
        "k_cal_used_p10_p50_p90": pct(k_cal),
        "attach_share_of_need": hround(float(np.median(attach26 / need26)), 3),
        "n3_product_gw_2026": hround(float(gw_n3_26), 2),
    },
    "plan_2027": {
        "plan_gw_p10_p50_p90": pct(plan_gw),
        "gw_on_4nm_p10_p50_p90": pct(gw_n4),
        "gw_needing_n3_or_n2_p10_p50_p90": pct(n3_dep_gw),
        "n3_need_accelerators_k_p10_p50_p90": pct(acc3_27, 0),
        "n3_need_attach_k_p10_p50_p90": pct(att3_27, 0),
        "n3_need_total_trackers_k_p10_p50_p90": pct(need3, 0),
        "n3_need_calibrated_k_p10_p50_p90": pct(need3 * k_cal, 0),
        "n2_need_trackers_k_p10_p50_p90": pct(need2, 0),
        "n3_need_model_k_p10_p50_p90": pct(need3_eff, 0),
        "n3_need_model_over_trackers_p10_p50_p90": pct(need3_eff / need3),
        "ai_n3_starts_in_window_k_p10_p50_p90": pct(win3[2027], 0),
        "die_bank_from_2026_k_p10_p50_p90": pct(bank26, 0),
        "ai_n3_supply_k_p10_p50_p90": pct(sup3_27, 0),
        "ai_n2_supply_k_p10_p50_p90": pct(sup2_27, 0),
        "n3_supply_over_need_p10_p50_p90": pct(r3),
        "n2_supply_over_need_p10_p50_p90": pct(r2),
        "yield_gain_p10_p50_p90": pct(ygain),
        "blackwell_valve_gw_p10_p50_p90": pct(valve),
        "facility_kw_per_ai_wafer_p10_p50_p90": pct(kw_per_wafer_27, 1),
        "by_vendor": by_vendor,
    },
    "ceiling_2027_gw_p10_p50_p90": pct(logic27),
    "ceiling_2027_cases_gw_p10_p50_p90": {
        "trackers_only": pct(logic27_trackers),
        "trackers_with_full_2026_calibration": pct(logic27_full_cal),
        "no_calibration_with_yield_gain_and_valve": pct(logic27_no_cal),
    },
    "p_ceiling_2027_below_plan": hround(float((logic27 < plan_gw).mean()), 3),
    "p_ceiling_2027_below_46": hround(float((logic27 < 46).mean()), 3),
    "ceiling_2028_gw_p10_p50_p90": pct(logic28),
    "ai_wafers_2028_k_p10_p50_p90": pct(wafers_28, 0),
    "rank_corr": {"ceiling_2027_with_plan": rank_corr(logic27, plan_gw), "ceiling_2027_with_2028": rank_corr(logic27, logic28)},
}
with open(out_path, "w") as f:
    json.dump(out, f, indent=1)
print(json.dumps({k: out[k] for k in ("ceiling_2027_gw_p10_p50_p90", "ceiling_2027_cases_gw_p10_p50_p90", "p_ceiling_2027_below_plan",
                                      "p_ceiling_2027_below_46", "ceiling_2028_gw_p10_p50_p90", "rank_corr")}, indent=1))
print(json.dumps(out["calibration_2026"], indent=1))
print(json.dumps({k: v for k, v in out["plan_2027"].items() if k != "by_vendor"}, indent=1))
print(json.dumps(out["supply"], indent=1))
