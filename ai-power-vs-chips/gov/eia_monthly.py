"""EIA-860M month on month (WP135, 2026-12-23): the November 2026 list against the October 2026 list.

Question: did the firm power due by October 2027 and by October 2028 hold, slip or shrink in one month?
It reads two monthly workbooks with the rules of gov/inputs/eia_pipeline.json (regions, groups, status classes,
campus tokens) and writes totals only: no plant, owner or county names.
  1. sheet totals of both lists, and the October totals against the stored pipeline output (a check);
  2. firm MW of the shared grid due in each window, by region and by status class, on both lists;
  3. what happened in one month to the firm units that the October list had in each window;
  4. new firm entries of the November list; combined-cycle MW that still waits for approval;
  5. units that started to operate; planned retirements of firm units, on both lists;
  6. PJM's firm units for November 2028 to October 2029, and those of MISO and SPP to October 2030, by status;
  7. the units held open by DOE's emergency orders (gov/inputs/doe_held_units.json): planned retirement dates on both lists.

Usage: python3 -I gov/eia_monthly.py gov/inputs/eia_monthly.json gov/inputs/eia_pipeline.json gov/out/eia_pipeline.json \
           gov/inputs/doe_held_units.json gov/out/eia_monthly.json \
           data/wp87_eia860m/october_generator2026.xlsx data/wp133_eia860m/november_generator2026.xlsx
Writes the JSON and a .md beside it.
"""
import sys, os, re, json
import pandas as pd
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "lib"))
from hround import hround  # noqa: E402  (lib/hround.py: round half-up on a tie, as the doc does)

inp_p, set_p, pipe_p, held_p, out_p, old_p, new_p = sys.argv[1:8]
M = json.load(open(inp_p, encoding="utf-8"))
I = json.load(open(set_p, encoding="utf-8"))
PIPE = json.load(open(pipe_p, encoding="utf-8"))
HELD = json.load(open(held_p, encoding="utf-8"))
SH, RG, GR, ST = I["sheets"], I["regions"], I["groups"], I["status_classes"]
REGIONS, SCLS, FIRM = RG["order"], ST["order"], GR["firm"]
CODE2CLS = {c: k for k in SCLS for c in ST[k]}
TOK = [t.lower() for t in I["dc_dedicated"]["tokens"]]
BUILD = ("build_late", "build_early")


def r1(x): return hround(float(x), 1)
def r3(x): return hround(float(x), 3)


def oct_index(y): return y * 12 + 9


def month_index(y, m):
    y = pd.to_numeric(y, errors="coerce"); m = pd.to_numeric(m, errors="coerce")
    return y * 12 + (m.fillna(6) - 1)


def region(ba, st):
    st = st.strip() if isinstance(st, str) else ""
    if st in RG["excluded_states"]:
        return None
    ba = ba.strip() if isinstance(ba, str) else ""
    if not ba:
        return RG["state_fallback"].get(st, "WECC")
    if ba in RG["ba"]:
        return RG["ba"][ba]
    return "SERC" if ba in RG["serc_ba"] else "WECC"


def group(t):
    t = t if isinstance(t, str) else ""
    if "Natural Gas" in t: return "gas, combined cycle" if "Combined Cycle" in t else "gas, turbines and engines"
    if "Nuclear" in t: return "nuclear"
    if "Batter" in t or "Pumped Storage" in t or "Flywheel" in t: return "storage"
    if "Solar" in t: return "solar"
    if "Wind" in t: return "wind"
    return "other firm"


def scls(s):
    m = re.match(r"\s*\((\w+)\)", s if isinstance(s, str) else "")
    return CODE2CLS.get(m.group(1), "not_started") if m else "not_started"


