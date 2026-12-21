"""WP98 (2026-12-19): the January 2027 capex guides as a reading. Which guide sum turns 2027 or 2028?

Alphabet, Amazon, Meta and Microsoft give their 2027 capex plans between late January and early February 2027. The sum of
the four (each on the company's own definition, Microsoft's put on a calendar year; the basis of the money model) is the
first hard reading of the money side. This script asks what each sum does to the reconciled call. No number of the model moves.

How. The four chip worlds of the reconciliation need different capex for 2027 [E]:
  low and ours: the money model's own draws (supply/money/build_money.py, WS4c);
  money x 1.3: 1.3 x those draws (buyers spend 30% more, as in the world's definition);
  at capacity: the capex that just funds the 2027 chips at the physical ceilings, per draw: our capex x max(1, chips at the
  physical ceilings / money ceiling), at unchanged shares, mix and prices. A sensitivity keeps our capex in this world.
The guide sum G links to the chip draws through the 2027 money ceiling: in the money model the normal scores of G and of the
2027 money ceiling correlate at rho (0.70); the 2028 ceiling adds nothing once the 2027 one is known (checked). The chip
model (model/chip_inputs_v4.py) carries that 2027 score per draw, so each chip draw gets a distribution of G. The gap model's
runs are joined to the chip draws by rank (20 x 20 bins of the 2027 and 2028 chip ranks; 2027 only for at capacity, whose 2028
does not depend on money). A guide is read as G_guide = G_actual x exp(mu + s_g e): s_g = 5% central (3% and 10% as
sensitivities); mu = 0 (the guide is the year's capex) or log(0.9) (the guides run 10% below the year's actual) [E].
Prior: the reconciled weights. Two readings [E]:
  A (central): the guide moves chips only. Each chip world's chip triple moves to its posterior given the guide (weighted
  percentiles of the chip draws), the gap model re-runs with the power draws unchanged, and the chip-world weights move by
  the mean likelihood. This is the method of WP62's money ladder. A January guide changes chip orders within the year, while
  most of the power that switches on in 2027 is built or under way [I].
  B (bound): the guide moves chips and power together. Posterior over (world, run) pairs, as in WP97 Part B; the runs carry
  the gap model's link between the chip and power draws (0.3), so a weak guide also means slower power.
WP120 (2026-12-21): reading B rides on the gap model's chip-power link, so its 2027 result moves with that link. At the
stored links (0.3) no sum on the grid turns 2027 (the share peaks just under one half); at the ends of the links' ranges
(rebuild/book_links_check.py) 2027 can turn, and the script then records the turn instead of stopping. The text names the
link the gap model runs with.
A joint table adds WP97's 2027 power count to each reading. Runtime: about 7-8 minutes (reading A re-runs the 20 cells for
each guide sum it reads).

To get the draws, the script executes three model scripts up to the line before each writes its output (nothing is written):
supply/money/build_money.py, model/chip_inputs_v4.py and model/gap_model_v4.py. It checks the money ceilings against
supply/money/out/money_balance.json, the chip triples against model/results/chip_inputs_v4.json, and each of the 20 cells
against model/results/gap_results_v4.json.

Usage: python3 -I recon/capex_guide_reading.py . recon/out/capex_guide_reading.json recon/out/capex_guide_reading.md
       (the first argument is the folder that holds recon/, model/ and supply/)
Storage: 4 decimals (the rounding rule of WP93). Text is built from the raw values.
"""
import json, math, os, sys
import numpy as np
from statistics import NormalDist
from decimal import Decimal, ROUND_HALF_UP
import os as _os, sys as _sys  # noqa: E401  WP109: one rounding rule for every script
_sys.path.insert(0, _os.path.join(_os.path.dirname(_os.path.abspath(__file__)), "..", "lib"))
from hround import hround, hq  # noqa: E402  (lib/hround.py: round half-up on a tie, as the doc does)

root, out_path, md_path = sys.argv[1:4]


def P_(rel):
    return os.path.join(root, rel)


DB = json.load(open(P_("recon/inputs/outside_reports.json"), encoding="utf-8"))
GAP = json.load(open(P_("model/results/gap_results_v4.json")))
CIO = json.load(open(P_("model/results/chip_inputs_v4.json")))
MB = json.load(open(P_("supply/money/out/money_balance.json")))
WB = json.load(open(P_("recon/out/weights_breakeven.json"), encoding="utf-8"))
MI = json.load(open(P_("supply/money/inputs/money_inputs.json")))
YEARS = GAP["years"]
CELLS = GAP["recon_grid"]["cells"]
W = DB["weights"]["reconciled"]
PW, CW = list(W["power"]), list(W["chips"])
assert PW == GAP["recon_grid"]["power_worlds"] and CW == GAP["recon_grid"]["chip_worlds"]
AMPLE = DB["four_worlds"]["chips"]["ample"]
BIG4 = ["Alphabet", "Amazon", "Microsoft", "Meta"]
ND = NormalDist()
Phi = np.vectorize(ND.cdf)
Pinv = np.vectorize(ND.inv_cdf)
NBIN = 20
S_G = (0.03, 0.05, 0.10)
S_CENTRAL = 0.05
MU = {"face": 0.0, "guides_10pct_low": math.log(0.9)}
S_M = 0.15                                     # WP97's central count error
X_FACTOR = 1.3                                 # the money x 1.3 world
GRID = [900.0 + 5.0 * i for i in range(121)]   # $900B-1,500B
SHOW = [950.0, 1000.0, 1055.0, 1100.0, 1150.0, 1200.0, 1225.0, 1250.0, 1300.0, 1400.0]
JOINT_G = [None, 1000.0, 1100.0, 1200.0, 1300.0]
JOINT_R = [None, 20.0, 23.0, 26.0, 29.0]


class Stored(float):
    """WP108: a four-decimal store that keeps the raw value it came from. json writes the stored value and the sums
    below use it as before; the markdown rounds once from .raw (0.6350 from 0.634975 shows 63%, not 64%)."""
    __slots__ = ("raw",)


def r4(x):
    if x is None:
        return None
    s = Stored(hround(float(x) + 0.0, 4))
    s.raw = getattr(x, "raw", float(x))
    return s


def _raw(x):
    """The raw value behind a store (WP108), as a Decimal."""
    return Decimal(repr(float(getattr(x, "raw", x))))


def _hu(d, places):
    q = hq(d, Decimal(1).scaleb(-places))
    return abs(q) if q == 0 else q


def nscore(x):
    return Pinv((np.argsort(np.argsort(x)) + 0.5) / len(x))


