"""Named-site ledger: how much of the model's "power switched on" has a named site behind it.

Usage: python3 -I sites/site_ledger.py <epoch_dir> [out_dir] [html_path]
  <epoch_dir>  a fresh download from sites/fetch_epoch.sh (data_centers.csv, data_center_timelines.csv)
  out_dir      default sites/out   -> site_ledger.tsv, site_ledger.json
  html_path    default report/site_ledger_2027.html

The ledger joins three lists and counts each site one time:
  1. Epoch AI's US site tracker (dated capacity steps for each campus; CC BY 4.0).
  2. The lab-chain campuses of supply/chains (company dates for phases that Epoch dates later, or does not track).
  3. The on-site power projects of supply/turbines (equipment for sites that Epoch does not track).
It then compares the named capacity with the gap model (grid hookups by region, on-site load) for 2026, 2027 and 2028.
All values are facility MW or GW. No web access. Classes and matches set by hand below are estimates [E].
"""
import csv, json, os, re, sys, collections, datetime
from decimal import Decimal, ROUND_HALF_UP

edir = sys.argv[1]
out_dir = sys.argv[2] if len(sys.argv) > 2 else "sites/out"
html_path = sys.argv[3] if len(sys.argv) > 3 else "report/site_ledger_2027.html"
YEARS = (2026, 2027, 2028)

def J(p): return json.load(open(p, encoding="utf-8"))
def fl(x):
    try: return float(x)
    except (TypeError, ValueError): return 0.0
def hu(x, nd=1):
    q = Decimal(1).scaleb(-nd)
    return str(Decimal(str(x)).quantize(q, rounding=ROUND_HALF_UP))
def gw(mw, nd=1): return hu(mw / 1000.0, nd).replace("-", "−")
def pct(a, b): return hu(100.0 * a / b, 0) + "%" if b else "n/a"

# ---------- model values ----------
G = J("model/results/gap_results_v4.json")
GRID = J("supply/grid/out/grid_balance.json")
TURB = J("supply/turbines/out/turbines_balance.json")
CHAINS = J("supply/chains/out/chains_balance.json")
base = {r["year"]: r for r in G["base"]}
MODEL = {y: dict(grid=base[y]["grid"], onsite=base[y]["btm_load"], total=base[y]["total_on"], ob=base[y]["ob"][1]) for y in YEARS}
REGIONS = ["PJM", "ERCOT", "MISO", "SERC", "WECC", "SPP", "NY/NE"]
REG_MODEL = {y: {k: GRID["regions"][k][str(y)] for k in REGIONS} for y in YEARS}

# ---------- 1. Epoch sites ----------
src = open("sites/site_rollup.py", encoding="utf-8").read(); ns = {}
exec(src[src.index("ISO = {"):src.index("f = lambda")], ns)          # this repo's own region map and buyer groups
ISO, group = ns["ISO"], ns["group"]
EPOCH_REGION = {"PJM": "PJM", "ERCOT": "ERCOT", "Texas off-grid": "ERCOT", "MISO": "MISO", "SERC/TVA": "SERC", "SPP": "SPP",
                "WECC": "WECC", "WECC (off-grid)": "WECC", "NYISO": "NY/NE"}
# [E] Supply class of the phases that open in 2026-2028. "on-site" = power made at the site is the main supply.
# "both" = on-site plant and grid service; the split is not public.
SUPPLY = {"Crusoe Abilene Expansion": ("on-site", "about 19 aeroderivative turbines, 933 MW permit"),
          "Meta Bowling Green": ("on-site", "Williams on-site gas plant"),
          "OpenAI Stargate Milam": ("on-site", "SB Energy on-site power"),
          "Colossus 2": ("both", "Southaven gas turbines and TVA grid"),
          "Colossus 1": ("both", "gas turbines and TVA grid"),
          "Meta Prometheus": ("both", "Williams on-site gas (Socrates) and AEP grid"),
          "OpenAI Stargate Abilene": ("both", "grid service and an on-site gas plant")}
def clean(s): return re.sub(r"\s*#\w+", "", s or "").strip()
STATE_FIX = {"Google Mesa": "AZ", "Amazon Madison Mega Site": "MS", "Google Kansas City East": "MO", "AWS New Albany": "OH", "Meta Kuna": "ID",
             "Amazon Ridgeland": "MS", "Google Storey County": "NV", "Google Papillion": "NE", "Microsoft-Nebius New Jersey": "NJ", "Stream Phoenix": "AZ",
             "Anthropic Barber Lake": "TX", "OpenAI Stargate Michigan": "MI", "OpenAI Stargate Milam": "TX", "OpenAI Stargate New Mexico": "NM",
             "OpenAI Stargate Wisconsin": "WI"}
