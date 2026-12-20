#!/usr/bin/env python3
"""WP33 screen (2026-12-18): local moratoriums against the 2027-2028 power number, China's mineral deadlines of January
2027, and four more candidate links (HBM bonders, 800 V DC power gear, PCB and laminate, InP lasers).

1. Moratoriums. SemiAnalysis counts about 2.3 GW of US IT capacity delayed by local moratoriums and New York's order
   (supply/screen/inputs/screen_inputs.json, "moratoria"). The script turns it into facility GW (x peak PUE) and cuts it
   from the grid line of the gap model's own draws, as a grid multiplier for 2027 and 2028 (the method of
   sites/nerc_check.py), in the 20 worlds of the reconciliation. Cases: the count all due in 2027; the same plus the
   Jupiter slip of WP32; Rystad's case of moratoriums that run into 2028. The base run must give the stored chances. It reports P50 power switched
   on, the chance that chips are the limit (base draws, inside view, reconciled) and the margin to the two break-evens
   (the simple one of the site ledger, and the power at which chips bind in half of the runs, from recon/out/recon.json).
2. China's mineral controls and 3. the screen rows are copied from the inputs into the output and the table.

Writes supply/screen/out/screen.json and supply/screen/out/screen_table.md. It changes no model output.
Run it after the gap model, recon/build_recon.py, sites/site_ledger.py and supply/gas/build_gas.py.
Usage: python3 -I supply/screen/build_screen.py   (about 2 minutes)
"""
import json, os, sys, time
from decimal import Decimal, ROUND_HALF_UP
import os as _os, sys as _sys  # noqa: E401  WP109: one rounding rule for every script
_sys.path.insert(0, _os.path.join(_os.path.dirname(_os.path.abspath(__file__)), "..", "..", "lib"))
from hround import hround  # noqa: E402  (lib/hround.py: round half-up on a tie, as the doc does)

HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(os.path.dirname(HERE))
def J(p): return json.load(open(os.path.join(ROOT, p), encoding="utf-8"))
def r(x, n=1): return hround(float(x), n)  # WP109: half-up with the tie rule (lib/hround.py)

S = J("supply/screen/inputs/screen_inputs.json")
G = J("model/results/gap_results_v4.json"); RC = J("recon/out/recon.json"); DB = J("recon/inputs/outside_reports.json")
SL = J("sites/out/site_ledger.json"); GS = J("supply/gas/out/gas_balance.json")
OUTD = os.path.join(HERE, "out")
YEARS = (2027, 2028)

# ---------- 1. Moratoriums on the gap model's draws ----------
M = S["moratoria"]
SA_IT = M["sa_delayed_it_gw"]["value"]; PUE = M["it_to_facility"]["tri"]
sa_fac = SA_IT * PUE[1]
RY = M["rystad_delay_gw"]
UNIT = {"sa": {y: sa_fac for y in YEARS},
        "jupiter": {y: GS["jupiter_slip_test"][str(y)]["load_lost_gw"][1] for y in YEARS},
        "rystad": {2027: sum(RY["2027"]) / 2, 2028: float(RY["2028"])}}
grid_p50 = {y: G["base"][y - 2026]["grid"][1] for y in YEARS}
cases = []
for c in M["cases"]:
    cut = {y: sum(UNIT[u][y] for u in c["cut"][str(y)]) for y in YEARS}
    cases.append(dict(id=c["id"], name=c["name"], label=c["label"], cut_gw={y: cut[y] for y in YEARS},
                      mult={y: 1.0 - cut[y] / grid_p50[y] for y in YEARS}))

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
assert ns["YEARS"][1] == 2027 and ns["YEARS"][2] == 2028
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

BE = RC["breakeven_power"]["our_chips"]
bar = {2027: dict(simple=SL["breakeven_2027"]["power_switched_on_gw"], half=BE["2027"]["total_on_gw"]),
       2028: dict(simple=SL["breakeven_2028"]["power_switched_on_gw"], half=BE["2028"]["total_on_gw"])}
runs = []
for c in cases:
    mm = {y - 2026: c["mult"][y] for y in YEARS if c["cut_gw"][y] > 0}
    cells = {}
    for p, pk in PW.items():
        for ch, ck in CW.items():
            cells[(p, ch)] = summarize(simulate(variant(**kw_for(pk, mm), **ck)))
    b = cells[("ours", "ours")]
    row = dict(id=c["id"], name=c["name"], label=c["label"])
    for y in YEARS:
        t = y - 2026
        on = b[t]["total_on"]
        row[str(y)] = dict(cut_gw=r(c["cut_gw"][y], 2), grid_mult=r(c["mult"][y], 4), grid=b[t]["grid"], total_on=on, chip_us=b[t]["chip_us"],
                           base_p=b[t]["p_chips_bind"],
                           **{wn: r(sum(wt["power"][p] * wt["chips"][ch] * _rawv(cells[(p, ch)][t]["p_chips_bind"]) for p in wt["power"] for ch in wt["chips"]), 4)
                              for wn, wt in W.items()},
                           above_simple_bar_gw=r(on[1] - bar[y]["simple"], 1), above_half_bar_gw=r(on[1] - bar[y]["half"], 1))
    runs.append(row)
    print(c["id"], {y: (row[y]["total_on"][1], row[y]["base_p"], row[y]["inside_view"], row[y]["reconciled"]) for y in ("2027", "2028")}, f"{time.time() - t0:.0f}s")
    sys.stdout.flush()
