"""WS18 (2026-12-12): lab chains, site by site. Power signed for a named lab vs chips funded for it, 2027-2028.

Usage: python3 -I supply/chains/build_chains.py supply/chains/inputs/chains_inputs.json \
           supply/money/inputs/money_inputs.json supply/money/out/money_balance.json \
           supply/us_share/inputs/us_share_inputs.json model/results/gap_results_v4.json \
           supply/credit/inputs/credit_inputs.json supply/chains/out/chains_balance.json

Question: the gap model says power for AI runs ahead of chips from 2028. Which campuses stand empty, in which
lab chain (OpenAI, Anthropic, xAI), and who pays for them? Is the WS17 allocation of idle power right?

Method (per Monte Carlo draw, US facility GW at design peak, cumulative additions from end-2026):
 1) Chips for chain c: sum over buyers b of GW[b, y] x US weight[b, y] x share[b -> c].
    GW[b, y] = WS4c median x (capex draw / median of the WS4c capex triangle) x (median price / price draw).
    Capex draws load on a money factor and, for lab-linked buyers, a lab factor (as in WS17). Buyer US GW are
    scaled each draw so their sum is the gap model's US chips (current results file), so chains split the model's chips.
 2) Dedicated power for chain c: phases of named campuses x the chain's share of the campus. A phase counts in
    year Y if planned date + slip falls in (Y, Y+1]. Slips are lognormal (median, P90) with a common factor, a host
    factor and, on OpenAI-chain sites, the lab money factor. Some sites may be cancelled or never signed.
 3) Fill: each campus is filled first by its own host's chips for that chain (Oracle chips at Oracle-leased
    Stargate sites, Microsoft chips at Fairwater ...), then by named second fillers (Alphabet or neocloud chips
    at Fluidstack sites), then by the lab's own chips (bring-your-own-chips, a share 'byoc' of what the lab has
    left after its own leased sites).
 4) Re-let: a share of each lab's homeless own chips takes other chains' idle dedicated power.
 5) What is left is idle dedicated power, by carrier (WS17 groups). It is capped at the gap model's idle power
    (chips in the pool would move); the rest of the model's idle power is in the pool, split by the pool's share
    of the 2027-2028 pipeline. This gives the 'site_ledger' allocation for WS17.
"""
import json, math, os, sys
import numpy as np
import os as _os, sys as _sys  # noqa: E401  WP109: one rounding rule for every script
_sys.path.insert(0, _os.path.join(_os.path.dirname(_os.path.abspath(__file__)), "..", "..", "lib"))
from hround import hround  # noqa: E402  (lib/hround.py: round half-up on a tie, as the doc does)

inp, mi_path, mb_path, us_path, gap_path, cr_path, out_path = sys.argv[1:8]
I = json.load(open(inp))
MI = json.load(open(mi_path))
MB = json.load(open(mb_path))
US = json.load(open(us_path))
G = json.load(open(gap_path))
CR = json.load(open(cr_path))
N = int(I["draws"])
rng = np.random.default_rng(int(I["seed"]))
CH = I["chains"]
YRS = [int(y) for y in I["years"]]
GR = ["ig4", "oracle", "neo", "labs", "other"]
DIRECT = {"OpenAI": "OpenAI (direct)", "Anthropic": "Anthropic (direct)", "xAI": "SpaceX/xAI"}


def ncdf(x):
    """Standard normal CDF (Abramowitz-Stegun 7.1.26 for erf, |error| < 1.5e-7)."""
    z = np.abs(x) / math.sqrt(2.0)
    t = 1.0 / (1.0 + 0.3275911 * z)
    y = 1.0 - ((((1.061405429 * t - 1.453152027) * t + 1.421413741) * t - 0.284496736) * t + 0.254829592) * t * np.exp(-z * z)
    return 0.5 * (1.0 + np.sign(x) * y)


def tri_u(u, lo, mode, hi):
    lo, mode, hi = float(lo), float(mode), float(hi)
    if hi <= lo:
        return np.full(np.shape(u), lo, dtype=float)
    c = (mode - lo) / (hi - lo)
    return np.where(u < c, lo + np.sqrt(u * (hi - lo) * (mode - lo)), hi - np.sqrt((1 - u) * (hi - lo) * (hi - mode)))


def tri_med(lo, mode, hi):
    lo, mode, hi = float(lo), float(mode), float(hi)
    if hi <= lo:
        return lo
    if mode >= (lo + hi) / 2:
        return lo + math.sqrt((hi - lo) * (mode - lo) / 2)
    return hi - math.sqrt((hi - lo) * (hi - mode) / 2)


def two_piece_lin(z, q):
    p10, med, p90 = q
    return med + np.where(z < 0, z * (med - p10) / 1.2816, z * (p90 - med) / 1.2816)


def pct(x, nd=2):
    return [hround(float(v), nd) for v in np.percentile(x, [10, 50, 90])]


def mean(x, nd=2):
    return hround(float(np.mean(x)), nd)


