"""Roll up Epoch US sites by grid region and buyer group. Usage: python3 -I site_rollup.py <sites.tsv> <chip_dir>"""
import sys, csv, collections, json
import os as _os, sys as _sys  # noqa: E401  WP109: one rounding rule for every script
_sys.path.insert(0, _os.path.join(_os.path.dirname(_os.path.abspath(__file__)), "..", "lib"))
from hround import hround  # noqa: E402  (lib/hround.py: round half-up on a tie, as the doc does)
rows = list(csv.DictReader(open(sys.argv[1]), delimiter="\t"))
ISO = {
 "Microsoft Fairwater Wisconsin":"MISO","OpenAI Stargate New Mexico":"WECC (off-grid)","Colossus 2":"SERC/TVA","Anthropic-Amazon New Carlisle":"PJM",
 "OpenAI Stargate Shackelford":"Texas off-grid","QTS Cedar Rapids":"MISO","Meta Hyperion":"MISO","OpenAI Stargate Michigan":"MISO","Meta Prometheus":"PJM",
 "OpenAI Stargate Wisconsin":"MISO","Goodnight":"Texas off-grid","OpenAI Stargate Milam":"ERCOT","OpenAI Stargate Abilene":"ERCOT","Google Fort Wayne":"PJM",
 "Amazon Ridgeland":"MISO","Crusoe Abilene Expansion":"ERCOT","Microsoft Fairwater Atlanta":"SERC/TVA","Amazon Madison Mega Site":"MISO","Coreweave Helios":"ERCOT",
 "Meta Bowling Green":"PJM","Google Cedar Rapids":"MISO","CoreWeave Ellendale ND":"MISO","STACK Infrastructure NVA02":"PJM","Google Omaha":"SPP",
 "Meta Montgomery":"SERC/TVA","Google Columbus":"PJM","Google Pryor (North)":"SPP","Anthropic Lake Mariner":"NYISO","Colossus 1":"SERC/TVA",
 "QTS Eagle Mountain":"WECC","AWS New Albany":"PJM","Google New Albany":"PJM","CoreWeave Denton TX":"ERCOT","Google Storey County":"WECC",
 "Google Lincoln":"SPP","QTS Richmond 3":"PJM","QTS Richmond 1":"PJM","QTS Richmond 2":"PJM","Anthropic River Bend":"MISO","Anthropic Barber Lake":"ERCOT",
 "OpenAI Stargate Lordstown":"PJM","Google Bristow":"PJM","Google Council Bluffs (East)":"MISO","Google Papillion":"SPP","Meta Los Lunas":"WECC",
 "Microsoft Goodyear":"WECC","Meta Cheyenne":"WECC","Meta-QTS Hillsboro 2":"WECC","Meta Rosemount":"MISO","Meta Jeffersonville":"MISO",
 "Anthropic Abernathy":"Texas off-grid","Google Mesa":"WECC","Meta Temple":"ERCOT","Microsoft Project Osmium":"MISO","AWS Berwick":"PJM","Meta Kuna":"WECC",
 "Meta Huntsville":"SERC/TVA","CoreWeave Chester VA":"PJM","Google Red Oak":"ERCOT","Google The Dalles":"WECC","CoreWeave Muskogee OK":"SPP",
 "Vantage TX1":"ERCOT","Meta Eagle Mountain":"WECC","Meta Aiken":"SERC/TVA","Google Lancaster":"PJM","Google Kansas City East":"SPP",
 "CoreWeave Lancaster Greenfield site":"PJM","Google Midlothian":"ERCOT","Meta Gallatin":"SERC/TVA","Microsoft SAT40":"ERCOT","Meta Sarpy":"SPP",
 "Google Arcola":"PJM","CoreWeave Marble NC":"SERC/TVA","Stream Phoenix":"WECC","Microsoft-Nebius New Jersey":"PJM","Microsoft SAT14":"ERCOT",
 "Core42 Lake Mariner":"NYISO","CoreWeave Dalton 1 & 2":"SERC/TVA","xAI QTS Atlanta":"SERC/TVA"}
def group(r):
    o, u, n = r["owner"], r["users"], r["name"]
    if "OpenAI" in n or (u.strip() == "OpenAI") or "CoreWeave" in o or "Coreweave" in n: return "OpenAI and its cloud partners"
    if "Anthropic" in n or u.strip() == "Anthropic": return "Anthropic (Amazon, Google, Fluidstack)"
    if o == "SpaceXAI": return "SpaceX (xAI)"
    if o == "Meta" or u == "Meta": return "Meta"
    if o == "Google": return "Google"
    if o == "Microsoft": return "Microsoft"
    if o == "Amazon": return "Amazon"
    return "Other"
f = lambda x: float(x or 0)
reg = collections.defaultdict(lambda: [0.0]*4); grp = collections.defaultdict(lambda: [0.0]*4)
miss = []
for r in rows:
    iso = ISO.get(r["name"]); 
    if iso is None: miss.append(r["name"]); iso = "?"
    v = [f(r["mw_e26"]), f(r["mw_e27"]) - f(r["mw_e26"]), f(r["mw_e28"]) - f(r["mw_e27"]), f(r["mw_e28"])]
    for k, vv in enumerate(v): reg[iso][k] += vv; grp[group(r)][k] += vv
print("unmapped:", miss)
print(f"{'region':22}{'end26':>8}{'add27':>8}{'add28':>8}{'end28':>8}")
for k, v in sorted(reg.items(), key=lambda kv: -kv[1][3]): print(f"{k:22}" + "".join(f"{x:8.0f}" for x in v))
print(f"\n{'buyer group':40}{'end26':>8}{'add27':>8}{'add28':>8}{'end28':>8}")
for k, v in sorted(grp.items(), key=lambda kv: -kv[1][3]): print(f"{k:40}" + "".join(f"{x:8.0f}" for x in v))
tot = [sum(v[k] for v in reg.values()) for k in range(4)]
print("TOTAL", [hround(x) for x in tot])
json.dump({"region": reg, "group": grp}, open(sys.argv[1].replace(".tsv", "_rollup.json"), "w"), indent=1)
