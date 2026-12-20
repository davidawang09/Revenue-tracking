"""Roll up Epoch AI's chip-sales estimates by product and year, and convert to GW.

Usage: python3 -I epoch_units.py EPOCH_DIR ASSUMPTIONS_JSON OUT_JSON

EPOCH_DIR holds timelines_by_chip.csv and chip_types.csv from
https://epoch.ai/data/ai-chip-sales (CC BY 4.0; credit: Epoch AI, 'Data on AI chip sales').
Epoch estimates units delivered per quarter, with 5th-95th percentile bounds [F, secondary].
We add [E]: TDP where Epoch has none, the fourth-quarter fill for 2026, and the
chip-to-facility power multiplier.
"""
import csv
import json
import sys
from collections import defaultdict
import os as _os, sys as _sys  # noqa: E401  WP109: one rounding rule for every script
_sys.path.insert(0, _os.path.join(_os.path.dirname(_os.path.abspath(__file__)), "..", "..", "lib"))
from hround import hround  # noqa: E402  (lib/hround.py: round half-up on a tie, as the doc does)


def fnum(v):
    try:
        return float(v)
    except (TypeError, ValueError):
        return None


def quarter_of(start):
    y, m = int(start[:4]), int(start[5:7])
    return y, (m - 1) // 3 + 1


