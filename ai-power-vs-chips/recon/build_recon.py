"""Reconciliation with outside reports (2026-12-16).

Reads the database of outside figures (recon/inputs/outside_reports.json) and the model outputs, puts each outside
figure on our basis with the factor stated in the database, and scores each of our headline numbers against them.
It also blends the grid of outside "worlds" that the gap model ran (key recon_grid) with three sets of weights.

Writes recon/out/recon.json and recon/out/scorecard.md. No random draws: every number comes from the inputs.

Usage: python3 -I recon/build_recon.py recon/inputs/outside_reports.json model/results/gap_results_v4.json \
           model/results/chip_inputs_v4.json supply/money/out/money_balance.json supply/money/inputs/money_inputs.json \
           recon/out/recon.json recon/out/scorecard.md
"""
import json, sys
from decimal import Decimal, ROUND_HALF_UP
import os as _os, sys as _sys  # noqa: E401  WP109: one rounding rule for every script
_sys.path.insert(0, _os.path.join(_os.path.dirname(_os.path.abspath(__file__)), "..", "lib"))
from hround import hround, hq  # noqa: E402  (lib/hround.py: round half-up on a tie, as the doc does)

db_path, gap_path, ci_path, mb_path, mi_path, out_path, md_path = sys.argv[1:8]
DB = json.load(open(db_path, encoding="utf-8"))
GAP = json.load(open(gap_path))
CI = json.load(open(ci_path))
MB = json.load(open(mb_path))
MI = json.load(open(mi_path))
YEARS = GAP["years"]
BASE = {r["year"]: r for r in GAP["base"]}
SUMS = GAP["recon_sums"]
GRID = GAP["recon_grid"]
SRC = {s["id"]: s for s in DB["sources"]}


class Stored(float):
    """WP108: a store that keeps the raw value it came from. json writes the stored value and the sums below use it
    as before; the scorecard rounds once from .raw (136.511 shows 137, not 136 from the store 136.5)."""
    __slots__ = ("raw",)


def _stored(v, x):
    s = Stored(v)
    s.raw = getattr(x, "raw", float(x))
    return s


def r1(x):
    return None if x is None else _stored(hround(float(x) + 1e-9, 1), x)


def r3(x):
    return _stored(hround(float(x) + 1e-12, 3), x)


def pct(x):
    """Whole percent, half-up (away from zero), from the unrounded ratio: no double rounding."""
    v = int(abs(float(x)) * 100 + 0.5 + 1e-9)
    return v if x >= 0 else -v


# ---------------------------------------------------------------- energy bridge (LBNL's ratios on our capacity)
L = DB["conversions"]["lbnl"]


def avg_fraction(idle, u_inf):
    """Average draw of an AI server as a share of its rated power, LBNL's formula with our reading of its inputs."""
    a = L["operational_power_fraction"]
    tr = L["utilization_training"] * a + (1 - L["utilization_training"]) * idle
    inf = u_inf * a + (1 - u_inf) * idle
    return L["training_share_of_ai_power_2030"] * tr + (1 - L["training_share_of_ai_power_2030"]) * inf


F_REF = avg_fraction(L["idle_fraction"], L["utilization_inference"])
F_HIGH = avg_fraction(L["high_inference"]["idle_fraction"], L["high_inference"]["utilization_inference"])
IT2FAC = DB["conversions"]["it_to_facility"]
SRV2FAC = IT2FAC * L["servers_to_it"]                       # rated server GW -> our facility GW
lbnl_ai_avg_gw = L["ai_server_twh_2030"] / 8.76              # average draw of AI servers, GW
lbnl_rated_gw = lbnl_ai_avg_gw / F_REF                       # rated AI server power in service in 2030
lbnl_stock_hi = lbnl_rated_gw * SRV2FAC                      # on our facility basis (bottom-up)
lbnl_stock_lo = lbnl_ai_avg_gw * L["pue_ai_2030"] / L["interconnection_utilization"]   # LBNL's flat 50% rule
stock = SUMS["us_ai_stock_mid_2030"]                         # p10, p50, p90: 2026-2030 cohorts, average over 2030
lbnl_ai_fac_twh = L["ai_server_twh_2030"] * L["pue_ai_2030"]
non_ai_twh = L["total_twh_2030"] - lbnl_ai_fac_twh


def our_twh(stock_gw, frac):
    return non_ai_twh + stock_gw / SRV2FAC * frac * 8.76 * L["pue_ai_2030"]


def our_twh_lf(stock_gw, lf):
    return non_ai_twh + stock_gw * lf * 8.76


ENERGY = {
    "basis": "US data-center electricity in 2030 on our path. AI part = our US AI capacity in service from the 2026-2030 cohorts "
             "(average over 2030; LBNL's 5-year life keeps the same cohorts) converted with LBNL's ratios. Non-AI part = LBNL's.",
    "lbnl_average_draw_share_of_rated": {"reference": r3(F_REF), "high_inference": r3(F_HIGH)},
    "lbnl_non_ai_twh_2030": r1(non_ai_twh),
    "our_us_ai_stock_gw_p10_p50_p90": stock,
    "our_twh_2030": {
        "at_lbnl_reference_utilization": [r1(our_twh(s, F_REF)) for s in stock],
        "at_lbnl_high_inference_utilization": [r1(our_twh(s, F_HIGH)) for s in stock],
        "at_70pct_load_factor_of_design_peak": [r1(our_twh_lf(s, DB["conversions"]["doc_load_factor"])) for s in stock],
    },
    "implied_use_of_design_peak": {"reference": r3(F_REF * L["pue_ai_2030"] / SRV2FAC), "high_inference": r3(F_HIGH * L["pue_ai_2030"] / SRV2FAC)},
    "lbnl_us_ai_stock_2030_on_our_basis_gw": {"at_its_50pct_rule": r1(lbnl_stock_lo), "bottom_up_from_its_utilization": r1(lbnl_stock_hi)},
}

# ---------------------------------------------------------------- our values for each test
B4 = ("Alphabet", "Amazon", "Microsoft", "Meta")


def capex(names, year):
    return [sum(MI["buyers"][n]["capex_b"][year][i] for n in names) for i in range(3)]


