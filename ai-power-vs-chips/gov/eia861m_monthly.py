"""EIA-861M month on month (WP136): the newest monthly sales file against the stored reading.

Usage: python3 -I gov/eia861m_monthly.py <inputs.json> <stored eia861m_states.json> <out.json> <old sales_revenue.xlsx>
       <new sales_revenue.xlsx>

The stored reading (gov/eia861m_states.py) ends in September 2026. EIA's file of late December 2026 adds October.
This script reads both files with the stored script's rules (sheet Monthly-States, commercial and industrial sales in
MWh, average MW = MWh / hours of the window, each state rounded to a whole MW and then summed), so the two readings
compare like with like. It writes: the 12-month gain in US commercial load for each of the last windows, the newest
month alone, what EIA revised between the two files, the states with the largest gains, and the reading against the
monthly test of the doc. It moves no input of the model.

Basis: each state's average MW is set to a whole MW, as the stored script stores it (hset: a copy of that script's
store, made the same way). A US value is the exact sum of those whole MW, and a gain is the exact difference of two
such sums, so the numbers here compare with the stored reading to the MW. The sum of 51 whole-MW states can differ
from the unrounded US total by up to about 25 MW. A GW value is the whole-MW gain over 1,000, rounded once.
"""
import sys, json, calendar, os, openpyxl
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "lib"))
from hround import hround, hset  # noqa: E402  (lib/hround.py: round half-up; hset for a copy of a stored whole MW)

inp_path, stored_path, out_path, old_xlsx, new_xlsx = sys.argv[1:6]
INP = json.load(open(inp_path))
STORED = json.load(open(stored_path))
COM, IND, RES = 9, 13, 5   # columns of the Monthly-States sheet: commercial, industrial and residential sales, MWh


def load(path):
    wb = openpyxl.load_workbook(path, read_only=True, data_only=True)
    rows = list(wb["Monthly-States"].iter_rows(values_only=True))
    hdr = next(i for i, r in enumerate(rows[:6]) if r and r[0] == "Year")
    data = {}
    for r in rows[hdr + 1:]:
        if not r or not isinstance(r[0], (int, float)):
            continue
        f = lambda v: float(v) if isinstance(v, (int, float)) else 0.0
        data.setdefault(r[2], {})[(int(r[0]), int(r[1]))] = (f(r[COM]), f(r[IND]), f(r[RES]))
    return data


def window(y, m, n=12):
    ms = []
    for _ in range(n):
        ms.append((y, m))
        m -= 1
        if m == 0:
            y, m = y - 1, 12
    return ms


def hours(ms):
    return sum(calendar.monthrange(y, m)[1] * 24 for y, m in ms)


def back(y, m, k):
    """The month k months before (y, m)."""
    t = y * 12 + (m - 1) - k
    return t // 12, t % 12 + 1


def avg_mw(d, ms, i):
    return sum(d[mm][i] for mm in ms) / hours(ms)


def st_mw(d, ms, i):
    """One state's average MW over the months ms, set to a whole MW as gov/eia861m_states.py stores it."""
    return hset(avg_mw(d, ms, i))


def us(data, states, ms, i):
    """US average MW over the months ms: the sum of the states' whole MW."""
    return sum(st_mw(data[st], ms, i) for st in states)


def ym(t):
    return "%d-%02d" % t


old, new = load(old_xlsx), load(new_xlsx)
last_old = max(k for st in old for k in old[st])
last_new = max(k for st in new for k in new[st])
assert ym(last_old) == INP["old"]["vintage"] and ym(last_new) == INP["new"]["vintage"], (last_old, last_new)
NW = int(INP["path_windows"])


def complete(data, last):
    need = window(*last, n=24 + NW)
    return sorted(st for st, d in data.items() if all(mm in d for mm in need))


S_old, S_new = complete(old, last_old), complete(new, last_new)
assert S_old == S_new and len(S_new) == len(STORED["states"]) == 51, (len(S_old), len(S_new))
ST = S_new

# 1) The old file gives the stored reading (the check that both scripts read the sheet the same way).
for key, i in (("us_com_avg_mw", 0), ("us_ind_avg_mw", 1)):
    got = [us(old, ST, window(last_old[0] - k, last_old[1]), i) for k in (2, 1, 0)]
    assert got == STORED[key], (key, got, STORED[key])


def gain(data, end, i):
    """12-month gain to the month `end`: US average MW of the 12 months to `end` less the 12 months before."""
    a = us(data, ST, window(*end), i)
    b = us(data, ST, window(end[0] - 1, end[1]), i)
    return {"avg_mw": a, "year_before_avg_mw": b, "gain_mw": a - b, "gain_gw": hround((a - b) / 1000, 2)}


