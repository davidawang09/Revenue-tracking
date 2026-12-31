# -*- coding: utf-8 -*-
"""Book-charts check: every row of the four book charts against the stored outputs.

Usage (from ai-power-vs-chips/):
    python3 -I docgen/book_charts_check.py <chart code dir>

<chart code dir> holds one "<widget id>.jsx" file per chart: the copies of the
chart modules that docgen/chart_scan.py reads.

Why (WP142, 2026-12-27). The chart scan flags a number in a chart that equals
an old value of a changed leaf. The four book charts carry ten names with many
returns, moves and levels of similar size, so the scan has chance hits on them
in most packages. Under those hits, three charts kept old values of three
plant owners from WP132 to WP142, because the hits were noted and not read.
This check is the direct test, and it is the way to resolve a chart-scan hit
on a book chart: it builds

  - each row of the three book charts (returns, levels, hurdle band) from
    display.rows of supply/power_street/out/book_check.json, and
  - each point, crossing, turn, expectation and label of the guide chart from
    supply/power_street/out/guide_book.json,

in the text form that the charts use, and compares the result with the chart
code. The stored display values are already rounded once by their scripts; the
check formats them and rounds nothing again, with two exceptions that read the
raw store: a guide-chart point that would read 10.0 (on the hurdle) is shown
with two decimals from the four-decimal store, and the "about $x" sums of the
guide chart's title are rounded to $10B from the raw crossing.

The guide chart's crossing list, title and aria label follow the stored state
(WP148, 2026-12-30): a name is on the list only when its weighted return with
no rent after the path crosses the hurdle inside the grid. A name with no such
crossing must be under the hurdle at every sum of the grid (an assert).

Exit code 1 when a chart does not have the expected number of rows or when any
row, point or text differs. No output file: the result is the printed lines.
"""
import json
import os
import re
import sys
from decimal import Decimal

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
sys.path.insert(0, os.path.join(ROOT, "lib"))
from hround import hfmt, hround  # noqa: E402  (lib/hround.py: half-up on a tie, as the doc rounds)

MIN, ARROW, NDASH = "\u2212", "\u2192", "\u2013"
MONTHS = ["January", "February", "March", "April", "May", "June", "July", "August", "September", "October",
          "November", "December"]


def whole(v):
    """A stored display value that must already be a whole number."""
    assert float(v) == int(v), v
    return int(v)


def money(r, v):
    return ("EUR " if r["currency"].strip() == "EUR" else "$") + f"{whole(v):,}"


def price(r):
    p = r["price"]
    s = f"{p:,.2f}" if abs(p - int(p)) > 1e-9 else f"{int(p):,}"
    return ("EUR " if r["currency"].strip() == "EUR" else "$") + s


def sg(v):
    v = whole(v)
    return ("+" if v > 0 else MIN if v < 0 else "") + str(abs(v)) + "%"


def one(v):
    """One decimal of a stored one-decimal display value."""
    t = hfmt(Decimal(str(v)), 1)
    assert Decimal(t) == Decimal(str(v)), v
    return t


def compare(found, built):
    return [(a, b) for a, b in zip(found, built) if a != b]


def returns_chart(code, rows):
    found, built = [], []
    pat = r"\{id:'(\w+)', name:'[^']+', group:'(\w+)', group_label:'[^']+', k0:([\-\d.]+), kept:([\-\d.]+)\}"
    for m in re.finditer(pat, code):
        r = rows[m.group(1)]
        head = m.group(0).split(", group:")[0]
        found.append(m.group(0))
        built.append(head + ", group:'%s', group_label:'%s'" % (r["group"], RETURNS_LABEL[r["group"]])
                     + ", k0:%s, kept:%s}" % (one(r["k0_pct"]), one(r["kept_pct"])))
    return found, built


RETURNS_LABEL = {"clears": "Clears 10% with no rent after the path",
                 "only_if_rent_lasts": "Clears 10% only if the rent lasts",
                 "does_not_clear": "Misses 10% even with the rent kept for good"}
WORDS = ("zero", "one", "two", "three", "four", "five", "six", "seven", "eight", "nine", "ten")
GROUP_ORDER = ("clears", "only_if_rent_lasts", "does_not_clear")


