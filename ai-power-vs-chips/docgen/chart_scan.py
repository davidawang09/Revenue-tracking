"""Chart scan: the charts whose data files changed since the last chart audit,
and the numbers in a chart that match an old value of those files (WP103);
and the model versions that a chart's code or caption names (WP104).

Usage (from ai-power-vs-chips/):
    python3 -I docgen/chart_scan.py <base_commit|auto> docgen/charts_manifest.json <out.json> [<code_dir>] [<tab>=<export.md> ...]

The manifest lists each chart in the doc (tab, widget id, embed id, title)
with the repo files its data come from and the workstream that last checked
it ("checked", e.g. "WP103"). For each chart the script compares each source
file at the base (git show) with the file now. With "auto" the base of each
chart is the newest commit whose message names its "checked" label as a tag:
at the start of a line or after a slash or a semicolon, and followed by a
colon or a slash, so "WP111/WP112: ..." and "WP109: ...; WP110: ..." count
(one base for all charts can miss a chart that was stale before that base).
A JSON source that changed is listed with the count of numeric leaves that
changed; another file is listed as changed when its text differs.

With <code_dir> (one file per chart, named <widget>.jsx, holding the widget
code as the doc's widget read returns it) the script also lists each number in
the chart's code that equals an old value of a changed leaf at the number's own
decimals (or the old value x 100, for shares), rounded half-up, but not the
value now. It reads numbers from "key:number" pairs (layout keys such as x, y,
r and fontSize are skipped) and from numbers with two or more digits inside
quoted text. A chart with no code file in <code_dir> is listed with its
changed sources only.

The result is a list for a hand check, not a verdict: most hits are other
values that round the same. This part finds old numbers only. A stale as-of
date or a label that no longer fits the data needs a read of the chart, and
the caption sits in the doc, not in the code. Model versions in labels are
checked below (Labels). A chart whose manifest entry misses a source is not
flagged by this part; the value check below lists the chart's numbers that
its listed sources do not hold, so keep each chart's list right when the
chart changes.

Labels (WP104): with <code_dir>, or with a markdown export of a tab given as
<tab>=<file> (tab as in the manifest: main, supply, rent, recon), the script
also lists each model version ("v4.2", "v4.11") that the chart's code or its
caption line names. The caption line is the export's "*Chart: " or
"*Diagram: " line that starts with the chart's title; a chart whose title no
longer starts such a line is listed as "caption not found", so a title that
moved in the doc shows up too. A version is a "label hit" when it is not the
manifest's "model_version" and not in the chart's "labels_ok" list (versions
the chart names on purpose: a comparison with an old version, or the chip
model, which stays at v4.2 for 2026-2028). After the model version moves,
every chart that names the old one is a hit until it is checked.

Values (WP104): with <code_dir>, the script also reads each number with
decimals that sits in a "key: number" pair of the chart's code (layout keys
skipped) and looks for it in the chart's listed sources as they are now: any
number in the file (in a JSON file, also the numbers inside its text
fields), sign dropped, at the chart number's own decimals, rounded half-up,
at scale 1, 100 (shares), 0.001 or 1000 (MW and GW). A number that no listed
source holds is listed as "not in sources": a source that the manifest does
not list, or a number that the chart works out (a sum, a remainder, a ratio,
a date). The manifest's "values_ok" list holds, per chart, the worked-out
numbers that a hand check traced: the number as written ("3.22"), or
"key:<name>" for every number under one key; the chart's "check" note says
how they are worked out. An entry that is no longer needed is listed too.
The check is loose: a number can match another value by chance, so a number
found is not proof that the chart is right; it shows that each number has a
place to come from.
"""
import json
import os
import re
import subprocess
import sys
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP
import os as _os, sys as _sys  # noqa: E401  WP109: one rounding rule for every script
_sys.path.insert(0, _os.path.join(_os.path.dirname(_os.path.abspath(__file__)), "..", "lib"))
from hround import hq  # noqa: E402  (lib/hround.py: round half-up on a tie, as the doc does)

SKIP_KEYS = {'x', 'y', 'x0', 'x1', 'x2', 'y0', 'y1', 'y2', 'w', 'h', 'width', 'height', 'r', 'rx', 'ry', 'cx',
             'cy', 'dx', 'dy', 'fontSize', 'fontWeight', 'opacity', 'o', 'strokeWidth', 'top', 'left', 'right',
             'bottom', 'pad', 'gap', 'k', 's', 'z', 'idx', 'i', 'n_ticks'}
