"""Check the Decision page table "The call in numbers" against the output files.

Usage (from ai-power-vs-chips/):
    python3 -I docgen/check_call_table.py . <main-tab export .md>

The export is the markdown export of the main tab (Claude Docs export). The
script prints one line per row, OK or BAD, and exits 1 if any row is BAD.
Rounding is half-up; a share on a rounding edge (for example 0.645) is shown
with one decimal (64.5%), as in the rest of the doc.
"""
import json
import sys
from decimal import Decimal, ROUND_HALF_UP

YEARS = ['2026', '2027', '2028', '2029', '2030']
DASH = '\u2014'
MINUS = '\u2212'


def half_up(x, places):
    q = Decimal(1).scaleb(-places)
    return Decimal(str(x)).quantize(q, rounding=ROUND_HALF_UP)


def gw(x):
    s = str(half_up(x, 1))
    return s.replace('-', MINUS)


def gw_edge(x):
    """One decimal, or two when the value sits on a rounding edge (19.65)."""
    hundredths = half_up(x, 2)
    if (hundredths * 100) % 10 == 5:
        return str(hundredths).replace('-', MINUS)
    return gw(x)


def pct(p):
    tenths = half_up(p * 100, 1)
    if tenths % 1 == Decimal('0.5'):
        return '%s%%' % tenths
    return '%d%%' % int(half_up(p * 100, 0))


def main(root, md):
    r = json.load(open(root + '/model/results/gap_results_v4.json'))
    rc = json.load(open(root + '/recon/out/recon.json'))
    ab = json.load(open(root + '/sites/out/arrival_base_rates.json'))
    base = {str(b['year']): b for b in r['base']}
    cases = {c['id']: c for c in ab['cases']}
    mid, low, high, bt = cases['mid'], cases['low'], cases['high'], cases['backtest']
    be = ab['break_even']
    rbe = rc['breakeven_power']['our_chips']

    def on_time(y):
        return '%s (%s\u2013%s; %s)' % (gw(mid['power_gw'][y]), gw(low['power_gw'][y]),
                                       gw(high['power_gw'][y]), gw_edge(bt['power_gw'][y]))

    exp = {
        'Chips that can fill US sites': [gw(base[y]['chip_us'][1]) for y in YEARS],
        'Power switched on (grid plus on-site load)': [gw(base[y]['total_on'][1]) for y in YEARS],
        'Usable power for AI chips': [gw(base[y]['power_ai'][1]) for y in YEARS],
        'Gap: chips minus usable power': [gw(base[y]['gap'][1]) for y in YEARS],
        'Chips are the limit: base model': [pct(base[y]['p_chips_bind']) for y in YEARS],
        'Chips are the limit: the model\u2019s own weights (70% base, 30% government pace)':
            [pct(r['weighted'][y]) for y in YEARS],
        'Chips are the limit: outside views weighted in':
            [pct(rc['blends']['reconciled']['p_chips_bind'][y]) for y in YEARS],
        'Power switched on at on-time base rates (low\u2013high case; back-test)':
            [DASH, on_time('2027'), on_time('2028'), DASH, DASH],
        'Chips are the limit at on-time base rates (back-test), reconciled chip mix':
            [DASH] + ['%s (%s)' % (pct(mid[y]['p_year']['blend']), pct(bt[y]['p_year']['blend']))
                      for y in ('2027', '2028')] + [DASH, DASH],
        'Break-even power switched on: simple; chips the limit in half of runs':
            [DASH, '%s; %s' % (gw(be['2027']['power_switched_on_gw']), gw(rbe['2027']['total_on_gw'])),
             '%s; %s' % (gw(be['2028']['power_switched_on_gw']), gw(rbe['2028']['total_on_gw'])), DASH, DASH],
    }

    rows = {}
    for line in open(md, encoding='utf-8').read().split('\n'):
        if line.startswith('| ') and line.rstrip().endswith('|'):
            cells = [c.strip() for c in line.strip().strip('|').split('|')]
            rows.setdefault(cells[0], cells[1:])

    bad = 0
    for label, want in exp.items():
        got = rows.get(label)
        ok = got == want
        bad += 0 if ok else 1
        print('OK ' if ok else 'BAD', label)
        if not ok:
            print('    doc:', got)
            print('    out:', want)
    print('bad', bad)
    return 1 if bad else 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1], sys.argv[2]))