def order_and_title(name, code, B):
    """WP146: the rows stand in group order and then in rank order (a group's heading is drawn where the group
    changes, so a row out of order draws a heading twice), and the count in the title and in its aria-label copy
    fits the stored groups. Returns a list of messages; empty when all is as stored."""
    rows = B["display"]["rows"]
    n = {g: sum(1 for r in rows if r["group"] == g) for g in GROUP_ORDER}
    if name == "hurdle band":
        want = [r["id"] for r in sorted(rows, key=lambda r: (0 if r["band_holds"] else 1, r["rank"]))]
        moves = sum(1 for r in rows if not r["band_holds"])
        title = "%s of ten names change group between an 8%% and a 12%% hurdle" % WORDS[moves].capitalize()
    else:
        want = [r["id"] for r in sorted(rows, key=lambda r: (GROUP_ORDER.index(r["group"]), r["rank"]))]
        if name == "returns":
            title = "At today\u2019s prices, %d of 10 names clear 10%% a year without rent after our path" % n["clears"]
        else:
            title = "%s names trade below their buy level, %s above their walk-away level" % (
                WORDS[n["clears"]].capitalize(), WORDS[n["does_not_clear"]])
    msgs = []
    got = re.findall(r"\{id:'(\w+)', name:", code)
    if got != want:
        msgs.append("row order %s, stored order %s" % (" ".join(got), " ".join(want)))
    if code.count(title) != 2:
        msgs.append("the title and its aria-label copy do not both read: %s" % title)
    return msgs


def levels_chart(code, rows):
    lab = {"clears": "Price below the buy level", "only_if_rent_lasts": "Price between the two levels",
           "does_not_clear": "Price above the walk-away level"}
    found, built = [], []
    for m in re.finditer(r"\{id:'(\w+)', name:'([^']+)', group:'\w+', group_label:'[^']+', buy:[^}]+\}", code):
        r = rows[m.group(1)]
        lv, mv = r["levels"], r["move_pct"]
        head = "{id:'%s', name:'%s', group:'%s', group_label:'%s'" % (r["id"], m.group(2), r["group"], lab[r["group"]])
        if lv["worst_k0"] == lv["k0"] == lv["weighted_k0"]:      # one level in every world: no second dot
            tail = (", buy:%d, kept:%d, worst:null, weighted:null, buy_lv:'%s', kept_lv:'%s', worst_lv:null, "
                    "weighted_lv:null, price_txt:'%s'}") % (whole(mv["k0"]), whole(mv["kept"]), money(r, lv["k0"]),
                                                            money(r, lv["kept"]), price(r))
        else:
            tail = (", buy:%d, kept:%d, worst:%d, weighted:%d, buy_lv:'%s', kept_lv:'%s', worst_lv:'%s', "
                    "weighted_lv:'%s', price_txt:'%s'}") % (
                whole(mv["k0"]), whole(mv["kept"]), whole(mv["worst_k0"]), whole(mv["weighted_k0"]),
                money(r, lv["k0"]), money(r, lv["kept"]), money(r, lv["worst_k0"]), money(r, lv["weighted_k0"]),
                price(r))
        found.append(m.group(0))
        built.append(head + tail)
    return found, built


def band_chart(code, rows):
    gt = {"clears": "clears", "only_if_rent_lasts": "needs rent", "does_not_clear": "misses"}
    found, built = [], []
    for m in re.finditer(r"\{id:'(\w+)', name:'([^']+)', grp:'(\w+)', grp_label:'([^']+)', b12:[^}]+\}", code):
        r = rows[m.group(1)]
        bl, bm, bg, nm = r["band_levels"], r["band_move_pct"], r["band_groups"], m.group(2)
        g8, g12 = gt[bg["0.08"]], gt[bg["0.12"]]
        gtxt = g8 if g8 == g12 else "%s %s %s" % (g8, ARROW, g12)
        grp = "holds" if r["band_holds"] else m.group(3)
        if not r["band_holds"] and m.group(3) == "holds":
            grp = "changes"
        head = "{id:'%s', name:'%s', grp:'%s', grp_label:'%s'" % (r["id"], nm, grp, m.group(4))
        off = ""
        if bm["0.12"]["kept"] > 80:                              # the walk-away bar is off the scale: a text
            off = ", off_txt:'walk-away %s to %s'" % (sg(bm["0.12"]["kept"]), sg(bm["0.08"]["kept"]))
        tips = ""
        for key, word in (("k0", "buy level"), ("kept", "walk-away level")):
            tips += (", tip_%s:'%s: %s %s at 8%%, %s at 10%%, %s at 12%% (%s, %s, %s from %s)'" % (
                "buy" if key == "k0" else "kept", nm, word, money(r, bl["0.08"][key]), money(r, bl["0.10"][key]),
                money(r, bl["0.12"][key]), sg(bm["0.08"][key]), sg(bm["0.10"][key]), sg(bm["0.12"][key]), price(r)))
        found.append(m.group(0))
        built.append(head + ", b12:%d, b10:%d, b8:%d, k12:%d, k10:%d, k8:%d, grp_text:'%s'" % (
            whole(bm["0.12"]["k0"]), whole(bm["0.10"]["k0"]), whole(bm["0.08"]["k0"]), whole(bm["0.12"]["kept"]),
            whole(bm["0.10"]["kept"]), whole(bm["0.08"]["kept"]), gtxt) + off + tips + "}")
    return found, built