def ssum(it):
    return sum(it, np.zeros(N))


# ---------------- common random numbers (shared by every case) ----------------
yr_rho, cyc = float(MI["year_rho"]), float(MI["cycle_rho"])
nu = {t: rng.standard_normal(N) for t in YRS}
m = {2027: nu[2027]}
m[2028] = yr_rho * m[2027] + math.sqrt(1 - yr_rho ** 2) * nu[2028]
L = {2027: rng.standard_normal(N)}
L[2028] = yr_rho * L[2027] + math.sqrt(1 - yr_rho ** 2) * rng.standard_normal(N)
BUY = [b for b in MI["buyers"] if not b.startswith("China")]
eps = {(b, t): rng.standard_normal(N) for b in BUY for t in YRS}
U_us = {b: rng.random(N) for b in BUY}
U_mv = {b: rng.random(N) for b in BUY}
FS = I["funder_shares"]
U_sh = {(b, c): rng.random(N) for b in BUY for c in CH}
z_price = rng.standard_normal(N)
z_chip = {t: rng.standard_normal(N) for t in YRS}

SITES = list(I["sites"])
EXTRA = [I["sensitivities"]["anthropic_more_sites"]["site"]]
ALL_SITES = SITES + EXTRA
SC = I["slip_copula"]
Z_common = rng.standard_normal(N)
HOSTS = sorted(set(s.get("host", s["id"]) for s in ALL_SITES))
Z_host = {h: rng.standard_normal(N) for h in HOSTS}
Z_site = {s["id"]: rng.standard_normal(N) for s in ALL_SITES}
U_cancel = {s["id"]: rng.random(N) for s in ALL_SITES}
U_exist = {s["id"]: rng.random(N) for s in ALL_SITES}
U_ssh = {(s["id"], c): rng.random(N) for s in ALL_SITES for c in CH}
U_byoc = {c: rng.random(N) for c in CH}
U_relet = rng.random(N)

DC = I["decomposition"]
z26 = rng.standard_normal(N)
e_gap = {t: rng.standard_normal(N) for t in YRS}
U_pick = rng.random(N)                  # kept: the views by world pick their cells with the same uniform
pick_base = U_pick < float(DC["gap_model_weights"]["base"])
IPc = CR["idle_power"]
U_pi = {g: rng.random(N) for g in GR}
U_cost = {k: rng.random(N) for k in ["pue", "rent", "om", "td", "gen", "cov", "ons", "onsf"] + ["lease_" + g for g in GR]}
U_ocf = rng.random(N)

# ---------------- gap model: US chips and idle power at year end ----------------
GB = {r["year"]: r for r in G["base"]}
GV = {r["year"]: r for r in G["scenarios"]["power_at_gov_pace"]}
link = float(I["money"]["chip_us_link"])
chip_us = {t: two_piece_lin(link * m[t] + math.sqrt(1 - link ** 2) * z_chip[t], GB[t]["chip_us"]) for t in YRS}
zg = {2026: z26}
for t in YRS:
    r, b_ = float(DC["rho_cum"][str(t)]), float(DC["beta_money"][str(t)])
    e = b_ * nu[t] + math.sqrt(1 - b_ ** 2) * e_gap[t]
    zg[t] = r * zg[t - 1] + math.sqrt(1 - r ** 2) * e
cum_gap = {t: np.where(pick_base, two_piece_lin(zg[t], GB[t]["cum_gap"]), two_piece_lin(zg[t], GV[t]["cum_gap"])) for t in YRS}
model_idle = {t: np.maximum(-cum_gap[t], 0.0) for t in YRS}
W = DC["gap_model_weights"]
pipe_total = {2027: sum(float(w) * {"base": GB, "power_at_gov_pace": GV}[s][2027]["energized"][1] for s, w in W.items())}
pipe_total[2028] = pipe_total[2027] + sum(float(w) * {"base": GB, "power_at_gov_pace": GV}[s][2028]["energized"][1] for s, w in W.items())

# ---------------- fixed charges per idle facility GW-year (WS17 formulas) ----------------
pue = tri_u(U_cost["pue"], *IPc["pue_peak"])
itf = 1.0 / pue
rent_gw = tri_u(U_cost["rent"], *IPc["rent_usd_per_kw_it_month"]) * 12 * 1e6 * itf / 1e9
om = tri_u(U_cost["om"], *IPc["owner_cash_om_b_per_gw_yr"])
UM = IPc["utility_min"]
ons = tri_u(U_cost["ons"], *IPc["onsite_share"])
util_gw = (UM["td_min_share"] * tri_u(U_cost["td"], *UM["td_usd_per_kw_month"]) + UM["gen_min_share"] * tri_u(U_cost["gen"], *UM["gen_usd_per_kw_month"])) \
    * 12 * 1e6 / 1e9 * tri_u(U_cost["cov"], *UM["coverage"]) * (1 - ons)
