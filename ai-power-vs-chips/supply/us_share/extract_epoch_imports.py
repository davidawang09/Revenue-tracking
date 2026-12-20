"""WS12: Epoch AI chip imports by country -> US share of AI chip power and compute, by quarter (2026-12-12).

Epoch AI's AI Chip Imports explorer (CC BY 4.0) splits its global chip-sales estimate by destination with customs data
from 16 destinations, net of re-exports and of servers a country assembles and ships on (Mexico rounds to zero).
China's rows include chips made in China (Huawei, Cambricon) that never cross a border. Our global chip count (WS2,
chip_inputs_v4) leaves those out, so the share that matches the gap model's us_share is
    US / (world - China domestic production),
with China domestic production taken from Epoch's chip-sales data (supply/accelerators/out/epoch_rollup.json:
annual for 2024-2025 split evenly by quarter, quarterly for 2026 Q1-Q2).

Chip power: Epoch's "Quarterly chip power (GW)" (chip TDP). Where it is blank because some units have no known power
(US, 2026 Q2: 8,551 units), we use "Quarterly known chip power (GW)" (a small undercount).

Usage: python3 -I supply/us_share/extract_epoch_imports.py <ai_chip_trade_by_country.csv> \
           supply/accelerators/out/epoch_rollup.json supply/us_share/inputs/epoch_imports_extract.json
"""
import csv
import json
import sys
import os as _os, sys as _sys  # noqa: E401  WP109: one rounding rule for every script
_sys.path.insert(0, _os.path.join(_os.path.dirname(_os.path.abspath(__file__)), "..", "..", "lib"))
from hround import hround  # noqa: E402  (lib/hround.py: round half-up on a tie, as the doc does)


class KeepRaw(float):
    """WP109: a stored number that keeps its unrounded value: json writes the stored value, and a later step of
    this script reads the unrounded one with unr(), so each number is rounded once, from raw parts."""
    __slots__ = ("unr",)


def kr(x, nd):
    k = KeepRaw(hround(x, nd)); k.unr = float(x); return k


def unr(x):
    return getattr(x, "unr", x)

csv_path, roll_path, out_path = sys.argv[1:4]
rows = list(csv.DictReader(open(csv_path, encoding="utf-8")))
roll = json.load(open(roll_path))
DOM = ("Huawei", "Cambricon")


def f(x):
    return float(x) if x not in ("", None) else 0.0


def power(r):
    v = r["Quarterly chip power (GW)"]
    return f(v) if v != "" else f(r["Quarterly known chip power (GW)"])


def dom(q):
    y, k = q[:4], q[-2:]
    if y == "2026" and k in roll["quarterly_2026"]:
        d = roll["quarterly_2026"][k]
        return sum(d[v]["chip_gw"] for v in DOM if v in d), sum(d[v]["h100e_m"] for v in DOM if v in d) * 1e6
    if y in roll["by_year_vendor"]:
        d = roll["by_year_vendor"][y]
        return (sum(d[v]["chip_gw"] for v in DOM if v in d) / 4, sum(d[v]["h100e_m"] for v in DOM if v in d) * 1e6 / 4)
    return 0.0, 0.0


