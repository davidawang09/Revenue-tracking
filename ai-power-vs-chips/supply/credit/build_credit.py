"""WS17 (2026-12-12): who carries idle chips (2026-2027) and idle power (2028-2030), for a credit reader.

Usage: python3 -I supply/credit/build_credit.py <credit_inputs.json> <gap_results_v4.json> <money_balance.json>
       <money_inputs.json> <out.json> [<outside_reports.json>] [<arrival_base_rates.json>]

1) How much is idle comes from the gap model's current results file (v4.11 since WS22; v4.10 after WS21, v4.9 after WS20). Per scenario (base, power at gov pace) and year, the cum gap (US chips
   minus power for AI, facility GW at design peak) is a two-piece normal fitted to the model's P10 / P50 / P90. Years
   are joined by a Gaussian chain whose links come from the model's own quantiles:
   corr(cum[t-1], cum[t]) = (var cum[t] + var cum[t-1] - var gap[t]) / (2 sd[t-1] sd[t]).
   The yearly surprise loads on a buyer-money factor (beta), so low-money draws have few chips and more idle power.
   Each draw takes base or gov pace with the model's 70 / 30 weights.
2) Idle chips 2026-2027: average idle stock x blended IT price per facility GW (money model) x (economic depreciation
   + financing). Holders = buyers by 2026 / 2027 purchases (money model funding split) x US weight x delay tilt.
3) Idle power 2028-2030: average idle stock x fixed charges per facility GW-year (lessee rent or owner carry, utility
   minimum bills, on-site capacity payments), allocated to tenant groups by pipeline share and each group's own 2028
   money shortfall (buyer capex triangles from the money model, drawn on the same money factor). Cases: pro rata,
   shortfall only, lab-chain concentration, IG pullback, site ledger (WS18 split, supply/chains).
4) 2029-2030: only part of the model's new idle power is built; the rest is cancelled or deferred at a one-off cost.
"""
import json, math, os, sys
import numpy as np
import os as _os, sys as _sys  # noqa: E401  WP109: one rounding rule for every script
_sys.path.insert(0, _os.path.join(_os.path.dirname(_os.path.abspath(__file__)), "..", "..", "lib"))
from hround import hround  # noqa: E402  (lib/hround.py: round half-up on a tie, as the doc does)


class KeepRaw(float):
    """WP109: a stored number that keeps its unrounded value: json writes the stored value, and a later step of
    this script reads the unrounded one with unr(), so each number is rounded once, from raw parts."""
    __slots__ = ("unr",)


def kr(x, nd):
    k = KeepRaw(hround(x, nd)); k.unr = float(x); return k


def unr(x):
    return getattr(x, "unr", x)

inp, gap_path, mb_path, mi_path, out_path = sys.argv[1:6]
I = json.load(open(inp))
G = json.load(open(gap_path))
MB = json.load(open(mb_path))
MI = json.load(open(mi_path))
N = int(I["draws"])
rng = np.random.default_rng(int(I["seed"]))
YEARS = I["years"]
GR = I["groups"]


def ncdf(x):
    """Standard normal CDF (Abramowitz-Stegun 7.1.26 for erf, |error| < 1.5e-7)."""
    z = np.abs(x) / math.sqrt(2.0)
    t = 1.0 / (1.0 + 0.3275911 * z)
    y = 1.0 - ((((1.061405429 * t - 1.453152027) * t + 1.421413741) * t - 0.284496736) * t + 0.254829592) * t * np.exp(-z * z)
    return 0.5 * (1.0 + np.sign(x) * y)


def tri_u(u, lo, mode, hi):
    lo, mode, hi = float(lo), float(mode), float(hi)
    if hi <= lo:
        return np.full_like(u, lo, dtype=float)
    c = (mode - lo) / (hi - lo)
    return np.where(u < c, lo + np.sqrt(u * (hi - lo) * (mode - lo)), hi - np.sqrt((1 - u) * (hi - lo) * (hi - mode)))


def tri(p, u=None):
    if not isinstance(p, (list, tuple)):
        return np.full(N, float(p))
    return tri_u(rng.random(N) if u is None else u, *p)


def two_piece_lin(z, q):
    p10, med, p90 = q
    return med + np.where(z < 0, z * (med - p10) / 1.2816, z * (p90 - med) / 1.2816)


def pct(x, nd=2):
    return [kr(float(v), nd) for v in np.percentile(x, [10, 50, 90])]


def sd(q):
    return (q[2] - q[0]) / 2.5631


# ---------------- 1) idle quantities from the gap model ----------------
W0 = I["gap_model"]["weights"]
SC0 = {"base": {r["year"]: r for r in G["base"]},
       "power_at_gov_pace": {r["year"]: r for r in G["scenarios"]["power_at_gov_pace"]}}


