"""Code of the chart in the doc tab "Bottlenecks and rent" (rent pool by group; rent by link).

Usage (from ai-power-vs-chips/):  python3 -I docgen/gen_rent_chart.py <out_dir>
Writes <out_dir>/rent_chart.jsx (readable) and <out_dir>/rent_chart_oneline.txt
(one line, single quotes only: the form that the doc tool takes).
Also writes <out_dir>/rent_worlds_rows.txt: the data rows of the second chart on that tab
(the rent pool and each link in the four worlds), as one "data:[ ... ]" string.
WP76: both charts get the raw values (six decimals), so the chart code rounds each shown number once.
"""
import json, os, sys
from decimal import Decimal, ROUND_HALF_UP
import os as _os, sys as _sys  # noqa: E401  WP109: one rounding rule for every script
_sys.path.insert(0, _os.path.join(_os.path.dirname(_os.path.abspath(__file__)), "..", "lib"))
from hround import hq  # noqa: E402  (lib/hround.py: round half-up on a tie, as the doc does)
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))) + '/'
HERE = (sys.argv[1].rstrip('/') + '/') if len(sys.argv) > 1 else './'
R = json.load(open(ROOT + 'supply/rent/out/rent_balance_raw.json'))  # WP76: raw values, so each shown number is rounded once
def h(x, nd=0):
    return str(hq(Decimal(str(x)), Decimal(1).scaleb(-nd)))
def cm(x):
    return "{:,}".format(int(h(x, 0)))
def r6(x):
    """A raw value for the chart code (six decimals). JavaScript's toFixed rounds it once; no value may sit on a tie."""
    v = float(x)
    for k in (1, 10):
        assert abs((v * k) % 1 - 0.5) > 1e-6, ('tie for toFixed', v)
    t = ('%.6f' % v).rstrip('0')
    return t + '0' if t.endswith('.') else t
pool = R['pool']; g = pool['by_group_p50_b']
rows = []
for y in ('2026', '2027', '2028', '2029', '2030'):
    t = pool['total_b'][y]
    rows.append("{panel:'pool', slug:'y%s', year:%s, mem:%s, nv:%s, fc:%s, oc:%s, pw:%s, p10:%s, p50:%s, p90:%s}" % (
        y, y, r6(g['memory'][y]), r6(g['merchant_gpu'][y]), r6(g['foundry_custom'][y]), r6(g['other_chip'][y]), r6(g['power_side'][y]), h(t[0]), h(t[1]), h(t[2])))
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
        o['id'], nm, grp[o['group']], st, r6(n[0]), r6(n[1]), r6(n[2]), r6(p['2027'][1]), r6(p['2028'][1]), r6(p['2030'][0]), r6(p['2030'][1]), r6(p['2030'][2]), r6(o['rent_now_in_ai_bill_b'][1])))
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

# ---- the second chart on the tab: the rent pool and each link in the four worlds (WP76: from this script, raw values) ----
WD, BL = R['worlds']['worlds'], R['worlds']['by_link']
WL = [('caps_arrives', 'Money caps chips', 'power arrives', 0), ('ample_arrives', 'Money is ample', 'power arrives', 1),
      ('caps_slow', 'Money caps chips', 'power is slow', 2), ('ample_slow', 'Money is ample', 'power is slow', 3)]
WT = {'caps_arrives': 36, 'ample_arrives': 29, 'caps_slow': 19, 'ample_slow': 16}   # recon weights in %, as shown in the chart
G5 = [('mem', 'memory'), ('nv', 'merchant_gpu'), ('fc', 'foundry_custom'), ('oc', 'other_chip'), ('pw', 'power_side')]
wrows = []
for w, l1, l2, row in WL:
    for y in ('2028', '2030'):
        pb = WD[w]['pool_b'][y]
        wrows.append("{panel:'pool', slug:'%s-%s', w:'%s', l1:'%s', l2:'%s', wt:%d, row:%d, year:%s, %s, p10:%s, p50:%s, p90:%s}" % (
            w, y, w, l1, l2, WT[w], row, y, ', '.join('%s:%s' % (k, r6(WD[w]['group_p50_b'][gk][y])) for k, gk in G5), r6(pb[0]), r6(pb[1]), r6(pb[2])))
LK = [('memory_dram', 'Standard DRAM', 'mem'), ('memory_nand', 'NAND flash', 'mem'), ('memory_hbm', 'HBM', 'mem'), ('nvidia', 'Nvidia', 'nv'),
      ('custom_asic', 'Custom-chip partners', 'fc'), ('tsmc', 'TSMC (logic, CoWoS)', 'fc'), ('optics', 'Optical modules', 'oc'),
      ('shells', 'Data-center developers', 'pw'), ('turbines', 'Gas turbines, engines', 'pw'), ('labor_contractors', 'Site labor', 'pw'),
      ('generation_owners', 'Existing plant owners', 'pw'), ('cooling_electrical', 'Cooling, electrical gear', 'pw'), ('transformers', 'Transformers, HV gear', 'pw')]
for i, (lid, lab, gk) in enumerate(LK):
    parts = []
    for y, sfx in (('2028', '28'), ('2030', '30')):
        b = BL[lid][y]; bw = b['by_world_p50_b']
        parts += ['a%s:%s' % (sfx, r6(bw['caps_arrives'])), 'b%s:%s' % (sfx, r6(bw['ample_arrives'])), 'c%s:%s' % (sfx, r6(bw['caps_slow'])),
                  'd%s:%s' % (sfx, r6(bw['ample_slow'])), 'base%s:%s' % (sfx, r6(b['base_p50_b'])), 'lo%s:%s' % (sfx, r6(b['min_b'])), 'hi%s:%s' % (sfx, r6(b['max_b']))]
    parts.append('wt30:%s' % r6(BL[lid]['2030']['weighted_b']))
    wrows.append("{panel:'link', slug:'%s', label:'%s', grp:'%s', row:%d, %s}" % (lid, lab, gk, i, ', '.join(parts)))
for y in ('2028', '2030'):
    m, b = R['worlds']['pool_reconciled_b'][y], R['worlds']['pool_base_b'][y]
    wrows.append("{panel:'ref', slug:'mix-%s', year:%s, p10:%s, p50:%s, p90:%s, b10:%s, b50:%s, b90:%s}" % (y, y, r6(m[0]), r6(m[1]), r6(m[2]), r6(b[0]), r6(b[1]), r6(b[2])))
open(HERE + 'rent_worlds_rows.txt', 'w', encoding='utf-8').write('data:[ ' + ', '.join(wrows) + ' ]')
print(len(jsx), len(one)); print(data[:900]); print('mem ai share', mem_ai, mem, mem_ai / mem, 'chips share', chips / t26[1])