# 2) The path: the 12-month gain for each of the last NW window ends, on the new file.
path = []
for k in range(NW - 1, -1, -1):
    end = back(last_new[0], last_new[1], k)
    g = gain(new, end, 0)
    gi = gain(new, end, 1)
    path.append({"window_end": ym(end), "commercial": g,
                 "industrial_gain_mw": gi["gain_mw"]})
now, before = path[-1], path[-2]
rises = sum(1 for a, b in zip(path, path[1:]) if b["commercial"]["gain_mw"] > a["commercial"]["gain_mw"])

# 3) The newest month alone and the newest three months, against the same months a year before.
def alone(ms, i):
    a = us(new, ST, ms, i)
    b = us(new, ST, [(y - 1, m) for y, m in ms], i)
    return {"months": [ym(t) for t in ms], "avg_mw": a, "year_before_avg_mw": b, "gain_mw": a - b,
            "growth_share": hround((a - b) / b, 3)}


# Residential sales move with the weather far more than data centers do, so their growth is a weather signal.
month = {"commercial": alone([last_new], 0), "industrial": alone([last_new], 1), "residential": alone([last_new], 2)}
quarter = {"commercial": alone(window(*last_new, n=3), 0), "industrial": alone(window(*last_new, n=3), 1),
           "residential": alone(window(*last_new, n=3), 2)}

year = {k: alone(window(*last_new), i) for k, i in (("commercial", 0), ("industrial", 1), ("residential", 2))}
assert year["commercial"]["gain_mw"] == now["commercial"]["gain_mw"]

# 4) What EIA revised between the two files, in the 36 months that end with the old file's last month.
rev_cells, rev_months, rev_mwh = 0, set(), 0.0
for st in ST:
    for mm in window(*last_old, n=36):
        d = new[st][mm][0] - old[st][mm][0]
        if abs(d) > 0.5:
            rev_cells += 1
            rev_months.add(mm)
            rev_mwh += d
old_reading = gain(old, last_old, 0)
old_window_on_new = gain(new, last_old, 0)
assert old_reading["gain_mw"] == STORED["us_com_avg_mw"][2] - STORED["us_com_avg_mw"][1]
revisions = {"commercial_cells_changed": rev_cells, "months_with_a_change": sorted(ym(t) for t in rev_months),
             "net_change_mwh": hround(rev_mwh),
             "gain_to_%s_mw" % ym(last_old).replace("-", "_"): {"old_file": old_reading["gain_mw"],
                                                               "new_file": old_window_on_new["gain_mw"]}}

# 5) The states with the largest 12-month gains in commercial load, on the new file.
rows = []
for st in ST:
    a = st_mw(new[st], window(*last_new), 0) - st_mw(new[st], window(last_new[0] - 1, last_new[1]), 0)
    b = st_mw(new[st], window(*last_old), 0) - st_mw(new[st], window(last_old[0] - 1, last_old[1]), 0)
    c = st_mw(new[st], window(*last_new), 1) - st_mw(new[st], window(last_new[0] - 1, last_new[1]), 1)
    rows.append({"state": st, "commercial_gain_mw": a, "commercial_gain_mw_a_month_before": b, "industrial_gain_mw": c})
assert sum(r["commercial_gain_mw"] for r in rows) == now["commercial"]["gain_mw"]
rows.sort(key=lambda r: (-r["commercial_gain_mw"], r["state"]))
NT = int(INP["top_states"])
top = rows[:NT]
top_sum = sum(r["commercial_gain_mw"] for r in top)

# 6) The reading against the monthly test.
R = INP["reading"]
g_gw = now["commercial"]["gain_gw"]
if g_gw < R["toward_power_below_gw"]:
    verdict = "toward power: the gain is below the government-pace line"
elif g_gw > R["toward_grid_catch_up_above_gw"]:
    verdict = "toward chips: the gain is above the line where the grid catches up"
else:
    verdict = "inside the range: the meters fit the base, and no input moves"
reading = {"basis": R["_basis"], "lines_gw": {"toward_power_below": R["toward_power_below_gw"], "fits_base": R["fits_base_gw"],
                                             "toward_grid_catch_up_above": R["toward_grid_catch_up_above_gw"]},
           "gain_gw": g_gw, "gain_gw_a_month_before": before["commercial"]["gain_gw"],
           "rises_in_the_path": rises, "steps_in_the_path": len(path) - 1, "verdict": verdict}

