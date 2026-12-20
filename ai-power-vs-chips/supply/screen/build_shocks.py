#!/usr/bin/env python3
"""WP34 shock ladder (2026-12-18; WP35 added the PJM case; WP42 the Northern Virginia hold): which named power shocks, alone or together, use up the room that 2027 and 2028 have
before chips stop being the limit.

Each shock is a cut in GW of facility power switched on in a year. The units come from earlier outputs:
  - jupiter:      supply/gas/out/gas_balance.json, the Jupiter slip test (P50 load lost) (WP32)
  - sa, rystad:   supply/screen/out/screen.json, moratoria.unit_cuts_gw (WP33)
  - standby_half: supply/standby/out/standby_balance.json, mean grid AI GW waiting for sets if grid rules push generator
                  cover to half of load (WP32)
  - standby_full: the same, P50 GW waiting if AI halls go back to full generator cover (WP32)
  - pjm_hold:     supply/screen/inputs/screen_inputs.json, CRA's smallest 2028 gap at 1-in-10 (GW of peak), turned into
                  facility GW with supply/grid/inputs/grid_inputs.json pjm.u_peak (P50) (WP35)
  - ercot_pause:  sites/out/texas_freeze_2028.json, WP12's ERCOT pause to the end of 2028 as a cut in 2028 power (P50),
                  used only in the two-holds case (WP35)
  - nova_hold:    supply/screen/inputs/screen_inputs.json, the Dominion zone's share of PJM's 2027-2028 data-center growth
                  held (GW of peak), turned into facility GW with pjm.u_peak (P50) (WP42)
The ladder and the combinations are in supply/screen/inputs/screen_inputs.json ("shocks"). Each case cuts its GW from the
grid line of the gap model's own draws for its year (a grid multiplier, the method of sites/nerc_check.py and
build_screen.py) in the 20 worlds of the reconciliation, and reports P50 power switched on (P10-P90), the chance that chips
are the limit (base draws, inside view, reconciled) and the cut as a share of the room to the two break-evens. Two 2028
Texas cases come as stored from sites/out/texas_freeze_2028.json (WP12). A combination adds its units, so it overlaps a
little (for example, a site held up by a moratorium needs no generator set): it is an upper bound [E].

Writes supply/screen/out/shocks.json and supply/screen/out/shocks_table.md. It changes no model output.
Run it after supply/screen/build_screen.py (it reads screen.json).
Usage: python3 -I supply/screen/build_shocks.py   (about 3 minutes)
"""
import json, os, sys, time
from decimal import Decimal, ROUND_HALF_UP
import os as _os, sys as _sys  # noqa: E401  WP109: one rounding rule for every script
_sys.path.insert(0, _os.path.join(_os.path.dirname(_os.path.abspath(__file__)), "..", "..", "lib"))
from hround import hround  # noqa: E402  (lib/hround.py: round half-up on a tie, as the doc does)

HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(os.path.dirname(HERE))
def J(p): return json.load(open(os.path.join(ROOT, p), encoding="utf-8"))
def r(x, n=1): return hround(float(x), n)  # WP109: half-up with the tie rule (lib/hround.py)

S = J("supply/screen/inputs/screen_inputs.json"); K = S["shocks"]
SC = J("supply/screen/out/screen.json"); SB = J("supply/standby/out/standby_balance.json")
GS = J("supply/gas/out/gas_balance.json"); TX = J("sites/out/texas_freeze_2028.json"); GI = J("supply/grid/inputs/grid_inputs.json")
G = J("model/results/gap_results_v4.json"); RC = J("recon/out/recon.json"); DB = J("recon/inputs/outside_reports.json")
OUTD = os.path.join(HERE, "out")
YEARS = (2027, 2028)

# ---------- units, GW of facility power cut in the year ----------
MU = SC["moratoria"]["unit_cuts_gw"]
TXC = {c["id"]: c for c in TX["cases"]}
UNIT = {"jupiter": {y: GS["jupiter_slip_test"][str(y)]["load_lost_gw"][1] for y in YEARS},
        "sa": {2027: MU["sa"]["2027"], 2028: 0.0},
        "rystad": {y: MU["rystad"][str(y)] for y in YEARS},
        "standby_half": {y: SB["by_year"][str(y)]["ai_grid_gw_waiting_for_sets"]["grid_rules"]["mean"] for y in YEARS},
        "standby_full": {y: SB["by_year"][str(y)]["ai_grid_gw_waiting_for_sets"]["full_backup"]["p50"] for y in YEARS},
        "pjm_hold": {y: K["units"]["pjm_hold"]["peak_gw_not_served"][str(y)] / GI["pjm"]["u_peak"][1] for y in YEARS},
        "ercot_pause": {2027: 0.0, 2028: TXC["base"]["total_on"][1] - TXC["ercot_pause_to_end_2028"]["total_on"][1]},
        "nova_hold": {y: K["units"]["nova_hold"]["peak_gw_held"][str(y)] / GI["pjm"]["u_peak"][1] for y in YEARS}}
