#!/usr/bin/env python3
"""On-time base rates for the 2027 and 2028 power numbers (WORKPLAN row 36).

The question: if each evidence grade of the model's power arrives at the rates that 2025-2026 projects kept, is power or chips the limit?

Reads the evidence grades of the model's power for 2027 and 2028 (sites/out/site_ledger.json: evidence_2027.grades, evidence_2028.grades),
the rates by grade and their sources (sites/inputs/arrival_base_rates.json) and the gap model (model/gap_model_v4.py, through
sites/gap_head.py). For each case it:
  1. keeps the share of each grade's GW that the rates say is switched on in its year (grid grade 2 is cut only in the low case: the
     model already takes 26-70% of the dated utility filings);
  2. moves a share of the 2027 slip into 2028 (carry-in); the rest goes past 2028 or is cancelled;
  3. runs the gap model's draws with power_mult x [1, k27, k28, k29, 1] in our power path and each of the four chip paths of the
     reconciliation, and reports the chance that chips are the limit in 2027 and 2028 (in the year, and counting the chips and power that
     wait from earlier years), and the stocks that wait at the end of each year.
The chip blend weights the four chip paths as the reconciled view does. The power paths of the reconciliation are not used here: the
slow paths already hold late power, thus the base rates replace them, they do not stack on them.

The case "backtest" takes its rates from sites/out/ontime_backtest.json (case_rates: the rates of named 2025-2026 projects; WORKPLAN
row 39), with a grade-1 rate of its own for 2028.

Order: sites/site_ledger.py, sites/ontime_backtest.py, then this script (about half a minute), then sites/site_ledger.py again (section 7e
shows the results when the grades here match its own).

Usage: python3 sites/arrival_rates.py
"""
import json, os, sys, time
import os as _os, sys as _sys  # noqa: E401  WP109: one rounding rule for every script
_sys.path.insert(0, _os.path.join(_os.path.dirname(_os.path.abspath(__file__)), "..", "lib"))
from hround import hround, hset  # noqa: E402  (lib/hround.py: round half-up on a tie, as the doc does)


class KeepRaw(float):
    """WP109: a stored number that keeps its unrounded value: json writes the stored value, and a later step of
    this script reads the unrounded one with unr(), so each number is rounded once, from raw parts."""
    __slots__ = ("unr",)


def kr(x, nd):
    k = KeepRaw(hround(x, nd)); k.unr = float(x); return k


def unr(x):
    return getattr(x, "unr", x)

HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import gap_head  # noqa: E402

LEDGER = os.path.join(HERE, "out", "site_ledger.json"); INP = os.path.join(HERE, "inputs", "arrival_base_rates.json")
OUT = os.path.join(HERE, "out", "arrival_base_rates.json"); BT = os.path.join(HERE, "out", "ontime_backtest.json")
G_RES = os.path.join(ROOT, "model", "results", "gap_results_v4.json"); RECON = os.path.join(ROOT, "recon", "out", "recon.json")

t0 = time.time()
L = json.load(open(LEDGER, encoding="utf-8")); R = json.load(open(INP, encoding="utf-8"))
G = json.load(open(G_RES, encoding="utf-8")); RC = json.load(open(RECON, encoding="utf-8"))
GR = {2027: L["evidence_2027"]["grades"], 2028: L["evidence_2028"]["grades"]}
T = {y: hround(sum(GR[y][g]["total_gw"] for g in "1234"), 3) for y in GR}
base_rows = {r["year"]: r for r in G["base"]}
assert abs(T[2027] - base_rows[2027]["total_on"][1]) < 0.06 and abs(T[2028] - base_rows[2028]["total_on"][1]) < 0.06, (T, "the grades do not add to the model's power")
T29 = base_rows[2029]["total_on"][1]
RT = R["rates"]


def rates(level):
    if level == "backtest":            # the back-test of WORKPLAN row 39 (sites/ontime_backtest.py)
        assert os.path.exists(BT), "sites/out/ontime_backtest.json is missing: run sites/ontime_backtest.py first"
        r = dict(json.load(open(BT, encoding="utf-8"))["case_rates"])
        assert set(r) == {"g1", "g1_2028", "g2_grid", "g2_onsite", "g3", "g4", "carry_in", "lead_2028_g3_g4"}, sorted(r)
        return r
    return {k: RT[k][level] for k in ("g1", "g2_grid", "g2_onsite", "g3", "g4", "carry_in", "lead_2028_g3_g4")}