def compute(W, SC):
    """Steps 1-4 for one mixture of scenarios: W = {scenario: weight}, SC = {scenario: {year: gap-model row}}.
    The random stream starts again from the seed, so the base view (70 / 30) gives the same numbers as before."""
    global rng
    rng = np.random.default_rng(int(I["seed"]))
    rho = {}
    for t in YEARS[1:]:
        v = 0.0
        for s, w in W.items():
            c1, c2, g2 = SC[s][t - 1]["cum_gap"], SC[s][t]["cum_gap"], SC[s][t]["gap"]
            v += w * (sd(c2) ** 2 + sd(c1) ** 2 - sd(g2) ** 2) / (2 * sd(c1) * sd(c2))
        rho[t] = float(np.clip(v, 0.3, 0.98))

    yr_rho = I["copula"]["year_rho"]
    nu = {t: rng.standard_normal(N) for t in (2027, 2028, 2029, 2030)}   # money innovations
    m = {2027: nu[2027]}                               # buyer-money factor (low = less money)
    L = {2027: rng.standard_normal(N)}                 # lab-chain factor (low = labs pay less)
    for t in (2028, 2029, 2030):
        m[t] = yr_rho * m[t - 1] + math.sqrt(1 - yr_rho ** 2) * nu[t]
        L[t] = yr_rho * L[t - 1] + math.sqrt(1 - yr_rho ** 2) * rng.standard_normal(N)
    beta = {int(k): v for k, v in I["gap_model"]["beta_money"].items()}
    z = {2026: rng.standard_normal(N)}
    for t in YEARS[1:]:
        # the cum gap is a running sum, so its yearly surprise loads on the money innovation (new news this year);
        # z stays N(0, 1) and its link to the money level builds up along the chain
        e = beta[t] * nu[t] + math.sqrt(1 - beta[t] ** 2) * rng.standard_normal(N)
        z[t] = rho[t] * z[t - 1] + math.sqrt(1 - rho[t] ** 2) * e
    # each draw takes one scenario (or one world of the reconciliation grid) with the weights W; one uniform draw,
    # so with two scenarios this is the same draw as the old "pick_base"
    _keys = list(W)
    _cw = np.cumsum([float(W[_k]) for _k in _keys])
    _cw = _cw / _cw[-1]
    pick = np.minimum(np.searchsorted(_cw, rng.random(N), side="right"), len(_keys) - 1)
    cum = {}
    for t in YEARS:
        cum[t] = np.zeros(N)
        for _i, _k in enumerate(_keys):
            _sel = pick == _i
            cum[t][_sel] = two_piece_lin(z[t][_sel], SC[_k][t]["cum_gap"])

    # ---------------- buyer capex draws (money model triangles, same money factor) ----------------
    B = MI["buyers"]
    cyc = I["copula"]["cycle_rho"]
    lw = I["copula"]["lab_chain_weight"]
    capex = {2027: {}, 2028: {}}
    for t in (2027, 2028):
        for b, spec in B.items():
            if b.startswith("China"):
                continue
            w = float(lw.get(b, 0.0))
            idio = math.sqrt(w) * L[t] + math.sqrt(1 - w) * rng.standard_normal(N)
            zb = math.sqrt(cyc) * m[t] + math.sqrt(1 - cyc) * idio
            capex[t][b] = tri_u(ncdf(zb), *spec["capex_b"][str(t)])
    MBG = I["money_buyers_by_group"]
    gcap = {t: {g: sum(capex[t][b] for b in MBG[g]) for g in GR} for t in (2027, 2028)}
    gmode = {t: {g: float(sum(B[b]["capex_b"][str(t)][1] for b in MBG[g])) for g in GR} for t in (2026, 2027, 2028)}
    glo = {t: {g: float(sum(B[b]["capex_b"][str(t)][0] for b in MBG[g])) for g in GR} for t in (2027, 2028)}
    ratio28 = {g: gcap[2028][g] / gmode[2028][g] for g in GR}

    # ---------------- 2) idle chips 2026-2027 ----------------
    IC = I["idle_chips"]
    FSK = MB["funding_split_of_gw"]


    def fs_key(t, g):
        keys = list(FSK[str(t)].keys())
        tag = {"ig4": "Microsoft", "oracle": "Oracle", "neo": "Neoclouds", "labs": "OpenAI", "other": "Sovereign"}[g]
        return [k for k in keys if k.startswith(tag)][0]


    uw = {g: tri(IC["us_weight"][g]) for g in GR}
    dt = {g: tri(IC["delay_tilt"][g]) for g in GR}
    hshare = {}
    for t in (2026, 2027):
        raw = {g: FSK[str(t)][fs_key(t, g)] * uw[g] * dt[g] for g in GR}
        tot = sum(raw.values())
        hshare[t] = {g: raw[g] / tot for g in GR}
    zp = rng.standard_normal(N)
    price = {t: two_piece_lin(zp, MB["blended_price_per_gw_b"][str(t)]) for t in (2026, 2027, 2028)}
    end_chips = {2025: np.zeros(N)}
    for t in YEARS:
        end_chips[t] = np.maximum(cum[t], 0)
    # From 2028 buyers see chips wait for power and defer part of their NEW orders (2026-12-18, WORKPLAN row 31 (a)).
    # Of each year's rise in the model's idle chips, a share is bought and held; the rest is not ordered that year
    # (orders deferred: a risk for chip suppliers, not a carry for buyers). A fall in the model's idle stock is
    # energized from the held stock. 2026-2027 chips are all bought. Own random stream, so no other draw moves.
    CD = I.get("chip_deferral")
    held = dict(end_chips)
    deferred = {}
    if CD:
        rng_cd = np.random.default_rng(int(I["seed"]) + 31)
        for t in (2028, 2029, 2030):
            kc = tri_u(rng_cd.random(N), *CD["bought_share"][str(t)])
            d = end_chips[t] - end_chips[t - 1]
            held[t] = np.maximum(held[t - 1] + kc * np.maximum(d, 0) + np.minimum(d, 0), 0)
            deferred[t] = (1 - kc) * np.maximum(d, 0)
    avg_chips = {t: 0.5 * (held[t - 1] + held[t]) for t in YEARS}
    val_price = {2026: price[2026], 2027: 0.5 * (price[2026] + price[2027]), 2028: 0.5 * (price[2027] + price[2028]),
                 2029: price[2028], 2030: price[2028]}
    for t in (2028, 2029, 2030):
        hshare[t] = hshare[2027]          # chips that wait in 2028+ were bought in 2027-2028; 2027 buyer mix
    dep = tri(IC["dep_rate"])
    fin = {g: tri(IC["fin_rate"][g]) for g in GR}
    rev = tri(IC["rev_per_facility_gw_yr_b"])
    mar = tri(IC["ebitda_margin"])
    idle_chips = {}
    for t in YEARS:
        value = avg_chips[t] * val_price[t]
        econ = {g: value * hshare[t][g] * (dep + fin[g]) for g in GR}
        cash = {g: value * hshare[t][g] * fin[g] for g in GR}
        revd = {g: avg_chips[t] * hshare[t][g] * rev for g in GR}
        capx = {g: (gcap[t][g] if t in gcap else np.full(N, gmode[min(t, 2028)][g])) for g in GR}
        idle_chips[str(t)] = {
            "mean_economic_carry_b": kr(float(sum(econ.values()).mean()), 2),
            "idle_stock_end_gw": pct(end_chips[t], 1),
            "avg_idle_gw": pct(avg_chips[t], 2),
            "it_value_idle_end_b": pct(held[t] * price[min(t, 2028)], 0),
            "idle_stock_end_gw_held": pct(held[t], 1),
            "orders_deferred_gw": pct(deferred[t], 1) if t in deferred else None,
            "orders_deferred_b": pct(deferred[t] * price[min(t, 2028)], 1) if t in deferred else None,
            "mean_orders_deferred_gw": hround(float(deferred[t].mean()), 2) if t in deferred else None,
            "mean_orders_deferred_b": hround(float((deferred[t] * price[min(t, 2028)]).mean()), 1) if t in deferred else None,
            "economic_carry_b": pct(sum(econ.values()), 1),
            "cash_carry_b": pct(sum(cash.values()), 1),
            "revenue_delayed_b": pct(sum(revd.values()), 1),
            "p_any_idle_chips_end": hround(float((end_chips[t] > 0).mean()), 3),
            "by_holder": {g: {"share_of_idle": pct(hshare[t][g], 3),
                              "economic_carry_b": pct(econ[g], 2),
                              "cash_carry_b": pct(cash[g], 2),
                              "revenue_delayed_b": pct(revd[g], 2),
                              "ebitda_delayed_b": pct(revd[g] * mar, 2),
                              "economic_carry_pct_of_capex": pct(100 * econ[g] / capx[g], 2)} for g in GR},
        }

    # ---------------- 3) idle power 2028-2030 ----------------
    IP = I["idle_power"]
    end_pow = {t: np.maximum(-cum[t], 0) for t in YEARS}
    CN = I["cancellations"]
    kb = {t: tri(CN["built_share"][str(t)]) for t in (2029, 2030)}
    built = {2028: end_pow[2028]}
    cancel = {}
    for t in (2029, 2030):
        d = end_pow[t] - end_pow[t - 1]
        built[t] = np.maximum(built[t - 1] + kb[t] * np.maximum(d, 0) + np.minimum(d, 0), 0)
        cancel[t] = (1 - kb[t]) * np.maximum(d, 0)
    avg_pow = {2028: 0.5 * (end_pow[2027] + end_pow[2028]),
               2029: 0.5 * (built[2028] + built[2029]),
               2030: 0.5 * (built[2029] + built[2030])}

    pue = tri(IP["pue_peak"])
    itf = 1.0 / pue
    rent = tri(IP["rent_usd_per_kw_it_month"])
    rent_gw = rent * 12 * 1e6 * itf / 1e9                                  # $B per facility GW-year
    om = tri(IP["owner_cash_om_b_per_gw_yr"])
    own_econ_gw = om + tri(IP["owner_capex_m_per_it_mw"]) * itf * tri(IP["owner_capital_charge"])   # $M/IT MW = $B/IT GW
    UM = IP["utility_min"]
    ons = tri(IP["onsite_share"])
    util_gw = (UM["td_min_share"] * tri(UM["td_usd_per_kw_month"]) + UM["gen_min_share"] * tri(UM["gen_usd_per_kw_month"])) \
        * 12 * 1e6 / 1e9 * tri(UM["coverage"]) * (1 - ons)
    onsite_gw = ons * tri(IP["onsite_fixed_b_per_gw_yr"])
    lease = {g: tri(IP["lease_share"][g]) for g in GR}
    cash_fc = {g: lease[g] * rent_gw + (1 - lease[g]) * om + util_gw + onsite_gw for g in GR}
    econ_fc = {g: lease[g] * rent_gw + (1 - lease[g]) * own_econ_gw + util_gw + onsite_gw for g in GR}

    pi_raw = {g: tri(IP["pipeline_share"][g]) for g in GR}
    pi_tot = sum(pi_raw.values())
    pi = {g: pi_raw[g] / pi_tot for g in GR}


    def short_weights(short):
        ps = {g: pi[g] * short[g] for g in GR}
        tot = sum(ps.values())
        return {g: np.where(tot > 1e-9, ps[g] / np.maximum(tot, 1e-9), pi[g]) for g in GR}


    short = {g: np.maximum(0.0, 1.0 - ratio28[g]) for g in GR}
    w_short = short_weights(short)
    lam = IP["base_blend_pro_rata"]
    w_base = {g: lam * pi[g] + (1 - lam) * w_short[g] for g in GR}
    short_pb = dict(short)
    short_pb["ig4"] = np.full(N, 1.0 - glo[2028]["ig4"] / gmode[2028]["ig4"])
    w_pull = short_weights(short_pb)
    # 2027-2028 US AI pipeline (energized, facility GW): model P50, scenario-weighted
    pipe_gw = sum(w * (SC[s][2027]["energized"][1] + SC[s][2028]["energized"][1]) for s, w in W.items())
    cw = IP["lab_chain"]["chain_weight"]
    cpart = {g: pi[g] * cw[g] for g in GR}
    npart = {g: pi[g] * (1 - cw[g]) for g in GR}
    c_tot = sum(cpart.values())
    n_tot = sum(npart.values())
    cap_chain = tri(IP["lab_chain"]["cap_share_of_pipeline"]) * c_tot * pipe_gw


    # WS18 site ledger: the split of idle power that the lab-chain site ledger gives (supply/chains). Triangle with the
    # ledger's idle-weighted mean, linked to the group's own 2028 money shortfall, normalized. Own random stream.
    SL = IP["site_ledger"]
    rng_sl = np.random.default_rng(int(I["seed"]) + 18)
    link = float(SL["money_link"])
    w_site_raw = {}
    for g in GR:
        lo, mu, hi = SL["shares_2028"][g]
        mode = min(max(3 * mu - lo - hi, lo), hi)
        zs = -(ratio28[g] - ratio28[g].mean()) / max(float(ratio28[g].std()), 1e-12)   # high = short of money
        x = math.sqrt(link) * zs + math.sqrt(1 - link) * rng_sl.standard_normal(N)
        w_site_raw[g] = tri_u(ncdf(x), lo, mode, hi)
    w_site_tot = sum(w_site_raw.values())
    w_site = {g: w_site_raw[g] / w_site_tot for g in GR}


    def alloc(case, t):
        tot = avg_pow[t]
        if case == "lab_chain":
            to_c = np.minimum(tot, cap_chain)
            rest = tot - to_c
            return {g: to_c * cpart[g] / c_tot + rest * npart[g] / n_tot for g in GR}
        w = {"base": w_base, "pro_rata": pi, "shortfall_only": w_short, "ig_pullback": w_pull, "site_ledger": w_site}[case]
        return {g: tot * w[g] for g in GR}


    ocf = {g: tri(v) for g, v in IP["ocf_2028_b"].items() if g in GR}
    CASES = ["base", "pro_rata", "shortfall_only", "lab_chain", "ig_pullback", "site_ledger"]
    idle_power = {}
    for t in (2028, 2029, 2030):
        yr = {"avg_idle_gw": pct(avg_pow[t], 1), "idle_end_gw_model": pct(end_pow[t], 1),
              "idle_end_gw_built": pct(built[t], 1), "p_idle_power_end": hround(float((end_pow[t] > 0).mean()), 3),
              "cases": {}}
        end_stock = end_pow[t] if t == 2028 else built[t]
        tail = avg_pow[t] > np.percentile(avg_pow[t], 75)
        for case in CASES:
            a = alloc(case, t)
            cash = {g: a[g] * cash_fc[g] for g in GR}
            econ = {g: a[g] * econ_fc[g] for g in GR}
            tot_cash = sum(cash.values())
            chain = cash["oracle"] + cash["labs"] + 0.5 * cash["neo"]
            # run rate at year end: the end stock split like the year's average stock
            share_end = {g: a[g] / np.maximum(avg_pow[t], 1e-9) for g in GR}
            run = {g: np.where(avg_pow[t] > 1e-9, share_end[g], pi[g]) * end_stock * cash_fc[g] for g in GR}
            c = {"cash_fixed_charges_b": pct(tot_cash, 1), "economic_carry_b": pct(sum(econ.values()), 1),
                 "mean_cash_b": hround(float(tot_cash.mean()), 2), "mean_economic_b": hround(float(sum(econ.values()).mean()), 2),
                 "cash_run_rate_end_b": pct(sum(run.values()), 1),
                 "lab_chain_share_of_cash": pct(chain / np.maximum(tot_cash, 1e-9), 3),
                 "lab_chain_share_dollar_weighted": hround(float(chain.sum() / max(tot_cash.sum(), 1e-9)), 3),
                 "lab_chain_share_dollar_weighted_top_quartile": hround(float(chain[tail].sum() / max(tot_cash[tail].sum(), 1e-9)), 3),
                 "by_group": {}}
            for g in GR:
                row = {"idle_gw": pct(a[g], 2), "cash_fixed_charges_b": pct(cash[g], 2), "economic_carry_b": pct(econ[g], 2),
                       "cash_run_rate_end_b": pct(run[g], 2),
                       "mean_cash_b": hround(float(cash[g].mean()), 2),
                       "share_of_cash_dollar_weighted": hround(float(cash[g].sum() / max(tot_cash.sum(), 1e-9)), 3),
                       "share_of_cash_top_quartile": hround(float(cash[g][tail].sum() / max(tot_cash[tail].sum(), 1e-9)), 3),
                       "cash_pct_of_2028_capex_plan": pct(100 * cash[g] / gmode[2028][g], 2)}
                if g in ocf:
                    row["cash_pct_of_2028_ocf"] = pct(100 * cash[g] / ocf[g], 2)
                    row["run_rate_pct_of_2028_ocf"] = pct(100 * run[g] / ocf[g], 2)
                    row["p_cash_above_5pct_ocf"] = hround(float((cash[g] > 0.05 * ocf[g]).mean()), 3)
                    row["p_cash_above_10pct_ocf"] = hround(float((cash[g] > 0.10 * ocf[g]).mean()), 3)
                    row["p_cash_above_20pct_ocf"] = hround(float((cash[g] > 0.20 * ocf[g]).mean()), 3)
                c["by_group"][g] = row
            yr["cases"][case] = c
        idle_power[str(t)] = yr

    # obligor view, 2028 base: what each group pays as tenant rent, owner carry, utility minimums, on-site capacity
    a28 = alloc("base", 2028)
    obligor_2028 = {g: {"rent_b": pct(a28[g] * lease[g] * rent_gw, 2), "owner_cash_b": pct(a28[g] * (1 - lease[g]) * om, 2),
                        "utility_minimums_b": pct(a28[g] * util_gw, 2), "onsite_capacity_b": pct(a28[g] * onsite_gw, 2)}
                    for g in GR}

    # ---------------- 4) cancellations 2029-2030 ----------------
    CC = CN["cost_b_per_gw"]
    cost_gw = tri(CC["utility_exit_and_security"]) + tri(CC["equipment_deposits"]) + tri(CC["lease_termination_or_dev_cost"])
    canc = {}
    for t in (2029, 2030):
        cost = cancel[t] * cost_gw
        canc[str(t)] = {"cancelled_or_deferred_gw": pct(cancel[t], 1), "one_off_cost_b": pct(cost, 1),
                        "by_group_cost_b": {g: pct(cost * w_base[g], 2) for g in GR}}
    tot_c = (cancel[2029] + cancel[2030]) * cost_gw
    canc["2029_2030"] = {"cancelled_or_deferred_gw": pct(cancel[2029] + cancel[2030], 1), "one_off_cost_b": pct(tot_c, 1)}

    # ---------------- expected cost by year and carrier (means add up; for the chart) ----------------
    # economic view for both kinds: chips = depreciation + financing; power = lessee rent or owner capital charge + O&M,
    # utility minimums, on-site capacity (base allocation), plus one-off cancellation costs in 2029-2030
    chart = {}
    for t in YEARS:
        value = avg_chips[t] * val_price[t]
        chips_g = {g: value * hshare[t][g] * (dep + fin[g]) for g in GR}
        pow_g = {g: np.zeros(N) for g in GR}
        if t >= 2028:
            a = alloc("base", t)
            pow_g = {g: a[g] * econ_fc[g] + (cancel[t] * cost_gw * w_base[g] if t in cancel else 0.0) for g in GR}
        tot = sum(chips_g.values()) + sum(pow_g.values())
        # WP108: the group means are stored at six decimals, so a sum of them (the report's split of the mean)
        # is rounded once when shown
        chart[str(t)] = {"chips_by_group_mean_b": {g: hround(float(chips_g[g].mean()), 6) for g in GR},
                         "power_by_group_mean_b": {g: hround(float(pow_g[g].mean()), 6) for g in GR},
                         "chips_total_p50_b": hround(float(np.percentile(sum(chips_g.values()), 50)), 1),
                         "chips_total_p90_b": hround(float(np.percentile(sum(chips_g.values()), 90)), 1),
                         "power_total_p50_b": hround(float(np.percentile(sum(pow_g.values()), 50)), 1),
                         "power_total_p90_b": hround(float(np.percentile(sum(pow_g.values()), 90)), 1),
                         "p_chips_and_power_idle_same_year": hround(float(((sum(chips_g.values()) > 0.05) &
                                                                          (sum(pow_g.values()) > 0.05)).mean()), 3),
                         "total_mean_b": kr(float(tot.mean()), 1), "total_p50_b": hround(float(np.percentile(tot, 50)), 1),
                         "total_p90_b": hround(float(np.percentile(tot, 90)), 1),
                         "of_which_cancellation_mean_b": hround(float((cancel[t] * cost_gw).mean()), 2) if t in cancel else 0.0}

    # ---------------- checks ----------------
    checks = {"rho_cum_chain": rho, "pipeline_2027_2028_gw_p50": hround(pipe_gw, 1),
              "rent_per_facility_gw_yr_b": pct(rent_gw, 2), "owner_economic_per_facility_gw_yr_b": pct(own_econ_gw, 2),
              "utility_minimum_per_facility_gw_yr_b": pct(util_gw, 3), "onsite_capacity_per_facility_gw_yr_b": pct(onsite_gw, 3),
              "cash_fixed_charge_per_gw_yr_b": {g: pct(cash_fc[g], 2) for g in GR},
              "economic_fixed_charge_per_gw_yr_b": {g: pct(econ_fc[g], 2) for g in GR},
              "pipeline_share": {g: pct(pi[g], 3) for g in GR},
              "money_shortfall_2028": {g: {"p_short": hround(float((short[g] > 0).mean()), 3), "short_pct": pct(100 * short[g], 1)} for g in GR},
              "fit": {}}
    for s in W:
        zz = {}
        for t in YEARS:
            x = two_piece_lin(z[t], SC[s][t]["cum_gap"])
            zz[str(t)] = {"cum_gap_sim": pct(x, 1), "cum_gap_model": SC[s][t]["cum_gap"],
                          "p_idle_power_sim": hround(float((x < 0).mean()), 3), "p_idle_power_model": SC[s][t]["p_idle_power_end"]}
        checks["fit"][s] = zz
    checks["p_idle_power_end_weighted"] = {str(t): [hround(float((cum[t] < 0).mean()), 3), G["idle_power_end_weighted"][str(t)]]
                                           for t in YEARS}
    checks["corr_money_factor_vs_idle_power_2028"] = hround(float(np.corrcoef(m[2028], end_pow[2028])[0, 1]), 3)
    checks["site_ledger_split"] = {g: {"p10_p50_p90": pct(w_site[g], 3), "mean": hround(float(w_site[g].mean()), 3),
                                       "idle_weighted_2028": hround(float((w_site[g] * avg_pow[2028]).sum() / max(avg_pow[2028].sum(), 1e-9)), 3)}
                                   for g in GR}
    checks["base_split_idle_weighted_2028"] = {g: hround(float((w_base[g] * avg_pow[2028]).sum() / max(avg_pow[2028].sum(), 1e-9)), 3)
                                               for g in GR}

    out = {
        "basis": {"draws": N, "seed": int(I["seed"]), "inputs": inp, "gap_model": gap_path, "money": [mb_path, mi_path],
                  "unit": "facility GW at design peak (gap model, current results file); $B nominal per year unless noted",
                  "groups": I["group_names"]},
        "idle_chips": idle_chips,
        "idle_power": idle_power,
        "obligor_2028_base": obligor_2028,
        "cancellations": canc,
        "chart_expected_cost_b": chart,
        "exposures": I["exposures"],
        "market_prices": I["market_prices"],
        "obligor_map": I["obligor_map"],
        "checks": checks,
    }
    return dict(out=out, rho=rho, pipe_gw=pipe_gw, idle_chips=idle_chips, idle_power=idle_power, CASES=CASES,
                canc=canc, chart=chart, checks=checks, GR=GR)


