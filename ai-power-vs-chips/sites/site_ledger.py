"""Named-site ledger: how much of the model's "power switched on" has a named site behind it.

Usage: python3 -I sites/site_ledger.py <epoch_dir> [out_dir] [html_path]
  <epoch_dir>  a fresh download from sites/fetch_epoch.sh (data_centers.csv, data_center_timelines.csv)
  out_dir      default sites/out   -> site_ledger.tsv, site_ledger.json
  html_path    default report/site_ledger_2027.html

The ledger joins three lists and counts each site one time:
  1. Epoch AI's US site tracker (dated capacity steps for each campus; CC BY 4.0).
  2. The lab-chain campuses of supply/chains (company dates for phases that Epoch dates later, or does not track).
  3. The on-site power projects of supply/turbines (equipment for sites that Epoch does not track).
  4. Named sites from other public sources (sites/inputs/extra_sites.json).
It then compares the named capacity with the gap model (grid hookups by region, on-site load) for 2026, 2027 and 2028.
It also grades the 2027 and 2028 numbers by quality of evidence. The evidence is the named sites, the utility and grid-operator
documents (sites/inputs/utility_evidence.json) and the air permits of on-site plants (sites/inputs/onsite_permits.json).
It reads sites/out/texas_freeze_2028.json, sites/out/arrival_base_rates.json (on-time base rates) and sites/out/nerc_check.json (NERC's dated
forecasts by area, WP27) when they match its own numbers.
All values are facility MW or GW. No web access. Classes and matches set by hand below are estimates [E].
"""
import csv, json, os, re, sys, collections, datetime
from decimal import Decimal, ROUND_HALF_UP
import os as _os, sys as _sys  # noqa: E401  WP109: one rounding rule for every script
_sys.path.insert(0, _os.path.join(_os.path.dirname(_os.path.abspath(__file__)), "..", "lib"))
from hround import hround, hq, hfmt  # noqa: E402  (lib/hround.py: round half-up on a tie, as the doc does)


class KeepRaw(float):
    """WP109: a stored number that keeps its unrounded value: json writes the stored value, and a later step of
    this script reads the unrounded one with unr(), so each number is rounded once, from raw parts."""
    __slots__ = ("unr",)


def kr(x, nd):
    k = KeepRaw(hround(x, nd)); k.unr = float(x); return k


def unr(x):
    return getattr(x, "unr", x)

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
    return str(hq(Decimal(str(x)), q))
def gw(mw, nd=1): return hu(mw / 1000.0, nd).replace("-", "−")
def pct(a, b): return hu(100.0 * a / b, 0) + "%" if b else "n/a"
def pcs(raw, store):
    """A share, rounded half up once from the raw value (WP108); a share whose store sits on a rounding edge (x.5% as
    stored) shows one decimal, as the report shows it (WP105)."""
    d = Decimal(repr(float(raw))) * 100
    nd = 1 if (Decimal(repr(float(store))) * 100) % 1 == Decimal("0.5") else 0
    return str(hq(d, Decimal(1).scaleb(-nd))) + "%"

# ---------- model values ----------
G = J("model/results/gap_results_v4.json")
GRID = J("supply/grid/out/grid_balance.json")
TURB = J("supply/turbines/out/turbines_balance.json")
CHAINS = J("supply/chains/out/chains_balance.json")
base = {r["year"]: r for r in G["base"]}
MODEL = {y: dict(grid=base[y]["grid"], onsite=base[y]["btm_load"], total=base[y]["total_on"], ob=base[y]["ob"][1]) for y in YEARS}
REGIONS = ["PJM", "ERCOT", "MISO", "SERC", "WECC", "SPP", "NY/NE"]
REG_MODEL = {y: {k: GRID["regions"][k][str(y)] for k in REGIONS} for y in YEARS}
PJ = J("supply/grid/inputs/grid_inputs.json")["pjm"]
PERM = J("sites/inputs/onsite_permits.json"); UTIL = J("sites/inputs/utility_evidence.json"); EXTRA = J("sites/inputs/extra_sites.json")
PCLS = {(r["row"], r["part"]): r for r in PERM["rows"]}              # permit class of each row of the on-site project list

# ---------- 1. Epoch sites ----------
src = open("sites/site_rollup.py", encoding="utf-8").read(); ns = {}
exec(src[src.index("ISO = {"):src.index("f = lambda")], ns)          # this repo's own region map and buyer groups
ISO, group = ns["ISO"], ns["group"]
EPOCH_REGION = {"PJM": "PJM", "ERCOT": "ERCOT", "Texas off-grid": "ERCOT", "MISO": "MISO", "SERC/TVA": "SERC", "SPP": "SPP",
                "WECC": "WECC", "WECC (off-grid)": "WECC", "NYISO": "NY/NE"}
# [E] Supply class of the phases that open in 2026-2028. "on-site" = power made at the site is the main supply.
# "both" = on-site plant and grid service; the split is not public.
SUPPLY = {"Crusoe Abilene Expansion": ("on-site", "draft permit for 39 turbines, about 1,330 MW (TCEQ 182126)"),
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
                     basis="Epoch AI timeline", exp_2027=None, np_2027=None, note="", permit=""))
by_name = {r["name"]: r for r in rows}

# change against the pull that the models used (sites/out/epoch_us_sites.tsv)
changes = []
for o in csv.DictReader(open("sites/out/epoch_us_sites.tsv", encoding="utf-8"), delimiter="\t"):
    if o["name"] in by_name:
        for y in YEARS:
            new = at(o["name"], f"{y}-12-31"); old = fl(o[f"mw_e{y % 100}"])
            if abs(new - old) >= 1: changes.append(dict(site=o["name"], year_end=y, old_mw=hround(old), new_mw=hround(new)))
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
                     note=("The tracker dates the full campus in 2028." if nm else "The tracker does not list this site."),
                     permit={"jupiter": PCLS[("Oracle/OpenAI Project Jupiter", "")]["cls"]}.get(cid, "")))

# ---------- 2b. named sites from other public sources ----------
for s in EXTRA["sites"]:
    a = {y: s["it_mw"][str(y)] * EXTRA["facility_per_it"] for y in YEARS}
    if s["tracker_name"]:                                             # the tracker counts the same MW in 2028
        assert s["tracker_name"] in by_name, s["tracker_name"]
        a[2028] -= a[2027]
    rows.append(dict(kind="site from another source", name=s["name"], state=s["state"], region=s["region"], buyer=s["buyer"], supply=s["supply"],
                     supply_note=s["text"], add=a, date_2027="", end_2028=None, basis=f"{s['basis']}; IT load x {EXTRA['facility_per_it']}",
                     exp_2027=None, np_2027=None, permit="",
                     note=("The tracker dates this phase in 2028." if s["tracker_name"] else "The tracker does not list this site.")))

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
used = set(); perm_np = collections.defaultdict(float); perm_rows = []      # 2027 nameplate MW by permit class
perm_np28 = collections.defaultdict(float)                                 # 2028 nameplate MW by 2028 permit class
for key, cls, match, st, reg, share in PROJ:
    hit = [t for t in turb_rows if t["project"].startswith(key)]
    assert len(hit) == 1, key
    t = hit[0]; used.add(t["project"])
    np_ = {y: t[str(y)][1] * 1000.0 * share for y in (2027, 2028)}
    for y in (2027, 2028): equip[y][cls] += np_[y]
    part = ("Goodnight" if cls == "match" else "Wyoming") if key.startswith("Google Armstrong") else ""
    pc = PCLS[(key, part)]; perm_np[pc["cls"]] += np_[2027]; perm_np28[pc["cls_2028"]] += np_[2028]
    perm_rows.append(dict(project=t["project"] if share == 1.0 else {"Goodnight": "Google Armstrong County aeros (930 MW)",
                          "Wyoming": "Google Wyoming fuel cells (Bloom, 900 MW)"}[part], state=st, np27=np_[2027], cls=pc["cls"], why=pc["why"],
                          np28=np_[2028], cls28=pc["cls_2028"], why28=pc["why_2028"]))
    if cls == "match":
        for nm in match:
            by_name[nm]["np_2027"] = (by_name[nm]["np_2027"] or 0.0) + np_[2027] / len(match)
            by_name[nm]["permit"] = ", ".join(sorted(set(filter(None, by_name[nm]["permit"].split(", ") + [pc["cls"]]))))
        continue
    nm = t["project"] if share == 1.0 else "Google Wyoming fuel cells (Bloom, 900 MW)"
    kind = {"site": "on-site project", "group": "on-site group", "tail": "on-site long tail"}[cls]
    rows.append(dict(kind=kind, name=nm, state=st, region=reg, buyer="", supply="on-site", supply_note="equipment orders (on-site power ledger)",
                     add={2026: 0.0, 2027: np_[2027] / MODEL[2027]["ob"], 2028: np_[2028] / MODEL[2028]["ob"]}, date_2027="", end_2028=None,
                     basis="equipment energized, median, nameplate / overbuild ratio", exp_2027=None, np_2027=np_[2027], permit=pc["cls"],
                     note={"site": "The tracker does not date this site.", "group": "A maker or a buyer is named. No single site.",
                           "tail": "No names."}[cls]))
assert used == {t["project"] for t in turb_rows}, "an on-site project row has no class"
assert abs(sum(perm_np.values()) - sum(equip[2027].values())) < 1e-6 and set(perm_np) <= set(PERM["classes"])
assert abs(sum(perm_np28.values()) - sum(equip[2028].values())) < 1e-6 and set(perm_np28) <= set(PERM["classes_2028"])

# ---------- roll-ups ----------
NAMED = ("tracked site", "company-dated phase", "site from another source", "on-site project")
def tot(y, kinds, **flt):
    return sum(r["add"][y] for r in rows if r["kind"] in kinds and all(r[k] == v for k, v in flt.items()))
summary = {}
for y in YEARS:
    ep = tot(y, ("tracked site",)); ph = tot(y, ("company-dated phase",)); pr = tot(y, ("on-site project",)); ot = tot(y, ("site from another source",))
    named = ep + ph + ot + pr; m = MODEL[y]["total"][1] * 1000.0
    summary[y] = dict(model_total_gw=MODEL[y]["total"], tracker_mw=hround(ep), tracker_share=hround(ep / m, 4), company_phase_mw=hround(ph), other_source_mw=hround(ot),
                      onsite_project_mw=hround(pr), named_mw=hround(named), named_share=hround(named / m, 4), not_named_mw=hround(m - named),
                      onsite_group_mw=hround(tot(y, ("on-site group",))), onsite_tail_mw=hround(tot(y, ("on-site long tail",))))
regions = {}
for y in YEARS:
    regions[y] = {}
    for k in REGIONS:
        g_ = tot(y, NAMED, region=k, supply="grid"); b_ = tot(y, NAMED, region=k, supply="both"); p50 = REG_MODEL[y][k][1] * 1000.0
        regions[y][k] = dict(model_grid_gw=REG_MODEL[y][k], named_grid_mw=hround(g_), named_both_mw=hround(b_), share=hround(g_ / p50, 3),
                             share_with_both=hround((g_ + b_) / p50, 3),
                             sites=sum(1 for r in rows if r["kind"] in NAMED and r["region"] == k and r["supply"] in ("grid", "both") and r["add"][y] > 0))
lines = {}
for y in YEARS:
    g_ = tot(y, NAMED, supply="grid"); o_ = tot(y, NAMED, supply="on-site"); b_ = tot(y, NAMED, supply="both")
    lines[y] = dict(model_grid_gw=MODEL[y]["grid"], model_onsite_gw=MODEL[y]["onsite"], named_grid_mw=hround(g_), named_onsite_mw=hround(o_),
                    named_both_mw=hround(b_), grid_share=[hround(g_ / (MODEL[y]["grid"][1] * 1000), 3), hround((g_ + b_) / (MODEL[y]["grid"][1] * 1000), 3)],
                    onsite_share=[hround(o_ / (MODEL[y]["onsite"][1] * 1000), 3), hround((o_ + b_) / (MODEL[y]["onsite"][1] * 1000), 3)])
equip_view = {}
for y in (2027, 2028):
    e = equip[y]; ob = MODEL[y]["ob"]; t_ = sum(e.values())
    equip_view[y] = dict(overbuild_ratio=ob, model_nameplate_gw=G["checks"]["ws20_btm_np_p50"][y - 2026],
                         nameplate_mw={k: hround(v) for k, v in e.items()}, nameplate_sum_mw=hround(t_),
                         single_site_share=hround((e["match"] + e["site"]) / t_, 3), group_share=hround(e["group"] / t_, 3), tail_share=hround(e["tail"] / t_, 3),
                         single_site_load_mw=hround((e["match"] + e["site"]) / ob))
halves = collections.OrderedDict()
for name in dc:
    prev = 0.0
    for d, p in sorted(tl[name]):
        if p != prev:
            k = f"{d[:4]} H{1 if int(d[5:7]) <= 6 else 2}"; halves[k] = halves.get(k, 0.0) + p - prev; prev = p
halves = {k: hround(v) for k, v in sorted(halves.items()) if "2025" <= k[:4] <= "2028"}
ws18 = dict(plan_2027_gw=hround(sum(s["plan_add_2027_gw"] for s in CHAINS["sites"]), 2), expected_2027_gw=hround(sum(s["exp_add_2027_gw"] for s in CHAINS["sites"]), 2))
# power switched on at which chips and usable power are equal in 2027 (median): usable = on x AI share + lag credit + reuse
b27 = base[2027]; fixed = b27["power_ai"][1] - b27["total_on"][1] * b27["ai_share"][1]
breakeven = (b27["chip_us"][1] - fixed) / b27["ai_share"][1]

# ---------- evidence grades for 2027 ----------
# Grade 1: a named site with a 2027 date; an on-site plant also has an issued permit. Grade 2: a utility or grid-operator document gives firm
# load with a 2027 date; or the owner of an on-site plant gives a 2027 date under a customer contract. Grade 3: a document with no 2027 date;
# or a permit that is not final, or that has no tenant. Grade 4: no document. The classes are the analyst's [E].
Y = 2027; ob27 = MODEL[Y]["ob"]; grid_p50 = MODEL[Y]["grid"][1]; on_p50 = MODEL[Y]["onsite"][1]; tot_p50 = MODEL[Y]["total"][1]
CLS = sorted(PERM["classes"]); CLS_GRADE = {"P1": 1, "P2": 2, "P3": 3, "P4": 3, "P5": 4, "P6": 4}
np_sum = sum(perm_np.values())
pool = {c: sum(p["nameplate_mw"] for p in PERM["permits"] if p["cls"] == c and p["status"] != "none found") for c in CLS}
onsite_cls = {c: dict(text=PERM["classes"][c], grade=CLS_GRADE[c], project_list_nameplate_mw=hround(perm_np[c]), share=hround(perm_np[c] / np_sum, 4),
                      load_gw=hround(on_p50 * perm_np[c] / np_sum, 3), permits_found_mw=pool[c]) for c in CLS}
pjm_u = UTIL["regions"]["PJM"]["utilities"]
f27 = sum(u["y2027"] - u["y2026"] for u in pjm_u if u["exact_2027"]); f27 = [f27, f27 + sum(u["y2027"] for u in pjm_u if not u["exact_2027"])]
f28 = sum(u["y2028"] - u["y2027"] for u in pjm_u)
pjm_doc = [(f + f28) / 2.0 / PJ["u_peak"][1] / 1000.0 for f in f27]      # the model's own conversion: mean of two summer increases / peak use
grid_ev = {}; g_grid = {1: 0.0, 2: 0.0, 3: 0.0, 4: 0.0}
for k in REGIONS:
    u = UTIL["regions"][k]; m = REG_MODEL[Y][k][1] * 1000.0; named = tot(Y, NAMED, region=k, supply="grid"); cap = min(named, m); rem = m - cap
    doc = pjm_doc if k == "PJM" else u.get("dated_2027_gw") or ([u["undated_gw"]] * 2 if "undated_gw" in u else None)
    grade = {"dated": 2, "undated": 3, "named": 4}[u["kind"]]          # grade of the part with no named site
    g_grid[1] += cap; g_grid[grade] += rem
    grid_ev[k] = dict(kind=u["kind"], model_gw=REG_MODEL[Y][k], named_mw=hround(named), named_counted_mw=hround(cap), no_named_site_mw=hround(rem),
                      grade_of_the_part_with_no_named_site=grade if rem >= 50 else None, document_gw=[hround(x, 1) for x in doc] if doc else None,
                      model_share_of_document=[hround(m / 1000.0 / x, 3) for x in reversed(doc)] if doc else None)
