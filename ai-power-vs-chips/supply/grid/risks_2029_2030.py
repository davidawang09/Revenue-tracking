#!/usr/bin/env python3
"""WP47 (2026-12-18): named 2029-2030 risks against the room of WP46.

Each named risk becomes a GW move against the call, per year 2028-2030: power that does not switch on (the P50 of
total_on below the base) plus chips above the base (the P50 of chip_us above the base). The move comes from a stored
case of the gap model, a run of the Valley Link check (WP45) or a hold case of the room check (WP46). It runs as a cut
on the grid line of the gap model's own draws in the 20 worlds of the reconciliation (a negative move adds grid power),
as in supply/grid/room_2029_2030.py, so every risk gets a base-draw, inside-view and reconciled chance that chips bind.
For stored gap cases the cut's base-draw chance is checked against the case's own: the gap is the error of reading a
case as a plain cut. Two combinations add the moves of their parts. The other way, six named cases that firm the call
(fewer chips or more power) run the same way with a negative move (offsets).

Reads supply/grid/inputs/room_2029_2030_inputs.json (named_risks), model/results/gap_results_v4.json,
supply/grid/out/valley_link_check.json and supply/grid/out/room_2029_2030.json (run that first).
Writes supply/grid/out/risks_2029_2030.json and .md. It changes no model output.
Usage: python3 -I supply/grid/risks_2029_2030.py supply/grid/inputs/room_2029_2030_inputs.json supply/grid/out
"""
import json, os, sys, time
from decimal import Decimal, ROUND_HALF_UP
import os as _os, sys as _sys  # noqa: E401  WP109: one rounding rule for every script
_sys.path.insert(0, _os.path.join(_os.path.dirname(_os.path.abspath(__file__)), "..", "..", "lib"))
from hround import hround  # noqa: E402  (lib/hround.py: round half-up on a tie, as the doc does)

HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(os.path.dirname(HERE))
def J(p): return json.load(open(os.path.join(ROOT, p), encoding="utf-8"))
def r(x, n=1): return hround(float(x), n)


class Stored(float):
    """WP109: a stored number that keeps its unrounded value, so that a change or a shown number rounds once, from raw."""
    __slots__ = ("raw",)


def rs(x, n):
    s = Stored(r(x, n)); s.raw = float(getattr(x, "raw", x)); return s


def raw(x): return getattr(x, "raw", x)
def pc(x): return f"{r(100 * raw(x), 0):.0f}%"

V = json.load(open(sys.argv[1], encoding="utf-8")); OUTD = sys.argv[2]
NR = V["named_risks"]
G = J("model/results/gap_results_v4.json"); RC = J("recon/out/recon.json"); DB = J("recon/inputs/outside_reports.json")
VL = J("supply/grid/out/valley_link_check.json"); RM = J("supply/grid/out/room_2029_2030.json")
YEARS = (2028, 2029, 2030)
VIEWS = ("base_p", "inside_view", "reconciled")

# ---------- the gap model's own draws (code of supply/grid/room_2029_2030.py) ----------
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
    """cut: {year: GW}; a negative cut adds grid power. Returns {year: dict} for 2028-2030 on the 20 worlds."""
    mm = {}
    for y, g in cut.items():
        if abs(g) > 1e-9:
            k = 1.0 - g / grid_p50[y]
            assert k > 0.2, ("cut too large for the grid line", y, g)
            mm[y - 2026] = k
    cells = {}
    for p, pk in PW.items():
        for ch, ck in CW.items():
            cells[(p, ch)] = summarize(simulate(variant(**kw_for(pk, mm), **ck)))
    b = cells[("ours", "ours")]
    res = {}
    for y in YEARS:
        t = y - 2026
        res[str(y)] = dict(move_gw=rs(cut.get(y, 0.0), 2), total_on=b[t]["total_on"], base_p=b[t]["p_chips_bind"],
                           **{wn: rs(sum(wt["power"][p] * wt["chips"][ch] * _rawv(cells[(p, ch)][t]["p_chips_bind"]) for p in wt["power"] for ch in wt["chips"]), 4)
                              for wn, wt in W.items()})
    return res

base = run({})
for y in YEARS:
    s = str(y)
    assert all(abs(base[s][k] - stored[s][k]) < 0.0015 for k in VIEWS), ("the base run does not give the stored chances", y, base[s], stored[s])
