"""WP134 (2026-12-23): the die-level conversion of WP133, run once through the chip model, the gap model, the
reconciliation and the binding map, set beside the stored base. Not folded into the call.

The script copies model/, recon/, supply/ and lib/ to a temporary tree. There it replaces the two logic ceilings
of model/inputs/chip_inputs_v4.json with the sensitivity case "main N3 GPU at die-level 13.3 per wafer"
(supply/logic_wafers/out/sensitivity.json) and runs four scripts again with their own seeds:
model/chip_inputs_v4.py, model/gap_model_v4.py (200,000 draws), recon/build_recon.py and
supply/binding_map/build_binding_map.py. The money, US-share and labor loops are not run again, so this is one
pass. The repo's stored model outputs are read and never written.

Usage (from ai-power-vs-chips/, after the gap model, the reconciliation and the binding map):
  python3 -I supply/logic_wafers/die_level_gap_run.py . supply/logic_wafers/out/die_level_gap_run.json
"""
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile

root, out_path = sys.argv[1:3]
YEARS = ("2026", "2027", "2028", "2029", "2030")
CASE = "main N3 GPU at die-level"
RUNS = (
    ["model/chip_inputs_v4.py", "supply/accelerators/out/plan_2027.json", "supply/hbm/out/hbm_balance.json",
     "model/inputs/chip_inputs_v4.json", "model/results/chip_inputs_v4.json"],
    ["model/gap_model_v4.py"],
    ["recon/build_recon.py", "recon/inputs/outside_reports.json", "model/results/gap_results_v4.json",
     "model/results/chip_inputs_v4.json", "supply/money/out/money_balance.json",
     "supply/money/inputs/money_inputs.json", "recon/out/recon.json", "recon/out/scorecard.md"],
    ["supply/binding_map/build_binding_map.py", ".", "supply/binding_map/out"],
)


def load(tree, rel):
    return json.load(open(os.path.join(tree, rel), encoding="utf-8"))


def side(tree):
    pin = load(tree, "model/inputs/chip_inputs_v4.json")
    ci = load(tree, "model/results/chip_inputs_v4.json")
    gr = load(tree, "model/results/gap_results_v4.json")
    rc = load(tree, "recon/out/recon.json")
    bm = load(tree, "supply/binding_map/out/binding_map.json")
    b = {str(r["year"]): r for r in gr["base"]}
    lg = bm["chain"][0]
    assert lg["name"].startswith("N3/N2 logic"), lg["name"]
    rec = rc["blends"]["reconciled"]
    return {
        "logic_ceiling_gw_p10_p50_p90": {"2027": pin["logic"]["ceiling_2027"], "2028": pin["logic"]["ceiling_2028"]},
        "logic_ceiling_in_the_chip_model_draws_gw_p10_p50_p90": {
            y: lg["by_year"][y]["ceiling_p10_p50_p90"] for y in ("2027", "2028")},
        "chips_world_2027_gw_p50_p10_p90": ci["chip27"],
        "chips_world_2028_gw_p50_p10_p90": ci["chip28"],
        "share_of_runs_where_each_link_sets_the_2027_chip_level": ci["chip27_parts"]["share_binding"],
        "capacity_2028_gw_p10_p50_p90": ci["capacity_2028"]["ceiling_gw_p10_p50_p90"],
        "p_logic_tighter_than_substrates_2028": ci["capacity_2028"]["p_logic_tighter"],
        "who_sets_us_additions_model_weights": {y: bm["who_binds"]["weighted_70_30"][y] for y in ("2027", "2028")},
        "who_sets_us_additions_base": {y: bm["who_binds"]["base"][y] for y in ("2027", "2028")},
        "p_chips_bind_base": {y: b[y]["p_chips_bind"] for y in YEARS},
        "p_chips_bind_model_weights": {y: gr["weighted"][y] for y in YEARS},
        "p_chips_bind_reconciled": {y: rec["p_chips_bind"][y] for y in YEARS if y in rec["p_chips_bind"]},
        "us_power_switched_on_gw_p10_p50_p90": {y: b[y]["total_on"] for y in YEARS},
        "reconciled_chips_us_gw_p50": rec["weighted_p50_chip_us_gw"],
        "reconciled_chips_world_gw_p50": rec["weighted_p50_chip_global_gw"],
    }, pin


sens = load(root, "supply/logic_wafers/out/sensitivity.json")
sc = [c for c in sens["cases"] if c["case"].startswith(CASE)]
assert len(sc) == 1, [c["case"] for c in sens["cases"]]
sc = sc[0]
new = {"ceiling_2027": sc["ceiling_2027_gw_p10_p50_p90"], "ceiling_2028": sc["ceiling_2028_gw_p10_p50_p90"]}

