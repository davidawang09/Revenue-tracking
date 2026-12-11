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

Usage: python3 -I supply/money/build_money.py supply/money/inputs/money_inputs.json \
           model/results/chip_inputs_v4_1.json supply/hbm/out/hbm_balance.json supply/money/out/money_balance.json
The chip file must be a physical-only one (v4.1, no money cap): from v4.2 on, model/results/chip_inputs_v4.json
already holds the money ceiling, so comparing money with it would be circular. The script stops if it gets one.

Cases (section 'cases'): Big-4 capex at the top of the range (= Morgan Stanley Nov-2026), at the bottom of the
range, levered and equity-funded buyers at the top, and the 2027 capex scale that funds Nvidia's FY28 guide.
"""
import json, math, sys
import numpy as np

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
    return [round(float(v), nd) for v in np.percentile(x, [10, 50, 90])]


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
    split[y] = {g: round(float(np.median(sum(R["gw_b"][(b, y)] for b in bs) / tot)), 3) for g, bs in groups.items()}

# ---------------- tornado on the 2027 money ceiling (p50) ----------------
base_p50 = float(np.median(money27))
torn = []


def tornado(label, pin_lo, pin_hi):
    lo = float(np.median(run(U, Upr, pin_lo)["money"]["2027"]))
    hi = float(np.median(run(U, Upr, pin_hi)["money"]["2027"]))
    torn.append({"input": label, "at_low": round(lo, 1), "at_high": round(hi, 1), "swing": round(abs(hi - lo), 1)})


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
        "p_money_below_physical_2027": round(float((m27 < phys27).mean()), 3),
        "p_money_below_capacity_2028": round(float((m28 < cap28).mean()), 3),
        "chips_2027_with_money_cap_p50": round(float(np.median(np.minimum(chip27, m27))), 1),
        "chips_2028_with_money_cap_p50": round(float(np.median(np.minimum(cap28, m28))), 1),
        "nvidia_revenue_buyers_fund_2027_b_p10_p50_p90": pct(nvr, 0),
        "p_nvidia_guide_above_funded": round(float((nv_guide > nvr).mean()), 3),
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
    "capex_scale_on_all_2027_buyers": round(f_nv, 3),
    "ai_it_spend_2027_calibrated_b_p50": round(float(np.median(rr["spend"]["2027"] * rr["k"])), 0),
    "money_2027_gw_p50": round(float(np.median(rr["money"]["2027"])), 1),
    "p_money_below_physical_2027": round(float((rr["money"]["2027"] < phys27).mean()), 3),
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
    {"step": "2026 shipments (calibration)", "gw": round(w0, 1)},
    {"step": "Capex growth 2026 -> 2027", "delta_gw": round(w1 - w0, 1)},
    {"step": "Change in AI-IT share of capex", "delta_gw": round(w2 - w1, 1)},
    {"step": "Shift to custom chips and AMD", "delta_gw": round(w3 - w2, 1)},
    {"step": "Higher price per GW (Rubin, HBM, wafers, DRAM)", "delta_gw": round(w4 - w3, 1)},
    {"step": "2027 money ceiling (mean)", "gw": round(w4, 1)},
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
    "ai_it_spend_by_buyer_p50_b": {y: {b: round(float(np.median(R["spend_b"][(b, y)])), 1) for b in names} for y in YEARS},
    "ai_it_spend_by_buyer_calibrated_p50_b": {y: {b: round(float(np.median(k * R["spend_b"][(b, y)])), 1) for b in names} for y in YEARS},
    "money_gw": {y: pct(R["money"][y]) for y in YEARS},
    "money_gw_by_platform": {y: {p: pct(k * R["gw_p"][(p, y)]) for p in ("nvidia", "custom", "amd")} for y in YEARS},
    "money_gw_by_buyer_p50": {y: {b: round(float(np.median(k * R["gw_b"][(b, y)])), 2) for b in names} for y in YEARS},
    "funding_split_of_gw": split,
    "y2027": {
        "money_gw_p10_p50_p90": pct(money27),
        "lowest_physical_ceiling_p10_p50_p90": pct(phys27),
        "chips_v41_p10_p50_p90": pct(chip27),
        "p_money_below_physical": round(float((money27 < phys27).mean()), 3),
        "p_money_below_chips_v41": round(float((money27 < chip27).mean()), 3),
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
        "p_nvidia_guide_above_funded": round(float((nv_gap > 0).mean()), 3),
        "waterfall_means": waterfall27,
        "tornado_p50": {"base_p50": round(base_p50, 1), "rows": torn},
    },
    "y2028": {
        "money_gw_p10_p50_p90": pct(money28),
        "capacity_ceiling_p10_p50_p90": pct(cap28),
        "p_money_below_capacity": round(float((money28 < cap28).mean()), 3),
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
        "rho_2027_2028": round(float(2 * math.sin(math.pi * spearman(money27, money28) / 6)), 3),
        "note": "copy into the 'money' block of model/inputs/chip_inputs_v4.json (p10, p50, p90; rho = Gaussian-copula correlation from the Spearman rank correlation)",
    },
}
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
