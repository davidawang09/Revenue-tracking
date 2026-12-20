"""Total scan (WP107): does each table's total row add up, or does the text say why not?

Usage:
  python3 -I docgen/total_scan.py <out_stem> <label>=<path>[:<max_line>] ...

<path> is a markdown export of a doc tab, or the summary report's HTML (a
path that ends in .html). For a markdown file, lines after <max_line> are not
read (use it to leave out the dated change logs). The scan writes
<out_stem>.json and <out_stem>.md and prints one summary line per file.

A total row is a row whose first cell starts with a total word (Total, Sum,
Pool, US total, All holders, All tenants, the five sellers and so on). Its
parts are the rows between it and the total row above it (or the header).
For each column where the total and every part start with a number, the scan
reads that number (the middle one of a low–mid–high cell such as 2.7–3.3–4.0) and
compares the sum of the parts as shown with the total as shown:

  ok         the parts add to the total exactly
  rounding   the gap is within the rounding of the shown numbers: half a
             unit in the last shown place of each part and of the total
  explained  the text says why the parts do not add: the column header, the
             total row, the three lines before the table or the four lines
             after it say that the total is a median of the summed draws, or
             that the rows do not add up
  notsum     the gap is more than a quarter of the total: the row is not a
             sum of the rows above it (a ratio, a share, a scenario)
  hand       none of these: look at it by hand

A "**Totals.**" note explains the table just above it. When the note points
to another table ("the table of idle chips above", "the table of 2027 and
2028 below"), it also explains the nearest other table with a total row on
that side.

The scan reads numbers as shown and changes nothing. Exit 0 when no item is
in the hand class, 1 when one or more are.
"""
import json
import os
import re
import sys
from decimal import Decimal
from html.parser import HTMLParser

TOT = re.compile(
    r'^\**\s*(total\b|totals\b|sum\b|pool\b|us total\b|world\b|global\b|combined\b|together\b|'
    r'the five\b|five sellers\b|four companies\b|all\b)', re.I)
# An "All ..." row that names a case (all bridges move, all growth waits, all at a
# higher PUE, an [S] scenario) is a scenario, not a total.
SCEN = re.compile(r'\b(move|moves|wait|waits|on time|upper bound|lower bound|is real|of them|at)\b|×|\[S\]', re.I)
NUM = re.compile(r'^[\s*~≈]*(?:about\s+)?([−\-+]?\$?)(\d{1,3}(?:,\d{3})+|\d+)(\.\d+)?')
TRIPLE = re.compile(r'^[\s*~≈]*([−\-+]?)(\d+(?:\.\d+)?)\s*–\s*([−\-+]?)(\d+)(\.\d+)?\s*–\s*([−\-+]?)(\d+(?:\.\d+)?)')
EXPL = re.compile(
    r'median of the sum|p50 of the sum|medians?\b[^.|]{0,60}(do not|don’t|don\'t|does not|need not) add|'
    r'(do not|don’t|don\'t|does not|need not) add[^.|]{0,40}(total|up)|sum of the (yearly )?medians|'
    r'of their sum|not the sum of', re.I)
NOTE = re.compile(r'^\s*\*\*Totals\.\*\*')


def is_total(label):
    """True for a total row's first cell."""
    lab = label.replace('\\', '')
    if not TOT.match(lab):
        return False
    return not (re.match(r'^\**\s*all\b', lab, re.I) and SCEN.search(lab))


def first_num(cell):
    """The first number a cell shows, with its count of decimals; None if it starts with no number."""
    c = cell.replace('\\', '').strip()
    c = re.sub(r'^\*\*|\*\*$', '', c).strip()
    if re.match(r'^(none|nil|0%)(\b|$)', c, re.I):
        return Decimal(0), 0
    m = TRIPLE.match(c)
    if m:  # a low–mid–high (or P10–P50–P90) cell: read the middle value
        sign = -1 if m.group(3) in ('−', '-') else 1
        return sign * Decimal(m.group(4) + (m.group(5) or '')), len((m.group(5) or '.')[1:])
    m = NUM.match(c)
    if not m:
        return None
    sign = -1 if m.group(1).startswith(('−', '-')) else 1
    digits = m.group(2).replace(',', '') + (m.group(3) or '')
    return sign * Decimal(digits), len((m.group(3) or '.')[1:])