NUM_KV = re.compile(r"([A-Za-z_]\w*)\s*:\s*(-?\d+(?:\.\d+)?)(?![\w.])")
NUM_ANY = re.compile(r"(?<![\w.#])(-?\d+(?:\.\d+)?)(?![\w.%])")
STR_LIT = re.compile(r"'([^'\\]*(?:\\.[^'\\]*)*)'")
VERSION = re.compile(r"(?<![\w.])v(\d+\.\d+)(?![\d.]*\d)")
VALUE_SKIP = SKIP_KEYS | {'shade', 'row', 'by', 'pw', 'lx', 'ly'}
NUM_DEC = re.compile(r"[{,]\s*([A-Za-z_]\w*)\s*:\s*(-?\d+\.\d+)(?![\w.])")
NUM_TXT = re.compile(r"-?\d+(?:\.\d+)?")
SCALES = (Decimal(1), Decimal(100), Decimal('0.001'), Decimal(1000))


def leaves(o, path=''):
    if isinstance(o, dict):
        for k, v in o.items():
            yield from leaves(v, path + '/' + str(k))
    elif isinstance(o, list):
        for i, v in enumerate(o):
            yield from leaves(v, path + '[%d]' % i)
    elif isinstance(o, (int, float)) and not isinstance(o, bool):
        yield path, float(o)


def numbers(o, acc):
    """Every number in a JSON value, with the numbers written inside its text fields."""
    if isinstance(o, dict):
        for v in o.values():
            numbers(v, acc)
    elif isinstance(o, list):
        for v in o:
            numbers(v, acc)
    elif isinstance(o, (int, float)) and not isinstance(o, bool):
        acc.append(float(o))
    elif isinstance(o, str):
        acc.extend(float(t) for t in NUM_TXT.findall(o))
    return acc


def source_values(f, d, cache):
    """The numbers in one source file now, sign dropped, at the four scales, rounded half-up to d decimals."""
    if f not in cache:
        vals = []
        if os.path.isfile(f):
            with open(f, encoding='utf-8', errors='replace') as fh:
                txt = fh.read()
            vals = numbers(json.loads(txt), []) if f.endswith('.json') else [float(t) for t in NUM_TXT.findall(txt)]
        cache[f] = sorted({abs(v) for v in vals})
    if (f, d) not in cache:
        q, keys = Decimal(1).scaleb(-d), set()
        for v in cache[f]:
            dv = Decimal(repr(v))
            for sc in SCALES:
                try:
                    keys.add(str(hq(dv * sc, q)))
                except InvalidOperation:
                    pass
        cache[(f, d)] = keys
    return cache[(f, d)]


def value_check(code, c, cache):
    """The chart's decimal values that no listed source holds, after the chart's values_ok list."""
    ok = c.get('values_ok', [])
    skip = {e[4:] for e in ok if e.startswith('key:')}
    pairs = {(k, v.lstrip('-')) for k, v in NUM_DEC.findall(code) if k not in VALUE_SKIP}
    missing = set()
    for k, v in pairs:
        if k in skip:
            continue
        d = len(v.split('.')[1])
        if not any(v in source_values(f, d, cache) for f in c['sources']):
            missing.add(v)
    code_keys = {k for k, v in pairs}
    unused = [e for e in ok if (e[4:] not in code_keys if e.startswith('key:') else e not in missing)]
    return {'read': len({v for k, v in pairs}), 'not_in_sources': sorted(missing - set(ok), key=float),
            'ok_unused': unused}


def rnd(v, d):
    return float(hq(Decimal(repr(v)), Decimal(1).scaleb(-d)))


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


def norm(s):
    return s.replace('\\', '').replace('\u2019', "'").strip()


def caption_line(lines, title):
    """The export's chart or diagram line that starts with the title (None if there is none)."""
    t = norm(title)
    for line in lines:
        for pre in ('*Chart: ', '*Diagram: '):
            if line.startswith(pre) and norm(line[len(pre):]).startswith(t):
                return norm(line)
    return None


def versions(text):
    return sorted({'v' + m.group(1) for m in VERSION.finditer(text)})


