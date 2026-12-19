"""Stale-value scan: numbers in a doc export that match an output value of an
earlier commit but not the value now.

Usage (from ai-power-vs-chips/):
    python3 -I docgen/stale_scan.py <base_commit> <export.md> <max_line> <output.json> [<output.json> ...]

For each output file, the script reads the file at <base_commit> (git show)
and now. For each numeric leaf whose value changed, it renders the old value
the ways the doc writes numbers (one and two decimals; thousands with commas
from 100; shares as "x%" and "x.x%") and keeps the renderings with three or
more digits that differ from the new value's renderings. It then searches the
first <max_line> lines of the export (the current-state part of a tab: stop
before the dated change logs). A hit is skipped when "was" opens its
parentheses, "before" comes just before it, or it is the first number of
"from X to Y", because those notes give old values on purpose.

Environment:
    PATHRE   regex on "file + leaf path"; keeps only those leaves (optional).

The result is a list of candidates for a hand check, not a verdict: most hits
are other values that round to the same figure. WP66 (2026-12-19) used it on
all five tabs and the summary report with base cfe02b5 (WP17).
"""
import json
import os
import re
import subprocess
import sys


def leaves(o, path=''):
    if isinstance(o, dict):
        for k, v in o.items():
            yield from leaves(v, path + '/' + str(k))
    elif isinstance(o, list):
        for i, v in enumerate(o):
            yield from leaves(v, path + '[%d]' % i)
    elif isinstance(o, (int, float)) and not isinstance(o, bool):
        yield path, float(o)


def renders(v):
    out = set()
    a = abs(v)
    if a >= 1:
        out.add('%.1f' % v)
        out.add('%.2f' % v)
        if a >= 100:
            out.add('{:,.0f}'.format(v))
    if 0 < a <= 1:
        out.add('%.1f%%' % (v * 100))
        if a >= 0.1:
            out.add('%.0f%%' % (v * 100))
    return {r for r in out if sum(c.isdigit() for c in r) >= 3}


def main():
    if len(sys.argv) < 5:
        sys.exit(__doc__)
    base, export, max_line = sys.argv[1], sys.argv[2], int(sys.argv[3])
    files = sys.argv[4:]
    rx = re.compile(os.environ['PATHRE']) if os.environ.get('PATHRE') else None
    stale = {}
    for f in files:
        old_txt = subprocess.run(['git', 'show', '%s:./%s' % (base, f)], capture_output=True, text=True)
        if old_txt.returncode != 0:
            print('skip (not in %s): %s' % (base, f))
            continue
        old = dict(leaves(json.loads(old_txt.stdout)))
        with open(f) as fh:
            new = dict(leaves(json.load(fh)))
        for p, ov in old.items():
            if p not in new or abs(new[p] - ov) <= 1e-9:
                continue
            if rx and not rx.search(f + p):
                continue
            for r in renders(ov) - renders(new[p]):
                stale.setdefault(r, []).append((f, p, ov, new[p]))
    with open(export) as fh:
        text = '\n'.join(fh.read().split('\n')[:max_line])
    hits = 0
    for r, src in sorted(stale.items()):
        pat = re.escape(r).replace('%', r'\s?%')
        for m in re.finditer(r'(?<![\d.,])' + pat + r'(?![\d])', text):
            pre = text[max(0, m.start() - 60):m.start()]
            if re.search(r'\bwas\b[^()]*$', pre) or re.search(r'before[^()]*$', pre[-25:]):
                continue
            if re.search(r'\bfrom\s+\$?$', pre[-8:]) and re.match(r'\S*\s+to\b', text[m.end():m.end() + 12]):
                continue
            hits += 1
            line_no = text.count('\n', 0, m.start()) + 1
            ctx = text[max(0, m.start() - 140):m.end() + 80].replace('\n', ' / ')
            f, p, ov, nv = src[0]
            print('L%d [%s] from %d leaf(s), e.g. %s%s: %s -> %s' % (line_no, r, len(src), f, p, ov, nv))
            print('    ...' + ctx + '...')
    print('stale renderings %d, hits %d' % (len(stale), hits))


if __name__ == '__main__':
    main()