def run_prefix(path, mark, argv, name):
    """Execute a model script up to (not including) the line that starts its output block; nothing is written."""
    src = open(path).read()
    assert src.count(mark) == 1, "the marker line of %s moved; update it" % path
    ns = {"__file__": path, "__name__": name}
    old = sys.argv
    sys.argv = [path] + argv
    try:
        exec(compile(src[:src.index(mark)], path, "exec"), ns)
    finally:
        sys.argv = old
    return ns


# ---------------------------------------------------------------- 1. the money model: the guide sum G and its link
MON = run_prefix(P_("supply/money/build_money.py"),
                 '# ---------------- physical ceilings and model chips (v4.1) for comparison ----------------',
                 [P_("supply/money/inputs/money_inputs.json"), P_("model/results/chip_inputs_v4_1.json"),
                  P_("supply/hbm/out/hbm_balance.json"), "/nonexistent/never_written.json"], "money_prefix")
m27, m28 = MON["money27"], MON["money28"]
for arr, key in ((m27, "ceiling_2027"), (m28, "ceiling_2028")):
    got = [hround(float(v), 2) for v in np.percentile(arr, [10, 50, 90])]
    assert got == MB["for_chip_model"][key], (key, got)
B = MON["B"]
G27 = sum(MON["tri_from_u"](MON["U"][(b, "2027", "capex")], *B[b]["capex_b"]["2027"]) for b in BIG4)
TRI = {k: sum(MI["buyers"][b]["capex_b"]["2027"][i] for b in BIG4) for i, k in enumerate(("low", "mode", "high"))}
assert TRI == {"low": 910, "mode": 1055, "high": 1225}, TRI
assert G27.min() >= TRI["low"] and G27.max() <= TRI["high"]
zG, z27, z28 = nscore(G27), nscore(m27), nscore(m28)
RHO = float(np.corrcoef(zG, z27)[0, 1])
SE = math.sqrt(1 - RHO * RHO)
beta = np.linalg.lstsq(np.vstack([z27, z28]).T, zG, rcond=None)[0]
assert abs(beta[1]) < 0.02, beta          # the 2028 ceiling adds nothing once the 2027 one is known
dec = np.argsort(np.argsort(z27)) * 10 // len(z27)
fit = [{"decile": d, "z27_mean": r4(z27[dec == d].mean()), "zG_mean": r4(zG[dec == d].mean()), "zG_pred": r4(RHO * z27[dec == d].mean()),
        "resid_sd": r4(np.std(zG[dec == d] - RHO * z27[dec == d]))} for d in range(10)]
assert max(abs(f["zG_mean"] - f["zG_pred"]) for f in fit) < 0.06
GS = np.sort(G27)
QP = (np.arange(len(GS)) + 0.5) / len(GS)


def QG(u):
    return np.interp(u, QP, GS)


LINK = {"rho_zG_z2027": r4(RHO), "resid_sd": r4(SE), "beta_on_2027_and_2028_scores": [r4(beta[0]), r4(beta[1])],
        "corr_zG_z2028": r4(np.corrcoef(zG, z28)[0, 1]), "fit_by_decile_of_2027_money": fit,
        "g_sum_ours_p1_p10_p50_p90_p99": [r4(v) for v in np.percentile(G27, [1, 10, 50, 90, 99])],
        "g_sum_min_max": [r4(G27.min()), r4(G27.max())], "triangle_sum_low_mode_high": TRI,
        "basis": "G = the sum of the four companies' 2027 capex draws in the money model (supply/money/build_money.py, 50,000 "
                 "draws); scores are normal scores of ranks. One Gaussian link on the 2027 money score: z_G = rho z_2027 + "
                 "resid. The 2028 coefficient is near 0, so the 2028 ceiling adds nothing once the 2027 one is known."}

# ---------------------------------------------------------------- 2. the chip model: chips per world and the capex each draw needs
CHP = run_prefix(P_("model/chip_inputs_v4.py"), "\nout = {\n",
                 [P_("supply/accelerators/out/plan_2027.json"), P_("supply/hbm/out/hbm_balance.json"),
                  P_("model/inputs/chip_inputs_v4.json"), "/nonexistent/never_written.json"], "chip_prefix")
trip = CHP["triple"]
mt, f_sg = CHP["mt"], CHP["f_sg"]
c = CHP
low27 = np.minimum.reduce([c["purchases"], c["hbm_cap"], c["cowos_cap"], c["sub_cap"] * f_sg, c["logic_cap"], c["money27"] * mt["2027"]])
low28 = np.minimum(c["cap28"], c["money28"] * mt["2028"])
x27 = np.minimum.reduce([c["purchases"], c["hbm_cap"], c["cowos_cap"], c["sub_cap"], c["logic_cap"], c["money27"] * X_FACTOR])
x28 = np.minimum(c["cap28"], c["money28"] * X_FACTOR)
for got, want in ((trip(c["chip27"]), CIO["chip27"]), (trip(c["chip28"]), CIO["chip28"]), (trip(low27), CIO["low_2027"]["chip27"]),
                  (trip(low28), CIO["low_2027"]["chip28"]), (trip(x27), CIO["recon_money"]["x1_3"]["chip27"]),
                  (trip(x28), CIO["recon_money"]["x1_3"]["chip28"]), (trip(c["plan_capped"]), CIO["chip27_plan_capped"])):
    assert got == want, (got, want)
assert CIO["recon_money"]["x1_3"]["factor"] == X_FACTOR
zm = c["zm"]
XK, WK = np.polynomial.hermite_e.hermegauss(30)
WK = WK / WK.sum()
GT = QG(Phi(RHO * zm[:, None] + SE * XK[None, :]))          # chip draws x nodes: the capex sum each draw implies (ours)
CAPF = np.maximum(1.0, c["plan_capped"] / c["money27"])       # at capacity: the capex that just funds 2027 at the ceilings
LG0, LG1, DLG = math.log(600.0), math.log(2800.0), 0.002
NG = int((LG1 - LG0) / DLG) + 1
GX = LG0 + DLG * (np.arange(NG) + 0.5)


