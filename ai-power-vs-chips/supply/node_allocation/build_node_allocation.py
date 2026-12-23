"""WP134 wafer capacity by process node, who uses each node, and the chips and power that follow (2026-2028).

Chain: wafers a node makes -> share of each customer -> packages (packages per wafer) -> chip power -> power
at the data center. Capacity for 3 nm and 2 nm, units, packages per wafer and power per chip come from the
stored outputs of the logic, accelerator and chain models. The new inputs are in inputs/node_inputs.json.
Two conversions are shown for Nvidia: the model's ratios (chips counted per wafer bought) and the die-level
build (supply/logic_wafers/out/die_build.json). Everything is at the modes or the stored P50s; this script
draws nothing.

Run from ai-power-vs-chips/:
    python3 -I supply/node_allocation/build_node_allocation.py . supply/node_allocation/out
Outputs: node_allocation.json and node_allocation.md (ASCII).
"""
import json
import os
import re
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "lib"))
from hround import hround  # noqa: E402  (lib/hround.py: round half-up on a tie, as the doc does)

VENDORS = ["Nvidia", "Google", "Amazon", "AMD", "Other ASICs"]
YEARS = ["2026", "2027", "2028"]


def load(root, rel):
    return json.load(open(os.path.join(root, rel)))


def attach_key(group, keys):
    """Key of logic_inputs' system-silicon block for a vendor group."""
    if group == "nvidia_n4":
        return [k for k in keys if k.startswith("Nvidia") and "Blackwell" in k][0]
    if group == "nvidia_n3":
        return [k for k in keys if k.startswith("Nvidia") and "Blackwell" not in k][0]
    start = {"google": "Google", "amazon": "Amazon", "amd": "AMD", "other": "Other"}[group]
    return [k for k in keys if k.startswith(start)][0]


def pct(x):
    return hround(100 * x, 1)


def lmh(v):
    return "%s (%s-%s)" % (v[1], v[0], v[2])


def rng(v):
    return v[0] if v[0] == v[1] else "%s-%s" % (v[0], v[1])


