"""Turn Census import dollars into GW of AI hardware arriving in the US.

Usage: python3 -I arrivals_to_gw.py SERIES_JSON ASSUMPTIONS_JSON OUT_JSON

SERIES_JSON comes from build_series.py. All dollar figures are $ billions.
Method [E]:
  AI net imports = (imports - exports of the four ICT end-use lines) - non-AI baseline
  GW equivalent  = AI net imports x accelerator share / ($B per facility GW)
"""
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

CASES = ("low", "central", "high")


def load(path):
    with open(path) as f:
        return json.load(f)


def net_ict(row, lines):
    imp = sum(row.get(c) or 0.0 for c in lines)
    exp = sum(row.get("exp_" + c) or 0.0 for c in lines)
    return imp / 1e3, exp / 1e3, (imp - exp) / 1e3


def main(series_path, assump_path, out_path):
    s = load(series_path)
    a = load(assump_path)
    lines = a["ict_lines"]
    power = a["power_lines"]
    months = sorted(s)

    monthly = []
    for m in months:
        imp, exp, net = net_ict(s[m], lines)
        pg = sum(s[m].get(c) or 0.0 for c in power) / 1e3
        monthly.append({"month": m, "ict_imports": kr(imp, 2), "ict_exports": kr(exp, 2),
                        "ict_net": kr(net, 2), "power_gear_imports": kr(pg, 2)})

    def avg(key, year):
        v = [unr(r[key]) for r in monthly if r["month"].startswith(year)]
        return sum(v) / len(v)

    base_ict_gross = avg("ict_imports", "2023")
    base_pg = avg("power_gear_imports", "2023")
    for r in monthly:
        r["ict_index_2023"] = hround(unr(r["ict_imports"]) / base_ict_gross, 3)
        r["power_index_2023"] = hround(unr(r["power_gear_imports"]) / base_pg, 3)

    years = {}
    for y in ("2024", "2025", "2026"):
        rows = [r for r in monthly if r["month"].startswith(y)]
        n = len(rows)
        net = sum(unr(r["ict_net"]) for r in rows)
        years[y] = {"months": n, "ict_imports": hround(sum(unr(r["ict_imports"]) for r in rows), 1),
                    "ict_exports": hround(sum(unr(r["ict_exports"]) for r in rows), 1),
                    "ict_net": kr(net, 1)}

    bridge = {}
    for y in ("2025", "2026"):
        out = {}
        for c in CASES:
            net = unr(years[y]["ict_net"])
            if y == "2026":
                missing = 12 - years[y]["months"]
                net += missing * a["nov_dec_2026_net_busd_per_month"][c]
            base = 12 * a["non_ai_baseline_net_busd_per_month"][c]
            ai = net - base
            acc = ai * a["accelerator_share_of_ai_net"][c]
            gw = acc / a["busd_per_facility_gw"][y][c]
            out[c] = {"ict_net_full_year": hround(net, 1), "baseline": hround(base, 1),
                      "ai_net": hround(ai, 1), "accelerator_net": hround(acc, 1),
                      "busd_per_gw": a["busd_per_facility_gw"][y][c], "gw": hround(gw, 1)}
        bridge[y] = out

    # Run rates: quarterly and latest month, annualized, in GW at 2026 and 2027 $/GW
    def run_rate(ms):
        rows = [r for r in monthly if r["month"] in ms]
        net_m = sum(unr(r["ict_net"]) for r in rows) / len(rows)
        own = ms[0][:4]  # $/GW of the year the months fall in
        res = {"net_per_month": hround(net_m, 1)}
        for c in CASES:
            ai_m = (net_m - a["non_ai_baseline_net_busd_per_month"][c]) * a["accelerator_share_of_ai_net"][c]
            res[c + "_gw_per_year"] = hround(12 * ai_m / a["busd_per_facility_gw"][own][c], 1)
            if own == "2026":
                res[c + "_gw_per_year_2027usd"] = hround(12 * ai_m / a["busd_per_facility_gw"]["2027"][c], 1)
        return res

    run = {
        "2025Q1": run_rate(["2025-01", "2025-02", "2025-03"]),
        "2025Q2": run_rate(["2025-04", "2025-05", "2025-06"]),
        "2025Q3": run_rate(["2025-07", "2025-08", "2025-09"]),
        "2025Q4": run_rate(["2025-10", "2025-11", "2025-12"]),
        "2026Q1": run_rate(["2026-01", "2026-02", "2026-03"]),
        "2026Q2": run_rate(["2026-04", "2026-05", "2026-06"]),
        "2026Q3": run_rate(["2026-07", "2026-08", "2026-09"]),
        "2026-10": run_rate(["2026-10"]),
    }

    # Country detail: advanced technology products (ATP) imports, not seasonally adjusted
    ctys = ["Taiwan", "Mexico", "Thailand", "Korea, South", "Malaysia", "Philippines", "China"]
    country = {}
    for c in ctys:
        k = "atp_cty_" + c
        row = {}
        for y in ("2023", "2025"):
            row[y] = hround(sum(s[m].get(k) or 0 for m in months if m.startswith(y)) / 1e3, 1)
        row["2026_jan_oct"] = hround(sum(s[m].get(k) or 0 for m in months if m.startswith("2026")) / 1e3, 1)
        row["2026_10_x12"] = hround(12 * (s["2026-10"].get(k) or 0) / 1e3, 1)
        country[c] = row

    duty = {}
    for y in ("2023", "2025", "2026"):
        d = {}
        for code in ("naics334", "naics335", "naics333"):
            imp = sum(s[m].get(code + "_imports") or 0 for m in months if m.startswith(y))
            du = sum(s[m].get(code + "_duty") or 0 for m in months if m.startswith(y))
            d[code] = {"imports": hround(imp / 1e3, 1), "duty_pct": hround(100 * du / imp, 1)}
        duty[y] = d

    power_summary = {y: hround(sum(unr(r["power_gear_imports"]) for r in monthly if r["month"].startswith(y)), 1)
                     for y in ("2023", "2024", "2025", "2026")}

    out = {"monthly": monthly, "years": years, "bridge_gw": bridge, "run_rates": run,
           "atp_by_country": country, "duty": duty, "power_gear_imports": power_summary,
           "base_2023": {"ict_gross_per_month": hround(base_ict_gross, 2),
                         "power_gear_per_month": hround(base_pg, 2)},
           "model_v3_base": a["model_v3_base"]}
    with open(out_path, "w") as f:
        json.dump(out, f, indent=1)
    print(json.dumps({k: out[k] for k in ("years", "bridge_gw", "run_rates", "atp_by_country",
                                           "duty", "power_gear_imports", "base_2023")}, indent=1))


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2], sys.argv[3])