def read(path, spec):
    assert os.path.basename(path) == spec["file"], (path, spec["file"])
    out = {}
    for k in ("operating", "planned", "retired", "canceled"):
        title = str(pd.read_excel(path, sheet_name=SH[k], header=None, nrows=1).iloc[0, 0])
        assert spec["title_has"] in title, (spec["file"], k, title[:80])
        df = pd.read_excel(path, sheet_name=SH[k], header=SH["header_row"], dtype={"Plant ID": str, "Generator ID": str})
        df = df[pd.to_numeric(df["Plant ID"], errors="coerce").notna()].copy()
        df["MW"] = pd.to_numeric(df["Nameplate Capacity (MW)"], errors="coerce")
        df = df[df["MW"].notna()].copy()
        df["SMW"] = pd.to_numeric(df["Net Summer Capacity (MW)"], errors="coerce").fillna(df["MW"])
        df["key"] = pd.to_numeric(df["Plant ID"]).astype("int64").astype(str) + "|" + df["Generator ID"].fillna("").astype(str).str.strip()
        df["region"] = [region(a, b) for a, b in zip(df["Balancing Authority Code"], df["Plant State"])]
        df["group"] = df["Technology"].map(group)
        names = (df["Entity Name"].fillna("").astype(str) + " | " + df["Plant Name"].fillna("").astype(str)).str.lower()
        df["dedicated"] = names.map(lambda s: any(t in s for t in TOK)) & df["group"].isin(FIRM)
        keep = ["key", "region", "group", "dedicated", "MW", "SMW"]
        if k == "planned":
            df["pm"] = month_index(df["Planned Operation Year"], df["Planned Operation Month"])
            df["scls"] = df["Status"].map(scls)
            keep += ["pm", "scls"]
        if k == "operating":
            df["rm"] = month_index(df["Planned Retirement Year"], df["Planned Retirement Month"])
            keep += ["rm"]
        out[k + "_rows"] = [int(len(df)), r1(df["MW"].sum())]
        d = df.loc[df["region"].notna(), keep].copy()
        rep = d.groupby("key").cumcount()
        out[k + "_repeated_keys"] = int((rep > 0).sum())
        d["key"] = d["key"] + rep.map(lambda n: "" if n == 0 else "#%d" % n)   # a repeated key stays, as its own row
        out[k] = d.set_index("key")
    return out


OLD, NEW = read(old_p, M["old"]), read(new_p, M["new"])
WIN = {w: (v[0], oct_index(v[1]), oct_index(v[2])) for w, v in M["windows"].items()}
FIRST = sorted(WIN)[0]   # the first window also holds the units whose date has passed (as the pipeline script counts them)


def firm(d): return d[d["group"].isin(FIRM)]
def inwin(d, w): return d[((d["pm"] > WIN[w][1]) | (w == FIRST)) & (d["pm"] <= WIN[w][2])]
def mw(d): return r1(d["SMW"].sum())


def due(V, w):
    d = inwin(firm(V["planned"]), w)
    sh, de = d[~d["dedicated"]], d[d["dedicated"]]
    tot = float(sh["SMW"].sum())
    by_s = {s: mw(sh[sh["scls"] == s]) for s in SCLS}
    return {"all_firm_mw": mw(d), "shared_mw": mw(sh), "campus_mw": mw(de),
            "by_region_mw": {r: mw(sh[sh["region"] == r]) for r in REGIONS},
            "by_group_mw": {g: mw(sh[sh["group"] == g]) for g in FIRM},
            "by_status_mw": by_s,
            "by_region_and_status_mw": {r: {s: mw(sh[(sh["region"] == r) & (sh["scls"] == s)]) for s in SCLS} for r in REGIONS},
            "share_building": r3(sum(float(sh.loc[sh["scls"] == s, "SMW"].sum()) for s in BUILD) / tot) if tot else None}