median_diff = grid_p50 * 1000.0 - sum(REG_MODEL[Y][k][1] for k in REGIONS) * 1000.0   # the median of the total is not the sum of the regional medians
assert median_diff >= 0, "the regional medians are more than the total: change the grade-4 line"
g_grid[4] += median_diff
g_on = {g: sum(on_p50 * 1000.0 * perm_np[c] / np_sum for c in CLS if CLS_GRADE[c] == g) for g in (1, 2, 3, 4)}
# WP117: the median of the total is not the sum of the medians of its two lines (by up to 0.2 GW at other seeds and
# links, rebuild/out/ontime_check.md); grade 4 takes the difference, as in 2028. At the stored seed it is 0.0
total_diff = (tot_p50 - grid_p50 - on_p50) * 1000.0
grades = {g: dict(grid_gw=kr(g_grid[g] / 1000.0, 3), onsite_gw=kr(g_on[g] / 1000.0, 3),
                  total_gw=kr((g_grid[g] + g_on[g] + (total_diff if g == 4 else 0.0)) / 1000.0, 3),
                  share=hround((g_grid[g] + g_on[g] + (total_diff if g == 4 else 0.0)) / 1000.0 / tot_p50, 4)) for g in (1, 2, 3, 4)}
assert unr(grades[4]["total_gw"]) > 0, "grade 4 cannot take the difference between the 2027 total and its two lines"
assert abs(sum(v["total_gw"] for v in grades.values()) - tot_p50) < 0.02, "the grades do not sum to the model's total"
xai = [p for p in PERM["permits"] if p["id"] == "southaven"][0]
p1_2027 = [pool["P1"] - xai["nameplate_mw"] * xai["ran_before_permit_share"], float(pool["P1"])]     # part of the xAI plant ran before 2027
need_load = breakeven - grid_p50; need_np = need_load * ob27
tx_np = sum(r["np27"] for r in perm_rows if r["state"] == "TX")
TX_SHARE_RAW = (REG_MODEL[Y]["ERCOT"][1] + tx_np / 1000.0 / ob27) / tot_p50   # WP108: the page's share rounds once from this
sp = [c for c in UTIL["cross_checks"] if c["source"].startswith("S&P")][0]; jll = [c for c in UTIL["cross_checks"] if c["source"].startswith("JLL")][0]
cv = PERM["trackers"][0]
def scen(k): return {r["year"]: r for r in G["scenarios"][k]}[Y]
evidence = dict(
    about="Grades of evidence for the model's 2027 power switched on. GW of facility power. Classes set by hand [E].",
    grades=grades, grid_by_region=grid_ev, median_difference_gw=hround(median_diff / 1000.0, 3),
    total_median_difference_gw=hround(total_diff / 1000.0, 3), onsite_by_permit_class=onsite_cls,
    onsite_rows=[dict(project=r["project"], state=r["state"], nameplate_2027_mw=hround(r["np27"]), permit_class=r["cls"], why=r["why"]) for r in perm_rows],
    pjm=dict(filed_peak_increase_2027_mw=f27, filed_peak_increase_2028_mw=f28, model_peak_increase_mw=[PJ["inc_2027_mw"][1], PJ["inc_2028_mw"][1]],
             filed_as_capacity_2027_gw=[hround(x, 2) for x in pjm_doc], peak_use=PJ["u_peak"][1]),
    breakeven=dict(power_switched_on_gw=hround(breakeven, 2), grid_median_gw=grid_p50, onsite_load_needed_gw=hround(need_load, 2), onsite_nameplate_needed_gw=hround(need_np, 2),
                   permits_issued_with_tenant_and_date_gw=[hround(x / 1000.0, 2) for x in p1_2027], owner_dated_gw=hround(pool["P2"] / 1000.0, 2),
                   more_needed_gw=[hround(need_np - (p1_2027[1] + pool["P2"]) / 1000.0, 2), hround(need_np - (p1_2027[0] + pool["P2"]) / 1000.0, 2)],
                   pending_permits_gw=hround(pool["P4"] / 1000.0, 2)),
    texas=dict(ercot_grid_gw=REG_MODEL[Y]["ERCOT"][1], onsite_nameplate_mw=hround(tx_np), onsite_load_gw=hround(tx_np / 1000.0 / ob27, 2),
               total_gw=hround(REG_MODEL[Y]["ERCOT"][1] + tx_np / 1000.0 / ob27, 2), share=hround((REG_MODEL[Y]["ERCOT"][1] + tx_np / 1000.0 / ob27) / tot_p50, 3)),
    cross_checks=dict(sp_facility_gw={str(y): [hround(sp["values_gw"][str(y)] * f, 1) for f in sp["facility_per_it"]] for y in YEARS},
                      sp_growth_2027=hround(sp["values_gw"]["2027"] / sp["values_gw"]["2026"], 2), model_growth_2027=hround(tot_p50 / MODEL[2026]["total"][1], 2),
                      cleanview_starts_2027_gw=[hround(x - cv["operating_gw"], 1) for x in cv["cumulative_end_2027_gw"]], model_onsite_nameplate_2027_gw=G["checks"]["ws20_btm_np_p50"][1],
                      jll_share_needed_by_end_2028=hround((tot_p50 + MODEL[2028]["total"][1]) / EXTRA["facility_per_it"] / jll["values_gw"]["under_construction"], 3)),
    scenarios={k: {f: scen(k).get(f) for f in ("total_on", "btm_load", "power_ai", "chip_us", "gap", "p_chips_bind")} for k in ("texas_freeze", "ercot_pause_mid2027", "power_at_gov_pace", "onsite_tracker_pace")},
    weighted_chance_chips_limit_2027=G["weighted"]["2027"])

# ---------- evidence grades for 2028 ----------
# The same four grades with a 2028 date in place of a 2027 date. Region kinds: "kind_2028" in utility_evidence.json. Permit classes:
# "cls_2028" in onsite_permits.json. A document with no year, or with load by the end of 2028 (not by year), counts only for the part that
# is left after the model's 2027 number in the same region. Load above the low end of a document has no document (grade 4). The classes
# are the analyst's [E].
Y8 = 2028; grid8 = MODEL[Y8]["grid"][1]; on8 = MODEL[Y8]["onsite"][1]; tot8 = MODEL[Y8]["total"][1]; ob28 = MODEL[Y8]["ob"]
CLS8 = sorted(PERM["classes_2028"]); np8_sum = sum(perm_np28.values())
pjm_doc8 = f28 / PJ["u_peak"][1] / 1000.0        # the filings stop at 2028: the 2029 increase is taken as equal to the 2028 increase [E]
grid_ev8 = {}; g8 = {1: 0.0, 2: 0.0, 3: 0.0, 4: 0.0}
for k in REGIONS:
    u = UTIL["regions"][k]; m = REG_MODEL[Y8][k][1] * 1000.0; m27 = REG_MODEL[2027][k][1]; kind = u["kind_2028"]
    named = tot(Y8, NAMED, region=k, supply="grid"); cap = max(0.0, min(named, m)); rem = m - cap
    cum8 = kind == "dated" and k != "PJM"                                # outside PJM a 2028 date comes from load by the end of 2028, not by year
    if kind == "dated" and not cum8:
        doc = [pjm_doc8, pjm_doc8]
    elif cum8:                                                           # the part left after the model's 2027 number in the region
        assert "dated_by_end_2028_gw" in u, "a 2028-dated document outside PJM needs its own number (dated_by_end_2028_gw)"
        doc = [max(0.0, x - m27) for x in u["dated_by_end_2028_gw"]]
    elif kind == "undated":                                              # the part left after the model's 2027 number in the region
        doc = [max(0.0, x - m27) for x in (u.get("dated_2027_gw") or [u["undated_gw"]] * 2)]
    else: doc = None
    grade = {"dated": 2, "undated": 3, "named": 4}[kind]
    cov = rem if doc is None else min(rem, doc[0] * 1000.0)
    cov3 = min(rem - cov, max(0.0, (u["undated_gw"] - m27) * 1000.0 - cov)) if cum8 and "undated_gw" in u else 0.0   # signed load with no year, after the dated part
    g8[1] += cap; g8[grade] += cov; g8[3] += cov3; g8[4] += rem - cov - cov3
    grid_ev8[k] = dict(kind=kind, model_gw=REG_MODEL[Y8][k], named_mw=hround(named), named_counted_mw=hround(cap), no_named_site_mw=hround(rem),
                       grade_of_the_part_with_no_named_site=grade if rem >= 50 else None, above_the_documents_mw=hround(rem - cov - cov3),
                       grade_3_after_the_dated_document_mw=hround(cov3) if cum8 else None, dated_by_end_2028_gw=u["dated_by_end_2028_gw"] if cum8 else None,
                       document_gw=[hround(x, 1) for x in doc] if doc else None, model_2027_gw=m27 if (kind == "undated" or cum8) else None,
                       model_share_of_document=[hround(m / 1000.0 / x, 3) for x in reversed(doc)] if doc and min(doc) > 0 else None, note=u["note_2028"])
median_diff8 = grid8 * 1000.0 - sum(REG_MODEL[Y8][k][1] for k in REGIONS) * 1000.0
assert median_diff8 >= 0, "the regional medians are more than the total in 2028: change the grade-4 line"
g4_grid_nodoc8 = g8[4]; g8[4] += median_diff8
total_diff8 = (tot8 - grid8 - on8) * 1000.0                         # the median of the total is not the sum of the medians of its two lines
g8_on = {g: sum(on8 * 1000.0 * perm_np28[c] / np8_sum for c in CLS8 if CLS_GRADE[c] == g) for g in (1, 2, 3, 4)}
grades8 = {g: dict(grid_gw=kr(g8[g] / 1000.0, 3), onsite_gw=kr(g8_on[g] / 1000.0, 3),
                   total_gw=kr((g8[g] + g8_on[g] + (total_diff8 if g == 4 else 0.0)) / 1000.0, 3)) for g in (1, 2, 3, 4)}
for g in grades8: grades8[g]["share"] = hround(unr(grades8[g]["total_gw"]) / tot8, 4)
assert unr(grades8[4]["total_gw"]) > 0, "grade 4 cannot take the difference between the 2028 total and its two lines"
assert abs(sum(v["total_gw"] for v in grades8.values()) - tot8) < 0.02, "the 2028 grades do not sum to the model's total"
onsite_cls8 = {c: dict(text=PERM["classes_2028"][c], grade=CLS_GRADE[c], project_list_nameplate_mw=hround(perm_np28[c]), share=hround(perm_np28[c] / np8_sum, 4),
                       load_gw=hround(on8 * perm_np28[c] / np8_sum, 3)) for c in CLS8}
