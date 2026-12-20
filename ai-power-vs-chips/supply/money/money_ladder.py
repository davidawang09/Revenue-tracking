"""WP62 (2026-12-19): the money tests together, beside the power shocks.

Question: WP58-WP61 each tested one part of our 2027-2028 money (GPU rents and the neoclouds, cloud bookings, the labs'
ability to pay, the big cloud buyers' cash flow). Each test alone moved the call by a few points. The risks behind them are
linked: weak AI returns would show up in all four at once. How far does our money fall if they come together, what does
that do to the chance that chips are the limit in 2027 and 2028 (base model and reconciled view), and how does that compare
with the named power shocks (WP34-WP42)? And how much would the money have to move, by itself, to flip each year?

Method ([E]; every unit is an earlier output, named in the inputs):
1) Units: the median case of each money test as a money factor on our chip path by year (the factor each test used), so
   each single reproduces its own test. Upside: cloud bookings back at the 12-month pace (WP59).
2) Combinations, buyer by buyer (medians): the labs' cut (WP60) is spread over their hosts by purchases; at Alphabet,
   Amazon, Microsoft and Meta the cut is the larger of the labs' cut there and the free-cash-flow cut (WP61) plus the
   labs' unpaid bill at that host; at Oracle the larger of the labs' cut and the guided-pace cut plus the unpaid bill; at
   the neoclouds the larger of the labs' cut and the P10 neocloud cut (WP58). The rule is in the inputs (combo_rule).
3) Each case runs through the chip inputs (model/chip_inputs_v4.py) and the gap model (model/gap_model_v4.py) on their
   own draws (common random numbers) under the five power paths of the reconciliation. The case replaces our chip path;
   the 'low', money x 1.3 and physical-ceiling chip paths keep their stored values (recon/out/recon.json), and the
   reconciled weights are kept. The script asserts that the base runs reproduce the saved base and the stored worlds.
4) Room: the money factor on our chip path, 2027 alone or 2028 alone, at which the reconciled chance that chips are the
   limit crosses one half (bisection); the base model's flips are searched the same way.
5) The power ladder (supply/screen/out/shocks.json) and WP57's money-ample side are read as stored, for the two-sided view.
Nothing is written to the model's results.

Usage: python3 -I supply/money/money_ladder.py supply/money/inputs/money_ladder_inputs.json supply/money/out
(run from ai-power-vs-chips/; about 2 minutes). Writes money_ladder.json and money_ladder.md.
"""
import json
import os
import sys
from decimal import Decimal, ROUND_HALF_UP

import numpy as np
import os as _os, sys as _sys  # noqa: E401  WP109: one rounding rule for every script
_sys.path.insert(0, _os.path.join(_os.path.dirname(_os.path.abspath(__file__)), "..", "..", "lib"))
from hround import hround, hq, hset  # noqa: E402  (lib/hround.py: round half-up on a tie, as the doc does)

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
FWD = ("2027", "2028")
P_HIGH = None          # set from the inputs (room.f_high) in main()


def rh(x, nd=2):
    q = Decimal(1).scaleb(-nd)
    return float(hq(Decimal(repr(float(x))), q))


def pc(x):
    """A share as a whole percent, rounded half up. A share on a rounding edge (x.5% as stored) shows one decimal,
    so it does not read one point high (WP108, as WP105 in the report)."""
    d = Decimal(repr(float(x))) * 100
    if abs(d) % 1 == Decimal("0.5"):
        return "%s%%" % hq(d, Decimal("0.1"))
    return "%d%%" % int(hq(d, Decimal(1)))


def f1(x):
    """One decimal, rounded half up once (WP108: from the six-decimal twins, not from the two-decimal stores)."""
    return str(hq(Decimal(repr(float(x))), Decimal("0.1")))


def J(rel):
    return json.load(open(os.path.join(ROOT, rel)))


def dig(d, path):
    for k in path:
        d = d[k]
    return d


def exec_head(path, mark, ns):
    src = open(path, encoding="utf-8").read()
    assert src.count(mark) == 1, (path, mark)
    i = src.index(mark)
    exec(compile(src[:i], path, "exec"), ns)
    return ns