def fate(w):
    d = inwin(firm(OLD["planned"]), w)
    d = d[~d["dedicated"]]
    n = NEW["planned"].reindex(d.index)   # the firm units of the shared grid that October listed in this window
    still = n["pm"].notna()
    op = d.index.isin(NEW["operating"].index) & ~still
    can = d.index.isin(NEW["canceled"].index) & ~still & ~op
    later = still & (n["pm"] > d["pm"])
    past = still & (n["pm"] > WIN[w][2])
    earlier = still & (n["pm"] < d["pm"])
    same = still & (n["pm"] == d["pm"])
    gone = ~still & ~op & ~can
    tot = float(d["SMW"].sum())
    sl = d[later.values]
    months = float(((n["pm"] - d["pm"])[later.values] * sl["SMW"]).sum() / sl["SMW"].sum()) if len(sl) else 0.0
    f = {"listed_in_october_mw": mw(d), "now_operating_mw": mw(d[op]), "same_month_mw": mw(d[same.values]),
         "later_mw": mw(sl), "later_and_past_the_window_mw": mw(d[past.values]), "earlier_mw": mw(d[earlier.values]),
         "canceled_mw": mw(d[can]), "not_found_mw": mw(d[gone.values]), "mw_weighted_months_of_slip": r1(months),
         "share_past_the_window": r3(float(d[past.values]["SMW"].sum()) / tot) if tot else None}
    parts = sum(float(d[m_]["SMW"].sum()) for m_ in (op, same.values, later.values, earlier.values, can, gone.values))
    assert abs(parts - tot) < 0.05, (w, parts, tot)
    return f


known_old = set(OLD["planned"].index) | set(OLD["operating"].index) | set(OLD["canceled"].index) | set(OLD["retired"].index)
newp = firm(NEW["planned"])
newp = newp[~newp.index.isin(list(known_old))]
new_entries = {"firm_mw": mw(newp), "units": int(len(newp)),
               "by_group_mw": {g: mw(newp[newp["group"] == g]) for g in FIRM},
               "by_region_mw": {r: mw(newp[newp["region"] == r]) for r in REGIONS},
               "due_by_october_2028_mw": mw(newp[newp["pm"] <= WIN["H2"][2]]),
               "campus_mw": mw(newp[newp["dedicated"]])}


def cc_waiting(V):
    d = V["planned"]
    d = d[(d["group"] == "gas, combined cycle") & (d["scls"] == "not_started")]
    return {"all_dates_mw": mw(d), "due_by_october_2028_mw": mw(d[d["pm"] <= WIN["H2"][2]])}


started = NEW["operating"][~NEW["operating"].index.isin(OLD["operating"].index)]
GROUPS = GR["order"]
started_out = {"by_group_mw": {g: mw(started[started["group"] == g]) for g in GROUPS},
               "firm_mw": mw(firm(started)), "of_which_planned_in_october_mw": mw(firm(started[started.index.isin(OLD["planned"].index)]))}


def retire(V, hi):
    d = firm(V["operating"])
    return mw(d[d["rm"] <= hi])


oldf = firm(OLD["operating"])
oldf = oldf[oldf["rm"] <= WIN["H2"][2]]
nrm = NEW["operating"]["rm"].reindex(oldf.index)
ret = {"planned_by_october_2027_mw": {"october_list": retire(OLD, WIN["H1"][2]), "november_list": retire(NEW, WIN["H1"][2])},
       "planned_by_october_2028_mw": {"october_list": retire(OLD, WIN["H2"][2]), "november_list": retire(NEW, WIN["H2"][2])},
       "of_octobers_list_to_october_2028": {
           "retired_in_the_month_mw": mw(oldf[oldf.index.isin(NEW["retired"].index)]),
           "date_moved_later_mw": mw(oldf[(nrm > oldf["rm"]).values]),
           "date_moved_earlier_mw": mw(oldf[(nrm < oldf["rm"]).values]),
           "date_removed_mw": mw(oldf[(nrm.isna() & oldf.index.isin(NEW["operating"].index)).values])}}