def state(addr, name=""):
    m = re.findall(r",\s*([A-Z]{2})\b", addr or "")
    return m[-1] if m else STATE_FIX.get(name, "")
dc = {r["Name"]: r for r in csv.DictReader(open(f"{edir}/data_centers.csv", encoding="utf-8")) if r["Country"] == "United States"}
tl = collections.defaultdict(list)
for t in csv.DictReader(open(f"{edir}/data_center_timelines.csv", encoding="utf-8")):
    if t["Date"] and t["Data center"] in dc: tl[t["Data center"]].append((t["Date"], fl(t["Power (MW)"])))
_zip = f"{edir}/data_centers.zip"                                   # the download time of the archive is the date of the pull
pull = datetime.date.fromtimestamp(os.path.getmtime(_zip if os.path.exists(_zip) else f"{edir}/data_centers.csv")).isoformat()
def at(name, cut):
    prior = [p for d, p in sorted(tl[name]) if d <= cut]
    return prior[-1] if prior else 0.0
def step_date(name, year):
    ds = [d for d, p in sorted(tl[name]) if d[:4] == str(year) and p > at(name, f"{year-1}-12-31")]
    return ds[-1] if ds else ""
rows = []
for name, r in dc.items():
    end = {y: at(name, f"{y}-12-31") for y in (2025,) + YEARS}
    add = {y: end[y] - end[y - 1] for y in YEARS}
    iso = ISO.get(name, "?")
    if name in SUPPLY: sup, why = SUPPLY[name]
    elif "off-grid" in iso: sup, why = "on-site", "off-grid site (tracker class)"
    else: sup, why = "grid", clean(r["Energy companies"])[:50]
    rows.append(dict(kind="tracked site", name=name, state=state(r["Address"], name), region=EPOCH_REGION.get(iso, "?"),
                     buyer=group(dict(owner=clean(r["Owner"]), users=clean(r["Users"]), name=name)), supply=sup, supply_note=why,
                     add={y: add[y] for y in YEARS}, date_2027=step_date(name, 2027), end_2028=end[2028],
                     basis="Epoch AI timeline", exp_2027=None, np_2027=None, note=""))
by_name = {r["name"]: r for r in rows}

# change against the pull that the models used (sites/out/epoch_us_sites.tsv)
changes = []
for o in csv.DictReader(open("sites/out/epoch_us_sites.tsv", encoding="utf-8"), delimiter="\t"):
    if o["name"] in by_name:
        for y in YEARS:
            new = at(o["name"], f"{y}-12-31"); old = fl(o[f"mw_e{y % 100}"])
            if abs(new - old) >= 1: changes.append(dict(site=o["name"], year_end=y, old_mw=round(old), new_mw=round(new)))
for c in changes: by_name[c["site"]]["note"] = "Tracker dates changed after the models ran."

# ---------- 2. lab-chain campuses: phases that the tracker dates later, or sites that it does not track ----------
ch = {s["id"]: s for s in CHAINS["sites"]}
CHAIN_1TO1 = {"shackelford": "OpenAI Stargate Shackelford", "crusoe_abilene_ms": "Crusoe Abilene Expansion", "cw_ellendale": "CoreWeave Ellendale ND",
              "lake_mariner": "Anthropic Lake Mariner", "river_bend_1": "Anthropic River Bend", "colossus2": "Colossus 2",
              "lordstown": "OpenAI Stargate Lordstown", "barber_lake": "Anthropic Barber Lake"}
for cid, nm in CHAIN_1TO1.items(): by_name[nm]["exp_2027"] = ch[cid]["exp_add_2027_gw"] * 1000.0
# (campus id, tracker name or None, state, region, supply). [E] Hawesville: the former smelter takes MISO power through Big Rivers.
PHASES = [("saline", "OpenAI Stargate Michigan", "MI", "MISO", "grid"), ("port_washington", "OpenAI Stargate Wisconsin", "WI", "MISO", "grid"),
          ("milam", "OpenAI Stargate Milam", "TX", "ERCOT", "on-site"), ("jupiter", "OpenAI Stargate New Mexico", "NM", "WECC", "on-site"),
          ("hawesville", None, "KY", "MISO", "grid")]
