#!/usr/bin/env python3
"""WP46 (2026-12-18): the room in 2029 and 2030, and a reading rule for PJM's 2029/30 capacity auction.

1. Cut ladders. A cut is GW of facility power that does not switch on in a year, taken from the grid line of the gap
   model's own draws as a multiplier (the method of supply/screen/build_screen.py), in the 20 worlds of the
   reconciliation. Three ladders: the cut in 2029 only, in 2030 only, and the same cut in both years. For each year and
   view (base draws, inside view, reconciled), the room is the cut at which chips stop binding in half of the runs
   (linear between ladder points). It is the 2029-2030 twin of the 2027-2028 room of WP33-WP34.
2. PJM's 2029/30 auction. A shortfall S (GW of UCAP below the reliability requirement) is S / FPR of forecast peak,
   FPR = requirement / forecast peak (planning parameters); it is compared with PJM's July-2029 data-center increment
   (our P50). The auction number alone does not cut the base; a state hold does. Hold cases take a share of PJM's
   July increments; by the WS19 rule a July-2029 hold cuts half from calendar 2028 and half from 2029. The cases run
   on the same draws, with 2028 included.
3. Rent: capacity payments at the 2029/30 cap on the cleared UCAP (requirement - S), against the rent model's
   measured 2026/27 auction.

Writes supply/grid/out/room_2029_2030.json and .md. It changes no model output.
Usage: python3 -I supply/grid/room_2029_2030.py supply/grid/inputs/room_2029_2030_inputs.json supply/grid/out
"""
import json, os, sys, time
from decimal import Decimal, ROUND_HALF_UP
import os as _os, sys as _sys  # noqa: E401  WP109: one rounding rule for every script
_sys.path.insert(0, _os.path.join(_os.path.dirname(_os.path.abspath(__file__)), "..", "..", "lib"))
from hround import hround  # noqa: E402  (lib/hround.py: round half-up on a tie, as the doc does)

HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(os.path.dirname(HERE))
def J(p): return json.load(open(os.path.join(ROOT, p), encoding="utf-8"))
def r(x, n=1): return hround(float(x), n)  # WP109: half-up with the tie rule (lib/hround.py)


class KeepRaw(float):
    """WP109: a stored number that keeps its unrounded value: json writes the stored value, and a later step of
    this script reads the unrounded one with unr(), so each number is rounded once, from raw parts."""
    __slots__ = ("unr",)


def kr(x, nd):
    k = KeepRaw(hround(x, nd)); k.unr = float(x); return k


def unr(x):
    return getattr(x, "unr", x)
def pc(x, nd=0):
    """Percent, half-up once from the stored share; a share exactly on a rounding edge (0.645) shows one more decimal (64.5%) (WP113)."""
    v = Decimal(repr(float(x))) * 100
    if abs(v).scaleb(nd) % 1 == Decimal("0.5"):
        nd += 1
    return f"{r(float(v), nd):.{nd}f}%"

V = json.load(open(sys.argv[1], encoding="utf-8")); OUTD = sys.argv[2]
GI = J("supply/grid/inputs/grid_inputs.json"); RI = J("supply/rent/inputs/rent_inputs.json")
G = J("model/results/gap_results_v4.json"); RC = J("recon/out/recon.json"); DB = J("recon/inputs/outside_reports.json")
SK = J("supply/screen/out/shocks.json")
YEARS = (2028, 2029, 2030)
VIEWS = ("base_p", "inside_view", "reconciled")

# ---------- the gap model's own draws (code of supply/screen/build_screen.py) ----------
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
assert ns["YEARS"][2] == 2028 and ns["YEARS"][3] == 2029 and ns["YEARS"][4] == 2030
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
grid_p50 = {y: G["base"][y - 2026]["grid"][1] for y in YEARS}

def kw_for(pk, mm):
    kw = dict(pk); v = list(kw.get("grid_mult", BASE["grid_mult"]))
    for t, k in mm.items(): v[t] *= k
    kw["grid_mult"] = v
    return kw