assert set(UNIT) == set(K["units"]), "units in the inputs and the script differ"
assert abs(UNIT["jupiter"][2027] - SC["moratoria"]["unit_cuts_gw"]["jupiter"]["2027"]) < 0.006, "the Jupiter unit changed since WP33"
grid_p50 = {y: G["base"][y - 2026]["grid"][1] for y in YEARS}
cases = [dict(id="base", name="Base (no cut)", label="-", cut_gw={y: 0.0 for y in YEARS}, units={str(y): [] for y in YEARS})]
for c in K["ladder"]:
    cut = {y: sum(UNIT[u][y] for u in c["cut"][str(y)]) for y in YEARS}
    cases.append(dict(id=c["id"], name=c["name"], label=c["label"], cut_gw=cut, units=c["cut"]))
for c in cases:
    c["mult"] = {y: 1.0 - c["cut_gw"][y] / grid_p50[y] for y in YEARS}
    assert all(0.3 < c["mult"][y] <= 1.0 for y in YEARS), ("a cut larger than the grid line can take", c["id"], c["mult"])

# ---------- the gap model's head, as in build_screen.py ----------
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
stored = SC["moratoria"]["stored_chances"]

def kw_for(pk, mm):
    kw = dict(pk); v = list(kw.get("grid_mult", BASE["grid_mult"]))
    for t, k in mm.items(): v[t] *= k
    kw["grid_mult"] = v
    return kw

bar = {y: SC["moratoria"]["bars_gw"][str(y)] for y in YEARS}
room = {y: SC["moratoria"]["room_gw"][str(y)] for y in YEARS}
runs = []
for c in cases:
    mm = {y - 2026: c["mult"][y] for y in YEARS if c["cut_gw"][y] > 0}
    cells = {}
    for p, pk in PW.items():
        for ch, ck in CW.items():
            cells[(p, ch)] = summarize(simulate(variant(**kw_for(pk, mm), **ck)))
    b = cells[("ours", "ours")]
    row = dict(id=c["id"], name=c["name"], label=c["label"], units=c["units"], source="gap model draws (this script)")
    for y in YEARS:
        t = y - 2026
        on = b[t]["total_on"]
        row[str(y)] = dict(cut_gw=r(c["cut_gw"][y], 2), grid_mult=r(c["mult"][y], 4), total_on=on, base_p=b[t]["p_chips_bind"],
                           **{wn: r(sum(wt["power"][p] * wt["chips"][ch] * _rawv(cells[(p, ch)][t]["p_chips_bind"]) for p in wt["power"] for ch in wt["chips"]), 4)
                              for wn, wt in W.items()},
                           share_of_room_to_half_bar=r(c["cut_gw"][y] / room[y]["to_half_bar_gw"], 2),
                           above_half_bar_gw=r(on[1] - bar[y]["half"], 1), above_simple_bar_gw=r(on[1] - bar[y]["simple"], 1))
    runs.append(row)
    print(c["id"], {y: (row[y]["cut_gw"], row[y]["total_on"][1], row[y]["base_p"], row[y]["inside_view"], row[y]["reconciled"]) for y in ("2027", "2028")}, f"{time.time() - t0:.0f}s")
    sys.stdout.flush()
rb = runs[0]
for y in ("2027", "2028"):
    for k in ("base_p", "inside_view", "reconciled"):
        assert abs(rb[y][k] - stored[y][k]) < 0.0015, ("the base run does not give the stored chances", y, k, rb[y][k], stored[y][k])

# ---------- the two stored Texas cases for 2028 (WP12) ----------
txb = [c for c in TX["cases"] if c["id"] == "base"][0]
assert abs(txb["total_on"][1] - G["base"][2]["total_on"][1]) < 0.051, "the Texas test was run on another model version"
texas = []
for cid in K["texas_2028"]["ids"]:
    c = [x for x in TX["cases"] if x["id"] == cid][0]
    cut = txb["total_on"][1] - c["total_on"][1]
    texas.append({"id": cid, "name": K["texas_2028"]["names"][cid], "label": K["texas_2028"]["label"], "source": K["texas_2028"]["from"],
                  "2028": dict(cut_gw=r(cut, 2), total_on=c["total_on"], base_p=c["base_p"], inside_view=c["inside_view"], reconciled=c["reconciled"],
                               share_of_room_to_half_bar=r(cut / room[2028]["to_half_bar_gw"], 2),
                               above_half_bar_gw=r(c["total_on"][1] - bar[2028]["half"], 1), above_simple_bar_gw=r(c["total_on"][1] - bar[2028]["simple"], 1))})

def flips(row, y):
    d = row[y]
    return dict(base=d["base_p"] < 0.5, inside_view=d["inside_view"] < 0.5, reconciled=d["reconciled"] < 0.5)