print("base ok", f"{time.time() - t0:.0f}s"); sys.stdout.flush()

# ---------- the moves ----------
gb = {row["year"]: row for row in G["base"]}
def gap_move(case):
    rows = {row["year"]: row for row in G["scenarios"][case]}
    mv, own = {}, {}
    for y in YEARS:
        row, b = rows[y], gb[y]
        d_pow = (b["total_on"][1] - row["total_on"][1]) if "total_on" in row else 0.0
        d_chip = row["chip_us"][1] - b["chip_us"][1]
        mv[y] = d_pow + d_chip
        own[str(y)] = dict(base_p=row["p_chips_bind"], power_short_gw=r(d_pow, 1), chips_above_gw=r(d_chip, 1))
    return mv, own
def vl_move(rid):
    run_ = {x["id"]: x for x in VL["runs"]}[rid]
    return {2028: 0.0, 2029: run_["2029"]["cut_gw"], 2030: run_["2030"]["cut_gw"]}, None
def room_move(hid):
    h = {x["id"]: x for x in RM["auction"]["hold_cases"]}[hid]
    return {y: h[str(y)]["cut_gw"] for y in YEARS}, None

rows = []
moves = {}
for R in NR["risks"]:
    kind, key = R["src"].split(":", 1)
    mv, own = {"gap": gap_move, "vl": vl_move, "room": room_move}[kind](key)
    moves[R["id"]] = mv
    res = run(mv)
    row = dict(id=R["id"], name=R["name"], label=R["label"], side=R["side"], src=R["src"], own_case=own, **res)
    if own:
        row["check_base_p_gap_pts"] = {str(y): r(100 * (res[str(y)]["base_p"] - own[str(y)]["base_p"]), 1) for y in YEARS}
    rows.append(row)
    print(R["id"], {s: (res[s]["move_gw"], res[s]["base_p"], own[s]["base_p"] if own else None, res[s]["reconciled"]) for s in ("2028", "2029", "2030")},
          f"{time.time() - t0:.0f}s")
    sys.stdout.flush()
for C in NR["combos"]:
    mv = {y: sum(moves[p][y] for p in C["parts"]) for y in YEARS}
    res = run(mv)
    rows.append(dict(id=C["id"], name=C["name"], label=C["label"], side="combination", src="+".join(C["parts"]), own_case=None, **res))
    print(C["id"], {s: (res[s]["move_gw"], res[s]["base_p"], res[s]["reconciled"]) for s in ("2028", "2029", "2030")}, f"{time.time() - t0:.0f}s")
    sys.stdout.flush()

off_rows = []
for R in NR.get("offsets", []):
    kind, key = R["src"].split(":", 1)
    mv, own = {"gap": gap_move, "vl": vl_move, "room": room_move}[kind](key)
    res = run(mv)
    row = dict(id=R["id"], name=R["name"], label=R["label"], side=R["side"], src=R["src"], own_case=own, **res)
    if own:
        row["check_base_p_gap_pts"] = {str(y): r(100 * (res[str(y)]["base_p"] - own[str(y)]["base_p"]), 1) for y in YEARS}
    off_rows.append(row)
    print("offset", R["id"], {s_: (res[s_]["move_gw"], res[s_]["base_p"], own[s_]["base_p"] if own else None, res[s_]["reconciled"]) for s_ in ("2028", "2029", "2030")},
          f"{time.time() - t0:.0f}s")
    sys.stdout.flush()
for row in rows + off_rows:
    row["change_pts"] = {y: {k: r(100 * (raw(row[y][k]) - raw(base[y][k])), 1) for k in VIEWS} for y in ("2028", "2029", "2030")}
off_sorted = sorted(off_rows, key=lambda q: min(q["2029"]["move_gw"], q["2030"]["move_gw"]))

room = RM["room"]
room_rec = {"2029": room["y2029"]["2029"]["reconciled"]["gw"], "2030": room["y2030"]["2030"]["reconciled"]["gw"]}
room_base = {"2029": room["y2029"]["2029"]["base_p"]["gw"], "2030": room["y2030"]["2030"]["base_p"]["gw"]}
for row in rows:
    row["flips_reconciled"] = [y for y in ("2028", "2029", "2030") if raw(row[y]["reconciled"]) < 0.5 <= raw(base[y]["reconciled"])]
    row["flips_base"] = [y for y in ("2028", "2029", "2030") if row[y]["base_p"] < 0.5 <= base[y]["base_p"]]
    row["max_move_2029_2030_gw"] = r(max(raw(row["2029"]["move_gw"]), raw(row["2030"]["move_gw"])), 1)