onsite_gw = ons * tri_u(U_cost["onsf"], *IPc["onsite_fixed_b_per_gw_yr"])
cash_fc = {}
for g in GR:
    ls = tri_u(U_cost["lease_" + g], *IPc["lease_share"][g])
    cash_fc[g] = ls * rent_gw + (1 - ls) * om + util_gw + onsite_gw
ocf_oracle = tri_u(U_ocf, *IPc["ocf_2028_b"]["oracle"])
pi_raw = {g: tri_u(U_pi[g], *IPc["pipeline_share"][g]) for g in GR}
pi_tot = sum(pi_raw.values())
pi = {g: pi_raw[g] / pi_tot for g in GR}

# ---------------- scale of buyer GW to the model's US chips (base case, kept fixed in the other cases) ----------------
MBP = MB["money_gw_by_buyer_p50"]
PRICE = MB["blended_price_per_gw_b"]
USB = US["buyers"]


def raw_us_gw(capex_override=None):
    out, ratio = {}, {}
    for t in YRS:
        pr = two_piece_lin(z_price, PRICE[str(t)])
        pf = PRICE[str(t)][1] / pr
        for b in BUY:
            base_spec = MI["buyers"][b]["capex_b"][str(t)]
            spec = capex_override.get(b, {}).get(str(t), base_spec) if capex_override else base_spec
            w = float(I["money"]["lab_chain_weight"].get(b, 0.0))
            idio = math.sqrt(w) * L[t] + math.sqrt(1 - w) * eps[(b, t)]
            zb = math.sqrt(cyc) * m[t] + math.sqrt(1 - cyc) * idio
            draw = tri_u(ncdf(zb), *spec)
            ratio[(b, t)] = draw / tri_med(*base_spec)
            ratio[("plan", b, t)] = draw / tri_med(*spec)
            us_w = np.clip(tri_u(U_us[b], *USB[b]["us_2026"]) - tri_u(U_mv[b], *USB[b]["move_%d" % t]) / 100.0, 0.0, 1.0)
            out[(b, t)] = float(MBP[str(t)][b]) * ratio[(b, t)] * pf * us_w
    return out, ratio


RAW0, RATIO0 = raw_us_gw()
SCALE = {t: chip_us[t] / sum(RAW0[(b, t)] for b in BUY) for t in YRS}

SHARE = {}
for b in BUY:
    spec = FS.get(b, {})
    sh = {c: (tri_u(U_sh[(b, c)], *spec[c]) if c in spec else np.zeros(N)) for c in CH}
    tot = sum(sh.values())
    k = np.where(tot > 0.98, 0.98 / np.maximum(tot, 1e-9), 1.0)
    SHARE[b] = {c: sh[c] * k for c in CH}
MBG = CR["money_buyers_by_group"]
MED = {(b, t): tri_med(*MI["buyers"][b]["capex_b"][str(t)]) for b in BUY for t in YRS}
LAM = float(I["pool"]["blend_pro_rata"])


def site_draws(site, slip_override=None, no_slip=False):
    sid = site["id"]
    a, h, lf = float(SC["common"]), float(SC["host"]), float(SC["lab_factor_on_openai_sites"])
    lab = lf if site.get("openai_chain") else 0.0
    z = math.sqrt(a) * Z_common + math.sqrt(h) * Z_host[site.get("host", sid)] - math.sqrt(lab) * L[2027] \
        + math.sqrt(max(1 - a - h - lab, 0.0)) * Z_site[sid]
    m50, m90 = slip_override or site["slip"]
    if no_slip or m50 <= 0:
        slip = np.zeros(N)
    else:
        slip = m50 * np.exp(math.log(m90 / m50) / 1.2816 * z)
    active = (U_exist[sid] < float(site.get("exists_p", 1.0))) & (U_cancel[sid] >= float(site.get("cancel_p", 0.0)))
    add = {2027: np.zeros(N), 2028: np.zeros(N)}
    for mw, date in site["phases"]:
        t_on = float(date) + slip / 12.0
        for t in YRS:
            add[t] += (float(mw) / 1000.0) * ((t_on > t) & (t_on <= t + 1)) * active
    cum = {2027: add[2027], 2028: add[2027] + add[2028]}
    sh = {c: (tri_u(U_ssh[(sid, c)], *site["chain_share"][c]) if c in site["chain_share"] else np.zeros(N)) for c in CH}
    tot = sum(sh.values())
    k = np.where(tot > 1.0, 1.0 / np.maximum(tot, 1e-9), 1.0)
    sh = {c: sh[c] * k for c in CH}
    return {"cum": cum, "share": sh, "slip": slip, "active": active}


USGW0 = {(b, t): RAW0[(b, t)] * SCALE[t] for b in BUY for t in YRS}
TOT0 = {t: sum(USGW0[(b, t)] for b in BUY) for t in YRS}