def ours(path):
    """Returns (p10 or low, p50 or mode, p90 or high, kind)."""
    k = path.split(".")
    if k[0] == "base":
        return (*BASE[int(k[2])][k[1]], "p10_p50_p90")
    if k[0] == "sums":
        v = SUMS[k[1]] if len(k) == 2 else SUMS[k[1]][k[2]]
        return (*v, "p10_p50_p90")
    if k[0] == "onsite_np":
        return (*SUMS["btm_nameplate_by_year"][k[1]], "p10_p50_p90")
    if k[0] == "capex":
        return (*capex(B4 + (("Oracle",) if k[1] == "big5" else ()), k[2]), "low_mode_high")
    if path == "money.nvidia_2027":
        return (*MB["y2027"]["nvidia_revenue_buyers_fund_b_p10_p50_p90"], "p10_p50_p90")
    if path == "money.nvidia_2028":
        return (*MB["y2028"]["nvidia_revenue_buyers_fund_2028_b_p10_p50_p90"], "p10_p50_p90")
    if path == "energy.2030":
        e = ENERGY["our_twh_2030"]
        return (e["at_lbnl_reference_utilization"][1], e["at_lbnl_high_inference_utilization"][1],
                e["at_70pct_load_factor_of_design_peak"][1], "lbnl_use__high_inference__70pct_load_factor")
    raise KeyError(path)


