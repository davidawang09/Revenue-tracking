"""WS4b sensitivity: how the 2027 and 2028 N3/N2 logic ceilings move with one input at a time.

Runs supply/logic_wafers/build_logic.py once per case with an overrides file and writes a table.
Run from ai-power-vs-chips/:
    python3 -I supply/logic_wafers/run_sensitivity.py
Output: supply/logic_wafers/out/sensitivity.json and sensitivity.txt
"""
import copy
import json
import os
import subprocess
import sys
import tempfile
import os as _os, sys as _sys  # noqa: E401  WP109: one rounding rule for every script
_sys.path.insert(0, _os.path.join(_os.path.dirname(_os.path.abspath(__file__)), "..", "..", "lib"))
from hround import hround  # noqa: E402  (lib/hround.py: round half-up on a tie, as the doc does)

INPUTS = 'supply/logic_wafers/inputs/logic_inputs.json'
PLANS = 'supply/accelerators/inputs/plans_2027.json'
EPOCH = 'supply/accelerators/out/epoch_rollup.json'
OUT_DIR = 'supply/logic_wafers/out'
BASE = json.load(open(INPUTS))


def with_entry(block, key, rng):
    b = copy.deepcopy(BASE[block])
    b[key]['range'] = rng
    return {block: b}


def scaled(block, f):
    b = copy.deepcopy(BASE[block])
    for k, v in b.items():
        if not k.startswith('_'):
            v['range'] = [hround(x * f, 4) for x in v['range']]
    return {block: b}


def merge(*ds):
    out = {}
    for d in ds:
        for k, v in d.items():
            if k in out:
                for kk, vv in v.items():
                    out[k][kk] = vv
            else:
                out[k] = v
    return out


CASES = {
    'base': {},
    'no calibration (all 2026 excess is banked dies)': {'calibration_weight': {'range': [0, 0, 0]}},
    'full calibration (all 2026 excess is real need)': {'calibration_weight': {'range': [1, 1, 1]},
                                                        'die_bank_carry': {'range': [0, 0, 0]}},
    'no die bank carried into 2027': {'die_bank_carry': {'range': [0, 0, 0]}},
    'no yield gain in 2027': {'yield_gain_2027': {'range': [1, 1, 1]}},
    'no Blackwell valve': {'blackwell_valve_gw': {'range': [0, 0, 0]}},
    'lag 3 months': {'lag_months': {'range': [3, 3, 3]}},
    'lag 6 months': {'lag_months': {'range': [6, 6, 6]}},
    'AI share of N3 2027 = 80%': with_entry('ai_share_n3_midyear', '2027', [0.79, 0.80, 0.81]),
    'AI share of N3 2027 = 90%': with_entry('ai_share_n3_midyear', '2027', [0.89, 0.90, 0.91]),
    'N3 slow (195k mid-27, 205k end-27)': merge(with_entry('n3_kwpm_anchors', '2027-06', [190, 195, 200]),
                                                with_entry('n3_kwpm_anchors', '2027-12', [198, 205, 212])),
    'N3 fast (215k mid-27, 245k end-27)': merge(with_entry('n3_kwpm_anchors', '2027-06', [210, 215, 220]),
                                                with_entry('n3_kwpm_anchors', '2027-12', [235, 245, 255])),
    'Rubin 10 per wafer (closer to die physics)': with_entry('packages_per_logic_wafer', 'R200', [8.5, 10, 11.5]),
    'all packages per wafer x1.5': scaled('packages_per_logic_wafer', 1.5),
    'main N3 GPU at die-level 13.3 per wafer': with_entry('packages_per_logic_wafer', 'R200', [8.2, 13.3, 17.9]),
    'all packages per wafer x2 (die-level ratio)': scaled('packages_per_logic_wafer', 2.0),
    'Rubin Ultra 4-die (3.2 per wafer)': with_entry('packages_per_logic_wafer', 'VR300 (Rubin Ultra)', [3.0, 3.2, 3.4]),
    'system silicon x1.5': scaled('attach_n3_wafers_per_package', 1.5),
    'system silicon x0.5': scaled('attach_n3_wafers_per_package', 0.5),
    'Trainium4 all on N3': {'trainium4_on_n2_prob': 0.0},
    'Trainium4 all on N2': {'trainium4_on_n2_prob': 1.0},
    'AI share of N2 2028 = 35%': with_entry('ai_share_n2_midyear', '2028', [0.33, 0.35, 0.37]),
    'kW per wafer flat in 2028': {'kw_per_wafer_growth_2028': {'range': [0.98, 1.0, 1.02]}},
}


def main():
    rows = []
    with tempfile.TemporaryDirectory() as tmp:
        for name, ov in CASES.items():
            op = os.path.join(tmp, 'ov.json')
            out = os.path.join(tmp, 'out.json')
            json.dump(ov, open(op, 'w'))
            subprocess.run([sys.executable, '-I', 'supply/logic_wafers/build_logic.py', INPUTS, PLANS, EPOCH, out, op],
                           check=True, capture_output=True)
            o = json.load(open(out))
            rows.append({'case': name, 'overrides': ov,
                         'ceiling_2027_gw_p10_p50_p90': o['ceiling_2027_gw_p10_p50_p90'],
                         'p_below_plan': o['p_ceiling_2027_below_plan'],
                         'n3_supply_over_need_p50': o['plan_2027']['n3_supply_over_need_p10_p50_p90'][1],
                         'ceiling_2028_gw_p10_p50_p90': o['ceiling_2028_gw_p10_p50_p90']})
    os.makedirs(OUT_DIR, exist_ok=True)
    json.dump({'basis': 'build_logic.py, one change per case', 'cases': rows},
              open(os.path.join(OUT_DIR, 'sensitivity.json'), 'w'), indent=1)
    lines = [f"{'case':<50}{'2027 ceiling p10/p50/p90':<26}{'P(<plan)':<10}{'N3 sup/need':<13}2028 ceiling p10/p50/p90"]
    for r in rows:
        lines.append(f"{r['case']:<50}{str(r['ceiling_2027_gw_p10_p50_p90']):<26}{r['p_below_plan']:<10}"
                     f"{r['n3_supply_over_need_p50']:<13}{r['ceiling_2028_gw_p10_p50_p90']}")
    open(os.path.join(OUT_DIR, 'sensitivity.txt'), 'w').write('\n'.join(lines) + '\n')
    print('\n'.join(lines))


if __name__ == '__main__':
    main()
