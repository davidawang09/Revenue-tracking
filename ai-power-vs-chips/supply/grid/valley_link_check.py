#!/usr/bin/env python3
"""WP45 (2026-12-18): PJM's Valley Link 765 kV backbone into the Dominion zone moved from 1 June 2029 to January 2030 -
May 2031. What a Dominion-zone hookup hold until it arrives does to the 2029-2030 call.

1. Checks the facility table against PJM's totals ($2,944.03M in 2024 dollars to $5,115.00M in 2026 dollars) and
   reports the cost rise and the date slip by line.
2. The Dominion zone's share of PJM's data-center growth: the three Dominion-zone filings for PJM's 2027 forecast
   (Dominion LSE, NOVEC, Rappahannock; July coincident peak) over PJM's 2026 forecast increment for the same year
   (the WP42 method; ODEC is left out, so the share is on the low side).
3. Held July peak = share x our P50 increment (supply/grid/inputs/grid_inputs.json) x the case's held share; the case
   'filings' holds the filings' own growth. The WS19 rule of supply/grid/build_grid.py turns July increments into
   energized facility GW by calendar year: 2029 = (inc_2029 + inc_2030) / 2 / u_peak and 2030 = (inc_2030 + inc_2031)
   / 2 / u_peak, with u_peak at its P50. The hold starts on 1 June 2029, so the July-2030 and July-2031 increments
   wait (both 765 kV lines arrive in 2031) and the July-2029 increment does not.
4. Each cut is a grid multiplier on the gap model's own draws for 2029 and 2030 (the method of
   supply/screen/build_screen.py), in the 20 worlds of the reconciliation. The base run must give the stored chances.

Writes supply/grid/out/valley_link_check.json and .md. It changes no model output.
Usage: python3 -I supply/grid/valley_link_check.py supply/grid/inputs/valley_link_inputs.json supply/grid/out
"""
import json, os, sys, time
from datetime import date
from decimal import Decimal, ROUND_HALF_UP
import os as _os, sys as _sys  # noqa: E401  WP109: one rounding rule for every script
_sys.path.insert(0, _os.path.join(_os.path.dirname(_os.path.abspath(__file__)), "..", "..", "lib"))
from hround import hround  # noqa: E402  (lib/hround.py: round half-up on a tie, as the doc does)

HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(os.path.dirname(HERE))
def J(p): return json.load(open(os.path.join(ROOT, p), encoding="utf-8"))
def r(x, n=1): return hround(float(x), n)  # WP109: half-up with the tie rule (lib/hround.py)
def pc(x, nd=0):
    """Percent, half-up once from the stored share; a share exactly on a rounding edge (0.645) shows one more decimal (64.5%) (WP113)."""
    v = Decimal(repr(float(x))) * 100
    if abs(v).scaleb(nd) % 1 == Decimal("0.5"):
        nd += 1
    return f"{r(float(v), nd):.{nd}f}%"

V = json.load(open(sys.argv[1], encoding="utf-8")); OUTD = sys.argv[2]
GI = J("supply/grid/inputs/grid_inputs.json")
G = J("model/results/gap_results_v4.json"); RC = J("recon/out/recon.json"); DB = J("recon/inputs/outside_reports.json")
YEARS = (2029, 2030)

# ---------- 1. Facility table ----------
VL = V["valley_link"]; F = VL["facilities"]
orig = sum(f["orig_musd"] for f in F); new = sum(f["new_musd"] for f in F)
assert abs(orig - VL["cost_total_musd"]["original_2024usd"]) < 0.01 and abs(new - VL["cost_total_musd"]["updated_2026usd"]) < 0.01, (orig, new)
d0 = date.fromisoformat(VL["original_isd"])
by_isd = {}
for f in F:
    k = f["isd"]; b = by_isd.setdefault(k, dict(orig_musd=0.0, new_musd=0.0, ids=[]))
    b["orig_musd"] += f["orig_musd"]; b["new_musd"] += f["new_musd"]; b["ids"].append(f["id"])
