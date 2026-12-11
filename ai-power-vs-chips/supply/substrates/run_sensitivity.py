"""WS4 sensitivity: how the 2027 chip level moves with the substrate inputs.

Runs model/chip_inputs_v4.py once per case, each with one change to the
'substrate' block of model/inputs/chip_inputs_v4.json, and writes a table.

Run from ai-power-vs-chips/:
    python3 -I supply/substrates/run_sensitivity.py
Output: supply/substrates/out/sensitivity.json and sensitivity.txt
"""
import copy
import json
import os
import subprocess
import sys
import tempfile

INPUTS = 'model/inputs/chip_inputs_v4.json'
PLAN = 'supply/accelerators/out/plan_2027.json'
HBM = 'supply/hbm/out/hbm_balance.json'
OUT_DIR = 'supply/substrates/out'

CASES = {
    'base': {},
    'sap_high (1.55,1.90,2.25)': {'sap_growth_2027': [1.55, 1.90, 2.25]},
    'sap_low (1.30,1.60,1.90)': {'sap_growth_2027': [1.30, 1.60, 1.90]},
    'tglass_high (1.5,1.9,2.3)': {'tglass_growth_2027': [1.50, 1.90, 2.30]},
    'tglass_low (1.2,1.5,1.85)': {'tglass_growth_2027': [1.20, 1.50, 1.85]},
    'load_flat (0.95,1.0,1.1)': {'load_per_gw_2027': [0.95, 1.00, 1.10]},
    'load_heavy (1.1,1.2,1.3)': {'load_per_gw_2027': [1.10, 1.20, 1.30]},
    'rho_0.8': {'rho_with_plan': 0.8},
    'rho_0': {'rho_with_plan': 0.0},
    'no_slack_2026': {'slack_2026': [1.0, 1.0, 1.0001]},
    'both_supply_high': {'sap_growth_2027': [1.55, 1.90, 2.25],
                         'tglass_growth_2027': [1.50, 1.90, 2.30]},
}


def main():
    base = json.load(open(INPUTS))
    os.makedirs(OUT_DIR, exist_ok=True)
    rows = []
    with tempfile.TemporaryDirectory() as tmp:
        for name, change in CASES.items():
            d = copy.deepcopy(base)
            d['substrate'].update(change)
            ip = os.path.join(tmp, 'in.json')
            op = os.path.join(tmp, 'out.json')
            json.dump(d, open(ip, 'w'))
            subprocess.run([sys.executable, '-I', 'model/chip_inputs_v4.py', PLAN, HBM, ip, op],
                           check=True, capture_output=True)
            o = json.load(open(op))
            c = o['chip27_parts']
            rows.append({
                'case': name,
                'change': change,
                'substrate_ceiling_gw_p10_p50_p90': c['substrate_ceiling_gw_p10_p50_p90'],
                'chip27_p50_p10_p90': o['chip27'],
                'p_substrate_below_purchases': c['p_substrate_below_purchases'],
                'share_substrates_bind': c['share_binding']['substrates'],
            })
    json.dump({'basis': 'model/chip_inputs_v4.py, one change per case to the substrate block',
               'cases': rows}, open(os.path.join(OUT_DIR, 'sensitivity.json'), 'w'), indent=1)
    lines = [f"{'case':<28}{'sub cap p10/p50/p90':<26}{'chip27 p50 (p10-p90)':<24}"
             f"{'P(sub<purch)':<14}share sub binds"]
    for r in rows:
        ch = r['chip27_p50_p10_p90']
        lines.append(f"{r['case']:<28}{str(r['substrate_ceiling_gw_p10_p50_p90']):<26}"
                     f"{f'{ch[0]} ({ch[1]}-{ch[2]})':<24}{r['p_substrate_below_purchases']:<14}"
                     f"{r['share_substrates_bind']}")
    open(os.path.join(OUT_DIR, 'sensitivity.txt'), 'w').write('\n'.join(lines) + '\n')
    print('\n'.join(lines))


if __name__ == '__main__':
    main()