quarters = sorted({r["Quarter"] for r in rows})
by_q = {}
for q in quarters:
    rq = [r for r in rows if r["Quarter"] == q]
    P = sum(power(r) for r in rq)
    C = sum(f(r["Quarterly compute capacity (H100e)"]) for r in rq)
    get = {r["Country"]: r for r in rq}
    us, cn = get["United States"], get["China"]
    dP, dC = dom(q)
    dP, dC = min(dP, power(cn)), min(dC, f(cn["Quarterly compute capacity (H100e)"]))
    top = sorted(rq, key=lambda r: -power(r))[:12]
    by_q[q] = {
        "world_chip_gw": kr(P, 4), "us_chip_gw": kr(power(us), 4), "china_chip_gw": kr(power(cn), 4),
        "china_domestic_chip_gw": kr(dP, 4),
        "world_h100e_m": kr(C / 1e6, 4), "us_h100e_m": kr(f(us["Quarterly compute capacity (H100e)"]) / 1e6, 4),
        "china_domestic_h100e_m": kr(dC / 1e6, 4),
        "us_share_power": hround(power(us) / P, 4), "us_share_power_ex_china_domestic": hround(power(us) / (P - dP), 4),
        "us_share_compute": hround(f(us["Quarterly compute capacity (H100e)"]) / C, 4),
        "us_share_compute_ex_china_domestic": hround(f(us["Quarterly compute capacity (H100e)"]) / (C - dC), 4),
        "us_power_column": "chip power" if us["Quarterly chip power (GW)"] != "" else "known chip power",
        "top_power_shares_ex_china_domestic": {r["Country"]: hround((power(r) - (dP if r["Country"] == "China" else 0)) / (P - dP), 4)
                                               for r in top},
        "provisional": us["Provisional"],
    }

periods = {"2024": [q for q in quarters if q.startswith("2024")], "2025": [q for q in quarters if q.startswith("2025")],
           "2025H1": ["2025 Q1", "2025 Q2"], "2025H2": ["2025 Q3", "2025 Q4"], "2026H1": ["2026 Q1", "2026 Q2"]}
agg = {}
for name, qs in periods.items():
    s = lambda k: sum(unr(by_q[q][k]) for q in qs)
    agg[name] = {
        "world_chip_gw": hround(s("world_chip_gw"), 3), "us_chip_gw": hround(s("us_chip_gw"), 3),
        "china_domestic_chip_gw": hround(s("china_domestic_chip_gw"), 3),
        "us_share_power": hround(s("us_chip_gw") / s("world_chip_gw"), 4),
        "us_share_power_ex_china_domestic": hround(s("us_chip_gw") / (s("world_chip_gw") - s("china_domestic_chip_gw")), 4),
        "us_share_compute": hround(s("us_h100e_m") / s("world_h100e_m"), 4),
        "us_share_compute_ex_china_domestic": hround(s("us_h100e_m") / (s("world_h100e_m") - s("china_domestic_h100e_m")), 4),
    }
# non-US destinations in 2026 H1, share of world chip power less China domestic
h1 = periods["2026H1"]
dest = {}
for r in rows:
    if r["Quarter"] in h1:
        dest[r["Country"]] = dest.get(r["Country"], 0.0) + power(r)
dest["China"] -= sum(unr(by_q[q]["china_domestic_chip_gw"]) for q in h1)
base = sum(dest.values())
top_dest = {k: hround(v / base, 4) for k, v in sorted(dest.items(), key=lambda kv: -kv[1])[:15]}

out = {
    "_about": "WS12 extract (2026-12-12) of Epoch AI's AI chip imports by country (CC BY 4.0, downloaded 2026-12-12; "
              "explorer launched 2026-10-27, data to 2026 Q2). [F, Epoch] counts and shares as modeled by Epoch; "
              "the ex-China-domestic shares are ours [E] (China domestic chips from Epoch chip sales).",
    "source": "https://epoch.ai/data/ai_chip_trade/ai_chip_trade_by_country.csv",
    "epoch_statements": {
        "text": "Of 27.4M H100e that arrived 2022 to June 2026, 19.8M (72%) went to the US; China incl. domestic 2.6M (10%), "
                "EU 1.4M (5%), Malaysia 0.7M (2%). US got 60-63% of each year's new compute in 2022-2024, 72% in 2025 and "
                "78% in the first half of 2026. Customs data show arrival, not operation; chips made and used in Taiwan "
                "are not captured.",
        "url": "https://epoch.ai/latest/introducing-the-ai-chip-imports-explorer",
        "method_url": "https://epoch.ai/data/ai-chip-imports-documentation/methodology",
    },
    "by_quarter": by_q,
    "by_period": agg,
    "top_destinations_2026H1_power_ex_china_domestic": top_dest,
}
json.dump(out, open(out_path, "w"), indent=1)
for k, v in agg.items():
    print(k, v)
print("2026H1 destinations:", top_dest)