rb = runs[0]
for y in ("2027", "2028"):
    assert abs(rb[y]["base_p"] - stored[y]["base_p"]) < 0.0015 and abs(rb[y]["inside_view"] - stored[y]["inside_view"]) < 0.0015 \
        and abs(rb[y]["reconciled"] - stored[y]["reconciled"]) < 0.0015, ("the base run does not give the stored chances", y, rb[y], stored[y])
room = {str(y): dict(to_half_bar_gw=r(G["base"][y - 2026]["total_on"][1] - bar[y]["half"], 1),
                     to_simple_bar_gw=r(G["base"][y - 2026]["total_on"][1] - bar[y]["simple"], 1),
                     sa_count_facility_gw=[r(SA_IT * k, 1) for k in PUE]) for y in YEARS}

out = dict(
    about="WP33 screen (2026-12-18): local moratoriums cut from the grid line of the gap model's draws (20 worlds), China's mineral deadlines "
          "of January 2027 and four more candidate links. It changes no model output.",
    basis="GW of facility power switched on in the year (US, P10/P50/P90), as the gap model v4.11. SemiAnalysis's count is IT capacity; "
          "facility = IT x peak PUE (P50 " + str(PUE[1]) + "). Each cut is a grid multiplier on the draws for its year. Labels: the count [F, secondary]; "
          "Rystad's delays [F, secondary], used as published; the PUE, the timing and the cases [E].",
    moratoria=dict(sa_delayed_it_gw=M["sa_delayed_it_gw"], rystad_delay_gw=RY, it_to_facility=M["it_to_facility"], unit_cuts_gw={u: {str(y): r(v[y], 2) for y in YEARS} for u, v in UNIT.items()},
                   bars_gw={str(y): bar[y] for y in YEARS}, room_gw=room, cases=runs,
                   stored_chances={y: {k: r(v, 4) for k, v in d.items()} for y, d in stored.items()}),
    china_controls=S["china_controls"], screen=S["screen"],
    sources=sorted(S["_sources"]))
os.makedirs(OUTD, exist_ok=True)
json.dump(out, open(os.path.join(OUTD, "screen.json"), "w", encoding="utf-8"), indent=1, ensure_ascii=False)

def f(x, n=1): return f"{r(x, n):.{n}f}"
def pc(x, nd=0):
    """Percent, half-up once from the stored share; a share exactly on a rounding edge (0.645) shows one more decimal (64.5%) (WP113)."""
    v = Decimal(repr(float(x))) * 100
    if abs(v).scaleb(nd) % 1 == Decimal("0.5"):
        nd += 1
    return f"{r(float(v), nd):.{nd}f}%"
L = ["# WP33 screen: moratoriums, China's mineral deadlines and four more links (2026-12-18)", "",
     f"SemiAnalysis's count of delayed US capacity: {f(SA_IT)} GW of IT = {f(SA_IT * PUE[0])}-{f(SA_IT * PUE[2])} GW of facility power (P50 {f(sa_fac)}). "
     f"Room before chips stop binding in half of the runs: {room['2027']['to_half_bar_gw']} GW in 2027 and {room['2028']['to_half_bar_gw']} GW in 2028; "
     f"room to the simple break-even: {room['2027']['to_simple_bar_gw']} and {room['2028']['to_simple_bar_gw']} GW.", "",
     "| Case | Label | 2027 cut, GW | 2027 power on, P50 (P10-P90) | 2027 P(chips bind): base; inside view; reconciled | 2028 cut, GW | 2028 power on, P50 (P10-P90) | 2028 P(chips bind): base; inside view; reconciled |",
     "|---|---|---|---|---|---|---|---|"]
for rw in runs:
    a, b2 = rw["2027"], rw["2028"]
    L.append(f"| {rw['name']} | {rw['label']} | {f(a['cut_gw'])} | {f(a['total_on'][1])} ({f(a['total_on'][0])}-{f(a['total_on'][2])}) | {pc(a['base_p'])}; {pc(a['inside_view'])}; {pc(a['reconciled'])} "
             f"| {f(b2['cut_gw'])} | {f(b2['total_on'][1])} ({f(b2['total_on'][0])}-{f(b2['total_on'][2])}) | {pc(b2['base_p'])}; {pc(b2['inside_view'])}; {pc(b2['reconciled'])} |")
L += ["", "## China's mineral controls", "", "| Item | Status | Deadline | Links it touches | Our read | Label |", "|---|---|---|---|---|---|"]
for c in S["china_controls"]:
    L.append(f"| {c['item']} | {c['status']} | {c['deadline'] or '-'} | {c['links']} | {c['our_read']} | {c['label']} |")
L += ["", "## Screen", "", "| Link | Side | 2027 | 2028 | Who earns the rent | Covered by | Label |", "|---|---|---|---|---|---|---|"]
for c in S["screen"]:
    L.append(f"| {c['link']} | {c['side']} | {c['verdict_2027']} | {c['verdict_2028']} | {c['rent']} | {c['covered_by']} | {c['label']} |")
open(os.path.join(OUTD, "screen_table.md"), "w", encoding="utf-8").write("\n".join(L) + "\n")
print("\n".join(L[:12]))
print(f"done {time.time() - t0:.0f}s")