def main(inp_path, out_dir):
    P = json.load(open(inp_path))
    MB = J("supply/money/out/money_balance.json")
    FC = J("supply/money/out/funding_check.json")
    LP = J("supply/money/out/lab_payer_check.json")
    SH = J("supply/screen/out/shocks.json")
    RC = J("recon/out/recon.json")
    ML = J("chain/out/chain.json")["step8_tokens"]["money_link"]["by_year"]
    by = MB["money_gw_by_buyer_p50"]
    tot = {y: sum(by[y].values()) for y in FWD}

    # ---- 1) units: each test's median case as money factors on our chip path ----
    units = {}
    for uid, u in P["units"].items():
        case = dig(J(u["source"]), u["path"])
        if "cut_gw" in case:                    # WP60 and WP61 cases give the cut itself (kept as published)
            f = {y: 1.0 - float(case["cut_gw"][y]) / tot[y] for y in FWD}
        elif "money_factor" in case:
            f = {y: float(case["money_factor"][y]) for y in FWD}
        else:                                   # WP59 cases move 2028 only
            f = {"2027": 1.0, "2028": float(case["money_factor_2028"])}
        src_p = {y: case[y]["p_chips_bind"] for y in FWD if y in case}
        units[uid] = {"name": u["name"], "test": u["test"], "source": u["source"], "label": u["label"], "side": u.get("side", "down"),
                      "f": f, "cut_gw": {y: (1.0 - f[y]) * tot[y] for y in FWD}, "source_p_chips_bind": src_p}

    # ---- 2) combinations, buyer by buyer (medians) ----
    lab_cut = {}                                 # (lab, year) -> GW, scaled to WP60's two-lab median
    for y in FWD:
        both = LP["both_labs"]["money_cut_gw_p10_p50_p90"][y][1]
        raw = {L: d["money_cut_gw_p10_p50_p90"][y][1] for L, d in LP["labs"].items()}
        s = sum(raw.values())
        for L in raw:
            lab_cut[(L, y)] = raw[L] * both / s if s > 0 else 0.0
    labs_at = {y: {} for y in FWD}               # host -> GW of the labs' cut
    unpaid_b = {y: {} for y in FWD}              # host -> $B of the labs' unpaid bill
    for y in FWD:
        for L, d in LP["labs"].items():
            hosts = d["purchases_gw_p50_by_host"][y]
            th = sum(hosts.values())
            sh = d["bill_b_p10_p50_p90"][y][1] * max(0.0, 1.0 - d["coverage_scaled_p10_p50_p90"][y][1])
            for h, g in hosts.items():
                b = P["hosts_map"][h]
                labs_at[y][b] = labs_at[y].get(b, 0.0) + lab_cut[(L, y)] * g / th
                unpaid_b[y][b] = unpaid_b[y].get(b, 0.0) + sh * g / th
    for y in FWD:                                # the spread keeps WP60's total
        assert abs(sum(labs_at[y].values()) - LP["both_labs"]["money_cut_gw_p10_p50_p90"][y][1]) < 1e-9
    CO = list(FC["companies"])
    ccap = {(c, y): FC["companies"][c]["cash_capex_b_p50"][y] for c in CO for y in FWD}
    fcf_by = FC["cuts"]["fcf_zero_2027_2028"]["by_company_gw_p50"]   # the 2028 values equal the 2028-only case's
    gpu = J(P["units"]["neo_p10"]["source"])
    neo_cut = {y: units["neo_p10"]["cut_gw"][y] for y in FWD}
    assert abs(gpu["money_cases"]["neocloud_share_of_money_gw_p50"]["2028"] * tot["2028"] - by["2028"]["Neoclouds"]) < 0.05
    oracle_plan = {y: units["oracle_plan"]["cut_gw"][y] for y in FWD}

    def hit_gw(c, y):
        return by[y][c] * unpaid_b[y].get(c, 0.0) / ccap[(c, y)]

    combos = {}
    for cid, cz in P["combos"].items():
        rows = {}
        for y in FWD:
            r = {}
            for b in by[y]:
                labs_b = labs_at[y].get(b, 0.0)
                if b in P["ig4"]:
                    fz = fcf_by[b][y] if y in cz["fcf_years"] else 0.0
                    r[b] = max(labs_b, fz + (hit_gw(b, y) if fz > 0 else 0.0))
                elif b == "Oracle":
                    r[b] = max(labs_b, oracle_plan[y] + hit_gw(b, y))
                elif b == "Neoclouds":
                    r[b] = max(labs_b, neo_cut[y])
                else:
                    r[b] = labs_b
            rows[y] = r
        cut = {y: sum(rows[y].values()) for y in FWD}
        add = {y: sum(units[u]["cut_gw"][y] for u in cz["units"]) for y in FWD}
        combos[cid] = {"name": cz["name"], "units": cz["units"], "by_buyer_gw": rows, "cut_gw": cut, "sum_of_units_gw": add,
                       "f": {y: 1.0 - cut[y] / tot[y] for y in FWD}}

    # ---- 3) the model: chip inputs and gap model heads, five power paths ----
    old_argv = sys.argv
    sys.argv = ["chip_inputs_v4.py", os.path.join(ROOT, "supply/accelerators/out/plan_2027.json"),
                os.path.join(ROOT, "supply/hbm/out/hbm_balance.json"), os.path.join(ROOT, "model/inputs/chip_inputs_v4.json"),
                os.path.join(ROOT, "model/results/_never_written.json")]
    try:
        C = exec_head(os.path.join(ROOT, "model/chip_inputs_v4.py"), 'with open(out_path, "w") as f:',
                      {"__file__": os.path.join(ROOT, "model/chip_inputs_v4.py"), "__name__": "chip_inputs_head"})
    finally:
        sys.argv = old_argv
    CIR = J("model/results/chip_inputs_v4.json")
    assert C["triple"](C["chip27"]) == CIR["chip27"] and C["triple"](C["chip28"]) == CIR["chip28"]
    G = exec_head(os.path.join(ROOT, "model/gap_model_v4.py"), "RECON_GRID = None",
                  {"__file__": os.path.join(ROOT, "model/gap_model_v4.py"), "__name__": "gap_model_head"})
    ref = J("model/results/gap_results_v4.json")["base"]
    for a, b in zip(G["out"]["base"], ref):
        for k in ("chip_us", "power_ai", "gap", "p_chips_bind", "idle_power_end"):
            assert a[k] == b[k], (a["year"], k, a[k], b[k])
    years = G["YEARS"]
    t27, t28 = years.index(2027), years.index(2028)
    sap = G["scen"]["sa_like_power"]
    PW = {"sa_like": dict(grid=sap["grid"], btm_np=sap["btm_np"]), "ours": {}, "gov_pace": dict(grid=G["GOV_GRID"]),
          "pace_25gw": dict(power_mult=G["RECON_PM"]["recon_power_25gw_pace"]),
          "pace_17gw": dict(power_mult=G["RECON_PM"]["recon_power_17gw_pace"])}
    RW, MX = RC["blends"]["reconciled"]["weights"], RC["p_chips_bind_by_world"]
    assert set(PW) == set(RW["power"]), (set(PW), set(RW["power"]))
    # WP111: the reconciled view weights six-decimal run shares (the gap model's raw6 copies), then rounds once
    _GC = J("model/results/gap_results_v4.json")["recon_grid"]["cells"]
    MX6 = {y: {p: {c: _GC[p][c][years.index(int(y))]["raw6"]["p_chips_bind"] for c in _GC[p]} for p in _GC} for y in FWD}

    def six(x):
        return hset(float(G["raw"](x)), 6)

    def chips(f27, f28):
        c27 = np.minimum.reduce([C["purchases"], C["hbm_cap"], C["cowos_cap"], C["sub_cap"], C["logic_cap"], C["money27"] * f27])
        c28 = np.minimum(C["cap28"], C["money28"] * f28)
        return C["triple"](c27), C["triple"](c28)

    cache = {}

    def run(f27, f28, worlds=tuple(PW)):
        key = (hround(f27, 10), hround(f28, 10))
        res = cache.setdefault(key, {})
        tr27, tr28 = chips(f27, f28)
        for p in worlds:
            if p not in res:
                rows = G["summarize"](G["simulate"](G["variant"](**PW[p], chip27=tuple(tr27), chip28=tuple(tr28))))
                res[p] = {"2027": rows[t27], "2028": rows[t28]}
        res["_chips"] = {"chip27_p50_p10_p90": tr27, "chip28_p50_p10_p90": tr28}
        return res

    def recon(res, y):
        tot_p = 0.0
        for p, wp in RW["power"].items():
            cell = MX6[y][p]
            tot_p += wp * (RW["chips"]["low"] * cell["low"] + RW["chips"]["ours"] * six(res[p][y]["p_chips_bind"])
                           + RW["chips"]["money_x1_3"] * cell["money_x1_3"] + RW["chips"]["at_capacity"] * cell["at_capacity"])
        return tot_p

    base = run(1.0, 1.0)
    for y in FWD:                                 # the stored worlds come back exactly
        for p in PW:
            assert base[p][y]["p_chips_bind"] == MX[y][p]["ours"], (y, p, base[p][y]["p_chips_bind"], MX[y][p]["ours"])
        assert base["ours"][y]["p_chips_bind"] == ref[years.index(int(y))]["p_chips_bind"]
    rec0 = {y: recon(base, y) for y in FWD}
    assert abs(rec0["2027"] - ML["2027"]["p_chips_limit_reconciled"]) < 0.002 and abs(rec0["2028"] - ML["2028"]["p_chips_limit_reconciled"]) < 0.002

    def describe(f27, f28):
        res = run(f27, f28)
        d = {"money_factor": {"2027": rh(f27, 4), "2028": rh(f28, 4)}}
        d.update(res["_chips"])
        for y in FWD:
            o, b0 = res["ours"][y], base["ours"][y]
            d[y] = {"chip_us": o["chip_us"], "p_chips_bind": o["p_chips_bind"], "idle_power_end": o["idle_power_end"],
                    "reconciled": rh(recon(res, y), 4), "by_power_path": {p: res[p][y]["p_chips_bind"] for p in PW}}
            d[y + "_delta"] = {"chip_us_p50": rh(o["chip_us"][1] - b0["chip_us"][1], 1),
                               "p_chips_bind_pts": rh(100 * (o["p_chips_bind"] - b0["p_chips_bind"]), 1),
                               "reconciled_pts": rh(100 * (recon(res, y) - rec0[y]), 1),
                               "idle_power_end_p50": rh(o["idle_power_end"][1] - b0["idle_power_end"][1], 1)}
        return d

    singles = {}
    for uid, u in units.items():
        d = describe(u["f"]["2027"], u["f"]["2028"])
        for y, sp in u["source_p_chips_bind"].items():   # each single reproduces its own test
            assert abs(d[y]["p_chips_bind"] - sp) <= 0.002, (uid, y, d[y]["p_chips_bind"], sp)
        singles[uid] = {"name": u["name"], "test": u["test"], "side": u["side"], "label": u["label"],
                        "cut_gw": {y: rh(u["cut_gw"][y], 2) for y in FWD},
                        "cut_gw_6dp": {y: rh(u["cut_gw"][y], 6) for y in FWD}, **d}   # WP108: display twin
    combo_out = {}
    for cid, cz in combos.items():
        d = describe(cz["f"]["2027"], cz["f"]["2028"])
        combo_out[cid] = {"name": cz["name"], "units": cz["units"], "cut_gw": {y: rh(cz["cut_gw"][y], 2) for y in FWD},
                          "cut_gw_6dp": {y: rh(cz["cut_gw"][y], 6) for y in FWD},             # WP108: display twin
                          "sum_of_units_gw_6dp": {y: rh(cz["sum_of_units_gw"][y], 6) for y in FWD},
                          "share_of_money": {y: rh(cz["cut_gw"][y] / tot[y], 3) for y in FWD},
                          "sum_of_units_gw": {y: rh(cz["sum_of_units_gw"][y], 2) for y in FWD},
                          "by_buyer_gw": {y: {b: rh(v, 2) for b, v in cz["by_buyer_gw"][y].items() if v > 0.005} for y in FWD}, **d}

    # ---- 4) room: the money move that flips each year by itself ----
    R = P["room"]
    global P_HIGH
    P_HIGH = float(R["f_high"])

    def bisect(fn, lo, hi, target, rising):
        """fn rising (or falling) in f; returns f where fn crosses target, or None if not inside [lo, hi]."""
        flo, fhi = fn(lo), fn(hi)
        if not (min(flo, fhi) <= target <= max(flo, fhi)):
            return None, flo, fhi
        for _ in range(int(R["iterations"])):
            mid = 0.5 * (lo + hi)
            v = fn(mid)
            if (v < target) == rising:
                lo = mid
            else:
                hi = mid
        return 0.5 * (lo + hi), flo, fhi

    room = {}
    f, a, b = bisect(lambda f: recon(run(f, 1.0), "2027"), R["f_low"], 1.0, R["target"], rising=False)
    room["reconciled_2027_to_chips"] = {"money_factor_2027": None if f is None else rh(f, 4)}
    if f is not None:
        d = describe(f, 1.0)
        room["reconciled_2027_to_chips"].update({"money_change_gw": rh((f - 1.0) * tot["2027"], 2),
                                                 "money_change_gw_6dp": rh((f - 1.0) * tot["2027"], 6),
                                                 "us_chips_change_gw": d["2027_delta"]["chip_us_p50"],
                                                 "base_p_chips_bind": d["2027"]["p_chips_bind"]})
    f, a, b = bisect(lambda f: recon(run(1.0, f), "2028"), 1.0, R["f_high"], R["target"], rising=False)
    room["reconciled_2028_to_power"] = {"money_factor_2028": None if f is None else rh(f, 4), "at_f_high": rh(b, 4)}
    if f is not None:
        d = describe(1.0, f)
        room["reconciled_2028_to_power"].update({"money_change_gw": rh((f - 1.0) * tot["2028"], 2),
                                                 "money_change_gw_6dp": rh((f - 1.0) * tot["2028"], 6),
                                                 "us_chips_change_gw": d["2028_delta"]["chip_us_p50"],
                                                 "base_p_chips_bind": d["2028"]["p_chips_bind"]})
    for y, key in (("2027", "base_2027_to_power"), ("2028", "base_2028_to_power")):
        fn = (lambda f: run(f, 1.0, ("ours",))["ours"]["2027"]["p_chips_bind"]) if y == "2027" else \
             (lambda f: run(1.0, f, ("ours",))["ours"]["2028"]["p_chips_bind"])
        f, a, b = bisect(fn, 1.0, R["f_high"], R["target"], rising=False)
        room[key] = {"money_factor": None if f is None else rh(f, 4), "p_chips_bind_at_f_high": rh(b, 3)}
        if f is not None:
            room[key]["money_change_gw"] = rh((f - 1.0) * tot[y], 2)

    # ---- 5) the power ladder and the money-ample side, as stored ----
    power = []
    for c in SH["cases"]:
        if c["id"] == "base":
            continue
        power.append({"id": c["id"], "name": c["name"], "label": c["label"],
                      "cut_gw": {y: c[y]["cut_gw"] for y in FWD}, "reconciled": {y: c[y]["reconciled"] for y in FWD},
                      "base_p": {y: c[y]["base_p"] for y in FWD}})
    for c in SH.get("texas_2028", []):
        power.append({"id": c["id"], "name": c["name"], "label": c["label"], "cut_gw": {"2028": c["2028"]["cut_gw"]},
                      "reconciled": {"2028": c["2028"]["reconciled"]}, "base_p": {"2028": c["2028"]["base_p"]}})
    ample = {y: {"money_caps_side": ML[y]["p_chips_limit_money_caps_chips"], "money_ample_side": ML[y]["p_chips_limit_money_ample"]}
             for y in FWD}

    out = {
        "_about": P["_about"],
        "inputs": os.path.relpath(os.path.abspath(inp_path), ROOT),
        "money_gw_p50_all_buyers": {y: rh(tot[y], 2) for y in FWD},
        "base": {y: {"chip_us": base["ours"][y]["chip_us"], "p_chips_bind": base["ours"][y]["p_chips_bind"],
                     "reconciled": rh(rec0[y], 4), "idle_power_end": base["ours"][y]["idle_power_end"],
                     "by_power_path": {p: base[p][y]["p_chips_bind"] for p in PW}} for y in FWD},
        "weights": RW,
        "combo_rule": P["combo_rule"],
        "labs_unpaid_bill_by_host_b": {y: {b: rh(v, 1) for b, v in unpaid_b[y].items() if v > 0.05} for y in FWD},
        "labs_cut_by_host_gw": {y: {b: rh(v, 2) for b, v in labs_at[y].items() if v > 0.005} for y in FWD},
        "singles": singles,
        "combos": combo_out,
        "room": {"basis": R["basis"], **room},
        "power_ladder": {"source": P["power_ladder"]["source"], "basis": P["power_ladder"]["basis"],
                         "base_reconciled": {y: SH["stored_chances"][y]["reconciled"] for y in FWD}, "cases": power},
        "money_ample_side": {"source": P["ample_side"]["source"], "basis": P["ample_side"]["basis"], **ample},
        "wp61_line_method_2027": {"source": "supply/money/out/funding_check.json (reconciled_2027.by_case)",
                                  "fcf_zero_2027_2028": FC["reconciled_2027"]["by_case"]["fcf_zero_2027_2028"]["p_chips_limit_reconciled"]},
    }
    out.update(texts(out))
    os.makedirs(out_dir, exist_ok=True)
    with open(os.path.join(out_dir, "money_ladder.json"), "w") as fh:
        json.dump(out, fh, indent=1)
    with open(os.path.join(out_dir, "money_ladder.md"), "w") as fh:
        fh.write(markdown(out))
    for k in ("singles", "combos"):
        for cid, c in out[k].items():
            print(k, cid, c["cut_gw"], "base", c["2027"]["p_chips_bind"], c["2028"]["p_chips_bind"],
                  "rec", c["2027"]["reconciled"], c["2028"]["reconciled"], "usd", c["2027_delta"]["chip_us_p50"], c["2028_delta"]["chip_us_p50"])
    print("room", json.dumps(out["room"]))