def run(sites=None, capex_override=None, lab_scale=None, byoc_on=True, relet_on=True,
        slip_overrides=None, no_slip=False, detail=False):
    """lab_scale: {chain: factor} on that chain's share of every buyer's chips (the chips not bought raise the
    model's idle power one for one). capex_override: new capex triangles for a buyer (its chips change, the
    others' do not; the change in chips moves the model's idle power)."""
    sites = sites or SITES
    lab_scale = lab_scale or {}
    if capex_override is None:
        raw, ratio = RAW0, RATIO0
    else:
        raw, ratio = raw_us_gw(capex_override)
    usgw = {(b, t): raw[(b, t)] * SCALE[t] for b in BUY for t in YRS}
    chips, tot = {}, {}
    for t in YRS:
        tot[t] = sum(usgw[(b, t)] for b in BUY)
        for b in BUY:
            for c in CH:
                f = float(lab_scale.get(c, 1.0))
                chips[(b, c, t)] = usgw[(b, t)] * SHARE[b][c] * f
                tot[t] = tot[t] - usgw[(b, t)] * SHARE[b][c] * (1 - f)
    dcum = {2027: TOT0[2027] - tot[2027]}
    dcum[2028] = dcum[2027] + TOT0[2028] - tot[2028]
    idle_model = {Y: np.maximum(-cum_gap[Y] + dcum[Y], 0.0) for Y in YRS}
    cumchips = {(b, c, 2027): chips[(b, c, 2027)] for b in BUY for c in CH}
    for b in BUY:
        for c in CH:
            cumchips[(b, c, 2028)] = chips[(b, c, 2027)] + chips[(b, c, 2028)]
    SD = {s["id"]: site_draws(s, (slip_overrides or {}).get(s["id"]), no_slip) for s in sites}
    byoc = {c: (tri_u(U_byoc[c], *I["byoc"][c]) if (byoc_on and c in I["byoc"]) else np.zeros(N)) for c in CH}
    phi = tri_u(U_relet, *I["relet"]["share"]) if relet_on else np.zeros(N)
    res = {}
    for Y in YRS:
        P = {(s["id"], c): SD[s["id"]]["cum"][Y] * SD[s["id"]]["share"][c] for s in sites for c in CH}
        U = dict(P)                                         # unfilled power, by site and chain
        left = {(b, c): cumchips[(b, c, Y)].copy() for b in BUY for c in CH}
        # steps 1-2: host chips, then named second and third fillers
        for k in range(3):
            for c in CH:
                for f in BUY:
                    ids = [s["id"] for s in sites if len(s["fillers"]) > k and s["fillers"][k] == f]
                    if not ids:
                        continue
                    need = ssum(U[(i, c)] for i in ids)
                    give = np.minimum(need, left[(f, c)])
                    left[(f, c)] = left[(f, c)] - give
                    r = np.where(need > 1e-12, 1 - give / np.maximum(need, 1e-12), 1.0)
                    for i in ids:
                        U[(i, c)] = U[(i, c)] * r
        after_host = {g: ssum(U[(s["id"], c)] for s in sites for c in CH if s["carrier"] == g) for g in GR}
        # step 3: bring-your-own-chips inside the chain
        for c in ("OpenAI", "Anthropic"):
            d = DIRECT[c]
            mobile = left[(d, c)] * byoc[c]
            need = ssum(U[(s["id"], c)] for s in sites)
            give = np.minimum(need, mobile)
            left[(d, c)] = left[(d, c)] - give
            r = np.where(need > 1e-12, 1 - give / np.maximum(need, 1e-12), 1.0)
            for s in sites:
                U[(s["id"], c)] = U[(s["id"], c)] * r
        after_byoc = {g: ssum(U[(s["id"], c)] for s in sites for c in CH if s["carrier"] == g) for g in GR}
        homeless = {c: left[(DIRECT[c], c)].copy() for c in CH}       # the lab's own chips with no dedicated site
        relettable = {c: homeless[c] * (float(I["relet"]["xai_factor"]) if c == "xAI" else 1.0) for c in CH}
        # step 4: re-let other chains' idle dedicated power to homeless lab chips
        avail = {c: phi * relettable[c] for c in CH}
        relet_by_chain = {}
        for c in CH:
            need = ssum(U[(s["id"], c)] for s in sites)
            supply = ssum(avail[o] for o in CH if o != c)
            give = np.minimum(need, supply)
            for o in CH:
                if o != c:
                    avail[o] = avail[o] - np.where(supply > 1e-12, give * avail[o] / np.maximum(supply, 1e-12), 0.0)
            r = np.where(need > 1e-12, 1 - give / np.maximum(need, 1e-12), 1.0)
            for s in sites:
                U[(s["id"], c)] = U[(s["id"], c)] * r
            relet_by_chain[c] = give
        used = {c: phi * relettable[c] - avail[c] for c in CH}
        homeless_after = {c: left[(DIRECT[c], c)] - used[c] for c in CH}
        ded = {g: ssum(U[(s["id"], c)] for s in sites for c in CH if s["carrier"] == g) for g in GR}
        ded_tot = sum(ded.values())
        # step 5: cap at the model's idle power; the rest of the model's idle power is in the pool
        cap = np.minimum(ded_tot, idle_model[Y])
        kcap = np.where(ded_tot > 1e-12, cap / np.maximum(ded_tot, 1e-12), 0.0)
        dedc = {g: ded[g] * kcap for g in GR}
        pool_idle = idle_model[Y] - cap
        dpipe = {g: ssum(P[(s["id"], c)] for s in sites for c in CH if s["carrier"] == g) for g in GR}
        ppipe = {g: np.maximum(pipe_total[Y] * pi[g] - dpipe[g], 0.0) for g in GR}
        # labs do not build ahead of chips: their other leases (not in the site list) are filled by their homeless chips
        ppipe["labs"] = np.maximum(ppipe["labs"] - homeless_after["OpenAI"] - homeless_after["Anthropic"], 0.0)
        pp = sum(ppipe.values())
        short = {}
        for g in GR:
            bs = [b for b in MBG[g] if b in BUY]
            short[g] = np.maximum(0.0, 1.0 - sum(ratio[("plan", b, Y)] * MED[(b, Y)] for b in bs) / sum(MED[(b, Y)] for b in bs))
        ps = {g: ppipe[g] * short[g] for g in GR}
        pst = sum(ps.values())
        wpool = {g: LAM * ppipe[g] / np.maximum(pp, 1e-12)
                 + (1 - LAM) * np.where(pst > 1e-12, ps[g] / np.maximum(pst, 1e-12), ppipe[g] / np.maximum(pp, 1e-12)) for g in GR}
        idle_g = {g: dedc[g] + pool_idle * wpool[g] for g in GR}
        tot_idle = sum(idle_g.values())
        has = idle_model[Y] > 0.1
        chain_power = {c: ssum(P[(s["id"], c)] for s in sites) for c in CH}
        chain_chips = {c: ssum(cumchips[(b, c, Y)] for b in BUY) for c in CH}
        chain_idle = {c: ssum(U[(s["id"], c)] for s in sites) for c in CH}
        filled = {c: chain_power[c] - chain_idle[c] for c in CH}
        lab_in_pool = ssum(chain_chips[c] - filled[c] for c in CH)
        us_cum = (tot[2027] if Y == 2027 else tot[2027] + tot[2028])
        pool_chips = us_cum - ssum(filled[c] for c in CH)
        orc_cash = idle_g["oracle"] * cash_fc["oracle"]
        out = {
            # WP108: the chain's P10/P50/P90 are stored at six decimals, so each is rounded once when shown
            "chains": {c: {"dedicated_power_gw": pct(chain_power[c], 6), "dedicated_power_mean": mean(chain_power[c]),
                           "chips_gw": pct(chain_chips[c], 6), "chips_mean": mean(chain_chips[c]),
                           "power_minus_chips_gw": pct(chain_power[c] - chain_chips[c], 6),
                           "p_power_above_chips": hround(float((chain_power[c] > chain_chips[c]).mean()), 3),
                           "idle_dedicated_gw": pct(chain_idle[c]), "idle_dedicated_mean": mean(chain_idle[c]),
                           "p_idle_dedicated_above_0_25gw": hround(float((chain_idle[c] > 0.25).mean()), 3),
                           "chips_in_pool_gw": pct(chain_chips[c] - filled[c], 6),
                           "homeless_own_chips_gw": pct(homeless[c]), "homeless_own_chips_mean": mean(homeless[c]),
                           "homeless_after_relet_mean": mean(homeless_after[c]),
                           "relet_in_gw_mean": mean(relet_by_chain[c])} for c in CH},
            "idle_dedicated_by_carrier": {g: {"after_host_fill_mean": mean(after_host[g]), "after_byoc_mean": mean(after_byoc[g]),
                                              "after_relet": pct(ded[g]), "after_relet_mean": mean(ded[g]),
                                              "p_above_0_5gw": hround(float((ded[g] > 0.5).mean()), 3),
                                              "p_above_1gw": hround(float((ded[g] > 1.0).mean()), 3),
                                              "p_above_2gw": hround(float((ded[g] > 2.0).mean()), 3)} for g in GR},
            "idle_dedicated_total": {"after_host_fill_mean": mean(sum(after_host.values())), "after_byoc_mean": mean(sum(after_byoc.values())),
                                     "after_relet": pct(ded_tot), "after_relet_mean": mean(ded_tot),
                                     "p_above_model_idle": hround(float((ded_tot > idle_model[Y] + 1e-9).mean()), 3)},
            "model_idle_power_end_gw": pct(idle_model[Y]), "model_idle_mean": mean(idle_model[Y]),
            "p_model_idle_above_0": hround(float((idle_model[Y] > 0).mean()), 3),
            "pool_idle_mean": mean(pool_idle),
            "lab_chips_in_pool_gw": pct(lab_in_pool), "pool_chips_gw": pct(pool_chips),
            "lab_share_of_pool_chips": pct(lab_in_pool / np.maximum(pool_chips, 1e-9), 3),
            "idle_by_group_gw": {g: {"p10_p50_p90": pct(idle_g[g]), "mean": mean(idle_g[g]),
                                     "dedicated_mean": mean(dedc[g]), "pool_mean": mean(pool_idle * wpool[g])} for g in GR},
            "site_ledger_shares": {g: {"idle_weighted": hround(float(idle_g[g].sum() / max(tot_idle.sum(), 1e-9)), 3),
                                       "p10_p50_p90_when_idle": pct((idle_g[g] / np.maximum(tot_idle, 1e-9))[has], 3)} for g in GR},
            "oracle_idle_gw_total": pct(idle_g["oracle"]),
            "oracle_idle_dedicated_gw": pct(dedc["oracle"]),
            "p_oracle_dedicated_idle_above_1gw": hround(float((dedc["oracle"] > 1.0).mean()), 3),
            "oracle_run_rate_cash_b": pct(orc_cash),
            "oracle_run_rate_pct_of_2028_ocf": pct(100 * orc_cash / ocf_oracle),
            "p_oracle_run_rate_above_10pct_ocf": hround(float((orc_cash > 0.10 * ocf_oracle).mean()), 3),
        }
        if detail:
            out["_arrays"] = {"chain_power": chain_power, "chain_chips": chain_chips, "ded": ded, "dedc": dedc, "idle_g": idle_g,
                              "P": P, "U": U, "left": left}
        res[Y] = out
    if detail:
        res["_SD"] = SD
        res["_chips"] = chips
        res["_usgw"] = usgw
    return res


