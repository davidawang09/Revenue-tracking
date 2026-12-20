#!/usr/bin/env python3
"""ERCOT's resource lists against its own load cases and our Texas data-center path (WP85).

ERCOT has published no planning reserve margin since its December 2025 Capacity, Demand and Reserves report (CDR). The
May 2026 and December 2026 CDRs were replaced by resource-only reports, because ERCOT has no long-term load forecast
until the Batch Zero list of large loads is final (PUCT Project No. 55999). This script:

 1. reads the December 2025 CDR: firm load, capacity and reserve margins (summer and winter; peak and net-peak hours;
    2026-2030), ERCOT's scenario loads (Senate Bill 6 curtailment; TSP-provided large loads) and its new large-load
    forecast;
 2. rebuilds the CDR's capacity sum from the CDR's own unit list and ERCOT's own capacity shares for wind, solar and
    storage (ELCC), and stops if the rebuild misses a published sum by more than 5 MW;
 3. applies the same sum to the May 2026 and December 2026 resource lists. ELCC shares, hydro, private-use networks
    and DC ties are carried from the December 2025 CDR (E);
 4. tracks each unit that the December 2025 CDR counted as planned for summer 2027 (and 2028) into the December 2026
    list: in service, still due, now later, or not found;
 5. reads the interconnection queue by fuel and the monthly peak demand from ERCOT's 2026 monthly overviews;
 6. gives reserve margins for each resource list under ERCOT's load cases and under an actuals-based load path with
    our ERCOT data-center adds (gov/out/ercot_large_load_monthly.json, WP84), and the room left for new load.

Needs openpyxl and pdftotext (poppler-utils). Usage:
  python3 -I gov/ercot_gen_forecast.py gov/inputs/ercot_gen_forecast.json gov/out/ercot_gen_forecast.json \\
      data/wp85_ercot_cdr/*.xlsx data/wp84_ercot/*.pdf
"""
import collections
import datetime
import json
import os
import re
import subprocess
import sys
from decimal import Decimal, ROUND_HALF_UP

import openpyxl
import os as _os, sys as _sys  # noqa: E401  WP109: one rounding rule for every script
_sys.path.insert(0, _os.path.join(_os.path.dirname(_os.path.abspath(__file__)), "..", "lib"))
from hround import hround, hq  # noqa: E402  (lib/hround.py: round half-up on a tie, as the doc does)

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TH = {"NUCLEAR", "COAL", "GAS", "BIOMASS", "DIESEL"}
IBR = {"WIND-C": "wind_c", "WIND-P": "wind_p", "WIND-O": "wind_o",
       "SOLAR-FW": "solar_fw", "SOLAR-W": "solar_w", "SOLAR-O": "solar_o", "STORAGE": "storage"}
CARRIED_FUELS = {"HYDRO", "MWH"}                      # hydro and DC ties: the CDR counts them from other rows (carried)
REGIONS = ["wind_c", "wind_p", "wind_o", "solar_fw", "solar_w", "solar_o", "storage"]
SS_IBR_LABELS = ["Coastal Wind", "Panhandle Wind", "Other Wind", "Far West Solar Utility-Scale",
                 "West Solar Utility-Scale", "Other Solar Utility-Scale", "Energy Storage"]
MONTHS = {m: i for i, m in enumerate(["January", "February", "March", "April", "May", "June", "July", "August",
                                       "September", "October", "November", "December"], 1)}


def rh(x, n=0):
    """Round half-up once, from the raw value."""
    q = Decimal(1).scaleb(-n)
    return float(hq(Decimal(repr(x)), q))


def raw(x, n=3):
    return hround(x, n)


class KeepRaw(float):
    """WP109: a stored number that keeps its unrounded value: json writes the stored value, and a later step of
    this script reads the unrounded one with unr(), so each number is rounded once, from raw parts."""
    __slots__ = ("unr",)


def kr(x, nd):
    k = KeepRaw(hround(x, nd)); k.unr = float(x); return k


def unr(x):
    return getattr(x, "unr", x)


def num(v):
    try:
        return float(v)
    except (TypeError, ValueError):
        return 0.0


def cat_of(fuel):
    if fuel in TH:
        return "thermal"
    if fuel == "STORAGE":
        return "storage"
    if str(fuel).startswith("SOLAR"):
        return "solar"
    if str(fuel).startswith("WIND"):
        return "wind"
    return "other"


# ---------------------------------------------------------------- workbooks
def open_wb(path):
    return openpyxl.load_workbook(path, read_only=True, data_only=True)


def unit_details(wb):
    rows = list(wb["Unit Details"].iter_rows(values_only=True))
    hi = next(i for i, r in enumerate(rows) if r[0] == "UNIT NAME")
    hdr = rows[hi]
    summer = [str(h).strip() for h in hdr[11:16]]
    winter = [str(h).strip() for h in hdr[16:21]]
    assert all(re.fullmatch(r"\d{4}", y) for y in summer), summer
    assert all(re.fullmatch(r"\d{4}/\d{4}", y) for y in winter), winter
    body = [r for r in rows[hi + 1:] if r[0] is not None]
    fuels = {r[4] for r in body}
    unknown = fuels - TH - set(IBR) - CARRIED_FUELS
    assert not unknown, "unknown fuel types %s" % sorted(unknown)
    return {"summer": summer, "winter": winter, "rows": body}


def col_of(ud, season, ylabel):
    if season == "summer":
        return 11 + ud["summer"].index(ylabel) if ylabel in ud["summer"] else None
    return 16 + ud["winter"].index(ylabel) if ylabel in ud["winter"] else None