def texts(o):
    s, c, rm, b = o["singles"], o["combos"], o["room"], o["base"]
    d27, d28, wk = c["disappoint_2027"], c["disappoint_2028"], c["weak_no_choice"]
    r27, r28 = rm["reconciled_2027_to_chips"], rm["reconciled_2028_to_power"]
    up = s["bookings_12m"]
    tot = o["money_gw_p50_all_buyers"]
    up_gw = -up["cut_gw_6dp"]["2028"]     # WP108: shown at one decimal from the six-decimal twin
    mc27, mc28 = -r27["money_change_gw_6dp"], r28["money_change_gw_6dp"]
    allc = {**s, **c}

    def pts(v):
        return int(hq(Decimal(repr(float(v))) * 100, Decimal(1)))

    def pc1(v):
        return "%s%%" % hq(Decimal(repr(float(v))) * 100, Decimal("0.1"))
    fz = s["fcf_zero_2027_2028"]["2027"]["reconciled"]
    fz_line = o["wp61_line_method_2027"]["fcf_zero_2027_2028"]

    def shift(rec, y):
        return rec - b[y]["reconciled"]
    # each side's named shocks that cut that year (a cut in one year moves the other only through stocks and lags)
    pw27 = [shift(p["reconciled"]["2027"], "2027") for p in o["power_ladder"]["cases"] if p["cut_gw"].get("2027", 0) > 0]
    pw28 = [shift(p["reconciled"]["2028"], "2028") for p in o["power_ladder"]["cases"] if p["cut_gw"].get("2028", 0) > 0]
    down = [v for v in s.values() if v["side"] == "down"]
    m27 = [shift(v["2027"]["reconciled"], "2027") for v in down if v["cut_gw"]["2027"] > 0]
    m28 = [shift(v["2028"]["reconciled"], "2028") for v in down if v["cut_gw"]["2028"] > 0]
    cb27 = max(shift(v["2027"]["reconciled"], "2027") for v in c.values())
    cb28 = max(shift(v["2028"]["reconciled"], "2028") for v in c.values())
    reach27 = sorted([k for k, v in list(s.items()) + list(c.items()) if v["2027"]["reconciled"] >= 0.5])
    short27 = max((v["cut_gw"]["2027"], k) for k, v in list(s.items()) + list(c.items()) if v["2027"]["reconciled"] < 0.5)
    short_name = "the weak case" if short27[1] == "weak_no_choice" else s[short27[1]]["name"][0].lower() + s[short27[1]]["name"][1:]
    verdict = [
        ("[I] Together the money tests make a downside that leans both years further toward chips; they turn 2027 only with a "
         "capex choice. Without one (the labs pay only what their plans allow, Oracle builds at its guided pace, neocloud capex "
         "at its P10), our money falls %s GW in 2027 and %s GW in 2028 (%s and %s): chips are the limit in %s and %s of "
         "base runs (%s and %s now), and the reconciled chance goes from %s to %s in 2027 and from %s to %s in 2028. If "
         "Alphabet, Amazon, Microsoft and Meta also hold free cash flow at zero in 2028, 2028 money falls %s GW (%s; "
         "reconciled %s). If they start in 2027, 2027 money falls %s GW (%s) and the reconciled 2027 chance reaches %s, so "
         "2027 turns to chips."
         % (f1(wk["cut_gw_6dp"]["2027"]), f1(wk["cut_gw_6dp"]["2028"]), pc(wk["share_of_money"]["2027"]), pc(wk["share_of_money"]["2028"]),
            pc(wk["2027"]["p_chips_bind"]), pc(wk["2028"]["p_chips_bind"]), pc(b["2027"]["p_chips_bind"]), pc(b["2028"]["p_chips_bind"]),
            pc(b["2027"]["reconciled"]), pc(wk["2027"]["reconciled"]), pc(b["2028"]["reconciled"]), pc(wk["2028"]["reconciled"]),
            f1(d28["cut_gw_6dp"]["2028"]), pc(d28["share_of_money"]["2028"]), pc(d28["2028"]["reconciled"]),
            f1(d27["cut_gw_6dp"]["2027"]), pc(d27["share_of_money"]["2027"]), pc(d27["2027"]["reconciled"]))),
        ("[I] The money room. By itself, 2027 turns to chips in the reconciled view if our 2027 money falls %s GW (%s; US "
         "chips %+.1f GW). Of the named cases only the free-cash-flow choice from 2027 reaches that, alone (%s GW) or in "
         "the combined case (%s GW); the next largest 2027 cut (%s, %s GW) falls short. 2028 turns to power only if our 2028 "
         "money rises %s GW (%s; US chips %+.1f GW): the largest named upside, cloud bookings back at the 12-month pace, adds "
         "%s GW (%s of the way; reconciled %s). In the base model no money rise flips either year: at %.1f times our money, "
         "chips are still the limit in %s (2027) and %s (2028) of runs, because the physical ceilings bind."
         % (f1(mc27), pc(mc27 / tot["2027"]), r27["us_chips_change_gw"],
            f1(s["fcf_zero_2027_2028"]["cut_gw_6dp"]["2027"]), f1(d27["cut_gw_6dp"]["2027"]), short_name,
            f1(allc[short27[1]]["cut_gw_6dp"]["2027"]),
            f1(mc28), pc(mc28 / tot["2028"]), r28["us_chips_change_gw"],
            f1(up_gw), pc(up_gw / mc28), pc(up["2028"]["reconciled"]), P_HIGH,
            pc(rm["base_2027_to_power"]["p_chips_bind_at_f_high"]), pc(rm["base_2028_to_power"]["p_chips_bind_at_f_high"]))),
        ("[I] Beside the power ladder the two sides are not equal. Each named power shock lowers the reconciled chance that "
         "chips are the limit by %d to %d points in 2027 and by %d to %d points in 2028; each named money shortfall raises it "
         "by %d to %d points in 2027 and %d to %d points in 2028, and the combined money cases by up to %d and %d points. So "
         "the direction of 2027 and 2028 is a power question. Money sets how far the lean goes, and only a free-cash-flow "
         "choice from 2027 turns a year by itself."
         % (-pts(max(pw27)), -pts(min(pw27)), -pts(max(pw28)), -pts(min(pw28)), pts(min(m27)), pts(max(m27)), pts(min(m28)),
            pts(max(m28)), pts(cb27), pts(cb28))),
    ]
    reading = [
        ("[I] Q4 2026 calls (late January to early February 2027), with WP61's reading rule: a guide that holds capex near "
         "operating cash flow after dividends is the one money signal that turns 2027 by itself (reconciled %s for the "
         "choice alone, %s with the weak case)." % (pc1(fz), pc(d27["2027"]["reconciled"]))),
        ("[I] The labs' own plans (OpenAI's filing, Anthropic's annual report, from February 2027) and GPU rents (monthly) "
         "set the weak case. Each moves the reconciled 2027 chance by %d points or less and the 2028 chance by %d points or "
         "less." % (pts(max(shift(s[k]["2027"]["reconciled"], "2027") for k in ("labs_p90", "neo_p10"))),
                    pts(max(shift(s[k]["2028"]["reconciled"], "2028") for k in ("labs_p90", "neo_p10"))))),
        ("[I] For 2028 the money signal that matters is the upside: the 2028 capex guides (from the second half of 2027) and "
         "cloud bookings. Our 2028 money would have to rise %s GW (%s) to make power the likelier limit; bookings back at the "
         "12-month pace give %s GW of it." % (f1(mc28), pc(mc28 / tot["2028"]), f1(up_gw))),
        ("[I] Power stays the main test of both years: PJM's auction (about 22 December), the EIA-860M (23 December) and the "
         "2027 delivery counts (from March 2027) move the call more than any money signal except the 2027 capex choice."),
    ]
    caveats = [
        "[E] The units are medians and the combination works on medians buyer by buyer, so the combined cases are central "
        "values, not a joint distribution. Where two tests cut the same buyer we take the larger cut (plus the labs' unpaid "
        "bill where a cash-flow rule binds); adding the units instead gives the upper bounds in the table (sum of units).",
        "[E] A money case replaces our chip path in the reconciliation; the 'low' path (memory tax and short substrates) and "
        "the two money-ample paths keep their stored values. A money shock would also lower the 'low' path, so the "
        "reconciled moves toward chips are, if anything, a little small.",
        "[E] The power ladder is as stored (WP34-WP42). Its combinations add units and are upper bounds; a 2028 power cut "
        "can move 2027 a little through the install lag of the gap model.",
        "[I] A money shock cuts chips, not the power build, so it adds idle power (sites wait for chips): it hurts landlords "
        "and plant owners in the money-caps worlds and does not help the chip makers' rent.",
        ("[E] For the free-cash-flow choice from 2027 alone this test re-runs the gap model (reconciled 2027 chance %.4f), "
         "where WP61 read it off a line between our chip path and the 'low' path (%.3f). Both are %s to one decimal; this test "
         "shows %s and WP61 %s." % (fz, fz_line, pc1(fz), pc(fz), pc(fz_line))),
    ]
    conviction = ("Medium-high that money alone does not turn 2027 or 2028 unless Alphabet, Amazon, Microsoft and Meta "
                  "choose free-cash-flow discipline from 2027, which their signals so far run against; high that no single "
                  "named money signal turns 2028 toward power (it takes money about a quarter above our path, close to the "
                  "money-ample world we already weight at 45%). The call, the weights and the conviction of the call do not change.")
    return {"verdict": verdict, "reading_rule": reading, "caveats": caveats, "conviction": conviction,
            "reach_2027_reconciled": reach27}


