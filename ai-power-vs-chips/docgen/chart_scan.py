"""Chart scan: the charts whose data files changed since the last chart audit,
and the numbers in a chart that match an old value of those files (WP103).

Usage (from ai-power-vs-chips/):
    python3 -I docgen/chart_scan.py <base_commit|auto> docgen/charts_manifest.json <out.json> [<code_dir>]

The manifest lists each chart in the doc (tab, widget id, embed id, title)
with the repo files its data come from and the workstream that last checked
it ("checked", e.g. "WP103"). For each chart the script compares each source
file at the base (git show) with the file now. With "auto" the base of each
chart is the newest commit whose message starts with its "checked" label and
a colon (one base for all charts can miss a chart that was stale before that
base). A JSON source that changed is listed with the count of numeric leaves
that changed; another file is listed as changed when its text differs.

With <code_dir> (one file per chart, named <widget>.jsx, holding the widget
code as the doc's widget read returns it) the script also lists each number in
the chart's code that equals an old value of a changed leaf at the number's own
decimals (or the old value x 100, for shares), rounded half-up, but not the
value now. It reads numbers from "key:number" pairs (layout keys such as x, y,
r and fontSize are skipped) and from numbers with two or more digits inside
quoted text. A chart with no code file in <code_dir> is listed with its
changed sources only.

The result is a list for a hand check, not a verdict: most hits are other
values that round the same. The scan finds old numbers only. A stale as-of
date, a model version in a label, or a label that no longer fits the data
needs a read of the chart, and the caption sits in the doc, not in the code.
A chart whose manifest entry misses a source is not flagged at all, so keep
each chart's list right when the chart changes.
"""
import json
import os
import re
import subprocess
import sys
from decimal import Decimal, ROUND_HALF_UP

SKIP_KEYS = {'x', 'y', 'x0', 'x1', 'x2', 'y0', 'y1', 'y2', 'w', 'h', 'width', 'height', 'r', 'rx', 'ry', 'cx',
             'cy', 'dx', 'dy', 'fontSize', 'fontWeight', 'opacity', 'o', 'strokeWidth', 'top', 'left', 'right',
             'bottom', 'pad', 'gap', 'k', 's', 'z', 'idx', 'i', 'n_ticks'}
NUM_KV = re.compile(r"([A-Za-z_]\w*)\s*:\s*(-?\d+(?:\.\d+)?)(?![\w.])")
NUM_ANY = re.compile(r"(?<![\w.#])(-?\d+(?:\.\d+)?)(?![\w.%])")
STR_LIT = re.compile(r"'([^'\\]*(?:\\.[^'\\]*)*)'")


def leaves(o, path=''):
    if isinstance(o, dict):
        for k, v in o.items():
            yield from leaves(v, path + '/' + str(k))
    elif isinstance(o, list):
        for i, v in enumerate(o):
            yield from leaves(v, path + '[%d]' % i)
    elif isinstance(o, (int, float)) and not isinstance(o, bool):
        yield path, float(o)


def rnd(v, d):
    return float(Decimal(repr(v)).quantize(Decimal(1).scaleb(-d), rounding=ROUND_HALF_UP))


def literals(code):
    out = []
    for m in NUM_KV.finditer(code):
        if m.group(1) not in SKIP_KEYS:
            out.append(('kv:' + m.group(1), m.group(2)))
    for m in STR_LIT.finditer(code):
        s = m.group(1)
        if len(s) < 3 or s.startswith('#') or 'var(' in s:
            continue
        for n in NUM_ANY.finditer(s):
            if sum(c.isdigit() for c in n.group(1)) >= 2:
                out.append(('text', n.group(1)))
    return out


def label_commit(label, cache):
    """The newest commit whose message starts with '<label>:' (None if there is none)."""
    if label not in cache:
        r = subprocess.run(['git', 'log', '-n', '1', '--format=%H', '--grep=^' + re.escape(label) + ':'],
                           capture_output=True, text=True)
        cache[label] = r.stdout.strip() or None
    return cache[label]