BASE = run(detail=True)

# ---------------- site table ----------------
site_rows = []
for s in SITES:
    sd = BASE["_SD"][s["id"]]
    plan27 = sum(mw for mw, d in s["phases"] if 2027 < d <= 2028) / 1000.0
    plan28 = sum(mw for mw, d in s["phases"] if 2028 < d <= 2029) / 1000.0
    add27 = sd["cum"][2027]
    add28 = sd["cum"][2028] - sd["cum"][2027]
    total = sum(mw for mw, _ in s["phases"]) / 1000.0
    first = min(d for _, d in s["phases"])
    last = max(d for _, d in s["phases"])
    t_first = first + sd["slip"] / 12.0
    t_last = last + sd["slip"] / 12.0
    U28 = sum(BASE[2028]["_arrays"]["U"][(s["id"], c)] for c in CH)
    P28 = sum(BASE[2028]["_arrays"]["P"][(s["id"], c)] for c in CH)
    site_rows.append({
        "id": s["id"], "name": s["name"], "host": s.get("host"), "landlord": s.get("landlord"), "carrier": s["carrier"],
        "power": s.get("power"), "chain_share_mode": {c: s["chain_share"][c][1] for c in s["chain_share"]},
        "phases_gw_total": hround(total, 3), "plan_add_2027_gw": hround(plan27, 3), "plan_add_2028_gw": hround(plan28, 3),
        "slip_months_p50_p90": s["slip"], "cancel_p": s.get("cancel_p", 0.0), "exists_p": s.get("exists_p", 1.0),
        "exp_add_2027_gw": mean(add27, 3), "exp_add_2028_gw": mean(add28, 3),
        "p_first_phase_by_end_2027": hround(float(((t_first <= 2028.0) & sd["active"]).mean()), 3),
        "p_last_phase_by_end_2028": hround(float(((t_last <= 2029.0) & sd["active"]).mean()), 3),
        "chain_power_end_2028_mean_gw": mean(P28, 3),
        "idle_chain_power_end_2028_mean_gw": mean(U28, 3),
        "p_idle_above_half_of_chain_power_end_2028": hround(float((U28 > 0.5 * np.maximum(P28, 1e-9)).mean() if P28.mean() > 0 else 0.0), 3),
        "basis": s["basis"]})