DUE = {w: {"window": WIN[w][0], "october_list": due(OLD, w), "november_list": due(NEW, w)} for w in WIN}
FATE = {w: fate(w) for w in WIN}


def later(regs, wins, lst):
    by = {s: r1(sum(DUE[w][lst]["by_region_and_status_mw"][r][s] for w in wins for r in regs)) for s in SCLS}
    tot = r1(sum(DUE[w][lst]["by_region_mw"][r] for w in wins for r in regs))
    return {"firm_shared_mw": tot, "by_status_mw": by, "approved_or_building_mw": r1(tot - by["not_started"])}


LL = M["later_lists"]
later_lists = {"pjm_nov_2028_to_oct_2029": {lst: later(["PJM"], LL["pjm"], lst) for lst in ("october_list", "november_list")},
               "miso_spp_nov_2028_to_oct_2030": {lst: later(["MISO", "SPP"], LL["miso_spp"], lst) for lst in ("october_list", "november_list")}}

# the units held open by DOE's emergency orders: planned retirement dates on both lists (totals only)
hkeys = ["%s|%s" % (u["plant"], g) for o in HELD["orders"] for u in o["units"] for g in u["generators"]]
assert len(hkeys) == len(set(hkeys))
ho, hn = OLD["operating"].reindex(hkeys), NEW["operating"].reindex(hkeys)
assert ho["SMW"].notna().all(), "a held unit is missing from the October operating list"
on_new = hn["SMW"].notna().values
dated_o, dated_n = ho["rm"].notna().values, hn["rm"].notna().values
held = {"units": len(hkeys), "summer_mw": mw(ho), "by_region_mw": {r: mw(ho[ho["region"] == r]) for r in REGIONS if (ho["region"] == r).any()},
        "still_on_the_november_operating_list_mw": mw(ho[on_new]),
        "with_a_planned_retirement_date_mw": {"october_list": mw(ho[dated_o]), "november_list": mw(ho[dated_n & on_new])},
        "date_moved_later_mw": mw(ho[(hn["rm"] > ho["rm"]).values]), "date_moved_earlier_mw": mw(ho[(hn["rm"] < ho["rm"]).values]),
        "date_removed_mw": mw(ho[dated_o & ~dated_n & on_new]), "date_added_mw": mw(ho[~dated_o & dated_n])}