_R = compute(W0, SC0)
out, rho, pipe_gw, idle_chips, idle_power = _R["out"], _R["rho"], _R["pipe_gw"], _R["idle_chips"], _R["idle_power"]
CASES, canc, chart, checks = _R["CASES"], _R["canc"], _R["chart"], _R["checks"]

# ---------------- 5) views by world (WORKPLAN row 31 (a), 2026-12-18) ----------------
# The same steps 1-4, run on mixtures of the gap model's 20 worlds (5 power paths x 4 chip paths; gap results,
# recon_grid, each cell with its own cum-gap quantiles) with the weights of recon/inputs/outside_reports.json:
# the inside view (70% our power path, 30% the government pace; our chips: a check that the cells give back the base
# view), the reconciled view (all 20 worlds) and the four worlds (power arrives or is slow x money caps chips or is
# ample). Within a world, tenant shares of idle power still use the money model's capex draws, as in the base view;
# in the money-ample worlds that overstates each group's money shortfall, but idle power is small there.
RECON_PATH = sys.argv[6] if len(sys.argv) > 6 else os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..",
                                                                "recon", "inputs", "outside_reports.json")
views = None
if G.get("recon_grid") and os.path.exists(RECON_PATH):
    RO = json.load(open(RECON_PATH))
    SCC = {}
    for _p, _row in G["recon_grid"]["cells"].items():
        for _c, _rows in _row.items():
            if "cum_gap" not in _rows[0]:
                raise SystemExit("recon_grid cells have no cum_gap: re-run model/gap_model_v4.py first")
            SCC[_p + "|" + _c] = {r["year"]: dict(r, p_idle_power_end=r["p_idle_power_gt"]["0"]) for r in _rows}

    def cell_weights(ws, keep_p=None, keep_c=None):
        cw_ = {}
        for _p, wp in ws["power"].items():
            if keep_p and _p not in keep_p:
                continue
            for _c, wc in ws["chips"].items():
                if keep_c and _c not in keep_c:
                    continue
                if wp * wc > 0:
                    cw_[_p + "|" + _c] = wp * wc
        tot_ = sum(cw_.values())
        return {k_: v_ / tot_ for k_, v_ in cw_.items()}

    def view_summary(R, Wv):
        ic, ip = R["idle_chips"], R["idle_power"]
        keep = ("mean_cash_b", "cash_fixed_charges_b", "cash_pct_of_2028_ocf", "p_cash_above_10pct_ocf", "p_cash_above_20pct_ocf")
        return {
            "weights": {k_: hround(v_, 4) for k_, v_ in Wv.items()},
            "idle_chips": {t: {k_: ic[t][k_] for k_ in ("p_any_idle_chips_end", "idle_stock_end_gw", "idle_stock_end_gw_held", "avg_idle_gw",
                                                          "it_value_idle_end_b", "economic_carry_b", "mean_economic_carry_b", "cash_carry_b",
                                                          "orders_deferred_gw", "mean_orders_deferred_gw", "mean_orders_deferred_b")} for t in ic},
            "idle_power": {t: {"avg_idle_gw": ip[t]["avg_idle_gw"], "idle_end_gw_built": ip[t]["idle_end_gw_built"],
                               "p_idle_power_end": ip[t]["p_idle_power_end"],
                               "base_case": {"cash_fixed_charges_b": ip[t]["cases"]["base"]["cash_fixed_charges_b"],
                                             "mean_cash_b": ip[t]["cases"]["base"]["mean_cash_b"],
                                             "economic_carry_b": ip[t]["cases"]["base"]["economic_carry_b"],
                                             "by_group": {g: {k_: v_ for k_, v_ in ip[t]["cases"]["base"]["by_group"][g].items() if k_ in keep}
                                                          for g in R["GR"]}},
                               "site_ledger_case_mean_cash_b": {g: ip[t]["cases"]["site_ledger"]["by_group"][g]["mean_cash_b"] for g in R["GR"]}}
                           for t in ip},
            "cancellations": R["canc"],
            "chart_expected_cost_b": R["chart"],
            "checks": {"rho_cum_chain": R["rho"], "pipeline_2027_2028_gw_p50": hround(R["pipe_gw"], 1)},
        }

    views = {"basis": "Steps 1-4 run on mixtures of the gap model's 20 worlds with the weights of recon/inputs/outside_reports.json. "
                      "inside_view = 70% our power path and 30% the government pace, our chips (it should give back the base view); "
                      "reconciled = all 20 worlds; worlds = the four groups of recon/ (power arrives: SemiAnalysis-like, ours, the "
                      "government pace; slow: about 25 or 17 GW a year; money caps chips: low or ours; ample: money x 1.3 or the "
                      "physical ceilings), each with the reconciled weights inside it. Means add up across worlds with p_world.",
             "recon_inputs": "recon/inputs/outside_reports.json", "sets": {}, "worlds": {}}
    for _name in ("inside_view", "reconciled", "outside_view", "equal_weights"):
        _W = cell_weights(RO["weights"][_name])
        views["sets"][_name] = view_summary(compute(_W, SCC), _W)
    _FW = RO["four_worlds"]
    _RW = RO["weights"]["reconciled"]
    for _wd in _FW["worlds"]:
        _kp, _kc = _FW["power"][_wd["power"]], _FW["chips"][_wd["chips"]]
        _W = cell_weights(_RW, _kp, _kc)
        _s = view_summary(compute(_W, SCC), _W)
        _s["name"] = _wd["name"]
        _s["p_world"] = hround(sum(_RW["power"].get(x, 0) for x in _kp) * sum(_RW["chips"].get(x, 0) for x in _kc), 4)
        views["worlds"][_wd["id"]] = _s
    # check: the inside view on the cells against the base view (same weights, same draws)
    views["check_inside_view_vs_base"] = {
        t: {"base_total_mean_b": chart[t]["total_mean_b"], "cells_total_mean_b": views["sets"]["inside_view"]["chart_expected_cost_b"][t]["total_mean_b"]}
        for t in chart}
    out["views"] = views

