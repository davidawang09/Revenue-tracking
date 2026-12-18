"""Code of the chart in the doc tab "Bottlenecks and rent" (rent pool by group; rent by link).

Usage (from ai-power-vs-chips/):  python3 -I docgen/gen_rent_chart.py <out_dir>
Writes <out_dir>/rent_chart.jsx (readable) and <out_dir>/rent_chart_oneline.txt
(one line, single quotes only: the form that the doc tool takes).
"""
import json, os, sys
from decimal import Decimal, ROUND_HALF_UP
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))) + '/'
HERE = (sys.argv[1].rstrip('/') + '/') if len(sys.argv) > 1 else './'
R = json.load(open(ROOT + 'supply/rent/out/rent_balance.json'))
def h(x, nd=0):
    return str(Decimal(str(x)).quantize(Decimal(1).scaleb(-nd), rounding=ROUND_HALF_UP))
def cm(x):
    return "{:,}".format(int(h(x, 0)))
pool = R['pool']; g = pool['by_group_p50_b']
rows = []
for y in ('2026', '2027', '2028', '2029', '2030'):
    t = pool['total_b'][y]
    rows.append("{panel:'pool', slug:'y%s', year:%s, mem:%s, nv:%s, fc:%s, oc:%s, pw:%s, p10:%s, p50:%s, p90:%s}" % (
        y, y, h(g['memory'][y], 1), h(g['merchant_gpu'][y], 1), h(g['foundry_custom'][y], 1), h(g['other_chip'][y], 1), h(g['power_side'][y], 1), h(t[0]), h(t[1]), h(t[2])))
short = {
 'memory_dram': ('Standard DRAM (DDR5, LPDDR)', '2027 short → surplus 2028–30'),
 'memory_nand': ('NAND flash and SSDs', 'surplus from 2027'),
 'memory_hbm': ('HBM (SK hynix, Samsung, Micron)', '2027 contracted; surplus from 2028'),
 'nvidia': ('Merchant accelerators (Nvidia)', '2027 tight → 2028 loose'),
 'tsmc': ('Logic and CoWoS (TSMC)', '2027 binds → 2028 tight'),
 'custom_asic': ('Custom-chip partners (Broadcom)', 'tight; grows with volume'),
 'generation_owners': ('Owners of existing power plants', 'capped to mid-2030'),
 'labor_contractors': ('Site labor and contractors', 'tight → loose in 2029'),
 'optics': ('Optical modules and lasers', 'loose from 2027'),
 'turbines': ('Gas turbines and engines', 'order book: 5–6 years'),
 'transformers': ('Transformers and HV gear', 'tight → loose in 2030'),
 'cooling_electrical': ('Cooling and electrical gear', 'tight → loose in 2029'),
 'shells': ('Data-center developers', 'leases; loose from 2028'),
 'substrates': ('Substrates and T-glass', '2027 tight → 2028 loose'),
 'racks': ('Rack assembly (ODMs)', 'loose; no excess margin'),
}
grp = {'memory': 'mem', 'merchant_gpu': 'nv', 'foundry_custom': 'fc', 'other_chip': 'oc', 'power_side': 'pw'}
L = sorted(R['rent_links'], key=lambda o: -o['rent_now_b'][1])
for o in L:
    n = o['rent_now_b']; p = o['rent_path_b']
    nm, st = short[o['id']]
    rows.append("{panel:'link', slug:'%s', label:'%s', grp:'%s', state:'%s', n10:%s, n50:%s, n90:%s, y27:%s, y28:%s, e10:%s, e50:%s, e90:%s, ai:%s}" % (
        o['id'], nm, grp[o['group']], st, h(n[0], 1), h(n[1], 1), h(n[2], 1), h(p['2027'][1], 1), h(p['2028'][1], 1), h(p['2030'][0], 1), h(p['2030'][1], 1), h(p['2030'][2], 1), h(o['rent_now_in_ai_bill_b'][1], 1)))
data = ',\n'.join(rows)
t26 = pool['total_b']['2026']; t30 = pool['total_b']['2030']
chips = pool['by_side_b']['chips']['2026'][1]
mem_ai = sum(o['rent_now_in_ai_bill_b'][1] for o in R['rent_links'] if o['group'] == 'memory')
mem = g['memory']['2026']
jsx = open(ROOT + 'docgen/static/rent_chart_tmpl.jsx', encoding='utf-8').read().replace('__DATA__', data)
jsx = jsx.replace('__HEADA__', 'Rent pool by group: about $%sB a year now, %s%% of it on the chip side' % (cm(t26[1]), h(100 * chips / t26[1])))
jsx = jsx.replace('__NOTEA__', 'Numbers beside each bar, from the base up: memory, Nvidia, foundry and custom, power side. 2030 pool range: $%s–%sB.' % (cm(t30[0]), cm(t30[2])))
jsx = jsx.replace('__NOTE1__', 'Hollow dot = now; tick = 2028; filled dot = 2030. Hover a row for ranges. About %s%% of the memory rent is inside the AI bill.' % h(100 * mem_ai / mem))
jsx = jsx.replace('__NOTE2__', 'Scripts: supply/rent/build_rent.py, supply/dram/build_dram.py · 100,000 draws · %s%% of the 2026 pool is from reported numbers.' % h(100 * R['checks']['measured_share_of_pool_now']))
assert '__' not in jsx.replace('__DATA__', ''), [m for m in __import__('re').findall(r'__\w+__', jsx)]
open(HERE + 'rent_chart.jsx', 'w', encoding='utf-8').write(jsx)
one = ' '.join(l.strip() for l in jsx.split('\n') if l.strip())
assert '"' not in one, 'double quote in code'
open(HERE + 'rent_chart_oneline.txt', 'w', encoding='utf-8').write(one)
print(len(jsx), len(one)); print(data[:900]); print('mem ai share', mem_ai, mem, mem_ai / mem, 'chips share', chips / t26[1])