for cid, nm, st, reg, sup in PHASES:
    s = ch[cid]; p27 = s["plan_add_2027_gw"] * 1000.0
    a28 = -p27 if nm else s["plan_add_2028_gw"] * 1000.0          # a tracked site: the tracker counts the same MW in 2028
    rows.append(dict(kind="company-dated phase", name=s["name"].split(" (")[0] + (" - first phase" if nm else ""), state=st, region=reg,
                     buyer="OpenAI and its cloud partners" if "OpenAI" in s["chain_share_mode"] else "Anthropic (Amazon, Google, Fluidstack)",
                     supply=sup, supply_note=s["power"], add={2026: 0.0, 2027: p27, 2028: a28}, date_2027="", end_2028=None,
                     basis="company dates (lab-chain ledger)", exp_2027=s["exp_add_2027_gw"] * 1000.0, np_2027=None,
                     note=("The tracker dates the full campus in 2028." if nm else "The tracker does not list this site.")))

# ---------- 3. on-site power projects (equipment view) ----------
# (text that starts the project name, class, tracked sites that it serves, state, region, share of the row for this entry)
PROJ = [("OpenAI/Oracle/Vantage Frontier", "match", ["OpenAI Stargate Shackelford"], "TX", "ERCOT", 1.0),
        ("Oracle/OpenAI Project Jupiter", "match", ["OpenAI Stargate New Mexico"], "NM", "WECC", 1.0),
        ("Crusoe Abilene expansion", "match", ["Crusoe Abilene Expansion"], "TX", "ERCOT", 1.0),
        ("Crusoe / Bergen", "group", [], "", "", 1.0), ("E-Finity / Bergen", "group", [], "", "", 1.0),
        ("Liberty / PowerBridge", "site", [], "TX", "ERCOT", 1.0), ("Meta El Paso", "site", [], "TX", "WECC", 1.0),
        ("Anthropic (ERock", "site", [], "TX", "ERCOT", 1.0), ("Microsoft other BTM", "group", [], "", "", 1.0),
        ("Google Armstrong County", "match", ["Goodnight"], "TX", "ERCOT", 930.0 / 1830.0),
        ("Google Armstrong County", "site", [], "WY", "WECC", 900.0 / 1830.0),
        ("xAI Mississippi", "match", ["Colossus 2"], "MS", "SERC", 1.0), ("Meta and Williams", "match", ["Meta Prometheus", "Meta Bowling Green"], "OH", "PJM", 1.0),
        ("Joule Utah", "site", [], "UT", "WECC", 1.0), ("AIP Monarch", "site", [], "WV", "PJM", 1.0),
        ("Wartsila US", "group", [], "", "", 1.0), ("Nexus Hubbard", "site", [], "TX", "ERCOT", 1.0),
        ("Bloom sites outside Jupiter", "group", [], "", "", 1.0), ("Fermi America, Pacifico", "group", [], "", "", 1.0),
        ("Long tail", "tail", [], "", "", 1.0),
        ("xAI Southaven", "match", ["Colossus 2"], "MS", "SERC", 1.0), ("Chevron / Microsoft Project Kilby", "site", [], "TX", "ERCOT", 1.0),
        ("Homer City", "site", [], "PA", "PJM", 1.0), ("Google Wyoming", "site", [], "WY", "WECC", 1.0),
        ("Others (Pacifico", "group", [], "", "", 1.0)]
turb_rows = TURB["project_lens"]["rows"] + TURB["heavy_duty_btm"]["projects"]
equip = {y: collections.defaultdict(float) for y in (2027, 2028)}        # nameplate MW by class
used = set()
for key, cls, match, st, reg, share in PROJ:
    hit = [t for t in turb_rows if t["project"].startswith(key)]
    assert len(hit) == 1, key
    t = hit[0]; used.add(t["project"])
    np_ = {y: t[str(y)][1] * 1000.0 * share for y in (2027, 2028)}
    for y in (2027, 2028): equip[y][cls] += np_[y]
    if cls == "match":
        for nm in match: by_name[nm]["np_2027"] = (by_name[nm]["np_2027"] or 0.0) + np_[2027] / len(match)
        continue
    nm = t["project"] if share == 1.0 else "Google Wyoming fuel cells (Bloom, 900 MW)"
    kind = {"site": "on-site project", "group": "on-site group", "tail": "on-site long tail"}[cls]
    rows.append(dict(kind=kind, name=nm, state=st, region=reg, buyer="", supply="on-site", supply_note="equipment orders (on-site power ledger)",
                     add={2026: 0.0, 2027: np_[2027] / MODEL[2027]["ob"], 2028: np_[2028] / MODEL[2028]["ob"]}, date_2027="", end_2028=None,
                     basis="equipment energized, median, nameplate / overbuild ratio", exp_2027=None, np_2027=np_[2027],
                     note={"site": "The tracker does not date this site.", "group": "A maker or a buyer is named. No single site.",
                           "tail": "No names."}[cls]))