def parts(ud, season, ylabel):
    """Capability by CDR line for one season and year (MW, the workbook's seasonal ratings)."""
    ci = col_of(ud, season, ylabel)
    if ci is None:
        return None
    out = collections.Counter()
    for r in ud["rows"]:
        st, at, fu = str(r[5]).strip(), str(r[6]).strip(), r[4]
        v = num(r[ci])
        if fu in TH:
            if at.startswith("SWGR"):
                out["switchable_net"] += v            # unavailable switchable capacity is carried as negative rows
            elif st.startswith("PLAN"):
                out["thermal_planned"] += v
            elif st == "RMR":
                out["rmr"] += v
            elif st == "OPER-UNR":
                out["thermal_unconfirmed_retirement"] += v   # the year's value: the CDR adds the unit and takes the retirement out
            elif st == "MOTH-IND":
                out["mothballed_available"] += v      # nonzero only for mothballed units with a reported return date
            else:
                out["thermal_operational"] += v
        elif fu in IBR:
            out[IBR[fu] + ("_planned" if st.startswith("PLAN") else "_operational")] += v
    return out


def seasonal_summary(wb):
    rows = list(wb["Seasonal Summary"].iter_rows(values_only=True))
    cols = {}
    for c in range(3, max(len(r) for r in rows)):
        season = rows[1][c] if c < len(rows[1]) else None
        year = rows[2][c] if c < len(rows[2]) else None
        hour = rows[3][c] if c < len(rows[3]) else None
        if season in ("Summer", "Winter") and year and hour and "Hour" in str(hour):
            h = "net" if "Net" in str(hour) else "peak"
            cols[(season.lower(), str(year).strip(), h)] = c

    def label(r):
        for v in r[:3]:
            if isinstance(v, str) and v.strip():
                return v.strip()
        return ""

    lab = [label(r) for r in rows]
    op_i = next(i for i, t in enumerate(lab) if t.startswith("Operational Generation Capacity") and "Total" not in t)
    pl_i = next(i for i, t in enumerate(lab) if t.startswith("Planned Resource Additions"))

    def find(prefix, start=0, end=None):
        end = end or len(rows)
        for i in range(start, end):
            if lab[i].replace("less:", "").strip().startswith(prefix):
                return i
        raise KeyError(prefix)

    idx = {
        "total_load": find("Total Seasonal Load"),
        "rooftop_pv": find("Incremental Rooftop PV"),
        "firm_load": find("Firm Peak Load"),
        "thermal_installed": find("Installed Seasonal-rated Thermal"),
        "hydro": find("Hydroelectric"),
        "switchable": find("Switchable Capacity", op_i),
        "switchable_unavailable": find("Switchable Capacity Unavailable"),
        "mothballed": find("Available Mothballed"),
        "pun": find("Capacity from Private Use Networks"),
        "rmr": find("RMR Capacity"),
        "pending_retirement": find("Capacity Pending Retirement"),
        "operational_total": find("Operational Generation Capacity, Total"),
        "dc_ties": find("Non-Synchronous Ties"),
        "planned_thermal": find("Thermal Resources", pl_i),
        "unconfirmed_retirements": find("Unconfirmed Planned Retirements"),
        "planned_total": find("Planned Generation Capacity Total"),
        "total_capacity": find("Total Capacity"),
        "reserve_margin": find("Reserve Margin"),
    }
    for sec, start, end in (("operational", op_i, pl_i), ("planned", pl_i, idx["unconfirmed_retirements"])):
        for reg, lbl in zip(REGIONS, SS_IBR_LABELS):
            idx[reg + "_" + sec] = find(lbl, start, end)
    vals = {}
    for key, c in cols.items():
        vals[key] = {k: num(rows[i][c]) for k, i in idx.items()}
    return cols, vals


def scenario_tables(wb):
    rows = list(wb["Load-Resource Scenarios"].iter_rows(values_only=True))
    out = {}
    titles = [i for i, r in enumerate(rows) if isinstance(r[1], str) and r[1].startswith("Table ")]
    assert len(titles) == 2, titles
    for n, t in enumerate(titles):
        season = "summer" if "Summer" in rows[t][1] else "winter"
        end = titles[n + 1] if n + 1 < len(titles) else next(i for i, r in enumerate(rows) if isinstance(r[1], str) and r[1].startswith("Scenario Assumption"))
        years = rows[t]
        hours = rows[t - 2]
        cmap = {}
        for c in range(2, len(years)):
            if years[c] is None or hours[c] is None:
                continue
            h = "net" if "Net" in str(hours[c]) else "peak"
            cmap[(season, str(years[c]).strip(), h)] = c
        block = {}
        margins = False
        for i in range(t + 1, end):
            lab = rows[i][1]
            if not isinstance(lab, str):
                continue
            lab = lab.strip()
            if lab.startswith("Reserve Margins"):
                margins = True
                continue
            if lab.startswith("Firm Peak Load"):
                k = "load_ercot_adjusted"
            elif lab.startswith("Total Capacity"):
                k = "capacity_protocol"
            elif lab.startswith("Protocol-prescribed"):
                k = "margin_protocol"
            elif lab.startswith("Scenario"):
                s = lab.split(":")[0].replace("Scenario ", "s")
                k = ("margin_" if margins else ("capacity_" if ("Texas Energy Fund" in lab or "TEF" in lab) else "load_")) + s
            else:
                continue
            block[k] = {"label": lab, "values": {key: num(rows[i][c]) for key, c in cmap.items()}}
        out[season] = block
    return out