for k, b in by_isd.items():
    b["slip_years"] = r((date.fromisoformat(k) - d0).days / 365.25, 2)
    b["orig_musd"] = r(b["orig_musd"], 2); b["new_musd"] = r(b["new_musd"], 2)
facility = dict(n=len(F), orig_musd=r(orig, 2), new_musd=r(new, 2), cost_rise_pct=r(100 * (new / orig - 1), 1),
                cost_rise_vs_proposal_pct=r(100 * (new / VL["cost_total_musd"]["proposal_2024usd_with_two_moved_items"] - 1), 1),
                by_isd=dict(sorted(by_isd.items())), last_isd=max(by_isd), first_isd=min(by_isd))

# ---------- 2. Dominion-zone share of PJM growth ----------
U = V["dom_zone_filings"]["utilities"]; PF = V["pjm_2026_forecast_dc_increment_mw"]
dom_inc = {y: sum(U[u][str(y)] - U[u][str(y - 1)] for u in U) for y in (2029, 2030, 2031)}
share = {y: dom_inc[y] / PF[str(y)] for y in (2029, 2030, 2031)}
pj = GI["pjm"]; w19 = GI["ws19_2029_2030"]["pjm"]
p50_inc = {2029: pj["inc_2029_mw"][1], 2030: w19["inc_2030_mw"][1], 2031: w19["inc_2031_mw"][1]}
u50 = pj["u_peak"][1]

# ---------- 3. Held July peak and energized cuts ----------
cases = []
for cid, c in V["hold"]["cases"].items():
    held = {}
    for y in (2029, 2030, 2031):
        if y == 2029:
            held[y] = 0.0
        elif c["basis"] == "filings":
            held[y] = c["held_share"] * dom_inc[y]
        else:
            held[y] = c["held_share"] * share[y] * p50_inc[y]
    cut = {2029: (held[2029] + held[2030]) / 2.0 / u50 / 1000.0, 2030: (held[2030] + held[2031]) / 2.0 / u50 / 1000.0}
    cases.append(dict(id=cid, name=c["name"], label=V["hold"]["label"], held_share=c["held_share"], basis=c["basis"],
                      held_july_peak_mw={str(y): r(held[y], 0) for y in (2030, 2031)}, cut_gw=cut))
grid_p50 = {y: G["base"][y - 2026]["grid"][1] for y in YEARS}
for c in cases:
    c["mult"] = {y: 1.0 - c["cut_gw"][y] / grid_p50[y] for y in YEARS}

# ---------- 4. The gap model's own draws (code of supply/screen/build_screen.py) ----------
MODEL = os.path.join(ROOT, "model", "gap_model_v4.py")
src = open(MODEL, encoding="utf-8").read().split("\n")
cutl = [i for i, l in enumerate(src) if l.startswith("for name, p in scen.items():")]
assert len(cutl) == 1, "gap_model_v4.py changed: find the scenario loop"
ns = {"__file__": MODEL, "__name__": "gap_model_head"}
t0 = time.time()
exec(compile("\n".join(src[:cutl[0]]), MODEL, "exec"), ns)
simulate, summarize, variant, BASE = ns["simulate"], ns["summarize"], ns["variant"], ns["BASE"]
_rawv = lambda x, _r=ns["raw"], _s=ns["hset"]: _s(float(_r(x)), 6)   # WP111: a run share at six decimals, as the gap
#   model stores it for the reconciliation (raw6); weight these, then round once
assert ns["YEARS"][3] == 2029 and ns["YEARS"][4] == 2030
CI = ns["CI"]; RPM = ns["RECON_PM"]; scen = ns["scen"]
_rm = {k: v for k, v in CI["recon_money"].items() if k != "basis"}
PW = {"sa_like": dict(grid=scen["sa_like_power"]["grid"], btm_np=scen["sa_like_power"]["btm_np"]), "ours": {}, "gov_pace": dict(grid=ns["GOV_GRID"]),
      "pace_25gw": dict(power_mult=RPM["recon_power_25gw_pace"]), "pace_17gw": dict(power_mult=RPM["recon_power_17gw_pace"])}