assert used == {t["project"] for t in turb_rows}, "an on-site project row has no class"

# ---------- roll-ups ----------
NAMED = ("tracked site", "company-dated phase", "on-site project")
def tot(y, kinds, **flt):
    return sum(r["add"][y] for r in rows if r["kind"] in kinds and all(r[k] == v for k, v in flt.items()))
summary = {}
for y in YEARS:
    ep = tot(y, ("tracked site",)); ph = tot(y, ("company-dated phase",)); pr = tot(y, ("on-site project",))
    named = ep + ph + pr; m = MODEL[y]["total"][1] * 1000.0
    summary[y] = dict(model_total_gw=MODEL[y]["total"], tracker_mw=round(ep), tracker_share=round(ep / m, 4), company_phase_mw=round(ph),
                      onsite_project_mw=round(pr), named_mw=round(named), named_share=round(named / m, 4), not_named_mw=round(m - named),
                      onsite_group_mw=round(tot(y, ("on-site group",))), onsite_tail_mw=round(tot(y, ("on-site long tail",))))
regions = {}
for y in YEARS:
    regions[y] = {}
    for k in REGIONS:
        g_ = tot(y, NAMED, region=k, supply="grid"); b_ = tot(y, NAMED, region=k, supply="both"); p50 = REG_MODEL[y][k][1] * 1000.0
        regions[y][k] = dict(model_grid_gw=REG_MODEL[y][k], named_grid_mw=round(g_), named_both_mw=round(b_), share=round(g_ / p50, 3),
                             share_with_both=round((g_ + b_) / p50, 3),
                             sites=sum(1 for r in rows if r["kind"] in NAMED and r["region"] == k and r["supply"] in ("grid", "both") and r["add"][y] > 0))
lines = {}
for y in YEARS:
    g_ = tot(y, NAMED, supply="grid"); o_ = tot(y, NAMED, supply="on-site"); b_ = tot(y, NAMED, supply="both")
    lines[y] = dict(model_grid_gw=MODEL[y]["grid"], model_onsite_gw=MODEL[y]["onsite"], named_grid_mw=round(g_), named_onsite_mw=round(o_),
                    named_both_mw=round(b_), grid_share=[round(g_ / (MODEL[y]["grid"][1] * 1000), 3), round((g_ + b_) / (MODEL[y]["grid"][1] * 1000), 3)],
                    onsite_share=[round(o_ / (MODEL[y]["onsite"][1] * 1000), 3), round((o_ + b_) / (MODEL[y]["onsite"][1] * 1000), 3)])
equip_view = {}
for y in (2027, 2028):
    e = equip[y]; ob = MODEL[y]["ob"]; t_ = sum(e.values())
    equip_view[y] = dict(overbuild_ratio=ob, model_nameplate_gw=G["checks"]["ws20_btm_np_p50"][y - 2026],
                         nameplate_mw={k: round(v) for k, v in e.items()}, nameplate_sum_mw=round(t_),
                         single_site_share=round((e["match"] + e["site"]) / t_, 3), group_share=round(e["group"] / t_, 3), tail_share=round(e["tail"] / t_, 3),
                         single_site_load_mw=round((e["match"] + e["site"]) / ob))
halves = collections.OrderedDict()
for name in dc:
    prev = 0.0
    for d, p in sorted(tl[name]):
        if p != prev:
            k = f"{d[:4]} H{1 if int(d[5:7]) <= 6 else 2}"; halves[k] = halves.get(k, 0.0) + p - prev; prev = p
halves = {k: round(v) for k, v in sorted(halves.items()) if "2025" <= k[:4] <= "2028"}
ws18 = dict(plan_2027_gw=round(sum(s["plan_add_2027_gw"] for s in CHAINS["sites"]), 2), expected_2027_gw=round(sum(s["exp_add_2027_gw"] for s in CHAINS["sites"]), 2))
# power switched on at which chips and usable power are equal in 2027 (median): usable = on x AI share + lag credit + reuse
b27 = base[2027]; fixed = b27["power_ai"][1] - b27["total_on"][1] * b27["ai_share"][1]
breakeven = (b27["chip_us"][1] - fixed) / b27["ai_share"][1]
out = dict(about="Named-site ledger. Facility MW added in each calendar year, against gap model v4.11 (base case).", tracker_pull_date=pull,
           sites_in_tracker=len(dc), changes_since_model_pull=changes, summary=summary, lines=lines, regions=regions, onsite_equipment_view=equip_view,
           tracker_steps_by_half_year_mw=halves, lab_chain_campuses=ws18,
           breakeven_2027=dict(power_switched_on_gw=round(breakeven, 1), base_gw=b27["total_on"][1], chips_gw=b27["chip_us"][1], usable_power_gw=b27["power_ai"][1]))
