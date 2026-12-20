"""Per-site US table from Epoch AI data. Usage: python3 -I epoch_sites.py <dir> <out.tsv>"""
import sys, csv, re
import os as _os, sys as _sys  # noqa: E401  WP109: one rounding rule for every script
_sys.path.insert(0, _os.path.join(_os.path.dirname(_os.path.abspath(__file__)), "..", "lib"))
from hround import hround  # noqa: E402  (lib/hround.py: round half-up on a tie, as the doc does)
d, out = sys.argv[1], sys.argv[2]
dc = {r["Name"]: r for r in csv.DictReader(open(f"{d}/data_centers.csv", encoding="utf-8"))}
tl = list(csv.DictReader(open(f"{d}/data_center_timelines.csv", encoding="utf-8")))
def f(x):
    try: return float(x)
    except: return 0.0
def state(addr):
    m = re.findall(r",\s*([A-Z]{2})\b", addr or "")
    return m[-1] if m else "?"
def clean(s): return re.sub(r"\s*#\w+", "", s or "").strip()
cuts = {"now": "2026-12-08", "e26": "2026-12-31", "e27": "2027-12-31", "e28": "2028-12-31", "e30": "2030-12-31"}
rows = []
for name, r in dc.items():
    if r["Country"] != "United States": continue
    recs = sorted([t for t in tl if t["Data center"] == name and t["Date"]], key=lambda t: t["Date"])
    vals = {}
    for k, c in cuts.items():
        prior = [t for t in recs if t["Date"] <= c]
        last = prior[-1] if prior else None
        vals[k] = (f(last["Power (MW)"]) if last else 0.0, f(last["H100 equivalents"]) if last else 0.0, last["Date"] if last else "")
    lastrec = recs[-1] if recs else None
    rows.append({
        "name": name, "owner": clean(r["Owner"]), "users": clean(r["Users"]), "state": state(r["Address"]),
        "chips": r["Current chip types"], "cur_mw": f(r["Current power (MW)"]), "cur_h100e": f(r["Current H100 equivalents"]),
        "mw_e26": vals["e26"][0], "mw_e27": vals["e27"][0], "mw_e28": vals["e28"][0], "mw_e30": vals["e30"][0],
        "h_e27": vals["e27"][1], "h_e28": vals["e28"][1],
        "last_date": lastrec["Date"] if lastrec else "", "last_mw": f(lastrec["Power (MW)"]) if lastrec else 0.0,
        "energy": clean(r["Energy companies"])[:60], "project": r["Project"],
    })
rows.sort(key=lambda x: -max(x["mw_e28"], x["cur_mw"]))
cols = ["name","owner","users","state","chips","cur_mw","mw_e26","mw_e27","mw_e28","mw_e30","cur_h100e","h_e27","h_e28","last_date","last_mw","energy","project"]
with open(out, "w") as fo:
    fo.write("\t".join(cols) + "\n")
    for x in rows:
        fo.write("\t".join(str(hround(x[c]) if isinstance(x[c], float) else x[c]) for c in cols) + "\n")
tot = lambda k: hround(sum(x[k] for x in rows))
print("US totals MW: now", tot("cur_mw"), "e26", tot("mw_e26"), "e27", tot("mw_e27"), "e28", tot("mw_e28"), "e30", tot("mw_e30"))