# ---------------- 6) views at on-time base rates (WORKPLAN row 37, 2026-12-18) ----------------
# The same steps 1-4, run on the gap model's rows for each case of sites/arrival_rates.py (each evidence grade of the 2027
# and 2028 power cut by the share of 2025-2026 projects that came online on time, and part of the 2027 slip switched on
# in 2028): our power path with the case's factors, and the four chip paths of the reconciliation with the reconciled chip
# weights. The case 'base' is the same mix with the model's power as it is, so the move from it is the effect of the rates
# alone. As in the other views, the tenant shares of idle power use the money model's capex draws, and the 2027 holders of
# idle chips are the 2027 buyers.
ARR_PATH = sys.argv[7] if len(sys.argv) > 7 else os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..",
                                                             "sites", "out", "arrival_base_rates.json")
if views is not None and os.path.exists(ARR_PATH):
    ARR = json.load(open(ARR_PATH))
    if all("gap_rows" in _c for _c in ARR["cases"]):
        _WCH = ARR["chip_weights"]
        _br = {"basis": "Steps 1-4 run on the gap model's rows for each case of sites/arrival_rates.py: our power path times the "
                        "case's factors, the four chip paths of the reconciliation with the reconciled chip weights. 'base' = the "
                        "same mix with the model's power as it is. Holders of idle chips: the 2027 buyers (money model funding "
                        "split x US weight x delay tilt), as in the base view.",
               "source": "sites/out/arrival_base_rates.json", "chip_weights": _WCH, "cases": {}}
        for _c in ARR["cases"]:
            _SCb = {_c["id"] + "|" + _ch: {_r["year"]: _r for _r in _rows} for _ch, _rows in _c["gap_rows"].items()}
            _Wb = {_c["id"] + "|" + _ch: float(_WCH[_ch]) for _ch in _c["gap_rows"] if float(_WCH.get(_ch, 0)) > 0}
            _Rb = compute(_Wb, _SCb)
            _s = view_summary(_Rb, _Wb)
            _s["text"] = _c["text"]
            _s["power_gw"] = _c["power_gw"]
            _s["p_chips_limit_blend"] = {_y: _c[_y]["p_year"]["blend"] for _y in ("2027", "2028")}
            _s["idle_chips_by_holder"] = {_t: {_g: {_k: _Rb["idle_chips"][_t]["by_holder"][_g][_k]
                                                    for _k in ("share_of_idle", "economic_carry_b", "cash_carry_b",
                                                               "economic_carry_pct_of_capex", "ebitda_delayed_b")}
                                               for _g in _Rb["GR"]} for _t in ("2027", "2028")}
            _br["cases"][_c["id"]] = _s
        _b0 = _br["cases"].get("base")
        if _b0:
            _br["change_from_base"] = {
                _k: {_t: {"idle_chips_end_p50_gw": hround(unr(_v["idle_chips"][_t]["idle_stock_end_gw"][1]) - unr(_b0["idle_chips"][_t]["idle_stock_end_gw"][1]), 1),
                          "mean_economic_carry_b": hround(unr(_v["idle_chips"][_t]["mean_economic_carry_b"]) - unr(_b0["idle_chips"][_t]["mean_economic_carry_b"]), 2),
                          "total_mean_b": hround(unr(_v["chart_expected_cost_b"][_t]["total_mean_b"]) - unr(_b0["chart_expected_cost_b"][_t]["total_mean_b"]), 1)}
                     for _t in ("2027", "2028", "2029", "2030")}
                for _k, _v in _br["cases"].items() if _k != "base"}
        views["base_rates"] = _br
    else:
        print("sites/out/arrival_base_rates.json has no gap_rows: run sites/arrival_rates.py again", file=sys.stderr)