json.dump(out, open(f"{out_dir}/site_ledger.json", "w", encoding="utf-8"), indent=1)

order = {k: i for i, k in enumerate(("tracked site", "company-dated phase", "on-site project", "on-site group", "on-site long tail"))}
rows.sort(key=lambda r: (order[r["kind"]], -r["add"][2027], -r["add"][2028], r["name"]))
cols = ["kind", "name", "state", "region", "buyer", "supply", "supply_note", "add_2026_mw", "add_2027_mw", "add_2028_mw", "tracker_step_date_2027",
        "expected_2027_mw_after_slips", "onsite_equipment_2027_nameplate_mw", "basis", "note"]
with open(f"{out_dir}/site_ledger.tsv", "w", encoding="utf-8") as fo:
    fo.write("\t".join(cols) + "\n")
    for r in rows:
        o = lambda v: "" if v is None else str(round(v))
        fo.write("\t".join([r["kind"], r["name"], r["state"], r["region"], r["buyer"], r["supply"], r["supply_note"], o(r["add"][2026]), o(r["add"][2027]),
                            o(r["add"][2028]), r["date_2027"], o(r["exp_2027"]), o(r["np_2027"]), r["basis"], r["note"]]) + "\n")

# ---------- HTML page ----------
def esc(s): return str(s).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
def table(head, body, num=()):
    h = "".join(f"<th{' class=n' if i in num else ''}>{esc(c)}</th>" for i, c in enumerate(head))
    b = "".join("<tr>" + "".join(f"<td{' class=n' if i in num else ''}>{c}</td>" for i, c in enumerate(r)) + "</tr>" for r in body)
    return f"<div class=tw><table><thead><tr>{h}</tr></thead><tbody>{b}</tbody></table></div>"
def rng(v): return f"{hu(v[1])} <span class=r>({hu(v[0])} to {hu(v[2])})</span>"
S = summary; _by = collections.OrderedDict()
for c in changes: _by.setdefault(c["site"], []).append(f"{c['old_mw']:,} MW became {c['new_mw']:,} MW at the end of {c['year_end']}")
chg = "; ".join(f"{k}: {', and '.join(v)}" for k, v in _by.items())
t_sum = table(["", "2026", "2027", "2028"],
    [["Model: power switched on, GW (median, with the 10th to 90th percentile range)"] + [rng(MODEL[y]["total"]) for y in YEARS],
     ["Tracked sites, on the tracker's dates, GW"] + [gw(S[y]["tracker_mw"]) for y in YEARS],
     ["Share of the model's median"] + [pct(S[y]["tracker_mw"], MODEL[y]["total"][1] * 1000) for y in YEARS],
     ["Phases that companies date earlier than the tracker, GW"] + [gw(S[y]["company_phase_mw"]) for y in YEARS],
     ["On-site power projects at sites that the tracker does not date, GW of load"] + ["n/a"] + [gw(S[y]["onsite_project_mw"]) for y in (2027, 2028)],
     ["<b>All named sites, GW</b>"] + [f"<b>{gw(S[y]['named_mw'])}</b>" for y in YEARS],
     ["<b>Share of the model's median</b>"] + [f"<b>{pct(S[y]['named_mw'], MODEL[y]['total'][1] * 1000)}</b>" for y in YEARS],
     ["No named site, GW"] + [gw(S[y]["not_named_mw"]) for y in YEARS]], num=(1, 2, 3))
R = regions[2027]; L = lines[2027]
t_reg = table(["Region", "Model, GW", "Named sites on the grid, GW", "Share of the median", "Named sites", "Sites with both supplies, GW", "2026: named GW of model GW"],
    [[k, rng(R[k]["model_grid_gw"]), gw(R[k]["named_grid_mw"], 2), pct(R[k]["named_grid_mw"], R[k]["model_grid_gw"][1] * 1000), R[k]["sites"],
      gw(R[k]["named_both_mw"], 2) if R[k]["named_both_mw"] else "",
      f"{gw(regions[2026][k]['named_grid_mw'], 2)} of {hu(regions[2026][k]['model_grid_gw'][1])}"] for k in REGIONS] +
    [["<b>All regions</b>", f"<b>{rng(MODEL[2027]['grid'])}</b>", f"<b>{gw(L['named_grid_mw'], 2)}</b>", f"<b>{pct(L['named_grid_mw'], MODEL[2027]['grid'][1] * 1000)}</b>",
      sum(R[k]["sites"] for k in REGIONS), gw(L["named_both_mw"], 2), f"{gw(lines[2026]['named_grid_mw'], 2)} of {hu(MODEL[2026]['grid'][1])}"]], num=(1, 2, 3, 4, 5, 6))