b28 = base[2028]; fixed8 = b28["power_ai"][1] - b28["total_on"][1] * b28["ai_share"][1]
be8 = (b28["chip_us"][1] - fixed8) / b28["ai_share"][1]                # 2028 changed alone, as for 2027
RC = J("recon/out/recon.json"); BP = RC["breakeven_power"]
be8_path = BP["our_chips"]["2028"]["total_on_gw"]; be8_cap = BP["chips_at_capacity"]["2028"]["total_on_gw"]
t28 = [t for t in RC["tests"] if t["id"] == "power_2028"][0]
used28 = [r for r in t28["rows"] if r["in_outside_range"] and r["kind"] in ("forecast", "actual")]   # the rows in the reconciliation's median
mids = sorted(r["mid"] for r in used28); out_med8 = t28["outside_median"]
assert abs((mids[len(mids) // 2] if len(mids) % 2 else (mids[len(mids) // 2 - 1] + mids[len(mids) // 2]) / 2.0) - out_med8) < 0.051, "the 2028 outside median does not match recon/out/recon.json"
p_rec8 = RC["blends"]["reconciled"]["p_chips_bind"]["2028"]   # WP111: the stored blend, rounded once from raw
g12_8 = unr(grades8[1]["total_gw"]) + unr(grades8[2]["total_gw"]); g34_8 = unr(grades8[3]["total_gw"]) + unr(grades8[4]["total_gw"])
def need8(b): return dict(power_switched_on_gw=hround(b, 2), from_grades_3_and_4_gw=hround(b - g12_8, 2), share_of_grades_3_and_4=hround((b - g12_8) / g34_8, 4),
                          slip_that_makes_power_the_limit_gw=hround(tot8 - b, 2), slip_share_of_grades_3_and_4=hround((tot8 - b) / g34_8, 4))
# ---------- Texas in 2028: share of the number, grade mix and a freeze test ----------
# Texas = the ERCOT grid line and the on-site rows at a Texas site (low case). Rows for more than one site have no state: the high case
# gives them the Texas share of the rows that have a state [E]. "texas_2028" in onsite_permits.json holds SemiAnalysis's share. A freeze
# case takes the Texas part out of the 2028 median and compares the rest with the break-even. sites/texas_freeze.py runs the cases on
# the gap model's draws; the chances show here when its multipliers match these cases (run this script, then texas_freeze.py, then
# this script again).
TXI = PERM["texas_2028"]; ERG8 = grid_ev8["ERCOT"]; er8 = REG_MODEL[Y8]["ERCOT"][1]; er27 = REG_MODEL[2027]["ERCOT"][1]; G0 = (1, 2, 3, 4)
def ld8(mw): return on8 * mw / np8_sum                                  # GW of load, on the basis of the 2028 grades
def gsum(*ds): return {g: sum(d[g] for d in ds) for g in G0}
tx_rows8 = [r for r in perm_rows if r["state"] == "TX" and r["np28"] >= 0.5]
tx_np8 = sum(r["np28"] for r in tx_rows8); nost_np8 = sum(r["np28"] for r in perm_rows if not r["state"])
tx_frac8 = tx_np8 / (np8_sum - nost_np8)
tx_grid_g = {g: 0.0 for g in G0}; _c3 = ERG8["grade_3_after_the_dated_document_mw"] or 0.0
tx_grid_g[1] += ERG8["named_counted_mw"] / 1000.0; tx_grid_g[3] += _c3 / 1000.0; tx_grid_g[4] += ERG8["above_the_documents_mw"] / 1000.0
if ERG8["grade_of_the_part_with_no_named_site"]:
    tx_grid_g[ERG8["grade_of_the_part_with_no_named_site"]] += (ERG8["no_named_site_mw"] - ERG8["above_the_documents_mw"] - _c3) / 1000.0
assert abs(sum(tx_grid_g.values()) - er8) < 0.002, "the ERCOT grades do not sum to the model's ERCOT number"
tx_on_g = {g: sum(ld8(r["np28"]) for r in tx_rows8 if CLS_GRADE[r["cls28"]] == g) for g in G0}
tx_multi_g = {g: sum(ld8(tx_frac8 * r["np28"]) for r in perm_rows if not r["state"] and CLS_GRADE[r["cls28"]] == g) for g in G0}
tx_perm_g = {g: sum(ld8(r["np28"]) for r in tx_rows8 if r["cls28"] != "P1" and CLS_GRADE[r["cls28"]] == g) for g in G0}
nopermit8 = sum(r["np28"] for r in tx_rows8 if r["cls28"] != "P1")       # Texas rows with no issued permit: a permit stop holds them
T_low8 = er8 + ld8(tx_np8); T_high8 = T_low8 + sum(tx_multi_g.values()); T_sa8 = TXI["semianalysis_share"] * tot8
tx_doc8 = tx_grid_g[1] + tx_grid_g[2] + tx_on_g[1] + tx_on_g[2]
def tx_case(cid, kind, k, out_gw, g=None):
    left = tot8 - out_gw
    c = dict(id=cid, kind=kind, k=None if k is None else hround(k, 4), texas_gw_out=hround(out_gw, 2), power_left_gw=hround(left, 2),
             above_breakeven_gw=[hround(left - be8_path, 2), hround(left - be8, 2)])
    if g is not None:
        d12 = g12_8 - g[1] - g[2]; d34 = g34_8 - g[3] - g[4]
        c.update(documented_left_gw=hround(d12, 2), documented_share_left=hround(d12 / left, 4), undocumented_left_gw=hround(d34, 2),
                 rest_that_must_arrive=[hround((be8 - d12) / d34, 4), hround((be8_path - d12) / d34, 4)],
                 slip_that_makes_power_the_limit=[hround((left - be8_path) / d34, 4), hround((left - be8) / d34, 4)])
    return c
tx_cases8 = [tx_case("base", "none", 1.0, 0.0, {g: 0.0 for g in G0}),
             tx_case("ercot_pause_to_mid_2027", "ercot_mult", None, -0.5 * er27),
             tx_case("texas_permit_stop", "btm", 1 - nopermit8 / np8_sum, ld8(nopermit8), tx_perm_g),
             tx_case("ercot_pause_to_end_2028", "grid", 1 - er8 / grid8, er8, tx_grid_g),
             tx_case("model_texas_case", "power", 0.85, 0.15 * tot8),
             tx_case("no_new_texas_power_texas_sites", "power", 1 - T_low8 / tot8, T_low8, gsum(tx_grid_g, tx_on_g)),
             tx_case("no_new_texas_power_pro_rata", "power", 1 - T_high8 / tot8, T_high8, gsum(tx_grid_g, tx_on_g, tx_multi_g)),
             tx_case("no_new_texas_power_sa_share", "power", 1 - TXI["semianalysis_share"], T_sa8)]
TXF_P = f"{out_dir}/texas_freeze_2028.json"; txf_ok = False
if os.path.exists(TXF_P):
    _f = {c["id"]: c for c in json.load(open(TXF_P, encoding="utf-8"))["cases"]}
    txf_ok = all(c["id"] in _f and c["kind"] == _f[c["id"]]["kind"] and (c["k"] is None) == (_f[c["id"]]["k"] is None)
                 and (c["k"] is None or abs(c["k"] - _f[c["id"]]["k"]) < 5e-5) for c in tx_cases8)
    if txf_ok:
        for c in tx_cases8:
            f = _f[c["id"]]
            c["model_power_switched_on_p50_gw"] = f["total_on"][1]
            c["chance_chips_limit"] = dict(model_base_case=f["base_p"], inside_view=f["inside_view"], reconciled=f["reconciled"], chips_at_capacity=f["chips_at_capacity_p"])
if not txf_ok: print("sites/out/texas_freeze_2028.json is missing or out of date: run sites/texas_freeze.py, then this script again", file=sys.stderr)
ARR_P = f"{out_dir}/arrival_base_rates.json"; arr_ok = False; ARR = {}
if os.path.exists(ARR_P):
    ARR = J(ARR_P)
    arr_ok = (all(abs(ARR["grades_gw"][str(y)][str(g)][k] - gd[g][k]) < 0.0015 for y, gd in ((2027, grades), (2028, grades8)) for g in (1, 2, 3, 4)
                  for k in ("grid_gw", "onsite_gw", "total_gw")) and abs(ARR["totals_gw"]["2027"] - tot_p50) < 0.05 and abs(ARR["totals_gw"]["2028"] - tot8) < 0.05)
if not arr_ok: print("sites/out/arrival_base_rates.json is missing or out of date: run sites/arrival_rates.py, then this script again", file=sys.stderr)
ARC = {c["id"]: c for c in ARR["cases"]} if arr_ok else {}
def stored8(k): r = {x["year"]: x for x in G["scenarios"][k]}[Y8]; return dict(p_chips_bind=r["p_chips_bind"], gap=r["gap"], power_ai=r["power_ai"])
tx8 = dict(
    about="Texas part of the model's 2028 power switched on (GW of facility power), its grades, and cases that take it out. Low case: the ERCOT grid line and the on-site rows at a Texas site. High case: also a Texas share of the rows for more than one site, equal to the Texas share of the rows that have a state [E]. On-site load is the model's 2028 on-site median times the share of the project list, as for the 2028 grades. Chances: sites/out/texas_freeze_2028.json.",
    ercot_grid_gw=er8, ercot_grid_by_grade={str(g): hround(v, 3) for g, v in tx_grid_g.items()},
    onsite_rows=[dict(project=r["project"], nameplate_2028_mw=hround(r["np28"]), permit_class_2028=r["cls28"]) for r in sorted(tx_rows8, key=lambda r: -r["np28"])],
    onsite_nameplate_mw=hround(tx_np8), onsite_load_gw=hround(ld8(tx_np8), 3), onsite_by_grade={str(g): hround(v, 3) for g, v in tx_on_g.items()},
    total_gw=hround(T_low8, 3), share=hround(T_low8 / tot8, 4), documented_gw=hround(tx_doc8, 3), documented_share_of_texas=hround(tx_doc8 / T_low8, 4),
    share_of_all_documented=hround(tx_doc8 / g12_8, 4),
    multi_site_rows=dict(nameplate_mw=hround(nost_np8), texas_share_of_rows_with_a_state=hround(tx_frac8, 4), texas_load_gw=hround(sum(tx_multi_g.values()), 3)),
    total_high_gw=hround(T_high8, 3), share_high=hround(T_high8 / tot8, 4), semianalysis_share=TXI["semianalysis_share"], semianalysis_gw=hround(T_sa8, 2),
    permit_stop_nameplate_mw=hround(nopermit8), freeze_cases=tx_cases8, chances_from="sites/out/texas_freeze_2028.json" if txf_ok else None,
    stored_model_cases=dict(texas_freeze=stored8("texas_freeze"), ercot_pause_mid2027=stored8("ercot_pause_mid2027")))
evidence8 = dict(
    about="Grades of evidence for the model's 2028 power switched on. GW of facility power. Classes set by hand [E]. A document with no year, or with load by the end of 2028 (not by year), counts only for the part that is left after the model's 2027 number in its region.",
    grades=grades8, grid_by_region=grid_ev8, grid_with_no_document_gw=hround(g4_grid_nodoc8 / 1000.0, 3), median_difference_gw=hround(median_diff8 / 1000.0, 3),
    total_median_difference_gw=hround(total_diff8 / 1000.0, 3), onsite_by_permit_class=onsite_cls8,
    onsite_rows=[dict(project=r["project"], state=r["state"], nameplate_2028_mw=hround(r["np28"]), permit_class_2028=r["cls28"], why=r["why28"]) for r in perm_rows],
    pjm=dict(filed_peak_increase_2028_mw=f28, filed_as_capacity_2028_gw=hround(pjm_doc8, 2), peak_use=PJ["u_peak"][1],
             basis="The 2028 increase in the filed summer peak, divided by the peak use. The filings stop at 2028, thus the 2029 increase is taken as equal to the 2028 increase [E]."),
    breakeven=dict(simple=need8(be8), path_scaled=need8(be8_path), chips_at_capacity=need8(be8_cap),
                   basis="simple: the base case with power switched on changed in 2028 alone. path_scaled and chips_at_capacity: recon/out/recon.json, breakeven_power (the whole power path scaled; chips from our model, or chips at the capacity of the supply chain)."),
    outside_median_gw=hround(out_med8, 1), outside_range_gw=t28["outside_range"], outside_views=[dict(id=r["id"], publisher=r["publisher"], mid_gw=r["mid"]) for r in used28],
    chance_chips_limit_2028=dict(inside_view=G["weighted"]["2028"], reconciled=hround(p_rec8, 3)), texas=tx8,
    model=dict(grid=MODEL[Y8]["grid"], onsite=MODEL[Y8]["onsite"], total=MODEL[Y8]["total"], overbuild=ob28, chip_us=b28["chip_us"], power_ai=b28["power_ai"], ai_share=b28["ai_share"]))
out = dict(about="Named-site ledger. Facility MW added in each calendar year, against gap model v4.11 (base case).", tracker_pull_date=pull,
           sites_in_tracker=len(dc), changes_since_model_pull=changes, summary=summary, lines=lines, regions=regions, onsite_equipment_view=equip_view,
           tracker_steps_by_half_year_mw=halves, lab_chain_campuses=ws18, evidence_2027=evidence,
           breakeven_2027=dict(power_switched_on_gw=hround(breakeven, 1), base_gw=b27["total_on"][1], chips_gw=b27["chip_us"][1], usable_power_gw=b27["power_ai"][1]),
           evidence_2028=evidence8,
           breakeven_2028=dict(power_switched_on_gw=hround(be8, 1), path_scaled_gw=be8_path, chips_at_capacity_gw=be8_cap, base_gw=b28["total_on"][1],
                               chips_gw=b28["chip_us"][1], usable_power_gw=b28["power_ai"][1]),
           on_time_base_rates=(dict(
               source="sites/out/arrival_base_rates.json (sites/arrival_rates.py; rates and sources in sites/inputs/arrival_base_rates.json)",
               cases=[dict(id=c["id"], power_gw=c["power_gw"],
                           chance_chips_limit_2027=dict(our_chips=c["2027"]["p_year"]["ours"], reconciled_chip_mix=c["2027"]["p_year"]["blend"]),
                           chance_chips_limit_2028=dict(our_chips=c["2028"]["p_year"]["ours"], reconciled_chip_mix=c["2028"]["p_year"]["blend"],
                                                        chips_at_capacity=c["2028"]["p_year"]["at_capacity"]),
                           chance_idle_power_end_2028=dict(our_chips=c["2028"]["p_counting_stocks"]["ours"], reconciled_chip_mix=c["2028"]["p_counting_stocks"]["blend"]),
                           idle_chips_end_2027_gw=c["2027"]["idle_chips_end"], idle_chips_end_2028_gw=c["2028"]["idle_chips_end"],
                           idle_power_end_2028_gw=c["2028"]["idle_power_end"]) for c in ARR["cases"]]) if arr_ok else None))
json.dump(out, open(f"{out_dir}/site_ledger.json", "w", encoding="utf-8"), indent=1)

order = {k: i for i, k in enumerate(("tracked site", "company-dated phase", "site from another source", "on-site project", "on-site group", "on-site long tail"))}
rows.sort(key=lambda r: (order[r["kind"]], -r["add"][2027], -r["add"][2028], r["name"]))
cols = ["kind", "name", "state", "region", "buyer", "supply", "supply_note", "add_2026_mw", "add_2027_mw", "add_2028_mw", "tracker_step_date_2027",
        "expected_2027_mw_after_slips", "onsite_equipment_2027_nameplate_mw", "permit_class", "basis", "note"]
with open(f"{out_dir}/site_ledger.tsv", "w", encoding="utf-8") as fo:
    fo.write("\t".join(cols) + "\n")
    for r in rows:
        o = lambda v: "" if v is None else str(hround(v))
        fo.write("\t".join([r["kind"], r["name"], r["state"], r["region"], r["buyer"], r["supply"], r["supply_note"], o(r["add"][2026]), o(r["add"][2027]),
                            o(r["add"][2028]), r["date_2027"], o(r["exp_2027"]), o(r["np_2027"]), r["permit"], r["basis"], r["note"]]) + "\n")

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
     ["Named sites from other public sources, GW"] + [gw(S[y]["other_source_mw"]) for y in YEARS],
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
 "ERCOT": "ERCOT approved 9.5 GW of large loads to energize. In October 2026, 5.1 GW of this drew power. ERCOT stopped new energizations of loads of 75 MW or more on 3 August 2026 and restarted them for verified base load on 16 December 2026. The audit of 10 December 2026 shows 208 loads (72.8 GW) of base load; 17 of them (6.6 GW) had completed all study steps.",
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
def cell_mw(v): return "" if v is None or abs(v) < 0.5 else f"{hround(v):,}".replace("-", "−")
def led(kind, head, f, num):
    return table(head, [f(r) for r in rows if r["kind"] == kind and any(abs(r["add"][y]) >= 0.5 for y in YEARS)], num=num)
bold27 = lambda r: f"<b>{cell_mw(r['add'][2027])}</b>"
t_trk = led("tracked site", ["Site", "State", "Region", "Buyer group", "Supply", "2026", "2027", "2028", "Date of the 2027 step", "2027 after slips"],
            lambda r: [esc(r["name"]) + (" *" if r["note"] else ""), r["state"], r["region"], esc(SHORT.get(r["buyer"], r["buyer"])), esc(r["supply"]) + (f" ({r['permit']})" if r["permit"] else ""), cell_mw(r["add"][2026]), bold27(r),
                       cell_mw(r["add"][2028]), f"<span class=nw>{r['date_2027']}</span>", cell_mw(r["exp_2027"])], (5, 6, 7, 9))
t_ph = led("company-dated phase", ["Campus", "State", "Region", "Buyer group", "Supply", "2027", "2028", "2027 after slips", "Tracker"],
           lambda r: [esc(r["name"]), r["state"], r["region"], esc(SHORT.get(r["buyer"], r["buyer"])), esc(r["supply"]), bold27(r), cell_mw(r["add"][2028]), cell_mw(r["exp_2027"]) or "0",
                      esc(r["note"])], (5, 6, 7))
onh = ["Project", "State", "Nameplate in 2027, MW", "Load in 2027, MW", "Load in 2028, MW", "Permit class"]
onf = lambda r: [esc(r["name"]), r["state"], cell_mw(r["np_2027"]), bold27(r), cell_mw(r["add"][2028]), r["permit"]]
t_pr = led("on-site project", onh, onf, (2, 3, 4))
t_gr = table(onh, [onf(r) for r in rows if r["kind"] in ("on-site group", "on-site long tail")], num=(2, 3, 4))
t_ot = led("site from another source", ["Site", "State", "Region", "Supply", "2026", "2027", "2028", "What the source says"],
           lambda r: [esc(r["name"]), r["state"], r["region"], esc(r["supply"]), cell_mw(r["add"][2026]), bold27(r), cell_mw(r["add"][2028]), esc(r["supply_note"])], (4, 5, 6))
n_trk = sum(1 for r in rows if r["kind"] == "tracked site" and r["add"][2027] >= 0.5)
H = halves

# ---------- HTML: the evidence sections ----------
MINUS_SIGN = "\u2212"
EV = evidence; GR = EV["grades"]; BE = EV["breakeven"]; TX = EV["texas"]; CC = EV["cross_checks"]; OC = EV["onsite_by_permit_class"]
GC = {1: "#0f4a96", 2: "#2370cd", 3: "#519ced", 4: "#84b9f3"}; GT = {1: "#fff", 2: "#fff", 3: "#191919", 4: "#191919"}      # one hue, dark = strong evidence
GN = {1: "Grade 1: site and date", 2: "Grade 2: firm contract and date", 3: "Grade 3: document with no 2027 date", 4: "Grade 4: no document"}
scale = max(grid_p50, on_p50, MODEL[2028]["grid"][1], MODEL[2028]["onsite"][1]); g12 = unr(GR[1]["total_gw"]) + unr(GR[2]["total_gw"])   # one scale for the 2027 and 2028 charts
def n0(v): return f"{hround(v):,}"
def rg(v, nd=1): return hu(v[0], nd) if abs(v[0] - v[1]) < 1e-9 else f"{hu(v[0], nd)} to {hu(v[1], nd)}"
def rp(v): return f"{hu(100 * v[0], 0)}%" if abs(v[0] - v[1]) < 1e-9 else f"{hu(100 * v[0], 0)}% to {hu(100 * v[1], 0)}%"
def link(u, t="Source"): return f'<a href="{esc(u)}">{t}</a>'
def bar(label, key, total, gr=None, gn=None):
    gr = gr or GR; gn = gn or GN; segs = ""
    for g in (1, 2, 3, 4):
        v = gr[g][key]
        if v < 0.05: continue
        c = "sg" + (" s0" if v / scale < 0.035 else " s1" if v / scale < 0.09 else "")
        segs += f'<div class="{c}" style="flex:{v:.3f} 1 0;background:{GC[g]};color:{GT[g]}" title="{label}. {gn[g]}: {hu(v)} GW"><span>{hu(v)}</span></div>'
    return f'<div class=br><div class=bl>{label}<br><b>{hu(total)} GW</b></div><div class=bt><div class=bb style="width:{100 * total / scale:.2f}%">{segs}</div></div></div>'
ticks = "".join(f'<span style="left:{100 * t / scale:.2f}%">{t}</span>' for t in range(0, int(scale) + 1, 5))
chart = ('<div class=ch><div class=lg>' + "".join(f'<span><i style="background:{GC[g]}"></i>{GN[g]}</span>' for g in (1, 2, 3, 4)) + "</div>"
         + bar("Grid hookups", "grid_gw", grid_p50) + bar("On-site load", "onsite_gw", on_p50) + f'<div class=br><div class=bl></div><div class="bt ax">{ticks}</div></div></div>')
rest = {1: f"Named sites on the grid ({hu(GR[1]['grid_gw'])} GW). On-site plants with an issued permit, a known tenant and a 2027 date ({hu(GR[1]['onsite_gw'])} GW).",
        2: f"Filings of PJM utilities and loads that ERCOT verified, for the part of those regions with no named site ({hu(GR[2]['grid_gw'])} GW). On-site plants that the owner dates to 2027 under a customer contract ({hu(GR[2]['onsite_gw'])} GW).",
        3: f"Signed load and load under construction at utilities in SERC, WECC and SPP, with no year ({hu(GR[3]['grid_gw'])} GW). On-site plants with a permit and no tenant, or with a permit that is not final ({hu(GR[3]['onsite_gw'])} GW).",
        4: f"On-site rows with no permit record, most of them fleets at more than one site, and one project that its owner dates to 2028 ({hu(GR[4]['onsite_gw'])} GW). A difference of {hu(EV['median_difference_gw'])} GW between the model's grid total and the sum of its regions."
           + (f" A difference of {hu(EV['total_median_difference_gw']).replace('-', MINUS_SIGN)} GW between the model's total and the sum of "
              f"its two lines." if abs(EV["total_median_difference_gw"]) >= 0.05 else "")}
t_grade = table(["Grade", "Grid hookups, GW", "On-site load, GW", "Total, GW", "Share", "What the number rests on"],
    [[esc(GN[g]), hu(GR[g]["grid_gw"]), hu(GR[g]["onsite_gw"]), f"<b>{hu(GR[g]['total_gw'])}</b>", pct(GR[g]["total_gw"], tot_p50), esc(rest[g])] for g in (1, 2, 3, 4)]
    + [["<b>Model, median</b>", f"<b>{hu(grid_p50)}</b>", f"<b>{hu(on_p50)}</b>", f"<b>{hu(tot_p50)}</b>", "100%", ""]], num=(1, 2, 3, 4))
KIND = {"dated": "dated to 2027", "undated": "no year", "named": ""}
t_gev = table(["Region", "Model, GW", "Named sites, GW", "No named site, GW", "Documents, GW", "Model as a share of the documents", "Grade of the part with no named site"],
    [[k, rng(v["model_gw"]), gw(v["named_mw"], 2) + (" *" if v["named_mw"] > v["named_counted_mw"] else ""), gw(v["no_named_site_mw"], 2),
      f"{rg(v['document_gw'])} ({KIND[v['kind']]})" if v["document_gw"] else "not necessary", rp(v["model_share_of_document"]) if v["model_share_of_document"] else "",
      f"Grade {v['grade_of_the_part_with_no_named_site']}" if v["grade_of_the_part_with_no_named_site"] else ""] for k, v in EV["grid_by_region"].items()], num=(1, 2, 3, 4, 5))
PJM_ = EV["pjm"]
reg_txt = {"PJM": f"{UTIL['regions']['PJM']['text']} The filed increase in summer peak is {gw(PJM_['filed_peak_increase_2027_mw'][0])} to {gw(PJM_['filed_peak_increase_2027_mw'][1])} GW for 2027 and {gw(PJM_['filed_peak_increase_2028_mw'])} GW for 2028. The model uses {gw(PJM_['model_peak_increase_mw'][0])} GW and {gw(PJM_['model_peak_increase_mw'][1])} GW. With the model's own conversion, the filings are {hu(pjm_doc[0])} to {hu(pjm_doc[1])} GW of connected capacity in calendar 2027."}
t_regnotes = "<ul>" + "".join(f"<li><b>{k}.</b> {esc(reg_txt.get(k, u['text']))} <span class=sub>Limits: {esc(u['caveat'])}</span></li>" for k, u in UTIL["regions"].items()) + "</ul>"
def u_row(u):
    y26 = "base" if "planned additions" in u["measure"] else (n0(u["y2026"]) if u["y2026"] is not None else "not given")
    i27 = n0(u["y2027"] - u["y2026"]) if u["exact_2027"] else f"0 to {n0(u['y2027'])}"
    return [esc(u["name"]), esc(u["measure"]), y26, n0(u["y2027"]), n0(u["y2028"]), i27, n0(u["y2028"] - u["y2027"]), (esc(u["note"]) + " " if u["note"] else "") + link(u["url"], "Filing")]
t_pjm = table(["Utility", "Measure", "2026, MW", "2027, MW", "2028, MW", "Increase to 2027, MW", "Increase to 2028, MW", "Note"],
    [u_row(u) for u in pjm_u] + [["<b>Sum of the nine filings</b>", "", "", "", "", f"<b>{n0(f27[0])} to {n0(f27[1])}</b>", f"<b>{n0(f28)}</b>", ""],
                                 ["The model: increase in the July peak", "", "", "", "", n0(PJ["inc_2027_mw"][1]), n0(PJ["inc_2028_mw"][1]), "After the model's cut to the filings"]], num=(2, 3, 4, 5, 6))
pjm_other = "<ul>" + "".join(f"<li>{esc(t)}</li>" for t in UTIL["regions"]["PJM"]["other"]) + "</ul>"
# ---------- WP27: NERC's dated forecasts by area (sites/nerc_check.py) ----------
def _and(xs): return xs[0] if len(xs) == 1 else ", ".join(xs[:-1]) + " and " + xs[-1]
NCK_P = f"{out_dir}/nerc_check.json"; nck_ok = False; NCK = {}
if os.path.exists(NCK_P):
    NCK = J(NCK_P)
    nck_ok = (all(NCK["regions"][k][str(y)]["model_gw"] == REG_MODEL[y][k] for k in REGIONS for y in (2027, 2028))
              and all(abs(NCK["bear"]["stored"][str(y)]["inside_view"] - G["weighted"][str(y)]) < 1e-9 for y in (2027, 2028)))
if not nck_ok: print("sites/out/nerc_check.json is missing or out of date: run sites/nerc_check.py, then this script again", file=sys.stderr)
if nck_ok:
    NR = NCK["regions"]; NT = NCK["totals"]["2027"]; NPC = NCK["pjm_calibration"]; NDP = NCK["dc_part"]; NF = NCK["freshness"]
    NB0, NB1 = NCK["bear"]["runs"][0], NCK["bear"]["runs"][1]; NBC = NCK["bear"]["cuts"]; und27 = NT["undated_regions"]["regions"]
    DOCK = {"dated": "dated document", "undated": "document with no year", "named": "named sites"}
    t_nerc = table(["Region", "Model, GW", "NERC's growth in 2027 as capacity, GW", "Share of NERC's growth that the model needs", "Evidence for the data-center load"],
        [[k, rng(NR[k]["2027"]["model_gw"]), hu(NR[k]["2027"]["nerc_as_capacity_gw"]), pct(NR[k]["2027"]["share_needed"], 1), DOCK[NR[k]["2027"]["kind"]]] for k in REGIONS]
        + [["<b>All seven</b>", f"<b>{hu(NT['all_regions']['model_p50_sum_gw'])}</b>", f"<b>{hu(NT['all_regions']['nerc_as_capacity_gw'])}</b>", f"<b>{pct(NT['all_regions']['share_needed'], 1)}</b>", ""]], num=(1, 2, 3))
    def _p(r, y, k): return pct(r[str(y)][k], 1)
    # WP110: the base run's values are the model's stored values; one on a rounding edge (0.645) shows one decimal
    def _p0(y, k): return pcs(NB0[str(y)][k], NCK['bear']['stored'][str(y)][k])
    _a, _b = pct(NDP['SERC']['2027']['model_as_share'], 1), pct(NDP['WECC']['2027']['model_as_share'], 1)
    _dcm = f"The model's numbers are {_a} of these parts in both regions" if _a == _b else f"The model's numbers are {_a} and {_b} of these parts"
    sec3d = (f"<h3>3d. A dated check for every region: NERC's forecast of peak demand</h3>"
             f"<p>NERC's Long-Term Reliability Assessment (January 2026) forecasts peak demand for each year and each area, from the utilities' own forecasts of 2025 [F]. "
             f"We turn its growth in calendar 2027 into capacity with the model's own conversion (the mean of the two summer increases that bracket the year, divided by peak use of {hu(NCK['u_peak'][1], 2)}). "
             f"NERC counts all loads, not only data centers, and its forecast is not a contract. Thus it can show a regional number that is too high; it cannot show one that is too low.</p>{t_nerc}"
             f"<p class=sub>Areas: SERC = SERC-Central, SERC-East and SERC-Southeast; WECC = Basin, Northwest (a winter table), Rocky Mountain and Southwest; NY/NE = New York and New England. "
             f"Florida and California are left out (no AI campus in our lists); with them, the share is {pct(NR['SERC']['2027']['with_SERC-Florida Peninsula']['share_needed'], 1)} for SERC and {pct(NR['WECC']['2027']['with_WECC-California']['share_needed'], 1)} for WECC. Source: sites/out/nerc_check.json.</p>"
             f"<ul><li><b>Every region fits.</b> The model needs {pct(NT['all_regions']['share_needed'], 1)} of NERC's growth in the seven regions, and {pct(NT['undated_regions']['share_needed'], 1)} in {_and(und27)}, which have no dated document for data centers.</li>"
             f"<li><b>NERC is a low bar where data centers grow fast.</b> In PJM, the data-center forecast behind NERC's numbers (PJM, 2025) is {pct(NPC['dc_share_of_nerc_growth'], 1)} of NERC's growth, and the utilities' filings of 2026-09-29 are {hu(NPC['filings_as_share_of_nerc_growth'][0], 2)} to {hu(NPC['filings_as_share_of_nerc_growth'][1], 2)} times NERC's growth. The model needs {pct(NPC['model_share_needed'], 1)} in PJM.</li>"
             f"<li><b>The data-center part [E].</b> From NERC's own text, data centers are about {pct(NDP['SERC']['2027']['dc_share_of_growth'], 1)} of the SERC growth (SERC-Southeast mostly data centers; SERC-East about 1.1 GW of large loads by 2034; SERC-Central keeps data centers out of its base forecast) and about {pct(NDP['WECC']['2027']['dc_share_of_growth'], 1)} of the WECC growth (large-load additions by area, times 0.8). "
             f"{_dcm} ({hu(NDP['SERC']['2027']['as_capacity_gw'])} and {hu(NDP['WECC']['2027']['as_capacity_gw'])} GW). NERC gives no data-center split for SPP, where the model needs {pct(NR['SPP']['2027']['share_needed'], 1)} of the growth, and {pct(NR['SPP']['2027']['share_needed_p90'], 1)} at its P90.</li>"
             f"<li><b>Later reports moved up in SERC and the West.</b> NERC's winter forecasts for 2026/27 are {pct(NF['SERC']['winter_change_share'], 1)} (SERC), {pct(NF['WECC']['winter_change_share'], 1)} (WECC) and {pct(NF['SPP']['winter_change_share'], 1)} (SPP) above the winter before. In May, NERC's summer 2026 forecast for SPP was {gw(-NF['SPP']['summer_2026_sra_less_ltra_mw'], 2)} GW below January's. NERC: changes in models and methods also move these numbers.</li>"
             f"<li><b>Bear case [E].</b> If data centers are only {pct(NCK['bear']['dc_share'], 1)} of NERC's growth in the regions with no dated document, the model's power falls by {hu(NBC['2027']['cut_gw'])} GW in 2027 (to {hu(NB1['2027']['total_on'][1])} GW) and by {hu(NBC['2028']['cut_gw'])} GW in 2028 (WECC and SPP; SERC has a dated document for 2028). "
             f"The chance that chips are the limit in 2027 falls from {_p0(2027, 'base_p')} to {_p(NB1, 2027, 'base_p')} in the base case, from {_p0(2027, 'inside_view')} to {_p(NB1, 2027, 'inside_view')} in the inside view and from {_p0(2027, 'reconciled')} to {_p(NB1, 2027, 'reconciled')} in the reconciled view. "
             f"In 2028: {_p0(2028, 'base_p')} to {_p(NB1, 2028, 'base_p')}, {_p0(2028, 'inside_view')} to {_p(NB1, 2028, 'inside_view')}, and {_p0(2028, 'reconciled')} to {_p(NB1, 2028, 'reconciled')}. "
             f"2027 power stays above the break-even of {hu(breakeven)} GW (section 6). "
             f"This case is harder than NERC's own reading: NERC says new data centers account for most of the growth in North American demand over its ten years (2025 assessment, Executive Summary) [F].</li>"
             f"<li><b>Grades do not change.</b> {_and(und27)} stay in grade 3: NERC's forecast has a year, but it does not count data centers alone and it is not a contract.</li></ul>")
else:
    sec3d = "<h3>3d. A dated check for every region</h3><p>This check needs a run of sites/nerc_check.py.</p>"
nerc_read = (f" NERC's dated forecast has room for the grid line in every region: in {_and(NCK['totals']['2027']['undated_regions']['regions'])}, which have no dated document, the model needs {pct(NCK['totals']['2027']['undated_regions']['share_needed'], 1)} of NERC's growth in 2027 (section 3d)." if nck_ok else "")
def facts(k): return "<ul>" + "".join(f'<li>{esc(f["text"])} {link(f["url"])}</li>' for f in UTIL["regions"][k]["facts"]) + "</ul>"
t_cls = table(["Class", "Meaning", "Project list: nameplate in 2027, GW", "Share", "Load in the model, GW", "Permits and owner plans found, GW", "Grade"],
    [[c, esc(v["text"]), gw(v["project_list_nameplate_mw"], 2), pct(v["project_list_nameplate_mw"], np_sum), hu(v["load_gw"], 2), gw(v["permits_found_mw"], 2) if v["permits_found_mw"] else "none", v["grade"]]
     for c, v in OC.items()] + [["<b>Sum</b>", "", f"<b>{gw(np_sum, 2)}</b>", "100%", f"<b>{hu(on_p50, 2)}</b>", "", ""]], num=(2, 3, 4, 5, 6))
ST = {"issued": "issued", "draft": "draft permit", "pending": "pending", "owner date": "owner's date; permit not confirmed", "none found": "none found"}
t_perm = table(["Project", "State", "Agency and permit", "Status", "Nameplate, MW", "Tenant", "First power", "Class", "Note"],
    [[esc(q["project"]), q["state"], esc(f"{q['agency']}: {q['permit']}"), ST[q["status"]] + (f" <span class=nw>({q['date']})</span>" if q["date"] else ""), n0(q["nameplate_mw"]), esc(q["tenant"]), esc(q["first_power"]), q["cls"],
      (esc(q["note"]) + " " if q["note"] else "") + " ".join(link(u, f"Source {i + 1}") for i, u in enumerate(q["sources"])) + f" [{q['label']}]"]
     for q in sorted(PERM["permits"], key=lambda q: (q["cls"], -q["nameplate_mw"]))], num=(4,))
t_prow = table(["Row of the on-site project list", "State", "Nameplate in 2027 (median), MW", "Class", "Reason"],
    [[esc(r["project"]), r["state"], n0(r["np27"]), r["cls"], esc(r["why"])] for r in sorted(perm_rows, key=lambda r: (r["cls"], -r["np27"]))], num=(2,))
S26, S27 = CC["sp_facility_gw"]["2026"], CC["sp_facility_gw"]["2027"]; npm = hu(equip_view[2027]["model_nameplate_gw"], 0)
t_cc = table(["Source", "What it counts", "Its number", "The model", "Reading"], [
    [f"S&amp;P Global, 451 Research ({sp['date']}) {link(sp['url'])}", "Net new IT capacity, US and Canada",
     f"{sp['values_gw']['2026']}, {sp['values_gw']['2027']} and {sp['values_gw']['2028']} GW of IT load in 2026, 2027 and 2028. For 2027 this is {hu(S27[0], 0)} to {hu(S27[1], 0)} GW of facility power.", f"{hu(tot_p50)} GW in 2027",
     f"The model is {hu(100 * (tot_p50 / S27[1] - 1), 0)}% to {hu(100 * (tot_p50 / S27[0] - 1), 0)}% higher in 2027. It is also higher in 2026 ({hu(MODEL[2026]['total'][1])} GW against {hu(S26[0])} to {hu(S26[1])} GW). S&amp;P's number grows {hu(CC['sp_growth_2027'])} times from 2026 to 2027. The model's number grows {hu(CC['model_growth_2027'])} times."],
    [f"Cleanview ({cv['date']}) {link(cv['url'])}", "On-site plants for data centers, nameplate",
     f"{cv['operating_gw']} GW operate. The total at the end of 2027 is {cv['cumulative_end_2027_gw'][0]} to {cv['cumulative_end_2027_gw'][1]} GW. Thus {hu(CC['cleanview_starts_2027_gw'][0])} to {hu(CC['cleanview_starts_2027_gw'][1])} GW start in 2027.",
     f"{npm} GW of nameplate start in 2027", "The model is above the tracker's high case."],
    [f"S&amp;P Global, 451 Research ({sp['date']})", "On-site projects planned for 2027", "Approximately 15 GW planned. Approximately 2 GW under construction.", f"{npm} GW of nameplate", "The plans cover the model's number. Construction does not."],
    [f"JLL ({jll['date']}) {link(jll['url'])}", "Capacity under construction, North America", f"{jll['values_gw']['under_construction']} GW. 95% is pre-committed.",
     f"{hu(tot_p50 + MODEL[2028]['total'][1])} GW of facility power in 2027 and 2028",
     f"The model needs approximately {hu(100 * CC['jll_share_needed_by_end_2028'], 0)}% of this pipeline by the end of 2028, at {EXTRA['facility_per_it']} GW of facility power for each GW of IT load."],
    ["ERCOT survey of developers (2026-12-10)", "Developers' own plans in ERCOT, not verified", "25.8 GW of peak demand in 2027", f"{hu(REG_MODEL[Y]['ERCOT'][1])} GW of grid hookups in ERCOT",
     "The model uses a small part of the plans. 67% of the planned facilities have no end-use customer."],
    ["Sightline Climate (2026-02)", "Capacity planned for 2026", "16 GW planned. 30% to 50% at risk.", f"{hu(MODEL[2026]['total'][1])} GW in 2026", "The model's 2026 number is below the plan and above Sightline's range after risk (8 to 11 GW)."]])
rules = ("<ul>" + "".join(f'<li><b>{esc(r["place"])}.</b> {esc(r["text"])} {link(r["url"])}</li>' for r in UTIL["state_rules"])
         + "".join(f'<li><b>Texas, {r["date"]}.</b> {esc(r["text"])} {link(r["url"])}</li>' for r in PERM["texas_rules"]) + "</ul>")
SCN = {"ercot_pause_mid2027": "ERCOT's pause continues to the middle of 2027", "texas_freeze": "Texas freezes new sites (the model's Texas case)",
       "power_at_gov_pace": "Grid hookups arrive at the pace of the government data", "onsite_tracker_pace": "On-site power arrives at the pace of the project trackers"}
def srow(name, r): return [name, hu(r["total_on"][1]) if r.get("total_on") else "not stored", hu(r["power_ai"][1]), hu(r["chip_us"][1]),
                           ("+" if r["gap"][1] > 0 else "") + hu(r["gap"][1]).replace("-", "−"), pct(r["p_chips_bind"], 1)]
otp = EV["scenarios"]["onsite_tracker_pace"]
doc_x = [grid_ev[k]["document_gw"][i] / REG_MODEL[Y][k][1] for k in ("PJM", "ERCOT") for i in (0, 1)]
t_sc = table(["Case for 2027", "Power switched on, GW", "Usable power for AI, GW", "US chips, GW", "Chips less usable power, GW", "Chance that chips are the limit"],
             [srow("Base case", b27)] + [srow(SCN[k], EV["scenarios"][k]) for k in SCN], num=(1, 2, 3, 4, 5))
perm_notes = "<ul>" + "".join(f"<li>{esc(t)}</li>" for t in PERM["notes"]) + "</ul>"
not_counted = "<ul>" + "".join(f'<li><b>{esc(x["name"])}</b> ({esc(x["region"])}). {esc(x["text"])} {link(x["source"])}</li>' for x in EXTRA["found_not_counted"]) + "</ul>"
trk_txt = "<ul>" + "".join(f'<li><b>{esc(t["source"])}</b> ({t["date"]}). {esc(t["text"])} {link(t["url"])}</li>' for t in PERM["trackers"]) + "</ul>"

# ---------- HTML: the 2028 evidence section ----------
EV8 = evidence8; GR8 = EV8["grades"]; BE8 = EV8["breakeven"]; OC8 = EV8["onsite_by_permit_class"]; GE8 = EV8["grid_by_region"]
GN8 = {1: "Grade 1: site and date", 2: "Grade 2: firm contract and date", 3: "Grade 3: document with no 2028 date", 4: "Grade 4: no document"}
chart8 = ('<div class=ch><div class=lg>' + "".join(f'<span><i style="background:{GC[g]}"></i>{GN8[g]}</span>' for g in (1, 2, 3, 4)) + "</div>"
          + bar("Grid hookups", "grid_gw", grid8, GR8, GN8) + bar("On-site load", "onsite_gw", on8, GR8, GN8) + f'<div class=br><div class=bl></div><div class="bt ax">{ticks}</div></div></div>')
SHORT8 = {"OpenAI/Oracle/Vantage Frontier": "Frontier (OpenAI and Oracle)", "Meta El Paso": "Meta El Paso", "Meta and Williams": "Meta and Williams (Aquila)",
          "Chevron / Microsoft Project Kilby": "Chevron and Microsoft (Kilby)", "Google Wyoming fuel cells": "AEP's fuel cells for Google in Wyoming"}
def names8(c): return " and ".join(v for k, v in SHORT8.items() for r in perm_rows if r["project"].startswith(k) and r["cls28"] == c and r["np28"] >= 0.5)
undated8 = [k for k, v in GE8.items() if v["kind"] == "undated" and v["no_named_site_mw"] >= 50]
over8 = [k for k, v in GE8.items() if v["above_the_documents_mw"] >= 50]
nodoc8 = [k for k, v in GE8.items() if v["kind"] == "named" and v["no_named_site_mw"] >= 50]
DOC8 = {"PJM": "the 2028 filings of PJM utilities", "ERCOT": "ERCOT's verified Batch Zero base load for the 2028 study year (ERCOT)",
        "SERC": "Georgia Power's committed load for the winter of 2028/29 (SERC)"}
DOCS8 = {"PJM": "the filings of PJM utilities", "ERCOT": "ERCOT's verified Batch Zero loads", "SERC": "Georgia Power's reports"}   # short names for the reading
dated8 = [k for k, v in GE8.items() if v["kind"] == "dated" and v["no_named_site_mw"] >= 50]
grid12_8 = GR8[1]["grid_gw"] + GR8[2]["grid_gw"]; sup8 = "good" if grid12_8 / grid8 >= 0.65 else "fair" if grid12_8 / grid8 >= 0.4 else "weak"
SE8 = GE8["SERC"]; serc_thr8 = (SE8["model_2027_gw"] + SE8["no_named_site_mw"] / 1000.0) if SE8["dated_by_end_2028_gw"] else None
serc8 = (f" SERC: Georgia Power expects its committed customers to draw {hu(SE8['dated_by_end_2028_gw'][0])} GW by the winter of 2028/29. The bridge takes this as capacity, with no increase for peak use, and takes out the model's whole SERC number for 2027 ({hu(SE8['model_2027_gw'])} GW)."
         if SE8["dated_by_end_2028_gw"] else "")
ER8 = GE8["ERCOT"]; ercot_thr8 = (ER8["model_2027_gw"] + ER8["no_named_site_mw"] / 1000.0) if ER8["dated_by_end_2028_gw"] else None
ercot8 = (f" ERCOT: the verified Advancing, Committed and net-metering base load in ERCOT's 2028 study year is {rg(ER8['dated_by_end_2028_gw'])} GW of data-center load"
          f" (the classes of December 2026, after the audit; low end: 10% comes out for loads that are not data centers)."
          f" The bridge takes this as capacity, with no increase for peak use, does not count the near-term loads that date 2027, and takes out the model's whole ERCOT number for 2027 ({hu(ER8['model_2027_gw'])} GW)."
          if ER8["dated_by_end_2028_gw"] else "")
def and_(xs): return xs[0] if len(xs) == 1 else ", ".join(xs[:-1]) + " and " + xs[-1]
rest8 = {1: f"Named sites on the grid with a 2028 step ({hu(GR8[1]['grid_gw'])} GW; {gw(GE8['MISO']['named_counted_mw'])} GW of it in MISO). On-site plants with an issued permit and a known tenant: {names8('P1')} ({hu(GR8[1]['onsite_gw'])} GW).",
         2: f"Documents with a 2028 date for the part with no named site: {and_([DOC8.get(k, k) for k in dated8])} ({hu(GR8[2]['grid_gw'])} GW). On-site plants that the owner dates to 2028 under a signed contract: {names8('P2')} ({hu(GR8[2]['onsite_gw'])} GW).",
         3: f"{'Signed load and near-term load' if 'ERCOT' in undated8 else 'Signed load'} with no 2028 date in {and_(undated8)} ({hu(GR8[3]['grid_gw'])} GW). On-site plants with a permit and no tenant or date, or with a permit that is not final ({hu(GR8[3]['onsite_gw'])} GW).",
         4: f"On-site rows with no permit record, most of them fleets at more than one site ({hu(GR8[4]['onsite_gw'])} GW). Grid load in {and_(over8 + nodoc8)} that no document covers ({hu(EV8['grid_with_no_document_gw'])} GW). The differences between the model's totals and the sums of their parts ({hu(EV8['median_difference_gw'] + EV8['total_median_difference_gw'])} GW)."}
t_grade8 = table(["Grade", "Grid hookups, GW", "On-site load, GW", "Total, GW", "Share", "What the number rests on"],
    [[esc(GN8[g]), hu(GR8[g]["grid_gw"]), hu(GR8[g]["onsite_gw"]), f"<b>{hu(GR8[g]['total_gw'])}</b>", pct(GR8[g]["total_gw"], tot8), esc(rest8[g])] for g in (1, 2, 3, 4)]
    + [["<b>Model, median</b>", f"<b>{hu(grid8)}</b>", f"<b>{hu(on8)}</b>", f"<b>{hu(tot8)}</b>", "100%", ""]], num=(1, 2, 3, 4))
KIND8 = {"dated": "dated to 2028", "undated": "no year", "named": ""}
def doc8_txt(v):
    if not v["document_gw"]: return "not necessary" if v["no_named_site_mw"] < 50 else "none"
    if v["kind"] == "dated" and v["model_2027_gw"] is not None: return f"{rg(v['document_gw'])} (load by the end of 2028; the part left after the model's {hu(v['model_2027_gw'])} GW in 2027)"
    if v["kind"] == "dated": return f"{rg(v['document_gw'])} ({KIND8['dated']})"
    return f"{rg(v['document_gw'])} (no year; the part left after the model's {hu(v['model_2027_gw'])} GW in 2027)"
t_gev8 = table(["Region", "Model, GW", "Named sites, GW", "No named site, GW", "Documents, GW", "Model as a share of the documents", "Grade of the part with no named site", "No document, GW"],
    [[k, rng(v["model_gw"]), gw(v["named_mw"], 2) + (" *" if v["named_mw"] > v["named_counted_mw"] else ""), gw(v["no_named_site_mw"], 2), doc8_txt(v),
      rp(v["model_share_of_document"]) if v["model_share_of_document"] else "", f"Grade {v['grade_of_the_part_with_no_named_site']}" if v["grade_of_the_part_with_no_named_site"] else "",
      gw(v["above_the_documents_mw"] if v["document_gw"] else v["no_named_site_mw"], 2) if (v["above_the_documents_mw"] >= 50 or (not v["document_gw"] and v["no_named_site_mw"] >= 50)) else ""]
     for k, v in GE8.items()], num=(1, 2, 3, 5, 7))
t_regnotes8 = "<ul>" + "".join(f"<li><b>{k}.</b> {esc(v['note'])}</li>" for k, v in GE8.items()) + "</ul>"
t_cls8 = table(["Class", "Meaning for 2028", "Project list: nameplate in 2028, GW", "Share", "Load in the model, GW", "Grade"],
    [[c, esc(v["text"]), gw(v["project_list_nameplate_mw"], 2), pct(v["project_list_nameplate_mw"], np8_sum), hu(v["load_gw"], 2), v["grade"]] for c, v in OC8.items()]
    + [["<b>Sum</b>", "", f"<b>{gw(np8_sum, 2)}</b>", "100%", f"<b>{hu(on8, 2)}</b>", ""]], num=(2, 3, 4, 5))
rows8 = sorted([r for r in perm_rows if r["np28"] >= 0.5], key=lambda r: (r["cls28"], -r["np28"]))
zero8 = [r["project"] for r in perm_rows if r["np28"] < 0.5]
t_prow8 = table(["Row of the on-site project list", "State", "Nameplate in 2028 (median), MW", "Class in 2028", "Class in 2027", "Reason"],
    [[esc(r["project"]), r["state"], n0(r["np28"]), r["cls28"], r["cls"], esc(r["why28"])] for r in rows8], num=(2,))
moved8 = [r for r in perm_rows if r["cls28"] != r["cls"] and r["np28"] >= 0.5]
BS, BP_, BC = BE8["simple"], BE8["path_scaled"], BE8["chips_at_capacity"]
d8_, d7_ = g12_8 / tot8, g12 / tot_p50            # documentary support of 2028 against 2027 (a gap of 3 points or less is "about the same")
cmp8 = "less documentary support than" if d8_ < d7_ - 0.03 else "more documentary support than" if d8_ > d7_ + 0.03 else "about the same documentary support as"
rest_g8 = grid8 - grid12_8
rest_grid8 = "signed loads with no year cover most of the rest" if GR8[3]["grid_gw"] >= 0.5 * rest_g8 else "no document covers most of the rest"
read8 = ("Thus read the grid part of the 2028 number as a documented plan, and the on-site part as a forecast of what the builders and the equipment makers can deliver."
         if sup8 == "good" else "Thus read the 2028 number as a forecast of what the builders and the equipment makers can deliver, not as a documented plan.")
moves8 = ["PJM's 2027 load forecast (January 2027)",
          "ERCOT's decision on its pause and the final Batch Zero classes" + (f" (ERCOT stays in grade 2 while the verified data-center base load for the 2028 study year is {hu(ercot_thr8)} GW or more)" if ercot_thr8 else ""),
          "the final air permits for Jupiter, Abilene and the Anthropic plants", "a Texas permit and a final investment decision for Kilby",
          "Georgia Power's quarterly large-load reports" + (f" (SERC stays in grade 2 while the committed load for the winter of 2028/29 is {hu(serc_thr8)} GW or more)" if serc_thr8 else ""),
          "utility filings that give signed load by year in WECC and SPP"]
NUM = {4: "Four", 5: "Five", 6: "Six", 7: "Seven"}
TX8 = EV8["texas"]; TXC = {c["id"]: c for c in TX8["freeze_cases"]}
TXN = {"base": "Base case",
       "ercot_pause_to_mid_2027": "ERCOT's pause lasts to the middle of 2027 (the model's case: Texas grid load moves from 2027 into 2028)",
       "texas_permit_stop": "A Texas permit stop holds the Texas on-site plants that have no issued permit",
       "ercot_pause_to_end_2028": "ERCOT's pause lasts to the end of 2028 (no new ERCOT grid hookups in 2028)",
       "model_texas_case": "The model's Texas case: 15% of 2028 power slips a year",
       "no_new_texas_power_texas_sites": "No new Texas power in 2028: the ERCOT grid line and the rows at a Texas site",
       "no_new_texas_power_pro_rata": "The same, and a Texas share of the rows for more than one site [E]",
       "no_new_texas_power_sa_share": f"The same, at SemiAnalysis's share of Texas (about {hu(100 * TX8['semianalysis_share'], 0)}%)"}
def sg1(v): t = hu(v); return "0.0" if t == "-0.0" else t.replace("-", "−")
def chg8(v): return "" if abs(v) < 0.005 else ("+" + hu(v) if v > 0 else hu(v).replace("-", "−"))
def ch8(c, k): return c["chance_chips_limit"][k] if c.get("chance_chips_limit") else None
def rd8(a, b): return f"{hu(100 * a, 0)}–{hu(100 * b, 0)}%"
def chs8(c): return f"{hu(100 * ch8(c, 'inside_view'), 1)}%; {hu(100 * ch8(c, 'reconciled'), 1)}%" if c.get("chance_chips_limit") else "not run"
t_tx8 = table(["Case for 2028", "Change in 2028 power, GW", "Power switched on, GW", "Above the break-even, GW", "Part of the rest with no document that must arrive", "Chance that chips are the limit: inside view; reconciled"],
    [[esc(TXN[c["id"]]), chg8(-c["texas_gw_out"]), hu(c["power_left_gw"]), f"{sg1(c['above_breakeven_gw'][0])} to {sg1(c['above_breakeven_gw'][1])}",
      rp(c["rest_that_must_arrive"]) if c.get("rest_that_must_arrive") else "", chs8(c)] for c in TX8["freeze_cases"]], num=(1, 2, 3, 4, 5))
B0_, LO_, HI_, SA_ = TXC["base"], TXC["no_new_texas_power_texas_sites"], TXC["no_new_texas_power_pro_rata"], TXC["no_new_texas_power_sa_share"]
EP_, PS_, MID_ = TXC["ercot_pause_to_end_2028"], TXC["texas_permit_stop"], TXC["ercot_pause_to_mid_2027"]
txfacts8 = "<ul>" + "".join(f'<li>{esc(x["text"])} {link(x["url"])}</li>' for x in TXI["facts"]) + "</ul>"
if txf_ok:
    tx_read8 = (f"The reconciled view is closer to even. Its chance that chips are the limit in 2028 is {hu(100 * ch8(B0_, 'reconciled'), 1)}% today, "
                f"{hu(100 * ch8(EP_, 'reconciled'), 1)}% if ERCOT's pause lasts to the end of 2028, {hu(100 * ch8(PS_, 'reconciled'), 1)}% with a permit stop, and "
                f"{hu(100 * ch8(HI_, 'reconciled'), 1)}–{hu(100 * ch8(LO_, 'reconciled'), 1)}% with no new Texas power in 2028. Thus in the reconciled view, ERCOT's pause alone can make power the more likely limit. "
                f"The timing decides the sign: a pause that ends by the middle of 2027 moves Texas load from 2027 into 2028, and the reconciled chance goes up to {hu(100 * ch8(MID_, 'reconciled'), 1)}%.")
else:
    tx_read8 = "The chances need a run of sites/texas_freeze.py."
sec8_tx = f"""<h3>7d. Texas in 2028: its share of the number, and a freeze test</h3>
<p>Texas has {hu(T_low8)} GW ({pct(T_low8, tot8)}) of the 2028 number: {hu(er8)} GW of ERCOT grid hookups and {hu(ld8(tx_np8))} GW of on-site load at {len(tx_rows8)} rows with a Texas site. The {gw(nost_np8)} GW of nameplate in rows for more than one site has no state. If these rows are in Texas in the same proportion as the rows that have a state ({pct(tx_frac8, 1)}), Texas has {hu(T_high8)} GW ({pct(T_high8, tot8)}) [E]. SemiAnalysis puts Texas at about {hu(100 * TX8['semianalysis_share'], 0)}% of US additions in 2028.</p>
<p>Texas is the best-documented part of the 2028 number. Of the Texas part, {pct(tx_doc8, T_low8)} is in grades 1 and 2, against {pct(g12_8, tot8)} for the whole number, because ERCOT's verified Batch Zero load dates the grid line. Thus Texas holds {pct(tx_doc8, g12_8)} of the documented 2028 power. Without Texas, documents support {pct(LO_['documented_left_gw'], LO_['power_left_gw'])} of the rest. The risk in Texas is policy, not a lack of documents.</p>{t_tx8}
<p class=sub>Power switched on: the model's 2028 median with the change in the second column. Break-even: {hu(be8)} GW (simple) to {hu(be8_path)} GW (path-scaled), from section 7c; the cushion is shown against each. "Part of the rest with no document that must arrive" is the share of grades 3 and 4 outside the part that the case takes out. The chances come from runs of the gap model on its own draws (sites/texas_freeze.py; 2028 changed, and for the mid-2027 pause also 2027): the inside view weights our power path 70% and the government pace 30%; the reconciled view uses the weights of the reconciliation. The model's stored Texas case also adds 5% to 2029 power: its chance in our base case is {hu(100 * TX8['stored_model_cases']['texas_freeze']['p_chips_bind'], 1)}%. A permit stop also holds plants in the rows for more than one site; the case does not count them.</p>
<p><b>What the test shows [I].</b> In our model, no single Texas action makes power the limit in 2028 at the median. ERCOT's pause to the end of 2028 leaves {hu(EP_['power_left_gw'])} GW, and a permit stop leaves {hu(PS_['power_left_gw'])} GW. With no new Texas power in 2028, {hu(HI_['power_left_gw'])} to {hu(LO_['power_left_gw'])} GW is left, still above the break-even. But the cushion falls from {hu(B0_['above_breakeven_gw'][0])}–{hu(B0_['above_breakeven_gw'][1])} GW to {sg1(HI_['above_breakeven_gw'][0])}–{sg1(LO_['above_breakeven_gw'][1])} GW. Then {rd8(LO_['rest_that_must_arrive'][0], HI_['rest_that_must_arrive'][1])} of the rest with no document must arrive (now {rd8(*B0_['rest_that_must_arrive'])}), and a slip of more than {rd8(HI_['slip_that_makes_power_the_limit'][0], LO_['slip_that_makes_power_the_limit'][1])} makes power the limit (now {rd8(*B0_['slip_that_makes_power_the_limit'])}). At SemiAnalysis's share, {hu(SA_['power_left_gw'])} GW is left, at the break-even. {tx_read8}</p>
<p><b>Will Texas stop?</b></p>{txfacts8}
<p>We treat a stop of all new Texas power through 2028 as a tail case, and a pause on new permits in the first half of 2027 as a real chance [I]. A permit pause of some months would move some of the Texas on-site plants from 2028 into 2029; the permit-stop case takes them all out. The signposts: the new governor's first orders to TCEQ (from 2027-01-19), bills for a stop in the Legislature, and the end of ERCOT's pause.</p>"""
# 7e. On-time base rates (sites/arrival_rates.py; WORKPLAN row 36)
t27r = [t for t in RC["tests"] if t["id"] == "power_2027"][0]
used27 = [r for r in t27r["rows"] if r["in_outside_range"] and r["kind"] in ("forecast", "actual")]
ONM = {"gs_us": "Goldman Sachs's US note", "sa": "SemiAnalysis", "gerstner": "Brad Gerstner of Altimeter", "aix": "AIxEnergy's pace"}
CHN = {"gs_us": "Goldman Sachs", "sa": "SemiAnalysis", "gerstner": "Gerstner", "aix": "AIxEnergy"}   # short names for the chart rows
def onm(o): return ONM.get(o["id"].rsplit("_", 1)[0], o["publisher"].split(",")[0])
def chn(o): return CHN.get(o["id"].rsplit("_", 1)[0], o["publisher"].split(",")[0])
def ovt(o): return f"{esc(onm(o))} ({hu(o['mid_gw'])} GW)"
def vsb8(v): return "below" if v < BS["power_switched_on_gw"] else ("above" if v > BP_["power_switched_on_gw"] else "at")
ov8 = sorted(EV8["outside_views"], key=lambda o: o["mid_gw"])
abv8 = [o for o in ov8 if o["mid_gw"] > BP_["power_switched_on_gw"]]; blw8 = [o for o in ov8 if o["mid_gw"] < BS["power_switched_on_gw"]]
out8_txt = (f"The outside views of 2028 power, on our basis, go from {hu(ov8[0]['mid_gw'])} to {hu(ov8[-1]['mid_gw'])} GW, and their median is {hu(EV8['outside_median_gw'])} GW, "
            f"{vsb8(EV8['outside_median_gw'])} the break-even. " + (f"Above the break-even: {and_([ovt(o) for o in abv8])}. " if abv8 else "")
            + (f"Below it: {and_([ovt(o) for o in blw8])}." if blw8 else "")).strip()
box_out8 = (f"The median of the outside views is {hu(EV8['outside_median_gw'])} GW, {vsb8(EV8['outside_median_gw'])} this bar, "
            f"and the views go from {hu(ov8[0]['mid_gw'])} to {hu(ov8[-1]['mid_gw'])} GW.")
BRI = J("sites/inputs/arrival_base_rates.json")
if arr_ok:
    BM, BL, BH, B0r = ARC["mid"], ARC["low"], ARC["high"], ARC["base"]
    BNC, BGK = ARC["mid_no_carry_in"], ARC["mid_grid_g3_kept"]
    def pw(c, y): return c["power_gw"][str(y)]
    def hue(v):
        """One decimal; two on a rounding edge (a stored value of x.x5, such as 33.95), so that it is not shown as 34.0 or 33.9."""
        return hu(v, 2) if round(v * 100) % 10 == 5 else hu(v)
    def py(c, y, k="blend"): return c[str(y)]["p_year"][k]
    def pk(c, y, k="blend"): return c[str(y)]["p_counting_stocks"][k]
    def p0(v):
        """Percent, half-up; one decimal when the stored share sits on a rounding edge (0.355 shows as 35.5%), as the
        doc's rule says (WP105)."""
        d = Decimal(repr(float(v))) * 100
        return f"{hq(d, Decimal(1).scaleb(-1 if d % 1 == Decimal('0.5') else 0))}%"
    def bar27(lo, hi): return "below this bar" if hi < breakeven else ("around this bar" if lo < breakeven else "above this bar")
    def bar28(lo, hi): return "below this bar" if hi < BS["power_switched_on_gw"] else ("around this bar" if lo < BP_["power_switched_on_gw"] else "above this bar")
    box_br27 = (f" If each grade arrives at the rate that 2025–2026 projects kept, 2027 gets {hu(pw(BM, 2027))} GW ({hu(pw(BL, 2027))} to {hu(pw(BH, 2027))} GW), "
                f"{bar27(pw(BL, 2027), pw(BH, 2027))} (section 7e).")
    box_br8 = (f"If each grade arrives at the rate that 2025–2026 projects kept, 2028 gets {hu(pw(BM, 2028))} GW ({hu(pw(BL, 2028))} to {hu(pw(BH, 2028))} GW), "
               f"{bar28(pw(BL, 2028), pw(BH, 2028))}, and most of the cushion comes from the part of the 2027 slip that arrives in 2028 (section 7e). ")
    read8_br = (f"If each grade arrives at the rate that 2025–2026 projects kept, 2028 still gets {hu(pw(BM, 2028))} GW ({hu(pw(BL, 2028))} to {hu(pw(BH, 2028))}), "
                f"{bar28(pw(BL, 2028), pw(BH, 2028)).replace('this bar', 'the bar')}, but 2027 falls to {hu(pw(BM, 2027))} GW, below its bar (section 7e). ")
    CWN = {"low": "low chips", "ours": "our chips", "money_x1_3": "money × 1.3", "at_capacity": "chips at the capacity of the supply chain"}
    cw_txt = and_([f"{CWN.get(k, k)} {hu(100 * v, 0)}%" for k, v in ARR["chip_weights"].items()])
    LABT = {"F": "F", "F2": "F, secondary", "Fs": "F, tracker or company"}
    br_facts = "<ul>" + "".join(f'<li><b>{esc(e["publisher"])}</b>' + (f' ({esc(e["date"])})' if e.get("date") else "") + f' [{LABT.get(e["label"], e["label"])}]. {esc(e["text"])} {link(e["url"])}</li>'
                                for e in BRI["evidence"]) + "</ul>"
    RTN = {"g1": "Grade 1: site and date", "g2_grid": "Grade 2, grid: utility filing with a year", "g2_onsite": "Grade 2, on-site: owner's date under a contract",
           "g3": "Grade 3: no year, or a permit that is not final", "g4": "Grade 4: no document", "carry_in": "Part of the 2027 slip that arrives in 2028",
           "lead_2028_g3_g4": "Extra factor on grades 3 and 4 in 2028"}
    t_br_rates = table(["Rate", "Low", "Mid", "High", "Basis"],
                       [[esc(RTN.get(k, k)), hu(v["low"], 2), hu(v["mid"], 2), hu(v["high"], 2), esc(v["basis"]) + f" [{v['label']}]"] for k, v in BRI["rates"].items()], num=(1, 2, 3))
    BRN = {"base": "The model as it is", "mid": "Mid rates; 70% of the 2027 slip arrives in 2028",
           "low": "Low rates; 50% of the 2027 slip arrives in 2028; grades 3 and 4 in 2028 × 50/60",
           "high": "High rates; 90% of the 2027 slip arrives in 2028", "mid_no_carry_in": "Mid rates; none of the 2027 slip arrives in 2028",
           "mid_grid_g3_kept": "Mid rates; the grid part of grade 3 kept as in the model", "mid_slip_to_2029": "Mid rates; 70% of the 2028 slip also arrives in 2029",
           "backtest": "Back-test rates: what named 2025–2026 projects kept (WORKPLAN row 39)"}
    t_br_cases = table(["Case", "Power switched on in 2027, GW", "In 2028, GW", "Chance that chips are the limit in 2027: our chips; reconciled chip mix",
                        "In 2028: our chips; reconciled chip mix; chips at capacity", "Chance that power waits for chips at the end of 2028 (reconciled chip mix)",
                        "Chips that wait for power at the end of 2027, GW (median)", "At the end of 2028, GW (median)"],
        [[esc(BRN.get(c["id"], c["text"])), hue(pw(c, 2027)), hue(pw(c, 2028)), f"{p0(py(c, 2027, 'ours'))}; {p0(py(c, 2027))}",
          f"{p0(py(c, 2028, 'ours'))}; {p0(py(c, 2028))}; {p0(py(c, 2028, 'at_capacity'))}", p0(pk(c, 2028)),
          hu(c["2027"]["idle_chips_end"][1]), hu(c["2028"]["idle_chips_end"][1])] for c in ARR["cases"]], num=(1, 2, 3, 4, 5, 6, 7))
    # chart: one panel for each year, the same scale; our model, the base rates, the reconciled mix and the outside views
    RSC = 80.0; C_OURS, C_BR, C_MIX, C_OUT = "#257de0", "#f47230", "#00b894", "#666666"
    def rx(v): return f"{hfmt(100 * v / RSC, 2)}%"
    def rmk(dot, color, lo=None, hi=None, band=False, tip=""):
        m = ""
        if lo is not None:
            m += f'<div class={"rb" if band else "rw"} style="left:{rx(lo)};width:{hfmt(100 * (hi - lo) / RSC, 2)}%;background:{color}" title="{esc(tip)}"></div>'
        return m + (f'<div class=rd style="left:{rx(dot)};background:{color}" title="{esc(tip)}"></div>'
                    f'<span class="rv{" l" if dot / RSC > 0.85 else ""}" style="left:{rx(dot)}">{hu(dot, 2) if round(dot * 100) % 10 == 5 else hu(dot)}</span>')
    def rrow(label, marks): return f'<div class=br><div class=bl>{label}</div><div class=bt><div class=rl>{marks}</div></div></div>'
    def panel(y, be, used):
        b0 = B0r[str(y)]["total_on"]; mix = ARR["reconciled_power_mix"][str(y)]["weighted_mean_gw"]
        rows_ = (rrow("Our model", rmk(b0[1], C_OURS, b0[0], b0[2], tip=f"Our model, {y}: median {hu(b0[1])} GW; P10 {hu(b0[0])} GW to P90 {hu(b0[2])} GW"))
                 + rrow("Base rates", rmk(pw(BM, y), C_BR, pw(BL, y), pw(BH, y), band=True, tip=f"Base rates, {y}: mid {hu(pw(BM, y))} GW; low {hu(pw(BL, y))} GW to high {hu(pw(BH, y))} GW"))
                 + rrow("Reconciled mix", rmk(mix, C_MIX, tip=f"Reconciled mix of power views, {y}: mean {hu(mix, 2)} GW"))
                 + "".join(rrow(esc(chn(o)), rmk(o["mid"], C_OUT, tip=f"{onm(o)}, {y}: {hu(o['mid'])} GW, on our basis")) for o in sorted(used, key=lambda o: o["mid"])))
        ticks_ = "".join(f'<span style="left:{100 * t / RSC:.2f}%">{t}</span>' for t in range(0, int(RSC) + 1, 10))
        return (f'<p class=sub style="margin:12px 0 0"><b>{y}</b>. Break-even: {be} GW (dashed line).</p><div class=pn>'
                f'<div class=rk style="left:calc(var(--lw) + (100% - var(--lw)) * {hfmt((BS["power_switched_on_gw"] if y == 2028 else breakeven) / RSC, 4)})"></div>'
                f'{rows_}<div class=br><div class=bl></div><div class="bt ax">{ticks_}</div></div></div>')
    chart_br = ('<div class=ch><div class=lg>'
                f'<span><i style="background:{C_OURS};border-radius:50%"></i>Our model: median, and P10 to P90</span>'
                f'<span><i style="background:{C_BR}"></i>Base rates: mid, and low to high</span>'
                f'<span><i style="background:{C_MIX};border-radius:50%"></i>Reconciled mix of power views (mean)</span>'
                f'<span><i style="background:{C_OUT};border-radius:50%"></i>Outside views, on our basis</span></div>'
                + panel(2027, hu(breakeven), used27) + panel(2028, f"{hu(BS['power_switched_on_gw'])} to {hu(BP_['power_switched_on_gw'])}", used28) + "</div>")
    gs27 = next((r["mid"] for r in used27 if r["id"].startswith("gs_us")), None); gs28 = next((r["mid"] for r in used28 if r["id"].startswith("gs_us")), None)
    jr27 = next((r for r in evidence["onsite_rows"] if "Project Jupiter" in r["project"]), None)
    jr28 = next((r for r in evidence8["onsite_rows"] if "Project Jupiter" in r["project"]), None)
    jup_txt = (f"<p><b>One named project is already late [F].</b> SemiAnalysis moved the first power of Oracle's Project Jupiter in New Mexico from 2027 to 2029. "
               f"The new gas pipeline (about 400,000 Dth a day) needs a full FERC review, and the change to fuel cells does not remove the need for the gas. "
               f"New Mexico had issued no air permit at our check of 2026-12-24, and the public hearing has no new date. "
               f"The ledger has {n0(jr27['nameplate_2027_mw'])} MW of Jupiter's nameplate in 2027, in class {jr27['permit_class']} (grade {CLS_GRADE[jr27['permit_class']]}), "
               f"and {n0(jr28['nameplate_2028_mw'])} MW in 2028, in class {jr28['permit_class_2028']} (grade {CLS_GRADE[jr28['permit_class_2028']]}; the air permit is pending): "
               f"about {hu(on_p50 * jr27['nameplate_2027_mw'] / np_sum)} GW and {hu(ld8(jr28['nameplate_2028_mw']))} GW of load. "
               f"At the mid rates, grade 3 keeps half of its load. We check the permit again from 2027-01-20 (WORKPLAN row 155).</p>") if (jr27 and jr28) else ""
    gs_txt = (f"Goldman Sachs already cuts project schedules by its on-time rates, and its US path gives {hu(gs27, 0)} GW in 2027, about the same as our model, "
              f"and {hu(gs28, 0)} GW in 2028, above our {hu(tot8)} GW. Thus a part of grades 3 and 4 is already an estimate of what arrives, not a schedule. ") if (gs27 and gs28) else ""
    MX = ARR["reconciled_power_mix"]
    BTP = f"{out_dir}/ontime_backtest.json"
    if "backtest" in ARC and os.path.exists(BTP):         # WORKPLAN row 39: sites/ontime_backtest.py
        BTO = J(BTP); BTB = ARC["backtest"]; bg = BTO["by_grade"]; bb = BTO["grade1_by_builder"]; cr = BTO["case_rates"]
        chk = [v["power_gw"]["2027"] for k, v in BTO["variants"].items() if k not in ("central", "raw")]
        hd = bb["hyperscaler"]["on_time"] + bb["developer"]["on_time"]; hn = bb["hyperscaler"]["n"] + bb["developer"]["n"]
        bt_txt = (f"<p><b>Back-test with named projects [E].</b> We scored {BTO['n_phases']} named US AI-campus phases that had a first-power date in 2026 "
                  f"(and some in 2025), by the grade that each phase had at the end of the year before (sites/ontime_backtest.py). Grade 1 switched on "
                  f"{p0(bg['1']['share_on_time'])} of its phases in the year ({p0(bg['1']['mw_share_on_time'])} of the MW): the phases of hyperscalers and "
                  f"established developers {hu(hd)} of {hn}, the miner and neocloud phases {p0(bb['miner_neocloud']['share_on_time'])}. Grade 2 on-site switched on "
                  f"{hu(bg['2o']['on_time'], 0)} of {bg['2o']['n']}, and grade 3 {hu(bg['3']['on_time'], 0)} of {bg['3']['n']}. With a prior at the mid rates "
                  f"(the weight of {BTO['prior_strength']} phases), the rates are {hu(cr['g1'], 2)} for grade 1 (weighted by the builders of the 2027 grade 1), "
                  f"{hu(cr['g2_onsite'], 2)} for grade 2 on-site, {hu(cr['g3'], 2)} for grade 3 and {hu(cr['g4'], 2)} for grade 4 (from grade 3). At these rates, "
                  f"2027 gets {hue(pw(BTB, 2027))} GW ({hue(min(chk))} to {hue(max(chk))} GW in the checks) and 2028 gets {hue(pw(BTB, 2028))} GW, and the chance "
                  f"that chips are the limit in 2027 is {p0(py(BTB, 2027))} with the reconciled chip mix. Thus the mid rates are a little high for 2027: "
                  f"the back-test is between the low and the mid case.</p>")
    else:
        bt_txt = ""
    sec8_br = f"""<h3>7e. On-time base rates: if each grade arrives at the rate that past projects kept</h3>
<p>The grades show how much of the number has a document. They do not show how much of it arrives on time. Outside trackers measured how many US data-center projects kept their dates in 2025 and 2026. This test gives each grade an on-time rate, moves the part that slips to the next year, and runs the gap model again on its own draws (sites/arrival_rates.py). Only our power path changes. The chips are our model, or the reconciled mix of chip worlds ({cw_txt}).</p>
<p><b>The evidence on delays.</b></p>{br_facts}
<p>The rates by grade are estimates [E]. Projects with a site, equipment, a hookup or vertical construction keep their dates, thus grades 1 and 2 keep most of their GW. Projects at the stage of an announcement or a permit application slip, thus grades 3 and 4 lose half or more. The model already takes only a part of the utility filings with a year (grade 2, grid), thus the mid and high cases do not cut them again.</p>{t_br_rates}
<p class=sub>The low, mid and high cases set every rate at its low, mid or high value. Thus they bound a run in which the rates move together; they are not a draw.</p>{chart_br}
<p class=sub>GW of facility power switched on in the year. The table shows the same numbers. The outside views are the rows of the reconciliation on our basis.</p>{t_br_cases}
<p class=sub>The yearly chance compares the chips of one year with the power of the same year. "Power waits for chips" counts the stocks: the chips and the power from earlier years that are not yet in use. Chips at capacity: money is ample, and chips arrive at the capacity of the supply chain.</p>
<p><b>What the test shows [I].</b> At the base rates, power becomes the more likely limit in 2027. At the mid rates, 2027 gets {hu(pw(BM, 2027))} GW ({hu(pw(BL, 2027))} to {hu(pw(BH, 2027))} GW), below the break-even of {hu(breakeven)} GW. The chance that chips are the limit in 2027 falls from {p0(py(B0r, 2027))} to {p0(py(BM, 2027))} with the reconciled chip mix ({p0(py(BL, 2027))} to {p0(py(BH, 2027))} from the low to the high rates). In 2028, chips stay the more likely limit for the year. 2028 gets {hu(pw(BM, 2028))} GW ({hu(pw(BL, 2028))} to {hu(pw(BH, 2028))} GW), above the break-even of {hu(BS['power_switched_on_gw'])} to {hu(BP_['power_switched_on_gw'])} GW, and the chance is {p0(py(BM, 2028))} ({p0(py(BL, 2028))} to {p0(py(BH, 2028))}; the model as it is: {p0(py(B0r, 2028))}). But the 2028 call now rests on the 2027 slip: if none of it arrives in 2028, 2028 gets {hu(pw(BNC, 2028))} GW and the chance is {p0(py(BNC, 2028))}.</p>
<p><b>The stocks move more than the yearly flow [I].</b> At the end of 2027, {hu(BM['2027']['idle_chips_end'][1])} GW of chips wait for power at the median (the model as it is: {hu(B0r['2027']['idle_chips_end'][1])} GW). At the end of 2028, {hu(BM['2028']['idle_chips_end'][1])} GW still wait. The chance that power waits for chips at the end of 2028 falls from {p0(pk(B0r, 2028))} to {p0(pk(BM, 2028))}, and the median idle power at the end of 2028 falls from {hu(B0r['2028']['idle_power_end'][1])} GW to {"zero" if BM['2028']['idle_power_end'][1] < 0.05 else hu(BM['2028']['idle_power_end'][1]) + " GW"}. Thus at the base rates, the credit risk moves from idle power at landlords and utilities in 2028 to idle chips at GPU lenders and neoclouds in 2027 and 2028.</p>
<p><b>Why the weights of the reconciliation stay [I].</b> The base rates can count a delay two times. {gs_txt}If the grid part of grade 3 is kept as in the model, 2027 gets {hu(pw(BGK, 2027))} GW and the chance is {p0(py(BGK, 2027))}. The base-rate mid for 2028 ({hu(pw(BM, 2028))} GW) is at the centre of the reconciled mix of power views (mean {hu(MX['2028']['weighted_mean_gw'], 2)} GW, median {hu(MX['2028']['weighted_median_gw'])} GW). Thus the base rates pull down, Goldman's US note pulls up, and the weights stay. Use the base rates as the downside view for 2027. For 2028, watch the part of the 2027 slip that arrives in 2028.</p>
{bt_txt}{jup_txt}"""
else:
    box_br27 = box_br8 = read8_br = ""
    sec8_br = "<h3>7e. On-time base rates</h3><p>This test needs a run of sites/arrival_rates.py.</p>"
_td8 = EV8["total_median_difference_gw"]       # WP117: the text follows the sign of the difference
td8_txt = (f"<p class=sub>Grade 4 also holds {hu(_td8)} GW that is not in the grid or the on-site column: the model's median total "
           f"({hu(tot8)} GW) is more than the sum of the medians of its two lines ({hu(grid8 + on8)} GW).</p>" if _td8 >= 0.05 else
           f"<p class=sub>Grade 4 is {hu(-_td8)} GW less than the sum of its grid and on-site columns: the model's median total "
           f"({hu(tot8)} GW) is less than the sum of the medians of its two lines ({hu(grid8 + on8)} GW).</p>" if _td8 <= -0.05 else "")
sec8 = f"""<h2>7. The 2028 number by quality of evidence</h2>
<p>The grades are the same as for 2027, with a 2028 date in place of a 2027 date. Two rules are new. (1) A document with no year, or with load by the end of 2028 and not by year, counts for 2028 only for the part that is left after the model's 2027 number in the same region. (2) Load above the low end of such a document has no document, and goes to grade 4.</p>{chart8}
<p class=sub>GW of facility power that starts in 2028 (model median). The scale is the same as in the 2027 chart. The table shows the same numbers.</p>{t_grade8}
{td8_txt}
<p>Grades 1 and 2 are {hu(g12_8)} GW ({pct(g12_8, tot8)}) of the 2028 number. In 2027 they are {hu(g12)} GW ({pct(g12, tot_p50)}). The grid line has {sup8} support: {pct(grid12_8, grid8)} of it is in grades 1 and 2, and {pct(GR8[3]['grid_gw'], grid8)} rests on signed load with no 2028 date. The on-site line has less support than in 2027: {pct(GR8[1]['onsite_gw'] + GR8[2]['onsite_gw'], on8)} of it is in grades 1 and 2, and {pct(OC8['P5']['project_list_nameplate_mw'], np8_sum)} of the 2028 project list has no permit record.</p>
<h3>7a. Grid hookups in 2028</h3>{t_gev8}
<p class=sub>* The named sites are more than the model's number, and the bridge counts only the model's number. PJM: the filings stop at 2028, thus the conversion takes the 2029 increase as equal to the 2028 increase [E]. With the model's peak use of {hu(PJ['u_peak'][1], 2)}, the filed increase of {gw(f28)} GW of summer peak is {hu(pjm_doc8)} GW of connected capacity.{ercot8}{serc8}</p>{t_regnotes8}
<h3>7b. On-site power in 2028: permit classes</h3>{t_cls8}
<p>"Load in the model" is the model's 2028 on-site load ({hu(on8)} GW) multiplied by the share of the class in the project list. The class changes in 2028 for {len(moved8)} rows: {esc('; '.join(f"{SHORT8.get(next((k for k in SHORT8 if r['project'].startswith(k)), ''), r['project'].split(' (')[0])} ({r['cls']} to {r['cls28']})" for r in moved8))}.</p>
<p>A fuel-cell plant needs only a minor permit in most states, and some states exempt it (see the notes in section 4c). Thus for fuel cells the test is a customer contract with a date (class P2), not a permit record.</p>
{t_prow8}{('<p class=sub>Rows with no nameplate in 2028: ' + esc('; '.join(zero8)) + '.</p>') if zero8 else ''}
<h3>7c. What the 2028 call needs</h3>
<p>Chips become the limit in 2028 only if power switched on is more than approximately {hu(BS['power_switched_on_gw'])} GW (the base case with 2028 changed alone) to {hu(BP_['power_switched_on_gw'])} GW (the whole power path scaled down; from the reconciliation). The model's median is {hu(tot8)} GW. Documents with a 2028 date support {hu(g12_8)} GW. Thus {hu(BS['from_grades_3_and_4_gw'])} to {hu(BP_['from_grades_3_and_4_gw'])} GW must come from the {hu(g34_8)} GW in grades 3 and 4 ({pct(BS['from_grades_3_and_4_gw'], g34_8)} to {pct(BP_['from_grades_3_and_4_gw'], g34_8)}). If more than {hu(BP_['slip_that_makes_power_the_limit_gw'])} to {hu(BS['slip_that_makes_power_the_limit_gw'])} GW of grades 3 and 4 slips ({pct(BP_['slip_that_makes_power_the_limit_gw'], g34_8)} to {pct(BS['slip_that_makes_power_the_limit_gw'], g34_8)}), power is the limit in 2028.</p>
<p>If money is ample and chips arrive at the capacity of the supply chain, the bar is {hu(BC['power_switched_on_gw'])} GW. Then a slip of more than {hu(BC['slip_that_makes_power_the_limit_gw'])} GW ({pct(BC['slip_that_makes_power_the_limit_gw'], g34_8)} of grades 3 and 4) makes power the limit.</p>
<p>{out8_txt} The model gives a chance of {pct(EV8['chance_chips_limit_2028']['inside_view'], 1)} that chips are the limit in 2028. With the weights of the reconciliation, the chance is {pct(EV8['chance_chips_limit_2028']['reconciled'], 1)}.</p>
<p><b>The analyst's reading [I].</b> The 2028 number has {cmp8} the 2027 number. Documents with a 2028 date support {pct(g12_8, tot8)} of it, against {pct(g12, tot_p50)} for 2027. The call that chips are the limit in 2028 needs approximately {hu(BS['from_grades_3_and_4_gw'], 0)} to {hu(BP_['from_grades_3_and_4_gw'], 0)} GW of power that no document dates to 2028 today. The grid line has {sup8} support: named sites and {and_([DOCS8[k] for k in dated8 if k in DOCS8])} date {pct(grid12_8, grid8)} of it, and {rest_grid8}. The risk is the on-site line, where {pct(OC8['P5']['project_list_nameplate_mw'], np8_sum)} of the project list has no permit record or no single site. {read8} Texas holds {pct(tx_doc8, g12_8)} of the documented 2028 power, thus a stop of new Texas power is the largest single risk to the call (section 7d). {read8_br}{NUM[len(moves8)]} kinds of document can move the 2028 grades: {'; '.join(moves8[:-1])}; and {moves8[-1]}.</p>
{sec8_tx}{sec8_br}"""
html = f"""<!doctype html><html lang=en><head><meta charset=utf-8><meta name=viewport content="width=device-width,initial-scale=1">
<title>US power switched on in 2027 and 2028: the evidence for the model numbers</title><style>
body{{font:15px/1.5 -apple-system,Segoe UI,Roboto,Helvetica,Arial,sans-serif;color:#1c2330;background:#fff;margin:0}}
main{{max-width:1080px;margin:0 auto;padding:28px 20px 60px}} h1{{font-size:25px;line-height:1.25;margin:0 0 6px}} h2{{font-size:18px;margin:30px 0 8px}} h3{{font-size:15px;margin:20px 0 4px}} .nw{{white-space:nowrap}} th.n{{white-space:normal}}
p{{margin:8px 0}} .sub{{color:#5a6474}} .box{{background:#f4f6f9;border-left:4px solid #257de0;padding:12px 16px;margin:16px 0;border-radius:4px}}
.tw{{overflow-x:auto;margin:10px 0}} table{{border-collapse:collapse;width:100%;font-size:13.5px}} th,td{{padding:6px 8px;border-bottom:1px solid #e3e7ee;text-align:left;vertical-align:top}}
th{{background:#f4f6f9;font-weight:600}} .n{{text-align:right;font-variant-numeric:tabular-nums;white-space:nowrap}} .r{{color:#5a6474;font-size:12px}}
@media screen and (max-width:760px){{table{{min-width:640px}}}}
ul{{margin:6px 0 6px 20px;padding:0}} li{{margin:4px 0}} .foot{{color:#5a6474;font-size:12.5px;margin-top:28px}} a{{color:#1b64be}}
.ch{{margin:14px 0 4px}} .lg{{display:flex;flex-wrap:wrap;gap:6px 18px;font-size:13px;margin:0 0 10px}} .lg i{{display:inline-block;width:12px;height:12px;border-radius:2px;margin-right:6px;vertical-align:-1px}}
.br{{display:flex;align-items:center;margin:6px 0}} .bl{{flex:0 0 112px;font-size:13px;line-height:1.3}} .bt{{flex:1 1 auto;position:relative;min-width:0}}
.bb{{display:flex;gap:2px;height:36px;border-radius:0 4px 4px 0;overflow:hidden}} .sg{{display:flex;align-items:center;justify-content:center;font-size:13px;font-variant-numeric:tabular-nums;min-width:0;overflow:hidden}}
.sg:hover{{filter:brightness(1.12)}} .sg.s0 span{{display:none}} .ax{{height:20px;font-size:12px;color:#5a6474;border-top:1px solid #e3e7ee}} .ax span{{position:absolute;top:3px;transform:translateX(-50%)}} .ax span:first-child{{transform:none}} .ax span:last-child{{transform:translateX(-100%)}}
@media screen and (max-width:760px){{.sg.s1 span{{display:none}} .bl{{flex-basis:80px}}}}
.pn{{position:relative;--lw:112px}} .rl{{position:relative;height:24px}} .rw{{position:absolute;top:11px;height:2px;border-radius:1px}} .rb{{position:absolute;top:6px;height:12px;border-radius:2px;opacity:.45}}
.rd{{position:absolute;top:12px;width:11px;height:11px;border-radius:50%;transform:translate(-50%,-50%);box-shadow:0 0 0 2px #fff}} .rv{{position:absolute;top:4px;font-size:12px;line-height:16px;white-space:nowrap;background:#fff;padding:0 3px;transform:translateX(8px)}} .rv.l{{transform:translateX(calc(-100% - 8px))}}
.rk{{position:absolute;top:0;bottom:30px;border-left:2px dashed #191919;pointer-events:none}}
@media screen and (max-width:760px){{.pn{{--lw:80px}}}}
</style></head><body><main>
<h1>US power switched on in 2027 and 2028: the evidence for the model's numbers</h1>
<p class=sub>Evidence collected on {esc(PERM['as_of'])}. Site tracker downloaded on {esc(pull)}. Model: gap model v4.11, base case. All values are facility power.</p>
<div class=box><p><b>Result.</b> Documents with a 2027 date support {hu(g12)} GW of the model's {hu(tot_p50)} GW ({pct(g12, tot_p50)}). Documents with no 2027 date, and permits that are not final, support {hu(GR[3]['total_gw'])} GW. No document supports {hu(GR[4]['total_gw'])} GW.</p>
<p><b>The grid line ({hu(grid_p50)} GW) has good support.</b> PJM utilities filed {hu(pjm_doc[0])} to {hu(pjm_doc[1])} GW of firm load for 2027, and the model uses {hu(REG_MODEL[Y]['PJM'][1])} GW. ERCOT verified {rg(grid_ev['ERCOT']['document_gw'])} GW of loads that are ready, and the model uses {hu(REG_MODEL[Y]['ERCOT'][1])} GW. The risk on this line is a change of rules, not a lack of projects.</p>
<p><b>The on-site line ({hu(on_p50)} GW of load) has weak support.</b> Plants with an issued permit, a known tenant and a 2027 date are {pct(perm_np['P1'], np_sum)} of the project list. Plants with a permit that is not final are {pct(perm_np['P4'], np_sum)}. Rows with no permit record are {pct(perm_np['P5'], np_sum)}. The model has {npm} GW of nameplate that starts in 2027. The high case of the public tracker is {hu(CC['cleanview_starts_2027_gw'][1])} GW.</p>
<p><b>What the 2027 call needs.</b> Chips become the limit only if power switched on is more than approximately {hu(breakeven, 0)} GW. If the grid delivers its median, on-site plants must supply {hu(BE['onsite_nameplate_needed_gw'])} GW of nameplate. Plants with a permit, a tenant and a date cover {hu(BE['permits_issued_with_tenant_and_date_gw'][0])} to {hu(BE['permits_issued_with_tenant_and_date_gw'][1])} GW. Plants that the owner dates to 2027 add {hu(BE['owner_dated_gw'])} GW. Thus the call needs {hu(BE['more_needed_gw'][0])} to {hu(BE['more_needed_gw'][1])} GW more, and {hu(BE['pending_permits_gw'])} GW waits for a permit.{box_br27}</p>
<p><b>2028.</b> Documents with a 2028 date support {hu(g12_8)} GW of the model's {hu(tot8)} GW ({pct(g12_8, tot8)}). Chips become the limit in 2028 only if power switched on is more than approximately {hu(BS['power_switched_on_gw'], 0)} to {hu(BP_['power_switched_on_gw'], 0)} GW. Thus {pct(BS['from_grades_3_and_4_gw'], g34_8)} to {pct(BP_['from_grades_3_and_4_gw'], g34_8)} of the {hu(g34_8)} GW in grades 3 and 4 must arrive. {box_out8} Texas has {pct(T_low8, tot8)} to {pct(T_high8, tot8)} of the 2028 number and {pct(tx_doc8, g12_8)} of its documented part; with no new Texas power in 2028, {hu(HI_['power_left_gw'])} to {hu(LO_['power_left_gw'])} GW is left, still above the bar{(", but the reconciled chance that chips are the limit falls from " + hu(100 * ch8(B0_, 'reconciled'), 1) + "% to " + hu(100 * ch8(HI_, 'reconciled'), 1) + "–" + hu(100 * ch8(LO_, 'reconciled'), 1) + "%") if txf_ok else ""}. {box_br8}Section 7 has the details.</p>
<p><b>Named sites.</b> {gw(S[2027]['named_mw'])} GW ({pct(S[2027]['named_mw'], MODEL[2027]['total'][1] * 1000)}) of the 2027 number has a named site. Sources other than the site tracker add {gw(S[2027]['other_source_mw'])} GW. The site tracker shows {pct(S[2026]['tracker_mw'], MODEL[2026]['total'][1] * 1000)} of the 2026 number and {pct(S[2027]['tracker_mw'], MODEL[2027]['total'][1] * 1000)} of the 2027 number.</p></div>
<h2>1. Terms</h2><ul>
<li><b>Power switched on</b>: new data-center power that starts to operate in a calendar year. It is the sum of grid hookups and on-site load.</li>
<li><b>Grid hookups</b>: new data-center load that a utility connects to the grid.</li>
<li><b>On-site load</b>: data-center load that a power plant at the site supplies. Nameplate is the rated output of the plant. The model divides nameplate by {hu(MODEL[2027]['ob'], 2)} in 2027 to get load, because sites install spare units.</li>
<li><b>Tracked site</b>: a US campus in Epoch AI's public tracker ({len(dc)} sites). Epoch dates each capacity step from satellite images, permits and company statements.</li>
<li><b>Named site</b>: a tracked site, a phase that the company dates, a site from another public source, or an on-site power project at one known site.</li>
<li><b>Grade 1, site and date</b>: a named site with a 2027 date. For on-site power, the air permit of the plant is also issued and the tenant is known.</li>
<li><b>Grade 2, firm contract and date</b>: a document of a utility or a grid operator gives firm load with a 2027 date. The document does not name the sites. For on-site power, the owner dates the plant to 2027 under a customer contract, and a final permit was not confirmed.</li>
<li><b>Grade 3, document with no 2027 date</b>: a utility reports signed load, or load under construction, with no year. For on-site power, the permit is issued with no tenant, or the permit is not final.</li>
<li><b>Grade 4, no document</b>: on-site rows with no permit record, and projects that the owner dates after 2027.</li>
<li><b>Air permit</b>: the approval of a state agency to build a plant that burns fuel. A large on-site gas plant cannot legally operate as a primary supply without it.</li></ul>
<h2>2. The 2027 number by quality of evidence</h2>{chart}
<p class=sub>GW of facility power that starts in 2027 (model median). The bars use the same scale here and in the 2028 chart (section 7). The table shows the same numbers.</p>{t_grade}
<p>Grades 1 and 2 are the part that a document dates to 2027: {hu(g12)} GW. For on-site power the test is the air permit, not the tracker date. A tracked site with an on-site plant is in grade 1 only if the permit of the plant is issued.</p>
<h2>3. Grid hookups: documents of utilities and grid operators</h2>
<p>The bridge grades only the part of each region's number that has no named site. Thus a site that is in a utility filing and in the site list is counted one time. Two sites take power from the grid and from an on-site plant (Colossus 2 and Meta Prometheus). The bridge counts their plants in the on-site line and adds nothing for them to the grid line.</p>{t_gev}
<p class=sub>* The named sites are more than the model's number, and the bridge counts only the model's number. "Documents" is the load that the documents show. Where the documents give no year, the load connects during several years.</p>{t_regnotes}
<h3>3a. PJM: what each utility filed on 2026-09-29</h3>{t_pjm}{pjm_other}
<h3>3b. ERCOT: the documents</h3>{facts("ERCOT")}
<h3>3c. SERC, WECC and SPP: the documents</h3><p><b>SERC.</b></p>{facts("SERC")}<p><b>WECC.</b></p>{facts("WECC")}<p><b>SPP.</b></p>{facts("SPP")}
{sec3d}
<h2>4. On-site power: air permits</h2>
<p>The model's on-site number comes from equipment: the makers' delivery lists and a list of {len(perm_rows)} project rows. This section gives each row a permit class.</p>{t_cls}
<p>"Load in the model" is the model's on-site load ({hu(on_p50)} GW) multiplied by the share of the class in the project list. "Permits and owner plans found" is the full size of the plants in the list below. A plant can start during more than one year.</p>
<h3>4a. The permit list</h3>{t_perm}<p class=sub>Labels: F = a primary document that was read. F2 = a report of a primary document. Fs = a tracker or the company.</p>
<h3>4b. Each row of the project list</h3>{t_prow}
<h3>4c. Trackers of on-site power, and notes</h3>{trk_txt}{perm_notes}
<h2>5. Checks against independent sources</h2>{t_cc}
<p>The independent totals are below the model's level and above the model's growth rate. The sources do not use the same definitions, thus no source confirms or rejects the number.</p>
<h2>6. What the 2027 call needs, and what can change it</h2>
<p>Chips become the limit in 2027 only if power switched on is more than approximately {hu(breakeven)} GW. The model's median is {hu(tot_p50)} GW. If the grid delivers its median ({hu(grid_p50)} GW), on-site plants must supply {hu(BE['onsite_load_needed_gw'])} GW of load. This is {hu(BE['onsite_nameplate_needed_gw'])} GW of nameplate at the overbuild ratio of {hu(ob27, 2)}. Plants with an issued permit, a tenant and a date are {hu(BE['permits_issued_with_tenant_and_date_gw'][0])} to {hu(BE['permits_issued_with_tenant_and_date_gw'][1])} GW (a part of the xAI plant started before 2027). Plants that the owner dates to 2027 are {hu(BE['owner_dated_gw'])} GW. Thus {hu(BE['more_needed_gw'][0])} to {hu(BE['more_needed_gw'][1])} GW more must come from the {hu(BE['pending_permits_gw'])} GW that waits for a permit, or from fleets.</p>{t_sc}
<p>The model gives a weight of 70% to the base case and 30% to the case with grid hookups at the pace of the government data. With these weights, the chance that chips are the limit in 2027 is {pct(EV['weighted_chance_chips_limit_2027'], 1)}.</p>
<p>Texas is at least {hu(TX['total_gw'])} GW of the {hu(tot_p50)} GW ({pcs(TX_SHARE_RAW, TX['share'])}): {hu(TX['ercot_grid_gw'])} GW of grid hookups in ERCOT and {hu(TX['onsite_load_gw'])} GW of on-site load at projects in Texas. These rules and decisions can change the number:</p>{rules}
<p>Dates that can move a number to a different grade: 2027-01-15, PJM posts its 2027 load forecast (its preview of 2026-12-18 moved the data-center path earlier, not lower). 2027-01-19, the new Texas governor takes office. The New Mexico decision on the Project Jupiter permit has no date, and its public hearing has no new date (check of 2026-12-24). One trade report expects the Texas decision on the Nexus Hubbard permit in mid-January 2027. Past dates: on 2026-12-16 ERCOT told the Texas utility commission that approvals to energize resume now for verified base loads (filing for the meeting of 2026-12-17); no commission order was found by 2026-12-18. A Texas public meeting on the Abilene draft air permits was set for 2026-12-21; at our check of 2026-12-24 the permits were still drafts, and requests for a contested-case hearing were on file.</p>
<p><b>The analyst's reading [I].</b> The documents support the grid line. In PJM and ERCOT the dated documents are {hu(min(doc_x))} to {hu(max(doc_x))} times the model's numbers.{nerc_read} The on-site line has support between {hu(otp['btm_load'][1])} GW of load (the pace of the project trackers) and {hu(on_p50)} GW (the model). Thus the evidence supports {hu(otp['total_on'][1])} to {hu(tot_p50)} GW for 2027, and the model's median is at the top of this range. The call that chips are the limit in 2027 needs more than approximately {hu(breakeven)} GW.</p>
{sec8}
<h2>8. Named sites against the model, by year</h2>{t_sum}
<p>A company-dated phase moves capacity from 2028 to 2027. This is why its 2028 value is negative. The tracker steps by half-year are: {", ".join(f"{k}: {gw(v)} GW" for k, v in H.items())}.</p>
<h2>9. Named sites on the grid in 2027, by region</h2>{t_reg}
{t_basis}<p>The model's regional numbers come from utility and grid-operator data. Each one is a range that the analyst set from those data. They do not come from site lists. In 2026 the named sites were more than the model's number in some regions. A tracker step shows the full design power of a building on its first day. Metered load increases more slowly.</p>
<h2>10. On-site power in 2027: the equipment view</h2>{t_on}
<p>The model uses the equipment view for this line. The makers' delivery lists support {hu(TURB['comparison']['2027']['supply_lens_p10_p50_p90'][1])} GW of nameplate in 2027. The project list supports {hu(TURB['comparison']['2027']['project_lens_p10_p50_p90'][1])} GW in a simulation. The dates in the project list are estimates.</p>
<h2>11. The ledger: every named site and project</h2><p>Values are MW of facility power added in the calendar year. "2027 after slips" is the expected value from the lab-chain model, where that model includes the site.</p><h3>11a. Tracked sites with a capacity step in 2026, 2027 or 2028</h3><p>{n_trk} sites have a step in 2027. A star shows a site whose dates changed after the models ran. A permit class in brackets shows the class of the on-site plant.</p>{t_trk}<h3>11b. Phases that the company dates earlier than the tracker</h3><p>The tracker puts each of these campuses at its end date in 2028, or does not list it. The company plans show a first phase in 2027. The ledger moves that phase from 2028 to 2027.</p>{t_ph}<h3>11c. Named sites from other public sources</h3><p>IT load from the company, multiplied by {EXTRA['facility_per_it']} to get facility power. These sites were found and not counted:</p>{not_counted}{t_ot}<p>{esc(EXTRA['limits'])}</p><h3>11d. On-site power projects at one site that the tracker does not date</h3><p>The on-site power model gives the median nameplate that starts in each year. Load is nameplate divided by the overbuild ratio.</p>{t_pr}<h3>11e. On-site power with no single site</h3><p>These rows are not in the named-site total. Seven rows name a maker or a buyer, and the equipment goes to more than one site. The last row is a long tail with no names.</p>{t_gr}
<h2>12. Limits</h2><ul>
<li>The grades are classes that the analyst set. A different analyst can put a document in the adjacent grade.</li>
<li>Documents of utilities and grid operators do not name sites. The bridge cannot show that a filed load in one region is a different project from a named site.</li>
<li>The 2028 grades use the documents of the 2027 grades. Few documents give a load by year after 2027, thus more of the 2028 number is in grade 3. The PJM filings stop at 2028, and the conversion to calendar 2028 takes the 2029 increase as equal to the 2028 increase.</li>
<li>Permit facts come from agency notices, news reports and trackers. One permit document was read in full (Abilene). The agencies' own files were not searched.</li>
<li>Public sources add few named sites. A full list of sites with dates needs a commercial database.</li>
<li>The tracker follows large AI campuses. It does not follow most cloud regions, colocation buildings and smaller sites. Utilities serve many of these.</li>
<li>A tracker date is a plan. The lab-chain model expects {hu(ws18['expected_2027_gw'])} GW from {hu(ws18['plan_2027_gw'])} GW of planned 2027 capacity at its {len(CHAINS['sites'])} campuses.</li>
<li>The supply class of each site (grid, on-site, both) is an estimate. Four sites have both supplies, and the split is not public.</li>
<li>{("The tracker changed after the models ran. " + esc(chg) + ". The models still use the older dates.") if changes else "The tracker dates are the same as the dates that the models used."}</li></ul>
<p class=foot>Sources: Epoch AI, Frontier Data Centers (CC BY 4.0); PJM Load Analysis Subcommittee filings of 2026-09-29; ERCOT reports of 2026-12-10; state permit records and the reports that the tables link; this repository's grid, on-site power and lab-chain models. Files: sites/inputs/onsite_permits.json, sites/inputs/utility_evidence.json, sites/inputs/extra_sites.json, sites/out/site_ledger.tsv and sites/out/site_ledger.json. Script: sites/site_ledger.py.</p>
</main></body></html>"""
open(html_path, "w", encoding="utf-8").write(html)

# ---------- console ----------
print("tracker pull date:", pull, "| sites:", len(dc), "| changes since the model pull:", changes)
for y in YEARS: print(y, json.dumps(summary[y]))
for y in YEARS: print(y, "lines", json.dumps(lines[y]))
print("regions 2027:", json.dumps({k: (v["model_grid_gw"][1], v["named_grid_mw"], v["named_both_mw"], v["share"], v["sites"]) for k, v in regions[2027].items()}))
print("regions 2026:", json.dumps({k: (v["model_grid_gw"][1], v["named_grid_mw"], v["named_both_mw"], v["share"]) for k, v in regions[2026].items()}))
print("on-site equipment 2027:", json.dumps(equip_view[2027]))
print("half-years:", halves, "| lab chains:", ws18, "| break-even 2027 GW:", hround(breakeven, 1))
print("rows:", len(rows), collections.Counter(r["kind"] for r in rows))
print("evidence 2027, GW by grade:", json.dumps(grades))
print("on-site by permit class:", json.dumps({c: (v["project_list_nameplate_mw"], v["share"], v["load_gw"], v["permits_found_mw"]) for c, v in onsite_cls.items()}))
print("PJM filed peak increase MW:", f27, f28, "| as capacity in 2027, GW:", [hround(x, 2) for x in pjm_doc], "| break-even:", json.dumps(evidence["breakeven"]), "| Texas:", json.dumps(evidence["texas"]))
print("evidence 2028, GW by grade:", json.dumps(grades8), "| grades 1+2:", hround(g12_8, 2), "| break-even 2028:", json.dumps(evidence8["breakeven"]),
      "| outside median:", hround(out_med8, 1), "| chance chips limit 2028:", json.dumps(evidence8["chance_chips_limit_2028"]))
print("grid 2028 by region:", json.dumps({k: (v["kind"], v["model_gw"][1], v["named_counted_mw"], v["no_named_site_mw"], v["document_gw"], v["above_the_documents_mw"]) for k, v in grid_ev8.items()}))
print("on-site 2028 by class:", json.dumps({c: (v["project_list_nameplate_mw"], v["share"], v["load_gw"]) for c, v in onsite_cls8.items()}))