def label_commit(label, cache):
    """The newest commit whose message names '<label>' as a tag: at the start of a line or after '/' or ';',
    followed by ':' or '/' ('WP111/WP112: ...', 'WP109: ...; WP110: ...'); None if there is none."""
    if label not in cache:
        r = subprocess.run(['git', 'log', '-n', '1', '-E', '--format=%H',
                            '--grep=(^|[/;] ?)' + re.escape(label) + '[:/]'],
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
    rest = sys.argv[4:]
    code_dir = next((a for a in rest if '=' not in a), None)
    exports = {}
    for a in rest:
        if '=' in a:
            tab, f = a.split('=', 1)
            with open(f, encoding='utf-8') as fh:
                exports[tab] = fh.read().splitlines()
    with open(manifest, encoding='utf-8') as fh:
        man = json.load(fh)
    charts, current = man['charts'], man.get('model_version')
    cache, labels, results, vcache = {}, {}, [], {}
    for c in charts:
        path = os.path.join(code_dir, c['widget'] + '.jsx') if code_dir else None
        code = None
        if path and os.path.isfile(path):
            with open(path, encoding='utf-8') as fh:
                code = fh.read()
        lab = {'code': versions(code) if code is not None else None, 'caption': None}
        cap_found = None
        if c['tab'] in exports:
            line = caption_line(exports[c['tab']], c['title'])
            cap_found = line is not None
            lab['caption'] = versions(line) if line else None
        values = value_check(code, c, vcache) if code is not None else None
        named = set(lab['code'] or []) | set(lab['caption'] or [])
        label_hits = sorted(named - {current} - set(c.get('labels_ok', [])))
        cb = label_commit(c['checked'], labels) if base == 'auto' else base
        if cb is None:
            results.append({'tab': c['tab'], 'widget': c['widget'], 'title': c['title'], 'base': None,
                            'sources': [], 'sources_changed': 0, 'code_read': False, 'hits': [],
                            'labels': lab, 'caption_found': cap_found, 'label_hits': label_hits,
                            'values': values, 'note': 'no commit names %s as a tag' % c['checked']})
            print('%-7s %s no commit names %s as a tag' % (c['tab'], c['widget'], c['checked']))
            continue
        srcs = []
        for f in c['sources']:
            st, ch = source_change(cb, f, cache)
            srcs.append({'file': f, 'status': st, 'changed_leaves': len(ch)})
        moved = [s for s in srcs if s['status'] != 'same']
        hits, have_code = [], False
        if code is not None and moved:
            have_code = True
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
                        'sources_changed': len(moved), 'code_read': have_code, 'hits': hits,
                        'labels': lab, 'caption_found': cap_found, 'label_hits': label_hits,
                        'values': values})
    res = {'base': base, 'model_version': current, 'charts': len(results),
           'charts_with_changed_sources': sum(1 for r in results if r['sources_changed']),
           'charts_with_hits': sum(1 for r in results if r['hits']),
           'charts_with_label_hits': sum(1 for r in results if r['label_hits']),
           'captions_not_found': sum(1 for r in results if r['caption_found'] is False),
           'charts_with_values_not_in_sources': sum(1 for r in results if r['values'] and r['values']['not_in_sources']),
           'results': results}
    with open(out, 'w', encoding='utf-8') as fh:
        json.dump(res, fh, indent=1, ensure_ascii=False)
    for r in results:
        if r['sources_changed']:
            ch = ', '.join('%s (%s%s)' % (s['file'], s['status'], ', %d leaves' % s['changed_leaves'] if s['changed_leaves'] else '')
                           for s in r['sources'] if s['status'] != 'same')
            print('%-7s %s hits %-3s %s | %s' % (r['tab'], r['widget'], len(r['hits']) if r['code_read'] else '-', r['title'][:60], ch))
    for r in results:
        if r['label_hits'] or r['caption_found'] is False:
            print('%-7s %s labels %s%s | %s' % (r['tab'], r['widget'], ', '.join(r['label_hits']) or '-',
                                                 ' (caption not found)' if r['caption_found'] is False else '', r['title'][:60]))
    for r in results:
        v = r['values']
        if v and (v['not_in_sources'] or v['ok_unused']):
            print('%-7s %s values not in sources: %s%s | %s' % (r['tab'], r['widget'], ' '.join(v['not_in_sources'][:12]) or '-',
                                                               ' (values_ok not needed: %s)' % ', '.join(v['ok_unused']) if v['ok_unused'] else '',
                                                               r['title'][:50]))
    print('charts %d, with changed sources %d, with hits %d' % (res['charts'], res['charts_with_changed_sources'], res['charts_with_hits']))
    if code_dir or exports:
        print('model version %s: charts with label hits %d, captions not found %d' % (current, res['charts_with_label_hits'], res['captions_not_found']))
    if code_dir:
        print('values: charts with values not in their sources %d (charts read %d, decimal values read %d)' % (
            res['charts_with_values_not_in_sources'], sum(1 for r in results if r['values']),
            sum(r['values']['read'] for r in results if r['values'])))


if __name__ == '__main__':
    main()