class _Html(HTMLParser):
    """Collect the report's tables, each with the paragraph just before it."""
    BLOCK = ('p', 'li', 'figcaption', 'h2', 'h3', 'h4', 'div')

    def __init__(self):
        super().__init__()
        self.tables, self.stack, self.row, self.cell = [], [], None, None
        self.para, self.last_p, self.skip = None, '', 0

    def handle_starttag(self, tag, attrs):
        if tag in ('script', 'style'):
            self.skip += 1
        if tag == 'table':
            self.stack.append([])
            self.tables.append((self.last_p, self.stack[-1]))
        elif tag == 'tr' and self.stack:
            self.row = []
        elif tag in ('td', 'th') and self.row is not None:
            self.cell = []
        elif tag in self.BLOCK and not self.stack:
            self.para = []

    def handle_endtag(self, tag):
        if tag in ('script', 'style'):
            self.skip -= 1
        if tag == 'table' and self.stack:
            self.stack.pop()
        elif tag == 'tr' and self.row is not None and self.stack:
            self.stack[-1].append(self.row)
            self.row = None
        elif tag in ('td', 'th') and self.cell is not None and self.row is not None:
            self.row.append(re.sub(r'\s+', ' ', ''.join(self.cell)).strip())
            self.cell = None
        elif tag in self.BLOCK and self.para is not None and not self.stack:
            txt = re.sub(r'\s+', ' ', ''.join(self.para)).strip()
            if txt:
                self.last_p = txt
            self.para = None

    def handle_data(self, data):
        if self.skip:
            return
        if self.cell is not None:
            self.cell.append(data)
        elif self.para is not None:
            self.para.append(data)


def html_lines(text):
    """The report's tables as markdown lines, each after the paragraph before it."""
    p = _Html()
    p.feed(text)
    md = []
    for before, rows in p.tables:
        if len(rows) < 3:
            continue
        md += [before.replace('|', '/'), '']
        width = max(len(r) for r in rows)
        for i, r in enumerate(rows):
            r = [c.replace('|', '/') for c in r] + [''] * (width - len(r))
            md.append('| ' + ' | '.join(r) + ' |')
            if i == 0:
                md.append('|' + ' --- |' * width)
        md.append('')
    return md


def tables(lines):
    """(header line no., end index, header cells, [(line no., cells)]) for each markdown table."""
    out, i = [], 0
    while i < len(lines):
        if lines[i].startswith('|') and i + 1 < len(lines) and re.match(r'^\|\s*-{3}', lines[i + 1]):
            j, rows = i + 2, []
            while j < len(lines) and lines[j].startswith('|'):
                rows.append((j + 1, [c.strip() for c in lines[j].strip().strip('|').split('|')]))
                j += 1
            out.append((i + 1, j, [c.strip() for c in lines[i].strip().strip('|').split('|')], rows))
            i = j
        else:
            i += 1
    return out


def note_explained(lines, tabs):
    """Header line numbers of tables that a "Totals." note explains."""
    with_total = [t for t in tabs if any(is_total(r[1][0]) for r in t[3] if r[1])]
    done = set()
    for i, line in enumerate(lines):
        if not NOTE.match(line):
            continue
        before = [t for t in tabs if t[1] <= i]
        if not before:
            continue
        done.add(before[-1][0])
        if re.search(r'\btables?\b[^.;]{0,40}\bbelow\b', line, re.I):
            nxt = [t for t in with_total if t[0] > i + 1]
            if nxt:
                done.add(nxt[0][0])
        if re.search(r'\btables?\b[^.;]{0,40}\babove\b', line, re.I):
            prv = [t for t in with_total if t[0] < before[-1][0]]
            if prv:
                done.add(prv[-1][0])
    return done


