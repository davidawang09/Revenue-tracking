"""Shared loader for the head of the gap model, for the site scripts that run cases on the model's own draws.

It runs the part of model/gap_model_v4.py before the scenario loop (functions, inputs, draws and the grid of 20 worlds) and writes none
of the model's outputs. The 20 worlds are the 5 power paths x 4 chip paths of the reconciliation; WEIGHTS holds the inside view and the
reconciled view as recon/inputs/outside_reports.json gives them. Used by sites/texas_freeze.py and sites/arrival_rates.py.
"""
import json, os

HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
MODEL = os.path.join(ROOT, "model", "gap_model_v4.py")


def load():
    src = open(MODEL, encoding="utf-8").read().split("\n")
    cut = [i for i, l in enumerate(src) if l.startswith("for name, p in scen.items():")]
    assert len(cut) == 1, "gap_model_v4.py changed: find the scenario loop"
    ns = {"__file__": MODEL, "__name__": "gap_model_head"}
    exec(compile("\n".join(src[:cut[0]]), MODEL, "exec"), ns)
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
    return dict(ns=ns, simulate=ns["simulate"], summarize=ns["summarize"], variant=ns["variant"], BASE=ns["BASE"], PW=PW, CW=CW, WEIGHTS=W)