pj = J("supply/grid/inputs/grid_inputs.json")["pjm"]; pk = GRID["pjm"]["july_dc_peak_gw"]
BASIS = {
 "PJM": f"Utilities gave PJM their data-center load plans in September 2026. The model starts from a July peak of {hu(pk['2026'][1])} GW in 2026. It adds {hu(pj['inc_2027_mw'][1] / 1000)} GW for 2027 and {hu(pj['inc_2028_mw'][1] / 1000)} GW for 2028, after a cut to the plans. Connected capacity in 2027 is the mean of the two increases, divided by {hu(pj['u_peak'][1], 2)} (peak load for each GW of connected capacity).",
 "ERCOT": "ERCOT approved 9.5 GW of large loads to energize. In October 2026, 5.1 GW of this drew power. ERCOT stopped new energizations of loads of 75 MW or more on 3 August 2026. The audit of 10 December 2026 shows 17 loads (6.6 GW) that completed all steps.",
 "MISO": "MISO forecasts 8 to 14 GW of data centers online in 2026 and 2027. Meter data for 2026 show much less. The model uses 30% to 50% of the forecast.",
 "SERC": "Georgia Power has 16.1 GW of committed large load. Construction started on 10.6 GW of this (third quarter of 2026). Southern expects 7 to 8 GW of large-load contracts through 2029.",
 "WECC": "Data centers are approximately 7% of the APS peak in 2026. SRP serves 10 new data-center customers (approximately 2 GW). Phoenix absorbed 442 MW in the first half of 2026 (JLL).",
 "SPP": "Evergy has approximately 2.6 GW of signed service agreements. EIA data show 0.8 GW of firm plants built for data centers in 2026.",
 "NY/NE": "Small. Some crypto sites change to AI.",
}
t_basis = table(["Region", "Model, GW", "What the model number comes from"], [[k, rng(R[k]["model_grid_gw"]), esc(BASIS[k])] for k in REGIONS], num=(1,))
E = equip_view[2027]; e27 = E["nameplate_mw"]
t_on = table(["On-site power in 2027", "Nameplate, GW", "Load, GW", "Share"],
    [["Model (base case)", hu(E["model_nameplate_gw"]), rng(MODEL[2027]["onsite"]), ""],
     ["Projects at one named site", gw(e27["match"] + e27["site"]), gw((e27["match"] + e27["site"]) / E["overbuild_ratio"]), pct(e27["match"] + e27["site"], E["nameplate_sum_mw"])],
     ["Rows that name a maker or a buyer, not one site", gw(e27["group"]), gw(e27["group"] / E["overbuild_ratio"]), pct(e27["group"], E["nameplate_sum_mw"])],
     ["Long tail, no names", gw(e27["tail"]), gw(e27["tail"] / E["overbuild_ratio"]), pct(e27["tail"], E["nameplate_sum_mw"])],
     ["Sum of the project list (medians)", gw(E["nameplate_sum_mw"]), gw(E["nameplate_sum_mw"] / E["overbuild_ratio"]), "100%"]], num=(1, 2, 3))
SHORT = {"OpenAI and its cloud partners": "OpenAI chain", "Anthropic (Amazon, Google, Fluidstack)": "Anthropic chain", "SpaceX (xAI)": "xAI"}
def cell_mw(v): return "" if v is None or abs(v) < 0.5 else f"{round(v):,}".replace("-", "−")
def led(kind, head, f, num):
    return table(head, [f(r) for r in rows if r["kind"] == kind and any(abs(r["add"][y]) >= 0.5 for y in YEARS)], num=num)
bold27 = lambda r: f"<b>{cell_mw(r['add'][2027])}</b>"
t_trk = led("tracked site", ["Site", "State", "Region", "Buyer group", "Supply", "2026", "2027", "2028", "Date of the 2027 step", "2027 after slips"],
            lambda r: [esc(r["name"]) + (" *" if r["note"] else ""), r["state"], r["region"], esc(SHORT.get(r["buyer"], r["buyer"])), esc(r["supply"]), cell_mw(r["add"][2026]), bold27(r),
                       cell_mw(r["add"][2028]), f"<span class=nw>{r['date_2027']}</span>", cell_mw(r["exp_2027"])], (5, 6, 7, 9))