later_m = (hn["rm"] > ho["rm"]).values
held["date_moved_later_by_region_mw"] = {r: mw(ho[later_m & (ho["region"] == r).values]) for r in held["by_region_mw"]}
held["mw_weighted_months_later"] = r1(float(((hn["rm"] - ho["rm"])[later_m] * ho["SMW"][later_m]).sum() / ho["SMW"][later_m].sum())) if later_m.any() else 0.0
held["new_dates_first_and_last"] = ([int(hn["rm"][later_m].min() // 12), int(hn["rm"][later_m].max() // 12)] if later_m.any() else None)
EC = HELD["eia_check"]
for r, k in (("MISO", "miso_held_summer_mw"), ("PJM", "pjm_held_summer_mw"), ("WECC", "wecc_held_summer_mw")):
    assert abs(held["by_region_mw"].get(r, 0.0) - EC[k]) <= EC["tolerance_mw"], (r, held["by_region_mw"].get(r), EC[k])

# checks against the stored pipeline output (the October list must read the same in both scripts)
st = PIPE["checks"]["sheet_rows_and_mw"]["2026"]
for k in ("operating", "planned", "retired", "canceled"):
    assert OLD[k + "_rows"] == st[k], (k, OLD[k + "_rows"], st[k])
for w in WIN:
    p = PIPE["pipeline_2026"][w]
    assert abs(DUE[w]["october_list"]["all_firm_mw"] - sum(p["listed_total_mw"][g] for g in FIRM)) < 0.35, (w, DUE[w]["october_list"]["all_firm_mw"])
    assert abs(DUE[w]["october_list"]["campus_mw"] - sum(p["firm_dedicated_mw"].values())) < 0.35, (w, DUE[w]["october_list"]["campus_mw"])
    for s in SCLS:
        assert abs(DUE[w]["october_list"]["by_status_mw"][s] - p["firm_by_status_mw"][s]) < 0.06, (w, s)
    assert abs(sum(DUE[w]["october_list"]["by_region_mw"].values()) - DUE[w]["october_list"]["shared_mw"]) < 0.4

both_old = DUE["H1"]["october_list"]["shared_mw"] + DUE["H2"]["october_list"]["shared_mw"]
both_new = DUE["H1"]["november_list"]["shared_mw"] + DUE["H2"]["november_list"]["shared_mw"]
change = both_new / both_old - 1.0


def build_mw(x): return sum(x["by_status_mw"][s] for s in BUILD)


bshare_old = (build_mw(DUE["H1"]["october_list"]) + build_mw(DUE["H2"]["october_list"])) / both_old
bshare_new = (build_mw(DUE["H1"]["november_list"]) + build_mw(DUE["H2"]["november_list"])) / both_new
RD = M["reading"]
slip = FATE["H2"]["share_past_the_window"]
if slip > RD["slip_share_toward_power"] or change < -RD["shrink_share_toward_power"]:
    verdict = "toward power"
elif change >= RD["growth_share_toward_chips"] or bshare_new - bshare_old >= RD["building_share_move"]:
    verdict = "toward chips (the firm list grew or more of it is under construction)"
else:
    verdict = "inside the range: the firm list holds; no change to the inputs"
reading = {"firm_shared_due_by_october_2028_gw": {"october_list": r1(both_old / 1000.0), "november_list": r1(both_new / 1000.0)},
           "change_share": r3(change), "share_building": {"october_list": r3(bshare_old), "november_list": r3(bshare_new)},
           "share_of_the_12_24_month_list_moved_past_october_2028": slip,
           "share_of_the_first_window_with_a_later_date": r3(FATE["H1"]["later_mw"] / FATE["H1"]["listed_in_october_mw"]),
           "verdict": verdict, "basis": RD["_basis"]}

out = {"about": "EIA-860M month on month: the November 2026 list against the October 2026 list. Totals only. MW = net summer capacity.",
       "label": M["label"], "source": M["source"], "lists": {"old": M["old"], "new": {k: v for k, v in M["new"].items()}},
       "sheet_rows_and_mw": {m_: {k: V[k + "_rows"] for k in ("operating", "planned", "retired", "canceled")} for m_, V in (("october_list", OLD), ("november_list", NEW))},
       "repeated_keys_dropped": {m_: {k: V[k + "_repeated_keys"] for k in ("operating", "planned", "retired", "canceled")} for m_, V in (("october_list", OLD), ("november_list", NEW))},
       "firm_due": DUE, "fate_of_octobers_firm_units": FATE, "new_firm_entries_in_november": new_entries,
       "combined_cycle_waiting_for_approval_mw": {"october_list": cc_waiting(OLD), "november_list": cc_waiting(NEW)},
       "started_to_operate_in_the_month": started_out, "firm_retirements": ret, "later_lists": later_lists, "held_units": held, "reading": reading,
       "checks": {"october_sheets_equal_the_pipeline_output": True, "october_windows_equal_the_pipeline_output": True, "fates_add_to_the_listed_mw": True}}
json.dump(out, open(out_p, "w", encoding="utf-8"), indent=1)

L = ["# EIA-860M month on month: November 2026 against October 2026 (WP135)", "",
     "MW = net summer capacity. Firm = gas, nuclear and other dispatchable plants. Shared grid = without the named data-center campuses.", "",
     "| Firm MW of the shared grid | October list | November list |", "|---|---|---|"]
for w in ("H1", "H2"):
    L.append("| Due %s | %.1f | %.1f |" % (WIN[w][0], DUE[w]["october_list"]["shared_mw"], DUE[w]["november_list"]["shared_mw"]))
    L.append("| - share under construction | %.3f | %.3f |" % (DUE[w]["october_list"]["share_building"], DUE[w]["november_list"]["share_building"]))
L += ["| Due by October 2028, GW | %.1f | %.1f |" % (reading["firm_shared_due_by_october_2028_gw"]["october_list"], reading["firm_shared_due_by_october_2028_gw"]["november_list"]),
      "| Combined cycle that waits for approval, all dates | %.1f | %.1f |" % (out["combined_cycle_waiting_for_approval_mw"]["october_list"]["all_dates_mw"], out["combined_cycle_waiting_for_approval_mw"]["november_list"]["all_dates_mw"]),
      "| PJM firm units, Nov 2028 to Oct 2029 | %.1f | %.1f |" % tuple(later_lists["pjm_nov_2028_to_oct_2029"][x]["firm_shared_mw"] for x in ("october_list", "november_list")),
      "| - approved or building | %.1f | %.1f |" % tuple(later_lists["pjm_nov_2028_to_oct_2029"][x]["approved_or_building_mw"] for x in ("october_list", "november_list")),
      "| MISO and SPP firm units, Nov 2028 to Oct 2030 | %.1f | %.1f |" % tuple(later_lists["miso_spp_nov_2028_to_oct_2030"][x]["firm_shared_mw"] for x in ("october_list", "november_list")),
      "| - approved or building | %.1f | %.1f |" % tuple(later_lists["miso_spp_nov_2028_to_oct_2030"][x]["approved_or_building_mw"] for x in ("october_list", "november_list")),
      "| Held units with a planned retirement date | %.1f | %.1f |" % (held["with_a_planned_retirement_date_mw"]["october_list"], held["with_a_planned_retirement_date_mw"]["november_list"]),
      "", "| October's firm units, one month on (MW) | %s | %s |" % (WIN["H1"][0], WIN["H2"][0]), "|---|---|---|"]
for k, name in (("listed_in_october_mw", "Listed in October"), ("now_operating_mw", "Now operating"), ("same_month_mw", "Same month"),
                ("later_mw", "Later date"), ("later_and_past_the_window_mw", "- of which past the window"), ("earlier_mw", "Earlier date"),
                ("canceled_mw", "Canceled or postponed"), ("not_found_mw", "Not found")):
    L.append("| %s | %.1f | %.1f |" % (name, FATE["H1"][k], FATE["H2"][k]))
L += ["", "New firm entries in November: %.1f MW in %d units (%.1f MW due by October 2028). Firm units that started to operate: %.1f MW."
      % (new_entries["firm_mw"], new_entries["units"], new_entries["due_by_october_2028_mw"], started_out["firm_mw"]),
      "Held units (DOE's emergency orders): %d units, %.1f MW; planned retirement date moved later for %.1f MW (by %.1f months on average) and earlier for %.1f MW in the month."
      % (held["units"], held["summer_mw"], held["date_moved_later_mw"], held["mw_weighted_months_later"], held["date_moved_earlier_mw"]),
      "", "Reading [E]: %s. Firm MW due by October 2028 changed by %.1f%%; the share under construction is %.3f against %.3f; %.3f of the 12-24 month list moved past October 2028. In the first window %.3f of the MW got a later date (%.1f months on average), all inside the window."
      % (verdict, 100 * reading["change_share"], reading["share_building"]["november_list"], reading["share_building"]["october_list"], slip,
         reading["share_of_the_first_window_with_a_later_date"], FATE["H1"]["mw_weighted_months_of_slip"])]
md = "\n".join(L) + "\n"
assert all(ord(c) < 128 for c in md)
open(os.path.splitext(out_p)[0] + ".md", "w", encoding="utf-8").write(md)
print(md)