json.dump(out, open(out_path, "w"), indent=1)

# ---------------- console summary ----------------
print("rho chain:", rho, " pipeline 2027-28 GW:", hround(pipe_gw, 1))
for t in (2026, 2027):
    r = idle_chips[str(t)]
    print(t, "idle chips end GW", r["idle_stock_end_gw"], "IT value idle end $B", r["it_value_idle_end_b"],
          "econ carry", r["economic_carry_b"], "cash carry", r["cash_carry_b"], "rev delayed", r["revenue_delayed_b"])
    for g in GR:
        h = r["by_holder"][g]
        print("   ", g, "share", h["share_of_idle"], "econ", h["economic_carry_b"], "%capex", h["economic_carry_pct_of_capex"],
              "ebitda delayed", h["ebitda_delayed_b"])
for t in (2028, 2029, 2030):
    r = idle_power[str(t)]
    print(t, "avg idle GW", r["avg_idle_gw"], "end model", r["idle_end_gw_model"], "end built", r["idle_end_gw_built"])
    for case in CASES:
        c = r["cases"][case]
        print("   ", case, "cash", c["cash_fixed_charges_b"], "run-rate end", c["cash_run_rate_end_b"], "econ", c["economic_carry_b"],
              "chain share P", c["lab_chain_share_of_cash"], "$-wtd", c["lab_chain_share_dollar_weighted"],
              "top-q", c["lab_chain_share_dollar_weighted_top_quartile"])
        if case in ("base", "lab_chain", "site_ledger"):
            for g in GR:
                b = c["by_group"][g]
                print("       ", g, "GW", b["idle_gw"], "cash", b["cash_fixed_charges_b"], "mean", b["mean_cash_b"],
                      "$-share", b["share_of_cash_dollar_weighted"], "top-q", b["share_of_cash_top_quartile"],
                      "%ocf", b.get("cash_pct_of_2028_ocf", ""), "P>10%", b.get("p_cash_above_10pct_ocf", ""),
                      "P>20%", b.get("p_cash_above_20pct_ocf", ""))