def guide_cell(G, g, s):
    """(number, text) of one guide-chart point."""
    drow = [x for x in G["display"]["grid"] if x["guide_sum_b"] == g][0]
    row = [x for x in G["grid"] if x["guide_sum_b"] == g][0]
    t = hfmt(Decimal(str(drow["names"][s]["weighted_pct"]["k0"])), 1)
    if t == "10.0":
        t = hfmt(Decimal(str(row["names"][s]["weighted"]["k0"])) * 100, 2)
    if t.startswith("-") and Decimal(t) != 0:
        return t, MIN + t[1:]
    return t.lstrip("-"), t.lstrip("-")


def guide_chart(code, G):
    nm = {"avgo": "Broadcom", "nvda": "Nvidia", "mu": "Micron"}
    out = []
    found = re.findall(r"\{guide:\d+, s:'\w+', n:'\w+', r:[\-\d.]+, t:'[^']+'\}", code)
    built = []
    for f in found:
        m = re.match(r"\{guide:(\d+), s:'(\w+)'", f)
        r, t = guide_cell(G, int(m.group(1)), m.group(2))
        built.append("{guide:%s, s:'%s', n:'%s', r:%s, t:'%s'}" % (m.group(1), m.group(2), nm[m.group(2)], r, t))
    out.append(("points", found, built, 78))
    dc = G["display"]["crossings"]
    # WP148: a name is on the chart's crossing list only if its weighted k = 0 return crosses the hurdle inside
    # the grid. After the price rise of late December 2026 Nvidia has no such crossing, so the list, the title
    # and the aria label follow the stored state.
    k0x = {s: [x for x in dc.get(s, []) if x["measure"] == "weighted k0"] for s in ("mu", "nvda", "avgo")}
    clear = [s for s in ("mu", "nvda", "avgo") if k0x[s]]
    miss = [s for s in ("mu", "nvda", "avgo") if not k0x[s]]
    assert all(len(k0x[s]) == 1 and k0x[s][0]["direction"] == "rises above" for s in clear), k0x
    hurdle = Decimal(str(G["hurdle"]))
    for s in miss:      # no crossing means: under the hurdle at every sum of the grid
        assert all(Decimal(str(x["names"][s]["weighted"]["k0"])) < hurdle for x in G["grid"]), s
    found = re.findall(r"\{s:'\w+', n:'\w+', guide:\d+, p:[\d.]+\}", code)
    built = ["{s:'%s', n:'%s', guide:%d, p:%g}" % (s, nm[s], whole(k0x[s][0]["guide_sum_b"]), k0x[s][0]["p_pct"])
             for s in clear]
    out.append(("crossings", found, built, len(built)))
    pts = G["display"]["points"]
    found = re.findall(r"\{year:'\d+', guide:\d+, txt:'[^']+', side:'\w+'\}", code)
    t27, t28 = whole(pts["turn_2027"]["guide_sum_b"]), whole(pts["turn_2028"]["guide_sum_b"])
    built = ["{year:'2027', guide:%d, txt:'2027 turns to chips: $%s or less', side:'end'}" % (t27, f"{t27:,}B"),
             "{year:'2028', guide:%d, txt:'2028 turns to power: $%s or more', side:'start'}" % (t28, f"{t28:,}B")]
    out.append(("turns", found, built, 2))
    found = re.findall(r"\{p10:\d+, p50:(\d+), p90:\d+\}", code)
    out.append(("expected sum, P50", found, ["%d" % whole(pts["pred_p50"]["guide_sum_b"])], 1))
    found = re.findall(r"\{s:'\w+', n:'\w+', t:'[^']+'\}", code)
    built = ["{s:'%s', n:'%s', t:'%s'}" % (s, nm[s], one(pts["no_guide"]["names"][s]["weighted_pct"]["k0"]))
             for s in ("mu", "nvda", "avgo")]
    out.append(("book labels", found, built, 3))
    raw = G["crossings"]
    rawk0 = lambda s: [x for x in raw[s] if x["measure"] == "weighted k0"][0]
    about = {s: f"{hround(Decimal(str(rawk0(s)['guide_sum_b'])) / 10) * 10:,}" for s in clear}
    aria = "Micron reaches 10%% at a sum of %s billion dollars, a %g%% chance on our weights" % (
        f"{whole(k0x['mu'][0]['guide_sum_b']):,}", k0x["mu"][0]["p_pct"]) if "mu" in clear else ""
    if clear == ["mu", "nvda"]:
        title = "Micron clears 10%% only at a guide sum of about $%sB or more; Nvidia needs about $%sB" % (
            about["mu"], about["nvda"])
        aria += "; Nvidia at %s billion, a %g%% chance; Broadcom stays below 10%%." % (
            f"{whole(k0x['nvda'][0]['guide_sum_b']):,}", k0x["nvda"][0]["p_pct"])
    elif clear == ["mu"]:
        title = "Micron clears 10%% only at a guide sum of about $%sB or more; Nvidia and Broadcom do not" % (
            about["mu"])
        aria += "; Nvidia and Broadcom stay below 10% at every sum shown."
    else:
        raise AssertionError("write the title and the aria label of the guide chart for this state: %s" % clear)
    out.append(("title", [title if title in code else "(title not found)"], [title], 1))
    out.append(("aria label", [aria if aria in code else "(text not found)"], [aria], 1))
    return out