def findings_tables(wb):
    rows = list(wb["Findings & Discussion"].iter_rows(values_only=True))
    ll, years = {}, None
    base_summer = {}
    for r in rows:
        cells = [v for v in r if v is not None]
        if not cells:
            continue
        first = str(cells[0]).strip()
        if first.startswith("Large Load Type"):
            years = [re.search(r"(\d{4})", str(v)).group(1) for v in cells[1:] if re.search(r"\d{4}", str(v))]
            continue
        if years and first in ("Contracted Loads*", "TSP Officer Letter Loads**", "Total"):
            key = {"Contracted Loads*": "contracted", "TSP Officer Letter Loads**": "officer_letter", "Total": "total"}[first]
            ll[key] = {y: num(v) for y, v in zip(years, cells[1:1 + len(years)])}
            if key == "total":
                years = None
            continue
        if re.fullmatch(r"20\d\d", first) and len(cells) >= 5 and isinstance(cells[1], (int, float)):
            base_summer[first] = {"peak_load": num(cells[1]), "peak_net_load": num(cells[3])}
    assert set(ll) == {"contracted", "officer_letter", "total"}, ll.keys()
    return ll, base_summer


def description(wb):
    ws = wb.worksheets[0]
    for row in ws.iter_rows(values_only=True):
        for v in row:
            if isinstance(v, str) and v.startswith("This report provides"):
                return re.sub(r"\s+", " ", v.split("This generation resource report")[0].split("This Generation Resource report")[0]).strip()
    return None


# ---------------------------------------------------------------- unit tracking
def norm(n):
    n = str(n).upper()
    n = re.sub(r"\(.*?\)?$", " ", n) if n.count("(") > n.count(")") else n
    n = re.sub(r"\(.*?\)", " ", n)
    n = re.sub(r"\b(SLF|U\d+|UNIT \d+|PHASE [IVX\d]+[A-Z]?|BESS|ESS|STORAGE|SOLAR|WIND|ENERGY|PROJECT|LLC|CENTER)\b", " ", n)
    return re.sub(r"\s+", " ", n).strip()


def track(ud_old, ud_new, season_year, old_label="dec2025", new_label="dec2026"):
    """Each unit planned in the old list with capability in summer `season_year`: where is it in the new list?"""
    co = col_of(ud_old, "summer", season_year)
    cn = col_of(ud_new, "summer", season_year)
    by_inr = collections.defaultdict(list)
    by_name = collections.defaultdict(list)
    for r in ud_new["rows"]:
        c = cat_of(r[4])
        if r[1]:
            by_inr[(c, str(r[1]).strip())].append(r)
        by_name[(c, norm(r[0]))].append(r)
    names_new = collections.defaultdict(list)
    for (c, nm), rs in by_name.items():
        names_new[c].append((nm, rs))
    res = collections.defaultdict(collections.Counter)
    units = collections.defaultdict(list)
    for r in ud_old["rows"]:
        if not str(r[5]).startswith("PLAN"):
            continue
        c = cat_of(r[4])
        if c == "other":
            continue
        mw = num(r[co])
        if mw <= 0:
            continue
        m = by_inr.get((c, str(r[1]).strip())) if r[1] else None
        how = "interconnection request number"
        if not m:
            m = by_name.get((c, norm(r[0])))
            how = "name"
        if not m:
            key = norm(r[0])
            m = [x for nm, rs in names_new[c] if key and (nm.startswith(key + " ") or nm == key) for x in rs]
            how = "name prefix"
        if not m:
            cls, how = "not_found", None
            new_mw, new_date = 0.0, None
        else:
            new_mw = sum(num(x[cn]) for x in m)
            dates = [x[9] for x in m if isinstance(x[9], datetime.datetime)]
            new_date = max(dates).date().isoformat() if dates else None
            if any(str(x[5]).startswith("OPER") for x in m):
                cls = "in_service"
            elif new_mw > 0:
                cls = "still_due"
            else:
                cls = "now_later"
        res[c][cls] += mw
        units[c].append({"unit": str(r[0]).strip(), "inr": r[1], "old_date": r[9].date().isoformat() if isinstance(r[9], datetime.datetime) else None,
                         "old_mw": raw(mw, 1), "class": cls, "new_date": new_date, "new_mw": raw(new_mw, 1), "matched_by": how})
    out = {}
    for c in ("thermal", "storage", "solar", "wind"):
        tot = sum(res[c].values())
        out[c] = {"planned_mw_" + old_label: raw(tot, 1),
                  "mw": {k: raw(res[c][k], 1) for k in ("in_service", "still_due", "now_later", "not_found")},
                  # WP108: six-decimal twins for the table, which shows whole MW (13,236.49 is 13,236, not 13,237)
                  "planned_mw_" + old_label + "_6dp": raw(tot, 6),
                  "mw_6dp": {k: raw(res[c][k], 6) for k in ("in_service", "still_due", "now_later", "not_found")},
                  "share": {k: (raw(res[c][k] / tot, 4) if tot else None) for k in ("in_service", "still_due", "now_later", "not_found")},
                  "largest_later_or_not_found": sorted([u for u in units[c] if u["class"] in ("now_later", "not_found")],
                                                       key=lambda u: -u["old_mw"])[:8]}
    allc = collections.Counter()
    for c in ("storage", "solar", "wind"):
        allc.update(res[c])
    tot = sum(allc.values())
    out["storage_solar_wind"] = {"planned_mw_" + old_label: raw(tot, 1),
                                 "mw": {k: raw(allc[k], 1) for k in ("in_service", "still_due", "now_later", "not_found")},
                                 "planned_mw_" + old_label + "_6dp": raw(tot, 6),
                                 "mw_6dp": {k: raw(allc[k], 6) for k in ("in_service", "still_due", "now_later", "not_found")},
                                 "share": {k: raw(allc[k] / tot, 4) for k in ("in_service", "still_due", "now_later", "not_found")}}
    return out


def thermal_pipeline(ud):
    out = []
    for r in ud["rows"]:
        if r[4] in TH and str(r[5]).startswith("PLAN"):
            out.append({"unit": str(r[0]).strip(), "inr": r[1], "tech": r[3], "fuel": r[4], "county": r[7], "zone": r[8],
                        "in_service": r[9].date().isoformat() if isinstance(r[9], datetime.datetime) else None,
                        "installed_mw": kr(num(r[10]), 1), "tef": "(TEF" in str(r[0]).upper(),
                        "summer_mw": {y: kr(num(r[11 + i]), 1) for i, y in enumerate(ud["summer"])}})
    out.sort(key=lambda u: (u["in_service"] or "9999", u["unit"]))
    return out