CW = {"low": dict(chip27=tuple(CI["low_2027"]["chip27"]), chip28=tuple(CI["low_2027"]["chip28"])), "ours": {},
      "money_x1_3": dict(chip27=tuple(_rm["x1_3"]["chip27"]), chip28=tuple(_rm["x1_3"]["chip28"])),
      "at_capacity": dict(chip27=ns["cap27"], growth=ns["g_cap"], chip28=None)}
assert list(PW) == ns["RECON_GRID"]["power_worlds"] and list(CW) == ns["RECON_GRID"]["chip_worlds"], "the worlds changed in the model"
W = {k: DB["weights"][k] for k in ("inside_view", "reconciled")}
# WP111: the reconciled baseline is the stored blend (rounded once from raw), not a sum of the four worlds' 3-decimal stores
stored = {str(y): dict(base_p=G["base"][y - 2026]["p_chips_bind"], inside_view=G["weighted"][str(y)],
                       reconciled=RC["blends"]["reconciled"]["p_chips_bind"][str(y)]) for y in YEARS}

def kw_for(pk, mm):
    kw = dict(pk); v = list(kw.get("grid_mult", BASE["grid_mult"]))
    for t, k in mm.items(): v[t] *= k
    kw["grid_mult"] = v
    return kw

runs = []
for c in [dict(id="base", name="Base (no hold)", label="E", cut_gw={y: 0.0 for y in YEARS}, mult={y: 1.0 for y in YEARS})] + cases:
    mm = {y - 2026: c["mult"][y] for y in YEARS if c["cut_gw"][y] > 0}
    cells = {}
    for p, pk in PW.items():
        for ch, ck in CW.items():
            cells[(p, ch)] = summarize(simulate(variant(**kw_for(pk, mm), **ck)))
    b = cells[("ours", "ours")]
    row = dict(id=c["id"], name=c["name"], label=c["label"])
    for y in YEARS:
        t = y - 2026
        row[str(y)] = dict(cut_gw=r(c["cut_gw"][y], 2), grid_mult=r(c["mult"][y], 4), grid=b[t]["grid"], total_on=b[t]["total_on"],
                           chip_us=b[t]["chip_us"], idle_power_end=b[t]["idle_power_end"], idle_chips_end=b[t]["idle_chips_end"],
                           base_p=b[t]["p_chips_bind"],
                           **{wn: r(sum(wt["power"][p] * wt["chips"][ch] * _rawv(cells[(p, ch)][t]["p_chips_bind"]) for p in wt["power"] for ch in wt["chips"]), 4)
                              for wn, wt in W.items()})
    for k in ("held_share", "basis", "held_july_peak_mw"):
        if k in c: row[k] = c[k]
    runs.append(row)
    print(c["id"], {y: (row[y]["cut_gw"], row[y]["total_on"][1], row[y]["base_p"], row[y]["inside_view"], row[y]["reconciled"]) for y in ("2029", "2030")},
          f"{time.time() - t0:.0f}s")
    sys.stdout.flush()
rb = runs[0]
for y in ("2029", "2030"):
    assert abs(rb[y]["base_p"] - stored[y]["base_p"]) < 0.0015 and abs(rb[y]["inside_view"] - stored[y]["inside_view"]) < 0.0015 \
        and abs(rb[y]["reconciled"] - stored[y]["reconciled"]) < 0.0015, ("the base run does not give the stored chances", y, rb[y], stored[y])