print("cancellations", canc)
for t, r in chart.items():
    print("chart", t, "chips", r["chips_by_group_mean_b"], "P90", r["chips_total_p90_b"], "| power", r["power_by_group_mean_b"],
          "P90", r["power_total_p90_b"], "| total mean", r["total_mean_b"], "P50", r["total_p50_b"], "P90", r["total_p90_b"],
          "canc", r["of_which_cancellation_mean_b"])
for t in YEARS:
    r = idle_chips[str(t)]
    print("idle chips", t, "end", r["idle_stock_end_gw"], "avg", r["avg_idle_gw"], "econ", r["economic_carry_b"], "mean", r["mean_economic_carry_b"])
print("checks fit", json.dumps(checks["fit"])[:1500])
print("weighted P(idle power)", checks["p_idle_power_end_weighted"], "corr m28 vs idle", checks["corr_money_factor_vs_idle_power_2028"])
print("per GW-yr: rent", checks["rent_per_facility_gw_yr_b"], "owner econ", checks["owner_economic_per_facility_gw_yr_b"],
      "util", checks["utility_minimum_per_facility_gw_yr_b"], "onsite", checks["onsite_capacity_per_facility_gw_yr_b"])
print("cash FC per GW", checks["cash_fixed_charge_per_gw_yr_b"])
print("shortfall", checks["money_shortfall_2028"])

