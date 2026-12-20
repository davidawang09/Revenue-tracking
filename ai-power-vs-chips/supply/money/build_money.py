"""WS4c: the dollar ceiling on AI accelerators, 2026-2028 (2026-12-11).

Question: how many facility GW of new accelerators can buyers pay for, and is that below the
physical ceilings (substrates, N3 logic, HBM, CoWoS) in 2027 and 2028?

Method (per Monte Carlo draw):
  spend[b, y]          = capex[b, y] x AI-IT share[b, y]                  ($B of AI cluster IT)
  spend[b, y, p]       = spend[b, y] x platform mix[b, y, p]              (p = Nvidia, custom, AMD)
  GW_raw[y]            = sum over b, p of spend[b, y, p] / price[p, y]   (price = IT $B per facility GW)
  k                    = chip26 / GW_raw[2026]                            (2026 calibration: buyers paid for
                                                                           what shipped in 2026)
  money[y]             = k x GW_raw[y]                                    (2027, 2028)
Prices carry the 2027 component price rises: HBM (WS3), N3 wafers, CoWoS and ABF, host DRAM.
Capex draws share a capex-cycle factor per year; AI-IT shares share a common bias factor, which the
2026 calibration removes (only the change in shares after 2026 matters).

WS21 (2026-12-13, block 'ws21_2029_2030', own seed): carries each draw's 2028 money forward to 2029 and 2030
by buyer, in place of the flat x1.08 a year that the gap model used before v4.10.
  IG four (Alphabet, Amazon, Microsoft, Meta): capex = OCF x (capex/OCF); OCF growth has a common draw and
      company noise; the capex/OCF ratio drifts down as the build matures.
  Oracle, neoclouds, SpaceX/xAI, Anthropic and OpenAI direct, sovereign: capex growth triangles per buyer.
  China: an absolute $0-30B (export rules).
  Growth draws load on three shared factors: the AI capex cycle, lab revenue and credit, plus buyer noise;
  each factor carries over from 2029 to 2030. AI-IT shares drift by year (common and cycle terms); custom and
  AMD shares move by buyer; prices per facility GW move by platform with a memory factor.
  growth[y] = GW_raw[y] / GW_raw[y-1], so the 2026 calibration k cancels. The block also writes the Big-5
  funding gap (capex - OCF), a check against the physical capacity growth, outside-view checks (SemiAnalysis,
  Vanguard, JPM, GS, MS, the Street on Nvidia), a waterfall, a tornado and the cases that the gap model reads
  (key 'gap_model_cases', triples in p50, p10, p90 order).

Usage: python3 -I supply/money/build_money.py supply/money/inputs/money_inputs.json \
           model/results/chip_inputs_v4_1.json supply/hbm/out/hbm_balance.json supply/money/out/money_balance.json
The chip file must be a physical-only one (v4.1, no money cap): from v4.2 on, model/results/chip_inputs_v4.json
already holds the money ceiling, so comparing money with it would be circular. The script stops if it gets one.

Cases (section 'cases'): Big-4 capex at the top of the range (= Morgan Stanley Nov-2026), at the bottom of the
range, levered and equity-funded buyers at the top, and the 2027 capex scale that funds Nvidia's FY28 guide.
"""
import json, math, sys
import numpy as np
import os as _os, sys as _sys  # noqa: E401  WP109: one rounding rule for every script
_sys.path.insert(0, _os.path.join(_os.path.dirname(_os.path.abspath(__file__)), "..", "..", "lib"))
from hround import hround  # noqa: E402  (lib/hround.py: round half-up on a tie, as the doc does)

inp_path, chip_path, hbm_path, out_path = sys.argv[1:5]
P = json.load(open(inp_path))
CI = json.load(open(chip_path))
if "money_ceiling_gw_p10_p50_p90" in CI.get("chip27_parts", {}):
    sys.exit("build_money.py: %s already includes the money cap; pass the physical-only file "
             "model/results/chip_inputs_v4_1.json" % chip_path)
H = json.load(open(hbm_path))
N = int(P["draws"])
rng = np.random.default_rng(int(P["seed"]))
YEARS = ["2026", "2027", "2028"]
Z90 = 1.2816
_erf = np.vectorize(math.erf)


def norm_cdf(z):
    return 0.5 * (1 + _erf(z / math.sqrt(2)))


def tri_from_u(u, lo, mode, hi):
    lo, mode, hi = float(lo), float(mode), float(hi)
    if hi <= lo:
        return np.full(np.shape(u), lo)
    c = (mode - lo) / (hi - lo)
    return np.where(u < c, lo + np.sqrt(u * (hi - lo) * (mode - lo)),
                    hi - np.sqrt((1 - u) * (hi - lo) * (hi - mode)))


def tri(lmh, n=N):
    return tri_from_u(rng.random(n), *lmh)


def two_piece(z, p10, p50, p90):
    sl = math.log(p50 / p10) / Z90
    sh = math.log(p90 / p50) / Z90
    return p50 * np.exp(np.where(z < 0, z * sl, z * sh))


def pct(x, nd=1):
    return [hround(float(v), nd) for v in np.percentile(x, [10, 50, 90])]


B = P["buyers"]
names = list(B)
rc, ry = P["cycle_rho"], P["year_rho"]

# ---------------- draws: capex (cycle factor per year, persistence 2027 -> 2028) ----------------
c26, c27 = rng.standard_normal(N), rng.standard_normal(N)
c28 = ry * c27 + math.sqrt(1 - ry**2) * rng.standard_normal(N)
cyc = {"2026": c26, "2027": c27, "2028": c28}
U = {}  # uniform draws per (buyer, year, field), kept so the tornado can pin them
for b in names:
    e27 = rng.standard_normal(N)
    e = {"2026": rng.standard_normal(N), "2027": e27,
         "2028": ry * e27 + math.sqrt(1 - ry**2) * rng.standard_normal(N)}
    for y in YEARS:
        U[(b, y, "capex")] = norm_cdf(math.sqrt(rc) * cyc[y] + math.sqrt(1 - rc) * e[y])

# AI-IT shares: one common bias factor (all buyers, all years) + buyer-year noise
s_common = rng.standard_normal(N)
# share drift after 2026: its own common factor for 2027-2028 (are shells built in 2026 filled with chips?)
s_drift = rng.standard_normal(N)
for b in names:
    for y in YEARS:
        z = math.sqrt(0.5) * s_common + math.sqrt(0.5) * rng.standard_normal(N)
        if y != "2026":
            z = math.sqrt(0.5) * s_common + math.sqrt(0.25) * s_drift + math.sqrt(0.25) * rng.standard_normal(N)
        U[(b, y, "share")] = norm_cdf(z)
        U[(b, y, "custom")] = rng.random(N)
        U[(b, y, "amd")] = rng.random(N)

# ---------------- prices per facility GW ----------------
pr = P["price_per_facility_gw"]
nv, cu, am = pr["nvidia"], pr["custom"], pr["amd"]
Upr = {k: rng.random(N) for k in ["nv26", "nv27", "nv28", "nvshare", "cu_base", "cu_hbm", "cu_logic", "cu_pkg",
                                  "cu_dram", "cu_oth27", "cu_hpm28", "cu_hgb28", "cu_log28", "cu_oth28",
                                  "am_base", "am_hbm", "am_oth", "am_m28"]}
hbm26_asic = float(H["intensity_and_cost"]["asic_hbm_cost_per_gw_2026_2027_busd_p50"][0])