# ---------------------------------------------------------------- overviews
def pdf_text(path):
    t = subprocess.run(["pdftotext", "-layout", path, "-"], capture_output=True, text=True, check=True).stdout
    t = re.sub(r"-[ \t]*\n\s*", "-", t)
    return re.sub(r"\s+", " ", t)


QUEUE = re.compile(r"tracking ([\d,]+) active generation interconnection requests totaling ([\d,]+) MW as of (\w+) (\d+)(?:, (\d{4}))?\. "
                   r"This includes ([\d,]+) MW of solar, ([\d,]+) MW of wind, ([\d,]+) MW of battery,? (?:and )?([\d,]+) MW of gas projects")
PEAK1 = re.compile(r"maximum peak demand for the month of (\w+) was ([\d,]+)\*? ?MW")
PEAK2 = re.compile(r"record of ([\d,]+) MW\*? for the month of (\w+) on (\d+)/(\d+)/(\d{4})")
ALLTIME = re.compile(r"new unofficial all-time peak demand record of ([\d,]+) MW\*? at hour ending (\d+) on (\d+)/(\d+)/(\d{4})")


def i_(s):
    return int(s.replace(",", ""))


def overviews(pdfs):
    queue, peaks, alltime = {}, {}, None
    for p in pdfs:
        t = pdf_text(p)
        m = QUEUE.search(t)
        if m:
            n, tot, mon, day, yr, so, wi, ba, ga = m.groups()
            key = "2026-%02d" % MONTHS[mon]
            queue[key] = {"requests": i_(n), "total_mw": i_(tot), "solar_mw": i_(so), "wind_mw": i_(wi),
                          "battery_mw": i_(ba), "gas_mw": i_(ga), "file": os.path.basename(p)}
        for m in PEAK1.finditer(t):
            peaks.setdefault("2026-%02d" % MONTHS[m.group(1)], i_(m.group(2)))
        for m in PEAK2.finditer(t):
            if m.group(5) == "2026":
                peaks.setdefault("2026-%02d" % MONTHS[m.group(2)], i_(m.group(1)))
        m = ALLTIME.search(t)
        if m:
            alltime = {"mw": i_(m.group(1)), "hour_ending": int(m.group(2)),
                       "date": "%s-%02d-%02d" % (m.group(5), int(m.group(3)), int(m.group(4))), "file": os.path.basename(p)}
    return queue, peaks, alltime