def delivered(y, r, keep_grid_g3=False):
    """GW of year y's grades that is switched on in year y, by grade."""
    g = GR[y]; lead = r["lead_2028_g3_g4"] if y == 2028 else 1.0
    g3_grid = g["3"]["grid_gw"] if keep_grid_g3 else g["3"]["grid_gw"] * r["g3"] * lead
    d = {"1": g["1"]["total_gw"] * (r.get("g1_2028", r["g1"]) if y == 2028 else r["g1"]),
         "2": g["2"]["grid_gw"] * r["g2_grid"] + g["2"]["onsite_gw"] * r["g2_onsite"],
         "3": g3_grid + g["3"]["onsite_gw"] * r["g3"] * lead,
         "4": g["4"]["total_gw"] * r["g4"] * lead}
    return {k: kr(v, 3) for k, v in d.items()}


H = gap_head.load()
GAP_ROW_KEYS = ("year", "chip_global", "chip_us", "power_ai", "total_on", "gap", "cum_gap", "energized", "cum_energized",
                "p_chips_bind", "p_idle_power_end", "idle_chips_end", "idle_power_end")
simulate, summarize, variant, BASE, CW = H["simulate"], H["summarize"], H["variant"], H["BASE"], H["CW"]
WCH = H["WEIGHTS"]["reconciled"]["chips"]
print(f"model head loaded {time.time() - t0:.0f}s"); sys.stdout.flush()

def six(x):
    return hset(float(getattr(x, "raw", x)), 6)


cases = []
for c in R["cases"]:
    if c["rates"] == "none":
        r = None; k27 = k28 = k29 = 1.0; d27 = d28 = None; carry = 0.0; own28 = T[2028]; slip27 = slip28 = 0.0
    else:
        r = rates(c["rates"])
        if "carry_in" in c:
            r["carry_in"] = c["carry_in"]
        d27 = delivered(2027, r, c.get("keep_grid_g3", False)); d28 = delivered(2028, r, c.get("keep_grid_g3", False))
        own27 = sum(unr(v) for v in d27.values()); own28 = sum(unr(v) for v in d28.values())
        slip27 = T[2027] - own27; slip28 = T[2028] - own28
        carry = r["carry_in"] * slip27
        k27 = own27 / T[2027]; k28 = (own28 + carry) / T[2028]
        k29 = 1.0 + (r["carry_in"] * slip28 / T29 if c.get("k29_from_2028_slip") else 0.0)
    pm = list(BASE["power_mult"]); pm[1] *= k27; pm[2] *= k28; pm[3] *= k29
    cell = {}
    for ch, ck in CW.items():
        cell[ch] = summarize(simulate(variant(power_mult=pm, **ck)))
    o = cell["ours"]
    row = dict(id=c["id"], text=c["text"], rates=r, k=[1.0, hround(k27, 4), hround(k28, 4), hround(k29, 4), 1.0],
               delivered_by_grade={"2027": d27, "2028": d28},
               slip_2027_gw=hround(slip27, 2), carry_in_gw=hround(carry, 2), slip_2028_gw=hround(slip28, 2),
               power_gw={"2027": hround(k27 * T[2027], 2), "2028": hround(k28 * T[2028], 2)})
    for t, y in ((1, "2027"), (2, "2028")):
        row[y] = dict(total_on=o[t]["total_on"], power_ai=o[t]["power_ai"], chip_us=o[t]["chip_us"],
                      p_year={ch: cell[ch][t]["p_chips_bind"] for ch in CW},
                      p_counting_stocks={ch: cell[ch][t]["p_idle_power_end"] for ch in CW},
                      idle_chips_end=o[t]["idle_chips_end"], idle_power_end=o[t]["idle_power_end"])
        # WP111: weight the six-decimal run shares (as the gap model's raw6 copies), then round once
        row[y]["p_year"]["blend"] = hround(sum(WCH[ch] * six(cell[ch][t]["p_chips_bind"]) for ch in CW), 3)
        row[y]["p_counting_stocks"]["blend"] = hround(sum(WCH[ch] * six(cell[ch][t]["p_idle_power_end"]) for ch in CW), 3)
    # the gap model's rows for 2026-2030 in each chip path (WORKPLAN row 37): the credit model runs its steps on them
    row["gap_rows"] = {ch: [{k: rr[k] for k in GAP_ROW_KEYS} for rr in cell[ch]] for ch in CW}
    cases.append(row)
    print(c["id"], row["k"][1:4], row["power_gw"], "p 2027", row["2027"]["p_year"]["ours"], row["2027"]["p_year"]["blend"],
          "p 2028", row["2028"]["p_year"]["ours"], row["2028"]["p_year"]["blend"], "stocks 2028", row["2028"]["p_counting_stocks"]["ours"],
          f"{time.time() - t0:.0f}s"); sys.stdout.flush()