with tempfile.TemporaryDirectory() as tmp:
    for d in ("model", "recon", "supply", "lib"):
        shutil.copytree(os.path.join(root, d), os.path.join(tmp, d), ignore=shutil.ignore_patterns("__pycache__"))
    p = os.path.join(tmp, "model/inputs/chip_inputs_v4.json")
    s = open(p, encoding="utf-8").read()
    i0 = s.index('"logic"')
    for key in ("ceiling_2027", "ceiling_2028"):      # the first match after the "logic" key is the logic block's
        m = re.search(r'"%s":\s*\[[^\]]*\]' % key, s[i0:])
        assert m, key
        s = s[:i0 + m.start()] + '"%s": %s' % (key, json.dumps(new[key])) + s[i0 + m.end():]
    q = json.loads(s)
    assert q["logic"]["ceiling_2027"] == new["ceiling_2027"] and q["logic"]["ceiling_2028"] == new["ceiling_2028"]
    open(p, "w", encoding="utf-8").write(s)
    for cmd in RUNS:
        subprocess.run([sys.executable, "-I"] + cmd, cwd=tmp, check=True, capture_output=True)
    case, pin_c = side(tmp)

base, pin_b = side(root)
# The case differs from the base only in the two logic ceilings; the power side is untouched.
pb, pc = json.loads(json.dumps(pin_b)), json.loads(json.dumps(pin_c))
for x in (pb, pc):
    del x["logic"]["ceiling_2027"], x["logic"]["ceiling_2028"]
assert pb == pc
assert base["us_power_switched_on_gw_p10_p50_p90"] == case["us_power_switched_on_gw_p10_p50_p90"]
for y in ("2027", "2028"):
    assert case["p_chips_bind_base"][y] <= base["p_chips_bind_base"][y]      # more wafers cannot make chips bind more
    for w in (base, case):
        t = sum(w["who_sets_us_additions_model_weights"][y].values())
        assert abs(t - 1) < 0.006, (y, t)

out = {"basis": "die_level_gap_run.py. Base = the stored model. Case = a temporary copy with the logic ceilings of "
                "the sensitivity case '%s', then chip_inputs_v4.py, gap_model_v4.py, build_recon.py and "
                "build_binding_map.py run once. Money, US share and labor were not run again. Not folded into "
                "the call." % sc["case"],
       "base": base, "case_main_2027_gpu_at_die_level": case}
json.dump(out, open(out_path, "w"), indent=1)

L = ["# The die-level conversion run through the model (WP134; one pass; not folded in)", "",
     "| Item | Base (stored) | Main 2027 GPU at die level |", "|---|---|---|"]
for y in ("2027", "2028"):
    L.append("| Logic ceiling %s, GW (P10, P50, P90) | %s | %s |" % (
        y, base["logic_ceiling_gw_p10_p50_p90"][y], case["logic_ceiling_gw_p10_p50_p90"][y]))
for y in ("2027", "2028"):
    L.append("| Logic ceiling %s in the chip model's draws, GW (P10, P50, P90) | %s | %s |" % (
        y, base["logic_ceiling_in_the_chip_model_draws_gw_p10_p50_p90"][y],
        case["logic_ceiling_in_the_chip_model_draws_gw_p10_p50_p90"][y]))
L.append("| World chips 2027, GW (P50, P10, P90) | %s | %s |" % (base["chips_world_2027_gw_p50_p10_p90"],
                                                               case["chips_world_2027_gw_p50_p10_p90"]))
L.append("| World chips 2028, GW (P50, P10, P90) | %s | %s |" % (base["chips_world_2028_gw_p50_p10_p90"],
                                                               case["chips_world_2028_gw_p50_p10_p90"]))
for y in ("2027", "2028"):
    wb, wc = base["who_sets_us_additions_model_weights"][y], case["who_sets_us_additions_model_weights"][y]
    for k in ("power", "money", "substrates", "logic", "purchases, HBM, CoWoS"):
        L.append("| Share of %s runs where %s sets US additions (model weights) | %s | %s |" % (y, k, wb[k], wc[k]))
for name, key in (("base view", "p_chips_bind_base"), ("model weights", "p_chips_bind_model_weights"),
                  ("reconciled", "p_chips_bind_reconciled")):
    for y in YEARS:
        if y in base[key] and base[key][y] != case[key][y]:
            L.append("| P(chips are the limit) %s, %s | %s | %s |" % (y, name, base[key][y], case[key][y]))
L.append("")
txt = "\n".join(L)
assert all(ord(c) < 128 for c in txt)
open(os.path.splitext(out_path)[0] + ".md", "w").write(txt)
print(txt)
