"""Per-site and per-buyer detail for the US frontier AI campuses in Epoch's tracker.
Usage: python3 -I site_detail.py <epoch_us_sites.tsv> <epoch dir> <site_rollup.py> <out.json>"""
import csv, sys, json, collections
import os as _os, sys as _sys  # noqa: E401  WP109: one rounding rule for every script
_sys.path.insert(0, _os.path.join(_os.path.dirname(_os.path.abspath(__file__)), "..", "lib"))
from hround import hround, hfmt  # noqa: E402  (lib/hround.py: round half-up on a tie, as the doc does)
sites_tsv, edir, rollup_py, out_path = sys.argv[1:5]
src = open(rollup_py, encoding="utf-8").read()
ns = {}
exec(src[src.index("ISO = {"):src.index("f = lambda")], ns)   # my own mapping code (ISO dict + group())
ISO, group = ns["ISO"], ns["group"]
f = lambda x: float(x or 0)
rows = list(csv.DictReader(open(sites_tsv, encoding="utf-8"), delimiter="\t"))
tdp = {}
for r in csv.DictReader(open(f"{edir}/chip_types.csv", encoding="utf-8")):
    w = r.get("TDP (W) (from ML Hardware (linked))") or r.get("Unofficial estimated TDP (W)") or ""
    try: tdp[r["Name"]] = float(str(w).split(",")[0])
    except ValueError: pass
MULT = 1.9   # chip TDP -> facility power (servers, network, cooling, PUE 1.2); same multiplier as the gap model
best = collections.defaultdict(dict)
for r in csv.DictReader(open(f"{edir}/data_center_chip_quantities.csv", encoding="utf-8")):
    if r["Date"] > "2028-12-31": continue
    try: n = float(r["Number of Units"] or 0)
    except ValueError: n = 0
    cur = best[r["Data center"]].get(r["Chip type"])
    if cur is None or r["Date"] > cur[0]:
        best[r["Data center"]][r["Chip type"]] = (r["Date"], n)
out_sites, reg, grp, miss_tdp = [], collections.defaultdict(lambda: collections.defaultdict(float)), collections.defaultdict(lambda: collections.defaultdict(float)), set()
for r in rows:
    name = r["name"]; g = group(r); iso = ISO.get(name, "?")
    e26, e27, e28 = f(r["mw_e26"]), f(r["mw_e27"]), f(r["mw_e28"])
    ch = best.get(name, {})
    cov = 0.0; pk = 0.0
    for k, (d, n) in ch.items():
        if k not in tdp: miss_tdp.add(k); continue
        cov += n * tdp[k] * MULT / 1e6; pk += n
    cov = min(cov, e28) if e28 else cov
    unm = max(0.0, e28 - cov)
    chips = "; ".join(f"{k} {hfmt(v[1] / 1e3, 0)}k" for k, v in sorted(ch.items(), key=lambda kv: kv[1][0]))
    out_sites.append(dict(name=name, state=r["state"], iso=iso, group=g, owner=r["owner"], users=r["users"], energy=r["energy"],
                          e26=e26, e27=e27, e28=e28, chips=chips, pkgs_k=hround(pk/1e3), covered_mw=hround(cov), unmatched_mw=hround(unm)))
    for D, key in ((reg, iso), (grp, g)):
        D[key]["e26"] += e26; D[key]["add27"] += e27 - e26; D[key]["add28"] += e28 - e27; D[key]["e28"] += e28
        D[key]["covered"] += cov; D[key]["unmatched"] += unm
    if g.startswith("OpenAI"): reg[iso]["add28_openai"] += e28 - e27
out_sites.sort(key=lambda s: -s["e28"])
json.dump(dict(sites=out_sites, region=reg, group=grp), open(out_path, "w"), indent=1)
print("missing TDP:", sorted(miss_tdp))
print(f"{'region':18}{'e26':>7}{'add27':>7}{'add28':>7}{'oai28':>7}{'e28':>7}{'named':>7}{'unmat':>7}")
for k, v in sorted(reg.items(), key=lambda kv: -kv[1]["e28"]):
    print(f"{k:18}" + "".join(f"{v[c]:7.0f}" for c in ("e26","add27","add28","add28_openai","e28","covered","unmatched")))
print(f"\n{'group':44}{'e26':>7}{'add27':>7}{'add28':>7}{'e28':>7}{'named':>7}{'unmat':>7}")
for k, v in sorted(grp.items(), key=lambda kv: -kv[1]["e28"]):
    print(f"{k[:44]:44}" + "".join(f"{v[c]:7.0f}" for c in ("e26","add27","add28","e28","covered","unmatched")))
print()
for s in out_sites[:34]:
    print(f"{s['name'][:30]:30} {s['state']:3} {s['iso'][:14]:14} {s['group'][:12]:12} {s['e26']:5.0f} {s['e27']:5.0f} {s['e28']:5.0f} | {s['chips'][:60]:60} | named {s['covered_mw']:5} unm {s['unmatched_mw']:5} | {s['energy'][:30]}")