BTJ = json.load(open(BT, encoding="utf-8"))
R36 = {c["id"] for c in R["cases"] if c["id"] == c["rates"] != "backtest" and set(c) <= {"id", "rates", "text"}}   # at the row-36 rates alone
assert R36 == set(BTJ["row36_power"]), (sorted(R36), sorted(BTJ["row36_power"]))
for x in cases:                        # the back-test case gives the power of sites/ontime_backtest.py (same formula, same grades)
    if x["id"] == "backtest":
        bp = BTJ["variants"]["central"]["power_gw"]
        assert all(abs(x["power_gw"][y] - bp[y]) < 0.011 for y in ("2027", "2028")), (x["power_gw"], bp)
    if x["id"] in R36:                 # WP117: and so do the cases at the row-36 rates (low, mid, high; row36_power of the back-test)
        rp = BTJ["row36_power"][x["id"]]["power_gw"]
        assert all(abs(x["power_gw"][y] - rp[y]) < 0.011 for y in ("2027", "2028")), (x["id"], x["power_gw"], rp)
b = [x for x in cases if x["id"] == "base"][0]
for y in (2027, 2028):
    assert abs(b[str(y)]["p_year"]["ours"] - base_rows[y]["p_chips_bind"]) < 0.0015, (y, b[str(y)]["p_year"]["ours"], base_rows[y]["p_chips_bind"])
    assert abs(b[str(y)]["p_counting_stocks"]["ours"] - base_rows[y]["p_idle_power_end"]) < 0.0015
# the base case's rows in our chip path are the model's base rows (same draws): the credit model's base-rate views rest on this
for rr in b["gap_rows"]["ours"]:
    for k in ("cum_gap", "gap", "energized"):
        assert max(abs(u - v) for u, v in zip(rr[k], base_rows[rr["year"]][k])) < 0.05, (rr["year"], k, rr[k], base_rows[rr["year"]][k])

# the centre of the reconciled power paths, for comparison (weights of the reconciled view; P50 path of each world)
paths = RC["worlds"]["paths"]["power_total_on_p50"]; wp = H["WEIGHTS"]["reconciled"]["power"]
mix = {}
for t, y in ((1, "2027"), (2, "2028")):
    vals = sorted((paths[k][t], wp[k]) for k in wp)
    acc = 0.0; med = None
    for v, w in vals:
        acc += w
        if med is None and acc >= 0.5:
            med = v
    mix[y] = dict(weighted_mean_gw=hround(sum(paths[k][t] * wp[k] for k in wp), 2), weighted_median_gw=med)

res = dict(
    about=("On-time base rates for the model's 2027 and 2028 power, by evidence grade (WORKPLAN row 36). Rates and sources: "
           "sites/inputs/arrival_base_rates.json. Grades: sites/out/site_ledger.json. power_gw: the power switched on in the year after the rates "
           "and the carry-in. k: power_mult factors on the model for 2026-2030. p_year: chance that the year's chips are less than the year's usable "
           "power (the model's yearly measure), by chip path; blend: the reconciled chip weights. p_counting_stocks: chance that power waits at the "
           "end of the year, counting chips and power that wait from earlier years. total_on, power_ai, chip_us and the stocks: our chips (p10, p50, p90). "
           "gap_rows: the gap model's rows for 2026-2030 (p10, p50, p90) in each chip path, for the credit model's base-rate views."),
    grades_gw={str(y): {g: GR[y][g] for g in "1234"} for y in GR}, totals_gw={str(y): T[y] for y in T}, total_2029_gw=T29,
    break_even={"2027": L["breakeven_2027"], "2028": L["breakeven_2028"]},
    reconciled_power_mix=mix, chip_weights=WCH, cases=cases)
with open(OUT, "w", encoding="utf-8") as f:
    json.dump(res, f, indent=1)
print("wrote", os.path.relpath(OUT, ROOT), f"{time.time() - t0:.0f}s")