def scan(lines):
    tabs = tables(lines)
    noted = note_explained(lines, tabs)
    counts = {'ok': 0, 'rounding': 0, 'explained': 0, 'notsum': 0, 'hand': 0}
    items, labels = [], []
    for ln, end, head, rows in tabs:
        tot = [(k, r) for k, r in enumerate(rows) if r[1] and is_total(r[1][0])]
        if not tot:
            continue
        near = ' '.join(lines[max(0, ln - 4):ln - 1] + lines[end:end + 4])
        for k, (tl, tr) in tot:
            labels.append({'line': tl, 'label': tr[0][:80]})
            prev = [kk for kk, _ in tot if kk < k]
            parts = rows[prev[-1] + 1:k] if prev else [r for r in rows[:k] if not is_total(r[1][0])]
            if len(parts) < 2:
                continue
            for c in range(1, len(head)):
                if c >= len(tr):
                    continue
                t = first_num(tr[c])
                if t is None:
                    continue
                vals = [first_num(r[1][c]) if c < len(r[1]) else None for r in parts]
                if any(v is None for v in vals):
                    continue
                s = sum(v[0] for v in vals)
                if s == t[0]:
                    counts['ok'] += 1
                    continue
                d = s - t[0]
                room = sum(Decimal(5) / Decimal(10) ** (v[1] + 1) for v in vals) + Decimal(5) / Decimal(10) ** (t[1] + 1)
                said = (ln in noted or EXPL.search(head[c]) or EXPL.search(head[0]) or
                        any(EXPL.search(x) for x in tr) or EXPL.search(near))
                if t[0] != 0 and abs(d) > abs(t[0]) * Decimal('0.25'):
                    cls = 'notsum'
                elif said:
                    cls = 'explained'
                elif abs(d) <= room:
                    cls = 'rounding'
                else:
                    cls = 'hand'
                counts[cls] += 1
                items.append({'class': cls, 'line': tl, 'table_line': ln, 'row': tr[0][:80],
                              'column': head[c][:80], 'parts': [str(v[0]) for v in vals],
                              'parts_sum': str(s), 'total': str(t[0]), 'diff': str(d),
                              'rounding_room': str(room.normalize())})
    return counts, items, labels


def main(argv):
    if len(argv) < 3:
        sys.exit(__doc__)
    stem, files = argv[1], []
    for arg in argv[2:]:
        label, _, rest = arg.partition('=')
        path, maxl = rest, None
        m = re.match(r'^(.*):(\d+)$', rest)
        if m:
            path, maxl = m.group(1), int(m.group(2))
        text = open(path, encoding='utf-8').read()
        lines = html_lines(text) if path.endswith('.html') else text.split('\n')
        if maxl:
            lines = lines[:maxl]
        counts, items, labels = scan(lines)
        files.append({'label': label, 'file': os.path.basename(path), 'max_line': maxl,
                      'counts': counts, 'total_rows': len(labels), 'items': items, 'total_labels': labels})
        print('%s: total rows %d; %s' % (label, len(labels), ', '.join('%s %d' % kv for kv in counts.items())))
    allc = {k: sum(f['counts'][k] for f in files) for k in files[0]['counts']}
    hand = [dict(i, file=f['label']) for f in files for i in f['items'] if i['class'] == 'hand']
    out = {'tool': 'docgen/total_scan.py', 'counts': allc, 'hand': hand, 'files': files}
    with open(stem + '.json', 'w', encoding='utf-8') as fh:
        json.dump(out, fh, indent=1, ensure_ascii=False)
        fh.write('\n')
    md = ['# Total scan', '',
          'Each table total row against the sum of its parts as shown. Classes: ok, rounding '
          '(within half a unit of each shown number), explained (the text says why), notsum '
          '(more than 25% off: not a sum), hand (look at it).', '',
          '| File | Total rows | ok | rounding | explained | notsum | hand |', '| --- | --- | --- | --- | --- | --- | --- |']
    for f in files:
        c = f['counts']
        md.append('| %s | %d | %d | %d | %d | %d | %d |' % (f['label'], f['total_rows'], c['ok'], c['rounding'],
                                                          c['explained'], c['notsum'], c['hand']))
    for cls in ('hand', 'explained', 'rounding'):
        rows = [(f['label'], i) for f in files for i in f['items'] if i['class'] == cls]
        md += ['', '## %s (%d)' % (cls.capitalize(), len(rows)), '']
        if not rows:
            md.append('None.')
            continue
        md += ['| File | Line | Row | Column | Parts add to | Total | Gap | Room |', '| --- | --- | --- | --- | --- | --- | --- | --- |']
        for lab, i in rows:
            md.append('| %s | %d | %s | %s | %s | %s | %s | %s |' % (
                lab, i['line'], i['row'].replace('|', '/'), i['column'].replace('|', '/'),
                i['parts_sum'], i['total'], i['diff'], i['rounding_room']))
    with open(stem + '.md', 'w', encoding='utf-8') as fh:
        fh.write('\n'.join(md) + '\n')
    print('all: %s' % ', '.join('%s %d' % kv for kv in allc.items()))
    return 1 if hand else 0


if __name__ == '__main__':
    sys.exit(main(sys.argv))