rows_sorted = sorted(rows, key=lambda q: -max(q["2029"]["move_gw"], q["2030"]["move_gw"]))

out = dict(about="WP47: named 2029-2030 risks as GW moves against the call (power short plus chips above the base), run as cuts on the gap "
                 "model's draws in the 20 worlds of the reconciliation; base, inside-view and reconciled chances that chips bind.",
           as_of=V["as_of"], basis="facility GW at design peak, non-China, P50 moves; v4.11 draws", stored=stored, base=base,
           room_reconciled_gw=room_rec, room_base_gw=room_base, rows=rows_sorted, offsets=off_sorted, note=NR["_note"],
           offsets_note=NR.get("_offsets_note", ""))
os.makedirs(OUTD, exist_ok=True)
with open(os.path.join(OUTD, "risks_2029_2030.json"), "w", encoding="utf-8") as f:
    json.dump(out, f, indent=1, ensure_ascii=False)

L = [f"# Named 2029-2030 risks against the room (WP47, {V['as_of']})", "",
     f"Room (WP46), GW: base draws {room_base['2029']} (2029) / {room_base['2030']} (2030); reconciled {room_rec['2029']} / {room_rec['2030']}.", "",
     "Move = power short of the base plus chips above the base, P50, GW [E]. Chances that chips bind: base draws / inside view / reconciled.", "",
     "| Risk | Side | Move 2028 / 2029 / 2030, GW | 2028 | 2029 | 2030 | Case's own base draws 2029 / 2030 | Flips (reconciled) |",
     "|---|---|---|---|---|---|---|---|"]
def cell(q, s): return f"{pc(q[s]['base_p'])} / {pc(q[s]['inside_view'])} / {pc(q[s]['reconciled'])}"
L.append(f"| Base (no move) | - | 0 / 0 / 0 | {cell(base, '2028')} | {cell(base, '2029')} | {cell(base, '2030')} | - | - |")
for q in rows_sorted:
    own = f"{pc(q['own_case']['2029']['base_p'])} / {pc(q['own_case']['2030']['base_p'])}" if q["own_case"] else "-"
    L.append(f"| {q['name']} [{q['label']}] | {q['side']} | {r(raw(q['2028']['move_gw']), 1)} / {r(raw(q['2029']['move_gw']), 1)} / {r(raw(q['2030']['move_gw']), 1)} | "
             f"{cell(q, '2028')} | {cell(q, '2029')} | {cell(q, '2030')} | {own} | {', '.join(q['flips_reconciled']) or 'no'} |")
if off_sorted:
    L += ["", "## The other way: named cases that firm the call", "",
          "Move is negative: fewer chips or more power than the base. Change = reconciled chance minus the base's, points.", "",
          "| Case | Side | Move 2028 / 2029 / 2030, GW | 2028 | 2029 | 2030 | Case's own base draws 2029 / 2030 | Change, reconciled, 2029 / 2030 |",
          "|---|---|---|---|---|---|---|---|"]
    for q in off_sorted:
        own = f"{pc(q['own_case']['2029']['base_p'])} / {pc(q['own_case']['2030']['base_p'])}" if q["own_case"] else "-"
        L.append(f"| {q['name']} [{q['label']}] | {q['side']} | {r(raw(q['2028']['move_gw']), 1)} / {r(raw(q['2029']['move_gw']), 1)} / {r(raw(q['2030']['move_gw']), 1)} | "
                 f"{cell(q, '2028')} | {cell(q, '2029')} | {cell(q, '2030')} | {own} | "
                 f"{q['change_pts']['2029']['reconciled']:+.1f} / {q['change_pts']['2030']['reconciled']:+.1f} |")
open(os.path.join(OUTD, "risks_2029_2030.md"), "w", encoding="utf-8").write("\n".join(L) + "\n")
print("wrote", os.path.join(OUTD, "risks_2029_2030.json"), f"{time.time() - t0:.0f}s")