def median(xs):
    xs = sorted(xs)
    n = len(xs)
    return xs[n // 2] if n % 2 else 0.5 * (xs[n // 2 - 1] + xs[n // 2])


# One outside figure is computed here, not typed in: LBNL's US AI capacity in 2030 on our basis
COMPUTED = {"lbnl_stock": dict(id="lbnl_stock_2030", source="lbnl_2025_update", what="LBNL reference case: US AI capacity in service in 2030, on our basis",
                               as_published="357 TWh for AI servers in 2030; idle power 20% of rated; utilization 80% (training) and 20% (inference); training 20% of AI power",
                               lo=lbnl_stock_lo, hi=lbnl_stock_hi, factor_lo=1.0, factor_hi=1.0, quality="A", note="LBNL's own range is 521-843 TWh around 649 TWh.",
                               in_outside_range=True,
                               factor_note="Low = average draw x PUE 1.136 / 0.5 (LBNL's rule for interconnection capacity). High = rated server power "
                                           "(average draw / %.3f) x 1.05 x 1.2." % F_REF)}
TESTS = []
for t in DB["tests"]:
    lo, mid, hi, kind = ours(t["ours"])
    rows = []
    raw_mid = {}   # WP95 (2026-12-19): medians from raw mids, not from the rounded ones (round once)
    for d in DB["datapoints"] + ([dict(COMPUTED[t["computed"]], test=t["id"])] if t.get("computed") else []):
        if d["test"] != t["id"]:
            continue
        olo, ohi = d["lo"] * d["factor_lo"], d["hi"] * d["factor_hi"]
        if olo > ohi:
            olo, ohi = ohi, olo
        om = 0.5 * (olo + ohi)
        raw_mid[d["id"]] = om
        ref = mid if kind != "lbnl_use__high_inference__70pct_load_factor" else lo
        pos = "below our range" if ohi < lo else ("above our range" if olo > hi else "inside our range")
        rows.append({"id": d["id"], "source": d["source"], "publisher": SRC[d["source"]]["publisher"], "date": SRC[d["source"]]["date"],
                     "label": SRC[d["source"]]["label"], "quality": d["quality"], "what": d["what"], "as_published": d["as_published"],
                     "factor_note": d["factor_note"], "on_our_basis": [r1(olo), r1(ohi)], "mid": r1(om),
                     "ratio_to_ours": r3(om / ref), "position": pos, "note": d["note"], "in_outside_range": d["in_outside_range"],
                     "kind": d.get("kind", "forecast")})
    # forecasts and actuals set the outside range and median; floors and ceilings are bounds (2026-12-18)
    used = [r for r in rows if r["in_outside_range"] and r["kind"] in ("forecast", "actual")]
    floors = [r for r in rows if r["kind"] == "floor" and r["in_outside_range"]]
    ceils = [r for r in rows if r["kind"] == "ceiling" and r["in_outside_range"]]
    res = {"id": t["id"], "name": t["name"], "unit": t["unit"], "ours": [r1(lo), r1(mid), r1(hi)], "ours_kind": kind, "rows": rows,
           "n_outside": len(used), "n_sources": len({r["source"] for r in used}),
           "verdict": t["verdict"], "who_is_more_likely_right": t["who"],
           "conviction_before": t["conviction_before"], "conviction_after": t["conviction_after"]}
    if used:
        olo, ohi = min(r["on_our_basis"][0] for r in used), max(r["on_our_basis"][1] for r in used)
        om = median([raw_mid[r["id"]] for r in used])
        ref = mid if kind != "lbnl_use__high_inference__70pct_load_factor" else lo
        diff = ref / om - 1
        if abs(diff) <= 0.10:
            rule = "within 10% of the outside median"
        elif olo <= ref <= ohi:
            rule = "inside the outside range, %d%% %s the outside median" % (abs(pct(diff)), "above" if diff > 0 else "below")
        else:
            rule = "%s the outside range (%d%% %s the outside median)" % ("above" if ref > ohi else "below", abs(pct(diff)),
                                                                              "above" if diff > 0 else "below")
        res.update({"outside_range": [r1(olo), r1(ohi)], "outside_median": r1(om), "ours_vs_outside_median": r3(diff), "ours_vs_outside_median_pct": pct(diff), "rule_check": rule,
                    "outside_median_inside_our_range": bool(lo <= om <= hi)})
    if floors:
        f = max(floors, key=lambda r: r["mid"])
        res["floor"] = {"id": f["id"], "on_our_basis": f["on_our_basis"], "ours_below_floor": bool((mid if kind != "lbnl_use__high_inference__70pct_load_factor" else lo) < f["on_our_basis"][0])}
    if ceils:
        c = min(ceils, key=lambda r: r["mid"])
        res["ceiling"] = {"id": c["id"], "on_our_basis": c["on_our_basis"], "ours_above_ceiling": bool((mid if kind != "lbnl_use__high_inference__70pct_load_factor" else lo) > c["on_our_basis"][1])}
    if (floors or ceils) and "rule_check" in res:
        res["rule_check"] += "".join(["; below the floor" if res.get("floor", {}).get("ours_below_floor") else "",
                                      "; above the ceiling" if res.get("ceiling", {}).get("ours_above_ceiling") else ""])
    TESTS.append(res)

# ---------------------------------------------------------------- the grid of worlds, blended
PW, CW = GRID["power_worlds"], GRID["chip_worlds"]
CELLS = GRID["cells"]


def _raw_view(row):
    """WP111: a world's year with the gap model's six-decimal copies (raw6) in place of its 1- to 3-decimal stores,
    so every weighted view below rounds once from raw values. The stores stay in CELLS for the by-world tables."""
    r6 = row.get("raw6")
    if not r6:
        return row
    v = dict(row)
    for k in ("p_chips_bind", "p_idle_power_gt", "p_idle_chips_gt", "mean_idle_power_end", "mean_idle_chips_end", "mean_energized"):
        v[k] = r6[k]
    for k in ("idle_power_end", "idle_chips_end", "total_on", "chip_us", "chip_global"):
        v[k] = [row[k][0], r6[k + "_p50"], row[k][2]]
    return v


RAW = {p: {c: [_raw_view(r) for r in CELLS[p][c]] for c in CELLS[p]} for p in CELLS}


def blend(wset, fn):
    tot = 0.0
    for p, wp in wset["power"].items():
        for c, wc in wset["chips"].items():
            tot += wp * wc * fn(RAW[p][c])
    return tot


BLENDS = {}
for name, wset in DB["weights"].items():
    assert abs(sum(wset["power"].values()) - 1) < 1e-9 and abs(sum(wset["chips"].values()) - 1) < 1e-9, name
    b = {"weights": {"power": wset["power"], "chips": wset["chips"]}, "why": wset["why"],
         "p_chips_bind": {str(y): r3(blend(wset, lambda cell, t=t: cell[t]["p_chips_bind"])) for t, y in enumerate(YEARS)}}
    for t, y in ((2, 2028), (4, 2030)):
        ip20 = blend(wset, lambda cell, t=t: cell[t]["p_idle_power_gt"]["20"])
        ic20 = blend(wset, lambda cell, t=t: cell[t]["p_idle_chips_gt"]["20"])
        b["end_%d" % y] = {
            "p_idle_power_gt_gw": {x: r3(blend(wset, lambda cell, t=t, x=x: cell[t]["p_idle_power_gt"][x])) for x in ("0", "10", "20", "40")},
            "p_idle_chips_gt_gw": {x: r3(blend(wset, lambda cell, t=t, x=x: cell[t]["p_idle_chips_gt"][x])) for x in ("0", "10", "20", "40")},
            "p_neither_stock_above_20_gw": r3(1 - ip20 - ic20),
            "mean_idle_power_gw": r1(blend(wset, lambda cell, t=t: cell[t]["mean_idle_power_end"])),
            "mean_idle_chips_gw": r1(blend(wset, lambda cell, t=t: cell[t]["mean_idle_chips_end"])),
            "weighted_median_idle_power_gw": r1(blend(wset, lambda cell, t=t: cell[t]["idle_power_end"][1])),
            "weighted_median_idle_chips_gw": r1(blend(wset, lambda cell, t=t: cell[t]["idle_chips_end"][1])),
        }
    b["mean_energized_gw"] = {str(y): r1(blend(wset, lambda cell, t=t: cell[t]["mean_energized"])) for t, y in enumerate(YEARS)}
    b["mean_energized_2026_2030_gw"] = r1(sum(blend(wset, lambda cell, t=t: cell[t]["mean_energized"]) for t in range(5)))
    b["weighted_p50_total_on_gw"] = {str(y): r1(blend(wset, lambda cell, t=t: cell[t]["total_on"][1])) for t, y in enumerate(YEARS)}
    b["weighted_p50_chip_us_gw"] = {str(y): r1(blend(wset, lambda cell, t=t: cell[t]["chip_us"][1])) for t, y in enumerate(YEARS)}
    b["weighted_p50_chip_global_gw"] = {str(y): r1(blend(wset, lambda cell, t=t: cell[t]["chip_global"][1])) for t, y in enumerate(YEARS)}
    BLENDS[name] = b


# ---------------------------------------------------------------- the same blend when the two sides move together
# The blend above multiplies a power weight by a chip weight, so it treats the two sides as independent. One driver (the
# money that buyers can raise) moves both, so a world with more chips probably also has more power. This block keeps each
# set of side weights exactly as stated and adds a positive link between the sides: w_ij = u_i * v_j * exp(lam * s_i * t_j),
# with u and v found by iterative proportional fitting. s and t are the standardized logs of each path's five-year GW.
import math


def linked_weights(wp, wc, rho):
    ps, cs = list(wp), list(wc)
    s = [math.log(sum(RAW[p]["ours"][t]["total_on"][1] for t in range(5))) for p in ps]
    tt = [math.log(sum(RAW["ours"][c][t]["chip_us"][1] for t in range(5))) for c in cs]

    def standardize(x, w):
        m = sum(a * b for a, b in zip(x, w))
        sd = math.sqrt(sum(b * (a - m) ** 2 for a, b in zip(x, w)))
        return [(a - m) / sd for a in x]
    s, tt = standardize(s, [wp[p] for p in ps]), standardize(tt, [wc[c] for c in cs])

    def fit(lam):
        k = [[math.exp(lam * a * b) for b in tt] for a in s]
        u, v = [1.0] * len(ps), [1.0] * len(cs)
        for _ in range(2000):
            u = [wp[ps[i]] / sum(k[i][j] * v[j] for j in range(len(cs))) for i in range(len(ps))]
            v = [wc[cs[j]] / sum(k[i][j] * u[i] for i in range(len(ps))) for j in range(len(cs))]
        w = [[u[i] * k[i][j] * v[j] for j in range(len(cs))] for i in range(len(ps))]
        return w, sum(w[i][j] * s[i] * tt[j] for i in range(len(ps)) for j in range(len(cs)))
    lo, hi = 0.0, 50.0
    assert fit(hi)[1] > rho, ("the link asked for is above what these weights allow", fit(hi)[1])
    for _ in range(60):
        mid = (lo + hi) / 2
        if fit(mid)[1] < rho:
            lo = mid
        else:
            hi = mid
    w, got = fit((lo + hi) / 2)
    return {ps[i]: {cs[j]: w[i][j] for j in range(len(cs))} for i in range(len(ps))}, got


def blend_joint(w, fn):
    return sum(w[p][c] * fn(RAW[p][c]) for p in w for c in w[p])


LINKED = {"basis": "The same side weights with a positive link between the power paths and the chip paths (correlation of the "
                   "standardized logs of five-year GW). 0 = the independent blend above.", "rows": []}
for name in ("reconciled", "outside_view"):
    wset = DB["weights"][name]
    for rho in (0.3, 0.5, 0.7):
        w, got = linked_weights(wset["power"], wset["chips"], rho)
        assert abs(got - rho) < 1e-6
        for p in w:   # the side weights must not move
            assert abs(sum(w[p].values()) - wset["power"][p]) < 1e-9
        for c in wset["chips"]:
            assert abs(sum(w[p][c] for p in w) - wset["chips"][c]) < 1e-9
        row = {"weights": name, "link": rho,
               "p_chips_bind": {str(y): r3(blend_joint(w, lambda cell, t=t: cell[t]["p_chips_bind"])) for t, y in enumerate(YEARS)}}
        for t, y in ((2, 2028), (4, 2030)):
            ip20 = blend_joint(w, lambda cell, t=t: cell[t]["p_idle_power_gt"]["20"])
            ic20 = blend_joint(w, lambda cell, t=t: cell[t]["p_idle_chips_gt"]["20"])
            row["end_%d" % y] = {"p_idle_power_gt_20_gw": r3(ip20), "p_idle_chips_gt_20_gw": r3(ic20), "p_neither_stock_above_20_gw": r3(1 - ip20 - ic20),
                                 "mean_idle_power_gw": r1(blend_joint(w, lambda cell, t=t: cell[t]["mean_idle_power_end"])),
                                 "mean_idle_chips_gw": r1(blend_joint(w, lambda cell, t=t: cell[t]["mean_idle_chips_end"]))}
        row["mean_energized_2026_2030_gw"] = r1(sum(blend_joint(w, lambda cell, t=t: cell[t]["mean_energized"]) for t in range(5)))
        row["joint_weights"] = {p: {c: r3(w[p][c]) for c in w[p]} for p in w}
        LINKED["rows"].append(row)

# ---------------------------------------------------------------- the 20 worlds grouped into four
FW = DB["four_worlds"]
FOUR = {"basis": FW["_about"], "sets": {}}
for name, wset in DB["weights"].items():
    rows = []
    for wd in FW["worlds"]:
        ps = [p for p in FW["power"][wd["power"]] if p in wset["power"]]
        cs = [c for c in FW["chips"][wd["chips"]] if c in wset["chips"]]
        w = {(p, c): wset["power"][p] * wset["chips"][c] for p in ps for c in cs}
        tot = sum(w.values())

        def cond(fn, w=w, tot=tot):
            return None if tot <= 0 else sum(v * fn(RAW[p][c]) for (p, c), v in w.items()) / tot
        row = {"id": wd["id"], "name": wd["name"], "p_world": hround(tot, 4)}
        if tot > 0:
            row["p_chips_bind"] = {str(y): r3(cond(lambda cell, t=t: cell[t]["p_chips_bind"])) for t, y in enumerate(YEARS)}
            for t, y in ((2, 2028), (4, 2030)):
                row["end_%d" % y] = {"p_idle_power_gt_20_gw": r3(cond(lambda cell, t=t: cell[t]["p_idle_power_gt"]["20"])),
                                     "p_idle_chips_gt_20_gw": r3(cond(lambda cell, t=t: cell[t]["p_idle_chips_gt"]["20"])),
                                     "mean_idle_power_gw": r1(cond(lambda cell, t=t: cell[t]["mean_idle_power_end"])),
                                     "mean_idle_chips_gw": r1(cond(lambda cell, t=t: cell[t]["mean_idle_chips_end"]))}
            row["weighted_p50_total_on_gw"] = {str(y): r1(cond(lambda cell, t=t: cell[t]["total_on"][1])) for t, y in enumerate(YEARS)}
            row["weighted_p50_chip_us_gw"] = {str(y): r1(cond(lambda cell, t=t: cell[t]["chip_us"][1])) for t, y in enumerate(YEARS)}
            row["weighted_p50_chip_global_gw"] = {str(y): r1(cond(lambda cell, t=t: cell[t]["chip_global"][1])) for t, y in enumerate(YEARS)}
            row["mean_energized_2026_2030_gw"] = r1(sum(cond(lambda cell, t=t: cell[t]["mean_energized"]) for t in range(5)))
        rows.append(row)
    assert abs(sum(r["p_world"] for r in rows) - 1) < 1e-6, (name, [r["p_world"] for r in rows])
    FOUR["sets"][name] = rows
FOUR["texts"] = {wd["id"]: {k: wd[k] for k in ("name", "who", "short_side", "rent", "risk")} for wd in FW["worlds"]}

# check: the inside view must reproduce the doc's 70 / 30 weighted values
CHECK_INSIDE = {y: [BLENDS["inside_view"]["p_chips_bind"][y], GAP["weighted"][y]] for y in GAP["weighted"]}
assert all(abs(a - b) < 0.0015 for a, b in CHECK_INSIDE.values()), CHECK_INSIDE

MATRIX = {str(y): {p: {c: CELLS[p][c][t]["p_chips_bind"] for c in CW} for p in PW} for t, y in enumerate(YEARS)}
# WP111: the same run shares at six decimals (the gap model's raw6 copies), for scripts that weight the worlds again
MATRIX6 = {str(y): {p: {c: RAW[p][c][t]["p_chips_bind"] for c in CW} for p in PW} for t, y in enumerate(YEARS)}
IDLE = {str(y): {p: {c: {"idle_power_p50": CELLS[p][c][t]["idle_power_end"][1], "idle_chips_p50": CELLS[p][c][t]["idle_chips_end"][1],
                         "p_idle_power_gt_20": CELLS[p][c][t]["p_idle_power_gt"]["20"], "p_idle_chips_gt_20": CELLS[p][c][t]["p_idle_chips_gt"]["20"]}
                     for c in CW} for p in PW} for t, y in ((2, 2028), (4, 2030))}
PATHS = {"power_total_on_p50": {p: [CELLS[p]["ours"][t]["total_on"][1] for t in range(5)] for p in PW},
         "chip_global_p50": {c: [CELLS["ours"][c][t]["chip_global"][1] for t in range(5)] for c in CW},
         "chip_us_p50": {c: [CELLS["ours"][c][t]["chip_us"][1] for t in range(5)] for c in CW}}
COUNT = {str(y): {"cells_with_chips_binding_in_most_runs": sum(1 for p in PW for c in CW if RAW[p][c][t]["p_chips_bind"] >= 0.5), "cells": len(PW) * len(CW)}
         for t, y in enumerate(YEARS)}

# ---------------------------------------------------------------- break-even on the power path
SW = GRID["power_sweep"]["rows"]


def cross(chip_key, t):
    """k where P(chips bind) = 0.5 in year t, by straight-line interpolation between sweep points; and the power at that k.
    WP111: from the sweep's six-decimal copies (raw6) where the gap results have them, so k and the GW round once."""
    def sv(row, key):
        return (row[chip_key].get("raw6") or row[chip_key])[key][t]
    for a, b in zip(SW, SW[1:]):
        pa, pb = sv(a, "p_chips_bind"), sv(b, "p_chips_bind")
        if (pa - 0.5) * (pb - 0.5) <= 0 and pa != pb:
            w = (0.5 - pa) / (pb - pa)
            k = a["k"] + w * (b["k"] - a["k"])
            gw = sv(a, "total_on_p50") + w * (sv(b, "total_on_p50") - sv(a, "total_on_p50"))
            return {"k": r3(k), "total_on_gw": r1(gw)}
    return None


BREAKEVEN = {"basis": "Our power path x k in 2027-2030 (2026 unchanged). k and the P50 power-on at which chips bind in half of the runs.",
             "our_chips": {str(y): cross("ours", t) for t, y in enumerate(YEARS) if t > 0},
             "chips_at_capacity": {str(y): cross("at_capacity", t) for t, y in enumerate(YEARS) if t > 0},
             "sweep": [{"k": r["k"], "p_chips_bind_our_chips": r["ours"]["p_chips_bind"], "p_chips_bind_chips_at_capacity": r["at_capacity"]["p_chips_bind"],
                        "total_on_p50": r["ours"]["total_on_p50"], "idle_power_end_p50": r["ours"]["idle_power_end_p50"],
                        "idle_chips_end_p50": r["ours"]["idle_chips_end_p50"]} for r in SW]}

# ---------------------------------------------------------------- the money ladder
S = GAP["scenarios"]
LADDER = []
for label, key, f in (("Our base (money caps chips)", None, 1.0), ("Money x 1.1", "recon_money_x1_1", 1.1), ("Money x 1.2 (Nvidia's guide funded)", "recon_money_x1_2", 1.2),
                      ("Money x 1.3 (capex beats consensus as in 2024-2026)", "recon_money_x1_3", 1.3), ("Chips at the physical ceilings", "chips_at_capacity_2028", None)):
    rows = GAP["base"] if key is None else S[key]
    LADDER.append({"case": label, "factor": f, "chip_global_p50": [r["chip_global"][1] for r in rows], "chip_us_p50": [r["chip_us"][1] for r in rows],
                   "p_chips_bind": [r["p_chips_bind"] for r in rows], "idle_power_end_2030": rows[4]["idle_power_end"],
                   "p_money_sets": None if key is None or not key.startswith("recon_money") else
                   {"2027": CI["recon_money"][key[-4:]]["p_money_sets_2027"], "2028": CI["recon_money"][key[-4:]]["p_money_sets_2028"]}})
LADDER[0]["p_money_sets"] = {"2027": MB["y2027"]["p_money_below_physical"], "2028": MB["y2028"]["p_money_below_capacity"]}

# ---------------------------------------------------------------- projects under construction against each power path
UC = {"jll_north_america_mid_2026_gw": 66.0, "wood_mackenzie_us_q3_2026_gw": 80.0,
      "basis": "GW that each power path switches on from mid-2026 to the end of 2028 (half of 2026, plus 2027 and 2028), as a share "
               "of what was under construction (JLL: North America, mid-2026; Wood Mackenzie: US, Q3 2026). Above 100% means that "
               "projects not yet under construction must also finish by the end of 2028.",
      "paths": {}}
for p in PW:
    tot = [CELLS[p]["ours"][t]["total_on"][1] for t in range(3)]
    need = 0.5 * tot[0] + tot[1] + tot[2]
    UC["paths"][p] = {"gw_mid_2026_to_end_2028": r1(need), "share_of_jll": r3(need / 66.0), "share_of_wood_mackenzie": r3(need / 80.0)}

# ---------------------------------------------------------------- chips: ceiling check
CEIL = {"physical_ceiling_2027_gw_p10_p50_p90": MB["y2027"]["lowest_physical_ceiling_p10_p50_p90"],
        "chips_2027_without_money_cap_p10_p50_p90": MB["y2027"]["chips_v41_p10_p50_p90"],
        "capacity_ceiling_2028_gw_p10_p50_p90": CI["capacity_2028"]["ceiling_gw_p10_p50_p90"],
        "money_ceiling_gw_p10_p50_p90": {"2027": MB["money_gw"]["2027"], "2028": MB["money_gw"]["2028"]},
        "nvidia_2027": {"buyers_fund_b": MB["y2027"]["nvidia_revenue_buyers_fund_b_p10_p50_p90"], "guide_b": MB["y2027"]["nvidia_fy28_guide_dc_b_p10_p50_p90"],
                        "p_guide_above_funded": MB["y2027"]["p_nvidia_guide_above_funded"],
                        "capex_scale_to_fund_guide": MB["capex_needed_to_fund_nvidia_fy28_guide"]["capex_scale_on_all_2027_buyers"]},
        "nvidia_2026_check": {"implied_b": MB["calibration_2026"]["implied_nvidia_revenue_2026_raw_b_p10_p50_p90"], "reported_about_b": 370.0}}
# vendor lens (WORKPLAN WP1, 2026-12-18): each chip maker's outlook against what buyers fund (supply/money, block vendor_lens)
if "vendor_lens" in MB:
    VL = MB["vendor_lens"]
    CEIL["vendor_lens"] = {"2026_check": VL["2026_check"],
                           "years": VL["years"],
                           "capex_scale_to_fund_nvidia_outlook": VL["capex_scale_to_fund_nvidia_outlook"]}
sell = [r for t in TESTS if t["id"] == "chips_2028" for r in t["rows"] if r["id"] in ("nom_2028", "bern_2028", "sa_chips_2028")]
CEIL["sell_side_supply_2028_on_our_basis_gw"] = {r["id"]: r["on_our_basis"][1] for r in sell}
c28 = CI["capacity_2028"]["ceiling_gw_p10_p50_p90"][1]
CEIL["sell_side_vs_our_2028_ceiling"] = {r["id"]: r3(r["on_our_basis"][1] / c28 - 1) for r in sell}

# ---------------------------------------------------------------- evidence tallies
EV = {}
for e in DB["evidence"]:
    EV.setdefault(e["test"], {"for": [], "against": []})[e["side"]].append(
        {"publisher": SRC[e["source"]]["publisher"], "date": SRC[e["source"]]["date"], "label": SRC[e["source"]]["label"], "text": e["text"]})

OUT = {
    "basis": {"as_of": DB["as_of"], "inputs": db_path, "gap_results": gap_path, "chip_inputs": ci_path, "money": mb_path,
              "our_basis": DB["our_basis"], "n_sources": len(DB["sources"]), "n_figures": len(DB["datapoints"]),
              "n_evidence_items": len(DB["evidence"]), "n_tests": len(TESTS),
              "sources_by_access": {k: sum(1 for s in DB["sources"] if s["label"].startswith(k)) for k in ("[F]", "[F, secondary]")}},
    "tests": TESTS,
    "evidence": EV,
    "worlds": {"power": DB["worlds"]["power"], "chips": DB["worlds"]["chips"], "paths": PATHS},
    "p_chips_bind_by_world": MATRIX,
    "p_chips_bind_by_world_6dp": MATRIX6,
    "idle_stocks_by_world": IDLE,
    "count_of_worlds": COUNT,
    "blends": BLENDS,
    "blends_with_linked_sides": LINKED,
    "four_worlds": FOUR,
    "check_inside_view_vs_doc_weighted": CHECK_INSIDE,
    "breakeven_power": BREAKEVEN,
    "money_ladder": LADDER,
    "under_construction": UC,
    "chip_ceilings": CEIL,
    "energy_2030": ENERGY,
    "backtest": DB["backtest"],
    "capex_base_rate": DB["capex_base_rate"],
    "revisions": [dict(r, change=r3(r["path"][-1][1] / r["path"][0][1] - 1)) for r in DB.get("revisions", [])],
    "revisions_note": DB.get("revisions_note", ""),
    "not_checked": DB["not_checked"],
}
json.dump(OUT, open(out_path, "w", encoding="utf-8"), indent=1, ensure_ascii=False)

# ---------------------------------------------------------------- scorecard in markdown
def _raw(x):
    """The raw value behind a store (WP108), as a Decimal."""
    return Decimal(repr(float(getattr(x, "raw", x))))


def _hu(d, places):
    q = hq(d, Decimal(1).scaleb(-places))
    return abs(q) if q == 0 else q


def fmt(v):
    """WP108: rounded half up once from the raw value, at the places the stored value calls for."""
    return "-" if v is None else str(_hu(_raw(v), 0 if abs(v) >= 100 else 1))


def dev(ratio):
    """Ours against the outside figure, a whole percent rounded half up once from the raw ratio (WP108)."""
    return "%+d%%" % int(_hu((_raw(ratio) - 1) * 100, 0))


def band(v):
    return "%s (%s-%s)" % (fmt(v[1]), fmt(v[0]), fmt(v[2]))


def pc(x):
    """Percent, rounded half up once from the raw value (WP108). A value near a rounding edge (its one-decimal
    rounding is x.5) shows that one decimal, as this file always has; the edge is now judged on the raw value."""
    d = _raw(x) * 100
    d1 = _hu(d, 1)
    if abs(d1) % 1 == Decimal("0.5"):
        return "%s%%" % d1
    return "%s%%" % _hu(d, 0)


M = ["# Reconciliation with outside reports: scorecard", "",
     "As of %s. %d sources, %d outside figures, %d tests. Written by recon/build_recon.py; do not edit by hand." % (
         DB["as_of"], len(DB["sources"]), len(DB["datapoints"]), len(TESTS)), "",
     "## 1. Each headline number against outside reports", "",
     "| Test | Ours, P50 (P10-P90) | Outside range, our basis | Outside median | Ours vs median | Sources | Verdict | Conviction |",
     "|---|---|---|---|---|---|---|---|"]
for t in TESTS:
    if t["ours_kind"].startswith("lbnl"):
        o = "%s / %s / %s (LBNL use / high inference / 70%% load factor)" % tuple(fmt(x) for x in t["ours"])
    else:
        o = band(t["ours"])
    M.append("| %s | %s | %s | %s | %s | %d | %s | %s -> %s |" % (
        t["name"], o, "-" if "outside_range" not in t else (fmt(t["outside_range"][0]) if t["outside_range"][0] == t["outside_range"][1] else "%s-%s" % tuple(fmt(x) for x in t["outside_range"])),
        fmt(t.get("outside_median")), "-" if "ours_vs_outside_median" not in t else "%+d%%" % t["ours_vs_outside_median_pct"],
        t["n_sources"], t["verdict"], t["conviction_before"], t["conviction_after"]))
M += ["", "## 2. The outside figures, one row each", ""]
for t in TESTS:
    M += ["### %s" % t["name"], "", "Ours: %s %s. %s" % (band(t["ours"]) if not t["ours_kind"].startswith("lbnl") else " / ".join(fmt(x) for x in t["ours"]), t["unit"], t["who_is_more_likely_right"]), "",
          "| Source | As published | On our basis | Against ours | Quality | Conversion |", "|---|---|---|---|---|---|"]
    for r in t["rows"]:
        M.append("| %s (%s) %s | %s | %s | %s | %s | %s |" % (r["publisher"], r["date"], r["label"], r["as_published"],
                 fmt(r["on_our_basis"][0]) if r["on_our_basis"][0] == r["on_our_basis"][1] else "%s-%s" % tuple(fmt(x) for x in r["on_our_basis"]),
                 "%s; %s" % (dev(r["ratio_to_ours"]), r["position"]),
                 r["quality"] + ("" if r["kind"] in ("forecast", "actual") else ", %s (not in the median)" % r["kind"]) + ("" if r["in_outside_range"] or r["kind"] not in ("forecast", "actual") else ", not used"),
                 r["factor_note"]))
    M.append("")
PN = {"sa_like": "SemiAnalysis-like (about 300 GW in five years)", "ours": "Ours (172 GW)", "gov_pace": "Government pace (159 GW)",
      "pace_25gw": "About 25 GW a year (120 GW)", "pace_17gw": "About 17 GW a year (82 GW)"}
CN = {"low": "Low (memory tax, substrates short)", "ours": "Ours (money caps)", "money_x1_3": "Money x 1.3", "at_capacity": "At the physical ceilings"}
M += ["## 3. P(chips are the limit) in each outside world", ""]
for y in ("2027", "2028", "2030"):
    M += ["**%s**" % y, "", "| Power path \\ Chip path | " + " | ".join(CN[c] for c in CW) + " |", "|---|" + "---|" * len(CW)]
    for p in PW:
        M.append("| %s | " % PN[p] + " | ".join(pc(MATRIX[y][p][c]) for c in CW) + " |")
    M.append("")
M += ["## 4. Three sets of weights", "",
      "| Weights | P(chips bind) 2027 | 2028 | 2029 | 2030 | P(idle power > 20 GW, end-2030) | P(idle chips > 20 GW, end-2030) | P(neither) | Energized 2026-2030, mean GW |",
      "|---|---|---|---|---|---|---|---|---|"]
for n, b in BLENDS.items():
    e = b["end_2030"]
    M.append("| %s | %s | %s | %s | %s | %s | %s | %s | %s |" % (
        n, *(pc(b["p_chips_bind"][y]) for y in ("2027", "2028", "2029", "2030")), pc(e["p_idle_power_gt_gw"]["20"]),
        pc(e["p_idle_chips_gt_gw"]["20"]), pc(e["p_neither_stock_above_20_gw"]), fmt(b["mean_energized_2026_2030_gw"])))
M += ["", "The same weights when the two sides move together (a world with more chips also has more power). Link = correlation "
      "between the power path and the chip path; 0 is the table above.", "",
      "| Weights | Link | P(chips bind) 2027 | 2028 | 2029 | 2030 | P(idle power > 20 GW, end-2030) | P(idle chips > 20 GW, end-2030) | P(neither) | Energized 2026-2030, mean GW |",
      "|---|---|---|---|---|---|---|---|---|---|"]
for r in LINKED["rows"]:
    e = r["end_2030"]
    M.append("| %s | %.1f | %s | %s | %s | %s | %s | %s | %s | %s |" % (
        r["weights"], r["link"], *(pc(r["p_chips_bind"][y]) for y in ("2027", "2028", "2029", "2030")), pc(e["p_idle_power_gt_20_gw"]),
        pc(e["p_idle_chips_gt_20_gw"]), pc(e["p_neither_stock_above_20_gw"]), fmt(r["mean_energized_2026_2030_gw"])))
M += ["", "The 20 worlds grouped into four (reconciled weights). Power arrives = our path, the government pace or the "
      "SemiAnalysis-like path; slow = about 25 GW or 17 GW a year. Money caps = our base or the low case; ample = money x 1.3 or chips at the physical ceilings.", "",
      "| World | Probability | P(chips bind) 2027 | 2028 | 2030 | Power-on 2028, GW | US chips 2028, GW | P(idle power > 20 GW, end-2030) | P(idle chips > 20 GW, end-2030) | Energized 2026-2030, GW |",
      "|---|---|---|---|---|---|---|---|---|---|"]
for r in FOUR["sets"]["reconciled"]:
    M.append("| %s | %s | %s | %s | %s | %s | %s | %s | %s | %s |" % (
        r["name"], pc(r["p_world"]), pc(r["p_chips_bind"]["2027"]), pc(r["p_chips_bind"]["2028"]), pc(r["p_chips_bind"]["2030"]),
        fmt(r["weighted_p50_total_on_gw"]["2028"]), fmt(r["weighted_p50_chip_us_gw"]["2028"]), pc(r["end_2030"]["p_idle_power_gt_20_gw"]),
        pc(r["end_2030"]["p_idle_chips_gt_20_gw"]), fmt(r["mean_energized_2026_2030_gw"])))
M += ["", "## 5. Break-even on the power path", "",
      "| Year | Our chips: k | power-on, GW | Chips at capacity: k | power-on, GW |", "|---|---|---|---|---|"]
for y in ("2027", "2028", "2029", "2030"):
    a, b = BREAKEVEN["our_chips"][y], BREAKEVEN["chips_at_capacity"][y]
    M.append("| %s | %s | %s | %s | %s |" % (y, "-" if not a else a["k"], "-" if not a else fmt(a["total_on_gw"]), "-" if not b else b["k"], "-" if not b else fmt(b["total_on_gw"])))
M += ["", "## 6. The money ladder", "", "| Case | Global chips 2027 | 2028 | P(chips bind) 2027 | 2028 | 2030 | Idle power, end-2030, P50 |", "|---|---|---|---|---|---|---|"]
for r in LADDER:
    M.append("| %s | %s | %s | %s | %s | %s | %s |" % (r["case"], fmt(r["chip_global_p50"][1]), fmt(r["chip_global_p50"][2]),
             pc(r["p_chips_bind"][1]), pc(r["p_chips_bind"][2]), pc(r["p_chips_bind"][4]), fmt(r["idle_power_end_2030"][1])))
M += ["", "## 7. Back-test of 2025-2026", "", "| Item | Ours | Outside | Result |", "|---|---|---|---|"]
for b in DB["backtest"]:
    M.append("| %s | %s | %s | %s |" % (b["item"], b["ours"], b["outside"], b["result"]))
M += ["", "## 8. Energy in 2030 on our path", "",
      "| Conversion | TWh, P50 (P10-P90) |", "|---|---|"]
for k, v in ENERGY["our_twh_2030"].items():
    M.append("| %s | %s |" % (k.replace("_", " "), band(v)))
M += ["", "LBNL: 649 TWh (521-843). LBNL's US AI capacity in 2030 on our basis: %s-%s GW; ours: %s GW." % (
    fmt(lbnl_stock_lo), fmt(lbnl_stock_hi), band(stock)), "", "## 9. How the outside forecasts moved", "", "| Who | What | Path | Change |", "|---|---|---|---|"]
for r in DB.get("revisions", []):
    M.append("| %s | %s | %s | %+d%% |" % (r["who"], r["what"], " -> ".join("%s (%s)" % (fmt(v), d) for d, v in r["path"]), hround((r["path"][-1][1] / r["path"][0][1] - 1) * 100)))
M += ["", DB.get("revisions_note", ""), "", "## 10. What we could not check", ""]
M += ["- " + x for x in DB["not_checked"]]
if "vendor_lens" in CEIL:
    V = CEIL["vendor_lens"]
    y7, y8 = V["years"]["2027"], V["years"]["2028"]
    s7, s8 = V["capex_scale_to_fund_nvidia_outlook"]["2027"], V["capex_scale_to_fund_nvidia_outlook"]["2028"]
    M += ["", "## 11. The vendor lens: chip makers' outlooks against what buyers fund", "",
          "Calendar years, $B, P50 (P10-P90). Written from supply/money/out/money_balance.json (block vendor_lens).", "",
          "| Item | 2027 | 2028 |", "|---|---|---|",
          "| Nvidia: outlook, calendar year | %s | %s |" % (band(y7["nvidia"]["outlook_cy_b_p10_p50_p90"]), band(y8["nvidia"]["outlook_cy_b_p10_p50_p90"])),
          "| Nvidia: revenue that our buyers fund | %s | %s |" % (band(y7["nvidia"]["funded_b_p10_p50_p90"]), band(y8["nvidia"]["funded_b_p10_p50_p90"])),
          "| Nvidia: outlook / funded | %s | %s |" % tuple("%.2f (%.2f-%.2f)" % (v[1], v[0], v[2]) for v in (y7["nvidia"]["outlook_over_funded_p10_p50_p90"], y8["nvidia"]["outlook_over_funded_p10_p50_p90"])),
          "| Nvidia: P(outlook above funded) | %s | %s |" % (pc(y7["nvidia"]["p_outlook_above_funded"]), pc(y8["nvidia"]["p_outlook_above_funded"])),
          "| Nvidia: share of cluster IT needed to close (ours 0.72-0.84) | %.2f | %.2f |" % (y7["nvidia"]["nvidia_share_of_cluster_needed_p10_p50_p90"][1], y8["nvidia"]["nvidia_share_of_cluster_needed_p10_p50_p90"][1]),
          "| Nvidia: GW at the outlook / GW funded | %s / %s | %s / %s |" % (fmt(y7["nvidia"]["gw_outlook_p10_p50_p90"][1]), fmt(y7["nvidia"]["gw_funded_p10_p50_p90"][1]), fmt(y8["nvidia"]["gw_outlook_p10_p50_p90"][1]), fmt(y8["nvidia"]["gw_funded_p10_p50_p90"][1])),
          "| Broadcom: AI revenue, calendar year (XPUs) | %s (%s) | %s (%s) |" % (fmt(y7["broadcom"]["ai_revenue_cy_b_p10_p50_p90"][1]), fmt(y7["broadcom"]["xpu_revenue_cy_b_p10_p50_p90"][1]), fmt(y8["broadcom"]["ai_revenue_cy_b_p10_p50_p90"][1]), fmt(y8["broadcom"]["xpu_revenue_cy_b_p10_p50_p90"][1])),
          "| Broadcom: XPU share of the custom spend its buyers fund (plausible 0.45-0.70) | %s | %s |" % tuple("%.2f (%.2f-%.2f)" % (v[1], v[0], v[2]) for v in (y7["broadcom"]["xpu_share_of_served_custom_spend_p10_p50_p90"], y8["broadcom"]["xpu_share_of_served_custom_spend_p10_p50_p90"])),
          "| AMD: AI GPU revenue / AMD-cluster spend funded (plausible 0.55-0.80; 2026: %.2f) | %.2f | - |" % (V["2026_check"]["amd_ai_gpu_share_of_funded_amd_cluster_p10_p50_p90"][1], y7["amd"]["ai_gpu_share_of_funded_amd_cluster_p10_p50_p90"][1]),
          "| Buyers' AI IT spend: funded / needed if Nvidia's outlook is met | %s / %s | %s / %s |" % (fmt(y7["total"]["funded_ai_it_spend_b_p10_p50_p90"][1]), fmt(y7["total"]["needed_if_nvidia_outlook_met_b_p10_p50_p90"][1]), fmt(y8["total"]["funded_ai_it_spend_b_p10_p50_p90"][1]), fmt(y8["total"]["needed_if_nvidia_outlook_met_b_p10_p50_p90"][1])),
          "| Global chips if Nvidia's outlook is met, GW (physical ceiling) | %s (%s) | %s (%s) |" % (band(y7["total"]["money_gw_if_nvidia_outlook_met_p10_p50_p90"]), fmt(y7["total"]["physical_ceiling_gw_p10_p50_p90"][1]), band(y8["total"]["money_gw_if_nvidia_outlook_met_p10_p50_p90"]), fmt(y8["total"]["physical_ceiling_gw_p10_p50_p90"][1])),
          "| P(those chips are above the physical ceiling) | %s | %s |" % (pc(y7["total"]["p_gw_if_met_above_physical"]), pc(y8["total"]["p_gw_if_met_above_physical"])),
          "| Capex scale on every buyer that funds Nvidia's outlook (that year only) | x%.3f | x%.3f |" % (s7["capex_scale_on_all_buyers"], s8["capex_scale_on_all_buyers"]),
          "", "2026 check: Nvidia booked %.2f of what our buyers fund; the three makers took %s of the AI IT spend that buyers fund in 2026 and %s in 2027 on their outlooks." % (
              V["2026_check"]["nvidia_booked_over_funded_p10_p50_p90"][1], pc(V["2026_check"]["vendor_take_of_funded_ai_it_spend_p10_p50_p90"][1]), pc(y7["total"]["vendor_take_of_funded_ai_it_spend_p10_p50_p90"][1]))]
open(md_path, "w", encoding="utf-8").write("\n".join(M) + "\n")

print("tests:", len(TESTS), "| sources:", len(DB["sources"]), "| figures:", len(DB["datapoints"]))
for t in TESTS:
    print("  %-18s ours %-22s outside %-14s median %-7s %s" % (t["id"], band(t["ours"]), "-" if "outside_range" not in t else "%s-%s" % tuple(fmt(x) for x in t["outside_range"]),
          fmt(t.get("outside_median")), t.get("rule_check", "no outside figure")))
for n, b in BLENDS.items():
    print(n, b["p_chips_bind"], "| end-2030:", b["end_2030"]["p_idle_power_gt_gw"]["20"], b["end_2030"]["p_idle_chips_gt_gw"]["20"], b["end_2030"]["p_neither_stock_above_20_gw"],
          "| energized", b["mean_energized_2026_2030_gw"])
print("break-even:", BREAKEVEN["our_chips"], BREAKEVEN["chips_at_capacity"])
print("energy:", ENERGY["our_twh_2030"], ENERGY["lbnl_us_ai_stock_2030_on_our_basis_gw"], ENERGY["implied_use_of_design_peak"])
print("under construction:", UC["paths"])
print("worlds with chips binding in most runs:", COUNT)