def prices(Upr):
    share = tri_from_u(Upr["nvshare"], *nv["share_of_cluster_it"])
    out = {}
    for y, k in (("2026", "nv26"), ("2027", "nv27"), ("2028", "nv28")):
        out[("nvidia", y)] = tri_from_u(Upr[k], *nv["rev_per_gw"][y]) / share
    base = tri_from_u(Upr["cu_base"], *cu["base_2026"])
    d_hbm = tri_from_u(Upr["cu_hbm"], *cu["hbm_delta_2027"])
    d_log = tri_from_u(Upr["cu_logic"], *cu["logic_delta_2027"])
    d_pkg = tri_from_u(Upr["cu_pkg"], *cu["pkg_substrate_delta_2027"])
    d_dram = tri_from_u(Upr["cu_dram"], *cu["host_dram_delta_2027"])
    out[("custom", "2026")] = base
    out[("custom", "2027")] = (base + d_hbm + d_log + d_pkg + d_dram) * tri_from_u(Upr["cu_oth27"], *cu["other_mult_2027"])
    hbm27 = hbm26_asic + d_hbm
    hbm28 = hbm27 * tri_from_u(Upr["cu_hpm28"], *cu["hbm_price_mult_2028"]) * tri_from_u(Upr["cu_hgb28"], *cu["hbm_gb_per_kw_mult_2028"])
    out[("custom", "2028")] = ((base - hbm26_asic) + hbm28 + d_log + d_pkg + d_dram
                               + tri_from_u(Upr["cu_log28"], *cu["logic_delta_2028"])) * tri_from_u(Upr["cu_oth28"], *cu["other_mult_2028"])
    ab = tri_from_u(Upr["am_base"], *am["base_2026"])
    a27 = ab + tri_from_u(Upr["am_hbm"], *am["hbm_delta_2027"]) + tri_from_u(Upr["am_oth"], *am["other_delta_2027"])
    out[("amd", "2026")], out[("amd", "2027")] = ab, a27
    out[("amd", "2028")] = a27 * tri_from_u(Upr["am_m28"], *am["mult_2028"])
    out["nv_share"] = share
    out["custom_hbm"] = {"2026": np.full(N, hbm26_asic), "2027": hbm27, "2028": hbm28}
    return out


# 2026 chip deliveries (model v4.1), two-piece through its percentiles
c26p50, c26p10, c26p90 = CI["chip26"]
chip26 = two_piece(rng.standard_normal(N), c26p10, c26p50, c26p90)


def run(U, Upr, pin=None, scale=None):
    """pin: optional dict {(buyer or '*', year or '*', field): fixed uniform value} for the tornado.
    scale: optional dict {(buyer or '*', year): factor on capex} for the cases."""
    def sc(b, y):
        if scale:
            for (sb, sy), f in scale.items():
                if sb in (b, "*") and sy in (y, "*"):
                    return f
        return 1.0
    def u(b, y, f):
        if pin:
            for key, val in pin.items():
                if not isinstance(key, tuple):
                    continue
                pb, py, pf = key
                if pf == f and pb in (b, "*") and py in (y, "*"):
                    return np.full(N, val)
        return U[(b, y, f)]
    pz = prices(Upr if not pin or "prices" not in pin else {**Upr, **pin["prices"]})
    res = {"spend": {}, "spend_p": {}, "gw_p": {}, "gw_raw": {}, "spend_b": {}, "gw_b": {}}
    for y in YEARS:
        tot_gw = np.zeros(N)
        sp_p = {p: np.zeros(N) for p in ("nvidia", "custom", "amd")}
        for b in names:
            x = B[b]
            capex = tri_from_u(u(b, y, "capex"), *x["capex_b"][y]) * sc(b, y)
            share = tri_from_u(u(b, y, "share"), *x["ai_it_share"][y])
            cs = tri_from_u(u(b, y, "custom"), *x["custom_share"][y])
            ams = tri_from_u(u(b, y, "amd"), *x["amd_share"][y])
            nvs = np.clip(1 - cs - ams, 0, 1)
            sp = capex * share
            res["spend_b"][(b, y)] = sp
            gwb = np.zeros(N)
            for p, m in (("nvidia", nvs), ("custom", cs), ("amd", ams)):
                sp_p[p] += sp * m
                gwb += sp * m / pz[(p, y)]
            res["gw_b"][(b, y)] = gwb
            tot_gw += gwb
        res["spend"][y] = sum(sp_p.values())
        for p in sp_p:
            res["spend_p"][(p, y)] = sp_p[p]
            res["gw_p"][(p, y)] = sp_p[p] / pz[(p, y)]
        res["gw_raw"][y] = tot_gw
    k = chip26 / res["gw_raw"]["2026"]
    res["k"] = k
    res["money"] = {y: k * res["gw_raw"][y] for y in YEARS}
    res["prices"] = pz
    return res


R = run(U, Upr)
k = R["k"]
money27, money28 = R["money"]["2027"], R["money"]["2028"]

# ---------------- physical ceilings and model chips (v4.1) for comparison ----------------
cp = CI["chip27_parts"]
zphys = rng.standard_normal(N)
phys27 = two_piece(zphys, *cp["lowest_physical_ceiling_gw_p10_p50_p90"])
c27p50, c27p10, c27p90 = CI["chip27"]
# chip27 (v4.1) and the physical ceiling are strongly linked (chips = min(purchases, physical)); draw them
# from one normal so that chip27 <= physical in most draws
chip27 = np.minimum(two_piece(0.85 * zphys + math.sqrt(1 - 0.85**2) * rng.standard_normal(N), c27p10, c27p50, c27p90), phys27 * 1.02)
cap28 = two_piece(rng.standard_normal(N), *CI["capacity_2028"]["ceiling_gw_p10_p50_p90"])
g28 = CI["growth"]["2028"]
model28 = chip27 * two_piece(rng.standard_normal(N), g28[1], g28[0], g28[2])

chips27_with_money = np.minimum(chip27, money27)
chips28_with_money = np.minimum(cap28, money28)

# ---------------- money needed to fill the 2027 physical ceiling ----------------
vs = P["vendor_split_2027_after_caps_gw"]
tot_vs = sum(vs.values())
pz = R["prices"]
need27 = sum(phys27 * vs[p] / tot_vs * pz[(p, "2027")] for p in vs)       # $B
need27_chip = sum(chip27 * vs[p] / tot_vs * pz[(p, "2027")] for p in vs)
spend27_cal = R["spend"]["2027"] * k                                        # calibrated $B
spend26_cal = R["spend"]["2026"] * k

# ---------------- Nvidia check: buyers' Nvidia-cluster spend vs the FY28 guide ----------------
nv_rev_implied = R["spend_p"][("nvidia", "2027")] * k * pz["nv_share"]
f10, f50, f90 = P["nvidia_fy28_dc_revenue_b_p10_p50_p90"]
nv_guide = two_piece(rng.standard_normal(N), f10, f50, f90)
nv_gap = nv_guide - nv_rev_implied

# ---------------- funding-type split of 2027 money GW ----------------
groups = {
    "Microsoft, Alphabet, Amazon, Meta (IG, cash-rich)": ["Alphabet", "Amazon", "Microsoft", "Meta"],
    "Oracle (BBB-)": ["Oracle"],
    "Neoclouds and SpaceX/xAI (levered)": ["Neoclouds", "SpaceX/xAI"],
    "OpenAI and Anthropic direct (equity-funded)": ["OpenAI (direct)", "Anthropic (direct)"],
    "Sovereign, enterprise, other, China": ["Sovereign, enterprise, other", "China (US chips)"],
}
split = {}
for y in ("2026", "2027", "2028"):
    tot = R["gw_raw"][y]
    split[y] = {g: hround(float(np.median(sum(R["gw_b"][(b, y)] for b in bs) / tot)), 3) for g, bs in groups.items()}

# ---------------- tornado on the 2027 money ceiling (p50) ----------------
base_p50 = float(np.median(money27))
torn = []


def tornado(label, pin_lo, pin_hi):
    lo = float(np.median(run(U, Upr, pin_lo)["money"]["2027"]))
    hi = float(np.median(run(U, Upr, pin_hi)["money"]["2027"]))
    torn.append({"input": label, "at_low": hround(lo, 1), "at_high": hround(hi, 1), "swing": hround(abs(hi - lo), 1)})


hyp = ["Alphabet", "Amazon", "Microsoft", "Meta", "Oracle"]
tornado("Hyperscaler 2027 capex (all five at p10 / p90 of range)",
        {(b, "2027", "capex"): 0.1 for b in hyp}, {(b, "2027", "capex"): 0.9 for b in hyp})
tornado("SpaceX/xAI 2027 capex (p10 / p90)", {("SpaceX/xAI", "2027", "capex"): 0.1}, {("SpaceX/xAI", "2027", "capex"): 0.9})
tornado("Neocloud 2027 capex (p10 / p90)", {("Neoclouds", "2027", "capex"): 0.1}, {("Neoclouds", "2027", "capex"): 0.9})
tornado("OpenAI + Anthropic direct 2027 (p10 / p90)",
        {(b, "2027", "capex"): 0.1 for b in ["OpenAI (direct)", "Anthropic (direct)"]},
        {(b, "2027", "capex"): 0.9 for b in ["OpenAI (direct)", "Anthropic (direct)"]})
