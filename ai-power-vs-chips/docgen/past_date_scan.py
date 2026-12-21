"""Past-date scan (WP127): text that speaks of a date that has passed as if it were still ahead.

Usage (from ai-power-vs-chips/):
    python3 -I docgen/past_date_scan.py <today YYYY-MM-DD> <days> <out_stem> name=path[:max_line] ...

Each name=path is a markdown export of a doc tab or an HTML file (the summary report, the site
ledger); max_line cuts the file there (for example, the main tab before its change logs). The scan
looks at dates in the <days> days before <today> (today itself is not past): ISO dates
(2026-12-18), "18 December 2026", "18 December", "18-19 December" and "December 18"; a date with no
year takes the year of <today>, or the year before when that puts it after <today>.

Two passes, each a list for a hand check, not a verdict:
  1. future: a word of the future (will, due, expected, next, scheduled, pending, set for, by ...)
     within 110 characters of the date;
  2. present: in the same sentence or clause as the date, a verb in the present or a modal
     (reviews, meets, closes, ends, posts, can, may, must, plans to ...) and no word that marks the
     past or a dated check (was, did, done, reviewed, closed, as of, check of, since, after ...).
The first pass found one stale text in WP127; the second found two more ("PJM reviews the requests
on 2026-12-18", "window closes 15 December"). Dated change logs and "Update of" paragraphs speak of
their own day: cut them off with max_line where the export allows.

Outputs <out_stem>.json and <out_stem>.md (with the text around each date, for the hand check:
keep them out of the repo).
"""
import html
import json
import re
import sys
from datetime import date, timedelta

MON = {m: i for i, m in enumerate(["January", "February", "March", "April", "May", "June", "July", "August",
                                   "September", "October", "November", "December"], 1)}
MON.update({"Jan": 1, "Feb": 2, "Mar": 3, "Apr": 4, "Jun": 6, "Jul": 7, "Aug": 8, "Sep": 9, "Sept": 9,
            "Oct": 10, "Nov": 11, "Dec": 12})
MRX = "|".join(sorted(MON, key=len, reverse=True))
ISO = re.compile(r"\b(20\d\d)-(\d\d)-(\d\d)\b")
DMY = re.compile(r"\b(\d{1,2})(?:[–-]\d{1,2})? (" + MRX + r")\b(?:,? (20\d\d))?")
MDY = re.compile(r"\b(" + MRX + r") (\d{1,2})\b(?:,? (20\d\d))?")
FUT = re.compile(r"\b(will|due|expected|next|ahead|upcoming|coming|scheduled|awaits?|awaited|pending|to come|"
                 r"set for|is set to|on or about|by \d|watch)\b", re.I)
PRES = re.compile(r"\b(reviews|meets|votes|posts|opens|closes|ends|starts|begins|decides|rules|issues|publishes|"
                  r"releases|holds|reports|files|takes office|is set|happens|occurs|can|may|might|should|would|"
                  r"could|is to|are to|plans to|aims to|hopes to|intends to|seeks to|wants to|must)\b", re.I)
PAST = re.compile(r"\b(was|were|did|had|has|have|done|took|held|posted|reviewed|issued|filed|released|published|"
                  r"ended|closed|opened|started|began|decided|ruled|voted|met|moved|found|said|showed|gave|cut|"
                  r"kept|changed|ran|read|checked|measured|halted|check of|checks of|as of|at the check|since|"
                  r"after|before|until|by then)\b", re.I)


def read_doc(path, mx):
    s = open(path, encoding="utf-8").read()
    if path.endswith(".html"):
        s = re.sub(r"<style.*?</style>", " ", s, flags=re.S)
        s = re.sub(r"<script.*?</script>", " ", s, flags=re.S)
        s = re.sub(r"</(p|li|tr|h\d|div|figcaption|caption)>", "\n", s)
        s = html.unescape(re.sub(r"<[^>]+>", " ", s))
    lines = s.split("\n")
    return lines[:mx] if mx else lines


def dates(line, today):
    for m in ISO.finditer(line):
        try:
            yield m, date(int(m.group(1)), int(m.group(2)), int(m.group(3)))
        except ValueError:
            pass
    for rx, di, mi, yi in ((DMY, 1, 2, 3), (MDY, 2, 1, 3)):
        for m in rx.finditer(line):
            y = int(m.group(yi)) if m.group(yi) else today.year
            try:
                d = date(y, MON[m.group(mi)], int(m.group(di)))
            except ValueError:
                continue
            if not m.group(yi) and d > today:
                try:
                    d = date(y - 1, d.month, d.day)
                except ValueError:
                    continue
            yield m, d


def clause(line, a, b):
    lo = max(line.rfind(". ", 0, a), line.rfind("; ", 0, a), line.rfind("(", 0, a), line.rfind("|", 0, a))
    ends = [x for x in (line.find(". ", b), line.find("; ", b), line.find(")", b), line.find("|", b)) if x >= 0]
    return line[lo + 1 if lo >= 0 else 0:min(ends) if ends else len(line)]


def main():
    if len(sys.argv) < 5:
        sys.exit(__doc__)
    today = date.fromisoformat(sys.argv[1])
    start = today - timedelta(days=int(sys.argv[2]))
    stem = sys.argv[3]
    found = []
    for spec in sys.argv[4:]:
        name, rest = spec.split("=", 1)
        m = re.match(r"(.*?)(?::(\d+))?$", rest)
        for i, line in enumerate(read_doc(m.group(1), int(m.group(2)) if m.group(2) else 0), 1):
            seen = set()
            for dm, d in dates(line, today):
                if not (start <= d < today):
                    continue
                win = line[max(0, dm.start() - 110):dm.end() + 110]
                cl = clause(line, dm.start(), dm.end())
                kinds = []
                if FUT.search(win):
                    kinds.append("future")
                if PRES.search(cl) and not PAST.search(cl):
                    kinds.append("present")
                key = (cl, tuple(kinds))
                if not kinds or key in seen:
                    continue
                seen.add(key)
                found.append({"doc": name, "line": i, "date": d.isoformat(), "as_written": dm.group(0),
                              "passes": kinds, "text": (cl if "present" in kinds else win).strip()[:400]})
    res = {"today": today.isoformat(), "from": start.isoformat(), "candidates": found}
    json.dump(res, open(stem + ".json", "w", encoding="utf-8"), indent=1, ensure_ascii=False)
    md = ["# Past-date scan, %s to %s" % (start.isoformat(), (today - timedelta(days=1)).isoformat()), "",
          "%d candidates (pass 1 future words: %d; pass 2 present tense: %d)." % (
              len(found), sum("future" in f["passes"] for f in found), sum("present" in f["passes"] for f in found)), "",
          "| Doc:line | Date | Passes | Text |", "|---|---|---|---|"]
    for f in found:
        md.append("| %s:%d | %s (%s) | %s | %s |" % (f["doc"], f["line"], f["date"], f["as_written"],
                                                   ", ".join(f["passes"]), f["text"].replace("|", "/")))
    open(stem + ".md", "w", encoding="utf-8").write("\n".join(md) + "\n")
    print("candidates %d (future %d, present %d)" % (len(found), sum("future" in f["passes"] for f in found),
                                                     sum("present" in f["passes"] for f in found)))


if __name__ == "__main__":
    main()
