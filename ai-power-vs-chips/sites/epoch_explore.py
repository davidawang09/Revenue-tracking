"""Explore Epoch AI data center files. Usage: python3 -I epoch_explore.py <dir>"""
import sys, csv, collections
d = sys.argv[1]
dc = list(csv.DictReader(open(f"{d}/data_centers.csv", encoding="utf-8")))
tl = list(csv.DictReader(open(f"{d}/data_center_timelines.csv", encoding="utf-8")))
print("sites:", len(dc), "timeline rows:", len(tl))
print("countries:", collections.Counter(r["Country"] for r in dc).most_common(12))
dates = sorted(r["Date"] for r in tl if r["Date"])
print("timeline date range:", dates[0], dates[-1])
print("rows after 2026-12-08:", sum(1 for x in dates if x > "2026-12-08"))
print("by year:", collections.Counter(x[:4] for x in dates))
us = [r for r in dc if r["Country"] == "United States"]
print("US sites:", len(us), "US current MW sum:", round(sum(float(r["Current power (MW)"] or 0) for r in us)), "US H100e sum (M):", round(sum(float(r["Current H100 equivalents"] or 0) for r in us)/1e6, 2))
