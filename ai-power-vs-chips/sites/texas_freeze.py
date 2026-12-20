#!/usr/bin/env python3
"""Texas-freeze cases for 2028 on the gap model's own draws.

Reads the cases that sites/site_ledger.py writes (evidence_2028.texas.freeze_cases in sites/out/site_ledger.json), runs each case on
the gap model's draws with 2028 changed (the model's mid-2027 ERCOT pause case changes 2027 and 2028, as in the model), and writes
sites/out/texas_freeze_2028.json: the medians of power and chips in 2028 and the chance that chips are the limit in the base case, in the
inside view and in the reconciled view.

How the script uses the model: it runs the part of model/gap_model_v4.py before the scenario loop (functions, inputs, draws and the
grid of 20 worlds), and writes none of the model's outputs. The 20 worlds are the 5 power paths x 4 chip paths of the reconciliation;
the inside view and the reconciled view weight them as recon/inputs/outside_reports.json does. A case scales 2028 thus:
  power  power_mult (grid and on-site load), grid  grid_mult (grid only), btm  on-site nameplate, ercot_mult  the model's ERCOT pause
  vector (grid_mult for 2027 and 2028). In a world that has its own power path, the case multiplies that path.
The base case must give the stored values (gap model weighted 2028 and the reconciled chance from recon/out/recon.json).

Order: sites/site_ledger.py, then this script (about 2 minutes), then sites/site_ledger.py again (it shows the chances when the
multipliers here match its cases).

Usage: python3 sites/texas_freeze.py
"""
import json, os, sys, time
import os as _os, sys as _sys  # noqa: E401  WP109: one rounding rule for every script
_sys.path.insert(0, _os.path.join(_os.path.dirname(_os.path.abspath(__file__)), "..", "lib"))
from hround import hround  # noqa: E402  (lib/hround.py: round half-up on a tie, as the doc does)

HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
MODEL = os.path.join(ROOT, "model", "gap_model_v4.py")
LEDGER = os.path.join(HERE, "out", "site_ledger.json"); OUT = os.path.join(HERE, "out", "texas_freeze_2028.json")

src = open(MODEL, encoding="utf-8").read().split("\n")
cut = [i for i, l in enumerate(src) if l.startswith("for name, p in scen.items():")]
assert len(cut) == 1, "gap_model_v4.py changed: find the scenario loop"
ns = {"__file__": MODEL, "__name__": "gap_model_head"}
t0 = time.time()
exec(compile("\n".join(src[:cut[0]]), MODEL, "exec"), ns)
simulate, summarize, variant, BASE = ns["simulate"], ns["summarize"], ns["variant"], ns["BASE"]
_rawv = lambda x, _r=ns["raw"], _s=ns["hset"]: _s(float(_r(x)), 6)   # WP111: a run share at six decimals, as the gap
#   model stores it for the reconciliation (raw6); weight these, then round once
assert ns["YEARS"][2] == 2028
CI = ns["CI"]; RPM = ns["RECON_PM"]; scen = ns["scen"]
_rm = {k: v for k, v in CI["recon_money"].items() if k != "basis"}
PW = {"sa_like": dict(grid=scen["sa_like_power"]["grid"], btm_np=scen["sa_like_power"]["btm_np"]), "ours": {}, "gov_pace": dict(grid=ns["GOV_GRID"]),
      "pace_25gw": dict(power_mult=RPM["recon_power_25gw_pace"]), "pace_17gw": dict(power_mult=RPM["recon_power_17gw_pace"])}
CW = {"low": dict(chip27=tuple(CI["low_2027"]["chip27"]), chip28=tuple(CI["low_2027"]["chip28"])), "ours": {},
      "money_x1_3": dict(chip27=tuple(_rm["x1_3"]["chip27"]), chip28=tuple(_rm["x1_3"]["chip28"])),
      "at_capacity": dict(chip27=ns["cap27"], growth=ns["g_cap"], chip28=None)}
assert list(PW) == ns["RECON_GRID"]["power_worlds"] and list(CW) == ns["RECON_GRID"]["chip_worlds"], "the worlds changed in the model"