def run(cut):
    """cut: {year: GW}. Returns {year: dict} for 2028-2030 on the 20 worlds."""
    mm = {y - 2026: 1.0 - g / grid_p50[y] for y, g in cut.items() if g > 0}
    cells = {}
    for p, pk in PW.items():
        for ch, ck in CW.items():
            cells[(p, ch)] = summarize(simulate(variant(**kw_for(pk, mm), **ck)))
    b = cells[("ours", "ours")]
    res = {}
    for y in YEARS:
        t = y - 2026
        res[str(y)] = dict(cut_gw=r(cut.get(y, 0.0), 2), total_on=b[t]["total_on"], grid=b[t]["grid"], chip_us=b[t]["chip_us"],
                           idle_power_end=b[t]["idle_power_end"], base_p=b[t]["p_chips_bind"],
                           **{wn: r(sum(wt["power"][p] * wt["chips"][ch] * _rawv(cells[(p, ch)][t]["p_chips_bind"]) for p in wt["power"] for ch in wt["chips"]), 4)
                              for wn, wt in W.items()})
    return res

base = run({})
for y in YEARS:
    s = str(y)
    assert all(abs(base[s][k] - stored[s][k]) < 0.0015 for k in VIEWS), ("the base run does not give the stored chances", y, base[s], stored[s])
print("base ok", f"{time.time() - t0:.0f}s"); sys.stdout.flush()

# ---------- 1. ladders ----------
CUTS = V["ladder_cuts_gw"]
assert CUTS[0] == 0 and CUTS == sorted(CUTS) and max(CUTS) < min(grid_p50[2029], grid_p50[2030])
ladders = {}
for lid, L in V["ladders"].items():
    pts = []
    for c in CUTS:
        res = base if c == 0 else run({y: float(c) for y in L["years"]})
        pts.append(dict(cut_gw=c, **{s: res[s] for s in ("2028", "2029", "2030")}))
        print(lid, c, {s: (res[s]["total_on"][1], res[s]["base_p"], res[s]["inside_view"], res[s]["reconciled"]) for s in ("2029", "2030")},
              f"{time.time() - t0:.0f}s")
        sys.stdout.flush()
    ladders[lid] = dict(name=L["name"], years=L["years"], points=pts)

def room(pts, year, view):
    s = str(year); p = [(q["cut_gw"], q[s][view]) for q in pts]
    if p[0][1] <= 0.5:
        return dict(gw=0.0, note="already at or below half with no cut")
    for (c0, p0), (c1, p1) in zip(p, p[1:]):
        if p1 <= 0.5:
            return dict(gw=r(c0 + (p0 - 0.5) / (p0 - p1) * (c1 - c0), 1), note="")
    return dict(gw=None, note=f"above half at the largest cut ({p[-1][0]} GW): room more than {p[-1][0]} GW")

rooms = {lid: {str(y): {v: room(L["points"], y, v) for v in VIEWS} for y in L["years"]} for lid, L in ladders.items()}

# ---------- 2. PJM's 2029/30 auction ----------
B = GI["ws19_2029_2030"]["cross_checks"]["pjm_bra"]
fpr = B["2029_30_reliability_requirement_mw"] / B["2029_30_forecast_peak_mw"]
pj = GI["pjm"]; w19 = GI["ws19_2029_2030"]["pjm"]; u50 = pj["u_peak"][1]
inc = {2029: pj["inc_2029_mw"][1], 2030: w19["inc_2030_mw"][1], 2031: w19["inc_2031_mw"][1]}
A = V["auction"]
s_star = inc[2029] * fpr / 1000.0      # a shortfall above this is more than a year of PJM data-center growth (July 2029)
shortfalls = []
for c in A["shortfalls_gw_ucap"]:
    s_gw = B["2028_29_short_mw_ucap"] / 1000.0 if c["s_gw_ucap"] == "prev" else float(c["s_gw_ucap"])
    peak = s_gw * 1000.0 / fpr
    shortfalls.append(dict(id=c["id"], name=c["name"], label=c["label"], shortfall_gw_ucap=kr(float(s_gw), 2), peak_to_wait_mw=r(peak, 0),
                           years_of_pjm_dc_growth=r(peak / inc[2029], 2)))
