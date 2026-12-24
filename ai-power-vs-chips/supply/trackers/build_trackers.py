"""WS10: monthly trackers (2026-12-11).

The series that move a number in the doc, their latest values, their next release dates, and the levels
that would move the view toward power binding or toward chips binding.

Latest values come from the repo outputs where we have them (so a re-run after each workstream or data pull
refreshes them); the rest come from supply/trackers/inputs/trackers_inputs.json with a label.

Usage: python3 -I supply/trackers/build_trackers.py supply/trackers/inputs/trackers_inputs.json supply/trackers/out
Writes: <out>/trackers.json (trackers, release calendar) and <out>/trackers_table.md (the doc table).
Reads:  supply/census_imports/out/arrivals_gw.json, supply/turbines/out/turbines_balance.json,
        gov/out/eia861m_states.json, gov/out/eia861m_monthly.json, gov/out/eia_monthly.json, gov/out/steo_sales.json,
        supply/transformers/inputs/census_extract.json,
        gov/out/census_dc.json, supply/labor/inputs/labor_inputs.json, supply/labor/out/labor_balance.json.
"""
import datetime as dt
import json
import os
import sys
import os as _os, sys as _sys  # noqa: E401  WP109: one rounding rule for every script
_sys.path.insert(0, _os.path.join(_os.path.dirname(_os.path.abspath(__file__)), "..", "..", "lib"))
from hround import hround  # noqa: E402  (lib/hround.py: round half-up on a tie, as the doc does)

inp_path, out_dir = sys.argv[1:3]
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, "..", "..")
P = json.load(open(inp_path))


def load(*parts):
    return json.load(open(os.path.join(ROOT, *parts)))


MONTHS = ["January", "February", "March", "April", "May", "June", "July", "August", "September", "October",
          "November", "December"]


def month_name(ym):
    y, m = ym.split("-")
    return f"{MONTHS[int(m) - 1]} {y}"


def ft900():
    a = load("supply", "census_imports", "out", "arrivals_gw.json")
    last = a["monthly"][-1]
    y, m = last["month"].split("-")
    prev = next(r for r in a["monthly"] if r["month"] == f"{int(y) - 1}-{m}")
    rr = a["run_rates"][last["month"]]
    yoy = last["ict_net"] / prev["ict_net"] - 1
    text = (f"{month_name(last['month'])}: net imports ${last['ict_net']:.1f}B (imports ${last['ict_imports']:.1f}B), "
            f"{yoy:+.0%} y/y; about {rr['central_gw_per_year']:.1f} GW a year of chips at 2026 prices, "
            f"{rr['central_gw_per_year_2027usd']:.1f} GW at 2027 prices "
            f"({rr['low_gw_per_year_2027usd']:.1f}-{rr['high_gw_per_year_2027usd']:.1f})")
    return text, "F; GW E", {"month": last["month"], "ict_net_busd": last["ict_net"], "yoy": hround(yoy, 3),
                             "gw_per_year": [rr["low_gw_per_year"], rr["central_gw_per_year"], rr["high_gw_per_year"]],
                             "gw_per_year_2027usd": [rr["low_gw_per_year_2027usd"], rr["central_gw_per_year_2027usd"],
                                                     rr["high_gw_per_year_2027usd"]]}