# ---------------------------------------------------------------- main
def main():
    inp, out = sys.argv[1], sys.argv[2]
    files = sys.argv[3:]
    I = json.load(open(inp, encoding="utf-8"))
    S = I["sources"]
    by_base = {os.path.basename(f): f for f in files}
    pdfs = [f for f in files if f.lower().endswith(".pdf")]
    for k in ("dec2025_cdr", "may2026", "dec2026"):
        assert S[k]["file"] in by_base, "missing %s" % S[k]["file"]

    wb25 = open_wb(by_base[S["dec2025_cdr"]["file"]])
    wbm = open_wb(by_base[S["may2026"]["file"]])
    wb26 = open_wb(by_base[S["dec2026"]["file"]])
    ud = {"dec2025": unit_details(wb25), "may2026": unit_details(wbm), "dec2026": unit_details(wb26)}
    cols, ss = seasonal_summary(wb25)
    scen = scenario_tables(wb25)
    ll_fc, base_summer = findings_tables(wb25)

    # ---- ELCC shares from the December 2025 CDR (ELCC MW over the unit list's capability, per region)
    shares, check = {}, {}
    for key in sorted(cols):
        season, ylabel, hour = key
        p = parts(ud["dec2025"], season, ylabel)
        sh = {}
        for reg in REGIONS:
            capab = p[reg + "_operational"] + p[reg + "_planned"]
            elcc = ss[key][reg + "_operational"] + ss[key][reg + "_planned"]
            sh[reg] = elcc / capab if capab else 0.0
        shares[key] = sh

    def rebuild(vintage, key):
        season, ylabel, hour = key
        p = parts(ud[vintage], season, ylabel)
        if p is None:
            return None
        v = ss[key]
        sh = shares[key]
        comp = {
            "thermal": p["thermal_operational"] + p["thermal_unconfirmed_retirement"] + p["thermal_planned"],
            "thermal_planned": p["thermal_planned"],
            "switchable_net": p["switchable_net"],
            "mothballed_available": p["mothballed_available"],
            "rmr": p["rmr"],
            "hydro_carried": v["hydro"],
            "private_networks_carried": v["pun"],
            "dc_ties_carried": v["dc_ties"],
        }
        for reg in REGIONS:
            comp[reg + "_elcc"] = sh[reg] * (p[reg + "_operational"] + p[reg + "_planned"])
            comp[reg + "_capability"] = p[reg + "_operational"] + p[reg + "_planned"]
        comp["wind_elcc"] = sum(comp[r + "_elcc"] for r in ("wind_c", "wind_p", "wind_o"))
        comp["solar_elcc"] = sum(comp[r + "_elcc"] for r in ("solar_fw", "solar_w", "solar_o"))
        comp["dispatchable"] = comp["thermal"] + comp["switchable_net"] + comp["mothballed_available"] + comp["rmr"]
        comp["total"] = (comp["dispatchable"] + comp["hydro_carried"] + comp["private_networks_carried"] + comp["dc_ties_carried"]
                         + comp["wind_elcc"] + comp["solar_elcc"] + comp["storage_elcc"])
        return comp

    worst = 0.0
    for key in sorted(cols):
        rb = rebuild("dec2025", key)["total"]
        pub = ss[key]["total_capacity"]
        check["%s %s %s" % key] = {"rebuilt_mw": raw(rb, 1), "published_mw": raw(pub, 1), "diff_mw": raw(rb - pub, 1)}
        worst = max(worst, abs(rb - pub))
    assert worst <= 5.0, "rebuild misses the December 2025 CDR by %.1f MW" % worst

    # ---- load cases (MW)
    peak26 = I["peak_2026"]
    queue, mpeaks, alltime = overviews(pdfs)
    assert alltime and alltime["mw"] == peak26["mw"] and alltime["date"] == peak26["date"], (alltime, peak26)
    summer_peaks = {k: v for k, v in mpeaks.items() if k[5:] in ("06", "07", "08", "09")}
    assert max(summer_peaks.values()) == peak26["mw"], summer_peaks

    m84 = json.load(open(os.path.join(ROOT, "gov/out/ercot_large_load_monthly.json"), encoding="utf-8"))
    mc = m84["model_check"]
    ours = {y: mc["ours_gw"][y] for y in ("2026", "2027", "2028")}
    cnt = mc["ercot_count_2026"]
    nondc = (cnt["drawn_gw"] - cnt["data_centers_gw_on_drawn"][1]) * 1000.0     # MW a year, large loads that are not data centers
    drawn = {r["month"]: r["drawn_mw"] for r in m84["months"]}
    last_m = max(drawn)
    h2_2026 = drawn[last_m] - drawn["2026-07"]

    P = I["path"]
    s, draw, band = P["share_of_year_by_summer_peak"], P["dc_draw_at_peak"], P["weather_band_gw"] * 1000.0
    fc_2026_total = ss[("summer", "2026", "peak")]["total_load"] + ss[("summer", "2026", "peak")]["rooftop_pv"]
    assert abs(fc_2026_total - base_summer["2026"]["peak_load"]) < 2.0, (fc_2026_total, base_summer["2026"])
    shortfall_2026 = fc_2026_total - peak26["mw"]
    ll_at_peak_2026 = ll_fc["total"]["2026"] - shortfall_2026

    def ll_ours(year, q, share=None):
        sh = s if share is None else share
        dc27 = ours["2027"][q] * 1000.0 * draw
        dc28 = ours["2028"][q] * 1000.0 * draw
        v27 = ll_at_peak_2026 + h2_2026 + sh * (dc27 + nondc)
        if year == "2027":
            return v27
        return v27 + (1 - sh) * (dc27 + nondc) + sh * (dc28 + nondc)

    def new_ours(year, q, share=None):
        return ll_ours(year, q, share) - ll_at_peak_2026 - h2_2026

    loads = {}
    for key in sorted(cols):
        season, ylabel, hour = key
        L = {"ercot_dec2025_forecast": ss[key]["firm_load"]}
        for sk, lk in (("s1", "sb6_curtailment"), ("s2", "large_load_minus_25pct_sb6"), ("s3", "tsp_large_loads_sb6")):
            L[lk] = scen[season]["load_" + sk]["values"][key]
        if season == "summer" and ylabel in ("2027", "2028"):
            base = ss[key]["firm_load"] - ll_fc["total"][ylabel]
            for qi, q in enumerate(("p10", "p50", "p90")):
                L["actuals_path_" + q] = base + ll_ours(ylabel, qi)
            L["actuals_path_base_mw"] = base
        loads[key] = L
        assert abs(L["ercot_dec2025_forecast"] - scen[season]["load_ercot_adjusted"]["values"][key]) < 1.0

    # ---- rebuilt capacity and margins by resource list
    vint = {}
    for vk in ("dec2025", "may2026", "dec2026"):
        vint[vk] = {}
        for key in sorted(cols):
            season, ylabel, hour = key
            if ylabel in ("2026", "2026/2027"):
                continue
            comp = rebuild(vk, key)
            if comp is None:
                continue
            L = loads[key]
            mg = {}
            for lk, lv in L.items():
                if lk.endswith("_base_mw"):
                    continue
                mg[lk] = raw((comp["total"] - lv) / lv, 6)
            if "actuals_path_p50" in L:
                for q in ("p10", "p50", "p90"):
                    lv = L["actuals_path_" + q]
                    mg["actuals_path_%s_weather_band" % q] = [raw((comp["total"] - (lv + band)) / (lv + band), 6),
                                                              raw((comp["total"] - (lv - band)) / (lv - band), 6)]
            entry = {"capacity_mw": {k: kr(v, 3) for k, v in comp.items()}, "margin": mg}
            if "actuals_path_base_mw" in L:
                held = L["actuals_path_base_mw"] + ll_at_peak_2026 + h2_2026
                entry["room_mw"] = {"to_zero_margin_for_new_load_after_" + last_m: kr(comp["total"] - held, 3),
                                    "our_new_load_by_summer": {q: kr(new_ours(ylabel, qi), 3) for qi, q in enumerate(("p10", "p50", "p90"))}}
            vint[vk]["%s %s %s" % key] = entry

    # ---- published December 2025 margins (F) and ERCOT's own capacity scenarios
    published = {}
    for key in sorted(cols):
        season, ylabel, hour = key
        sc = scen[season]
        published["%s %s %s" % key] = {
            "firm_load_mw": raw(ss[key]["firm_load"], 1), "capacity_mw": raw(ss[key]["total_capacity"], 1),
            "margin_protocol": raw(ss[key]["reserve_margin"], 6),
            "margin_sb6_curtailment": raw(sc["margin_s1"]["values"][key], 6),
            "margin_high_bookend": raw(sc["margin_s2"]["values"][key], 6),
            "margin_low_bookend": raw(sc["margin_s3"]["values"][key], 6),
            "capacity_all_tef_mw": raw(sc["capacity_s2"]["values"][key], 1),
            "capacity_tef_delayed_mw": raw(sc["capacity_s3"]["values"][key], 1)}

    # ---- capability by category and vintage (summer), and the change against the December 2025 list
    cap_tab = {}
    for vk in ("dec2025", "may2026", "dec2026"):
        cap_tab[vk] = {}
        for y in ("2027", "2028", "2029", "2030"):
            p = parts(ud[vk], "summer", y)
            if p is None:
                continue
            row = {"thermal_operational_mw": p["thermal_operational"] + p["thermal_unconfirmed_retirement"] + p["mothballed_available"] + p["rmr"],
                   "thermal_planned_mw": p["thermal_planned"], "switchable_net_mw": p["switchable_net"]}
            for c, regs in (("storage", ["storage"]), ("solar", ["solar_fw", "solar_w", "solar_o"]), ("wind", ["wind_c", "wind_p", "wind_o"])):
                row[c + "_operational_mw"] = sum(p[r + "_operational"] for r in regs)
                row[c + "_planned_mw"] = sum(p[r + "_planned"] for r in regs)
            row["dispatchable_mw"] = row["thermal_operational_mw"] + row["thermal_planned_mw"] + row["switchable_net_mw"]
            for c in ("storage", "solar", "wind"):
                row[c + "_total_mw"] = row[c + "_operational_mw"] + row[c + "_planned_mw"]
            cap_tab[vk][y] = {k: raw(v, 1) for k, v in row.items()}
    change = {}
    for y in ("2027", "2028", "2029", "2030"):
        a, b = cap_tab["dec2025"].get(y), cap_tab["dec2026"].get(y)
        if a and b:
            change[y] = {k: raw(b[k] - a[k], 1) for k in ("dispatchable_mw", "storage_total_mw", "solar_total_mw", "wind_total_mw")}
            ka = "summer %s peak" % y
            kn = "summer %s net" % y
            change[y]["protocol_capacity_peak_mw"] = raw(unr(vint["dec2026"][ka]["capacity_mw"]["total"]) - unr(vint["dec2025"][ka]["capacity_mw"]["total"]), 1)
            change[y]["protocol_capacity_net_peak_mw"] = raw(unr(vint["dec2026"][kn]["capacity_mw"]["total"]) - unr(vint["dec2025"][kn]["capacity_mw"]["total"]), 1)

    # ---- unit tracking, thermal pipeline, queue
    slip27 = track(ud["dec2025"], ud["dec2026"], "2027")
    slip28 = track(ud["dec2025"], ud["dec2026"], "2028")
    pipe = thermal_pipeline(ud["dec2026"])
    pipe_sum = {}
    for y in ud["dec2026"]["summer"]:
        pipe_sum[y] = {"all_mw": raw(sum(unr(u["summer_mw"][y]) for u in pipe), 1),
                       "gas_mw": raw(sum(unr(u["summer_mw"][y]) for u in pipe if u["fuel"] == "GAS"), 1),
                       "tef_mw": raw(sum(unr(u["summer_mw"][y]) for u in pipe if u["tef"]), 1)}
    gas_installed_planned = kr(sum(unr(u["installed_mw"]) for u in pipe if u["fuel"] == "GAS"), 1)
    qk = sorted(queue)
    q_first, q_last = queue[qk[0]], queue[qk[-1]]

    # ---- the model check (I)
    k27n, k28n = "summer 2027 net", "summer 2028 net"
    r27 = vint["dec2026"][k27n]["room_mw"]
    r28 = vint["dec2026"][k28n]["room_mw"]
    room_key = "to_zero_margin_for_new_load_after_" + last_m
    # tight case (E): every add of the year is drawing by the summer peak, and the peak is hotter by the weather band
    tight = {"share_of_year_by_summer_peak": 1.0, "weather_band_mw": raw(band, 1)}
    for y, rr, kn in (("2027", r27, k27n), ("2028", r28, k28n)):
        p90 = new_ours(y, 2, 1.0)
        room = unr(rr[room_key]) - band
        cap = unr(vint["dec2026"][kn]["capacity_mw"]["total"])
        lv = loads[("summer", y, "net")]["actuals_path_base_mw"] + ll_ours(y, 2, 1.0) + band
        tight[y] = {"our_new_load_p90_mw": raw(p90, 3), "room_less_weather_band_mw": raw(room, 3),
                    "covers": room >= p90, "net_peak_margin_p90": raw((cap - lv) / lv, 6)}
    # room to ERCOT's reference margins (F) as well as to a zero margin (E)
    RM = I["reference_margins"]
    room_at = {}
    for y, rr, kn in (("2027", r27, k27n), ("2028", r28, k28n)):
        cap = unr(vint["dec2026"][kn]["capacity_mw"]["total"])
        held = cap - unr(rr[room_key])
        room_at[y] = {}
        for tag, t in (("zero", 0.0), ("reference_now", RM["now"]), ("reference_proposed", RM["proposed"])):
            room = cap / (1.0 + t) - held
            room_at[y][tag] = {"margin": t, "room_mw": raw(room, 3),
                               "covers_p50": room >= unr(rr["our_new_load_by_summer"]["p50"]),
                               "covers_p90": room >= unr(rr["our_new_load_by_summer"]["p90"])}
    model_check = {
        "ours_gw": ours,
        "our_new_load_by_summer_mw": {"2027": r27["our_new_load_by_summer"], "2028": r28["our_new_load_by_summer"]},
        "room_at_summer_net_peak_mw": {"2027": r27[room_key], "2028": r28[room_key]},
        "room_covers_our_p90": {"2027": unr(r27[room_key]) >= unr(r27["our_new_load_by_summer"]["p90"]),
                                "2028": unr(r28[room_key]) >= unr(r28["our_new_load_by_summer"]["p90"])},
        "tight_case": tight,
        "room_at_reference_margins": room_at,
        "reference_margins": RM,
        "dispatchable_planned_by_summer_mw": {y: cap_tab["dec2026"][y]["thermal_planned_mw"] for y in ("2027", "2028", "2029")},
        "our_ercot_dc_adds_2027_2028_p50_mw": raw((ours["2027"][1] + ours["2028"][1]) * 1000.0, 1),
        "gas_queue_to_gas_planned": raw(q_last["gas_mw"] / unr(gas_installed_planned), 3),
        "basis": ("[E] Room = rebuilt capacity at the summer net-peak hour (HE21) on the December 2026 list less the actuals-based "
                  "load held at %s (base load, the large load drawn at the July 2026 peak, and drawn growth to %s); our new load = "
                  "half of each year's ERCOT data-center adds by the summer peak at full draw, plus non-data-center large load at "
                  "the 2026 pace. [I] If the room is larger than our P90 new load, generation is not what limits our ERCOT path "
                  "in that year at a zero margin; the margins say how thin it gets." % (last_m, last_m)),
    }

    D = {
        "about": ("ERCOT's resource lists (December 2025 CDR; May 2026 and December 2026 generation resource reports) rebuilt on "
                  "the CDR's own method, against ERCOT's load cases and an actuals-based load path with our ERCOT data-center adds (WP85)."),
        "label": "F for ERCOT's numbers and filings; E for the rebuild with carried ELCC shares, the actuals-based load path and the room; I for the reading",
        "sources": S,
        "filings": I["filings"],
        "descriptions": {"may2026": description(wbm), "dec2026": description(wb26)},
        "dec2025_cdr": {
            "published": published,
            "new_large_load_forecast_mw": ll_fc,
            "base_summer_forecast_mw": base_summer,
            "scenario_labels": {season: {k: v["label"] for k, v in blk.items()} for season, blk in scen.items()},
        },
        "rebuild_check": {"worst_abs_diff_mw": raw(worst, 1), "by_column": check},
        "elcc_shares_dec2025": {"%s %s %s" % k: {r: raw(v, 6) for r, v in sh.items()} for k, sh in shares.items()},
        "capability_summer": cap_tab,
        "change_dec2025_to_dec2026": change,
        "rebuilt": vint,
        "loads_mw": {"%s %s %s" % k: {lk: raw(lv, 3) for lk, lv in L.items()} for k, L in loads.items()},
        "actuals_path": {
            "peak_2026": dict(peak26, parsed=alltime),
            "forecast_2026_peak_net_of_rooftop_mw": raw(fc_2026_total, 3),
            "shortfall_2026_mw": raw(shortfall_2026, 3),
            "ercot_new_large_load_2026_mw": ll_fc["total"]["2026"],
            "large_load_at_peak_2026_mw": raw(ll_at_peak_2026, 3),
            "drawn_growth_after_july_mw": h2_2026, "drawn_last_month": last_m,
            "non_dc_large_load_mw_per_year": raw(nondc, 3),
            "settings": {k: v for k, v in P.items() if not k.startswith("_")},
            "note": P["_note"],
        },
        "slip_summer_2027": slip27,
        "slip_summer_2028": slip28,
        "thermal_pipeline_dec2026": {"units": pipe, "by_summer": pipe_sum, "gas_installed_mw": gas_installed_planned},
        "queue_by_fuel_2026": {"months": queue, "first": qk[0], "last": qk[-1],
                               "change_mw": {k: q_last[k] - q_first[k] for k in ("total_mw", "solar_mw", "wind_mw", "battery_mw", "gas_mw")}},
        "monthly_peak_mw_2026": dict(sorted(mpeaks.items())),
        "model_check": model_check,
        "signposts": I["signposts"],
    }
    os.makedirs(os.path.dirname(out), exist_ok=True)
    with open(out, "w", encoding="utf-8") as f:
        json.dump(D, f, indent=1, ensure_ascii=False)
        f.write("\n")
    write_md(D, out[:-5] + ".md")
    print("rebuild worst diff %.1f MW; queue months %s..%s; room 2027 %.0f MW, 2028 %.0f MW" %
          (worst, qk[0], qk[-1], r27[room_key], r28[room_key]))