def main():
    root, out_dir = sys.argv[1], sys.argv[2]
    inp = load(root, "supply/node_allocation/inputs/node_inputs.json")
    lb = load(root, "supply/logic_wafers/out/logic_balance.json")
    li = load(root, "supply/logic_wafers/inputs/logic_inputs.json")
    db = load(root, "supply/logic_wafers/out/die_build.json")
    sens = load(root, "supply/logic_wafers/out/sensitivity.json")
    er = load(root, "supply/accelerators/out/epoch_rollup.json")
    p27 = load(root, "supply/accelerators/out/plan_2027.json")
    pin = load(root, "supply/accelerators/inputs/plans_2027.json")
    ch = load(root, "chain/out/chain.json")

    ppw = {k: v["range"][1] for k, v in li["packages_per_logic_wafer"].items() if not k.startswith("_")}
    att = {k: v["range"][1] for k, v in li["attach_n3_wafers_per_package"].items() if not k.startswith("_")}
    akeys = list(att)
    fam = db["families"]
    phys_bw = [f for k, f in fam.items() if "4 nm" in k][0]["physical_packages_per_wafer_low_mode_high"][1]
    phys_n3 = [f for k, f in fam.items() if "3 nm" in k][0]["physical_packages_per_wafer_low_mode_high"][1]
    phys_single = db["tracker_2025"]["physical_good_dies_per_wafer_mode"]   # one die a package
    di = load(root, "supply/logic_wafers/inputs/die_build_inputs.json")
    main_gpu = [f for k, f in di["families"].items() if "3 nm" in k][0]["stored_key"]      # key in logic_inputs.json
    mult = pin["multiplier_chip_to_facility"]["range"][1]
    sup = lb["supply"]
    ms = inp["ms_2025"]
    units = {y: {k: v["units_m"] for k, v in er["by_year_product"][y].items()} for y in ("2025", "2026")}

    # ---- 1. Capacity by node (k wafers a year) ----
    cap = {"N3": {}, "N2": {}, "N5": {}}
    for y in YEARS:
        cap["N3"][y] = {"k_wafers_p10_p50_p90": sup["n3_k_wafers_by_year_p10_p50_p90"][y],
                        "kwpm_december_p50": sup["n3_kwpm_dec_p10_p50_p90"][y][1], "label": "Fs/E"}
        cap["N2"][y] = {"k_wafers_p10_p50_p90": sup["n2_k_wafers_by_year_p10_p50_p90"][y],
                        "kwpm_december_p50": sup["n2_kwpm_dec_p10_p50_p90"][y][1], "label": "Fs/E"}
        lo, md, hi = inp["n5_family_kwpm"][y]["range"]
        cap["N5"][y] = {"k_wafers_low_mode_high": [lo * 12, md * 12, hi * 12], "kwpm_low_mode_high": [lo, md, hi],
                        "label": "E"}

    # ---- 2. Revenue by node against wafers (cross-check) ----
    rc = inp["revenue_check"]
    wshare = rc["wafer_share_of_revenue"]["value"]
    rev_rows = []
    for q, d in rc["quarters"].items():
        for node, sh in d["node_share"].items():
            rev = d["revenue_busd"] * wshare * sh
            plo, pmd, phi = rc["price_per_wafer_kusd"][node]["range"]
            row = {"quarter": q, "node": node, "node_share_of_wafer_revenue": sh,
                   "node_revenue_busd": hround(rev, 2),
                   "implied_kwpm_at_high_mode_low_price": [hround(rev * 1e6 / p / 3 / 1e3, 0) for p in (phi, pmd, plo)]}
            st = rc["reported_starts_kwpm"].get(node, {}).get(q)
            if st:
                row["reported_capacity_kwpm"] = st
            if st and node == "N3":     # a full node: revenue per wafer start
                row["revenue_per_wafer_at_reported_starts_kusd"] = hround(rev * 1e6 / (st * 3 * 1e3), 1)
            if st and node == "N2":     # a node in ramp: output implied by revenue against reported capacity
                row["implied_output_over_reported_capacity"] = hround(rev * 1e6 / pmd / 3 / 1e3 / st, 2)
            rev_rows.append(row)

    # 2 nm in the first half of 2026: starts implied by the revenue of the quarter after, against capacity.
    n2q = [r for r in rev_rows if r["node"] == "N2"]
    n2_starts_1h = 3 * sum(r["implied_kwpm_at_high_mode_low_price"][1] for r in n2q)
    n2_cap_1h = 6 * rc["reported_starts_kwpm"]["N2"]["2Q26"]
    n2_ramp = {"starts_1h26_implied_by_revenue_k": hround(n2_starts_1h, 0), "reported_capacity_1h26_k": n2_cap_1h,
               "loading": hround(n2_starts_1h / n2_cap_1h, 2),
               "basis": "E: the 2 nm revenue of 2Q26 and 3Q26 at the mode price, read as the starts of 1Q26 and 2Q26"}

    # ---- 3. Wafers that the year's AI chips need, by vendor and node ----
    # 2026: the tracker's units at the modes, scaled to the logic model's P50 totals (3 nm).
    acc3 = {v: 0.0 for v in VENDORS}
    att3 = {v: 0.0 for v in VENDORS}
    n2_26 = {v: 0.0 for v in VENDORS}
    n4c = {v: 0.0 for v in VENDORS}      # 5/4 nm, as counted
    n4d = {v: 0.0 for v in VENDORS}      # 5/4 nm, Nvidia's Blackwell at die level
    n4_ratio = {}
    u26 = units["2026"]
    for prod, m in inp["tracker_products_2026"].items():
        if prod.startswith("_"):
            continue
        u = u26.get(prod, 0.0) * 1e3      # k packages
        v = m["vendor"]
        if m["node"] == "N3":
            acc3[v] += u / ppw[m["ppw_key"]]
            if "n2_ppw_key" in m:
                n2_26[v] += u / ppw[m["n2_ppw_key"]]
        else:
            if m.get("single_die"):
                r_c = r_d = phys_single
            elif "n5_ppw_from" in m:      # Morgan Stanley's 2025 wafers against the tracker's 2025 units
                r_c = r_d = units["2025"][m["n5_ppw_from"][1]] * 1e3 / ms[m["n5_ppw_from"][0]]
            elif "n5_ppw" in m:
                r_c = r_d = m["n5_ppw"]
            else:
                r_c, r_d = ppw[m["ppw_key"]], phys_bw
            n4c[v] += u / r_c
            n4d[v] += u / r_d
            n4_ratio[prod.split(" ", 1)[1] if m.get("ppw_key") else prod] = hround(r_c, 1)
        if "attach" in m:
            att3[v] += u * att[attach_key(m["attach"], akeys)]
    o26 = pin["others_2026"]["units_m"][1] * 1e3
    acc3["Other ASICs"] += o26 / ppw["Other ASICs 2026"]
    att3["Other ASICs"] += o26 * att[attach_key("other", akeys)]
    cal = lb["calibration_2026"]
    acc_p50, att_p50 = cal["need_accelerators_k_wafers_p10_p50_p90"][1], cal["need_attach_k_wafers_p10_p50_p90"][1]
    sa, st_ = sum(acc3.values()), sum(att3.values())
    assert abs(sa / acc_p50 - 1) < 0.03, (sa, acc_p50)      # the sum at the modes must sit on the model's P50
    assert abs(st_ / att_p50 - 1) < 0.15, (st_, att_p50)      # skewed ranges: the P50 sits above the modes
    bv = lb["plan_2027"]["by_vendor"]
    pv = p27["plan_2027"]["by_vendor"]
    need3 = {"2026": {v: hround(acc3[v] / sa * acc_p50 + att3[v] / st_ * att_p50, 0) for v in VENDORS},
             "2027": {v: bv[v]["n3_k_wafers_p10_p50_p90"][1] for v in VENDORS}}
    need2 = {"2026": {v: hround(n2_26[v], 0) for v in VENDORS},
             "2027": {v: bv[v]["n2_k_wafers_p10_p50_p90"][1] for v in VENDORS}}

    # Nvidia at the die-level conversion (accelerator dies only; system silicon unchanged).
    nv26_acc = acc3["Nvidia"] / sa * acc_p50
    prods27 = pv["Nvidia"]["products"]
    n3_prods = {k: p for k, p in prods27.items() if k != "B300"}
    acc27_counted = sum(p["units_m_p50"] * 1e3 / ppw[k] for k, p in n3_prods.items())
    acc27_die = sum(p["units_m_p50"] * 1e3 / (phys_n3 if k == main_gpu else ppw[k]) for k, p in n3_prods.items())
    nv_die = {"2026": hround(need3["2026"]["Nvidia"] - nv26_acc + nv26_acc * ppw[main_gpu] / phys_n3, 0),
              "2027": hround(need3["2027"]["Nvidia"] - acc27_counted + acc27_die, 0)}

    # 2028 (E): each vendor's plan at its 2027 power per wafer, times the model's 2028 change in kW per wafer.
    kwg = li["kw_per_wafer_growth_2028"]["range"][1]
    kw_per_wafer_27 = {}
    for v in VENDORS:
        gw = pv[v]["facility_gw_p10_p50_p90"][1]
        if v == "Nvidia":
            gw = sum(p["facility_gw_p10_p50_p90"][1] for p in n3_prods.values())
        kw_per_wafer_27[v] = gw * 1e3 / (need3["2027"][v] + need2["2027"][v])
    v28 = {}
    for k, d in pin["check_2028"]["plans_2028"].items():
        if "Fubon path" in k:
            continue
        name = k.split(" (")[0]
        lo_u, hi_u = d["units_m"]
        g = [lo_u * d["avg_tdp_kw"] * mult, hi_u * d["avg_tdp_kw"] * mult]
        w = [x * 1e3 / (kw_per_wafer_27[name] * kwg) for x in g]
        v28[name] = {"packages_m_low_high": [lo_u, hi_u], "kw_per_package": d["avg_tdp_kw"],
                     "facility_gw_low_high": [hround(g[0], 1), hround(g[1], 1)],
                     "wafers_3nm_2nm_k_low_high": [hround(w[0], 0), hround(w[1], 0)], "_g": g, "_w": w}
    tot28_g = [sum(v28[v]["_g"][i] for v in VENDORS) for i in (0, 1)]
    tot28_w = [sum(v28[v]["_w"][i] for v in VENDORS) for i in (0, 1)]
    ai28 = lb["ai_wafers_2028_k_p10_p50_p90"]
    for v in VENDORS:
        v28[v]["share_of_ai_need_pct_low_high_plan"] = [pct(v28[v]["_w"][i] / tot28_w[i]) for i in (0, 1)]
        del v28[v]["_g"], v28[v]["_w"]
    y28 = {"basis": "E: plan GW / (the vendor's 2027 facility kW per 3 nm and 2 nm wafer x %s)" % kwg,
           "kw_per_wafer_2027": {v: hround(kw_per_wafer_27[v], 1) for v in VENDORS},
           "by_vendor": {v: {k: x for k, x in v28[v].items() if k in ("wafers_3nm_2nm_k_low_high",
                                                                     "share_of_ai_need_pct_low_high_plan")}
                         for v in VENDORS},
           "need_total_k_low_high": [hround(tot28_w[0], 0), hround(tot28_w[1], 0)],
           "ai_wafers_3nm_2nm_k_p10_p50_p90": ai28,
           "supply_over_need_low_high_plan": [hround(ai28[1] / tot28_w[0], 2), hround(ai28[1] / tot28_w[1], 2)]}

    # ---- 4. Node tables ----
    ai_cal = sup["ai_n3_k_wafers_by_calendar_year_p10_p50_p90"]
    ai_ship = sup["ai_n3_k_wafers_for_year_shipments_p10_p50_p90"]
    n3 = {}
    for y in YEARS:
        c = cap["N3"][y]["k_wafers_p10_p50_p90"][1]
        row = {"capacity_k": c, "ai_k_calendar_year": ai_cal[y][1], "ai_share_of_node_pct": pct(ai_cal[y][1] / c),
               "ai_k_for_the_years_shipments": ai_ship[y][1]}
        if y == "2026":
            ph = inp["n3_smartphone_k_wafers_2026"]["value"]
            row["smartphones_k"] = ph
            row["smartphones_share_pct"] = pct(ph / c)
            row["pc_and_other_k"] = hround(c - ai_cal[y][1] - ph, 0)
            row["pc_and_other_share_pct"] = hround(100 - row["ai_share_of_node_pct"] - row["smartphones_share_pct"], 1)
        else:
            row["phones_pc_and_other_k"] = hround(c - ai_cal[y][1], 0)
            row["phones_pc_and_other_share_pct"] = hround(100 - row["ai_share_of_node_pct"], 1)
        if y in need3:
            need = need3[y]
            tot = sum(need.values())
            alt = tot - need["Nvidia"] + nv_die[y]
            row.update({
                "need_by_vendor_k": need, "need_total_k": hround(tot, 0),
                "need_share_of_node_pct": {v: pct(need[v] / c) for v in VENDORS},
                "need_share_of_ai_need_pct": {v: pct(need[v] / tot) for v in VENDORS},
                "need_total_share_of_node_pct": pct(tot / c),
                "need_over_ai_wafers_for_the_years_shipments": hround(tot / ai_ship[y][1], 2),
                "nvidia_need_at_die_level_k": nv_die[y],
                "nvidia_share_of_node_at_die_level_pct": pct(nv_die[y] / c),
                "nvidia_share_of_ai_need_at_die_level_pct": pct(nv_die[y] / alt),
                "need_total_at_die_level_for_nvidia_k": hround(alt, 0),
                "need_at_die_level_over_ai_wafers": hround(alt / ai_ship[y][1], 2)})
        n3[y] = row
    lag = sup["lag_months_p10_p50_p90"][1]
    f_lo, _, f_hi = inp["starts_basis_2026"]["share_of_2027_need_started_in_2026"]["range"]
    c26n3 = cap["N3"]["2026"]["k_wafers_p10_p50_p90"][1]
    st26 = {}
    for name, n26, n27 in (("Nvidia", need3["2026"]["Nvidia"], need3["2027"]["Nvidia"]),
                           ("all AI vendors", sum(need3["2026"].values()), sum(need3["2027"].values()))):
        w = [n26 * (1 - lag / 12) + n27 * f for f in (f_lo, f_hi)]
        st26[name] = {"k_wafers_low_high": [hround(w[0], 0), hround(w[1], 0)],
                      "share_of_node_pct_low_high": [pct(w[0] / c26n3), pct(w[1] / c26n3)]}
    st26["ai_wafers_started_in_2026_k_p50"] = ai_cal["2026"][1]
    st26["basis"] = "E: 2026 need x (1 - %s/12) + 2027 need x %s to %s" % (lag, f_lo, f_hi)
    n3["2026"]["by_calendar_year_starts"] = st26
    n3["2027"]["logic_model_need_total_k_p50"] = lb["plan_2027"]["n3_need_total_trackers_k_p10_p50_p90"][1]
    n3["2027"]["logic_model_supply_over_need_p50"] = lb["plan_2027"]["n3_supply_over_need_p10_p50_p90"][1]

    # The Broadcom view of 3 nm: who designs the custom chips.
    dh = inp["design_house"]
    oa = pin["vendors"]["Other ASICs"]["products"]
    sh, rest = {}, 1.0
    for k, d in oa.items():
        if d["share"] != "rest":
            sh[k] = d["share"][1]
            rest -= d["share"][1]
    for k, d in oa.items():
        if d["share"] == "rest":
            sh[k] = rest
    oa_w = {k: sh[k] / ppw[k] for k in oa}                       # wafer weight of each product
    oa_tot = sum(oa_w.values())
    houses = {}
    for y in ("2026", "2027"):
        c = cap["N3"][y]["k_wafers_p10_p50_p90"][1]
        tot = sum(need3[y].values())
        hh = {"Nvidia": need3[y]["Nvidia"], "AMD": need3[y]["AMD"]}
        for name, d in dh.items():
            if name.startswith("_") or name == "label":
                continue
            w = sum(need3[y][v] for v in d["vendors"])
            w += need3[y]["Other ASICs"] * sum(oa_w[k] for k in d["other_asic_products"]) / oa_tot
            hh[name] = hround(w, 0)
        assert abs(sum(hh.values()) - tot) <= 2, (hh, tot)      # the houses hold every wafer once
        houses[y] = {"k_wafers": hh, "share_of_node_pct": {k: pct(w / c) for k, w in hh.items()},
                     "share_of_ai_need_pct": {k: pct(w / tot) for k, w in hh.items()}}

    ai_n2 = sup["ai_n2_k_wafers_for_year_shipments_p10_p50_p90"]
    apple_all = inp["apple"]["wafers_kwpm_2025_all_nodes"]["value"] * 12
    n2 = {}
    for y in YEARS:
        c = cap["N2"][y]["k_wafers_p10_p50_p90"][1]
        row = {"capacity_k": c, "ai_k_for_the_years_shipments": ai_n2[y][1], "ai_share_pct": pct(ai_n2[y][1] / c)}
        if y == "2026":
            a = inp["apple"]["n2_share_at_launch"]["value"]
            row.update({"apple_k": hround(a * c, 0), "apple_share_pct": pct(a), "apple_label": "Fs",
                        "apple_share_of_its_own_wafers_pct": pct(a * c / apple_all)})
        else:
            lo, md, hi = inp["apple"]["share_of_apple_wafers_on_n2"][y]["range"]
            row.update({"apple_k": hround(md * apple_all, 0), "apple_share_pct": pct(md * apple_all / c),
                        "apple_share_pct_low_high": [pct(lo * apple_all / c), pct(hi * apple_all / c)],
                        "apple_label": "E"})
        row["apple_ceiling_share_pct"] = pct(min(1.0, apple_all / c))      # every Apple wafer on 2 nm
        row["other_phones_pc_cpu_share_pct"] = hround(100 - row["ai_share_pct"] - row["apple_share_pct"], 1)
        row["nvidia_k"] = 0
        if y in need2:
            row["ai_need_by_vendor_k"] = {v: need2[y][v] for v in VENDORS if need2[y][v]}
        n2[y] = row

    n5 = {}
    b300_27 = prods27["B300"]["units_m_p50"] * 1e3
    b300_kw = pin["vendors"]["Nvidia"]["products"]["B300"]["tdp_w"]
    b300_kw = (b300_kw[1] if isinstance(b300_kw, list) else b300_kw) / 1e3
    tail28 = li["n4_gw_2028"]["range"][1] * 1e3 / (b300_kw * mult)      # k packages
    c26 = cap["N5"]["2026"]["k_wafers_low_mode_high"][1]
    by26 = {v: hround(n4c[v], 0) for v in VENDORS if n4c[v]}
    n5["2026"] = {"capacity_k_mode": c26,
                  "ai_by_vendor_k_as_counted": by26,
                  "ai_share_by_vendor_pct_as_counted": {v: pct(n4c[v] / c26) for v in by26},
                  "ai_total_k_as_counted": hround(sum(n4c.values()), 0),
                  "ai_total_share_pct_as_counted": pct(sum(n4c.values()) / c26),
                  "nvidia_k_at_die_level": hround(n4d["Nvidia"], 0),
                  "nvidia_share_pct_at_die_level": pct(n4d["Nvidia"] / c26),
                  "packages_per_wafer_used": n4_ratio}
    for y, pk in (("2027", b300_27), ("2028", tail28)):
        c = cap["N5"][y]["k_wafers_low_mode_high"][1]
        n5[y] = {"capacity_k_mode": c, "blackwell_packages_m": hround(pk / 1e3, 2),
                 "nvidia_k_as_counted": hround(pk / ppw["B200/B300"], 0),
                 "nvidia_share_pct_as_counted": pct(pk / ppw["B200/B300"] / c),
                 "nvidia_k_at_die_level": hround(pk / phys_bw, 0),
                 "nvidia_share_pct_at_die_level": pct(pk / phys_bw / c)}

    # ---- 5. Chips and power by year ----
    b26 = p27["base_2026"]
    pt = p27["plan_2027"]["total"]
    chips = {
        "2026": {"basis": "the tracker's count (Epoch), with our fill for the ASICs it does not list",
                 "by_vendor": {v: {"packages_m": b26["by_vendor"][v]["units_m"],
                                   "kw_per_package": hround(b26["by_vendor"][v]["chip_gw"]
                                                            / b26["by_vendor"][v]["units_m"], 2),
                                   "chip_gw": b26["by_vendor"][v]["chip_gw"],
                                   "facility_gw": b26["by_vendor"][v]["facility_gw"]} for v in VENDORS},
                 "total": {"packages_m": b26["total"]["units_m"], "chip_gw": b26["total"]["chip_gw"],
                           "facility_gw": b26["total"]["facility_gw"]}},
        "2027": {"basis": "the vendors' plans, P50 of each; the P50s do not add exactly to the P50 of the total",
                 "by_vendor": {v: {"packages_m": pv[v]["units_m_p10_p50_p90"][1],
                                   "kw_per_package": hround(pv[v]["chip_gw_p10_p50_p90"][1]
                                                            / pv[v]["units_m_p10_p50_p90"][1], 2),
                                   "chip_gw": pv[v]["chip_gw_p10_p50_p90"][1],
                                   "facility_gw": pv[v]["facility_gw_p10_p50_p90"][1]} for v in VENDORS},
                 "total": {"packages_m_p10_p50_p90": pt["units_m_p10_p50_p90"],
                           "facility_gw_p10_p50_p90": lb["plan_2027"]["plan_gw_p10_p50_p90"]}},
        "2028": {"basis": "brokers' unit forecasts where we have them, else our estimate; a check, not a plan",
                 "by_vendor": {v: {k: x for k, x in v28[v].items() if k in ("packages_m_low_high", "kw_per_package",
                                                                           "facility_gw_low_high")}
                               for v in VENDORS},
                 "total": {"packages_m_low_high": [hround(sum(v28[v]["packages_m_low_high"][i] for v in VENDORS), 1)
                                                   for i in (0, 1)],
                           "facility_gw_low_high": [hround(tot28_g[0], 1), hround(tot28_g[1], 1)]}}}

    case = {c["case"]: c for c in sens["cases"]}
    base = case["base"]
    die = [c for k, c in case.items() if k.startswith("main N3 GPU at die-level")][0]
    assert base["ceiling_2027_gw_p10_p50_p90"] == lb["ceiling_2027_gw_p10_p50_p90"]
    s7 = ch["step7_power"]["by_year"]
    plan27 = lb["plan_2027"]["plan_gw_p10_p50_p90"]
    kw27 = plan27[1] / pt["units_m_p10_p50_p90"][1]                       # facility kW a package, 2027 plan
    kw28 = [tot28_g[i] / chips["2028"]["total"]["packages_m_low_high"][i] for i in (0, 1)]
    summary = {
        "2026": {"chips_wanted_facility_gw": b26["total"]["facility_gw"], "packages_m": b26["total"]["units_m"],
                 "wafer_limit_as_counted_gw": None,
                 "wafer_note": "no limit: the 3 nm AI wafers were %s times the need of the chips counted"
                               % cal["k_implied_sa_share_p10_p50_p90"][1]},
        "2027": {"chips_wanted_facility_gw_p10_p50_p90": plan27,
                 "packages_m_p10_p50_p90": pt["units_m_p10_p50_p90"],
                 "wafer_limit_as_counted_gw_p10_p50_p90": base["ceiling_2027_gw_p10_p50_p90"],
                 "wafer_limit_main_gpu_at_die_level_gw_p10_p50_p90": die["ceiling_2027_gw_p10_p50_p90"],
                 "packages_the_wafers_allow_m_as_counted": hround(base["ceiling_2027_gw_p10_p50_p90"][1] / kw27, 1),
                 "p_wafer_limit_below_plan_as_counted": base["p_below_plan"],
                 "p_wafer_limit_below_plan_at_die_level": die["p_below_plan"]},
        "2028": {"chips_wanted_facility_gw_low_high": chips["2028"]["total"]["facility_gw_low_high"],
                 "packages_m_low_high": chips["2028"]["total"]["packages_m_low_high"],
                 "wafer_limit_as_counted_gw_p10_p50_p90": base["ceiling_2028_gw_p10_p50_p90"],
                 "wafer_limit_main_gpu_at_die_level_gw_p10_p50_p90": die["ceiling_2028_gw_p10_p50_p90"],
                 "packages_the_wafers_allow_m_as_counted_low_high_plan":
                     [hround(base["ceiling_2028_gw_p10_p50_p90"][1] / kw28[1], 1),
                      hround(base["ceiling_2028_gw_p10_p50_p90"][1] / kw28[0], 1)]}}
    for y in YEARS:
        summary[y].update({"model_ships_world_gw_p10_p50_p90": ch["step6_gw"][y]["chip_global"],
                           "model_ships_us_gw_p10_p50_p90": s7[y]["us_chips"],
                           "us_power_switched_on_gw_p10_p50_p90": s7[y]["us_power_on"],
                           "us_power_for_ai_gw_p10_p50_p90": s7[y]["power_for_ai"]})

    # ---- 6. Cross-checks ----
    cr = inp["customer_revenue"]
    price_ai = ms["ai_total_busd"] / ms["ai_total_k_wafers"] * 1e3     # $k a wafer
    price_b200 = ms["b200_busd"] / ms["b200_k_wafers"] * 1e3
    u25 = units["2025"]
    die_need_25 = ((u25.get("Nvidia B200", 0) + u25.get("Nvidia B300", 0)) * 1e3 / phys_bw
                   + (u25.get("Nvidia H100/H200", 0) + u25.get("Nvidia H20", 0)) * 1e3 / phys_single)
    paid = cr["nvidia_2025_busd"]["value"]
    total25 = paid / cr["nvidia_2025_share"]["value"]
    pk = [inp["packaging_share_of_revenue_2025"]["value"] * total25 * s
          for s in inp["nvidia_share_of_packaging_2025"]["range"]]
    ot = inp["nvidia_other_tsmc_spend_busd_2025"]["range"]
    left = [paid - pk[2] - ot[2], paid - pk[1] - ot[1], paid - pk[0] - ot[0]]
    pay = {
        "nvidia_paid_tsmc_2025_busd": paid,
        "tsmc_revenue_2025_implied_busd": hround(total25, 1),
        "packaging_part_busd_low_mode_high": [hround(x, 1) for x in pk],
        "other_wafers_busd_low_mode_high": ot,
        "left_for_ai_wafers_busd_low_mode_high": [hround(x, 1) for x in left],
        "price_per_ai_wafer_kusd_average_and_b200": [hround(price_ai, 1), hround(price_b200, 1)],
        "ai_wafers_the_payment_buys_k_low_mode_high": [hround(left[0] * 1e3 / price_b200, 0),
                                                       hround(left[1] * 1e3 / ((price_ai + price_b200) / 2), 0),
                                                       hround(left[2] * 1e3 / price_ai, 0)],
        "morgan_stanley_projection_k": ms["nvidia_k_wafers"],
        "wafers_the_counted_chips_need_at_die_level_k": hround(die_need_25, 0),
        "price_a_wafer_if_only_the_die_level_wafers_were_bought_kusd": hround(left[1] * 1e3 / die_need_25, 1)}
    cw = inp["cowos_ms"]
    cow = {}
    for y in ("2026", "2027"):
        t = cw[y]["total_k"]
        cow[y] = {"total_k": t, "nvidia_share_pct": pct(cw[y]["nvidia_share"]),
                  "nvidia_k": hround(cw[y]["nvidia_share"] * t, 0),
                  "amd_k": cw[y]["amd_k"], "amd_share_pct": pct(cw[y]["amd_k"] / t),
                  "broadcom_k": cw[y]["broadcom_k"], "broadcom_share_pct": pct(cw[y]["broadcom_k"] / t)}
    cow["2026"]["ours_k"] = {"Nvidia": b26["calibration"]["nvidia_alloc_k_wafers"],
                             "AMD": b26["calibration"]["amd_alloc_k_wafers"],
                             "Broadcom": b26["calibration"]["broadcom_alloc_k_wafers"]}
    cow["2027"]["ours_k_p50"] = {v: hround(pv[v]["cowos_k_wafers_p10_p50_p90"][1], 0) for v in VENDORS}
    cow["2027"]["nvidia_ms_over_ours"] = hround(cow["2027"]["nvidia_k"] / cow["2027"]["ours_k_p50"]["Nvidia"], 2)
    cross = {"nvidia_payments_2025": pay, "packaging_wafers_by_customer_morgan_stanley": cow}

    out = {
        "basis": "build_node_allocation.py. Shares are estimates: wafers needed = units / packages per wafer "
                 "plus system silicon, set against the node's capacity. As counted = the logic model's ratios; "
                 "die level = die_build.json, for Nvidia's two GPU families only.",
        "capacity_k_wafers": cap,
        "revenue_by_node_check": {"wafer_share_of_revenue": wshare, "rows": rev_rows, "n2_ramp_1h26": n2_ramp},
        "n3": n3, "n3_by_design_house": houses, "n2": n2, "n5_n4": n5, "ai_wafers_2028_by_vendor": y28,
        "chips_and_power": chips, "from_wafers_to_power": summary,
        "multiplier_chip_to_facility": mult,
        "cross_checks": cross,
        "other_fabs": inp["other_fabs"],
    }
    # Checks (asserts, so that a raw run fails loudly).
    for y in ("2026", "2027"):
        r = n3[y]
        assert r["need_total_k"] == hround(sum(r["need_by_vendor_k"].values()), 0)
        assert r["nvidia_need_at_die_level_k"] < r["need_by_vendor_k"]["Nvidia"]
    assert n3["2026"]["pc_and_other_k"] > 0
    assert abs(n3["2027"]["need_total_k"] / n3["2027"]["logic_model_need_total_k_p50"] - 1) < 0.02
    assert pay["wafers_the_counted_chips_need_at_die_level_k"] < ms["nvidia_k_wafers"]
    for y in YEARS:
        assert 0 < n2[y]["other_phones_pc_cpu_share_pct"] < 100
        assert n2[y]["apple_share_pct"] <= n2[y]["apple_ceiling_share_pct"]

    os.makedirs(out_dir, exist_ok=True)
    json.dump(out, open(os.path.join(out_dir, "node_allocation.json"), "w"), indent=1)

    # ---- Markdown ----
    L = ["# Wafer capacity by node, customers, chips and power, 2026-2028 (WP134)", "",
         "All shares are estimates. No foundry publishes capacity or customer shares by node.",
         "As counted = chips that the trackers count for each wafer bought. Die level = the build from the",
         "die (die_build.md), for Nvidia's two GPU families.", "",
         "## 1. Capacity by node (TSMC, thousand wafers a year)", "",
         "| Node | 2026 | 2027 | 2028 | Wafers a month, k | Label |", "|---|---|---|---|---|---|"]
    L.append("| 2 nm | %s | %s | %s | %s / %s / %s in December | Fs/E |" % tuple(
        [lmh(cap["N2"][y]["k_wafers_p10_p50_p90"]) for y in YEARS]
        + [cap["N2"][y]["kwpm_december_p50"] for y in YEARS]))
    L.append("| 3 nm | %s | %s | %s | %s / %s / %s in December | Fs/E |" % tuple(
        [lmh(cap["N3"][y]["k_wafers_p10_p50_p90"]) for y in YEARS]
        + [cap["N3"][y]["kwpm_december_p50"] for y in YEARS]))
    L.append("| 5/4 nm | %s | %s | %s | %s / %s / %s, year average | E |" % tuple(
        [lmh(cap["N5"][y]["k_wafers_low_mode_high"]) for y in YEARS]
        + [cap["N5"][y]["kwpm_low_mode_high"][1] for y in YEARS]))
    L += ["", "## 2. Revenue by node against wafers (check)", "",
          "| Quarter | Node | Share of wafer revenue | Revenue, $B | Wafers a month implied, k (high, mode, low "
          "price) | Reported capacity, k a month | Reading |", "|---|---|---|---|---|---|---|"]
    for r in rev_rows:
        if "revenue_per_wafer_at_reported_starts_kusd" in r:
            rd = "$%sk of revenue a wafer start" % r["revenue_per_wafer_at_reported_starts_kusd"]
        elif "implied_output_over_reported_capacity" in r:
            rd = "output at %s of capacity (ramp)" % r["implied_output_over_reported_capacity"]
        else:
            rd = "no capacity report"
        im = r["implied_kwpm_at_high_mode_low_price"]
        L.append("| %s | %s | %s%% | %s | %s / %s / %s | %s | %s |" % (
            r["quarter"], r["node"], hround(100 * r["node_share_of_wafer_revenue"]), r["node_revenue_busd"],
            im[0], im[1], im[2], r.get("reported_capacity_kwpm", "-"), rd))
    L += ["", "2 nm in the first half of 2026: starts implied by revenue %sk against %sk of reported capacity "
          "(%s). The 2 nm numbers for 2026 in this file are capacity; output was lower." % (
              n2_ramp["starts_1h26_implied_by_revenue_k"], n2_ramp["reported_capacity_1h26_k"], n2_ramp["loading"])]
    L += ["", "## 3. Who uses 3 nm (thousand wafers)", "", "| Item | 2026 | 2027 | 2028 |", "|---|---|---|---|"]
    L.append("| Capacity | %s | %s | %s |" % tuple(n3[y]["capacity_k"] for y in YEARS))
    L.append("| AI wafers started in the year (share of node) | %s (%s%%) | %s (%s%%) | %s (%s%%) |" % tuple(
        x for y in YEARS for x in (n3[y]["ai_k_calendar_year"], n3[y]["ai_share_of_node_pct"])))
    L.append("| Smartphones | %s (%s%%) | in the next row | in the next row |"
             % (n3["2026"]["smartphones_k"], n3["2026"]["smartphones_share_pct"]))
    L.append("| PCs and other (2026); phones, PCs and other (2027, 2028) | %s (%s%%) | %s (%s%%) | %s (%s%%) |" % (
        n3["2026"]["pc_and_other_k"], n3["2026"]["pc_and_other_share_pct"],
        n3["2027"]["phones_pc_and_other_k"], n3["2027"]["phones_pc_and_other_share_pct"],
        n3["2028"]["phones_pc_and_other_k"], n3["2028"]["phones_pc_and_other_share_pct"]))
    L.append("| AI wafers that feed the year's shipments | %s | %s | %s |"
             % tuple(n3[y]["ai_k_for_the_years_shipments"] for y in YEARS))
    L += ["", "Wafers that the year's AI chips need, as counted (share of the node; share of the AI need):", "",
          "| Vendor | 2026 | 2027 |", "|---|---|---|"]
    for v in VENDORS:
        L.append("| %s | %s (%s%%; %s%%) | %s (%s%%; %s%%) |" % (
            v, n3["2026"]["need_by_vendor_k"][v], n3["2026"]["need_share_of_node_pct"][v],
            n3["2026"]["need_share_of_ai_need_pct"][v], n3["2027"]["need_by_vendor_k"][v],
            n3["2027"]["need_share_of_node_pct"][v], n3["2027"]["need_share_of_ai_need_pct"][v]))
    L.append("| Total | %s (%s%%) | %s (%s%%) |" % (
        n3["2026"]["need_total_k"], n3["2026"]["need_total_share_of_node_pct"],
        n3["2027"]["need_total_k"], n3["2027"]["need_total_share_of_node_pct"]))
    L.append("| Need over the AI wafers that feed the year | %s | %s |" % (
        n3["2026"]["need_over_ai_wafers_for_the_years_shipments"],
        n3["2027"]["need_over_ai_wafers_for_the_years_shipments"]))
    L.append("| Nvidia at the die-level conversion | %s (%s%%; %s%%) | %s (%s%%; %s%%) |" % (
        n3["2026"]["nvidia_need_at_die_level_k"], n3["2026"]["nvidia_share_of_node_at_die_level_pct"],
        n3["2026"]["nvidia_share_of_ai_need_at_die_level_pct"],
        n3["2027"]["nvidia_need_at_die_level_k"], n3["2027"]["nvidia_share_of_node_at_die_level_pct"],
        n3["2027"]["nvidia_share_of_ai_need_at_die_level_pct"]))
    L.append("| Total with Nvidia at die level, over the AI wafers | %s | %s |" % (
        n3["2026"]["need_at_die_level_over_ai_wafers"], n3["2027"]["need_at_die_level_over_ai_wafers"]))
    L += ["", "The 2027 total is the sum of the vendors' P50s; the logic model's P50 of the total is %s. The "
          "model's own ratio for 2027 is supply over need = %s: it adds the dies banked in 2026 to supply, and "
          "the 2026 calibration and the yield gain to need." % (
              n3["2027"]["logic_model_need_total_k_p50"], n3["2027"]["logic_model_supply_over_need_p50"]), "",
          "By wafers started in calendar 2026 (E): Nvidia %s-%sk (%s%%-%s%% of the node); all AI vendors %s-%sk, "
          "against %sk AI wafers started in the model." % (
              st26["Nvidia"]["k_wafers_low_high"][0], st26["Nvidia"]["k_wafers_low_high"][1],
              st26["Nvidia"]["share_of_node_pct_low_high"][0], st26["Nvidia"]["share_of_node_pct_low_high"][1],
              st26["all AI vendors"]["k_wafers_low_high"][0], st26["all AI vendors"]["k_wafers_low_high"][1],
              st26["ai_wafers_started_in_2026_k_p50"]), "",
          "The same wafers by design house (share of the node; share of the AI need):", "",
          "| Design house | 2026 | 2027 |", "|---|---|---|"]
    for k in houses["2027"]["k_wafers"]:
        L.append("| %s | %s (%s%%; %s%%) | %s (%s%%; %s%%) |" % (
            k if k != "Broadcom" else "Broadcom (Google's TPUs, Meta, OpenAI, other XPUs)",
            houses["2026"]["k_wafers"][k], houses["2026"]["share_of_node_pct"][k],
            houses["2026"]["share_of_ai_need_pct"][k], houses["2027"]["k_wafers"][k],
            houses["2027"]["share_of_node_pct"][k], houses["2027"]["share_of_ai_need_pct"][k]))
    L += ["", "## 4. Who uses 2 nm (thousand wafers)", "", "| Item | 2026 | 2027 | 2028 |", "|---|---|---|---|"]
    L.append("| Capacity | %s | %s | %s |" % tuple(n2[y]["capacity_k"] for y in YEARS))
    L.append("| Apple | %s (%s%%) [Fs] | %s (%s%%; %s-%s%%) [E] | %s (%s%%; %s-%s%%) [E] |" % (
        n2["2026"]["apple_k"], n2["2026"]["apple_share_pct"],
        n2["2027"]["apple_k"], n2["2027"]["apple_share_pct"], n2["2027"]["apple_share_pct_low_high"][0],
        n2["2027"]["apple_share_pct_low_high"][1],
        n2["2028"]["apple_k"], n2["2028"]["apple_share_pct"], n2["2028"]["apple_share_pct_low_high"][0],
        n2["2028"]["apple_share_pct_low_high"][1]))
    L.append("| AI accelerators, wafers for the year's shipments | %s (%s%%) | %s (%s%%) | %s (%s%%) |" % tuple(
        x for y in YEARS for x in (n2[y]["ai_k_for_the_years_shipments"], n2[y]["ai_share_pct"])))
    L.append("| of which Nvidia | 0 | 0 | not split; its 2028 GPU is reported on the A16 node |")
    L.append("| of which AMD; Amazon | %s; %s | %s; %s | not split |" % (
        n2["2026"].get("ai_need_by_vendor_k", {}).get("AMD", 0),
        n2["2026"].get("ai_need_by_vendor_k", {}).get("Amazon", 0),
        n2["2027"]["ai_need_by_vendor_k"].get("AMD", 0), n2["2027"]["ai_need_by_vendor_k"].get("Amazon", 0)))
    L.append("| Other phone chips, PC chips and server CPUs | %s%% | %s%% | %s%% |"
             % tuple(n2[y]["other_phones_pc_cpu_share_pct"] for y in YEARS))
    L.append("| Apple's share if every Apple wafer were on 2 nm (ceiling) | %s%% | %s%% | %s%% |"
             % tuple(n2[y]["apple_ceiling_share_pct"] for y in YEARS))
    L += ["", "## 5. Who uses 5/4 nm (thousand wafers)", "", "| Item | 2026 | 2027 | 2028 |", "|---|---|---|---|"]
    L.append("| Output (mode) [E] | %s | %s | %s |" % tuple(n5[y]["capacity_k_mode"] for y in YEARS))
    L.append("| Nvidia as counted (share) | %s (%s%%) | %s (%s%%) | %s (%s%%) |" % (
        n5["2026"]["ai_by_vendor_k_as_counted"]["Nvidia"], n5["2026"]["ai_share_by_vendor_pct_as_counted"]["Nvidia"],
        n5["2027"]["nvidia_k_as_counted"], n5["2027"]["nvidia_share_pct_as_counted"],
        n5["2028"]["nvidia_k_as_counted"], n5["2028"]["nvidia_share_pct_as_counted"]))
    L.append("| Nvidia at die level (share) | %s (%s%%) | %s (%s%%) | %s (%s%%) |" % (
        n5["2026"]["nvidia_k_at_die_level"], n5["2026"]["nvidia_share_pct_at_die_level"],
        n5["2027"]["nvidia_k_at_die_level"], n5["2027"]["nvidia_share_pct_at_die_level"],
        n5["2028"]["nvidia_k_at_die_level"], n5["2028"]["nvidia_share_pct_at_die_level"]))
    for v in ("Google", "Amazon", "AMD"):
        L.append("| %s, older parts | %s (%s%%) | - | - |" % (
            v + (" (Broadcom)" if v == "Google" else ""), n5["2026"]["ai_by_vendor_k_as_counted"].get(v, 0),
            n5["2026"]["ai_share_by_vendor_pct_as_counted"].get(v, 0)))
    L.append("| AI total as counted | %s (%s%%) | | |" % (n5["2026"]["ai_total_k_as_counted"],
                                                         n5["2026"]["ai_total_share_pct_as_counted"]))
    L += ["", "## 6. 2028: wafers by vendor (E)", "",
          "Plan GW / (the vendor's 2027 facility kW per wafer x %s). 3 nm and 2 nm together." % kwg, "",
          "| Vendor | kW per wafer, 2027 | Wafers for the 2028 plan, k | Share of the AI need, Nvidia's low plan "
          "| Share, Nvidia's high plan |", "|---|---|---|---|---|"]
    for v in VENDORS:
        L.append("| %s | %s | %s | %s%% | %s%% |" % (
            v, y28["kw_per_wafer_2027"][v], rng(y28["by_vendor"][v]["wafers_3nm_2nm_k_low_high"]),
            y28["by_vendor"][v]["share_of_ai_need_pct_low_high_plan"][0],
            y28["by_vendor"][v]["share_of_ai_need_pct_low_high_plan"][1]))
    L.append("| Total need | | %s-%s | | |" % tuple(y28["need_total_k_low_high"]))
    L.append("| AI wafers in the model | | %s | supply over need %s | %s |" % (
        lmh(ai28), y28["supply_over_need_low_high_plan"][0], y28["supply_over_need_low_high_plan"][1]))
    L += ["", "The A16 node (the 2 nm family with backside power) is inside the 2 nm numbers of 2028."]
    L += ["", "## 7. Chips and power by vendor", "",
          "| Vendor | 2026 packages, M | kW | facility GW | 2027 packages, M | kW | facility GW | 2028 packages, M "
          "| kW | facility GW |", "|---|---|---|---|---|---|---|---|---|---|"]
    for v in VENDORS:
        a, b, c = chips["2026"]["by_vendor"][v], chips["2027"]["by_vendor"][v], chips["2028"]["by_vendor"][v]
        L.append("| %s | %s | %s | %s | %s | %s | %s | %s | %s | %s |" % (
            v, a["packages_m"], a["kw_per_package"], a["facility_gw"], b["packages_m"], b["kw_per_package"],
            b["facility_gw"], rng(c["packages_m_low_high"]), c["kw_per_package"], rng(c["facility_gw_low_high"])))
    L.append("| Total | %s | | %s | %s | | %s | %s-%s | | %s-%s |" % (
        chips["2026"]["total"]["packages_m"], chips["2026"]["total"]["facility_gw"],
        lmh(chips["2027"]["total"]["packages_m_p10_p50_p90"]), lmh(chips["2027"]["total"]["facility_gw_p10_p50_p90"]),
        chips["2028"]["total"]["packages_m_low_high"][0], chips["2028"]["total"]["packages_m_low_high"][1],
        chips["2028"]["total"]["facility_gw_low_high"][0], chips["2028"]["total"]["facility_gw_low_high"][1]))
    L += ["", "kW = chip power a package. Facility GW = chip GW x %s. 2026 = counted; 2027 = plans; 2028 = "
          "forecasts." % mult, "",
          "## 8. From wafers to power (facility GW)", "", "| Item | 2026 | 2027 | 2028 |", "|---|---|---|---|"]
    L.append("| Chips counted (2026) or wanted (2027, 2028), world | %s | %s | %s-%s |" % (
        summary["2026"]["chips_wanted_facility_gw"], lmh(plan27),
        summary["2028"]["chips_wanted_facility_gw_low_high"][0],
        summary["2028"]["chips_wanted_facility_gw_low_high"][1]))
    L.append("| What the wafers allow, as counted | no limit (wafers %s times the need) | %s | %s |" % (
        cal["k_implied_sa_share_p10_p50_p90"][1], lmh(summary["2027"]["wafer_limit_as_counted_gw_p10_p50_p90"]),
        lmh(summary["2028"]["wafer_limit_as_counted_gw_p10_p50_p90"])))
    L.append("| What the wafers allow, Nvidia's main 2027 GPU at die level | | %s | %s |" % (
        lmh(summary["2027"]["wafer_limit_main_gpu_at_die_level_gw_p10_p50_p90"]),
        lmh(summary["2028"]["wafer_limit_main_gpu_at_die_level_gw_p10_p50_p90"])))
    L.append("| Packages the wafers allow, as counted, M | | %s | %s-%s |" % (
        summary["2027"]["packages_the_wafers_allow_m_as_counted"],
        summary["2028"]["packages_the_wafers_allow_m_as_counted_low_high_plan"][0],
        summary["2028"]["packages_the_wafers_allow_m_as_counted_low_high_plan"][1]))
    L.append("| What the model ships, world | %s | %s | %s |" % tuple(
        lmh(summary[y]["model_ships_world_gw_p10_p50_p90"]) for y in YEARS))
    L.append("| What the model ships to US sites | %s | %s | %s |" % tuple(
        lmh(summary[y]["model_ships_us_gw_p10_p50_p90"]) for y in YEARS))
    L.append("| US power switched on in the year | %s | %s | %s |" % tuple(
        lmh(summary[y]["us_power_switched_on_gw_p10_p50_p90"]) for y in YEARS))
    L += ["", "## 9. Cross-checks", "",
          "Nvidia's payments to TSMC in 2025: $%sB [Fs]. Less packaging ($%sB, %s-%s) and other wafers ($%sB, "
          "%s-%s) [E], $%sB (%s-%s) is left for AI wafers. At $%sk to $%sk a wafer (Morgan Stanley's 2025 "
          "figures) that buys %sk wafers (%s-%s). Morgan Stanley projected %sk. The chips that the tracker "
          "counted in 2025 need %sk at the die-level conversion; the payment would then be $%sk a wafer." % (
              paid, pay["packaging_part_busd_low_mode_high"][1], pay["packaging_part_busd_low_mode_high"][0],
              pay["packaging_part_busd_low_mode_high"][2], ot[1], ot[0], ot[2],
              pay["left_for_ai_wafers_busd_low_mode_high"][1], pay["left_for_ai_wafers_busd_low_mode_high"][0],
              pay["left_for_ai_wafers_busd_low_mode_high"][2], pay["price_per_ai_wafer_kusd_average_and_b200"][0],
              pay["price_per_ai_wafer_kusd_average_and_b200"][1],
              pay["ai_wafers_the_payment_buys_k_low_mode_high"][1],
              pay["ai_wafers_the_payment_buys_k_low_mode_high"][0],
              pay["ai_wafers_the_payment_buys_k_low_mode_high"][2], ms["nvidia_k_wafers"],
              pay["wafers_the_counted_chips_need_at_die_level_k"],
              pay["price_a_wafer_if_only_the_die_level_wafers_were_bought_kusd"]), "",
          "Packaging (CoWoS) wafers by customer, Morgan Stanley through trade press [Fs], against our model:", "",
          "| Customer | 2026 MS | 2026 ours | 2027 MS | 2027 ours (P50) |", "|---|---|---|---|---|"]
    L.append("| Nvidia | %sk (%s%%) | %sk | %sk (%s%%) | %sk |" % (
        cow["2026"]["nvidia_k"], cow["2026"]["nvidia_share_pct"], cow["2026"]["ours_k"]["Nvidia"],
        cow["2027"]["nvidia_k"], cow["2027"]["nvidia_share_pct"], cow["2027"]["ours_k_p50"]["Nvidia"]))
    L.append("| AMD (MS counts server CPUs too) | %sk (%s%%) | %sk | %sk (%s%%) | %sk |" % (
        cow["2026"]["amd_k"], cow["2026"]["amd_share_pct"], cow["2026"]["ours_k"]["AMD"],
        cow["2027"]["amd_k"], cow["2027"]["amd_share_pct"], cow["2027"]["ours_k_p50"]["AMD"]))
    L.append("| Broadcom (ours for 2027: Google only) | %sk (%s%%) | %sk | %sk (%s%%) | %sk |" % (
        cow["2026"]["broadcom_k"], cow["2026"]["broadcom_share_pct"], cow["2026"]["ours_k"]["Broadcom"],
        cow["2027"]["broadcom_k"], cow["2027"]["broadcom_share_pct"], cow["2027"]["ours_k_p50"]["Google"]))
    L.append("| Total | %sk | | %sk | |" % (cow["2026"]["total_k"], cow["2027"]["total_k"]))
    L += ["", "Morgan Stanley's packaging wafers for Nvidia in 2027 are %s times the wafers that our Nvidia plan "
          "needs." % cow["2027"]["nvidia_ms_over_ours"], "",
          "## 10. Other fabs", "", "| Fab | AI use | Capacity | Timing | In the US buyers' fleet, 2026-2028 |",
          "|---|---|---|---|---|"]
    for f in inp["other_fabs"]:
        L.append("| %s | %s | %s | %s | %s |" % (f["fab"], f["ai_use"], f["capacity"], f["timing"],
                                                 f["in_us_buyer_fleet_2026_2028"]))
    L.append("")
    L = [re.sub(r"(?<![\d.])(\d+)\.0(?!\d)", r"\1", ln) for ln in L]      # whole numbers without a trailing .0
    text = "\n".join(L)
    assert all(ord(c) < 128 for c in text)
    open(os.path.join(out_dir, "node_allocation.md"), "w").write(text)
    print(text)


if __name__ == "__main__":
    main()