# ---------------- chips by buyer and chain (2027-2028, US GW) ----------------
chips_by_buyer = {}
for c in CH:
    chips_by_buyer[c] = {b: mean(BASE["_chips"][(b, c, 2027)] + BASE["_chips"][(b, c, 2028)]) for b in BUY
                         if float(np.mean(BASE["_chips"][(b, c, 2027)])) > 1e-6}
us_total_2y = BASE["_usgw"]
us_total = {t: sum(us_total_2y[(b, t)] for b in BUY) for t in YRS}

# ---------------- cases ----------------
SENS = I["sensitivities"]
cases = {}


def summ(r):
    o = {}
    for Y in YRS:
        x = r[Y]
        o[str(Y)] = {"oracle_dedicated_idle_gw": x["oracle_idle_dedicated_gw"],
                     "p_oracle_dedicated_idle_above_1gw": x["p_oracle_dedicated_idle_above_1gw"],
                     "idle_dedicated_total_mean": x["idle_dedicated_total"]["after_relet_mean"],
                     "idle_dedicated_total_p90": x["idle_dedicated_total"]["after_relet"][2],
                     "chains": {c: {"power_minus_chips_p50": x["chains"][c]["power_minus_chips_gw"][1],
                                    "p_power_above_chips": x["chains"][c]["p_power_above_chips"],
                                    "idle_dedicated_mean": x["chains"][c]["idle_dedicated_mean"],
                                    "homeless_own_chips_mean": x["chains"][c]["homeless_own_chips_mean"]} for c in CH},
                     "site_ledger_shares_idle_weighted": {g: x["site_ledger_shares"][g]["idle_weighted"] for g in GR},
                     "model_idle_mean": x["model_idle_mean"], "model_idle_p50_p90": [x["model_idle_power_end_gw"][1], x["model_idle_power_end_gw"][2]],
                     "pool_idle_mean": x["pool_idle_mean"],
                     "idle_by_group_mean": {g: x["idle_by_group_gw"][g]["mean"] for g in GR},
                     "oracle_idle_total_gw": x["oracle_idle_gw_total"],
                     "oracle_run_rate_pct_of_2028_ocf": x["oracle_run_rate_pct_of_2028_ocf"],
                     "lab_share_of_pool_chips_p50": x["lab_share_of_pool_chips"][1],
                     "p_oracle_run_rate_above_10pct_ocf": x["p_oracle_run_rate_above_10pct_ocf"]}
    return o