def pct(x, n=1):
    return "%s%%" % format(rh(100.0 * x, n), ".%df" % n).replace("-", "\u2212")


def gw(mw, n=1):
    return format(rh(mw / 1000.0, n), ".%df" % n).replace("-", "\u2212")


def write_md(D, path):
    L = []
    a = L.append
    a("# ERCOT's resource lists against its own load cases and our Texas path (WP85)")
    a("")
    a(D["about"])
    a("")
    a("Labels: " + D["label"] + ".")
    a("")
    a("## Why there is no reserve margin since December 2025 [F]")
    a("")
    f = D["filings"]
    a("- Last CDR: %s. Skipped: %s." % (f["no_cdr_since"], "; ".join(f["skipped"])))
    a("- " + f["reason"])
    a("- Next: " + f["next_cdr"] + ".")
    a("")
    a("## Rebuild check [F]")
    a("")
    a("The CDR's capacity sum, rebuilt from its own unit list and ELCC shares, misses the published sums by at most %.1f MW "
      "(summer and winter, peak and net-peak hours, 2026-2030)." % D["rebuild_check"]["worst_abs_diff_mw"])
    a("")
    a("## Summer capability by list (GW; thermal includes units with unconfirmed retirements at the year's value) [F]")
    a("")
    a("| List | Year | Dispatchable | of it planned thermal | Storage | Solar | Wind |")
    a("|---|---|---|---|---|---|---|")
    for vk in ("dec2025", "may2026", "dec2026"):
        for y, r in D["capability_summer"][vk].items():
            if y in ("2027", "2028"):
                a("| %s | %s | %s | %s | %s | %s | %s |" % (vk, y, gw(r["dispatchable_mw"]), gw(r["thermal_planned_mw"]),
                                                       gw(r["storage_total_mw"]), gw(r["solar_total_mw"]), gw(r["wind_total_mw"])))
    a("")
    a("## Reserve margins, summer (rebuilt on each list; ERCOT's load cases and our actuals-based path) [E]")
    a("")
    a("| Hour | Year | List | Capacity GW | ERCOT forecast | SB6 curtailment | TSP loads + SB6 | Actuals path P50 (P10-P90) |")
    a("|---|---|---|---|---|---|---|---|")
    for y in ("2027", "2028"):
        for h in ("peak", "net"):
            for vk in ("dec2025", "may2026", "dec2026"):
                e = D["rebuilt"][vk]["summer %s %s" % (y, h)]
                m = e["margin"]
                a("| %s | %s | %s | %s | %s | %s | %s | %s (%s to %s) |" % (
                    "peak (HE17)" if h == "peak" else "net peak (HE21)", y, vk, gw(e["capacity_mw"]["total"]),
                    pct(m["ercot_dec2025_forecast"]), pct(m["sb6_curtailment"]), pct(m["tsp_large_loads_sb6"]),
                    pct(m["actuals_path_p50"]), pct(m["actuals_path_p90"]), pct(m["actuals_path_p10"])))
    a("")
    a("Published December 2025 margins (F), protocol / SB6 curtailment: " + "; ".join(
        "%s %s" % (k, "%s / %s" % (pct(v["margin_protocol"]), pct(v["margin_sb6_curtailment"])))
        for k, v in D["dec2025_cdr"]["published"].items() if k.startswith("summer 2027") or k.startswith("summer 2028")) + ".")
    a("")
    a("## Room for new load at the summer net-peak hour, December 2026 list [E]")
    a("")
    mc = D["model_check"]
    for y in ("2027", "2028"):
        o = mc["our_new_load_by_summer_mw"][y]
        a("- %s: room to a zero margin %s GW; our new load by the summer %s GW (P10 %s, P90 %s)." % (
            y, gw(mc["room_at_summer_net_peak_mw"][y]), gw(o["p50"]), gw(o["p10"]), gw(o["p90"])))
    tc = mc["tight_case"]
    a("- Tight case [E] (every add of the year drawing by the summer peak, and the peak %s GW hotter): " % gw(tc["weather_band_mw"]) + "; ".join(
        "%s room %s GW vs our P90 new load %s GW, P90 net-peak margin %s" % (
            y, gw(tc[y]["room_less_weather_band_mw"]), gw(tc[y]["our_new_load_p90_mw"]), pct(tc[y]["net_peak_margin_p90"]))
        for y in ("2027", "2028")) + ".")
    ra = mc["room_at_reference_margins"]
    a("- Room to ERCOT's reference margins [F] / [E] (%s now; %s proposed): " % (pct(mc["reference_margins"]["now"], 2), pct(mc["reference_margins"]["proposed"], 0)) + "; ".join(
        "%s %s GW at %s and %s GW at %s (our P50 %s GW, P90 %s GW)" % (
            y, gw(ra[y]["reference_now"]["room_mw"]), pct(ra[y]["reference_now"]["margin"], 2),
            gw(ra[y]["reference_proposed"]["room_mw"]), pct(ra[y]["reference_proposed"]["margin"], 0),
            gw(mc["our_new_load_by_summer_mw"][y]["p50"]), gw(mc["our_new_load_by_summer_mw"][y]["p90"]))
        for y in ("2027", "2028")) + ".")
    a("- " + mc["basis"])
    a("")
    a("## Units planned for summer 2027 in the December 2025 CDR: where they are in the December 2026 list [F]")
    a("")
    a("| Type | Planned MW | In service | Still due by June 2027 | Now after June 2027 | Not found |")
    a("|---|---|---|---|---|---|")
    for c in ("thermal", "storage", "solar", "wind", "storage_solar_wind"):
        r = D["slip_summer_2027"][c]
        a("| %s | %s | %s | %s | %s | %s |" % (c, format(rh(r["planned_mw_dec2025_6dp"]), ",.0f"),
                                             *("%s (%s)" % (format(rh(r["mw_6dp"][k]), ",.0f"), pct(r["share"][k], 0)) if r["share"][k] is not None else "0"
                                               for k in ("in_service", "still_due", "now_later", "not_found"))))
    a("")
    a("## Gas and other projects in ERCOT's interconnection queue, 2026 [F]")
    a("")
    a("| Month | Total GW | Solar | Wind | Battery | Gas |")
    a("|---|---|---|---|---|---|")
    for k, q in sorted(D["queue_by_fuel_2026"]["months"].items()):
        a("| %s | %s | %s | %s | %s | %s |" % (k, gw(q["total_mw"]), gw(q["solar_mw"]), gw(q["wind_mw"]), gw(q["battery_mw"]), gw(q["gas_mw"])))
    a("")
    tp = D["thermal_pipeline_dec2026"]
    a("Planned thermal in the December 2026 list (summer MW, cumulative): " + "; ".join(
        "%s %s (gas %s, Texas Energy Fund %s)" % (y, format(rh(v["all_mw"]), ",.0f"), format(rh(v["gas_mw"]), ",.0f"), format(rh(v["tef_mw"]), ",.0f"))
        for y, v in tp["by_summer"].items()) + ". Gas installed in the planned list: %s MW." % format(rh(tp["gas_installed_mw"]), ",.0f"))
    a("")
    a("## Signposts")
    a("")
    for s_ in D["signposts"]:
        a("- " + s_)
    a("")
    with open(path, "w", encoding="utf-8") as fh:
        fh.write("\n".join(L))


if __name__ == "__main__":
    main()