out = dict(
    about="WP45 (2026-12-18): Valley Link's new dates and a Dominion-zone hookup hold until the backbone arrives, cut from the grid "
          "line of the gap model's own draws for 2029 and 2030 (20 worlds; seed and draws of model/gap_model_v4.py). "
          "Labels: PJM's table and the filings [F]; the share and the cuts [E on F]; the held share of each case [S].",
    as_of=V["as_of"],
    facility=facility,
    dom_zone=dict(filings_increment_mw={str(y): dom_inc[y] for y in dom_inc}, pjm_2026_forecast_increment_mw={str(y): PF[str(y)] for y in (2029, 2030, 2031)},
                  share={str(y): r(share[y], 3) for y in share}, our_p50_increment_mw={str(y): p50_inc[y] for y in p50_inc}, u_peak_p50=u50,
                  note=V["dom_zone_filings"]["left_out"]),
    grid_p50_gw={str(y): grid_p50[y] for y in YEARS},
    runs=runs,
    stored=stored,
    other_pjm_facts=V["other_pjm_facts"],
    supplier_signals=V["supplier_signals"],
    sources=V["_sources"],
)
os.makedirs(OUTD, exist_ok=True)
with open(os.path.join(OUTD, "valley_link_check.json"), "w", encoding="utf-8") as fh:
    json.dump(out, fh, indent=1, ensure_ascii=False); fh.write("\n")

L = ["# Valley Link's new dates and a Dominion-zone hold, 2029-2030 (WP45, 2026-12-18)", "",
     f"PJM's table [F]: {facility['n']} items, ${facility['orig_musd']:,.2f}M (2024 dollars) to ${facility['new_musd']:,.2f}M (2026 dollars), "
     f"+{facility['cost_rise_pct']:.1f}%. Every item was due on {VL['original_isd']}.", "",
     "| New in-service date | Items | Cost before, $M | Cost now, $M | Slip, years |", "|---|---|---|---|---|"]
for k, b in facility["by_isd"].items():
    L.append(f"| {k} | {len(b['ids'])} | {b['orig_musd']:,.2f} | {b['new_musd']:,.2f} | {b['slip_years']:.2f} |")
L += ["", "Dominion-zone data-center growth in the filings (Dominion LSE + NOVEC + Rappahannock, July peak) against PJM's 2026 forecast [F]; share [E]:", "",
      "| July of | Filings, MW | PJM 2026 forecast, MW | Share | Our P50, MW |", "|---|---|---|---|---|"]
for y in (2029, 2030, 2031):
    L.append(f"| {y} | +{dom_inc[y]:,} | +{PF[str(y)]:,} | {pc(share[y])} | +{p50_inc[y]:,} |")
L += ["", f"Energized cut = held July peak / 2 per calendar year / peak use {u50} (the WS19 rule). P(chips bind) on the gap model's draws:", "",
      "| Case | Cut 2029, GW | Cut 2030, GW | Power on 2029 / 2030, GW (P50) | Base draws 2029 / 2030 | Inside view 2029 / 2030 | Reconciled 2029 / 2030 | Idle power end-2030, GW (P50) |",
      "|---|---|---|---|---|---|---|---|"]
for row in runs:
    a, b = row["2029"], row["2030"]
    L.append(f"| {row['name']} [{row['label']}] | {a['cut_gw']:.2f} | {b['cut_gw']:.2f} | {a['total_on'][1]:.1f} / {b['total_on'][1]:.1f} | "
             f"{pc(a['base_p'])} / {pc(b['base_p'])} | {pc(a['inside_view'])} / {pc(b['inside_view'])} | {pc(a['reconciled'])} / {pc(b['reconciled'])} | "
             f"{b['idle_power_end'][1]:.1f} |")
L += ["", "Sources: " + "; ".join(f"{k} {s['url']}" for k, s in V["_sources"].items()), ""]
with open(os.path.join(OUTD, "valley_link_check.md"), "w", encoding="utf-8") as fh:
    fh.write("\n".join(L))
print("wrote", os.path.join(OUTD, "valley_link_check.json"), f"{time.time() - t0:.0f}s")