def eia860m():
    g = load("supply", "turbines", "out", "turbines_balance.json")["grid_gas_eia860m"]
    m = load("gov", "out", "eia861m_states.json")
    com = m["us_com_avg_mw"]
    d_last = (com[2] - com[1]) / 1000
    d_prev = (com[1] - com[0]) / 1000
    text = (f"October 2026 inventory: grid gas planned {g['2027']['planned_all_gw']:.1f} GW for 2027 "
            f"({g['2027']['under_construction_gw']:.1f} under construction) and {g['2028']['planned_all_gw']:.1f} GW for 2028 "
            f"({g['2028']['under_construction_gw']:.1f}); we count {g['2027']['realistic_gw_p10_p50_p90'][1]:.1f} and "
            f"{g['2028']['realistic_gw_p10_p50_p90'][1]:.1f}. Meters: US commercial load +{d_last:.1f} GW in the 12 months "
            f"to September 2026 (+{d_prev:.1f} GW the year before)")
    mo = load("gov", "out", "eia_monthly.json")   # WP135: the newest monthly list against the October list
    f28 = mo["reading"]["firm_shared_due_by_october_2028_gw"]
    slip = mo["reading"]["share_of_the_12_24_month_list_moved_past_october_2028"]
    text += (f". November 2026 inventory: firm plants for the shared grid due by October 2028 {f28['november_list']:.1f} GW "
             f"({f28['october_list']:.1f} GW on the October list); "
             + ("none of the 12-24 month list moved past October 2028" if slip == 0 else f"{slip:.0%} of the 12-24 month list moved past October 2028"))
    ms = load("gov", "out", "eia861m_monthly.json")   # WP136: the sales file with October against the stored reading
    c_now, c_old, q3 = ms["us_now"]["commercial"], ms["us_stored_reading"]["commercial"], ms["newest_three_months"]
    text += (f". October 2026 sales: US commercial load +{c_now['gain_gw']:.2f} GW in the 12 months to October "
             f"(+{c_old['gain_gw']:.2f} GW to September); in the newest three months commercial sales grew "
             f"{100 * q3['commercial']['growth_share']:.1f}% on the year and residential sales "
             f"{100 * q3['residential']['growth_share']:.1f}%, so part of the rise is weather")
    return text, "F; E", {"com_load_growth_gw": [hround(d_prev, 2), hround(d_last, 2)],
                          "com_load_growth_to_october_2026_gw": c_now["gain_gw"],
                          "grid_gas_planned_gw": [g["2027"]["planned_all_gw"], g["2028"]["planned_all_gw"]],
                          "firm_shared_due_by_october_2028_gw": [f28["october_list"], f28["november_list"]]}


def steo():
    s = load("gov", "out", "steo_sales.json")["annual"]["commercial"]
    d26 = s["2026"]["avg_gw"] - s["2025"]["avg_gw"]
    d27 = s["2027"]["avg_gw"] - s["2026"]["avg_gw"]
    text = (f"December 2026 STEO: commercial sales +{d26:.1f} GW in 2026 and +{d27:.1f} GW in 2027 "
            f"(average load; {s['2027']['twh']:,.0f} TWh in 2027)")
    return text, "F", {"com_growth_gw": {"2026": hround(d26, 2), "2027": hround(d27, 2)}}


def m3():
    c = load("supply", "transformers", "inputs", "census_extract.json")["m3_electrical_equipment"]
    a26 = c["annual"]["2026"]
    text = (f"October 2026: unfilled orders ${c['unfilled_oct_2026'] / 1000:.1f}B, {a26['backlog_months_last']:.1f} months "
            f"of shipments (3.9 in 2019); new orders {c['new_orders_growth_jan_oct_2026']:+.1%} in January-October")
    return text, "F", {"unfilled_busd": c["unfilled_oct_2026"] / 1000, "backlog_months": a26["backlog_months_last"]}


def c30():
    d = load("gov", "out", "census_dc.json")
    mo = d["monthly"]
    last = mo[-1]
    prev = next(r for r in mo if r["year"] == last["year"] - 1 and r["month"] == last["month"])
    ytd = [r["saar_musd"] for r in mo if r["year"] == last["year"]]
    flag = " (preliminary)" if last.get("flag") == "p" else ""
    text = (f"{MONTHS[last['month'] - 1]} {last['year']}{flag}: ${last['saar_musd'] / 1000:.1f}B a year (SAAR), against "
            f"${prev['saar_musd'] / 1000:.1f}B a year before; {last['year']} mean to date ${sum(ytd) / len(ytd) / 1000:.1f}B")
    return text, "F", {"saar_busd": hround(last["saar_musd"] / 1000, 1), "yoy": hround(last["saar_musd"] / prev["saar_musd"] - 1, 3)}


