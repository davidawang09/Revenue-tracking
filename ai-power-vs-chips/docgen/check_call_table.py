"""Check the Decision page table "The call in numbers" against the output files.

Usage (from ai-power-vs-chips/):
    python3 -I docgen/check_call_table.py . <main-tab export .md>

The export is the markdown export of the main tab (Claude Docs export). The
script prints one line per row, OK or BAD, and exits 1 if any row is BAD.
Rounding is half-up; a share on a rounding edge (for example 0.645) is shown
with one decimal (64.5%), as in the rest of the doc.

WP80: it also checks the lines at the top of the Decision page that repeat
or derive output values (the odds with outside views weighted in, the
on-time base rates and the back-test, the chip side's share of the 2028 rent
pool, and the line for equity from the book check). These are phrases, read
only in the current-state text (before the first dated change log): a
stale share that no output stores is found here, not by stale_scan.py.
"""
import json
import sys
from decimal import Decimal, ROUND_HALF_UP
import os as _os, sys as _sys  # noqa: E401  WP109: one rounding rule for every script
_sys.path.insert(0, _os.path.join(_os.path.dirname(_os.path.abspath(__file__)), "..", "lib"))
from hround import hq  # noqa: E402  (lib/hround.py: round half-up on a tie, as the doc does)

YEARS = ['2026', '2027', '2028', '2029', '2030']
DASH = '\u2014'
MINUS = '\u2212'


def half_up(x, places):
    q = Decimal(1).scaleb(-places)
    return hq(Decimal(str(x)), q)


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


def span_pct(vals):
    """A span of whole percents, half-up, as the summary report writes it (94\u201396%)."""
    lo, hi = int(half_up(min(vals) * 100, 0)), int(half_up(max(vals) * 100, 0))
    return '%d%%' % lo if lo == hi else '%d\u2013%d%%' % (lo, hi)


def and_list(xs):
    return xs[0] if len(xs) == 1 else ', '.join(xs[:-1]) + ' and ' + xs[-1]


def top_box(root, r, rc, mid, bt, be, rbe):
    """The phrases at the top of the Decision page, as they must read now (label -> expected text)."""
    rec = rc['blends']['reconciled']['p_chips_bind']
    rb = json.load(open(root + '/supply/rent/out/rent_balance.json'))
    bk = json.load(open(root + '/supply/power_street/out/book_check.json'))
    worlds = rb['worlds']['worlds']
    assert len(worlds) == 4
    share = [Decimal(str(w['by_side_p50_b']['chips']['2028'])) / Decimal(str(w['pool_b']['2028'][1]))
             for w in worlds.values()]
    rows = bk['display']['rows']
    words = {1: 'one', 2: 'two', 3: 'three', 4: 'four', 5: 'five', 6: 'six', 7: 'seven', 8: 'eight', 9: 'nine'}
    name = {x['id']: x['name'] for x in rows}
    grp = {g: [name[i] for i in bk['groups'][g]['names']] for g in ('clears', 'only_if_rent_lasts', 'does_not_clear')}
    holds = [x['name'] for x in rows if x['band_holds']]
    stale = sum(1 for x in rows if x['price_stale'])
    days = sorted(int(x['price_date'][8:10]) for x in rows)
    hb = ['%.2f' % h for h in bk['hurdle_band']['hurdles']]
    assert hb == ['0.08', '0.09', '0.10', '0.11', '0.12'] and bk['hurdle'] == 0.10
    assert all(x['price_date'][:8] == '2026-12-' for x in rows) and 0 < len(holds) < 10 and 0 <= stale < 10
    # WP150: one wording for each state of the price dates, the same three as in the report's generator. Before, the
    # check knew only the third (a span of dates with some old prices) and stopped on a book with no old price.
    if days[0] == days[-1]:
        assert stale == 0
        px_t = 'The prices are the closes of %d December 2026, read from search text' % days[0]
    elif stale == 0:
        px_t = 'The prices are from %d to %d December 2026; none is more than seven days old' % (days[0], days[-1])
    else:
        px_t = ('The prices are from %d to %d December 2026, and %s are more than seven days old'
                % (days[0], days[-1], words[stale]))
    return {
        'Top: outside forecasts weighted in':
            'chips are the limit in %s of cases in 2027, %s in 2028 and %s in 2030 \\[E\\] (the model alone: %s, %s and %s)'
            % (pct(rec['2027']), pct(rec['2028']), pct(rec['2030']),
               pct(r['weighted']['2027']), pct(r['weighted']['2028']), pct(r['weighted']['2030'])),
        'Top: on-time base rates, 2027 power': '2027 power is %s GW' % gw(mid['power_gw']['2027']),
        'Top: on-time base rates, break-evens':
            'below the 2027 break-even of %s GW (the power at which usable power just meets the median chips; at %s GW chips '
            'are the limit in half of the model\u2019s runs)' % (gw(be['2027']['power_switched_on_gw']), gw(rbe['2027']['total_on_gw'])),
        'Top: on-time base rates, odds':
            'Chips are then the limit in %s of cases in 2027, and still in %s in 2028'
            % (pct(mid['2027']['p_year']['blend']), pct(mid['2028']['p_year']['blend'])),
        'Top: back-test':
            '2027 power is then %s GW (was 19.7 GW), and chips are the limit in %s of cases'
            % (gw_edge(bt['power_gw']['2027']), pct(bt['2027']['p_year']['blend'])),
        'Top: chip side\u2019s share of the 2028 rent pool':
            'it earns %s of the 2028 rent pool in each of the four worlds below' % span_pct(share),
        'Top: the line for equity (book check)':
            '**For equity, on our map** \\[I\\]: at a 10%% hurdle, %s clear with no rent after our path; %s clear only if the rent '
            'lasts; %s miss even with the rent kept. Only %s keep their group at every hurdle from 8%% to 12%% a year, so for the '
            'other %s the group says as much about the hurdle as about the stock. %s'
            % (and_list(grp['clears']), and_list(grp['only_if_rent_lasts']), and_list(grp['does_not_clear']), and_list(holds),
               words[len(rows) - len(holds)], px_t),
    }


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

    text = open(md, encoding='utf-8').read()
    rows = {}
    for line in text.split('\n'):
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

    cut = text.find('\n## What changed on ')                 # the dated change logs keep old values on purpose
    current = text if cut < 0 else text[:cut]
    for label, want in top_box(root, r, rc, mid, bt, be, rbe).items():
        ok = current.count(want) == 1
        bad += 0 if ok else 1
        print('OK ' if ok else 'BAD', label)
        if not ok:
            print('    want:', want)
    print('bad', bad)
    return 1 if bad else 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1], sys.argv[2]))