DB = json.load(open(os.path.join(ROOT, "recon", "inputs", "outside_reports.json"), encoding="utf-8"))
W = {k: DB["weights"][k] for k in ("inside_view", "reconciled")}
G = json.load(open(os.path.join(ROOT, "model", "results", "gap_results_v4.json"), encoding="utf-8"))
RC = json.load(open(os.path.join(ROOT, "recon", "out", "recon.json"), encoding="utf-8"))
# WP111: the reconciled baseline is the stored blend (rounded once from raw), not a sum of the four worlds' 3-decimal stores
stored = dict(inside_view=G["weighted"]["2028"], reconciled=RC["blends"]["reconciled"]["p_chips_bind"]["2028"])
CASES = json.load(open(LEDGER, encoding="utf-8"))["evidence_2028"]["texas"]["freeze_cases"]

def kw_for(pk, kind, k):
    kw = dict(pk)
    if kind == "power":
        v = list(kw.get("power_mult", BASE["power_mult"])); v[2] *= k; kw["power_mult"] = v
    elif kind == "grid":
        v = list(kw.get("grid_mult", BASE["grid_mult"])); v[2] *= k; kw["grid_mult"] = v
    elif kind == "btm":
        v = [list(x) for x in kw.get("btm_np", BASE["btm_np"])]; v[2] = [x * k for x in v[2]]; kw["btm_np"] = v
    elif kind == "ercot_mult":
        v = list(kw.get("grid_mult", BASE["grid_mult"])); kw["grid_mult"] = [a * b for a, b in zip(v, ns["ERCOT_MULT"])]
    else:
        assert kind == "none", kind
    return kw

out_cases = []
for c in CASES:
    cells = {}
    for p, pk in PW.items():
        for ch, ck in CW.items():
            cells[(p, ch)] = summarize(simulate(variant(**kw_for(pk, c["kind"], c["k"]), **ck)))[2]
    b = cells[("ours", "ours")]
    row = dict(id=c["id"], kind=c["kind"], k=c["k"], total_on=b["total_on"], power_ai=b["power_ai"], chip_us=b["chip_us"], gap=b["gap"],
               idle_power_end=b["idle_power_end"], base_p=b["p_chips_bind"], chips_at_capacity_p=cells[("ours", "at_capacity")]["p_chips_bind"])
    for wn, wt in W.items():
        row[wn] = hround(sum(wt["power"][p] * wt["chips"][ch] * _rawv(cells[(p, ch)]["p_chips_bind"]) for p in wt["power"] for ch in wt["chips"]), 4)
    out_cases.append(row)
    print(c["id"], row["total_on"][1], row["base_p"], row["inside_view"], row["reconciled"], f"{time.time() - t0:.0f}s")
    sys.stdout.flush()
base = [r for r in out_cases if r["id"] == "base"][0]
assert abs(base["inside_view"] - stored["inside_view"]) < 0.0015 and abs(base["reconciled"] - stored["reconciled"]) < 0.0015, (base, stored)
res = dict(about="Texas-freeze cases for 2028 on the gap model's draws (model/gap_model_v4.py, v4.11). Cases and multipliers: sites/out/site_ledger.json, evidence_2028.texas.freeze_cases. total_on, power_ai, chip_us, gap and idle_power_end: our power path and our chips (p10, p50, p90, GW). base_p: chance that chips are the limit in 2028 in that world. inside_view and reconciled: the 20 worlds weighted as in recon/inputs/outside_reports.json. chips_at_capacity_p: our power path with chips at the capacity of the supply chain.",
           ercot_mult=ns["ERCOT_MULT"], weights=W, check=dict(stored=stored, run=dict(inside_view=base["inside_view"], reconciled=base["reconciled"])),
           cases=out_cases)
with open(OUT, "w", encoding="utf-8") as f:
    json.dump(res, f, indent=1)
print("wrote", os.path.relpath(OUT, ROOT), f"{time.time() - t0:.0f}s")