cases["base"] = summ(BASE)
cases["no_byoc"] = summ(run(byoc_on=False))
cases["no_relet"] = summ(run(relet_on=False))
cases["no_byoc_no_relet"] = summ(run(byoc_on=False, relet_on=False))
cases["xai_money_at_s1_run_rate"] = summ(run(capex_override={"SpaceX/xAI": SENS["xai_s1"]["capex_b"]}))
cases["openai_money_cut_30pct"] = summ(run(lab_scale={"OpenAI": float(SENS["openai_money_cut"]["scale"])}))
cases["openai_money_cut_30pct_no_byoc"] = summ(run(lab_scale={"OpenAI": float(SENS["openai_money_cut"]["scale"])}, byoc_on=False))
cases["all_labs_money_cut_30pct"] = summ(run(lab_scale={c: float(SENS["lab_money_cut"]["scale"]) for c in CH}))
cases["jupiter_on_time"] = summ(run(slip_overrides={"jupiter": [0.5, 3]}))
cases["all_sites_on_time"] = summ(run(no_slip=True))
cases["anthropic_signs_2gw_more_for_2028"] = summ(run(sites=SITES + EXTRA))

# ---------------- views by world (WORKPLAN row 31 (a), 2026-12-18) ----------------
# The same decomposition on the cumulative gap of other weight sets: the inside view (our base 0.7 / the government
# pace 0.3, which must equal the base above), the reconciled weights, and each of the four worlds of the
# reconciliation (recon/inputs/outside_reports.json; cells of the gap model's recon_grid). Each draw takes one cell
# with the cell's weight, by the same uniform that picks base or government pace above (common random numbers);
# the cell's P10/P50/P90 rebuild the cumulative gap with the same two-piece rule. The pipeline is the weighted
# energized P50 of the cells. Chips, sites, slips and fills do not change: only the model's idle power (the cap in
# step 5) and the pipeline split move.
views = None
_rp = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "recon", "inputs", "outside_reports.json")
if G.get("recon_grid") and os.path.exists(_rp):
    RO = json.load(open(_rp))
    RWS = RO["weights"]
    FW = RO["four_worlds"]
    CELLS = G["recon_grid"]["cells"]

    def view_inputs(wp, wc):
        cw = [((a, b), float(wp[a]) * float(wc[b])) for a in wp for b in wc if float(wp[a]) * float(wc[b]) > 0]
        tw = sum(w for _, w in cw)
        cumw = np.cumsum([w / tw for _, w in cw])
        pick = np.minimum(np.searchsorted(cumw, U_pick, side="right"), len(cw) - 1)
        rows = {c: {r["year"]: r for r in CELLS[c[0]][c[1]]} for c, _ in cw}
        cg = {}
        for t in YRS:
            arr = np.zeros(N)
            for i, (c, _) in enumerate(cw):
                sel = pick == i
                arr[sel] = two_piece_lin(zg[t][sel], rows[c][t]["cum_gap"])
            cg[t] = arr
        pt = {2027: sum(w * rows[c][2027]["energized"][1] for c, w in cw) / tw}
        pt[2028] = pt[2027] + sum(w * rows[c][2028]["energized"][1] for c, w in cw) / tw
        return cg, pt, {"%s|%s" % c: hround(w / tw, 4) for c, w in cw}

    _cg0, _pt0 = cum_gap, pipe_total
    views = {"basis": "The decomposition on the cumulative gap of other weight sets (recon/inputs/outside_reports.json; cells of "
                      "the gap model's recon_grid). Chips, sites, slips and fills do not change; the model's idle power (the cap "
                      "of step 5) and the pipeline split move. Each draw takes one cell by the same uniform that picks base or "
                      "government pace in the base run.", "sets": {}, "worlds": {}}
    for name in ("inside_view", "reconciled", "outside_view"):
        cum_gap, pipe_total, wts = view_inputs({k: v for k, v in RWS[name]["power"].items()}, RWS[name]["chips"])
        views["sets"][name] = {"weights": wts, **summ(run())}
    for wd in FW["worlds"]:
        wp = {a: RWS["reconciled"]["power"][a] for a in FW["power"][wd["power"]] if RWS["reconciled"]["power"].get(a, 0) > 0}
        wc = {b: RWS["reconciled"]["chips"][b] for b in FW["chips"][wd["chips"]] if RWS["reconciled"]["chips"].get(b, 0) > 0}
        cum_gap, pipe_total, wts = view_inputs(wp, wc)
        views["worlds"][wd["id"]] = {"name": wd["name"], "weights": wts, **summ(run())}
    cum_gap, pipe_total = _cg0, _pt0
    views["check_inside_view_equals_base"] = all(views["sets"]["inside_view"][str(Y)] == cases["base"][str(Y)] for Y in YRS)