hold_cases = []
for c in A["hold_cases"]:
    held = {y: c["held_share"][str(y)] * inc[y] for y in (2029, 2030, 2031)}
    cut = {2028: held[2029] / 2.0 / u50 / 1000.0, 2029: (held[2029] + held[2030]) / 2.0 / u50 / 1000.0,
           2030: (held[2030] + held[2031]) / 2.0 / u50 / 1000.0}
    res = run({y: g for y, g in cut.items() if g > 0})
    hold_cases.append(dict(id=c["id"], name=c["name"], label=c["label"], held_share=c["held_share"],
                           held_july_peak_mw={str(y): r(held[y], 0) for y in held}, **res))
    print(c["id"], {s: (res[s]["cut_gw"], res[s]["base_p"], res[s]["inside_view"], res[s]["reconciled"]) for s in ("2028", "2029", "2030")},
          f"{time.time() - t0:.0f}s")
    sys.stdout.flush()
pjm_hold_2028 = {x["id"]: x for x in SK["cases"]}["pjm_hold"]["2028"]

# ---------- 3. rent at the cap ----------
go = {x["id"]: x for x in RI["links"]}["generation_owners"]
part = [p for p in go["parts"] if p["type"] == "price"][0]
measured_b = part["price_now"][1] * part["qty"] * 365 / 1e9
cap = B["2029_30_cap_usd_mw_day"]; req = B["2029_30_reliability_requirement_mw"]
rent = dict(cap_usd_mw_day=cap, reliability_requirement_mw=req, measured_2026_27_b=r(measured_b, 1), measured_price=part["price_now"][1], measured_qty_mw=part["qty"],
            ai_share_p50=go["ai_share"][1], price_floor_for_no_change=A["rent_rule"]["price_floor_for_no_change_usd_mw_day"],
            at_cap={c["id"]: dict(cleared_mw=r(req - unr(c["shortfall_gw_ucap"]) * 1000.0, 0), payments_b=r(cap * (req - unr(c["shortfall_gw_ucap"]) * 1000.0) * 365 / 1e9, 1),
                                  above_measured_b=r(cap * (req - unr(c["shortfall_gw_ucap"]) * 1000.0) * 365 / 1e9 - measured_b, 1),
                                  ai_part_above_measured_b=r(go["ai_share"][1] * (cap * (req - unr(c["shortfall_gw_ucap"]) * 1000.0) * 365 / 1e9 - measured_b), 1))
                    for c in shortfalls})

out = dict(
    about="WP46 (2026-12-18): cut ladders for 2029-2030 on the gap model's own draws (20 worlds; seed and draws of model/gap_model_v4.py), "
          "the room before chips stop binding in half of the runs, and a reading rule for PJM's 2029/30 capacity auction. "
          "Labels: PJM's parameters [F]; the ladders, rooms, conversion and rule [E]; shortfalls above the 2028/29 level [S].",
    as_of=V["as_of"],
    basis="GW of facility power switched on in the year (US), as the gap model v4.11; each cut is a grid multiplier on the year's draws. "
          "A cut in one year also moves the year before (the install-lag credit) and the year after (idle stocks), so each ladder reports 2028-2030.",
    grid_p50_gw={str(y): grid_p50[y] for y in YEARS},
    stored=stored,
    ladders=ladders,
    room=rooms,
    auction=dict(fpr=r(fpr, 4), forecast_peak_mw=B["2029_30_forecast_peak_mw"], reliability_requirement_mw=req, cap_usd_mw_day=cap,
                 short_2027_28_mw=B["2027_28_short_mw_ucap"], short_2028_29_mw=B["2028_29_short_mw_ucap"],
                 our_p50_july_increment_mw={str(y): inc[y] for y in inc}, u_peak_p50=u50,
                 shortfall_equal_to_one_year_of_growth_gw_ucap=r(s_star, 2), note=A["_note"], shortfalls=shortfalls, hold_cases=hold_cases,
                 wp35_pjm_hold_2028=pjm_hold_2028),
    rent=rent,
)
os.makedirs(OUTD, exist_ok=True)
with open(os.path.join(OUTD, "room_2029_2030.json"), "w", encoding="utf-8") as fh:
    json.dump(out, fh, indent=1, ensure_ascii=False); fh.write("\n")

def rm(x): return f"{x['gw']:.1f}" if x["gw"] is not None else "more than " + str(CUTS[-1])
Lm = ["# The room in 2029 and 2030, and a reading rule for PJM's 2029/30 auction (WP46, 2026-12-18)", "",
      "Room = GW of facility power that can fail to switch on before chips stop binding in half of the runs [E]:", "",
      "| Ladder | Year | Base draws | Inside view | Reconciled |", "|---|---|---|---|---|"]