def source_change(base, f, cache):
    """(status, changed leaves) for one source file: status is 'same', 'changed', 'new' or 'missing'."""
    if (base, f) in cache:
        return cache[(base, f)]
    old = subprocess.run(['git', 'show', '%s:./%s' % (base, f)], capture_output=True)
    if not os.path.isfile(f):
        res = ('missing', [])
    elif old.returncode != 0:
        res = ('new', [])
    else:
        with open(f, 'rb') as fh:
            now = fh.read()
        if now == old.stdout:
            res = ('same', [])
        elif f.endswith('.json'):
            o = dict(leaves(json.loads(old.stdout.decode('utf-8'))))
            n = dict(leaves(json.loads(now.decode('utf-8'))))
            ch = [(p, v, n.get(p)) for p, v in o.items() if p not in n or abs(n[p] - v) > 1e-12]
            res = ('changed', ch)
        else:
            res = ('changed', [])
    cache[(base, f)] = res
    return res


def main():
    if len(sys.argv) < 4:
        sys.exit(__doc__)
    base, manifest, out = sys.argv[1], sys.argv[2], sys.argv[3]
    code_dir = sys.argv[4] if len(sys.argv) > 4 else None
    with open(manifest, encoding='utf-8') as fh:
        charts = json.load(fh)['charts']
    cache, labels, results = {}, {}, []
    for c in charts:
        cb = label_commit(c['checked'], labels) if base == 'auto' else base
        if cb is None:
            results.append({'tab': c['tab'], 'widget': c['widget'], 'title': c['title'], 'base': None,
                            'sources': [], 'sources_changed': 0, 'code_read': False, 'hits': [],
                            'note': 'no commit starts with %s:' % c['checked']})
            print('%-7s %s no commit starts with %s:' % (c['tab'], c['widget'], c['checked']))
            continue
        srcs = []
        for f in c['sources']:
            st, ch = source_change(cb, f, cache)
            srcs.append({'file': f, 'status': st, 'changed_leaves': len(ch)})
        moved = [s for s in srcs if s['status'] != 'same']
        hits, have_code = [], False
        path = os.path.join(code_dir, c['widget'] + '.jsx') if code_dir else None
        if path and os.path.isfile(path) and moved:
            have_code = True
            with open(path, encoding='utf-8') as fh:
                code = fh.read()
            seen = set()
            for kind, tok in literals(code):
                if sum(ch.isdigit() for ch in tok.lstrip('-').lstrip('0.')) < 2:
                    continue
                val, d = float(tok), (len(tok.split('.')[1]) if '.' in tok else 0)
                for s in moved:
                    for p, ov, nv in cache[(cb, s['file'])][1]:
                        for scale in (1, 100):
                            if abs(ov * scale) < 1e-9 or rnd(ov * scale, d) != val:
                                continue
                            if nv is not None and rnd(nv * scale, d) == val:
                                continue
                            key = (tok, s['file'], p, scale)
                            if key not in seen:
                                seen.add(key)
                                hits.append({'number': tok, 'where': kind, 'file': s['file'], 'leaf': p,
                                             'old': ov, 'new': nv, 'scale': scale})
        results.append({'tab': c['tab'], 'widget': c['widget'], 'title': c['title'], 'base': cb, 'sources': srcs,
                        'sources_changed': len(moved), 'code_read': have_code, 'hits': hits})
    res = {'base': base, 'charts': len(results), 'charts_with_changed_sources': sum(1 for r in results if r['sources_changed']),
           'charts_with_hits': sum(1 for r in results if r['hits']), 'results': results}
    with open(out, 'w', encoding='utf-8') as fh:
        json.dump(res, fh, indent=1, ensure_ascii=False)
    for r in results:
        if r['sources_changed']:
            ch = ', '.join('%s (%s%s)' % (s['file'], s['status'], ', %d leaves' % s['changed_leaves'] if s['changed_leaves'] else '')
                           for s in r['sources'] if s['status'] != 'same')
            print('%-7s %s hits %-3s %s | %s' % (r['tab'], r['widget'], len(r['hits']) if r['code_read'] else '-', r['title'][:60], ch))
    print('charts %d, with changed sources %d, with hits %d' % (res['charts'], res['charts_with_changed_sources'], res['charts_with_hits']))


if __name__ == '__main__':
    main()