tornado("Sovereign, enterprise, other 2027 (p10 / p90)",
        {("Sovereign, enterprise, other", "2027", "capex"): 0.1}, {("Sovereign, enterprise, other", "2027", "capex"): 0.9})
tornado("AI-IT share of 2027 capex, all buyers (p10 / p90)",
        {("*", "2027", "share"): 0.1}, {("*", "2027", "share"): 0.9})
tornado("Custom and AMD share of 2027 spend (p10 / p90)",
        {("*", "2027", "custom"): 0.1, ("*", "2027", "amd"): 0.1}, {("*", "2027", "custom"): 0.9, ("*", "2027", "amd"): 0.9})
# price inputs: a lower price means more GW, so the 'low' input is the high-price side
tornado("Nvidia revenue per GW in 2027 ($24.5B mode; p90 / p10)",
        {"prices": {"nv27": np.full(N, 0.9)}}, {"prices": {"nv27": np.full(N, 0.1)}})
tornado("HBM cost rise for custom chips in 2027 (p90 / p10)",
        {"prices": {"cu_hbm": np.full(N, 0.9)}}, {"prices": {"cu_hbm": np.full(N, 0.1)}})
tornado("Nvidia share of cluster IT (p10 / p90)",
        {"prices": {"nvshare": np.full(N, 0.1)}}, {"prices": {"nvshare": np.full(N, 0.9)}})
torn.sort(key=lambda t: -t["swing"])

# ---------------- cases: capex paths and what funds Nvidia's FY28 guide ----------------
big4 = ["Alphabet", "Amazon", "Microsoft", "Meta"]
lev = ["Neoclouds", "SpaceX/xAI", "OpenAI (direct)", "Anthropic (direct)", "Sovereign, enterprise, other"]


def case_stats(r):
    m27, m28 = r["money"]["2027"], r["money"]["2028"]
    kk = r["k"]
    nvr = r["spend_p"][("nvidia", "2027")] * kk * r["prices"]["nv_share"]
    return {
        "ai_it_spend_2027_calibrated_b_p10_p50_p90": pct(r["spend"]["2027"] * kk, 0),
        "money_2027_gw_p10_p50_p90": pct(m27), "money_2028_gw_p10_p50_p90": pct(m28),
        "p_money_below_physical_2027": hround(float((m27 < phys27).mean()), 3),
        "p_money_below_capacity_2028": hround(float((m28 < cap28).mean()), 3),
        "chips_2027_with_money_cap_p50": hround(float(np.median(np.minimum(chip27, m27))), 1),
        "chips_2028_with_money_cap_p50": hround(float(np.median(np.minimum(cap28, m28))), 1),
        "nvidia_revenue_buyers_fund_2027_b_p10_p50_p90": pct(nvr, 0),
        "p_nvidia_guide_above_funded": hround(float((nv_guide > nvr).mean()), 3),
    }


def capex_pin(buyers, years, u_val):
    return {(b, y, "capex"): u_val for b in buyers for y in years}


cases = {}
cases["base"] = case_stats(R)
cases["big4_top_of_range_2027_2028 (= Morgan Stanley Nov-2026, within $10B)"] = case_stats(
    run(U, Upr, capex_pin(big4, ["2027", "2028"], 1.0)))
cases["big4_bottom_of_range_2027_2028"] = case_stats(run(U, Upr, capex_pin(big4, ["2027", "2028"], 0.0)))
cases["levered_and_equity_funded_buyers_at_top_2027_2028"] = case_stats(
    run(U, Upr, capex_pin(lev, ["2027", "2028"], 1.0)))
cases["all_buyers_top_of_range_2027_2028"] = case_stats(run(U, Upr, capex_pin(names, ["2027", "2028"], 1.0)))
# 2027 capex flat on 2026 for every buyer: scale each buyer's 2027 draw by (2026 median / 2027 median)
def med(lmh):
    return float(tri_from_u(np.array([0.5]), *lmh)[0])


cases["capex_2027_flat_on_2026 (all buyers)"] = case_stats(
    run(U, Upr, None, {(b, "2027"): med(B[b]["capex_b"]["2026"]) / med(B[b]["capex_b"]["2027"]) for b in names}))

# WS24 (supply/dram/build_dram.py): the memory tax. Factors on capex from the memory balance: general-purpose server
# memory takes more of hyperscaler capex than in 2026, and host DRAM and SSD in custom-chip clusters cost more than
# the +$0.3B per GW assumed above. A case only: the base and the chip-model hand-off do not change.
import os as _os
_dram = _os.path.join(_os.path.dirname(_os.path.abspath(__file__)), "..", "dram", "out", "dram_balance.json")
if _os.path.exists(_dram):
    _mt = json.load(open(_dram))["for_money_case"]["scale"]
    _hyp = ["Alphabet", "Amazon", "Microsoft", "Meta", "Oracle"]
    cases["memory_tax_2027_2028 (WS24)"] = case_stats(run(U, Upr, None, {
        (b, y): (_mt[y]["hyperscalers"] if b in _hyp else _mt[y]["others"]) for y in ("2027", "2028") for b in names}))

# scale on every buyer's 2027 capex at which the median buyer-funded Nvidia revenue equals the FY28 guide
lo_f, hi_f = 0.8, 2.0
for _ in range(30):
    mid = 0.5 * (lo_f + hi_f)
    rr = run(U, Upr, None, {("*", "2027"): mid})
    gap_mid = float(np.median(nv_guide - rr["spend_p"][("nvidia", "2027")] * rr["k"] * rr["prices"]["nv_share"]))
    if gap_mid > 0:
        lo_f = mid
    else:
        hi_f = mid
f_nv = 0.5 * (lo_f + hi_f)
rr = run(U, Upr, None, {("*", "2027"): f_nv})
fund_guide = {
    "capex_scale_on_all_2027_buyers": hround(f_nv, 3),
    "ai_it_spend_2027_calibrated_b_p50": hround(float(np.median(rr["spend"]["2027"] * rr["k"])), 0),
    "money_2027_gw_p50": hround(float(np.median(rr["money"]["2027"])), 1),
    "p_money_below_physical_2027": hround(float((rr["money"]["2027"] < phys27).mean()), 3),
    "note": "every buyer's 2027 capex scaled by this factor at unchanged shares, mix and prices",
}

# ---------------- waterfall 2026 -> 2027 (means, sequential substitution) ----------------
def gw_mean(y_capex, y_share, y_mix, y_price):
    tot = np.zeros(N)
    for b in names:
        x = B[b]
        capex = tri_from_u(U[(b, y_capex, "capex")], *x["capex_b"][y_capex])
        share = tri_from_u(U[(b, y_share, "share")], *x["ai_it_share"][y_share])
        cs = tri_from_u(U[(b, y_mix, "custom")], *x["custom_share"][y_mix])
        ams = tri_from_u(U[(b, y_mix, "amd")], *x["amd_share"][y_mix])
        nvs = np.clip(1 - cs - ams, 0, 1)
        for p, m in (("nvidia", nvs), ("custom", cs), ("amd", ams)):
            tot += capex * share * m / pz[(p, y_price)]
    return float(np.mean(k * tot))


w0 = gw_mean("2026", "2026", "2026", "2026")
w1 = gw_mean("2027", "2026", "2026", "2026")
w2 = gw_mean("2027", "2027", "2026", "2026")
w3 = gw_mean("2027", "2027", "2027", "2026")
w4 = gw_mean("2027", "2027", "2027", "2027")
waterfall27 = [
    {"step": "2026 shipments (calibration)", "gw": hround(w0, 1)},
    {"step": "Capex growth 2026 -> 2027", "delta_gw": hround(w1 - w0, 1)},
    {"step": "Change in AI-IT share of capex", "delta_gw": hround(w2 - w1, 1)},
    {"step": "Shift to custom chips and AMD", "delta_gw": hround(w3 - w2, 1)},
    {"step": "Higher price per GW (Rubin, HBM, wafers, DRAM)", "delta_gw": hround(w4 - w3, 1)},
    {"step": "2027 money ceiling (mean)", "gw": hround(w4, 1)},
]