for lid, L in ladders.items():
    for y in L["years"]:
        x = rooms[lid][str(y)]
        Lm.append(f"| {L['name']} | {y} | {rm(x['base_p'])} | {rm(x['inside_view'])} | {rm(x['reconciled'])} |")
for lid, L in ladders.items():
    Lm += ["", f"Ladder: {L['name']}. P(chips bind) base / inside view / reconciled; power on P50, GW:", "",
           "| Cut, GW | 2028 | 2029 | 2030 |", "|---|---|---|---|"]
    for q in L["points"]:
        Lm.append(f"| {q['cut_gw']} | " + " | ".join(f"{pc(q[s]['base_p'])} / {pc(q[s]['inside_view'])} / {pc(q[s]['reconciled'])} ({q[s]['total_on'][1]:.1f})"
                                                     for s in ("2028", "2029", "2030")) + " |")
Lm += ["", f"PJM 2029/30 auction [F]: forecast peak {B['2029_30_forecast_peak_mw']:,} MW, reliability requirement {req:,} MW (FPR {fpr:.4f}), cap ${cap}/MW-day; "
           f"short {B['2027_28_short_mw_ucap']:,} MW in 2027/28 and {B['2028_29_short_mw_ucap']:,} MW in 2028/29. Our P50 July data-center increments "
           f"{inc[2029]:,} / {inc[2030]:,} / {inc[2031]:,} MW (2029 / 2030 / 2031); u_peak {u50}. A shortfall above {s_star:.2f} GW UCAP is more than a year of PJM data-center growth [E].", "",
       "| Shortfall | GW UCAP | Peak to wait, MW | Years of PJM data-center growth | Payments at the cap, $B a year (above the 2026/27 measure) |", "|---|---|---|---|---|"]
for c in shortfalls:
    rr = rent["at_cap"][c["id"]]
    Lm.append(f"| {c['name']} [{c['label']}] | {c['shortfall_gw_ucap']:.2f} | {c['peak_to_wait_mw']:,.0f} | {c['years_of_pjm_dc_growth']:.2f} | {rr['payments_b']:.1f} (+{rr['above_measured_b']:.1f}) |")
Lm += ["", "| Hold case | Held July peak 2029 / 2030 / 2031, MW | Cut 2028 / 2029 / 2030, GW | 2028 | 2029 | 2030 |", "|---|---|---|---|---|---|"]
for c in hold_cases:
    h = c["held_july_peak_mw"]
    Lm.append(f"| {c['name']} [{c['label']}] | {h['2029']:,.0f} / {h['2030']:,.0f} / {h['2031']:,.0f} | {c['2028']['cut_gw']:.2f} / {c['2029']['cut_gw']:.2f} / {c['2030']['cut_gw']:.2f} | "
              + " | ".join(f"{pc(c[s]['base_p'])} / {pc(c[s]['inside_view'])} / {pc(c[s]['reconciled'])}" for s in ("2028", "2029", "2030")) + " |")
Lm += ["", f"Base: 2028 {pc(stored['2028']['base_p'])} / {pc(stored['2028']['inside_view'])} / {pc(stored['2028']['reconciled'])}; "
           f"2029 {pc(stored['2029']['base_p'])} / {pc(stored['2029']['inside_view'])} / {pc(stored['2029']['reconciled'])}; "
           f"2030 {pc(stored['2030']['base_p'])} / {pc(stored['2030']['inside_view'])} / {pc(stored['2030']['reconciled'])}. "
           f"WP35's 2028 PJM hold: cut {pjm_hold_2028['cut_gw']} GW, 2028 {pc(pjm_hold_2028['base_p'])} / {pc(pjm_hold_2028['inside_view'])} / {pc(pjm_hold_2028['reconciled'])}.",
       f"Rent model: the 2026/27 auction, ${part['price_now'][1]} on {part['qty']:,.0f} MW = ${measured_b:.1f}B a year; AI share P50 {go['ai_share'][1]}.", ""]
with open(os.path.join(OUTD, "room_2029_2030.md"), "w", encoding="utf-8") as fh:
    fh.write("\n".join(Lm))
print("wrote", os.path.join(OUTD, "room_2029_2030.json"), f"{time.time() - t0:.0f}s")