# ---------------- checks ----------------
checks = {}
plan_openai_27_28 = sum(sum(mw for mw, d in s["phases"] if 2027 < d <= 2029) * s["chain_share"].get("OpenAI", [0, 0, 0])[1]
                        for s in SITES) / 1000.0
nos = run(no_slip=True, detail=True)
checks["no_slip_openai_power_2028_mean_vs_plan_at_modes"] = [mean(nos[2028]["_arrays"]["chain_power"]["OpenAI"]), hround(plan_openai_27_28, 2)]
checks["chain_chips_share_of_us_chips_2027_2028_mean"] = hround(float(np.mean(
    sum(BASE[2028]["_arrays"]["chain_chips"][c] for c in CH) / (us_total[2027] + us_total[2028]))), 3)
checks["us_chips_2027_2028_p50_vs_model"] = [pct(us_total[2027] + us_total[2028], 1)[1],
                                             hround(GB[2027]["chip_us"][1] + GB[2028]["chip_us"][1], 1)]
checks["model_idle_end_2028_p50_and_p_idle"] = [pct(model_idle[2028], 1)[1], hround(float((model_idle[2028] > 0).mean()), 3),
                                                GB[2028]["idle_power_end"][1]]
checks["sum_site_ledger_shares_2028"] = hround(sum(BASE[2028]["site_ledger_shares"][g]["idle_weighted"] for g in GR), 3)

# ---------------- output ----------------
for Y in YRS:
    BASE[Y].pop("_arrays", None)
out = {
    "basis": {"draws": N, "seed": int(I["seed"]), "unit": "US facility GW at design peak, cumulative from end-2026",
              "inputs": "supply/chains/inputs/chains_inputs.json", "money": "supply/money (WS4c)", "us_share": "supply/us_share (WS12)",
              "gap_model": "model/results/gap_results_v4.json (current results; the file carries no version field)", "credit": "supply/credit/inputs/credit_inputs.json (WS17 charges)",
              "steps": ["host fill", "second fillers", "bring-your-own-chips", "re-let to homeless lab chips", "cap at model idle"]},
    "end_2027": BASE[2027], "end_2028": BASE[2028],
    "chips_2027_2028_by_buyer_mean_gw": chips_by_buyer,
    "us_chips_2027_2028_gw": pct(us_total[2027] + us_total[2028], 1),
    "sites": site_rows,
    "cases": cases,
    "views": views,
    "for_credit_model": {"site_ledger_shares_2028": {g: [BASE[2028]["site_ledger_shares"][g]["p10_p50_p90_when_idle"][0],
                                                          BASE[2028]["site_ledger_shares"][g]["idle_weighted"],
                                                          BASE[2028]["site_ledger_shares"][g]["p10_p50_p90_when_idle"][2]] for g in GR},
                         "note": "copy into supply/credit/inputs/credit_inputs.json idle_power.site_ledger.shares_2028 (low, idle-weighted mean, high)"},
    "checks": checks,
}
json.dump(out, open(out_path, "w"), indent=1)
print(json.dumps({"end_2028_chains": {c: BASE[2028]["chains"][c] for c in CH}}, indent=1)[:4000])
print(json.dumps(BASE[2028]["idle_dedicated_by_carrier"], indent=1))
print(json.dumps(BASE[2028]["idle_dedicated_total"]), BASE[2028]["model_idle_power_end_gw"])
print(json.dumps(out["for_credit_model"]))
print(json.dumps(checks))
if views:
    print("views: 2028 model idle mean | Oracle dedicated idle P50 | idle by group mean")
    for k, v in list(views["sets"].items()) + list(views["worlds"].items()):
        x = v["2028"]
        print("  %-14s %6.2f | %s | %s" % (k, x["model_idle_mean"], x["oracle_dedicated_idle_gw"][1], json.dumps(x["idle_by_group_mean"])))
    print("  inside view equals base:", views["check_inside_view_equals_base"])