blended = {y: R["spend"][y] / R["gw_raw"][y] for y in YEARS}


def spearman(a, b):
    ra = np.argsort(np.argsort(a))
    rb = np.argsort(np.argsort(b))
    return float(np.corrcoef(ra, rb)[0, 1])

out = {
    "basis": {"draws": N, "seed": P["seed"], "unit": "global facility GW of new accelerators (chip TDP x 1.9), $B nominal",
              "inputs": inp_path, "chip_inputs": chip_path, "hbm": hbm_path,
              "method": "buyer capex x AI-IT share x platform mix / IT price per facility GW; calibrated per draw so 2026 spend reproduces 2026 shipments (chip26)"},
    "calibration_2026": {
        "raw_buyer_gw_p10_p50_p90": pct(R["gw_raw"]["2026"]),
        "chip26_p10_p50_p90": pct(chip26),
        "k_p10_p50_p90": pct(k, 3),
        "ai_it_spend_2026_raw_b_p10_p50_p90": pct(R["spend"]["2026"], 0),
        "nvidia_cluster_spend_2026_raw_b_p10_p50_p90": pct(R["spend_p"][("nvidia", "2026")], 0),
        "implied_nvidia_revenue_2026_raw_b_p10_p50_p90": pct(R["spend_p"][("nvidia", "2026")] * pz["nv_share"], 0),
        "check": "Nvidia CY2026 DC revenue is about $370B (Q1-Q3 FY27 $271.8B + 2/3 of the Q4 guide + Jan 2026)",
        "gw_by_platform_raw_2026": {p: pct(R["gw_p"][(p, "2026")]) for p in ("nvidia", "custom", "amd")},
        "ws2_2026_count_by_vendor_facility_gw": {"Nvidia": 17.63, "Google": 5.65, "Amazon": 2.02, "AMD": 1.78, "Other ASICs": 0.85},
    },
    "price_per_facility_gw_b": {f"{p}_{y}": pct(pz[(p, y)]) for p in ("nvidia", "custom", "amd") for y in YEARS},
    "custom_hbm_cost_per_gw_b": {y: pct(pz["custom_hbm"][y], 2) for y in YEARS},
    "blended_price_per_gw_b": {y: pct(blended[y]) for y in YEARS},
    "ai_it_spend_b": {y: {"raw": pct(R["spend"][y], 0), "calibrated": pct(R["spend"][y] * k, 0)} for y in YEARS},
    "ai_it_spend_by_buyer_p50_b": {y: {b: hround(float(np.median(R["spend_b"][(b, y)])), 1) for b in names} for y in YEARS},
    "ai_it_spend_by_buyer_calibrated_p50_b": {y: {b: hround(float(np.median(k * R["spend_b"][(b, y)])), 1) for b in names} for y in YEARS},
    "money_gw": {y: pct(R["money"][y]) for y in YEARS},
    "money_gw_by_platform": {y: {p: pct(k * R["gw_p"][(p, y)]) for p in ("nvidia", "custom", "amd")} for y in YEARS},
    "money_gw_by_buyer_p50": {y: {b: hround(float(np.median(k * R["gw_b"][(b, y)])), 2) for b in names} for y in YEARS},
    "funding_split_of_gw": split,
    "y2027": {
        "money_gw_p10_p50_p90": pct(money27),
        "lowest_physical_ceiling_p10_p50_p90": pct(phys27),
        "chips_v41_p10_p50_p90": pct(chip27),
        "p_money_below_physical": hround(float((money27 < phys27).mean()), 3),
        "p_money_below_chips_v41": hround(float((money27 < chip27).mean()), 3),
        "chips_with_money_cap_p10_p50_p90": pct(chips27_with_money),
        "spend_needed_for_physical_ceiling_b_p10_p50_p90": pct(need27, 0),
        "spend_needed_for_v41_chips_b_p10_p50_p90": pct(need27_chip, 0),
        "spend_buyers_fund_calibrated_b_p10_p50_p90": pct(spend27_cal, 0),
        "spend_growth_needed_vs_2026_p10_p50_p90": pct(need27_chip / spend26_cal - 1, 2),
        "spend_growth_funded_vs_2026_p10_p50_p90": pct(spend27_cal / spend26_cal - 1, 2),
        "shortfall_vs_v41_chips_b_p10_p50_p90": pct(need27_chip - spend27_cal, 0),
        "nvidia_fy28_guide_dc_b_p10_p50_p90": pct(nv_guide, 0),
        "nvidia_revenue_buyers_fund_b_p10_p50_p90": pct(nv_rev_implied, 0),
        "nvidia_guide_minus_funded_b_p10_p50_p90": pct(nv_gap, 0),
        "p_nvidia_guide_above_funded": hround(float((nv_gap > 0).mean()), 3),
        "waterfall_means": waterfall27,
        "tornado_p50": {"base_p50": hround(base_p50, 1), "rows": torn},
    },
    "y2028": {
        "money_gw_p10_p50_p90": pct(money28),
        "capacity_ceiling_p10_p50_p90": pct(cap28),
        "p_money_below_capacity": hround(float((money28 < cap28).mean()), 3),
        "chips_with_money_cap_p10_p50_p90": pct(chips28_with_money),
        "model_v41_2028_p10_p50_p90": pct(model28),
        "money_growth_2028_over_2027_p10_p50_p90": pct(money28 / money27, 3),
        "chips28_over_chips27_with_money_p10_p50_p90": pct(chips28_with_money / chips27_with_money, 3),
        "sa_post_cut_facility_gw": 45.6,
        "nvidia_revenue_buyers_fund_2028_b_p10_p50_p90": pct(R["spend_p"][("nvidia", "2028")] * k * pz["nv_share"], 0),
    },
    "cases": cases,
    "capex_needed_to_fund_nvidia_fy28_guide": fund_guide,
    "for_chip_model": {
        "ceiling_2027": pct(money27, 2),
        "ceiling_2028": pct(money28, 2),
        "rho_2027_2028": hround(float(2 * math.sin(math.pi * spearman(money27, money28) / 6)), 3),
        "note": "copy into the 'money' block of model/inputs/chip_inputs_v4.json (p10, p50, p90; rho = Gaussian-copula correlation from the Spearman rank correlation)",
    },
}
# ======================= WS21 (2026-12-13): 2029-2030 money by buyer =======================
# Drawn after every WS4c draw, with its own generator, so the WS4c results above do not change.
def ws21_block(W):
    if int(W["draws"]) != N:
        sys.exit("ws21: draws must equal the WS4c draws")
    r2 = np.random.default_rng(int(W["seed"]))
    Y2 = ["2029", "2030"]
    F = W["factors"]
    L = F["loadings"]
    IG = ["Alphabet", "Amazon", "Microsoft", "Meta"]
    BIG5 = IG + ["Oracle"]

    def pair(rho):
        a = r2.standard_normal(N)
        return {"2029": a, "2030": rho * a + math.sqrt(1 - rho**2) * r2.standard_normal(N)}

    fc = pair(F["cycle_rho_2029_2030"])
    fl = pair(F["lab_rho_2029_2030"])
    fk = pair(F["credit_rho_2029_2030"])
    fm = pair(W["price_mult"]["memory_rho_2029_2030"])
    fo = pair(0.5)                                   # IG operating-cash-flow noise, common to the four
    fs = {"2029": r2.standard_normal(N), "2030": r2.standard_normal(N)}   # common AI-IT share drift
    own = {b: pair(F["own_rho_2029_2030"]) for b in names}
    u_ocfn = {(b, y): r2.random(N) for b in IG for y in Y2}
    z_sh = {(b, y): r2.standard_normal(N) for b in names for y in Y2}
    u_cs = {(b, y): r2.random(N) for b in names for y in Y2}
    u_am = {(b, y): r2.random(N) for b in names for y in Y2}
    z_pr = {(p, y): r2.standard_normal(N) for p in ("nvidia", "custom", "amd") for y in Y2}
    u_ocf28 = r2.random(N)
    u_cap = {y: r2.random(N) for y in Y2}

    # 2028 values of each WS4c draw (the same functions of U that run() uses)
    pz0 = R["prices"]
    c28 = {b: tri_from_u(U[(b, "2028", "capex")], *B[b]["capex_b"]["2028"]) for b in names}
    s28 = {b: tri_from_u(U[(b, "2028", "share")], *B[b]["ai_it_share"]["2028"]) for b in names}
    cs28 = {b: tri_from_u(U[(b, "2028", "custom")], *B[b]["custom_share"]["2028"]) for b in names}
    am28 = {b: tri_from_u(U[(b, "2028", "amd")], *B[b]["amd_share"]["2028"]) for b in names}
    ocf28 = tri_from_u(u_ocf28, *W["big5_ocf_2028_b"])
    a_s = W["ai_it_share_delta"]["loadings"]
    lo_s, hi_s = W["ai_it_share_delta"]["clip"]
    pl = W["price_mult"]["loadings"]

    def zmix(parts):
        s2 = sum(a * a for a, _ in parts)
        if s2 > 1 + 1e-9:
            sys.exit("ws21: loadings above 1")
        return parts, math.sqrt(max(0.0, 1 - s2))

    def run21(pin=None):
        pin = pin or {}
        def f(name, src, y):
            return np.full(N, float(pin[name])) if name in pin else src[y]
        res = {k_: {} for k_ in ("capex", "share", "cs", "am", "price", "spend_b", "gw_b", "spend_p", "gw_p",
                                 "gw_raw", "spend", "growth", "ocf_g", "money")}
        prev = {"capex": dict(c28), "share": dict(s28), "cs": dict(cs28), "am": dict(am28),
                "price": {p: pz0[(p, "2028")] for p in ("nvidia", "custom", "amd")}}
        gw_prev = R["gw_raw"]["2028"]
        sp_prev = R["spend"]["2028"]
        for y in Y2:
            c, l_, kk, m = f("cycle", fc, y), f("lab", fl, y), f("credit", fk, y), f("memory", fm, y)
            gu = pin.get("growth_u")
            # IG operating-cash-flow growth (common) x company noise
            z_o = 0.45 * c + 0.3 * l_ + math.sqrt(1 - 0.45**2 - 0.3**2) * fo[y]
            u_o = np.full(N, pin["ocf_u"]) if "ocf_u" in pin else (np.full(N, gu) if gu is not None else norm_cdf(z_o))
            g_ocf = tri_from_u(u_o, *W["ig_ocf_growth"][y])
            res["ocf_g"][y] = g_ocf
            for b in names:
                lb = L[b]
                parts, ae = zmix([(lb["cycle"], c), (lb["lab"], l_), (lb["credit"], kk)])
                z = sum(a * v for a, v in parts) + ae * own[b][y]
                u = np.full(N, gu) if gu is not None else norm_cdf(z)
                if b in IG:
                    noise = tri_from_u(np.full(N, 0.5) if gu is not None else u_ocfn[(b, y)], *W["ig_ocf_growth"]["company_noise"])
                    g = g_ocf * noise * tri_from_u(u, *W["ig_capex_to_ocf_change"][b][y])
                    capex = prev["capex"][b] * g
                elif b in W["capex_growth"]:
                    capex = prev["capex"][b] * tri_from_u(u, *W["capex_growth"][b][y])
                else:
                    capex = tri_from_u(norm_cdf(own[b][y]), *W["capex_abs"][b][y])
                fixed = pin.get("capex_growth_fixed", {}).get(b, {}).get(y)
                if fixed is not None and b not in W.get("capex_abs", {}):
                    capex = prev["capex"][b] * fixed
                # AI-IT share drift
                zc = f("share_common", fs, y)
                zs = a_s["common"] * zc + a_s["cycle"] * c + math.sqrt(1 - a_s["common"]**2 - a_s["cycle"]**2) * z_sh[(b, y)]
                share = np.clip(prev["share"][b] + tri_from_u(norm_cdf(zs), *W["ai_it_share_delta"][y]), lo_s, hi_s)
                # platform mix
                um = pin.get("mix_u")
                cs = np.clip(prev["cs"][b] + tri_from_u(np.full(N, um) if um is not None else u_cs[(b, y)], *W["custom_share_delta"][b]), 0, 1)
                am = np.clip(prev["am"][b] + tri_from_u(np.full(N, um) if um is not None else u_am[(b, y)], *W["amd_share_delta"][b]), 0, 1)
                am = np.minimum(am, 1 - cs)
                res["capex"][(b, y)], res["share"][(b, y)], res["cs"][(b, y)], res["am"][(b, y)] = capex, share, cs, am
            for p in ("nvidia", "custom", "amd"):
                if pin.get("price_flat"):
                    mult = np.ones(N)
                else:
                    zp = pl["cycle"] * c + pl["memory"] * m + math.sqrt(1 - pl["cycle"]**2 - pl["memory"]**2) * z_pr[(p, y)]
                    up = np.full(N, pin["price_u"]) if "price_u" in pin else norm_cdf(zp)
                    mult = tri_from_u(up, *W["price_mult"][p][y])
                res["price"][(p, y)] = prev["price"][p] * mult
            tot_sp = np.zeros(N)
            for b in names:
                tot_sp += res["capex"][(b, y)] * res["share"][(b, y)]
            scale = np.ones(N)
            if "spend_growth" in pin:
                scale = pin["spend_growth"][y] * sp_prev / tot_sp
            gw = np.zeros(N)
            spp = {p: np.zeros(N) for p in ("nvidia", "custom", "amd")}
            gwp = {p: np.zeros(N) for p in ("nvidia", "custom", "amd")}
            for b in names:
                sp = res["capex"][(b, y)] * res["share"][(b, y)] * scale
                cs, am = res["cs"][(b, y)], res["am"][(b, y)]
                nvs = np.clip(1 - cs - am, 0, 1)
                gwb = np.zeros(N)
                for p, mx in (("nvidia", nvs), ("custom", cs), ("amd", am)):
                    spp[p] += sp * mx
                    x = sp * mx / res["price"][(p, y)]
                    gwp[p] += x
                    gwb += x
                res["spend_b"][(b, y)], res["gw_b"][(b, y)] = sp, gwb
                gw += gwb
            res["spend"][y] = sum(spp.values())
            for p in spp:
                res["spend_p"][(p, y)], res["gw_p"][(p, y)] = spp[p], gwp[p]
            res["gw_raw"][y] = gw
            res["growth"][y] = gw / gw_prev
            res["money"][y] = k * gw
            gw_prev, sp_prev = gw, res["spend"][y]
            prev = {"capex": {b: res["capex"][(b, y)] for b in names}, "share": {b: res["share"][(b, y)] for b in names},
                    "cs": {b: res["cs"][(b, y)] for b in names}, "am": {b: res["am"][(b, y)] for b in names},
                    "price": {p: res["price"][(p, y)] for p in ("nvidia", "custom", "amd")}}
        return res

    def trip(x, nd=3):
        p10, p50, p90 = np.percentile(x, [10, 50, 90])
        return [hround(float(p50), nd), hround(float(p10), nd), hround(float(p90), nd)]

    def total_capex(r, y, bs=None):
        return sum(r["capex"][(b, y)] for b in (bs or names))

    R21 = run21()
    g29, g30 = R21["growth"]["2029"], R21["growth"]["2030"]
    m29, m30 = R21["money"]["2029"], R21["money"]["2030"]
    nv_share = R["prices"]["nv_share"]
    nvrev = {y: R21["spend_p"][("nvidia", y)] * k * nv_share for y in Y2}
    nvrev28 = R["spend_p"][("nvidia", "2028")] * k * nv_share

    # Big-5 operating cash flow and funding gap (capex - OCF, before dividends and buybacks)
    ocf = {"2029": ocf28 * R21["ocf_g"]["2029"]}
    ocf["2030"] = ocf["2029"] * R21["ocf_g"]["2030"]
    capex_big5_28 = sum(c28[b] for b in BIG5)
    gap_big5 = {y: total_capex(R21, y, BIG5) - ocf[y] for y in Y2}

    # supply-capacity check (not a cap in the model)
    cg = W["capacity_growth_check"]
    cap29 = cap28 * tri_from_u(u_cap["2029"], *cg)
    cap30 = cap29 * tri_from_u(u_cap["2030"], *cg)

    # waterfall 2028 -> 2030 (means): capex, then AI-IT share, then mix, then price
    def gw_mean(yc, ys, ym, yp):
        tot = np.zeros(N)
        for b in names:
            cap_ = c28[b] if yc == "2028" else R21["capex"][(b, yc)]
            sh_ = s28[b] if ys == "2028" else R21["share"][(b, ys)]
            cs_ = cs28[b] if ym == "2028" else R21["cs"][(b, ym)]
            am_ = am28[b] if ym == "2028" else R21["am"][(b, ym)]
            nv_ = np.clip(1 - cs_ - am_, 0, 1)
            for p, mx in (("nvidia", nv_), ("custom", cs_), ("amd", am_)):
                pr_ = pz0[(p, "2028")] if yp == "2028" else R21["price"][(p, yp)]
                tot += cap_ * sh_ * mx / pr_
        return float(np.mean(k * tot))

    w0 = gw_mean("2028", "2028", "2028", "2028")
    w1 = gw_mean("2030", "2028", "2028", "2028")
    w2 = gw_mean("2030", "2030", "2028", "2028")
    w3 = gw_mean("2030", "2030", "2030", "2028")
    w4 = gw_mean("2030", "2030", "2030", "2030")
    waterfall = [{"step": "2028 money ceiling (mean)", "gw": hround(w0, 1)},
                 {"step": "Capex growth 2028 -> 2030", "delta_gw": hround(w1 - w0, 1)},
                 {"step": "Change in AI-IT share of capex", "delta_gw": hround(w2 - w1, 1)},
                 {"step": "Shift to custom chips and AMD", "delta_gw": hround(w3 - w2, 1)},
                 {"step": "Price per GW (new generations less memory deflation)", "delta_gw": hround(w4 - w3, 1)},
                 {"step": "2030 money (mean)", "gw": hround(w4, 1)}]

    # tornado on 2030 money (p50) and on 2029 growth
    base30 = float(np.median(m30))
    torn = []
    def tor(label, lo_pin, hi_pin):
        a, b_ = run21(lo_pin), run21(hi_pin)
        torn.append({"input": label,
                     "money_2030_at_low": hround(float(np.median(a["money"]["2030"])), 1),
                     "money_2030_at_high": hround(float(np.median(b_["money"]["2030"])), 1),
                     "swing_gw": hround(abs(float(np.median(b_["money"]["2030"])) - float(np.median(a["money"]["2030"]))), 1),
                     "growth_2029_low_high": [hround(float(np.median(a["growth"]["2029"])), 3), hround(float(np.median(b_["growth"]["2029"])), 3)]})
    zq = 1.2816
    tor("AI capex cycle factor (p10 / p90)", {"cycle": -zq}, {"cycle": zq})
    tor("Lab revenue factor (p10 / p90)", {"lab": -zq}, {"lab": zq})
    tor("Credit factor (p10 / p90)", {"credit": -zq}, {"credit": zq})
    tor("IG operating-cash-flow growth (p10 / p90)", {"ocf_u": 0.1}, {"ocf_u": 0.9})
    tor("Price per GW (p90 / p10 multipliers)", {"price_u": 0.9}, {"price_u": 0.1})
    tor("Memory price factor (high / low)", {"memory": zq}, {"memory": -zq})
    tor("AI-IT share drift (p10 / p90)", {"share_common": -zq}, {"share_common": zq})
    tor("Custom and AMD shift (p10 / p90)", {"mix_u": 0.1}, {"mix_u": 0.9})
    torn.sort(key=lambda t: -t["swing_gw"])

    # cases
    def stats(r):
        return {"growth_2029": trip(r["growth"]["2029"]), "growth_2030": trip(r["growth"]["2030"]),
                "money_gw_2029_p10_p50_p90": pct(r["money"]["2029"]), "money_gw_2030_p10_p50_p90": pct(r["money"]["2030"]),
                "ai_it_spend_2030_calibrated_b_p50": hround(float(np.median(k * r["spend"]["2030"])), 0),
                "capex_all_buyers_2030_b_p10_p50_p90": pct(total_capex(r, "2030"), 0),
                "nvidia_revenue_funded_2030_b_p50": hround(float(np.median(r["spend_p"][("nvidia", "2030")] * k * nv_share)), 0),
                "p_money_2030_below_2028": hround(float((r["money"]["2030"] < money28).mean()), 3)}
    cases = {"base": stats(R21)}
    CASES = {
        "capex_plateau": {"capex_growth_fixed": {b: {"2029": 1.0, "2030": 1.0} for b in names}},
        "consensus_path": {"capex_growth_fixed": {b: {"2029": 0.92, "2030": 1.09} for b in BIG5}},
        "sa_nov13_spend": {"spend_growth": {"2029": 796 / 758, "2030": 923 / 796}},
        "lab_miss": {"lab": -zq},
        "credit_tight": {"credit": -zq},
        "lab_miss_credit_tight": {"lab": -zq, "credit": -zq},
        "lab_beat": {"lab": zq},
        "price_flat": {"price_flat": True},
        "price_high": {"price_u": 0.9},
        "top_of_ranges": {"growth_u": 0.9},
    }
    case_runs = {}
    for name, pin_ in CASES.items():
        case_runs[name] = run21(pin_)
        cases[name] = stats(case_runs[name])

    gm = {"ws21": {"growth": {"2029": trip(g29), "2030": trip(g30)}},
          "chips_flat_1_08": {"growth": {"2029": [1.08, 0.9, 1.28], "2030": [1.08, 0.9, 1.28]}}}
    for name, rr in case_runs.items():
        gm["ws21_" + name] = {"growth": {"2029": trip(rr["growth"]["2029"]), "2030": trip(rr["growth"]["2030"])}}

    groups21 = {
        "IG four (cash flow first)": IG, "Oracle (BBB-)": ["Oracle"],
        "Neoclouds and SpaceX/xAI (levered)": ["Neoclouds", "SpaceX/xAI"],
        "OpenAI and Anthropic direct (equity-funded)": ["OpenAI (direct)", "Anthropic (direct)"],
        "Sovereign, enterprise, other, China": ["Sovereign, enterprise, other", "China (US chips)"]}
    split21 = {y: {g: hround(float(np.median(sum(R21["gw_b"][(b, y)] for b in bs) / R21["gw_raw"][y])), 3)
                   for g, bs in groups21.items()} for y in Y2}
    # money GW in each year from buyers whose capex is tied to lab revenue, weighted by lab loading squared
    lab_w = {y: hround(float(np.median(sum((L[b]["lab"] ** 2) * R21["gw_b"][(b, y)] for b in names) / R21["gw_raw"][y])), 3) for y in Y2}

    blended = {y: R21["spend"][y] / R21["gw_raw"][y] for y in Y2}
    sa_g = {"2029": hround(796 / 758, 3), "2030": hround(923 / 796, 3)}
    sa_raw = {"2029": 796 / 758, "2030": 923 / 796}          # WP109: the draws are compared with the raw growth
    spend_g = {"2029": R21["spend"]["2029"] / R["spend"]["2028"], "2030": R21["spend"]["2030"] / R21["spend"]["2029"]}
    big5_g = {"2029": total_capex(R21, "2029", BIG5) / capex_big5_28,
              "2030": total_capex(R21, "2030", BIG5) / total_capex(R21, "2029", BIG5)}
    nv_g = {"2029": nvrev["2029"] / nvrev28, "2030": nvrev["2030"] / nvrev["2029"]}

    o = {
        "basis": {"draws": N, "seed": W["seed"],
                  "method": "per draw: 2028 WS4c values x buyer growth (IG four: OCF growth x capex/OCF change); AI-IT share, mix and price per GW move on; money growth = buyer GW (raw) y / y-1; levels = k x buyer GW (WS4c calibration)",
                  "unit": "global facility GW of new accelerators; $B nominal"},
        "growth_p10_p50_p90": {"2029": pct(g29, 3), "2030": pct(g30, 3)},
        "growth_for_gap_model_p50_p10_p90": {"2029": trip(g29), "2030": trip(g30)},
        "spearman_growth_2029_2030": hround(spearman(g29, g30), 3),
        "spearman_money28_growth29": hround(spearman(money28, g29), 3),
        "money_gw_p10_p50_p90": {"2028": pct(money28), "2029": pct(m29), "2030": pct(m30)},
        "p_money_below_2028": {"2029": hround(float((m29 < money28).mean()), 3), "2030": hround(float((m30 < money28).mean()), 3)},
        "money_gw_by_platform": {y: {p: pct(k * R21["gw_p"][(p, y)]) for p in ("nvidia", "custom", "amd")} for y in Y2},
        "money_gw_by_buyer_p50": {y: {b: hround(float(np.median(k * R21["gw_b"][(b, y)])), 2) for b in names} for y in Y2},
        "funding_split_of_gw": split21,
        "lab_weighted_share_of_gw": lab_w,
        "capex_by_buyer_p50_b": {y: {b: hround(float(np.median(R21["capex"][(b, y)])), 1) for b in names} for y in Y2},
        "capex_all_buyers_b_p10_p50_p90": {"2028": pct(sum(c28.values()), 0), "2029": pct(total_capex(R21, "2029"), 0), "2030": pct(total_capex(R21, "2030"), 0)},
        "ai_it_share_p50": {y: {b: hround(float(np.median(R21["share"][(b, y)])), 3) for b in names} for y in Y2},
        "ai_it_spend_calibrated_b_p10_p50_p90": {"2028": pct(R["spend"]["2028"] * k, 0), "2029": pct(R21["spend"]["2029"] * k, 0), "2030": pct(R21["spend"]["2030"] * k, 0)},
        "price_per_facility_gw_b": {f"{p}_{y}": pct(R21["price"][(p, y)]) for p in ("nvidia", "custom", "amd") for y in Y2},
        "blended_price_per_gw_b": {y: pct(blended[y]) for y in Y2},
        "nvidia_revenue_funded_b_p10_p50_p90": {"2028": pct(nvrev28, 0), "2029": pct(nvrev["2029"], 0), "2030": pct(nvrev["2030"], 0)},
        "big5": {"capex_2028_b_p10_p50_p90": pct(capex_big5_28, 0),
                 "capex_b_p10_p50_p90": {y: pct(total_capex(R21, y, BIG5), 0) for y in Y2},
                 "ocf_b_p10_p50_p90": {"2028": pct(ocf28, 0), "2029": pct(ocf["2029"], 0), "2030": pct(ocf["2030"], 0)},
                 "funding_gap_b_p10_p50_p90": {"2028": pct(capex_big5_28 - ocf28, 0), "2029": pct(gap_big5["2029"], 0), "2030": pct(gap_big5["2030"], 0)},
                 "p_capex_above_ocf": {y: hround(float((gap_big5[y] > 0).mean()), 3) for y in Y2},
                 "note": "capex minus operating cash flow, before dividends and buybacks; Oracle's OCF follows the IG growth draw"},
        "capacity_check": {"capacity_gw_p10_p50_p90": {"2029": pct(cap29), "2030": pct(cap30)},
                           "p_money_above_capacity": {"2029": hround(float((m29 > cap29).mean()), 3), "2030": hround(float((m30 > cap30).mean()), 3)}},
        "outside_view_checks": {
            "ai_it_spend_growth_p10_p50_p90": {y: pct(spend_g[y], 3) for y in Y2},
            "sa_nov13_accelerator_capex_growth": sa_g,
            "p_spend_growth_below_sa": {y: hround(float((spend_g[y] < sa_raw[y]).mean()), 3) for y in Y2},
            "big5_capex_growth_p10_p50_p90": {y: pct(big5_g[y], 3) for y in Y2},
            "vanguard_consensus_hyperscaler_growth": {"2029": hround(1.1 / 1.2, 3), "2030": hround(1.2 / 1.1, 3)},
            "nvidia_funded_revenue_growth_p10_p50_p90": {y: pct(nv_g[y], 3) for y in Y2},
            "nvidia_street_fy2030_over_fy2029": hround(1089 / 941, 3),
            "nvidia_funded_2029_vs_street_fy2030_b": [hround(float(np.median(nvrev["2029"])), 0), 1089],
            "huang_3_4t_vs_all_buyer_capex_2030_b": [3000, 4000, hround(float(np.median(total_capex(R21, "2030"))), 0)],
        },
        "waterfall_2028_2030_means": waterfall,
        "tornado_money_2030_p50": {"base_p50": hround(base30, 1), "rows": torn},
        "cases": cases,
        "gap_model_cases": gm,
    }
    return o