if views:
    print("views (mean expected cost $B by year, chips | power):")
    for _k, _v in list(views["sets"].items()) + list(views["worlds"].items()):
        print("  %-14s" % _k, ("p_world %.3f " % _v["p_world"]) if "p_world" in _v else "",
              " ".join("%s: %.1f | %.1f" % (t, sum(_v["chart_expected_cost_b"][t]["chips_by_group_mean_b"].values()),
                                           sum(_v["chart_expected_cost_b"][t]["power_by_group_mean_b"].values())) for t in _v["chart_expected_cost_b"]))
    print("check inside view vs base:", json.dumps(views["check_inside_view_vs_base"]))
    if views.get("base_rates"):
        print("views at on-time base rates (idle chips end P50 GW; mean econ carry $B; total mean $B), 2027 | 2028:")
        for _k, _v in views["base_rates"]["cases"].items():
            _ic = _v["idle_chips"]
            print("  %-17s" % _k, " | ".join("%s end %s econ %.2f total %.1f" % (t, _ic[t]["idle_stock_end_gw"], _ic[t]["mean_economic_carry_b"],
                                                                                 _v["chart_expected_cost_b"][t]["total_mean_b"]) for t in ("2027", "2028")),
                  "| chips by group 2027", _v["chart_expected_cost_b"]["2027"]["chips_by_group_mean_b"])