def bls():
    li = load("supply", "labor", "inputs", "labor_inputs.json")["market_signals"]
    lb = load("supply", "labor", "out", "labor_balance.json")
    share27 = lb["demand_fte"]["2027"]["share_of_pool_pct"][1]
    jobs = next(x for x in li if x["item"].startswith("BLS jobs report"))
    jolts = next(x for x in li if x["item"].startswith("JOLTS"))
    text = ("November 2026: nonresidential specialty trades +80,600 jobs (+2.8%) y/y, residential about -35,300; "
            "construction unemployment 3.2%. JOLTS October: 259,000 construction openings, +32% y/y. "
            f"Data-center sites need about {share27:.1f}% of construction electricians in 2027 (WS9)")
    return text, "F2; E", {"sources": [jobs["url"], jolts["url"]], "dc_share_2027_pct": share27}


AUTO = {"ft900": ft900, "eia860m": eia860m, "steo": steo, "m3": m3, "c30": c30, "bls": bls}

as_of = dt.date.fromisoformat(P["as_of"])
end = dt.date.fromisoformat(P["calendar_end"])
trackers, calendar, rows = [], [], []
for t in P["trackers"]:
    t = dict(t)
    if "latest_from" in t:
        text, label, data = AUTO[t["latest_from"]]()
        t["latest"], t["latest_label"], t["latest_data"] = text, label, data
    else:
        t["latest"] = t["latest_text"]
    nxt = [r for r in t["releases"] if dt.date.fromisoformat(r["date"]) >= as_of]
    t["next"] = nxt[0] if nxt else None
    trackers.append(t)
    if t.get("row"):
        rows.append({"row": t["row"], "group": t["group"]})
        for r in nxt:
            d = dt.date.fromisoformat(r["date"])
            if d <= end:
                calendar.append({"row": t["row"], "group": t["group"], "date": r["date"], "day": (d - as_of).days,
                                 "covers": r["covers"], "label": r["label"]})
calendar.sort(key=lambda e: (e["date"], e["row"]))

out = {"_about": P["_about"], "as_of": P["as_of"], "calendar_end": P["calendar_end"], "groups": P["groups"],
       "rows": rows, "calendar": calendar, "trackers": trackers}
os.makedirs(out_dir, exist_ok=True)
json.dump(out, open(os.path.join(out_dir, "trackers.json"), "w"), indent=1)


def fmt_date(s):
    d = dt.date.fromisoformat(s)
    return f"{d.day} {MONTHS[d.month - 1][:3]} {d.year}"


PROPER = {"Micron", "Nvidia", "Texas"}


def lc(text):
    """Lower-case the first word after a colon unless it is a name or an acronym."""
    w = text.split(" ", 1)[0]
    return text if (w in PROPER or not w[1:2].islower()) else text[0].lower() + text[1:]


lines = ["| Tracker (how often) | Latest | Next release | What would change our view | Feeds |", "|---|---|---|---|---|"]
for t in trackers:
    nx = t["next"]
    nxt = f"{fmt_date(nx['date'])}: {nx['covers']} [{nx['label']}]" if nx else "Each week"
    lines.append(f"| {t['name']} ({t['frequency']}) | {t['latest']} [{t['latest_label']}] | {nxt} | "
                 f"Toward power binding: {lc(t['toward_power'])}. Toward chips binding: {lc(t['toward_chips'])}. | {t['feeds']} |")
open(os.path.join(out_dir, "trackers_table.md"), "w").write("\n".join(lines) + "\n")
print(f"{len(trackers)} trackers, {len(calendar)} releases from {P['as_of']} to {P['calendar_end']}")
for e in calendar:
    print(e["date"], e["label"].ljust(3), e["row"], "|", e["covers"])
