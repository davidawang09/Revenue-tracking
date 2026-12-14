"""Split a generated tab text into parts that fit in one doc-tool call.

Usage (from ai-power-vs-chips/):
    python3 -I docgen/split_parts.py <tab.md> <out_dir> [max_chars]
Writes <out_dir>/<name>_part_<n>.json. Each file holds one JSON string with all
non-ASCII characters escaped, ready to be used as the inline content of a call.
A part starts at a heading where it can. The parts joined with one empty line
give the source text again; the script stops if they do not.
"""
import json
import os
import sys

src_path, out_dir = sys.argv[1], sys.argv[2].rstrip('/')
max_chars = int(sys.argv[3]) if len(sys.argv) > 3 else 9500
src = open(src_path, encoding='utf-8').read()
blocks = src.split('\n\n')

# Join blocks again where the split fell inside a code fence.
units, buf = [], []
for b in blocks:
    buf.append(b)
    if '\n\n'.join(buf).count('```') % 2 == 0:
        units.append('\n\n'.join(buf))
        buf = []
if buf:
    units.append('\n\n'.join(buf))

# Sections: a heading and the blocks under it.
sections, cur = [], []
for u in units:
    if u.startswith('#') and cur:
        sections.append(cur)
        cur = []
    cur.append(u)
if cur:
    sections.append(cur)

parts, cur, size = [], [], 0
def flush():
    global cur, size
    if cur:
        parts.append('\n\n'.join(cur))
    cur, size = [], 0
for sec in sections:
    sec_len = sum(len(u) + 2 for u in sec)
    if size and size + sec_len > max_chars:
        flush()
    if sec_len <= max_chars:
        cur.extend(sec)
        size += sec_len
        continue
    for u in sec:  # a section larger than one part: cut it between blocks
        if size and size + len(u) + 2 > max_chars:
            flush()
        cur.append(u)
        size += len(u) + 2
flush()

assert '\n\n'.join(parts) == src, 'parts do not give the source text again'
name = os.path.splitext(os.path.basename(src_path))[0]
os.makedirs(out_dir, exist_ok=True)
for i, p in enumerate(parts):
    with open('%s/%s_part_%d.json' % (out_dir, name, i), 'w', encoding='utf-8') as f:
        f.write(json.dumps(p, ensure_ascii=True))
    print('part %d: %d chars, starts: %s' % (i, len(p), p[:60].replace('\n', ' | ')))
print('parts', len(parts), 'chars', len(src), 'largest', max(len(p) for p in parts))