if P.get("ws21_2029_2030"):
    out["ws21_2029_2030"] = ws21_block(P["ws21_2029_2030"])


# ======================= Vendor lens (2026-12-18, WORKPLAN WP1) =======================
# Each chip vendor's own outlook, on a calendar-year basis, against the spend buyers fund in this model. Its own
# generator and no new draws from rng, so every WS4c and WS21 result above stays the same.
def vendor_lens(V):
    g = np.random.default_rng([int(P["seed"]), 41])
    nvs = pz["nv_share"]
    nvV, bcV, amV = V["nvidia"], V["broadcom"], V["amd"]

    def tg(lmh):
        return tri_from_u(g.random(N), *lmh)

    def custom_spend(r, y, buyers):
        tot = np.zeros(N)
        for b in buyers:
            cs = tri_from_u(U[(b, y, "custom")], *B[b]["custom_share"][y])
            tot += r["spend_b"][(b, y)] * cs * r["k"]
        return tot

    served = bcV["buyers_served"]
    lo_b, hi_b = bcV["plausible_xpu_share_of_custom_cluster"]
    lo_a, hi_a = amV["plausible_share_of_amd_cluster"]
    xpu_sh = tg(bcV["xpu_share_of_ai_revenue"])
    fy29 = two_piece(g.standard_normal(N), *nvV["fy29_total_revenue_b_p10_p50_p90"]) * nvV["dc_share_of_revenue"]
    nv_cy = {"2027": nv_guide * tg(nvV["cy_factor"]["2027"]), "2028": fy29 * tg(nvV["cy_factor"]["2028"])}
    bc_cy = {y: tg(bcV["fy_ai_revenue_b"][y]) * tg(bcV["cy_factor"][y]) for y in ("2027", "2028")}
    am_rev = {y: tg(amV["ai_gpu_revenue_b"][y]) for y in ("2026", "2027")}
    phys = {"2027": phys27, "2028": cap28}
    res = {"basis": V["_about"], "years": {}}

    # 2026, the calibration year: what each vendor booked against what buyers fund in the model
    f26_nv = R["spend_p"][("nvidia", "2026")] * k
    f26_am = R["spend_p"][("amd", "2026")] * k
    f26_tot = R["spend"]["2026"] * k
    vend26 = nvV["cy2026_dc_revenue_b"] + bcV["cy2026_ai_revenue_b"] + am_rev["2026"]
    res["2026_check"] = {
        "nvidia_booked_over_funded_p10_p50_p90": pct(nvV["cy2026_dc_revenue_b"] / (f26_nv * nvs), 3),
        "amd_ai_gpu_share_of_funded_amd_cluster_p10_p50_p90": pct(am_rev["2026"] / f26_am, 3),
        "vendor_ai_revenue_b_p50": hround(float(np.median(vend26)), 0),
        "vendor_take_of_funded_ai_it_spend_p10_p50_p90": pct(vend26 / f26_tot, 3),
    }
    for y in ("2027", "2028"):
        f_nv = R["spend_p"][("nvidia", y)] * k
        f_cu = R["spend_p"][("custom", y)] * k
        f_tot = R["spend"][y] * k
        f_served = custom_spend(R, y, served)
        nv_funded = f_nv * nvs
        gap_nv = nv_cy[y] - nv_funded
        rev_per_gw = pz[("nvidia", y)] * nvs
        gw_funded = R["money"][y]
        gw_if_met = gw_funded + np.maximum(gap_nv, 0) / rev_per_gw
        bc_xpu = bc_cy[y] * xpu_sh
        sh_served = bc_xpu / f_served
        yy = {
            "nvidia": {
                "outlook_cy_b_p10_p50_p90": pct(nv_cy[y], 0),
                "funded_b_p10_p50_p90": pct(nv_funded, 0),
                "outlook_over_funded_p10_p50_p90": pct(nv_cy[y] / nv_funded, 3),
                "p_outlook_above_funded": hround(float((gap_nv > 0).mean()), 3),
                "nvidia_share_of_cluster_needed_p10_p50_p90": pct(nv_cy[y] / f_nv, 3),
                "nvidia_share_of_cluster_in_model": nvV.get("share_note", "WS4c draw 0.72 / 0.78 / 0.84"),
                "gw_outlook_p10_p50_p90": pct(nv_cy[y] / rev_per_gw),
                "gw_funded_p10_p50_p90": pct(k * R["gw_p"][("nvidia", y)]),
            },
            "broadcom": {
                "ai_revenue_cy_b_p10_p50_p90": pct(bc_cy[y], 0),
                "xpu_revenue_cy_b_p10_p50_p90": pct(bc_xpu, 0),
                "custom_spend_of_buyers_served_b_p10_p50_p90": pct(f_served, 0),
                "custom_spend_all_buyers_b_p10_p50_p90": pct(f_cu, 0),
                "xpu_share_of_served_custom_spend_p10_p50_p90": pct(sh_served, 3),
                "xpu_share_of_all_custom_spend_p10_p50_p90": pct(bc_xpu / f_cu, 3),
                "plausible_band": [lo_b, hi_b],
                "p_share_above_band": hround(float((sh_served > hi_b).mean()), 3),
                "p_share_below_band": hround(float((sh_served < lo_b).mean()), 3),
            },
            "total": {
                "funded_ai_it_spend_b_p10_p50_p90": pct(f_tot, 0),
                "needed_if_nvidia_outlook_met_b_p10_p50_p90": pct(f_tot + np.maximum(gap_nv, 0), 0),
                "money_gw_funded_p10_p50_p90": pct(gw_funded),
                "money_gw_if_nvidia_outlook_met_p10_p50_p90": pct(gw_if_met),
                "physical_ceiling_gw_p10_p50_p90": pct(phys[y]),
                "p_gw_if_met_above_physical": hround(float((gw_if_met > phys[y]).mean()), 3),
                "price_rise_per_gw_to_fit_physical_p50": hround(float(np.median(np.maximum(gw_if_met / phys[y], 1.0))) - 1, 3),
            },
        }
        if y == "2027":
            vend27 = nv_cy[y] + bc_cy[y] + am_rev[y]
            yy["amd"] = {
                "ai_gpu_revenue_b_p10_p50_p90": pct(am_rev[y], 0),
                "funded_amd_cluster_spend_b_p10_p50_p90": pct(R["spend_p"][("amd", y)] * k, 0),
                "ai_gpu_share_of_funded_amd_cluster_p10_p50_p90": pct(am_rev[y] / (R["spend_p"][("amd", y)] * k), 3),
                "plausible_band": [lo_a, hi_a],
                "p_share_above_band": hround(float((am_rev[y] / (R["spend_p"][("amd", y)] * k) > hi_a).mean()), 3),
            }
            yy["total"].update({
                "vendor_ai_revenue_b_p10_p50_p90": pct(vend27, 0),
                "vendor_ai_revenue_growth_p10_p50_p90": pct(vend27 / vend26 - 1, 3),
                "funded_ai_it_spend_growth_p10_p50_p90": pct(f_tot / f26_tot - 1, 3),
                "vendor_take_of_funded_ai_it_spend_p10_p50_p90": pct(vend27 / f_tot, 3),
            })
        res["years"][y] = yy

    # capex scale on every buyer that funds the calendar-year Nvidia outlook at the median (same method as
    # capex_needed_to_fund_nvidia_fy28_guide, which uses the fiscal-year guide)
    def scale_for(y):
        lo_f, hi_f = 0.8, 2.5
        for _ in range(30):
            mid = 0.5 * (lo_f + hi_f)
            rr = run(U, Upr, None, {("*", y): mid})
            gm = float(np.median(nv_cy[y] - rr["spend_p"][("nvidia", y)] * rr["k"] * rr["prices"]["nv_share"]))
            lo_f, hi_f = (mid, hi_f) if gm > 0 else (lo_f, mid)
        f = 0.5 * (lo_f + hi_f)
        rr = run(U, Upr, None, {("*", y): f})
        return {"capex_scale_on_all_buyers": hround(f, 3),
                "ai_it_spend_calibrated_b_p50": hround(float(np.median(rr["spend"][y] * rr["k"])), 0),
                "money_gw_p50": hround(float(np.median(rr["money"][y])), 1),
                "p_money_above_physical": hround(float((rr["money"][y] > phys[y]).mean()), 3)}
    res["capex_scale_to_fund_nvidia_outlook"] = {
        "2027": scale_for("2027"),
        "2028": {**scale_for("2028"), "note": "2028 capex only; 2027 stays at the base draw"},
    }
    return res