def price_dates(B):
    ds = sorted(r["price_date"] for r in B["display"]["rows"])
    (y0, m0, d0), (y1, m1, d1) = [[int(x) for x in d.split("-")] for d in (ds[0], ds[-1])]
    assert (y0, m0) == (y1, m1), "the price dates span two months: write the subtitle rule for that case"
    if d0 == d1:        # WP150: every price is of one day, so the subtitle names one date and no range
        return "prices of %d %s %d" % (d1, MONTHS[m1 - 1], y1)
    return "prices of %d%s%d %s %d" % (d0, NDASH, d1, MONTHS[m1 - 1], y1)


def main():
    cdir = sys.argv[1]
    B = json.load(open(os.path.join(ROOT, "supply", "power_street", "out", "book_check.json")))
    G = json.load(open(os.path.join(ROOT, "supply", "power_street", "out", "guide_book.json")))
    rows = {r["id"]: r for r in B["display"]["rows"]}
    read = lambda w: open(os.path.join(cdir, w + ".jsx"), encoding="utf-8").read()
    bad = 0
    for wid, name, fn in (("94c789aa-136c", "returns", returns_chart), ("2efbf4cc-00f2", "levels", levels_chart),
                          ("4973e6a0-f1c0", "hurdle band", band_chart)):
        code = read(wid)
        found, built = fn(code, rows)
        diff = compare(found, built)
        n_bad = len(diff) + (0 if len(found) == len(rows) == 10 else 1)
        dates = ""
        if "prices of " in code:
            ok = price_dates(B) in code
            dates = "; price dates in the subtitle %s" % ("ok" if ok else "DIFFER (%s)" % price_dates(B))
            n_bad += 0 if ok else 1
        msgs = order_and_title(name, code, B)
        n_bad += len(msgs)
        print("%s %s: rows %d, differ %d%s; order and title %s" % (wid, name, len(found), len(diff), dates,
                                                                   "ok" if not msgs else "DIFFER"))
        for a, b in diff:
            print("   chart  %s\n   stored %s" % (a, b))
        for msg in msgs:
            print("   " + msg)
        bad += n_bad
    code = read("843cfdb3-4243")
    parts = []
    for what, found, built, n in guide_chart(code, G):
        diff = compare(found, built)
        n_bad = len(diff) + (0 if len(found) == len(built) == n else 1)
        parts.append("%s %d, differ %d" % (what, len(found), n_bad))
        for a, b in diff:
            print("   chart  %s\n   stored %s" % (a, b))
        bad += n_bad
    print("843cfdb3-4243 guide: " + "; ".join(parts))
    print("book charts check (book as of %s): 4 charts, %d difference%s" % (B["as_of"], bad, "" if bad == 1 else "s"))
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