OUT = {
    "_about": "EIA-861M month on month (WP136; gov/eia861m_monthly.py): the file with %s against the stored reading "
              "to %s. MW are average load (MWh / hours), the sum of the states' whole MW, as gov/eia861m_states.py "
              "stores them. Preliminary data, not adjusted for weather. No model input reads this file."
              % (ym(last_new), ym(last_old)),
    "label": INP["label"], "source": INP["source"],
    "files": {"old": {"latest_month": ym(last_old), "stored_output": INP["old"]["stored_output"]},
              "new": {"latest_month": ym(last_new), "url": INP["new"]["url"], "downloaded": INP["new"]["downloaded"]}},
    "states_read": len(ST),
    "us_now": {"window_end": ym(last_new), "commercial": now["commercial"], "industrial_gain_mw": now["industrial_gain_mw"],
               "growth_share_12_months": {"commercial": year["commercial"]["growth_share"],
                                          "industrial": year["industrial"]["growth_share"],
                                          "residential": year["residential"]["growth_share"]}},
    "us_stored_reading": {"window_end": ym(last_old), "commercial": old_reading},
    "windows": path,
    "newest_month": month, "newest_three_months": quarter,
    "revisions": revisions,
    "top_states": {"n": NT, "rows": top, "sum_commercial_gain_mw": top_sum,
                   "share_of_us_gain": hround(top_sum / now["commercial"]["gain_mw"], 3)},
    "reading": reading,
    "checks": {"old_file_gives_the_stored_reading": True, "states_sum_to_the_us_gain": True},
}
json.dump(OUT, open(out_path, "w"), indent=1)

md = ["# EIA-861M month on month: %s against %s (WP136)" % (ym(last_new), ym(last_old)), "",
      "Written by gov/eia861m_monthly.py; do not edit by hand. [F] EIA's preliminary monthly sales; [E] our windows "
      "and our reading. Average load in MW (MWh / hours); raw, with no weather adjustment.", "",
      "## The 12-month gain in US commercial load, by window end", "",
      "| 12 months to | Average MW | 12 months before | Gain, MW | Gain, GW | Industrial gain, MW |", "|---|---|---|---|---|---|"]
for p in path:
    c = p["commercial"]
    md.append("| %s | %s | %s | %s | %.2f | %s |" % (p["window_end"], format(c["avg_mw"], ","),
                                                   format(c["year_before_avg_mw"], ","), format(c["gain_mw"], ","),
                                                   c["gain_gw"], format(p["industrial_gain_mw"], ",")))
md += ["", "The stored reading (12 months to %s, old file): %s MW. The same window on the new file: %s MW. EIA changed "
       "%d state-month values of commercial sales in the 36 months to %s."
       % (ym(last_old), format(old_reading["gain_mw"], ","), format(old_window_on_new["gain_mw"], ","), rev_cells,
          ym(last_old)), "",
       "## The newest month and the newest three months, against a year before", "",
       "| Period | Commercial, MW | A year before | Gain, MW | Growth | Industrial gain, MW | Residential growth |",
       "|---|---|---|---|---|---|---|"]
for name, blk in (("%s alone" % ym(last_new), month), ("three months to %s" % ym(last_new), quarter)):
    md.append("| %s | %s | %s | %s | %.1f%% | %s | %.1f%% |"
              % (name, format(blk["commercial"]["avg_mw"], ","), format(blk["commercial"]["year_before_avg_mw"], ","),
                 format(blk["commercial"]["gain_mw"], ","), 100 * blk["commercial"]["growth_share"],
                 format(blk["industrial"]["gain_mw"], ","), 100 * blk["residential"]["growth_share"]))
md += ["", "Residential sales move with the weather far more than data centers do, so their growth in the same "
       "months is a weather signal. Over the 12 months to %s, commercial sales grew %.1f%%, residential sales %.1f%% "
       "and industrial sales %.1f%%." % (ym(last_new), 100 * year["commercial"]["growth_share"],
                                        100 * year["residential"]["growth_share"],
                                        100 * year["industrial"]["growth_share"])]
md += ["", "## The %d states with the largest 12-month gains in commercial load" % NT, "",
       "| State | Gain to %s, MW | Gain to %s, MW | Industrial gain, MW |" % (ym(last_new), ym(last_old)), "|---|---|---|---|"]
for r in top:
    md.append("| %s | %s | %s | %s |" % (r["state"], format(r["commercial_gain_mw"], ","),
                                        format(r["commercial_gain_mw_a_month_before"], ","),
                                        format(r["industrial_gain_mw"], ",")))
md += ["", "**Totals.** The %d states hold %s MW of the US gain of %s MW; the other %d states and the District of "
       "Columbia hold the rest, and some of them are negative." % (NT, format(top_sum, ","),
                                                                 format(now["commercial"]["gain_mw"], ","), len(ST) - NT),
       "", "## Reading", "", "%s" % R["_basis"], "",
       "Gain to %s: %.2f GW (%.2f GW a month before). The gain rose in %d of the last %d steps. Verdict: %s."
       % (ym(last_new), g_gw, before["commercial"]["gain_gw"], rises, len(path) - 1, verdict), ""]
open(os.path.splitext(out_path)[0] + ".md", "w").write("\n".join(md))
print("eia861m_monthly: gain to %s %d MW (%.2f GW); stored reading to %s %d MW; rises %d of %d; %s"
      % (ym(last_new), now["commercial"]["gain_mw"], g_gw, ym(last_old), old_reading["gain_mw"], rises, len(path) - 1, verdict))