if P.get("vendor_outlooks"):
    out["vendor_lens"] = vendor_lens(P["vendor_outlooks"])

with open(out_path, "w") as f:
    json.dump(out, f, indent=1)

print("2026 calibration: raw buyer GW", out["calibration_2026"]["raw_buyer_gw_p10_p50_p90"], "| chip26", pct(chip26), "| k", pct(k, 3))
print("  raw AI-IT spend 2026", pct(R["spend"]["2026"], 0), "| Nvidia-cluster", pct(R["spend_p"][("nvidia", "2026")], 0),
      "| implied Nvidia rev", pct(R["spend_p"][("nvidia", "2026")] * pz["nv_share"], 0))
print("  raw GW by platform 2026", out["calibration_2026"]["gw_by_platform_raw_2026"])
print("prices:", out["price_per_facility_gw_b"])
print("blended price:", out["blended_price_per_gw_b"])
print("AI-IT spend:", out["ai_it_spend_b"])
print("money GW:", out["money_gw"])
print("money by platform:", out["money_gw_by_platform"])
print("funding split:", split)
for kk, vv in out["y2027"].items():
    if kk not in ("waterfall_means", "tornado_p50"):
        print(" 2027", kk, vv)
print(" waterfall", waterfall27)
for t in torn:
    print(" tornado", t)
