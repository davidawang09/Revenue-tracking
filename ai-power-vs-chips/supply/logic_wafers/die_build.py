"""WP133 die-level build of the logic-wafer step.

One 300 mm wafer -> gross dies (geometry) -> good dies (fab yield) -> packages (dies per package) -> good
packages (packaging and test yield). The result is the physical number of packages per wafer. It is set
against two other numbers: the packages per wafer that build_logic.py uses (logic_inputs.json) and the chips
a tracker counted per wafer bought, by calendar year and with a lag from wafer start to counted chip.

Run from ai-power-vs-chips/:
    python3 -I supply/logic_wafers/die_build.py data/epoch_chips \
        supply/logic_wafers/inputs/die_build_inputs.json supply/logic_wafers/inputs/logic_inputs.json \
        supply/logic_wafers/out/die_build.json
Outputs: die_build.json and die_build.md (ASCII) in the same directory.
"""
import csv
import json
import math
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "lib"))
from hround import hround  # noqa: E402  (lib/hround.py: round half-up on a tie, as the doc does)


def gross_formula(area, d):
    """Gross dies per wafer, standard approximation."""
    return math.pi * (d / 2) ** 2 / area - math.pi * d / math.sqrt(2 * area)


def gross_grid(area, aspect, d, edge, scribe, steps=20):
    """Whole dies inside the usable circle, best grid offset (the cross-check on the formula)."""
    h = math.sqrt(area * aspect)
    w = area / h
    pw, ph = w + scribe, h + scribe
    r2 = (d / 2 - edge) ** 2
    nx, ny = int(d / pw) + 2, int(d / ph) + 2
    best = 0
    for i in range(steps):
        for j in range(steps):
            ox, oy = pw * i / steps, ph * j / steps
            n = 0
            for a in range(-nx, nx + 1):
                x0 = ox + a * pw
                xx = max(x0 * x0, (x0 + w) ** 2)
                if xx > r2:
                    continue
                for b in range(-ny, ny + 1):
                    y0 = oy + b * ph
                    if xx + max(y0 * y0, (y0 + h) ** 2) <= r2:
                        n += 1
            best = max(best, n)
    return best


def murphy(area_mm2, d0):
    x = area_mm2 / 100.0 * d0
    return ((1 - math.exp(-x)) / x) ** 2


def poisson(area_mm2, d0):
    return math.exp(-area_mm2 / 100.0 * d0)


def family_build(fam, geo):
    """Low / mode / high physical packages per wafer. Low = largest die, most defects, worst packaging."""
    a_lo, a_md, a_hi = fam["die_area_mm2"]["range"]
    d_lo, d_md, d_hi = fam["defect_density_per_cm2"]["range"]
    p_lo, p_md, p_hi = fam["packaging_test_yield"]["range"]
    n = fam["dies_per_package"]["value"]
    out = {}
    for tag, area, d0, py in (("low", a_hi, d_hi, p_lo), ("mode", a_md, d_md, p_md), ("high", a_lo, d_lo, p_hi)):
        gross = gross_formula(area, geo["d"])
        fy = murphy(area, d0)
        good = gross * fy
        out[tag] = {
            "die_area_mm2": area,
            "gross_dies": gross,
            "gross_dies_grid_check": gross_grid(area, geo["aspect"], geo["d"], geo["edge"], geo["scribe"]),
            "packages_by_area_alone": gross / n,
            "defect_density_per_cm2": d0,
            "fab_yield_murphy": fy,
            "fab_yield_poisson_check": poisson(area, d0),
            "good_dies": good,
            "packages_after_fab_yield": good / n,
            "packaging_test_yield": py,
            "good_packages": good / n * py,
        }
    return out


def read_tracker(path, maker):
    """Units by chip type and month index (0 = January 2024), spread evenly inside each tracker row."""
    monthly = {}
    incomplete = []
    for r in csv.DictReader(open(path, encoding="utf-8", errors="replace")):
        if r["Chip manufacturer"] != maker or not r["Number of Units"]:
            continue
        y0, m0 = int(r["Start date"][:4]), int(r["Start date"][5:7])
        y1, m1 = int(r["End date"][:4]), int(r["End date"][5:7])
        i0, i1 = (y0 - 2024) * 12 + m0 - 1, (y1 - 2024) * 12 + m1 - 1
        if i1 < 0:
            continue
        months = list(range(i0, i1 + 1))
        u = float(r["Number of Units"]) / len(months)
        d = monthly.setdefault(r["Chip type"], {})
        for i in months:
            d[i] = d.get(i, 0.0) + u
        if r["Incomplete"]:
            incomplete.append(r["Name"])
    return monthly, incomplete