def main(epoch_dir, assump_path, out_path):
    a = json.load(open(assump_path))
    types = {r["Name"]: r for r in csv.DictReader(open(f"{epoch_dir}/chip_types.csv"))}
    rows = list(csv.DictReader(open(f"{epoch_dir}/timelines_by_chip.csv")))

    def tdp_w(chip, row):
        v = fnum(row.get("Chip TDP (W)"))
        if v:
            return v, "epoch"
        t = types.get(chip, {})
        v = fnum(t.get("TDP (W) (from ML Hardware (linked))")) or fnum(t.get("Unofficial estimated TDP (W)"))
        if v:
            return v, "epoch"
        return a["tdp_fill_w"][chip], "ours"

    # quarterly cells: (year, q, vendor, chip) -> units p5/p50/p95, H100e, partial flag
    cells = defaultdict(lambda: {"u5": 0.0, "u50": 0.0, "u95": 0.0, "h100e": 0.0, "partial": False,
                                 "tdp_w": None, "tdp_src": None, "cost_usd": 0.0})
    for r in rows:
        chip = r["Chip type"] or r["Chip type (linked)"]
        vendor = r["Chip manufacturer"]
        y, q = quarter_of(r["Start date"])
        c = cells[(y, q, vendor, chip)]
        c["u50"] += fnum(r["Number of Units"]) or 0
        c["u5"] += fnum(r["Number of Units (5th percentile)"]) or 0
        c["u95"] += fnum(r["Number of Units (95th percentile)"]) or 0
        c["h100e"] += fnum(r["Compute estimate in H100e (median)"]) or 0
        c["cost_usd"] += fnum(r["Cost Estimate (USD)"]) or 0
        c["partial"] = c["partial"] or (r["Incomplete"] or "").strip().lower() == "true"
        c["tdp_w"], c["tdp_src"] = tdp_w(chip, r)

    # Fill the rest of 2026 [E]: for each vendor, scale its last full quarter.
    fills = a["q_fill_2026"]
    vendors = sorted({k[2] for k in cells})
    filled = dict(cells)
    for v in vendors:
        f = fills.get(v)
        if not f:
            continue
        base_q = f["base_quarter"]
        base = {k: c for k, c in cells.items() if k[0] == 2026 and k[1] == base_q and k[2] == v}
        for q in f["fill_quarters"]:
            # drop partial cells for the quarter we fill
            for k in [k for k in filled if k[0] == 2026 and k[1] == q and k[2] == v]:
                del filled[k]
            growth = f["growth_per_quarter"] ** (q - base_q)
            for (y, bq, vv, chip), c in base.items():
                mix = f.get("mix_shift", {}).get(chip, 1.0) ** (q - base_q)
                nc = dict(c)
                for key in ("u5", "u50", "u95", "h100e", "cost_usd"):
                    nc[key] = c[key] * growth * mix
                nc["partial"] = False
                nc["filled"] = True
                filled[(2026, q, v, chip)] = nc
            for chip, add in f.get("new_chips", {}).items():
                if chip.startswith("_"):
                    continue
                if str(q) in add:
                    u = add[str(q)]
                    tw = a["tdp_fill_w"].get(chip) or fnum(types.get(chip, {}).get("TDP (W) (from ML Hardware (linked))"))
                    h = fnum(types.get(chip, {}).get("H100e")) or 0
                    filled[(2026, q, v, chip)] = {"u5": u * 0.6, "u50": u, "u95": u * 1.5, "h100e": u * h,
                                                  "partial": False, "filled": True, "tdp_w": tw,
                                                  "tdp_src": "ours", "cost_usd": 0.0}

    mult = a["chip_to_facility_multiplier"]

    def rollup(year, keyfn, src):
        out = defaultdict(lambda: {"units_m": 0.0, "units_m_p5": 0.0, "units_m_p95": 0.0,
                                   "chip_gw": 0.0, "h100e_m": 0.0, "cost_busd": 0.0})
        for (y, q, v, chip), c in src.items():
            if y != year:
                continue
            o = out[keyfn(v, chip)]
            o["units_m"] += c["u50"] / 1e6
            o["units_m_p5"] += c["u5"] / 1e6
            o["units_m_p95"] += c["u95"] / 1e6
            o["chip_gw"] += c["u50"] * (c["tdp_w"] or 0) / 1e9
            o["h100e_m"] += c["h100e"] / 1e6
            o["cost_busd"] += c["cost_usd"] / 1e9
        for o in out.values():
            chip_gw_raw = o["chip_gw"]          # WP109: facility GW rounds once, from the raw chip GW
            for k in list(o):
                o[k] = hround(o[k], 3)
            for name, m in mult.items():
                if name.startswith("_"):
                    continue
                o[f"facility_gw_{name}"] = hround(chip_gw_raw * m, 2)
        return dict(out)

    china_vendors = set(a["china_vendors"])
    result = {"by_year_vendor": {}, "by_year_product": {}, "totals": {}, "quarterly_2026": {}}
    for year in (2024, 2025, 2026):
        src = filled if year == 2026 else cells
        result["by_year_vendor"][year] = rollup(year, lambda v, c: v, src)
        result["by_year_product"][year] = rollup(year, lambda v, c: f"{v} {c}", src)
        tot = rollup(year, lambda v, c: "China vendors" if v in china_vendors else "Non-China vendors", src)
        result["totals"][year] = tot
    for q in (1, 2, 3, 4):
        qsrc = {k: c for k, c in filled.items() if k[0] == 2026 and k[1] == q}
        result["quarterly_2026"][f"Q{q}"] = rollup(2026, lambda v, c: v, qsrc)
    result["filled_cells_2026"] = sorted(f"Q{k[1]} {k[2]} {k[3]}" for k, c in filled.items()
                                         if k[0] == 2026 and c.get("filled"))
    result["tdp_filled_by_us"] = sorted({k[3] for k, c in filled.items() if c.get("tdp_src") == "ours"})
    json.dump(result, open(out_path, "w"), indent=1, default=str)
    for year in (2024, 2025, 2026):
        print(year, json.dumps(result["totals"][year]))
    print("2026 by vendor:")
    for v, o in sorted(result["by_year_vendor"][2026].items(), key=lambda kv: -kv[1]["chip_gw"]):
        print(f"  {v:10s} units {o['units_m']:.2f}M ({o['units_m_p5']:.2f}-{o['units_m_p95']:.2f})  chip {o['chip_gw']:.2f} GW  "
              f"facility {o.get('facility_gw_ours', 0):.1f} / {o.get('facility_gw_epoch', 0):.1f} GW  cost ${o['cost_busd']:.0f}B")


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2], sys.argv[3])