for kk, vv in out["y2028"].items():
    print(" 2028", kk, vv)
print("for chip model:", out["for_chip_model"])
for kk, vv in cases.items():
    print("case", kk, vv)
print("fund Nvidia guide:", fund_guide)
print("by buyer 2027 GW p50:", out["money_gw_by_buyer_p50"]["2027"])
print("by buyer 2027 spend p50:", out["ai_it_spend_by_buyer_p50_b"]["2027"])

if "vendor_lens" in out:
    vl = out["vendor_lens"]
    print("vendor lens 2026 check:", vl["2026_check"])
    for y, yy in vl["years"].items():
        for part, d in yy.items():
            print(" vendor lens", y, part, d)
    print(" vendor lens capex scale:", vl["capex_scale_to_fund_nvidia_outlook"])

if "ws21_2029_2030" in out:
    w21 = out["ws21_2029_2030"]
    print("WS21 growth p10/p50/p90:", w21["growth_p10_p50_p90"], "| spearman g29-g30", w21["spearman_growth_2029_2030"],
          "| money28-g29", w21["spearman_money28_growth29"])
    print("WS21 money GW:", w21["money_gw_p10_p50_p90"], "| P(below 2028):", w21["p_money_below_2028"])
    print("WS21 by platform:", w21["money_gw_by_platform"])
    print("WS21 capex all buyers:", w21["capex_all_buyers_b_p10_p50_p90"])
    print("WS21 capex by buyer p50:", w21["capex_by_buyer_p50_b"])
    print("WS21 AI-IT spend:", w21["ai_it_spend_calibrated_b_p10_p50_p90"])
    print("WS21 prices:", w21["price_per_facility_gw_b"], "| blended", w21["blended_price_per_gw_b"])
    print("WS21 Nvidia funded:", w21["nvidia_revenue_funded_b_p10_p50_p90"])
    print("WS21 big5:", w21["big5"])
    print("WS21 capacity:", w21["capacity_check"])
    print("WS21 split:", w21["funding_split_of_gw"], "| lab-weighted:", w21["lab_weighted_share_of_gw"])
    for kk, vv in w21["outside_view_checks"].items():
        print(" WS21 check", kk, vv)
    print("WS21 waterfall:", w21["waterfall_2028_2030_means"])
    for t in w21["tornado_money_2030_p50"]["rows"]:
        print(" WS21 tornado", t)
    for kk, vv in w21["cases"].items():
        print(" WS21 case", kk, vv)