def window(monthly_one, start, end):
    """Units between two month positions (floats), with part months counted in proportion."""
    tot = 0.0
    for i, u in monthly_one.items():
        tot += u * max(0.0, min(end, i + 1) - max(start, i))
    return tot


def r3(x, nd=1):
    return [hround(v, nd) for v in x]


def main():
    chips_dir, inp_path, logic_path, out_path = sys.argv[1:5]
    inp = json.load(open(inp_path))
    logic = json.load(open(logic_path))
    geo = {"d": inp["wafer_diameter_mm"], "edge": inp["edge_exclusion_mm"], "scribe": inp["scribe_mm"],
           "aspect": inp["die_aspect"]["value"]}

    fams = {}
    for name, fam in inp["families"].items():
        b = family_build(fam, geo)
        stored = logic["packages_per_logic_wafer"][fam["stored_key"]]["range"]
        phys = [b[t]["good_packages"] for t in ("low", "mode", "high")]
        fams[name] = {
            "dies_per_package": fam["dies_per_package"]["value"],
            "die_area_mm2_low_mode_high": fam["die_area_mm2"]["range"],
            "gross_dies_per_wafer_at_low_mode_high_area": r3([gross_formula(a, geo["d"])
                                                              for a in fam["die_area_mm2"]["range"]]),
            "gross_dies_grid_check_at_low_mode_high_area": [
                gross_grid(a, geo["aspect"], geo["d"], geo["edge"], geo["scribe"])
                for a in fam["die_area_mm2"]["range"]],
            "packages_by_area_alone_mode": hround(b["mode"]["packages_by_area_alone"], 1),
            "fab_yield_murphy_low_mode_high": r3([b[t]["fab_yield_murphy"] for t in ("low", "mode", "high")], 3),
            "fab_yield_poisson_check_low_mode_high": r3([b[t]["fab_yield_poisson_check"]
                                                         for t in ("low", "mode", "high")], 3),
            "good_dies_per_wafer_low_mode_high": r3([b[t]["good_dies"] for t in ("low", "mode", "high")]),
            "packages_after_fab_yield_low_mode_high": r3([b[t]["packages_after_fab_yield"]
                                                          for t in ("low", "mode", "high")]),
            "packaging_test_yield_low_mode_high": fam["packaging_test_yield"]["range"],
            "physical_packages_per_wafer_low_mode_high": r3(phys),
            "model_packages_per_wafer_low_mode_high": stored,
            "model_over_physical_at_mode": hround(stored[1] / phys[1], 2),
            "physical_over_model_at_mode": hround(phys[1] / stored[1], 2),
            "labels": {k: fam[k]["label"] for k in ("die_area_mm2", "dies_per_package",
                                                    "defect_density_per_cm2", "packaging_test_yield")},
        }

    # The tracker's count against the wafers bought (4 nm, 2025).
    t = inp["tracker_2025"]
    monthly, incomplete = read_tracker(os.path.join(chips_dir, "timelines_by_chip.csv"), "Nvidia")
    yr0 = (t["wafer_year"] - 2024) * 12
    bw = inp["families"]["Blackwell (4 nm)"]
    bb = family_build(bw, geo)
    phys_dies = bb["mode"]["good_dies"] * bb["mode"]["packaging_test_yield"]   # good dies that end in good packages
    phys_pk = bb["mode"]["good_packages"]
    gross_md = bb["mode"]["gross_dies"]
    wafers = t["nvidia_wafers_k"]["value"] * 1e3
    last_month = max(max(d) for d in monthly.values())
    rows = []
    for lag in inp["lag_cases_months"]:
        units = {c: window(monthly.get(c, {}), yr0 + lag, yr0 + 12 + lag) for c in t["dies_per_unit_by_chip_type"]}
        dies = sum(units[c] * n for c, n in t["dies_per_unit_by_chip_type"].items())
        assert yr0 + 12 + lag <= last_month + 1
        rows.append({
            "lag_months": lag,
            "units_counted_m": {c: hround(u / 1e6, 3) for c, u in units.items()},
            "dies_counted_m": hround(dies / 1e6, 2),
            "dies_counted_per_wafer": hround(dies / wafers, 1),
            "package_equivalents_per_wafer": hround(dies / wafers / 2, 1),
            "share_of_gross_dies": hround(dies / wafers / gross_md, 3),
            "share_of_physical_dies": hround(dies / wafers / phys_dies, 2),
            "share_of_gap_closed_by_timing": None,
        })
    base = rows[0]
    assert base["lag_months"] == 0
    raw0 = sum(window(monthly.get(c, {}), yr0, yr0 + 12) * n for c, n in t["dies_per_unit_by_chip_type"].items())
    for row, lag in zip(rows, inp["lag_cases_months"]):
        rawl = sum(window(monthly.get(c, {}), yr0 + lag, yr0 + 12 + lag) * n
                   for c, n in t["dies_per_unit_by_chip_type"].items())
        row["share_of_gap_closed_by_timing"] = hround((rawl - raw0) / (phys_dies * wafers - raw0), 2)
    b200 = window(monthly[t["b200_chip_type"]], yr0, yr0 + 12)
    b200_ppw = b200 / (t["b200_wafers_k"]["value"] * 1e3)
    stored_bw = logic["packages_per_logic_wafer"]["B200/B300"]["range"]
    lag_model = logic["lag_months"]["range"]

    out = {
        "basis": "die_build.py: geometry, Murphy yield, dies per package and packaging yield, against the "
                 "tracker's count per wafer bought. Low = largest die, most defects, worst packaging yield.",
        "wafer_diameter_mm": geo["d"],
        "families": fams,
        "tracker_2025": {
            "wafers_bought_k": t["nvidia_wafers_k"]["value"],
            "wafers_basis": t["nvidia_wafers_k"]["basis"],
            "physical_good_dies_per_wafer_mode": hround(phys_dies, 1),
            "physical_packages_per_wafer_mode": hround(phys_pk, 1),
            "gross_dies_per_wafer_mode": hround(gross_md, 1),
            "by_lag": rows,
            "tracker_rows_marked_incomplete": incomplete,
            "b200_only": {
                "units_counted_2025_m": hround(b200 / 1e6, 3),
                "wafers_k": t["b200_wafers_k"]["value"],
                "packages_per_wafer": hround(b200_ppw, 1),
                "model_packages_per_wafer_low_mode_high": stored_bw,
            },
            "model_lag_months_low_mode_high": lag_model,
        },
        "reading": [
            "By die area alone one wafer holds about %s Blackwell packages (%s gross dies, two per package)."
            % (hround(bb["mode"]["packages_by_area_alone"]), hround(gross_md)),
            "After fab yield and packaging yield the physical figure is %s packages (%s to %s)."
            % (hround(phys_pk, 1), hround(bb["low"]["good_packages"], 1), hround(bb["high"]["good_packages"], 1)),
            "The tracker counted %s package equivalents per wafer bought in 2025; with a lag of %s months, %s."
            % (rows[0]["package_equivalents_per_wafer"], rows[2]["lag_months"],
               rows[2]["package_equivalents_per_wafer"]),
            "Timing closes %s%% of the gap at a %s-month lag and %s%% at %s months. The rest is not explained "
            "by public data: real losses, chips not counted, dies held in stock, or a wafer count that was "
            "a projection." % (hround(100 * rows[2]["share_of_gap_closed_by_timing"]), rows[2]["lag_months"],
                               hround(100 * rows[-1]["share_of_gap_closed_by_timing"]), rows[-1]["lag_months"]),
        ],
    }
    # Checks on the stored values (asserts, so that a raw run fails loudly).
    f = fams["Blackwell (4 nm)"]
    assert f["physical_packages_per_wafer_low_mode_high"][0] < f["physical_packages_per_wafer_low_mode_high"][1] \
        < f["physical_packages_per_wafer_low_mode_high"][2]
    assert all(abs(g - k) <= 8 for g, k in zip(f["gross_dies_per_wafer_at_low_mode_high_area"],
                                               f["gross_dies_grid_check_at_low_mode_high_area"]))
    assert rows[0]["dies_counted_per_wafer"] < rows[-1]["dies_counted_per_wafer"] < phys_dies

    os.makedirs(os.path.dirname(out_path), exist_ok=True)
    json.dump(out, open(out_path, "w"), indent=1)

    L = ["# Die-level build of the logic-wafer step (WP133)", "",
         "One 300 mm wafer, step by step. Low = largest die, most defects, worst packaging yield.", "",
         "| Step | " + " | ".join(fams) + " |", "|---|" + "---|" * len(fams)]

    def row(label, fn):
        L.append("| %s | %s |" % (label, " | ".join(fn(v) for v in fams.values())))

    def lmh(v):
        return "%s (%s-%s)" % (v[1], v[0], v[2])

    row("Die area, mm2", lambda v: "%s-%s [%s]" % (v["die_area_mm2_low_mode_high"][0],
                                                  v["die_area_mm2_low_mode_high"][2], v["labels"]["die_area_mm2"]))
    row("Gross dies per wafer (formula)", lambda v: "%s (%s-%s)" % (
        v["gross_dies_per_wafer_at_low_mode_high_area"][1], v["gross_dies_per_wafer_at_low_mode_high_area"][2],
        v["gross_dies_per_wafer_at_low_mode_high_area"][0]))
    row("Gross dies per wafer (grid count, check)", lambda v: "%s (%s-%s)" % (
        v["gross_dies_grid_check_at_low_mode_high_area"][1], v["gross_dies_grid_check_at_low_mode_high_area"][2],
        v["gross_dies_grid_check_at_low_mode_high_area"][0]))
    row("Dies per package", lambda v: "%s [%s]" % (v["dies_per_package"], v["labels"]["dies_per_package"]))
    row("Packages by die area alone", lambda v: str(v["packages_by_area_alone_mode"]))
    row("Fab yield (Murphy) [E]", lambda v: lmh(v["fab_yield_murphy_low_mode_high"]))
    row("Good dies per wafer", lambda v: lmh(v["good_dies_per_wafer_low_mode_high"]))
    row("Packages after fab yield", lambda v: lmh(v["packages_after_fab_yield_low_mode_high"]))
    row("Packaging and test yield [E]", lambda v: lmh(v["packaging_test_yield_low_mode_high"]))
    row("Physical packages per wafer", lambda v: lmh(v["physical_packages_per_wafer_low_mode_high"]))
    row("Packages per wafer in the model", lambda v: lmh(v["model_packages_per_wafer_low_mode_high"]))
    row("Model over physical (modes)", lambda v: str(v["model_over_physical_at_mode"]))
    L += ["", "## What a tracker counted per wafer bought (Nvidia, 4 nm, wafers of %s)" % t["wafer_year"], "",
          "Wafers: %sk [Fs; a February 2025 projection]. Physical good dies per wafer: %s."
          % (t["nvidia_wafers_k"]["value"], hround(phys_dies, 1)), "",
          "| Lag, months | Dies counted, M | Dies per wafer | Package equivalents per wafer | Share of gross dies "
          "| Share of physical | Share of the gap closed by timing |", "|---|---|---|---|---|---|---|"]
    for rw in rows:
        L.append("| %s | %s | %s | %s | %s | %s | %s |" % (
            rw["lag_months"], rw["dies_counted_m"], rw["dies_counted_per_wafer"],
            rw["package_equivalents_per_wafer"], rw["share_of_gross_dies"], rw["share_of_physical_dies"],
            rw["share_of_gap_closed_by_timing"]))
    L += ["", "B200 alone: %sM counted in 2025 on %sk wafers = %s packages per wafer (the basis of the model's %s)."
          % (hround(b200 / 1e6, 3), t["b200_wafers_k"]["value"], hround(b200_ppw, 1), stored_bw[1]), ""]
    L += ["## Reading", ""] + ["- " + s for s in out["reading"]] + [""]
    open(os.path.splitext(out_path)[0] + ".md", "w").write("\n".join(L))
    print("\n".join(L))


if __name__ == "__main__":
    main()