def rank_bin(x):
    return (np.argsort(np.argsort(x)) * NBIN // len(x)).astype(int)


def hist(bins, lgt):
    gi = ((lgt - LG0) / DLG).astype(int)
    assert gi.min() >= 0 and gi.max() < NG
    h = np.bincount((bins[:, None] * NG + gi).ravel(), weights=np.broadcast_to(WK, lgt.shape).ravel(),
                    minlength=NBIN * NBIN * NG).reshape(NBIN * NBIN, NG)
    cnt = np.bincount(bins, minlength=NBIN * NBIN)
    out = np.empty_like(h)
    for i in range(NBIN):                                     # thin bins (< 20 draws) take their 2027-rank row
        row = h[i * NBIN:(i + 1) * NBIN].sum(axis=0)
        row = row / row.sum()
        for j in range(i * NBIN, (i + 1) * NBIN):
            out[j] = row if cnt[j] < 20 else h[j] / h[j].sum()
    return out, cnt


WORLD_DRAWS = {"low": (low27, low28, np.ones_like(zm)), "ours": (c["chip27"], c["chip28"], np.ones_like(zm)),
               "money_x1_3": (x27, x28, np.full_like(zm, X_FACTOR)), "at_capacity": (c["plan_capped"], None, CAPF)}
HN, THIN = {}, {}
IMPLIED = {}
for w, (a27, a28, f) in WORLD_DRAWS.items():
    bins = rank_bin(a27) * NBIN + (rank_bin(a28) if a28 is not None else 0)
    lg = np.log(GT * f[:, None])
    HN[w], cnt = hist(bins, lg)
    THIN[w] = cnt
    srt = np.argsort(lg.ravel())
    cw = np.cumsum(np.broadcast_to(WK, lg.shape).ravel()[srt]) / len(zm)
    IMPLIED[w] = [r4(math.exp(lg.ravel()[srt][np.searchsorted(cw, q)])) for q in (0.1, 0.5, 0.9)]
HN_ALT = dict(HN)
HN_ALT["at_capacity"], _ = hist(rank_bin(c["plan_capped"]) * NBIN, np.log(GT))
lg = np.log(GT)
srt = np.argsort(lg.ravel())
cw = np.cumsum(np.broadcast_to(WK, lg.shape).ravel()[srt]) / len(zm)
IMPLIED["at_capacity_no_extra_capex"] = [r4(math.exp(lg.ravel()[srt][np.searchsorted(cw, q)])) for q in (0.1, 0.5, 0.9)]

# ---------------------------------------------------------------- 3. the gap model: re-run the 20 cells, runs by rank bin
model_path = P_("model/gap_model_v4.py")
GNS = run_prefix(model_path, '    RECON_GRID = {"power_worlds": list(_pw), "chip_worlds": list(_cw)', [], "gap_model_prefix")
simulate, variant, _pw, _cw, Z = GNS["simulate"], GNS["variant"], GNS["_pw"], GNS["_cw"], GNS["Z"]
assert list(_pw) == PW and list(_cw) == CW
RY = GNS["RHO_YEARS"]
b27 = np.minimum((Phi(Z["chip"][:, 1]) * NBIN).astype(int), NBIN - 1)
NR, MR = {}, {}
CHECK = []
RUNBINS, BINDS, XPOW = {}, {}, {}
for p, pk in _pw.items():
    for cc, ck in _cw.items():
        v = variant(**pk, **ck)
        r = simulate(v)
        binds = r["gap"] < 0
        for t in range(5):
            ref = CELLS[p][cc][t]
            got = [hround(float(binds[:, t].mean()), 3), hround(float(np.percentile(r["total_on"][:, t], 50)), 1),
                   hround(float(np.percentile(r["chip_global"][:, t], 50)), 1)]
            assert got == [ref["p_chips_bind"], ref["total_on"][1], ref["chip_global"][1]], (p, cc, YEARS[t], got)
        if v.get("chip28"):
            assert cc != "at_capacity"
            bb = min(v["rho28"] / RY, 0.99)
            u28 = Phi(bb * Z["chip"][:, 2] + math.sqrt(1 - bb * bb) * Z["g"][:, 2])
            bins = b27 * NBIN + np.minimum((u28 * NBIN).astype(int), NBIN - 1)
        else:
            assert cc == "at_capacity"
            bins = b27 * NBIN
        CHECK.append(p + "/" + cc)
        NR[(p, cc)] = np.bincount(bins, minlength=NBIN * NBIN).astype(float)
        for t in range(5):
            MR[(p, cc, t)] = np.bincount(bins, weights=binds[:, t].astype(float), minlength=NBIN * NBIN)
        RUNBINS[(p, cc)], BINDS[(p, cc)], XPOW[(p, cc)] = bins, binds, r["total_on"][:, 1]
NRUN = float(NR[("ours", "ours")].sum())
THIN_RUNS = {w: r4(NR[("ours", w)][(THIN[w] < 20) & (NR[("ours", w)] > 0)].sum() / NRUN) for w in CW}


def blend(t):
    """The reconciled blend, from the six-decimal copies of the run shares (gap results raw6, WP111)."""
    return sum(W["power"][p] * W["chips"][cc] * CELLS[p][cc][t]["raw6"]["p_chips_bind"] for p in PW for cc in CW)


def like(h, g, sg, mu):
    return h @ np.exp(-0.5 * ((math.log(g) - mu - GX) / sg) ** 2)


def post(g, sg=S_CENTRAL, mu=0.0, hn=None, world_level=False):
    hn = hn or HN
    num, den, wc = np.zeros(5), 0.0, {}
    for cc in CW:
        lb = like(hn[cc], g, sg, mu)
        if world_level:
            lb = np.full_like(lb, (lb * NR[("ours", cc)]).sum() / NRUN)
        tc = 0.0
        for p in PW:
            w = W["power"][p] * W["chips"][cc]
            d = w * (lb * NR[(p, cc)]).sum()
            den += d
            tc += d
            for t in range(5):
                num[t] += w * (lb * MR[(p, cc, t)]).sum()
        wc[cc] = tc
    return num / den, {k: v / den for k, v in wc.items()}


pb, wc0 = post(1100.0, sg=1e6)            # a flat likelihood gives back the reconciled blend
for t in range(5):
    assert abs(pb[t] - blend(t)) < 0.0006, (t, pb[t], blend(t))     # the cells store 3 decimals
    assert abs(blend(t) - WB["part_a_weights"]["years"][str(YEARS[t])]["p_now"]) < 0.0001
assert all(abs(wc0[k] - W["chips"][k]) < 1e-9 for k in CW)


# ---------------------------------------------------------------- 3b. reading A (central): the guide moves chips only
# A January guide changes chip orders within the year, while most of the power that switches on in 2027 is built or under
# way [I]. So reading A moves each chip world's chip triple to its posterior given the guide and keeps the power draws: the
# method of WP62's money ladder (supply/money/money_ladder.py). Each world's triple moves by (weighted percentile - flat
# percentile) of its chip draws, so with no guide the stored cells come back exactly. Reading B (section 3 above) keeps the
# gap model's link between the chip and power draws (0.3): a weak guide then also means slower power, and the guide moves
# 2027 much less. B is the bound for "a weak guide slows the power build as well".
LGT = {w: np.log(GT * f[:, None]) for w, (_, _, f) in WORLD_DRAWS.items()}
BASE_T = {"low": (CIO["low_2027"]["chip27"], CIO["low_2027"]["chip28"]), "ours": (CIO["chip27"], CIO["chip28"]),
          "money_x1_3": (CIO["recon_money"]["x1_3"]["chip27"], CIO["recon_money"]["x1_3"]["chip28"]),
          "at_capacity": (CIO["chip27_plan_capped"], None)}


def wq(x, w):
    """Weighted P50, P10, P90 (the order of a chip triple), mid-point rule."""
    o = np.argsort(x)
    xs, ws = x[o], w[o]
    cw = (np.cumsum(ws) - 0.5 * ws) / ws.sum()
    return np.interp([0.5, 0.1, 0.9], cw, xs)


FLATQ = {w: (wq(a27, np.ones(len(a27))), None if a28 is None else wq(a28, np.ones(len(a28))))
         for w, (a27, a28, _) in WORLD_DRAWS.items()}
CACHE_A = {}


def cell_a(p, w, t27, t28):
    """One gap-model cell with the given chip triples: P(chips bind) by year, and the same weighted by each 2027 count."""
    key = (p, w, tuple(hround(float(v), 6) for v in t27), None if t28 is None else tuple(hround(float(v), 6) for v in t28))
    if key not in CACHE_A:
        ck = dict(_cw[w])
        ck["chip27"] = tuple(float(v) for v in t27)
        if t28 is not None:
            ck["chip28"] = tuple(float(v) for v in t28)
        r = simulate(variant(**_pw[p], **ck))
        b = (r["gap"] < 0).astype(float)
        x = np.log(r["total_on"][:, 1])
        cnt = {}
        for R in JOINT_R:
            k = np.ones(len(x)) if R is None else np.exp(-0.5 * ((math.log(R) - x) / S_M) ** 2)
            cnt[R] = (float(k.sum()), k @ b)
        CACHE_A[key] = (b.mean(axis=0), cnt)
    return CACHE_A[key]


def post_a(g, sg=S_CENTRAL, mu=0.0, R=None):
    """Reading A: P(chips bind) by year, chip-world weights and posterior chip triples, for guide sum g (None = no guide)."""
    num, den, wc, tri = np.zeros(5), 0.0, {}, {}
    for w, (a27, a28, _) in WORLD_DRAWS.items():
        b27, b28 = np.array(BASE_T[w][0], float), None if BASE_T[w][1] is None else np.array(BASE_T[w][1], float)
        if g is None:
            lw, t27, t28 = 1.0, b27, b28
        else:
            L = np.exp(-0.5 * ((math.log(g) - mu - LGT[w]) / sg) ** 2) @ WK
            lw = float(L.mean())
            t27 = b27 + wq(a27, L) - FLATQ[w][0]
            t28 = None if a28 is None else b28 + wq(a28, L) - FLATQ[w][1]
        tri[w] = (t27, t28)
        wc[w] = 0.0
        for p in PW:
            _, cnt = cell_a(p, w, t27, t28)
            k, kb = cnt[R]
            wt = W["power"][p] * W["chips"][w] * lw
            num += wt * kb
            den += wt * k
            wc[w] += wt * k
    return num / den, {k: v / den for k, v in wc.items()}, tri


for p in PW:                                   # with no guide, reading A returns the stored cells exactly
    for cc in CW:
        pm, _ = cell_a(p, cc, np.array(BASE_T[cc][0], float), None if BASE_T[cc][1] is None else np.array(BASE_T[cc][1], float))
        for t in range(5):
            assert hround(float(pm[t]), 3) == CELLS[p][cc][t]["p_chips_bind"], (p, cc, t, pm[t])
pa0, wa0, _ = post_a(None)
for t in range(5):
    assert abs(pa0[t] - blend(t)) < 0.0006, (t, pa0[t], blend(t))
pa_flat, _, _ = post_a(1100.0, sg=1e6)         # a flat likelihood moves no triple
for t in range(5):
    assert abs(pa_flat[t] - pa0[t]) < 0.0006, (t, pa_flat[t], pa0[t])


def turns(sg, mu, hn=None, world_level=False):
    """First guide sum on the grid (with bisection) where each year crosses 50%, moving away from its prior side."""
    rows = [post(g, sg, mu, hn, world_level)[0] for g in GRID]
    out = {}
    for t in range(5):
        prior = blend(t)
        side = 1.0 if prior >= 0.5 else -1.0
        # years leaning chips turn as G rises (scan up); years leaning power turn as G falls (scan down)
        order = range(len(GRID)) if side > 0 else range(len(GRID) - 1, -1, -1)
        prev, hit = None, None
        for i in order:
            if (rows[i][t] - 0.5) * side <= 0 and prev is not None:
                hit = (prev, i)
                break
            prev = i
        if hit is None:
            out[str(YEARS[t])] = {"turn": None, "p_range_on_grid": [r4(min(r[t] for r in rows)), r4(max(r[t] for r in rows))]}
            continue
        lo, hi = GRID[hit[0]], GRID[hit[1]]
        flo = post(lo, sg, mu, hn, world_level)[0][t] - 0.5
        for _ in range(40):
            mid = 0.5 * (lo + hi)
            fm = post(mid, sg, mu, hn, world_level)[0][t] - 0.5
            if flo * fm <= 0:
                hi = mid
            else:
                lo, flo = mid, fm
        g_turn = 0.5 * (lo + hi)
        beyond = [rows[i][t] for i in range(len(GRID)) if (GRID[i] - g_turn) * side > 0]
        out[str(YEARS[t])] = {"turn": r4(g_turn), "holds_to_grid_end": bool(all((x - 0.5) * side <= 0 for x in beyond)),
                              "p_range_on_grid": [r4(min(r[t] for r in rows)), r4(max(r[t] for r in rows))]}
    return out


TURNS = {}
for sg in S_G:
    for mn, mu in MU.items():
        TURNS["s_g %.2f, %s" % (sg, mn)] = turns(sg, mu)
TURNS["s_g 0.05, face, world level only"] = turns(S_CENTRAL, 0.0, world_level=True)
TURNS["s_g 0.05, face, at capacity needs no extra capex"] = turns(S_CENTRAL, 0.0, hn=HN_ALT)
CENTRAL = TURNS["s_g %.2f, face" % S_CENTRAL]
T28 = CENTRAL["2028"]["turn"]
assert T28 is not None
T27B = CENTRAL["2027"]["turn"]   # None at the stored links (WP98); other link settings can turn 2027 (WP120)
# the low end: does any sum down to $800B turn 2027?
LOW_SCAN = [800.0 + 10.0 * i for i in range(11)]
P27_LOW = [(g, post(g)[0][1]) for g in LOW_SCAN]

ROWS = []
for g in sorted(set(GRID + SHOW)):
    pb, wc = post(g)
    pwl, _ = post(g, world_level=True)
    ROWS.append({"guide_sum_b": g, "p_chips_bind": {str(y): r4(pb[t]) for t, y in enumerate(YEARS)},
                 "p_chips_bind_world_level": {str(y): r4(pwl[t]) for t, y in enumerate(YEARS)},
                 "w_ample": r4(sum(wc[k] for k in AMPLE)), "w_by_chip_world": {k: r4(v) for k, v in wc.items()}})
BYG = {row["guide_sum_b"]: row for row in ROWS}
b_at_turn = post(T28)[1]
wl_turn = TURNS["s_g 0.05, face, world level only"]["2028"]["turn"]
b_at_wl_turn = post(wl_turn, world_level=True)[1]


# ---------------------------------------------------------------- 3c. reading A: rows and turns
GRID_A = [800.0 + 25.0 * i for i in range(29)]       # $800B-1,500B


def pcx(x):
    """Percent with one decimal near the 50% line (a value that a whole number would show as 50%), where a whole
    number would mislead. Rounded half up once from the raw value, and the line is judged on the raw value (WP108)."""
    d = _raw(x) * 100
    return "%s%%" % _hu(d, 1 if Decimal("49.5") <= d < Decimal("50.5") else 0)


def illinois(f, a, b, fa, fb, tol=0.1):
    """Regula falsi with the Illinois step; stops when the bracket is under tol ($B) or |f| < 1e-6."""
    side, c = 0, a
    for _ in range(60):
        c = (a * fb - b * fa) / (fb - fa)
        fc = f(c)
        if abs(fc) < 1e-6:
            break
        if fc * fb > 0:
            b, fb = c, fc
            if side == -1:
                fa /= 2
            side = -1
        else:
            a, fa = c, fc
            if side == 1:
                fb /= 2
            side = 1
        if abs(b - a) < tol:
            break
    return c


RA = {}
for g in sorted(set(GRID_A + SHOW)):
    pa, wc, tri = post_a(g)
    RA[g] = (pa, wc, tri)


def turn_a_grid(t):
    """Reading A, central error: the guide sum where year t crosses 50%, moving away from its prior side."""
    side = 1.0 if blend(t) >= 0.5 else -1.0
    gs = sorted(RA)
    order = gs if side > 0 else gs[::-1]
    prev, hit = None, None
    for g in order:
        if (RA[g][0][t] - 0.5) * side <= 0 and prev is not None:
            hit = (prev, g)
            break
        prev = g
    vals = [RA[g][0][t] for g in gs]
    rng = [r4(min(vals)), r4(max(vals))]
    if hit is None:
        return {"turn": None, "p_range_on_grid": rng}
    a, b = sorted(hit)
    g_turn = illinois(lambda x: post_a(x)[0][t] - 0.5, a, b, RA[a][0][t] - 0.5, RA[b][0][t] - 0.5)
    beyond = [RA[g][0][t] for g in gs if (g - g_turn) * side > 0]
    return {"turn": r4(g_turn), "holds_to_grid_end": bool(all((x - 0.5) * side <= 0 for x in beyond)), "p_range_on_grid": rng}


def turn_a_near(t, sg, g0, step=50.0):
    """Reading A at another guide error: step from g0 until year t crosses 50%, then Illinois. P falls as G rises."""
    f = lambda x: post_a(x, sg)[0][t] - 0.5
    f0, g1 = f(g0), g0
    d = step if f0 > 0 else -step
    for _ in range(12):
        g2 = g1 + d
        f2 = f(g2)
        if f0 * f2 <= 0:
            a, b, fa, fb = (g1, g2, f0, f2) if g1 < g2 else (g2, g1, f2, f0)
            return r4(illinois(f, a, b, fa, fb))
        g1, f0 = g2, f2
    return None


TURNS_A = {"s_g %.2f, face" % S_CENTRAL: {str(y): turn_a_grid(t) for t, y in enumerate(YEARS)}}
T27A, T28A = TURNS_A["s_g %.2f, face" % S_CENTRAL]["2027"]["turn"], TURNS_A["s_g %.2f, face" % S_CENTRAL]["2028"]["turn"]
assert T27A is not None and T28A is not None and T27A < T28A
for sg in S_G:
    if sg != S_CENTRAL:
        TURNS_A["s_g %.2f, face" % sg] = {"2027": {"turn": turn_a_near(1, sg, T27A)}, "2028": {"turn": turn_a_near(2, sg, T28A)}}
# a guide read 10% low (mu = log 0.9) equals the face reading at G / 0.9, so its turns are 0.9 x the face turns
chk = post_a(0.9 * 1100.0, mu=MU["guides_10pct_low"])[0]
assert all(abs(chk[t] - RA[1100.0][0][t]) < 1e-9 for t in range(5))
for sg in S_G:
    face = TURNS_A["s_g %.2f, face" % sg]
    TURNS_A["s_g %.2f, guides_10pct_low" % sg] = {y: {"turn": None if face[y]["turn"] is None else r4(0.9 * face[y]["turn"].raw)}
                                                  for y in ("2027", "2028")}
_, wc27, tri27 = post_a(T27A)
_, wc28, _ = post_a(T28A)
Lo = np.exp(-0.5 * ((math.log(T27A) - LGT["ours"]) / S_CENTRAL) ** 2) @ WK
M27_FLAT, M27_T = float(wq(c["money27"], np.ones(len(zm)))[0]), float(wq(c["money27"], Lo)[0])
WP62 = {"money27_p50_gw_prior": r4(M27_FLAT), "money27_p50_gw_at_turn_2027": r4(M27_T),
        "money27_change_pct_at_turn_2027": r4(M27_T / M27_FLAT - 1.0),
        "ours_chip27_p50_gw_prior": r4(BASE_T["ours"][0][0]), "ours_chip27_p50_gw_at_turn_2027": r4(tri27["ours"][0][0]),
        "w_ample_at_turn_2027": r4(sum(wc27[k] for k in AMPLE)), "w_ample_at_turn_2028": r4(sum(wc28[k] for k in AMPLE)),
        "wp62_money_factor_2027": None, "basis": "WP62's money ladder turns 2027 with a cut in our 2027 money and the weights "
        "fixed; the guide turn cuts our money less and also moves weight off the money-ample worlds."}
try:
    WP62["wp62_money_factor_2027"] = json.load(open(P_("supply/money/out/money_ladder.json")))["room"]["reconciled_2027_to_chips"]["money_factor_2027"]
except (OSError, KeyError):
    pass
ROWS_A = []
for g in sorted(RA):
    pa, wc, tri = RA[g]
    pbb = post(g)[0]
    ROWS_A.append({"guide_sum_b": g, "p_chips_bind": {str(y): r4(pa[t]) for t, y in enumerate(YEARS)},
                   "p_chips_bind_reading_b": {str(y): r4(pbb[t]) for t, y in enumerate(YEARS)},
                   "w_ample": r4(sum(wc[k] for k in AMPLE)), "w_by_chip_world": {k: r4(v) for k, v in wc.items()},
                   "chip27_p50_gw_by_world": {k: r4(v[0][0]) for k, v in tri.items()},
                   "chip28_p50_gw_by_world": {k: (None if v[1] is None else r4(v[1][0])) for k, v in tri.items()}})
BYA = {row["guide_sum_b"]: row for row in ROWS_A}


# ---------------------------------------------------------------- 4. what our weights expect the guide sum to be
def pred_cdf(g, sg=S_CENTRAL, mu=0.0):
    """P(guide sum < g) under the reconciled chip weights (power weights do not move G)."""
    tot = 0.0
    for cc in CW:
        h = (HN[cc] * NR[("ours", cc)][:, None]).sum(axis=0) / NRUN
        z = (math.log(g) - mu - GX) / sg
        tot += W["chips"][cc] * float((h * 0.5 * (1 + np.vectorize(math.erf)(z / math.sqrt(2)))).sum())
    return tot


def pred_q(q, lo=700.0, hi=2400.0):
    for _ in range(60):
        mid = 0.5 * (lo + hi)
        if pred_cdf(mid) < q:
            lo = mid
        else:
            hi = mid
    return 0.5 * (lo + hi)


PRED = {"p10_p50_p90_b": [r4(pred_q(q)) for q in (0.1, 0.5, 0.9)], "p_at_or_above_turn_2028": r4(1 - pred_cdf(T28)),
        "p_at_or_below_1100": r4(pred_cdf(1100.0)), "p_at_or_above_1225": r4(1 - pred_cdf(1225.0)),
        "p_at_or_below_1055": r4(pred_cdf(1055.0)),
        "by_world_p_at_or_above_turn_2028": {}}
for cc in CW:
    h = (HN[cc] * NR[("ours", cc)][:, None]).sum(axis=0) / NRUN
    z = (math.log(T28) - GX) / S_CENTRAL
    PRED["by_world_p_at_or_above_turn_2028"][cc] = r4(1 - float((h * 0.5 * (1 + np.vectorize(math.erf)(z / math.sqrt(2)))).sum()))
PRED["p_at_or_below_turn_2027_a"] = r4(pred_cdf(T27A))
PRED["p_at_or_above_turn_2028_a"] = r4(1 - pred_cdf(T28A))
PRED["by_world_p_at_or_below_turn_2027_a"], PRED["by_world_p_at_or_above_turn_2028_a"] = {}, {}
for cc in CW:
    h = (HN[cc] * NR[("ours", cc)][:, None]).sum(axis=0) / NRUN
    for key, gt, up in (("by_world_p_at_or_below_turn_2027_a", T27A, False), ("by_world_p_at_or_above_turn_2028_a", T28A, True)):
        z = (math.log(gt) - GX) / S_CENTRAL
        below = float((h * 0.5 * (1 + np.vectorize(math.erf)(z / math.sqrt(2)))).sum())
        PRED[key][cc] = r4(1 - below if up else below)

# ---------------------------------------------------------------- 5. joint with WP97's 2027 power count
LIKE_RUN = {}
for g in JOINT_G:
    for cc in CW:
        LIKE_RUN[(g, cc)] = None if g is None else like(HN[cc], g, S_CENTRAL, 0.0)
JN = {(g, R): 0.0 for g in JOINT_G for R in JOINT_R}
JM = {(g, R, t): 0.0 for g in JOINT_G for R in JOINT_R for t in range(5)}
for (p, cc), bins in RUNBINS.items():
    w = W["power"][p] * W["chips"][cc]
    x = XPOW[(p, cc)]
    kr = {R: (np.ones_like(x) if R is None else np.exp(-0.5 * ((math.log(R) - np.log(x)) / S_M) ** 2)) for R in JOINT_R}
    for g in JOINT_G:
        lg_run = np.ones_like(x) if g is None else LIKE_RUN[(g, cc)][bins]
        for R in JOINT_R:
            wr = w * lg_run * kr[R]
            JN[(g, R)] += float(wr.sum())
            for t in range(5):
                JM[(g, R, t)] += float((wr * BINDS[(p, cc)][:, t]).sum())
JOINT = {"s_g": S_CENTRAL, "s_m": S_M, "guides_b": JOINT_G, "counts_gw": JOINT_R, "p_chips_bind": {}}
for t, y in enumerate(YEARS):
    JOINT["p_chips_bind"][str(y)] = [[r4(JM[(g, R, t)] / JN[(g, R)]) for R in JOINT_R] for g in JOINT_G]
for g in JOINT_G[1:]:                                       # guide only = the grid row
    for t in range(5):
        assert abs(JM[(g, None, t)] / JN[(g, None)] - BYG[g]["p_chips_bind"][str(YEARS[t])]) < 0.0001
wb23 = WB["part_b_readings"]["power"]["signposts"]["%.2f" % S_M]["low"]["p_chips_bind"]["2028"]
assert abs(JM[(None, 23.0, 2)] / JN[(None, 23.0)] - wb23) < 0.002, (JM[(None, 23.0, 2)] / JN[(None, 23.0)], wb23)
JOINT_A = {"s_g": S_CENTRAL, "s_m": S_M, "guides_b": JOINT_G, "counts_gw": JOINT_R, "p_chips_bind": {}}
JA = {(g, R): post_a(g, R=R)[0] for g in JOINT_G for R in JOINT_R}
for t, y in enumerate(YEARS):
    JOINT_A["p_chips_bind"][str(y)] = [[r4(JA[(g, R)][t]) for R in JOINT_R] for g in JOINT_G]
for g in JOINT_G[1:]:                                       # guide only = the reading A row
    assert all(abs(JA[(g, None)][t] - RA[g][0][t]) < 1e-9 for t in range(5))
assert abs(JA[(None, 23.0)][2] - wb23) < 0.002, (JA[(None, 23.0)][2], wb23)

# ---------------------------------------------------------------- outputs
SIGN = {"caps_at_or_below_b": 1055.0, "ample_above_b": 1225.0}
READINGS = {"central": "A",
            "A": "The guide moves chips only: each chip world's chip triple moves to its posterior given the guide; the power "
                 "draws stay (the method of WP62's money ladder). A January guide changes chip orders within the year, while "
                 "most of the power that switches on in 2027 is built or under way [I].",
            "B": "The guide moves chips and power together: the gap model's runs are read by their chip ranks, so the gap "
                 "model's link between the chip and power draws (%s) carries a weak guide into slower power as well. The "
                 "bound for 'a weak guide slows the power build too'." % ("%g" % GNS["RHO_CP"])}
OUT = {"basis": {"as_of": DB["as_of"], "inputs": ["recon/inputs/outside_reports.json", "model/results/gap_results_v4.json",
                                                  "model/gap_model_v4.py", "model/chip_inputs_v4.py", "model/results/chip_inputs_v4.json",
                                                  "supply/money/build_money.py", "supply/money/out/money_balance.json",
                                                  "supply/money/inputs/money_inputs.json", "recon/out/weights_breakeven.json",
                                                  "supply/money/out/money_ladder.json"],
                 "what": "The sum of the 2027 capex guides of Alphabet, Amazon, Meta and Microsoft (each on the company's own "
                         "definition; Microsoft's on a calendar year), our basis, $B.",
                 "note": "WP98. Our judgment of the weights [E] is not changed; this file measures what one guide sum does to them "
                         "and to the chips inside each world. The world capex rules and the guide error are [E]."},
       "readings": READINGS, "link": LINK, "implied_capex_by_world_p10_p50_p90_b": IMPLIED,
       "cells_checked": len(CHECK), "runs_per_cell": int(NRUN), "rank_bins": NBIN, "thin_bin_run_share_b": THIN_RUNS,
       "s_g": list(S_G), "s_g_central": S_CENTRAL, "mu": {k: r4(v) for k, v in MU.items()},
       "prior": {"p_chips_bind": {str(y): r4(blend(t)) for t, y in enumerate(YEARS)}, "w_ample": r4(sum(W["chips"][k] for k in AMPLE))},
       "rows": ROWS_A, "turns": {"A": TURNS_A, "B": TURNS},
       "turn_2027_central": T27A, "turn_2028_central": T28A, "check_vs_wp62": WP62,
       "turn_2028_b": r4(T28), "w_ample_at_turn_2028_b": r4(sum(b_at_turn[k] for k in AMPLE)),
       "turn_2028_world_level": wl_turn, "w_ample_at_world_level_turn": r4(sum(b_at_wl_turn[k] for k in AMPLE)),
       "wp97_b_turn_2028": WB["part_a_weights"]["years"]["2028"]["b_turn_at_a_now"],
       "rows_b": ROWS, "p2027_low_scan_b": [{"guide_sum_b": g, "p": r4(v)} for g, v in P27_LOW],
       "signposts": {k: {"guide_sum_b": g, "p_chips_bind": BYA[g]["p_chips_bind"], "w_ample": BYA[g]["w_ample"],
                         "p_chips_bind_reading_b": BYA[g]["p_chips_bind_reading_b"]} for k, g in SIGN.items()},
       "predictive": PRED, "joint_with_power_count": {"A": JOINT_A, "B": JOINT}}
json.dump(OUT, open(out_path, "w", encoding="utf-8"), indent=1, ensure_ascii=False)


def pc(x):
    """Percent, rounded half up once from the raw value (WP108). A value near a rounding edge (its one-decimal
    rounding is x.5) shows that one decimal, as this file always has; the edge is now judged on the raw value."""
    d = _raw(x) * 100
    d1 = _hu(d, 1)
    if abs(d1) % 1 == Decimal("0.5"):
        return "%s%%" % d1
    return "%s%%" % _hu(d, 0)


def bn(x):
    return "-" if x is None else "$%sB" % format(int(_hu(_raw(x), 0)), ",")


NAMES = {"low": "low (memory tax, substrates short)", "ours": "ours", "money_x1_3": "money x 1.3", "at_capacity": "at capacity",
         "at_capacity_no_extra_capex": "at capacity, no extra capex (sensitivity)"}
lk = LINK["g_sum_ours_p1_p10_p50_p90_p99"]
M = ["# The January capex guides as a reading (WP98)", "",
     "As of %s. Written by recon/capex_guide_reading.py; do not edit by hand. [E] throughout: the weights are our judgment, and "
     "this file only measures what one guide sum does to them." % DB["as_of"], "",
     "Reading: the sum of the 2027 capex guides of Alphabet, Amazon, Meta and Microsoft (each on the company's own definition; "
     "Microsoft's on a calendar year). Guide error s_g = %d%% central; the guide is read at face value unless the row says "
     "otherwise." % int(100 * S_CENTRAL + 0.5), "",
     "## 1. The link from the guide sum to chips", "",
     "In the money model the four companies' 2027 capex sums to %s (P10), %s (P50) and %s (P90); %s to %s at P1 and P99. "
     "Its normal score correlates %.2f with the score of the 2027 money ceiling; once that is known, the 2028 ceiling adds "
     "nothing (coefficient %.3f)." % (bn(lk[1]), bn(lk[2]), bn(lk[3]), bn(lk[0]), bn(lk[4]), RHO, beta[1]), "",
     "## 2. The capex each chip world needs for 2027", "", "| Chip world | P10 | P50 | P90 |", "|---|---|---|---|"]
for w, v in IMPLIED.items():
    M.append("| %s | %s | %s | %s |" % (NAMES[w], bn(v[0]), bn(v[1]), bn(v[2])))
M += ["", "## 3. Two readings", "",
      "Reading A (central): " + READINGS["A"], "",
      "Reading B (bound): " + READINGS["B"], "",
      "## 4. What one guide sum does (reading A)", "",
      "Prior (no reading): 2027 %s, 2028 %s; weight on ample money %s." % (pcx(blend(1)), pcx(blend(2)), pc(OUT["prior"]["w_ample"])), "",
      "| Guide sum | Weight on ample money | 2026 | 2027 | 2028 | 2029 | 2030 | Reading B: 2027 | Reading B: 2028 |",
      "|---|---|---|---|---|---|---|---|---|"]
for g in sorted(RA):
    if g < 900.0 or g > 1400.0 or (g % 50.0 and g not in SHOW):
        continue
    row = BYA[g]
    M.append("| %s | %s | %s | %s | %s |" % (bn(g), pc(row["w_ample"]), " | ".join(pcx(row["p_chips_bind"][str(y)]) for y in YEARS),
                                             pcx(row["p_chips_bind_reading_b"]["2027"]), pcx(row["p_chips_bind_reading_b"]["2028"])))
M += ["", "## 5. The guide sum at which each year turns", "", "Reading A (central):", "",
      "| Case | 2027 turns to chips at or below | 2028 turns to power at or above |", "|---|---|---|"]
for k, d in TURNS_A.items():
    M.append("| %s | %s | %s |" % (k, "none" if d["2027"]["turn"] is None else bn(d["2027"]["turn"]),
                                   "none" if d["2028"]["turn"] is None else bn(d["2028"]["turn"])))
cen = TURNS_A["s_g %.2f, face" % S_CENTRAL]
M += ["", "Reading A, central case, all years: " + "; ".join(
          "%s %s" % (y, "none (%s to %s)" % (pcx(cen[str(y)]["p_range_on_grid"][0]), pcx(cen[str(y)]["p_range_on_grid"][1]))
                     if cen[str(y)]["turn"] is None else bn(cen[str(y)]["turn"]) + ("" if cen[str(y)]["holds_to_grid_end"] else " (crosses back)"))
          for y in YEARS) + ". Grid %s to %s." % (bn(GRID_A[0]), bn(GRID_A[-1])), "",
      "Reading B (bound):", "", "| Case | 2026 | 2027 | 2028 | 2029 | 2030 |", "|---|---|---|---|---|---|"]
for k, d in TURNS.items():
    cells = []
    for y in YEARS:
        e = d[str(y)]
        cells.append("none (%s to %s)" % (pcx(e["p_range_on_grid"][0]), pcx(e["p_range_on_grid"][1])) if e["turn"] is None else
                     bn(e["turn"]) + ("" if e["holds_to_grid_end"] else " (crosses back)"))
    M.append("| %s | %s |" % (k, " | ".join(cells)))
M += ["", "Reading B grid: %s to %s; 2027 at low sums: %s. At B's 2028 turn (%s) the weight on ample money is %s; at the world-level "
      "turn (%s) it is %s, against WP97's %s." % (bn(GRID[0]), bn(GRID[-1]), "; ".join("%s %s" % (bn(g), pcx(v)) for g, v in P27_LOW),
                                                 bn(T28), pc(OUT["w_ample_at_turn_2028_b"]), bn(wl_turn),
                                                 pc(OUT["w_ample_at_world_level_turn"]), pc(OUT["wp97_b_turn_2028"])), "",
      "## 6. Check against WP62's money room", "",
      "At reading A's 2027 turn (%s), our 2027 money median falls from %.1f GW to %.1f GW (%s) and the weight on ample money falls "
      "from %s to %s; our 2027 chip median falls from %.1f GW to %.1f GW. WP62 turns 2027 with a money factor of %s and the weights "
      "fixed. At the 2028 turn (%s) the weight on ample money is %s." % (
          bn(T27A), WP62["money27_p50_gw_prior"], WP62["money27_p50_gw_at_turn_2027"],
          "%+.1f%%" % (100 * WP62["money27_change_pct_at_turn_2027"]), pc(OUT["prior"]["w_ample"]), pc(WP62["w_ample_at_turn_2027"]),
          WP62["ours_chip27_p50_gw_prior"], WP62["ours_chip27_p50_gw_at_turn_2027"],
          "n/a" if WP62["wp62_money_factor_2027"] is None else "%.4f" % WP62["wp62_money_factor_2027"],
          bn(T28A), pc(WP62["w_ample_at_turn_2028"])), "",
      "## 7. What our weights expect the guide sum to be", "",
      "P10 %s, P50 %s, P90 %s. Reading A: chance of a sum at or below the 2027 turn %s (by world: %s); at or above the 2028 turn "
      "%s (by world: %s). Reading B: at or above its 2028 turn %s. Chance of %s or less: %s; of %s or less: %s; of %s or more: %s." % (
          bn(PRED["p10_p50_p90_b"][0]), bn(PRED["p10_p50_p90_b"][1]), bn(PRED["p10_p50_p90_b"][2]),
          pc(PRED["p_at_or_below_turn_2027_a"]), ", ".join("%s %s" % (NAMES[k], pc(v)) for k, v in PRED["by_world_p_at_or_below_turn_2027_a"].items()),
          pc(PRED["p_at_or_above_turn_2028_a"]), ", ".join("%s %s" % (NAMES[k], pc(v)) for k, v in PRED["by_world_p_at_or_above_turn_2028_a"].items()),
          pc(PRED["p_at_or_above_turn_2028"]), bn(1055.0), pc(PRED["p_at_or_below_1055"]), bn(1100.0), pc(PRED["p_at_or_below_1100"]),
          bn(1225.0), pc(PRED["p_at_or_above_1225"])), "",
      "## 8. The guides and WP97's 2027 power count together", "",
      "Count error s_m = %.2f; guide error s_g = %.2f. P(chips bind)." % (S_M, S_CENTRAL)]
for lab, J in (("Reading A", JOINT_A), ("Reading B", JOINT)):
    for y in ("2028", "2027"):
        M += ["", "%s, %s:" % (lab, y), "", "| Guide sum | " + " | ".join("no count" if R is None else "count %d GW" % R for R in JOINT_R) + " |",
              "|---|" + "---|" * len(JOINT_R)]
        for i, g in enumerate(JOINT_G):
            M.append("| %s | %s |" % ("no guide" if g is None else bn(g), " | ".join(pcx(v) for v in J["p_chips_bind"][y][i])))
M.append("")
open(md_path, "w", encoding="utf-8").write("\n".join(M))
print("capex_guide_reading: cells checked %d; reading A (central, s_g %.2f, face): 2027 turns to chips at %s or less, 2028 to power at "
      "%s or more (x0.9 if the guides run 10%% low); reading B: 2028 at %s, 2027 %s (%s to %s)" % (
          len(CHECK), S_CENTRAL, bn(T27A), bn(T28A), bn(T28),
          "does not turn" if T27B is None else "turns at %s%s" % (bn(T27B), "" if CENTRAL["2027"]["holds_to_grid_end"] else " (crosses back)"),
          pcx(CENTRAL["2027"]["p_range_on_grid"][0]), pcx(CENTRAL["2027"]["p_range_on_grid"][1])))