summary = {y: {"room_to_half_bar_gw": room[int(y)]["to_half_bar_gw"], "room_to_simple_bar_gw": room[int(y)]["to_simple_bar_gw"],
               "single_shocks_that_flip_base": [rw["id"] for rw in runs[1:] if rw["units"][y] and len(rw["units"][y]) == 1 and flips(rw, y)["base"]],
               "combinations_that_flip_base": [rw["id"] for rw in runs[1:] if len(rw["units"][y]) > 1 and flips(rw, y)["base"]]}
           for y in ("2027", "2028")}
summary["2028"]["texas_cases_that_flip_base"] = [t["id"] for t in texas if t["2028"]["base_p"] < 0.5]

out = dict(
    about="WP34 shock ladder (2026-12-18; the PJM state-hold cases added in WP35, the Northern Virginia hold in WP42): named power shocks, alone and together, cut from the grid line of the gap model's draws "
          "(20 worlds), against the room to the 2027 and 2028 break-evens. It changes no model output.",
    basis="GW of facility power switched on in the year (US, P10/P50/P90), as the gap model v4.11. Units from WP32 (Jupiter slip; "
          "standby sets), WP33 (moratoriums) WP35 (PJM state hold: CRA's peak gap / PJM peak-to-facility ratio, P50) and WP42 (Northern Virginia hold: Dominion-zone growth / the same ratio); the combinations add units and so are upper bounds [E]. The Texas cases are WP12's, as stored.",
    units_gw={u: {str(y): r(v[y], 2) for y in YEARS} for u, v in UNIT.items()}, unit_notes=K["units"],
    bars_gw={str(y): bar[y] for y in YEARS}, room_gw={str(y): room[y] for y in YEARS}, stored_chances=stored,
    cases=runs, texas_2028=texas, summary=summary,
    nerc_row=[x for x in S["screen"] if x["id"] == "nerc_large_loads"][0],
    pjm_row=[x for x in S["screen"] if x["id"] == "pjm_capacity_ferc"][0])
os.makedirs(OUTD, exist_ok=True)
json.dump(out, open(os.path.join(OUTD, "shocks.json"), "w", encoding="utf-8"), indent=1, ensure_ascii=False)

def f(x, n=1): return f"{r(x, n):.{n}f}"
def pc(x, nd=0):
    """Percent, half-up once from the stored share; a share exactly on a rounding edge (0.645) shows one more decimal (64.5%) (WP113)."""
    v = Decimal(repr(float(x))) * 100
    if abs(v).scaleb(nd) % 1 == Decimal("0.5"):
        nd += 1
    return f"{r(float(v), nd):.{nd}f}%"
L = ["# WP34 shock ladder: named power shocks against the 2027 and 2028 room (2026-12-18; PJM cases from WP35; Northern Virginia hold from WP42)", "",
     f"Room before chips stop binding in half of the base runs: {room[2027]['to_half_bar_gw']} GW in 2027 and {room[2028]['to_half_bar_gw']} GW in 2028 "
     f"(to the simple break-even: {room[2027]['to_simple_bar_gw']} and {room[2028]['to_simple_bar_gw']} GW).", "",
     "| Shock | Label | 2027 cut, GW | 2027 power on, P50 (P10-P90) | 2027 P(chips bind): base; inside view; reconciled | 2028 cut, GW | 2028 power on, P50 (P10-P90) | 2028 P(chips bind): base; inside view; reconciled |",
     "|---|---|---|---|---|---|---|---|"]
for rw in runs:
    a, b2 = rw["2027"], rw["2028"]
    L.append(f"| {rw['name']} | {rw['label']} | {f(a['cut_gw'])} | {f(a['total_on'][1])} ({f(a['total_on'][0])}-{f(a['total_on'][2])}) | {pc(a['base_p'])}; {pc(a['inside_view'])}; {pc(a['reconciled'])} "
             f"| {f(b2['cut_gw'])} | {f(b2['total_on'][1])} ({f(b2['total_on'][0])}-{f(b2['total_on'][2])}) | {pc(b2['base_p'])}; {pc(b2['inside_view'])}; {pc(b2['reconciled'])} |")
for t in texas:
    b2 = t["2028"]
    L.append(f"| {t['name']} | {t['label']} | - | - | - | {f(b2['cut_gw'])} | {f(b2['total_on'][1])} ({f(b2['total_on'][0])}-{f(b2['total_on'][2])}) | {pc(b2['base_p'])}; {pc(b2['inside_view'])}; {pc(b2['reconciled'])} |")
n = out["nerc_row"]
L += ["", "## Large-load reliability rules (screen row)", "", f"- 2027: {n['verdict_2027']}", f"- 2028: {n['verdict_2028']}", f"- Rent: {n['rent']}", ""]
n = out["pjm_row"]
L += ["## PJM's capacity shortfall and FERC's large-load orders (screen row, WP35; WP42)", "", f"- 2027: {n['verdict_2027']}", f"- 2028: {n['verdict_2028']}", f"- Rent: {n['rent']}", ""]
open(os.path.join(OUTD, "shocks_table.md"), "w", encoding="utf-8").write("\n".join(L) + "\n")
print("\n".join(L[:14]))
print(json.dumps(summary))
print(f"done {time.time() - t0:.0f}s")