def markdown(o):
    L = ["# The money tests together, beside the power shocks (WP62)", ""]
    L += o["verdict"] + [""]
    b = o["base"]
    L += ["Base: chips are the limit in %s (2027) and %s (2028) of base runs; reconciled %s and %s. Money GW (all buyers, "
          "P50): %.2f and %.2f." % (pc(b["2027"]["p_chips_bind"]), pc(b["2028"]["p_chips_bind"]), pc(b["2027"]["reconciled"]),
                                   pc(b["2028"]["reconciled"]), o["money_gw_p50_all_buyers"]["2027"], o["money_gw_p50_all_buyers"]["2028"]), ""]
    L += ["| Case | Test | Money change 2027 / 2028 (GW) | US chips P50 change 2027 / 2028 (GW) | Chips the limit, base 2027 / 2028 | "
          "Reconciled 2027 / 2028 | Idle power end-2028 change (GW) |", "|---|---|---|---|---|---|---|"]

    def sg(x, nd):
        return ("%." + str(nd) + "f") % 0.0 if abs(x) < 0.5 * 10 ** -nd else ("%+." + str(nd) + "f") % x

    def row(name, test, c):
        return "| %s | %s | %s / %s | %s / %s | %s / %s | %s / %s | %s |" % (
            name, test, sg(-c["cut_gw"]["2027"], 2), sg(-c["cut_gw"]["2028"], 2), sg(c["2027_delta"]["chip_us_p50"], 1),
            sg(c["2028_delta"]["chip_us_p50"], 1),
            pc(c["2027"]["p_chips_bind"]), pc(c["2028"]["p_chips_bind"]), pc(c["2027"]["reconciled"]), pc(c["2028"]["reconciled"]),
            sg(c["2028_delta"]["idle_power_end_p50"], 1))
    for cid, c in o["singles"].items():
        L.append(row(c["name"], c["test"], c))
    for cid, c in o["combos"].items():
        L.append(row(c["name"] + " (sum of units %s / %s GW)" % (f1(c["sum_of_units_gw_6dp"]["2027"]), f1(c["sum_of_units_gw_6dp"]["2028"])),
                     "combined", c))
    L += ["", "Combined cases by buyer (GW, median cut):", ""]
    for cid, c in o["combos"].items():
        L.append("- %s: 2027 %s; 2028 %s" % (cid, json.dumps(c["by_buyer_gw"]["2027"]), json.dumps(c["by_buyer_gw"]["2028"])))
    L += ["", "Labs' unpaid bill by host ($B, median): %s" % json.dumps(o["labs_unpaid_bill_by_host_b"]),
          "Labs' cut by host (GW, median): %s" % json.dumps(o["labs_cut_by_host_gw"]), "", "Room: %s" % json.dumps(o["room"]), ""]
    L += ["Power ladder (stored, reconciled 2027 / 2028):", ""]
    for c in o["power_ladder"]["cases"]:
        L.append("- %s: %s" % (c["name"], " / ".join("%s %s" % (y, pc(v)) for y, v in c["reconciled"].items())))
    L += ["", "Money-ample side (WP57): %s" % json.dumps({y: o["money_ample_side"][y] for y in FWD}), "", "Reading rule:"]
    L += ["- " + t for t in o["reading_rule"]] + ["", "Caveats:"] + ["- " + t for t in o["caveats"]]
    L += ["", "Conviction: " + o["conviction"], "", "Combination rule: " + o["combo_rule"], ""]
    return "\n".join(L)


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