t_ph = led("company-dated phase", ["Campus", "State", "Region", "Buyer group", "Supply", "2027", "2028", "2027 after slips", "Tracker"],
           lambda r: [esc(r["name"]), r["state"], r["region"], esc(SHORT.get(r["buyer"], r["buyer"])), esc(r["supply"]), bold27(r), cell_mw(r["add"][2028]), cell_mw(r["exp_2027"]) or "0",
                      esc(r["note"])], (5, 6, 7))
onh = ["Project", "State", "Nameplate in 2027, MW", "Load in 2027, MW", "Load in 2028, MW"]
onf = lambda r: [esc(r["name"]), r["state"], cell_mw(r["np_2027"]), bold27(r), cell_mw(r["add"][2028])]
t_pr = led("on-site project", onh, onf, (2, 3, 4))
t_gr = table(onh, [onf(r) for r in rows if r["kind"] in ("on-site group", "on-site long tail")], num=(2, 3, 4))
n_trk = sum(1 for r in rows if r["kind"] == "tracked site" and r["add"][2027] >= 0.5)
H = halves
html = f"""<!doctype html><html lang=en><head><meta charset=utf-8><meta name=viewport content="width=device-width,initial-scale=1">
<title>Named sites against the model: US power switched on in 2027</title><style>
body{{font:15px/1.5 -apple-system,Segoe UI,Roboto,Helvetica,Arial,sans-serif;color:#1c2330;background:#fff;margin:0}}
main{{max-width:1080px;margin:0 auto;padding:28px 20px 60px}} h1{{font-size:25px;line-height:1.25;margin:0 0 6px}} h2{{font-size:18px;margin:30px 0 8px}} h3{{font-size:15px;margin:20px 0 4px}} .nw{{white-space:nowrap}} th.n{{white-space:normal}}
p{{margin:8px 0}} .sub{{color:#5a6474}} .box{{background:#f4f6f9;border-left:4px solid #257de0;padding:12px 16px;margin:16px 0;border-radius:4px}}
.tw{{overflow-x:auto;margin:10px 0}} table{{border-collapse:collapse;width:100%;font-size:13.5px}} th,td{{padding:6px 8px;border-bottom:1px solid #e3e7ee;text-align:left;vertical-align:top}}
th{{background:#f4f6f9;font-weight:600}} .n{{text-align:right;font-variant-numeric:tabular-nums;white-space:nowrap}} .r{{color:#5a6474;font-size:12px}}
@media screen and (max-width:760px){{table{{min-width:640px}}}}
ul{{margin:6px 0 6px 20px;padding:0}} li{{margin:4px 0}} .foot{{color:#5a6474;font-size:12.5px;margin-top:28px}}
</style></head><body><main>
<h1>Named sites against the model: US power switched on in 2027</h1>
<p class=sub>Site tracker downloaded on {esc(pull)}. Model: gap model v4.11, base case. All values are facility power.</p>
<div class=box><p><b>Result.</b> A site-by-site build does not confirm the model's number. The model has {hu(MODEL[2027]['total'][1])} GW of power switched on in the US in 2027 (median). Named sites support {gw(S[2027]['named_mw'])} GW of this ({pct(S[2027]['named_mw'], MODEL[2027]['total'][1] * 1000)}). No public site list dates the other {gw(S[2027]['not_named_mw'])} GW.</p>
<p>The same site tracker shows {gw(S[2026]['tracker_mw'])} GW for 2026. The model has {hu(MODEL[2026]['total'][1])} GW for 2026, and meter data support that number. Thus the tracker shows {pct(S[2026]['tracker_mw'], MODEL[2026]['total'][1] * 1000)} of the 2026 number and {pct(S[2027]['tracker_mw'], MODEL[2027]['total'][1] * 1000)} of the 2027 number.</p>
<p>Chips become the limit in 2027 only if power switched on is more than approximately {hu(breakeven, 0)} GW. The model's median is {hu(b27['total_on'][1])} GW.</p></div>
<h2>1. Terms</h2><ul>
<li><b>Power switched on</b>: new data-center power that starts to operate in a calendar year. It is the sum of grid hookups and on-site load.</li>
<li><b>Grid hookups</b>: new data-center load that a utility connects to the grid.</li>
<li><b>On-site load</b>: data-center load that a power plant at the site supplies. Nameplate is the rated output of the plant. The model divides nameplate by {hu(MODEL[2027]['ob'], 2)} in 2027 to get load, because sites install spare units.</li>
<li><b>Tracked site</b>: a US campus in Epoch AI's public tracker ({len(dc)} sites). Epoch dates each capacity step from satellite images, permits and company statements.</li>
<li><b>Named site</b>: a tracked site, a phase that the company dates, or an on-site power project at one known site.</li></ul>
<h2>2. Named sites against the model, by year</h2>{t_sum}
<p>A company-dated phase moves capacity from 2028 to 2027. This is why its 2028 value is negative. The tracker steps by half-year are: {", ".join(f"{k}: {gw(v)} GW" for k, v in H.items())}.</p>
<h2>3. Grid hookups in 2027, by region</h2>{t_reg}
{t_basis}<p>The model's regional numbers come from utility and grid-operator data. Each one is a range that the analyst set from those data. They do not come from site lists. In 2026 the named sites were more than the model's number in some regions. A tracker step shows the full design power of a building on its first day. Metered load increases more slowly.</p>
<h2>4. On-site power in 2027</h2>{t_on}
<p>The model uses the equipment view for this line. The makers' delivery lists support {hu(TURB['comparison']['2027']['supply_lens_p10_p50_p90'][1])} GW of nameplate in 2027. The project list supports {hu(TURB['comparison']['2027']['project_lens_p10_p50_p90'][1])} GW in a simulation. The dates in the project list are estimates.</p>
<h2>5. The ledger: every named site and project</h2><p>Values are MW of facility power added in the calendar year. "2027 after slips" is the expected value from the lab-chain model, where that model includes the site.</p><h3>5a. Tracked sites with a capacity step in 2026, 2027 or 2028</h3><p>{n_trk} sites have a step in 2027. A star shows a site whose dates changed after the models ran.</p>{t_trk}<h3>5b. Phases that the company dates earlier than the tracker</h3><p>The tracker puts each of these campuses at its end date in 2028, or does not list it. The company plans show a first phase in 2027. The ledger moves that phase from 2028 to 2027.</p>{t_ph}<h3>5c. On-site power projects at one site that the tracker does not date</h3><p>The on-site power model gives the median nameplate that starts in each year. Load is nameplate divided by the overbuild ratio.</p>{t_pr}<h3>5d. On-site power with no single site</h3><p>These rows are not in the named-site total. Seven rows name a maker or a buyer, and the equipment goes to more than one site. The last row is a long tail with no names.</p>{t_gr}
<h2>6. Limits</h2><ul>
<li>The tracker follows large AI campuses. It does not follow most cloud regions, colocation buildings and smaller sites. Utilities serve many of these.</li>
<li>A tracker date is a plan. The lab-chain model expects {hu(ws18['expected_2027_gw'])} GW from {hu(ws18['plan_2027_gw'])} GW of planned 2027 capacity at its {len(CHAINS['sites'])} campuses.</li>
<li>The supply class of each site (grid, on-site, both) is an estimate. Four sites have both supplies, and the split is not public.</li>
<li>{("The tracker changed after the models ran. " + esc(chg) + ". The models still use the older dates.") if changes else "The tracker dates are the same as the dates that the models used."}</li></ul>
<p class=foot>Sources: Epoch AI, Frontier Data Centers (CC BY 4.0); this repository's grid, on-site power and lab-chain models. Files: sites/out/site_ledger.tsv and sites/out/site_ledger.json. Script: sites/site_ledger.py.</p>
</main></body></html>"""
open(html_path, "w", encoding="utf-8").write(html)

# ---------- console ----------
print("tracker pull date:", pull, "| sites:", len(dc), "| changes since the model pull:", changes)
for y in YEARS: print(y, json.dumps(summary[y]))
for y in YEARS: print(y, "lines", json.dumps(lines[y]))
print("regions 2027:", json.dumps({k: (v["model_grid_gw"][1], v["named_grid_mw"], v["named_both_mw"], v["share"], v["sites"]) for k, v in regions[2027].items()}))
print("regions 2026:", json.dumps({k: (v["model_grid_gw"][1], v["named_grid_mw"], v["named_both_mw"], v["share"]) for k, v in regions[2026].items()}))
print("on-site equipment 2027:", json.dumps(equip_view[2027]))
print("half-years:", halves, "| lab chains:", ws18, "| break-even 2027 GW:", round(breakeven, 1))
print("rows:", len(rows), collections.Counter(r["kind"] for r in rows))
