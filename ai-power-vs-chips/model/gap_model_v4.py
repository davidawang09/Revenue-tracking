"""WP26 (2026-12-18; base unchanged, v4.11): three cases for a second on-site double count. ERCOT's survey of 429
data-center sites (10 Dec 2026) shows most on-site plant at grid sites is backup or runs beside a grid hookup sized for
the whole load (gross peak 184.3 GW against 177.4 GW of grid requests by 2032). Where our grid line counts such a hookup
and our on-site line counts the plant beside it, the load counts twice from the first day. supply/bridge_to_grid/
check_hybrid_ercot.py sizes it on the upper side; hybrid_ercot adds that flow to the WS16 double count,
hybrid_us_x2 adds twice it, and hybrid_us_flat adds the flow at ERCOT's rate on every US grid GW (an extreme bound), drawn
with the same Z["dc"]. No new draws, so no older result moves.
Depth check of 2027-2028 (2026-12-13; base unchanged, v4.11): three cases added after every other draw, so no
older result moves. memory_tax: memory takes more of each buyer's money in 2027-2028 than WS4c assumed (WS24,
supply/dram), so the money ceiling is 7.9% lower in 2027 and 1.1% lower in 2028. substrates_20pct_short_2027: the
substrate ceiling is set at 80% of the vendor plan in 2027 (a named maker's statement; chip_inputs_v4.json, key
materials_gap_case). low_2027_memory_and_substrates: both together. 70 cases in all. The audit of every 2027-2028 input
is catalog/build_audit_2027_2028.py.
v4.11 (2026-12-13): WS22 replaces WS12's 2029-2030 US share (2028 less 0.5-3.5 points a year: 0.675 / 0.654 p50)
with a build by buyer and by region (supply/us_share/build_us_share.py, block ws22_2029_2030; us_share_balance.json
gap_model_cases.us_share_ws22): the mean of a buyer lens (WS21 GW by buyer x each buyer's US share, less moves abroad
after 2028 and a net ex-US term: sovereign and inference build-out abroad and the US backlash push out; the BIS
remote-access rule and China halt, Gulf security and idle US power pull in) and a region lens (JLL's regional supply
growth moves the non-US / US flow ratio from WS12's 2028 split). 0.689 (0.637-0.736) in 2029 and 0.683 (0.626-0.734)
in 2030. No random draw changes (the share triples move only); 2026-2028 do not change. New cases: us_share_ws12
(reproduces v4.10) and ws22_* (buyer lens, region lens, ex-US surge in 2029-2030, policy tight, ledger lens);
china_reopens now uses WS22's 2029-2030. v4.10 results are kept in results/gap_results_v4_10.json; out["vs_v4_10"].
v4.10 (2026-12-13): WS21 replaces the 2029-2030 chip growth placeholder (1.08, 0.90-1.28 a year since v3) with money
by buyer (supply/money/build_money.py, block ws21_2029_2030; money_balance.json ws21_2029_2030.gap_model_cases.ws21):
per WS4c draw, each buyer's 2028 capex x growth (Alphabet, Amazon, Microsoft, Meta: operating-cash-flow growth x the
change in capex / OCF; Oracle, neoclouds, SpaceX/xAI, OpenAI and Anthropic direct, sovereign: ranges), with an AI capex
cycle, a lab-revenue and a credit factor; AI-IT share, platform mix (more custom chips) and price per facility GW
(new generations less memory deflation) move on from 2028; growth = buyer GW y / y-1. 1.086 (0.947-1.228) in 2029 and
1.086 (0.956-1.224) in 2030: the median stays near 1.08, the range narrows. No random draw changes (the growth triples
move only); 2026-2028 do not change. New cases: chips_flat_1_08 (reproduces v4.9) and ws21_* (capex plateau, consensus
path, SemiAnalysis's spend path, lab miss, credit tight, both, lab beat, price flat, price high, top of ranges).
v4.9 results are kept in results/gap_results_v4_9.json; out["vs_v4_9"] holds the deltas.
v4.9 (2026-12-13): WS20 replaces the 2029-2030 on-site placeholder (btm_np 26 / 30 GW nameplate p50 since v4.2) with a
maker-by-maker build (supply/turbines/build_turbines.py, block ws20_2029_2030; turbines_balance.json
gap_model_cases.onsite_ws20): supply lens = 17 makers' 2029-2030 output x US data-center share (about the 2028 shares;
Caterpillar, INNIO, Bloom, Wartsila, Siemens Energy and Baker Hughes capacity plans); orders lens = that capacity x
(share booked by December 2026 + fill x open share); project lens = heavy frames (Homer City, Kilby, Doosan, Fermi)
+ named campuses (Williams, VoltaGrid, Liberty, Anthropic, Joule, Bloom sites ...) + a long tail. Base = 0.5 x orders
+ 0.5 x projects: 23.0 (16.4-30.6) GW in 2029 and 22.9 (15.4-31.7) in 2030. WS16 ob for 2029-2030 follows the WS20 mix
(fewer frames): 1.432 / 1.423 vs 1.453. No random draw changes; 2026-2027 do not change, 2028 moves only through the
lag credit (it reads the 2029 total). New cases: onsite_v4_8 (reproduces v4.8), onsite_ws20_supply_ceiling (US data
centers take every slot at the 2028 shares), onsite_ws20_low_fill (open slots fill at 0.3, long tail halved) and
onsite_outside_views (6 GW a year: the Enverus, Jefferies and Rystad pace). v4.8 results are kept in
results/gap_results_v4_8.json; out["vs_v4_8"] holds the deltas.
v4.8 (2026-12-13): WS19 replaces the 2029-2030 grid placeholder (v4.2: 29 / 31 GW p50) with a region-by-region
build (supply/grid/build_grid.py, block ws19_2029_2030; grid_balance.json gap_model_cases.grid_ws19): PJM from July
data-center peak increments (2026 load forecast, the CRA independent forecast and utility filings, with the 1-in-10
headroom limit), ERCOT from the Batch Zero audit (48.3 GW of verified base load not yet energized; 40.7 GW before the WP37 fix), MISO from its 2026
long-term forecast, the Southeast, SPP and the West from utility contract books. 27.6 (19.1-38.5) GW in 2029 and 30.3
(20.3-43.1) in 2030. 2026-2028 do not change; no random draw changes (the grid triples move only). New cases:
grid_v4_7 (reproduces v4.7), grid_pjm_lf (PJM at its 2026 load forecast), grid_pjm_1in10 (PJM at the CRA hard
path) and grid_all_at_plan (every region at its plan). v4.7 results are kept in results/gap_results_v4_7.json;
out["vs_v4_7"] holds the deltas.
v4.7 (2026-12-12): WS16 re-anchors the on-site line (supply/bridge_to_grid/build_bridge.py, bridge_balance.json).
1) ob = on-site nameplate / facility peak load at the site, by technology: (1 + spares) / (hot-day derate x altitude
derate x part-load margin x (1 - auxiliaries)), weighted by each year's energized mix (WS7 maker deliveries by class,
lagged, plus heavy-duty frames): 1.39 / 1.40 / 1.44 / 1.45 / 1.45 p50 (2026-2030) vs a flat 1.5 (1.35-1.65) in v4.6,
whose anchors used facility = IT x 1.2. Gas engines and fuel cells need less overbuild (1.25 and 1.18) than aeros,
industrial turbines (1.58-1.59) and heavy frames (1.71), so on-site facility power rises ~0.2-0.5 GW a year.
2) Bridge double count: a bridge site that later gets its grid hookup (WS11) or a permanent plant (WS7) is counted
again as new power although its load does not grow. dc_t = base_dc_t + sum over earlier cohorts s of on-site load_s x
phi(s, t), phi = bridge share x share switching in year t (lognormal lags, 2-6.5 years p50 by row) x k (share of the
switched equipment that stays as backup or peaking or leaves the AI market; the rest moves to new AI sites and
offsets). 0.07 / 0.27 / 0.26 / 0.48 / 1.08 GW p50; dc is subtracted from total power before the lag credit and the AI
share. One Z["dc"] per run, correlated 0.4 with the 2028-2030 grid scores (when the grid comes faster, more bridges
switch), drawn after every v4.6 draw, so v4.6 draws are unchanged; the case v4_6_onsite reproduces v4.6.
New cases: v4_6_onsite, all_bridges_move (WS16 ob, no double count), bridge_fast, bridge_slow, most_bridges
(SemiAnalysis's 'most BTM sites are bridges') and ob_frontier_like (fleet at 1.18 nameplate per facility MW).
v4.6 results are kept in results/gap_results_v4_6.json; out["vs_v4_6"] holds the deltas.
v4.6 (2026-12-12): WS15 checks the chip side's 1.9 x chip-TDP basis product by product
(supply/facility_power/build_facility_power.py, facility_power_balance.json). Facility W per W of chip TDP = in-rack
power per package (rack kW / packages) x IT outside the rack x design peak PUE, weighted by each year's US chip mix:
1.91 / 1.88 / 1.88 p50 (2026-2028), so f = m / 1.9 = 1.007 / 0.991 / 0.989 (P10-P90 about +-6%). Two errors offset:
rack and network overhead per chip watt is lower than the old basis assumed (IT 1.50 x TDP vs 1.58: B300, Rubin and
TPU racks carry less CPU and switch power per GPU watt than H100-era servers) and peak PUE is higher (1.25-1.28 vs 1.2).
Each run draws f (Z["fac"], drawn after all v4.5 draws, so v4.5 draws are unchanged) and multiplies US chips by f_us and
global chips by f_global; who_binds still ranks the count (1.9 basis). The case facility_1_9 reproduces v4.5. New
cases: facility_1_9, pue_1_2, all_gpu_sites_other_pue, global_mix_for_us, epoch_site (IT 1.74 x TDP x PUE 1.282 for all
chips, f 1.174), epoch_flat (2.5 x TDP, f 1.316), prov_deep (POLCA-style oversubscription) and prov_1 (none).
v4.5 results are kept in results/gap_results_v4_5.json; out["vs_v4_5"] holds the deltas.
v4.5 (2026-12-12): WS13 re-anchors the power side's AI share, install-lag credit and reused MW
(supply/ai_share/build_ai_share.py, ai_share_balance.json). AI share: non-AI new power is a GW amount, not a share,
so AI share = clip((1 - base / total) / (1 + k), 0.7, 0.98) per draw, with base = US non-AI IT energy growth x PUE /
8.76 / load factor (1.44 GW a year p50, 1.04-1.97; LBNL 2025 Update, IEA, LBNL 2018-2024) and k = CPU and storage
fleets for AI agents and RL beyond the chip model's 1.9x chip-TDP basis, per GW of AI adds (1.9% p50; IDC 2Q26).
At the v4.4 power path that gives 88% / 93% / 94% (2026-2028) vs 85% / 88% / 89%. Install-lag credit: centered,
L/12 x (add rate at the year's end - add rate at its start), boundary rate = geometric mean of the adds around it,
L = vendor ship to go-live, 3.3 months p50 in 2026 and 3.65 from 2027 (Rubin test time); v4.4 used total x
(total / previous)^(2/12), which reads 2027's end rate from 2026's growth. Reuse: mines converted on power already
on (Core Scientific, IREN Childress, Galaxy Helios Phase I, TeraWulf, Riot), GPU retirements, re-let halls and
enterprise rooms: 1.27 / 1.42 / 1.55 / 2.02 / 2.15 GW p50. Chips and total power unchanged. New draws (Z["nonai"],
Z["lag"]) come after all v4.4 draws, so v4.4 draws are unchanged (common random numbers); the case v4_4_power_side
reproduces v4.4. New cases: v4_4_power_side, ws13_share_only, ws13_lag_only, ws13_reuse_only, jll_mix,
lbnl_cpu_flat, nonai_at_2018_2024_pace and lag_2m. v4.4 results are kept in results/gap_results_v4_4.json;
out["vs_v4_4"] holds the deltas.
v4.4 (2026-12-12): WS12 re-anchors the US share of global AI chips (supply/us_share/build_us_share.py,
us_share_balance.json). p50 0.765 / 0.737 / 0.695 / 0.675 / 0.654 (2026-2030) vs 0.75 / 0.72 / 0.69 / 0.67 / 0.65 in
v4.3, with narrower ranges. 2026 is anchored to Epoch AI chip-import (customs) data: the US took 78.6% of chip power in
2026 H1 (world less China domestic chips, the scope of our global count), less an H2 shift, chips kept in Taiwan and
undeclared arrivals. 2027-2028 come from the WS4c buyer mix (money_balance.json) with each buyer's US share, named
moves abroad and an ex-US acceleration (SemiAnalysis, 19 Oct 2026). Power unchanged. New cases: us_share_v4_3 (the
old path), china_reopens (China buys US chips at scale from 2027), ex_us_surge (top of the ex-US range) and
chips_follow_power (US share scores correlated 0.4 with US power scores: when US power is short, chips go abroad).
v4.3 results are kept in results/gap_results_v4_3.json; out["vs_v4_3"] holds the deltas.
v4.3 (2026-12-12): WS11 re-anchors grid power for 2026-2028 (supply/grid/build_grid.py, grid_balance.json).
Grid-connected data-center facility GW that start to run: 12.0 / 20.3 / 25.2 (p50) vs 17 / 25 / 27 in v4.2. 2026 = an
equal mix of three lenses (EIA-861M meters, PJM data-center peaks scaled by PJM's share, a region-by-region sum);
2027-2028 = the region sum from operator and utility filings with haircuts. 2029-2030 unchanged. Chips unchanged.
Cases re-anchored so each keeps its own meaning: power_at_gov_pace keeps its v4.2 GW levels (v4.2 grid x 0.75 /
0.70 / 0.80 / 0.85 / 0.85), not a ratio to the new base; ercot_pause_mid2027 now cuts only 2027 (2026 is in the
base) by half of WS11's ERCOT 2027 median, with a catch-up in 2028; gerstner_like_build scales 2027 power-on to
25 GW. WS8 and WS9 were re-run on the v4.3 power path (transformer drivers = WS11 grid; labor reads this model's
v4.3 total_on), so hv_gear_binds and labor_binds use re-fitted multipliers. Order: this model, then WS8 and WS9, then
this model again (the base does not depend on WS8/WS9). v4.2 results are kept in results/gap_results_v4_2.json;
out["vs_v4_2"] holds the deltas.
WS9 case (2026-12-11, base unchanged): labor_binds = power-on (grid and on-site load) cut in the world where
data-center electrician hours pass the max share of construction electricians (supply/labor/build_labor.py; ~22% of
runs, ~8% if the 2026 hours must agree with Census construction dollars); slips recover in part in 2029.
WS8 case (2026-12-11, base unchanged): hv_gear_binds = grid adds cut in the world where data-center need for large
power transformers passes the max share of US supply (supply/transformers/build_transformers.py; ~17% of runs).
WS7 cases (2026-12-11, base unchanged): onsite_ws7 = new US on-site nameplate from supply/turbines/build_turbines.py
(maker output x US data-center share with a delivery-to-power lag calibrated on 2026, blended 50/50 with named projects);
onsite_tracker_pace = on-site build at the pace of the project trackers (Cleanview, Open Factory). 2029-2030 unchanged.
v4.2 (2026-12-11): adds the WS4c money ceiling (supply/money/build_money.py) to the chip side.
2027 chips = min(purchases, HBM, CoWoS, substrates, N3/N2 logic, money); money sets the level in ~50% of draws.
2028 chips = min(2028 capacity, 2028 money) per draw in model/chip_inputs_v4.py; here 2028 is drawn from that
triple, linked to 2027 by the rank correlation chip_inputs reports (rho28), not as 2027 x growth. The v3 demand
shock is off (the money ceiling carries demand-side risk). Chip cases that set their own 2028 path (chips_up,
capacity cases, SA pre-cut, v3 inputs) ignore chip28. New case no_money_cap = v4.1 chip inputs without money.
v4.1 results are kept in results/gap_results_v4_1.json; out["vs_v4_1"] holds the deltas.
v4.1 (2026-12-11): adds the WS4b TSMC N3/N2 logic ceiling to the chip side (model/chip_inputs_v4.py).
2027 chips = min(purchases, HBM, CoWoS, substrates, N3/N2 logic); logic and substrates co-bind near 46 GW.
The capacity scenarios use the lower of the 2028 substrate and logic ceilings (~60 GW, logic tighter in ~64% of
draws). substrates_deliver now keeps the logic cap; the new supply_delivers lifts both (the old upper bound).
v4.0 results are kept in results/gap_results_v4_0.json; out["vs_v4_0"] holds the deltas.
v4 (2026-12-10): v3 power side unchanged; chip side rebuilt from the supply-chain workstreams.
chip26, chip27 and growth come from model/results/chip_inputs_v4.json (model/chip_inputs_v4.py):
2026 = WS2 Epoch count + units-consistent Nvidia revenue check + part of the WS3 HBM residual;
2027 = WS2 vendor plan x execution by vendor x rare demand shock, capped by WS3 HBM, WS2 CoWoS and WS4 substrate
       and T-glass ceilings (substrates set the level in about 55% of draws);
2028 = a purchases question (supply carries ~74-83 GW), median kept near SemiAnalysis's post-cut 45.6 GW.
Same seed and draws as v3 (common random numbers), so v4 - v3 deltas come from the inputs, not noise.
New scenarios: v3_chip_inputs, chips_at_capacity_2028, substrates_deliver; chips_up and sa_precut_chips re-anchored.
v3 notes follow.
v3 (2026-12-09): v2 base unchanged, plus scenarios from government and grid-operator data.
New: grid_mult (scales grid-connected power only, not BTM); scenarios 'ercot_pause_mid2027' (ERCOT/PUCT filings)
and 'power_at_gov_pace' (EIA-861M meters and EIA STEO Dec 2026 imply a slower grid build than grid-operator forecasts).
v2 notes follow.
v2 (2026-12-08): US AI chip-fillable GW vs power-ready GW, 2026-2030. Facility basis (IT x PUE 1.2).
Gap = chips - power. Gap > 0: power binds. Gap < 0: chips bind.
Changes vs v1: SemiAnalysis Nov 13 accelerator cut (2028 global deployments 50.5 -> 38.0 GW),
SA US datacenter views (2027 ~34-38 GW IT due, 2028 62.2 GW IT planned), BTM ramp (75 GW firm orders,
OEM capacity ~19 GW by 2028 per Jefferies), US share falls faster (ex-US build gains share in 2028).
All inputs are analyst estimates built from cited anchors (see doc). Monte Carlo with a Gaussian copula.
Common random numbers across scenarios, so scenario deltas are not noise."""
import json, math, os
import numpy as np
import os as _os, sys as _sys  # noqa: E401  WP109: one rounding rule for every script
_sys.path.insert(0, _os.path.join(_os.path.dirname(_os.path.abspath(__file__)), "..", "lib"))
from hround import hround, hset  # noqa: E402  (lib/hround.py: round half-up on a tie, as the doc does)


class Stored(float):
    """WP109: a stored share that keeps its unrounded value. json writes the stored value; a weighted view rounds
    once from the raw shares, not from the stores (two 3-decimal stores can sum to a tie that the raw value is not on)."""
    __slots__ = ("raw",)


def stored(x, nd):
    s = Stored(hround(x, nd)); s.raw = float(x); return s


def raw(x): return getattr(x, "raw", x)

YEARS = [2026, 2027, 2028, 2029, 2030]
N = 200_000
rng = np.random.default_rng(20261208)

def two_piece(z, med, p10, p90):
    sl = math.log(med / p10) / 1.2816
    sh = math.log(p90 / med) / 1.2816
    return med * np.exp(np.where(z < 0, z * sl, z * sh))

def two_piece_lin(z, med, p10, p90):
    return med + np.where(z < 0, z * (med - p10) / 1.2816, z * (p90 - med) / 1.2816)

def two_piece0(z, q):
    """two_piece for a (p50, p10, p90) triple that may be zero (v4.7 double count): 0 when p50 <= 0; p10 floored."""
    med, p10, p90 = (float(v) for v in q)
    if med <= 0:
        return np.zeros(len(z))
    return two_piece(z, med, max(p10, 0.02 * med), max(p90, med))

def ar1(n_years, rho, n):
    z = np.empty((n, n_years))
    z[:, 0] = rng.standard_normal(n)
    for t in range(1, n_years):
        z[:, t] = rho * z[:, t - 1] + math.sqrt(1 - rho**2) * rng.standard_normal(n)
    return z

RHO_YEARS, RHO_CP = 0.7, 0.3
Z = {}
Z["chip"] = ar1(5, RHO_YEARS, N)
Z["pow"] = RHO_CP * Z["chip"] + math.sqrt(1 - RHO_CP**2) * ar1(5, RHO_YEARS, N)
Z["share"] = ar1(5, 0.8, N)
Z["prov"] = ar1(5, 0.8, N)
Z["btm"] = RHO_CP * Z["chip"] + math.sqrt(1 - RHO_CP**2) * ar1(5, RHO_YEARS, N)
Z["ob"] = rng.standard_normal(N)
Z["ai"] = ar1(5, 0.8, N)
Z["reuse"] = ar1(5, 0.8, N)
Z["g"] = ar1(5, 0.5, N)
# v4.5 (WS13): drawn after every v4.4 draw, so the draws above are unchanged
Z["nonai"] = ar1(5, 0.8, N)
Z["lag"] = rng.standard_normal(N)

HERE = os.path.dirname(os.path.abspath(__file__))
# v4.6 (WS15): facility power per chip watt. Drawn after every v4.5 draw (common random numbers); year-to-year links
# from WS15's own draws (rho_years), 2029-2030 carry 2028.
WS15 = json.load(open(os.path.join(HERE, "..", "supply", "facility_power", "out", "facility_power_balance.json")))["gap_model_cases"]
_rf = WS15["fac_ws15"]["rho_years"]
Z["fac"] = np.empty((N, 5))
Z["fac"][:, 0] = rng.standard_normal(N)
for _t in range(1, 5):
    _r = min(float(_rf[_t - 1]), 1.0)
    Z["fac"][:, _t] = _r * Z["fac"][:, _t - 1] + (math.sqrt(1 - _r * _r) * rng.standard_normal(N) if _r < 1.0 else 0.0)
# v4.7 (WS16): on-site ob by year and the bridge double count (supply/bridge_to_grid/out/bridge_balance.json). One
# Z["dc"] per run, drawn after every v4.6 draw (common random numbers), correlated 0.4 with the 2028-2030 grid scores.
WS16 = json.load(open(os.path.join(HERE, "..", "supply", "bridge_to_grid", "out", "bridge_balance.json")))["gap_model_cases"]
RHO_DC = 0.4
_zp = Z["pow"][:, 2:5].mean(axis=1)
_zp = (_zp - _zp.mean()) / _zp.std()
Z["dc"] = RHO_DC * _zp + math.sqrt(1 - RHO_DC**2) * rng.standard_normal(N)
CI = json.load(open(os.path.join(HERE, "results", "chip_inputs_v4.json")))
G = CI["growth"]
# v4.10: 2029-2030 growth from WS21 (supply/money/out/money_balance.json); V49_G keeps the flat 1.08 of v3-v4.9
MB21 = json.load(open(os.path.join(HERE, "..", "supply", "money", "out", "money_balance.json")))["ws21_2029_2030"]["gap_model_cases"]
def _ws21(case):
    return {3: tuple(MB21[case]["growth"]["2029"]), 4: tuple(MB21[case]["growth"]["2030"])}
WS21_G = _ws21("ws21")
V49_G = {3: tuple(G["2029"]), 4: tuple(G["2030"])}
V3_CHIPS = dict(chip26=(28.0, 24.0, 32.5), chip27=(44.0, 37.0, 53.0),
                growth={2: (1.05, 0.88, 1.25), 3: (1.08, 0.90, 1.28), 4: (1.08, 0.90, 1.28)})
# v4.3: grid from WS11 (supply/grid/out/grid_balance.json). V42_GRID keeps the v4.2 path for the cases that
# are defined in GW (power at the government pace) and for the comparison.
V42_GRID = [(17, 15, 19.5), (25, 18, 33), (27, 18, 37), (29, 19, 41), (31, 20, 45)]
GOV_MULT = [0.75, 0.70, 0.80, 0.85, 0.85]
WS11 = json.load(open(os.path.join(HERE, "..", "supply", "grid", "out", "grid_balance.json")))
WS11_GRID = [tuple(g) for g in WS11["gap_model_cases"]["grid_ws11"]["grid"]]
# v4.8: 2029-2030 from WS19 (same file; 2026-2028 = WS11)
WS19_GRID = [tuple(g) for g in WS11["gap_model_cases"]["grid_ws19"]["grid"]]
WS19_CASES_GRID = {k: [tuple(g) for g in WS11["gap_model_cases"][k]["grid"]]
                   for k in ("grid_ws19_pjm_at_2026_load_forecast", "grid_ws19_pjm_at_1in10", "grid_ws19_all_regions_at_plan")}
# v4.9: 2029-2030 on-site nameplate from WS20 (supply/turbines/out/turbines_balance.json); V48_BTM keeps the v4.2-v4.8 path
TBC = json.load(open(os.path.join(HERE, "..", "supply", "turbines", "out", "turbines_balance.json")))["gap_model_cases"]
V48_BTM = [(3.75, 2.8, 5.0), (12, 7, 18), (21, 12, 32), (26, 14, 40), (30, 15, 46)]
def _ws20(case):
    return V48_BTM[:3] + [tuple(TBC[case]["btm_np"][y]) for y in ("2029", "2030")]
WS20_BTM = _ws20("onsite_ws20")
# WS16 ob for 2029-2030 before WS20 changed the mix (v4.7-v4.8: 2028 mix, frames 0.28); for the onsite_v4_8 case
V48_OB = [tuple(x) for x in WS16["ws16"]["ob"][:3]] + [(1.453, 1.366, 1.548)] * 2
# v4.4: US share of global AI chips from WS12 (supply/us_share/out/us_share_balance.json). V43_SHARE keeps the v4.3
# path (an estimate with no direct measure) for the comparison case.
V43_SHARE = [(0.75, 0.71, 0.79), (0.72, 0.66, 0.77), (0.69, 0.62, 0.75), (0.67, 0.59, 0.74), (0.65, 0.56, 0.73)]
WS12 = json.load(open(os.path.join(HERE, "..", "supply", "us_share", "out", "us_share_balance.json")))["gap_model_cases"]
WS12_SHARE = [tuple(x) for x in WS12["us_share_ws12"]]
# v4.11: 2029-2030 from WS22 (block ws22_2029_2030); 2026-2028 = WS12. WS12_SHARE keeps the v4.4-v4.10 path.
WS22_SHARE = [tuple(x) for x in WS12["us_share_ws22"]]
# v4.5: AI share, install-lag credit and reused MW from WS13 (supply/ai_share/out/ai_share_balance.json). V44_* keep the
# v4.4 settings for the comparison cases.
WS13 = json.load(open(os.path.join(HERE, "..", "supply", "ai_share", "out", "ai_share_balance.json")))["gap_model_cases"]
V44_AI_SHARE = [(0.85, 0.79, 0.90), (0.88, 0.82, 0.93), (0.89, 0.83, 0.94), (0.89, 0.83, 0.94), (0.89, 0.83, 0.94)]
V44_REUSE = [(0.8, 0.4, 1.2), (1.2, 0.6, 1.8), (1.5, 0.7, 2.4), (1.8, 0.8, 3.0), (2.2, 1.0, 3.5)]
BASE = dict(
    chip26=tuple(CI["chip26"]),    # (p50, p10, p90) global facility GW: WS2 count 27.9 + Nvidia check + part of HBM residual
    chip27=tuple(CI["chip27"]),    # WS2 plan x execution, capped by HBM, CoWoS, substrates, N3 logic and (v4.2) money
    growth={2: tuple(G["2028"]), **WS21_G},  # 2028 entry unused when chip28 is set; v4.10: 2029-2030 from WS21 (1.086 / 1.086 p50)
    chip28=tuple(CI["chip28"]),    # v4.2: min(2028 capacity, 2028 money) per draw; median ~46 (SA post-cut 45.6)
    rho28=CI["rho_chip27_chip28"],
    us_share=WS22_SHARE,           # v4.11: WS12 for 2026-2028 (0.765 / 0.737 / 0.695 p50), WS22 for 2029-2030 (0.689 / 0.683)
    prov=[(1.00, 0.97, 1.00), (0.96, 0.90, 1.00), (0.93, 0.85, 1.00), (0.91, 0.82, 1.00), (0.90, 0.80, 1.00)],
    grid=WS19_GRID,                # v4.8: WS11 for 2026-2028 (12.0 / 20.3 / 25.2 p50); WS19 for 2029-2030 (27.6 / 30.3)
    btm_np=WS20_BTM,               # v4.9: 2026-2028 as since v4.2; 2029-2030 from WS20 (23.0 / 22.9 p50; v4.8: 26 / 30)
    ai_share=V44_AI_SHARE,         # used only when ai_mode == "share" (v4.4 and the jll_mix case)
    ai_mode="ws13",                # v4.5: AI share = (1 - non-AI base GW / total) / (1 + k), per draw
    nonai_base=[tuple(x) for x in WS13["ws13"]["nonai_base"]],   # GW a year, p50 1.44 (1.04-1.97)
    k_agentic=[tuple(x) for x in WS13["ws13"]["k_agentic"]],     # agentic CPU and storage per GW of AI adds, ~1.9-2.2%
    lag_mode="centered",           # v4.5: centered credit; "backward" = v4.4 total x (total / previous)^(2/12)
    lag_months=[tuple(x) for x in WS13["ws13"]["lag_months"]],   # vendor ship to go-live, 3.3 (2026), 3.65 after
    reuse=[tuple(x) for x in WS13["ws13"]["reuse"]],             # v4.5: 1.27 / 1.42 / 1.55 / 2.02 / 2.15 p50
    power_mult=[1, 1, 1, 1, 1],
    grid_mult=[1, 1, 1, 1, 1],
    # v4.6 (WS15): facility W per chip-TDP W / 1.9, per year (p50, p10, p90); None = the v4.5 basis (f = 1)
    fac_us=[tuple(x) for x in WS15["fac_ws15"]["f_us"]],
    fac_global=[tuple(x) for x in WS15["fac_ws15"]["f_global"]],
    fac_const=None,                # a fixed f for all years (Epoch's bases)
    # v4.7 (WS16): ob = on-site nameplate / facility peak load per year (p50, p10, p90), one Z["ob"] draw per run;
    # ob_v46 = True keeps v4.6's flat 1.5 (1.35-1.65). dc = bridge double count (phi by cohort-year, base_dc); None = off
    ob=[tuple(x) for x in WS16["ws16"]["ob"]],
    ob_v46=False,
    dc=WS16["ws16"],
)

def simulate(p):
    cg = np.empty((N, 5))
    cg[:, 0] = two_piece(Z["chip"][:, 0], *p["chip26"])
    cg[:, 1] = two_piece(Z["chip"][:, 1], *p["chip27"])
    for t, (m, lo, hi) in p["growth"].items():
        if t == 2 and p.get("chip28"):
            # corr with the 2027 score = rho28 (Z chip is AR(1) with rho 0.7), keeping the 2028 chip-power link
            b = min(p["rho28"] / RHO_YEARS, 0.99)
            cg[:, 2] = two_piece(b * Z["chip"][:, 2] + math.sqrt(1 - b * b) * Z["g"][:, 2], *p["chip28"])
            continue
        cg[:, t] = cg[:, t - 1] * two_piece(0.6 * Z["chip"][:, t] + 0.8 * Z["g"][:, t], m, lo, hi)
    cu = np.empty((N, 5)); cgf = np.empty((N, 5))
    rs = p.get("share_pow_rho", 0.0)   # v4.4 case chips_follow_power: US share scores lean on US power scores
    zs = Z["share"] if not rs else rs * Z["pow"] + math.sqrt(1 - rs * rs) * Z["share"]
    for t in range(5):
        s = np.clip(two_piece_lin(zs[:, t], *p["us_share"][t]), 0.5, 0.85)
        v = np.clip(two_piece_lin(Z["prov"][:, t], *p["prov"][t]), 0.75, 1.0)
        # v4.6: facility power per chip watt vs the 1.9 basis (WS15); the count cg stays on the 1.9 basis
        if p.get("fac_const"):
            fu = fg = float(p["fac_const"])
        elif p.get("fac_us"):
            fu = two_piece(Z["fac"][:, t], *p["fac_us"][t])
            fg = two_piece(Z["fac"][:, t], *(p.get("fac_global") or p["fac_us"])[t])
        else:
            fu = fg = 1.0
        cu[:, t] = cg[:, t] * s * v * fu
        cgf[:, t] = cg[:, t] * fg
    if p.get("ob_v46"):
        obs = [np.clip(two_piece_lin(Z["ob"], 1.50, 1.35, 1.65), 1.25, 1.8)] * 5
    else:
        # v4.7 (WS16): ob by year from the energized technology mix; one Z["ob"] draw per run for all years
        obs = [np.clip(two_piece_lin(Z["ob"], *p["ob"][t]), 1.0, 2.0) for t in range(5)]
    grid = np.empty((N, 5)); btm = np.empty((N, 5)); tot = np.empty((N, 5)); pai = np.empty((N, 5))
    dc = np.zeros((N, 5))
    for t in range(5):
        grid[:, t] = two_piece(Z["pow"][:, t], *p["grid"][t]) * p["power_mult"][t] * p["grid_mult"][t]
        btm[:, t] = two_piece(Z["btm"][:, t], *p["btm_np"][t]) / obs[t] * p["power_mult"][t]
    if p.get("dc"):
        # v4.7 (WS16): bridge double count = on-site load at end-2025 that switches (base_dc) + each earlier cohort's
        # on-site load x phi(s, t); subtracted from the year's total before the lag credit and the AI share
        D = p["dc"]
        for t in range(5):
            acc = two_piece0(Z["dc"], D["base_dc"][t])
            for s in range(t):
                key = f"{YEARS[s]}-{YEARS[t]}"
                if key in D["phi"]:
                    acc = acc + btm[:, s] * two_piece0(Z["dc"], D["phi"][key])
            dc[:, t] = acc
    for t in range(5):
        tot[:, t] = grid[:, t] + btm[:, t] - dc[:, t]
    prev = np.full(N, 12.4)
    sh = np.empty((N, 5)); cr = np.empty((N, 5)); ru = np.empty((N, 5))
    for t in range(5):
        if p.get("lag_mode", "backward") == "centered":
            # v4.5: chips shipped in year t go live L months later, so they meet power switched on from L months into
            # year t to L months into t+1. Credit = L/12 x (add rate at the year's end - add rate at its start).
            nxt = tot[:, t + 1] if t < 4 else tot[:, t] * np.clip(tot[:, t] / prev, 0.8, 2.5)
            L = np.clip(two_piece_lin(Z["lag"], *p["lag_months"][t]), 1.0, 7.0)
            tsh = np.maximum(tot[:, t] + L / 12 * (np.sqrt(tot[:, t] * nxt) - np.sqrt(prev * tot[:, t])), 0.0)
        else:
            g = np.clip(tot[:, t] / prev, 0.8, 2.5)
            tsh = tot[:, t] * g ** (2 / 12)
        if p.get("ai_mode", "share") == "ws13":
            base = two_piece(Z["nonai"][:, t], *p["nonai_base"][t])
            km = p["k_agentic"][t]
            k = two_piece(-Z["ai"][:, t], *km) if km[0] > 0 else np.zeros(N)
            a = np.clip((1 - base / np.maximum(tsh, 1e-6)) / (1 + k), 0.7, 0.98)
        else:
            a = np.clip(two_piece_lin(Z["ai"][:, t], *p["ai_share"][t]), 0.7, 0.97)
        r = np.clip(two_piece(Z["reuse"][:, t], *p["reuse"][t]), 0, None)
        pai[:, t] = tsh * a + r
        sh[:, t], cr[:, t], ru[:, t] = a, tsh - tot[:, t], r
        prev = tot[:, t]
    return dict(chip_global=cgf, chip_count=cg, chip_us=cu, grid=grid, btm=btm, total_on=tot, power_ai=pai, gap=cu - pai,
                ai_share=sh, lag_credit=cr, reuse=ru, dc=dc, ob=np.stack(obs, axis=1))

def pct(x):
    return [hround(float(v), 1) for v in np.percentile(x, [10, 50, 90])]

def summarize(r):
    cum = np.cumsum(r["gap"], axis=1)
    # WS0 (2026-12-11, outputs only, no new draws): energized with carry-over. Chips that find no power wait, and
    # power that finds no chips stays ready, so the US AI load switched on by year end = min(cum chips, cum power)
    # from a zero start at 1 Jan 2026 [E]. energized = that year's step; idle_* = the stock left waiting at year end.
    cum_on = np.minimum(np.cumsum(r["chip_us"], axis=1), np.cumsum(r["power_ai"], axis=1))
    en = np.diff(cum_on, axis=1, prepend=0.0)
    rows = []
    for t, y in enumerate(YEARS):
        rows.append(dict(year=y, chip_global=pct(r["chip_global"][:, t]), chip_global_count=pct(r["chip_count"][:, t]),
                         chip_us=pct(r["chip_us"][:, t]),
                         grid=pct(r["grid"][:, t]), btm_load=pct(r["btm"][:, t]), total_on=pct(r["total_on"][:, t]),
                         power_ai=pct(r["power_ai"][:, t]), gap=pct(r["gap"][:, t]), cum_gap=pct(cum[:, t]),
                         p_chips_bind=stored(float((r["gap"][:, t] < 0).mean()), 3),
                         btm_share_of_new=hround(float(np.median(r["btm"][:, t] / r["total_on"][:, t])), 2),
                         energized=pct(en[:, t]), cum_energized=pct(cum_on[:, t]),
                         idle_chips_end=pct(np.maximum(cum[:, t], 0)), idle_power_end=pct(np.maximum(-cum[:, t], 0)),
                         p_idle_power_end=stored(float((cum[:, t] < 0).mean()), 3),
                         ai_share=[hround(float(v), 3) for v in np.percentile(r["ai_share"][:, t], [10, 50, 90])],
                         lag_credit=pct(r["lag_credit"][:, t]), reuse=pct(r["reuse"][:, t]),
                         dc=[hround(float(v), 2) for v in np.percentile(r["dc"][:, t], [10, 50, 90])],
                         ob=[hround(float(v), 3) for v in np.percentile(r["ob"][:, t], [10, 50, 90])]))
    return rows

def who_binds(r):
    """WS0: which link sets each year's US AI additions, per draw. Power binds when US chips >= usable power; else the
    chip link that set the global chip level, read from chip_inputs_v4 by the rank of this draw's chip level (5% bins).
    Valid for cases that keep the base chip draws (base, power cases); 2026 chips are a count, not a min of ceilings."""
    rbin = CI["binding_by_rank_bin"]
    res = []
    for t, y in enumerate(YEARS[:3]):
        chips = r["gap"][:, t] < 0
        d = {"power": float((~chips).mean())}
        if t == 0:
            d["chips_2026_supply"] = float(chips.mean())
        else:
            bins = rbin[str(y)]
            # v4.6: rank the chip count (1.9 basis), not facility GW, so the link to chip_inputs' bins is unchanged
            rk = np.argsort(np.argsort(r["chip_count"][:, t])) * len(bins) // N
            for name in bins[0]:
                d[name] = float((chips * np.array([b[name] for b in bins])[rk]).mean())
        res.append({"year": y, **{k: stored(v, 3) for k, v in d.items()}})
    return res

R_BASE = simulate(BASE)
out = {"years": YEARS, "base": summarize(R_BASE), "scenarios": {}}

def variant(**kw):
    p = json.loads(json.dumps({k: v for k, v in BASE.items() if k != "growth"}))
    p["growth"] = dict(BASE["growth"])
    p.update(kw)
    return p

# 1) SA pre-cut chips: 2028 global 50.5 GW IT x 1.2 = 60.6 facility; growth re-anchored to the v4 2027 median
c27 = BASE["chip27"][0]
g_pre = dict(BASE["growth"]); g_pre[2] = (hset(60.6 / c27, 3), hset(0.855 * 60.6 / c27, 3), hset(1.145 * 60.6 / c27, 3))
# chips at capacity: buyers fund all that supply can make. 2027 = vendor plan capped by HBM, CoWoS, substrates and
# N3/N2 logic; 2028 = the lower of the substrate (~65 GW, WS4) and logic (~62 GW, WS4b) ceilings per draw, ~60 GW
# (HBM 12-high ~74, WS3, and packaging ~83, WS2, sit above).
cap27 = tuple(CI["chip27_plan_capped"])
s28 = CI["capacity_2028"]["ceiling_gw_p10_p50_p90"]
g_cap = dict(BASE["growth"]); g_cap[2] = (hset(s28[1] / cap27[0], 3), hset(s28[0] / cap27[0], 3), hset(s28[2] / cap27[0], 3))
# substrates deliver (v4.1): substrates and T-glass stop binding, N3/N2 logic still caps. 2027 = vendor plan with HBM,
# CoWoS and logic caps; 2028 at the logic ceiling (~62 GW, below HBM 12-high ~74).
free27 = tuple(CI["chip27_plan_without_substrate_cap"])
l28 = CI["logic_2028"]["ceiling_gw_p10_p50_p90"]
g_free = dict(BASE["growth"]); g_free[2] = (hset(l28[1] / free27[0], 3), hset(l28[0] / free27[0], 3), hset(l28[2] / free27[0], 3))
# supply delivers: upper bound (the v4.0 substrates_deliver). 2027 = vendor plan with HBM and CoWoS caps only;
# 2028 at the HBM 12-high cap (~74 GW).
all27 = tuple(CI["chip27_plan_without_substrate_or_logic_cap"])
g_all = dict(BASE["growth"]); g_all[2] = (hset(74.3 / all27[0], 3), hset(0.88 * 74.3 / all27[0], 3), hset(1.12 * 74.3 / all27[0], 3))
# 2) Texas freeze: TX ~30% of US 2028 adds (SA); assume half of that slips a year -> 2028 power x0.85, 2029 x1.05
# 3) SA-like power: haircut removed (2027 36 GW IT, 2028 62.2 GW IT, x1.2, split grid/BTM as SA, BTM >50% from 2028)
# 4) Gerstner-like build: 2027 power x0.75
# 5) Chips up: buyers take all that HBM, CoWoS and substrates allow in 2027; 2028 growth 1.15
# 8) No money cap (v4.1 chip inputs): 2027 without the WS4c money ceiling; 2028 = 2027 x the v4.1 growth (1.05)
nm27 = tuple(CI["chip27_without_money_cap"])
g_v41 = dict(BASE["growth"]); g_v41[2] = tuple(G.get("2028_v41", G["2028"]))
# 9) WS7 on-site cases: new on-site nameplate from the turbines/engines/fuel-cell balance (2026-2028), rest unchanged
TB = json.load(open(os.path.join(HERE, "..", "supply", "turbines", "out", "turbines_balance.json")))["gap_model_cases"]
ws7_np = [tuple(x) for x in BASE["btm_np"]]
for t, y in enumerate(("2026", "2027", "2028")):
    ws7_np[t] = tuple(TB["onsite_ws7"]["btm_np"][y])
trk_np = [tuple(x) for x in BASE["btm_np"]]
trk_np[1], trk_np[2] = tuple(TB["onsite_tracker_pace"]["2027"]), tuple(TB["onsite_tracker_pace"]["2028"])
# 10) WS8 case: large power transformers bind (grid adds only); grid_mult from the transformer balance
TX = json.load(open(os.path.join(HERE, "..", "supply", "transformers", "out", "transformers_balance.json")))["gap_model_cases"]
# 11) WS9 case: electricians bind (grid and on-site load); power_mult from the labor balance
LB = json.load(open(os.path.join(HERE, "..", "supply", "labor", "out", "labor_balance.json")))["gap_model_cases"]
# v4.3 re-anchors (see the docstring): government pace in its own GW; ERCOT pause cuts 2027 only (2026 is in the WS11
# base): half of WS11's ERCOT 2027 median slips into 2028; Gerstner-like = 25 GW power-on in 2027.
GOV_GRID = [tuple(hset(x * m, 3) for x in g) for g, m in zip(V42_GRID, GOV_MULT)]
E27 = WS11["gap_model_cases"]["ercot_p50"]["2027"]
ERCOT_MULT = [1.0, hset(1 - 0.5 * E27 / WS11_GRID[1][0], 3), hset(1 + 0.5 * E27 / WS11_GRID[2][0], 3), 1.0, 1.0]
GERSTNER_27 = hset(25.0 / float(np.median(R_BASE["total_on"][:, 1])), 3)
scen = {
    "sa_precut_chips": variant(growth=g_pre, chip28=None),
    "texas_freeze": variant(power_mult=[1, 1, 0.85, 1.05, 1]),
    "sa_like_power": variant(grid=[(17, 15, 19.5), (30, 24, 36), (36, 28, 44), (38, 29, 48), (40, 30, 52)],
                             btm_np=[(3.75, 2.8, 5.0), (19, 13, 25), (56, 40, 72), (60, 42, 80), (64, 44, 86)]),
    "gerstner_like_build": variant(power_mult=[1, GERSTNER_27, 0.9, 1, 1]),
    "chips_up": variant(chip27=cap27, growth={2: (1.15, 0.97, 1.35), **WS21_G}, chip28=None),
    "chips_at_capacity_2028": variant(chip27=cap27, growth=g_cap, chip28=None),
    "substrates_deliver": variant(chip27=free27, growth=g_free, chip28=None),
    "supply_delivers": variant(chip27=all27, growth=g_all, chip28=None),
    "v3_chip_inputs": variant(chip26=V3_CHIPS["chip26"], chip27=V3_CHIPS["chip27"], growth=V3_CHIPS["growth"], chip28=None),
    "no_money_cap": variant(chip27=nm27, growth=g_v41, chip28=None),
    # 6) ERCOT pause to mid-2027 (PUCT 59142, ERCOT board 2026-09-11): ~3.9 GW expected in Q4 2026 and 6.6 GW of finished
    #    loads wait; assume ~2 GW of 2026 and ~3 GW of 2027 US grid adds slip, with ~2 GW catch-up in 2028.
    #    v4.3: 2026 is now in the WS11 base, so the case cuts 2027 by half of WS11's ERCOT 2027 median (~1.9 GW)
    #    and adds it back in 2028.
    "ercot_pause_mid2027": variant(grid_mult=ERCOT_MULT),
    # 7) Power at the government pace: grid adds 25-30% below base in 2026-27 and 15-20% below after. Anchors: EIA-861M
    #    commercial load +7.0 GW avg in the year to Sep 2026; EIA STEO Dec 2026 +6.7 GW (2026) and +4.1 GW (2027).
    #    v4.3: kept in its own GW (v4.2 grid x the multipliers): 12.75 / 17.5 / 21.6 / 24.65 / 26.35 p50.
    "power_at_gov_pace": variant(grid=GOV_GRID),
    # 9) WS7 (supply/turbines): on-site nameplate 2026-2028 from maker output and named projects; tracker pace = downside
    "onsite_ws7": variant(btm_np=ws7_np),
    "onsite_tracker_pace": variant(btm_np=trk_np),
    # 10) WS8 (supply/transformers): HV transformers bind in 2027 or 2028 (~17% of runs); grid power-on cut 2.5% / 8.6%
    "hv_gear_binds": variant(grid_mult=TX["hv_gear_binds"]["grid_mult"]),
    # 11) WS9 (supply/labor): electricians bind in 2027 or 2028 (~22% of runs); power-on cut 4.5% / 9.2%, 2029 -3%
    "labor_binds": variant(power_mult=LB["labor_binds"]["power_mult"]),
    # 12) WS12 (supply/us_share): the v4.3 share path; China buys US chips at scale from 2027 (H200/B30A-class licenses);
    #     ex-US build at the top of its range; chips follow power (share scores correlated 0.4 with power scores)
    "us_share_v4_3": variant(us_share=V43_SHARE),
    "china_reopens": variant(us_share=[tuple(x) for x in WS12["us_share_ws22_china_reopens"]]),  # v4.11: WS22 for 2029-2030
    "ex_us_surge": variant(us_share=[tuple(x) for x in WS12["us_share_ex_us_surge"]]),
    "chips_follow_power": variant(share_pow_rho=0.4),
    # 13) WS13 (supply/ai_share): v4.4's power side (reproduces v4.4); each WS13 change alone on the v4.4 power side;
    #     the JLL tenant-mix lens as a share; LBNL's flat CPU path with no agentic fleets (upper bound on the AI share);
    #     non-AI build at LBNL's 2018-2024 pace; the centered credit with v4.4's 2-month lag
    "v4_4_power_side": variant(ai_mode="share", lag_mode="backward", reuse=V44_REUSE),
    "ws13_share_only": variant(lag_mode="backward", reuse=V44_REUSE),
    "ws13_lag_only": variant(ai_mode="share", reuse=V44_REUSE),
    "ws13_reuse_only": variant(ai_mode="share", lag_mode="backward"),
    "jll_mix": variant(ai_mode="share", ai_share=[tuple(x) for x in WS13["jll_mix"]["ai_share"]]),
    "lbnl_cpu_flat": variant(nonai_base=[tuple(x) for x in WS13["lbnl_cpu_flat"]["nonai_base"]],
                             k_agentic=[tuple(x) for x in WS13["lbnl_cpu_flat"]["k_agentic"]]),
    "nonai_at_2018_2024_pace": variant(nonai_base=[tuple(x) for x in WS13["nonai_at_2018_2024_pace"]["nonai_base"]]),
    "lag_2m": variant(lag_months=[(2.0, 1.5, 2.5)] * 5),
    # 14) WS15 (supply/facility_power): the v4.5 basis (reproduces v4.5); all sites at PUE 1.2 (rack and network effect
    #     only); every GPU and AMD site at the non-hyperscaler PUE; the global mix for US chips; Epoch's site method and
    #     its flat 2.5 x TDP on all chips; POLCA-style oversubscription; no oversubscription
    "facility_1_9": variant(fac_us=None, fac_global=None),
    "pue_1_2": variant(fac_us=[tuple(x) for x in WS15["pue_1_2"]["f_us"]], fac_global=None),
    "all_gpu_sites_other_pue": variant(fac_us=[tuple(x) for x in WS15["all_gpu_sites_other_pue"]["f_us"]], fac_global=None),
    "global_mix_for_us": variant(fac_us=[tuple(x) for x in WS15["global_mix_for_us"]["f_us"]]),
    "epoch_site": variant(fac_const=WS15["epoch_site"]["f_const"]),
    "epoch_flat": variant(fac_const=WS15["epoch_flat"]["f_const"]),
    "prov_deep": variant(prov=[tuple(x) for x in WS15["prov_deep"]["prov"]]),
    "prov_1": variant(prov=[tuple(x) for x in WS15["prov_1"]["prov"]]),
    # 15) WS16 (supply/bridge_to_grid): v4.6's on-site line (flat ob 1.5, no double count; reproduces v4.6); WS16 ob with
    #     no double count (every switched bridge's equipment moves to a new AI site); grid hookups ~40% sooner with more
    #     bridges; hookups slip; SemiAnalysis's 'most BTM sites are bridges' (+0.2 bridge share); and the fleet at
    #     Frontier-like overbuild (1.18 nameplate per facility MW, the fleet cross-check)
    "v4_6_onsite": variant(ob_v46=True, dc=None),
    "all_bridges_move": variant(dc=None),
    "bridge_fast": variant(dc=WS16["bridge_fast"]),
    "bridge_slow": variant(dc=WS16["bridge_slow"]),
    "most_bridges": variant(dc=WS16["most_bridges"]),
    "ob_frontier_like": variant(ob=[(1.18, 1.12, 1.25)] * 5),
    # 16) WS19 (supply/grid, 2029-2030 by region): the v4.7 grid (2029-2030 placeholder; reproduces v4.7); PJM at its 2026
    #     load forecast; PJM at the CRA 1-in-10 (hard) path; every region at its plan (upper bound)
    "grid_v4_7": variant(grid=WS11_GRID),
    "grid_pjm_lf": variant(grid=WS19_CASES_GRID["grid_ws19_pjm_at_2026_load_forecast"]),
    "grid_pjm_1in10": variant(grid=WS19_CASES_GRID["grid_ws19_pjm_at_1in10"]),
    "grid_all_at_plan": variant(grid=WS19_CASES_GRID["grid_ws19_all_regions_at_plan"]),
    # 17) WS20 (supply/turbines, 2029-2030 on-site by maker): the v4.8 on-site path (reproduces v4.8); the supply lens alone
    #     (US data centers take every slot at about the 2028 shares); low fill (open slots fill at 0.3, long tail halved);
    #     outside views (6 GW a year in 2029-2030: the Enverus, Jefferies and Rystad pace)
    "onsite_v4_8": variant(btm_np=V48_BTM, ob=V48_OB),
    "onsite_ws20_supply_ceiling": variant(btm_np=_ws20("onsite_ws20_supply_ceiling")),
    "onsite_ws20_low_fill": variant(btm_np=_ws20("onsite_ws20_low_fill")),
    "onsite_outside_views": variant(btm_np=_ws20("onsite_outside_views")),
    # 18) WS21 (supply/money, 2029-2030 money by buyer): the flat 1.08 of v3-v4.9 (reproduces v4.9); WS21 cases: every
    #     buyer's capex flat; Vanguard's consensus path for the IG four and Oracle; AI-IT spend at SemiAnalysis's Nov-13
    #     accelerator-capex rates; lab-revenue factor at p10; credit factor at p10; both; lab factor at p90; price per GW
    #     flat; price multipliers at p90; every growth draw at p90
    "chips_flat_1_08": variant(growth={2: tuple(G["2028"]), **V49_G}),
    **{"ws21_" + c: variant(growth={2: tuple(G["2028"]), **_ws21("ws21_" + c)})
       for c in ("capex_plateau", "consensus_path", "sa_nov13_spend", "lab_miss", "credit_tight", "lab_miss_credit_tight",
                 "lab_beat", "price_flat", "price_high", "top_of_ranges")},
    # 19) WS22 (supply/us_share, 2029-2030 US share by buyer and region): WS12's extension (reproduces v4.10); the buyer
    #     lens alone; the region lens alone; ex-US surge in 2029-2030 (sovereign and backlash at p90, pulls at p10, moves
    #     and the region term at p90); policy tight (the reverse); the ledger lens (non-US capacity ledger from 2026)
    "us_share_ws12": variant(us_share=WS12_SHARE),
    **{"ws22_" + c: variant(us_share=[tuple(x) for x in WS12["us_share_ws22_" + c]])
       for c in ("buyer_lens", "region_lens", "ex_us_surge", "policy_tight", "ledger_lens")},
}
WS13_CASES = ("v4_4_power_side", "ws13_share_only", "ws13_lag_only", "ws13_reuse_only", "jll_mix", "lbnl_cpu_flat",
              "nonai_at_2018_2024_pace", "lag_2m")
WS16_CASES = ("v4_6_onsite", "all_bridges_move", "bridge_fast", "bridge_slow", "most_bridges", "ob_frontier_like")
WS19_CASES = ("grid_v4_7", "grid_pjm_lf", "grid_pjm_1in10", "grid_all_at_plan")
WS20_CASES = ("onsite_v4_8", "onsite_ws20_supply_ceiling", "onsite_ws20_low_fill", "onsite_outside_views")
WS21_CASES = ("chips_flat_1_08",) + tuple("ws21_" + c for c in ("capex_plateau", "consensus_path", "sa_nov13_spend", "lab_miss",
              "credit_tight", "lab_miss_credit_tight", "lab_beat", "price_flat", "price_high", "top_of_ranges"))
WS22_CASES = ("us_share_ws12", "china_reopens") + tuple("ws22_" + c for c in ("buyer_lens", "region_lens", "ex_us_surge",
              "policy_tight", "ledger_lens"))
# 20) WS24 (supply/dram): the memory tax. General-purpose server memory and host DRAM and SSD take more of the buyers'
#     money in 2027 than WS4c assumed, so the money ceiling is lower (chip_inputs_v4.json, key memory_tax). Case only.
MEM_CASES = ("memory_tax", "substrates_20pct_short_2027", "low_2027_memory_and_substrates")
if "memory_tax" in CI:
    scen["memory_tax"] = variant(chip27=tuple(CI["memory_tax"]["chip27"]), chip28=tuple(CI["memory_tax"]["chip28"]))
# Depth check of 2027-2028 (2026-12-13): the downside of the substrate ceiling. Unimicron's chairman said critical
#     materials could be 20% short in 2027; the case sets the 2027 substrate ceiling at 0.8 x the plan. Case only.
if "low_2027" in CI:      # both downside cases together
    scen["low_2027_memory_and_substrates"] = variant(chip27=tuple(CI["low_2027"]["chip27"]), chip28=tuple(CI["low_2027"]["chip28"]))
if "substrates_materials_gap" in CI:
    scen["substrates_20pct_short_2027"] = variant(chip27=tuple(CI["substrates_materials_gap"]["chip27"]),
                                                  chip28=tuple(CI["substrates_materials_gap"]["chip28"]))
# 21) Reconciliation with outside reports (recon/, 2026-12-16). Cases only: no new draws, so the base and every case above
#     keep their values. Each outside "world" is run through this model on our basis.
#     Chip side: recon_money_x1_1 / x1_2 / x1_3 = the money ceilings x 1.1 / 1.2 / 1.3 in 2027 and 2028 (chip_inputs_v4.json,
#     key recon_money): top of our capex range; Nvidia's fiscal-2028 guide funded; capex beats the year-ahead consensus as
#     in 2024-2026. chips_at_capacity_2028 (above) = the sell-side supply models (buyers take all that supply can make).
#     Power side: 2026 stays at our base (the year is almost over). recon_power_25gw_pace = 23.3 / 25.5 / 27.6 / 29.1 GW in
#     2027-2030: Goldman Sachs's US path (49 GW in 2025 to 152 GW in 2030, split by its global adds) x 1.2 as if its GW are
#     IT load; S&P's grid path plus a small on-site line and McKinsey's 2030 demand give about the same pace.
#     recon_power_17gw_pace = 17 GW a year: BNEF's 2030 view (118 GW from 47 GW, x 1.2), LBNL's 17.4 GW a year, RAND's
#     77 GW of reliable additional power by 2030, and Goldman's path at face value (19-24 GW). recon_power_ms_supply =
#     Morgan Stanley's 73 GW of US supply in 2026-2028 (2027-2028 scaled to fit; 2029-2030 unchanged).
#     power_mult scales grid and on-site load alike.
RECON_POWER = {"recon_power_25gw_pace": [None, 23.3, 25.5, 27.6, 29.1], "recon_power_17gw_pace": [None, 17.0, 17.0, 17.0, 17.0]}
_tot50 = [float(np.median(R_BASE["total_on"][:, t])) for t in range(5)]
RECON_PM = {k: [1.0 if v is None else hset(v / _tot50[t], 3) for t, v in enumerate(tg)] for k, tg in RECON_POWER.items()}
_ms = hset((73.0 - _tot50[0]) / (_tot50[1] + _tot50[2]), 3)
RECON_PM["recon_power_ms_supply"] = [1.0, _ms, _ms, 1.0, 1.0]
RECON_CASES = ()
RECON_GRID = None
if "recon_money" in CI and "low_2027" in CI:
    _rm = {k: v for k, v in CI["recon_money"].items() if k != "basis"}
    for _k, _v in _rm.items():
        scen["recon_money_" + _k] = variant(chip27=tuple(_v["chip27"]), chip28=tuple(_v["chip28"]))
    for _pk, _pm in RECON_PM.items():
        scen[_pk] = variant(power_mult=_pm)
    RECON_CASES = tuple(k for k in scen if k.startswith("recon_")) + ("chips_at_capacity_2028", "power_at_gov_pace", "sa_like_power",
                                                                     "low_2027_memory_and_substrates")
    # The grid of worlds: 5 power paths x 4 chip paths. Each cell is one run on the same draws.
    _pw = {"sa_like": dict(grid=scen["sa_like_power"]["grid"], btm_np=scen["sa_like_power"]["btm_np"]),
           "ours": {},
           "gov_pace": dict(grid=GOV_GRID),
           "pace_25gw": dict(power_mult=RECON_PM["recon_power_25gw_pace"]),
           "pace_17gw": dict(power_mult=RECON_PM["recon_power_17gw_pace"])}
    _cw = {"low": dict(chip27=tuple(CI["low_2027"]["chip27"]), chip28=tuple(CI["low_2027"]["chip28"])),
           "ours": {},
           "money_x1_3": dict(chip27=tuple(_rm["x1_3"]["chip27"]), chip28=tuple(_rm["x1_3"]["chip28"])),
           "at_capacity": dict(chip27=cap27, growth=g_cap, chip28=None)}
    RECON_GRID = {"power_worlds": list(_pw), "chip_worlds": list(_cw), "thresholds_gw": [0, 10, 20, 40], "cells": {}}

    def _raw6(r, row, cum, t):
        """WP111: a world's numbers at six decimals, for the weighted views of the reconciliation."""
        q6 = lambda v: hround(float(v), 6)
        p50 = lambda a: q6(np.percentile(a, 50))
        en = np.diff(np.minimum(np.cumsum(r["chip_us"], axis=1), np.cumsum(r["power_ai"], axis=1)), axis=1, prepend=0.0)
        return {"p_chips_bind": q6(raw(row["p_chips_bind"])),
                "p_idle_power_gt": {str(x): q6((-cum[:, t] > x).mean()) for x in (0, 10, 20, 40)},
                "p_idle_chips_gt": {str(x): q6((cum[:, t] > x).mean()) for x in (0, 10, 20, 40)},
                "mean_idle_power_end": q6(np.maximum(-cum[:, t], 0).mean()),
                "mean_idle_chips_end": q6(np.maximum(cum[:, t], 0).mean()),
                "mean_energized": q6(en[:, t].mean()),
                "idle_power_end_p50": p50(np.maximum(-cum[:, t], 0)), "idle_chips_end_p50": p50(np.maximum(cum[:, t], 0)),
                "total_on_p50": p50(r["total_on"][:, t]), "chip_us_p50": p50(r["chip_us"][:, t]),
                "chip_global_p50": p50(r["chip_global"][:, t])}
    for _p, _pk in _pw.items():
        RECON_GRID["cells"][_p] = {}
        for _c, _ck in _cw.items():
            _r = simulate(variant(**_pk, **_ck))
            _cum = np.cumsum(_r["gap"], axis=1)
            _rows = summarize(_r)
            RECON_GRID["cells"][_p][_c] = [
                {"year": y, "chip_global": _rows[t]["chip_global"], "chip_us": _rows[t]["chip_us"], "total_on": _rows[t]["total_on"],
                 "power_ai": _rows[t]["power_ai"], "gap": _rows[t]["gap"], "cum_gap": _rows[t]["cum_gap"],
                 "p_chips_bind": _rows[t]["p_chips_bind"],
                 "energized": _rows[t]["energized"], "cum_energized": _rows[t]["cum_energized"],
                 "idle_power_end": _rows[t]["idle_power_end"], "idle_chips_end": _rows[t]["idle_chips_end"],
                 "mean_idle_power_end": hround(float(np.maximum(-_cum[:, t], 0).mean()), 2),
                 "mean_idle_chips_end": hround(float(np.maximum(_cum[:, t], 0).mean()), 2),
                 "mean_energized": hround(float(np.diff(np.minimum(np.cumsum(_r["chip_us"], axis=1), np.cumsum(_r["power_ai"], axis=1)),
                                                       axis=1, prepend=0.0)[:, t].mean()), 2),
                 "p_idle_power_gt": {str(x): hround(float((-_cum[:, t] > x).mean()), 3) for x in (0, 10, 20, 40)},
                 "p_idle_chips_gt": {str(x): hround(float((_cum[:, t] > x).mean()), 3) for x in (0, 10, 20, 40)},
                 # WP111: six-decimal copies of the numbers that recon/build_recon.py weights across the 20 worlds, so
                 # each weighted view rounds once from raw values, not from the 1- to 3-decimal stores above.
                 "raw6": _raw6(_r, _rows[t], _cum, t)}
                for t, y in enumerate(YEARS)]
    # Break-even sweep: our power path x k in 2027-2030 (2026 unchanged), with our chips and with chips at capacity
    RECON_GRID["power_sweep"] = {"basis": "our total power-on x k in 2027-2030; p_chips_bind and total_on p50 by year", "rows": []}
    for _kf in (0.5, 0.6, 0.7, 0.8, 0.9, 1.0, 1.1):
        _row = {"k": _kf}
        for _c in ("ours", "at_capacity"):
            _sim = simulate(variant(power_mult=[1.0, _kf, _kf, _kf, _kf], **_cw[_c]))
            _rows = summarize(_sim)
            _row[_c] = {"p_chips_bind": [r["p_chips_bind"] for r in _rows], "total_on_p50": [r["total_on"][1] for r in _rows],
                        "idle_power_end_p50": [r["idle_power_end"][1] for r in _rows], "idle_chips_end_p50": [r["idle_chips_end"][1] for r in _rows],
                        # WP111: six-decimal copies for the break-even crossing in recon/build_recon.py
                        "raw6": {"p_chips_bind": [hround(float(raw(r["p_chips_bind"])), 6) for r in _rows],
                                 "total_on_p50": [hround(float(np.percentile(_sim["total_on"][:, t], 50)), 6) for t in range(len(_rows))]}}
        RECON_GRID["power_sweep"]["rows"].append(_row)
# 22) WP26 (supply/bridge_to_grid/check_hybrid_ercot.py, 2026-12-18): on-site plant beside a grid hookup that already
#     covers the load (ERCOT survey). Cases only: the WS16 base double count plus the ERCOT flow, twice it, or the flow
#     at ERCOT's rate on every US grid GW (extreme bound).
HYB_CASES = ()
_hyb_path = os.path.join(HERE, "..", "supply", "bridge_to_grid", "out", "hybrid_check_ercot.json")
if os.path.exists(_hyb_path):
    _hyb = json.load(open(_hyb_path))["gap_model_cases"]
    scen["hybrid_ercot"] = variant(dc=_hyb["hybrid_ercot"])
    scen["hybrid_us_x2"] = variant(dc=_hyb["hybrid_us_x2"])
    scen["hybrid_us_flat"] = variant(dc=_hyb["hybrid_us_flat"])
    HYB_CASES = ("hybrid_ercot", "hybrid_us_x2", "hybrid_us_flat")
for name, p in scen.items():
    rows = summarize(simulate(p))
    keys = ("year", "chip_us", "power_ai", "gap", "cum_gap", "p_chips_bind", "energized", "idle_power_end", "p_idle_power_end") + (("btm_load", "total_on") if name.startswith("onsite_") or name in WS16_CASES else ()) + (("grid",) if name.startswith("hv_gear") else ()) + (("total_on",) if name.startswith("labor") else ()) + (("ai_share", "lag_credit", "reuse") if name in WS13_CASES else ()) + (("dc", "ob") if name in WS16_CASES else ()) + (("grid", "total_on", "idle_chips_end") if name in WS19_CASES else ()) + (("idle_chips_end",) if name in WS20_CASES else ()) + (("chip_global", "idle_chips_end") if name in WS21_CASES else ()) + (("idle_chips_end",) if name in WS22_CASES else ()) + (("chip_global", "idle_chips_end") if name in MEM_CASES else ()) + (("chip_global", "grid", "btm_load", "total_on", "idle_chips_end", "cum_energized") if name in RECON_CASES else ()) + (("total_on", "dc", "idle_chips_end") if name in HYB_CASES else ())
    out["scenarios"][name] = [{k: r[k] for k in keys} for r in rows]

# point checks against published numbers (deterministic, at model medians)
b = out["base"]
out["checks"] = {
    "sa_2028_chips_global_facility": 38.0 * 1.2, "model_2028_chips_global_p50": b[2]["chip_global"][1],
    "sa_2027_us_dc_facility": 36 * 1.2, "model_2027_total_on_p50": b[1]["total_on"][1],
    "sa_2028_us_dc_facility": 62.2 * 1.2, "model_2028_total_on_p50": b[2]["total_on"][1],
    "bnef_like_2027": 14.0,
}
# Scenario-weighted 2027-2028 view: 70% base, 30% power at the government pace (our weights, an estimate)
w = {"base": 0.7, "power_at_gov_pace": 0.3}
gp = {r["year"]: r for r in out["scenarios"]["power_at_gov_pace"]}
# WP109: each weighted view rounds once, from the raw run shares (raw()), not from their 3-decimal stores
out["weighted"] = {str(r["year"]): hround(w["base"] * raw(r["p_chips_bind"]) + w["power_at_gov_pace"] * raw(gp[r["year"]]["p_chips_bind"]), 3) for r in out["base"]}
out["weights"] = w
if RECON_GRID:
    # Multi-year sums of the base draws (outputs only), for the comparison with outside reports that give totals
    def _sums(a):
        return {k: pct(a[:, t0:t1 + 1].sum(axis=1)) for k, (t0, t1) in
                {"2026_2027": (0, 1), "2026_2028": (0, 2), "2027_2028": (1, 2), "2027_2030": (1, 4), "2026_2030": (0, 4)}.items()}
    out["recon_sums"] = {"basis": "p10, p50, p90 of multi-year sums in the base draws, GW. btm_nameplate = on-site load x ob. "
                                  "us_ai_stock_mid_2030 = energized US AI capacity from the 2026-2030 cohorts, averaged over 2030.",
                         **{k: _sums(R_BASE[k]) for k in ("total_on", "grid", "btm", "power_ai", "chip_us", "chip_global")},
                         "btm_nameplate": _sums(R_BASE["btm"] * R_BASE["ob"]),
                         "btm_nameplate_by_year": {str(y): pct((R_BASE["btm"] * R_BASE["ob"])[:, t]) for t, y in enumerate(YEARS)},
                         "us_ai_stock_mid_2030": pct(0.5 * (np.minimum(np.cumsum(R_BASE["chip_us"], axis=1), np.cumsum(R_BASE["power_ai"], axis=1))[:, 3]
                                                            + np.minimum(np.cumsum(R_BASE["chip_us"], axis=1), np.cumsum(R_BASE["power_ai"], axis=1))[:, 4])),
                         "us_chip_stock_mid_2030": pct(0.5 * (np.cumsum(R_BASE["chip_us"], axis=1)[:, 3] + np.cumsum(R_BASE["chip_us"], axis=1)[:, 4]))}
    out["recon_grid"] = {"basis": "Reconciliation with outside reports (recon/): 5 power paths x 4 chip paths, each run on the base "
                                  "draws. Power: SemiAnalysis-like, ours, the government pace, about 25 GW a year, about 17 GW a year "
                                  "(2027-2030). Chips: memory tax and substrates short; ours (money caps); money ceilings x 1.3; chips at "
                                  "the physical ceilings. The weights that blend the cells are in recon/inputs/outside_reports.json.",
                         **RECON_GRID}
# WS0: who binds (flow) and what waits at year end (stock), base, power at the government pace, and the 70/30 view
wb = {"base": who_binds(R_BASE), "power_at_gov_pace": who_binds(simulate(scen["power_at_gov_pace"]))}
wb["weighted"] = [{k: (a[k] if k == "year" else hround(w["base"] * raw(a[k]) + w["power_at_gov_pace"] * raw(g[k]), 3)) for k in a}
                  for a, g in zip(wb["base"], wb["power_at_gov_pace"])]
out["who_binds"] = {"basis": "share of draws where each link sets that year's US AI additions (flow); chip links joined "
                             "by rank from model/results/chip_inputs_v4.json binding_by_rank_bin", **wb}
out["idle_power_end_weighted"] = {str(r["year"]): hround(w["base"] * raw(r["p_idle_power_end"]) + w["power_at_gov_pace"] *
                                                        raw(gp[r["year"]]["p_idle_power_end"]), 3) for r in out["base"]}
out["chip_inputs"] = {"source": "model/results/chip_inputs_v4.json", "chip26": BASE["chip26"], "chip27": BASE["chip27"],
                      "chip28": BASE["chip28"], "rho28": BASE["rho28"],
                      "growth": {str(2026 + t): BASE["growth"][t] for t in (2, 3, 4)}}
v3 = json.load(open(os.path.join(HERE, "results", "gap_results_v3.json")))
out["vs_v3"] = [{"year": a["year"], "chip_us_p50": [b3["chip_us"][1], a["chip_us"][1]],
                 "gap_p50": [b3["gap"][1], a["gap"][1]], "cum_gap_p50": [b3["cum_gap"][1], a["cum_gap"][1]],
                 "p_chips_bind": [b3["p_chips_bind"], a["p_chips_bind"]]} for a, b3 in zip(out["base"], v3["base"])]
out["weighted_v3"] = v3.get("weighted")
out["checks"].update({"ws11_grid_p50": [g[0] for g in WS11_GRID[:3]], "v4_2_grid_p50": [g[0] for g in V42_GRID[:3]],
                      "gov_pace_grid_p50": [g[0] for g in GOV_GRID[:3]], "ercot_pause_mult": ERCOT_MULT,
                      "gerstner_2027_power_mult": GERSTNER_27, "recon_power_mult": RECON_PM,
                      "ws12_us_share_p50": [x[0] for x in WS12_SHARE], "v4_3_us_share_p50": [x[0] for x in V43_SHARE]})
v45_path = os.path.join(HERE, "results", "gap_results_v4_5.json")
if os.path.exists(v45_path):
    v45 = json.load(open(v45_path))
    out["vs_v4_5"] = [{"year": a["year"], "chip_us_p50": [b5["chip_us"][1], a["chip_us"][1]],
                       "chip_us_p10_p90": [[b5["chip_us"][0], b5["chip_us"][2]], [a["chip_us"][0], a["chip_us"][2]]],
                       "chip_global_p50": [b5["chip_global"][1], a["chip_global"][1]],
                       "gap_p50": [b5["gap"][1], a["gap"][1]], "gap_p10_p90": [[b5["gap"][0], b5["gap"][2]], [a["gap"][0], a["gap"][2]]],
                       "cum_gap_p50": [b5["cum_gap"][1], a["cum_gap"][1]], "p_chips_bind": [b5["p_chips_bind"], a["p_chips_bind"]],
                       "energized_p50": [b5["energized"][1], a["energized"][1]],
                       "idle_chips_end_p50": [b5["idle_chips_end"][1], a["idle_chips_end"][1]],
                       "idle_power_end_p50": [b5["idle_power_end"][1], a["idle_power_end"][1]],
                       "idle_power_end_p90": [b5["idle_power_end"][2], a["idle_power_end"][2]],
                       "p_idle_power_end": [b5["p_idle_power_end"], a["p_idle_power_end"]]}
                      for a, b5 in zip(out["base"], v45["base"])]
    out["weighted_v4_5"] = v45.get("weighted")
    out["idle_power_end_weighted_v4_5"] = v45.get("idle_power_end_weighted")
    out["who_binds_v4_5"] = v45.get("who_binds", {}).get("weighted")
    out["scenarios_v4_5_gap_p_2027_2028"] = {n: [[r["gap"][1], r["p_chips_bind"]] for r in rows[1:3]] + [rows[2]["cum_gap"][1]]
                                             for n, rows in v45["scenarios"].items()}
out["checks"]["ws15_f_us_p50"] = [x[0] for x in WS15["fac_ws15"]["f_us"]]
out["checks"]["ws15_f_global_p50"] = [x[0] for x in WS15["fac_ws15"]["f_global"]]
out["checks"]["ws16_ob_p50"] = [x[0] for x in WS16["ws16"]["ob"]]
out["checks"]["ws16_base_dc_p50"] = [x[0] for x in WS16["ws16"]["base_dc"]]
out["checks"]["ws16_rho_dc_grid"] = RHO_DC
out["checks"]["ws19_grid_p50"] = [g[0] for g in WS19_GRID]
out["checks"]["ws20_btm_np_p50"] = [x[0] for x in WS20_BTM]
out["checks"]["ws21_growth_p50_p10_p90"] = {"2029": WS21_G[3], "2030": WS21_G[4], "v4_9": V49_G[3]}
out["checks"]["ws22_us_share_p50_p10_p90"] = {"2029": WS22_SHARE[3], "2030": WS22_SHARE[4], "v4_10": [WS12_SHARE[3], WS12_SHARE[4]]}
v410_path = os.path.join(HERE, "results", "gap_results_v4_10.json")
if os.path.exists(v410_path):
    v410 = json.load(open(v410_path))
    out["vs_v4_10"] = [{"year": a["year"], "chip_us_p50": [c["chip_us"][1], a["chip_us"][1]],
                        "chip_us_p10_p90": [[c["chip_us"][0], c["chip_us"][2]], [a["chip_us"][0], a["chip_us"][2]]],
                        "gap_p50": [c["gap"][1], a["gap"][1]], "gap_p10_p90": [[c["gap"][0], c["gap"][2]], [a["gap"][0], a["gap"][2]]],
                        "cum_gap_p50": [c["cum_gap"][1], a["cum_gap"][1]],
                        "cum_gap_p10_p90": [[c["cum_gap"][0], c["cum_gap"][2]], [a["cum_gap"][0], a["cum_gap"][2]]],
                        "p_chips_bind": [c["p_chips_bind"], a["p_chips_bind"]],
                        "energized_p50": [c["energized"][1], a["energized"][1]],
                        "idle_chips_end_p50": [c["idle_chips_end"][1], a["idle_chips_end"][1]],
                        "idle_chips_end_p90": [c["idle_chips_end"][2], a["idle_chips_end"][2]],
                        "idle_power_end_p50": [c["idle_power_end"][1], a["idle_power_end"][1]],
                        "idle_power_end_p90": [c["idle_power_end"][2], a["idle_power_end"][2]],
                        "p_idle_power_end": [c["p_idle_power_end"], a["p_idle_power_end"]]}
                       for a, c in zip(out["base"], v410["base"])]
    out["weighted_v4_10"] = v410.get("weighted")
    out["idle_power_end_weighted_v4_10"] = v410.get("idle_power_end_weighted")
    out["who_binds_v4_10"] = v410.get("who_binds", {}).get("weighted")
v49_path = os.path.join(HERE, "results", "gap_results_v4_9.json")
if os.path.exists(v49_path):
    v49 = json.load(open(v49_path))
    out["vs_v4_9"] = [{"year": a["year"], "chip_global_p50": [b9["chip_global"][1], a["chip_global"][1]],
                       "chip_global_p10_p90": [[b9["chip_global"][0], b9["chip_global"][2]], [a["chip_global"][0], a["chip_global"][2]]],
                       "chip_us_p50": [b9["chip_us"][1], a["chip_us"][1]],
                       "chip_us_p10_p90": [[b9["chip_us"][0], b9["chip_us"][2]], [a["chip_us"][0], a["chip_us"][2]]],
                       "gap_p50": [b9["gap"][1], a["gap"][1]], "gap_p10_p90": [[b9["gap"][0], b9["gap"][2]], [a["gap"][0], a["gap"][2]]],
                       "cum_gap_p50": [b9["cum_gap"][1], a["cum_gap"][1]],
                       "cum_gap_p10_p90": [[b9["cum_gap"][0], b9["cum_gap"][2]], [a["cum_gap"][0], a["cum_gap"][2]]],
                       "p_chips_bind": [b9["p_chips_bind"], a["p_chips_bind"]],
                       "energized_p50": [b9["energized"][1], a["energized"][1]],
                       "idle_chips_end_p50": [b9["idle_chips_end"][1], a["idle_chips_end"][1]],
                       "idle_chips_end_p90": [b9["idle_chips_end"][2], a["idle_chips_end"][2]],
                       "idle_power_end_p50": [b9["idle_power_end"][1], a["idle_power_end"][1]],
                       "idle_power_end_p90": [b9["idle_power_end"][2], a["idle_power_end"][2]],
                       "p_idle_power_end": [b9["p_idle_power_end"], a["p_idle_power_end"]]}
                      for a, b9 in zip(out["base"], v49["base"])]
    out["weighted_v4_9"] = v49.get("weighted")
    out["idle_power_end_weighted_v4_9"] = v49.get("idle_power_end_weighted")
    out["who_binds_v4_9"] = v49.get("who_binds", {}).get("weighted")
v48_path = os.path.join(HERE, "results", "gap_results_v4_8.json")
if os.path.exists(v48_path):
    v48 = json.load(open(v48_path))
    out["vs_v4_8"] = [{"year": a["year"], "btm_load_p50": [b8["btm_load"][1], a["btm_load"][1]],
                       "btm_load_p10_p90": [[b8["btm_load"][0], b8["btm_load"][2]], [a["btm_load"][0], a["btm_load"][2]]],
                       "total_on_p50": [b8["total_on"][1], a["total_on"][1]],
                       "power_ai_p50": [b8["power_ai"][1], a["power_ai"][1]],
                       "power_ai_p10_p90": [[b8["power_ai"][0], b8["power_ai"][2]], [a["power_ai"][0], a["power_ai"][2]]],
                       "gap_p50": [b8["gap"][1], a["gap"][1]], "gap_p10_p90": [[b8["gap"][0], b8["gap"][2]], [a["gap"][0], a["gap"][2]]],
                       "cum_gap_p50": [b8["cum_gap"][1], a["cum_gap"][1]], "p_chips_bind": [b8["p_chips_bind"], a["p_chips_bind"]],
                       "energized_p50": [b8["energized"][1], a["energized"][1]],
                       "idle_chips_end_p50": [b8["idle_chips_end"][1], a["idle_chips_end"][1]],
                       "idle_power_end_p50": [b8["idle_power_end"][1], a["idle_power_end"][1]],
                       "idle_power_end_p90": [b8["idle_power_end"][2], a["idle_power_end"][2]],
                       "p_idle_power_end": [b8["p_idle_power_end"], a["p_idle_power_end"]],
                       "btm_share_of_new": [b8.get("btm_share_of_new"), a.get("btm_share_of_new")]}
                      for a, b8 in zip(out["base"], v48["base"])]
    out["weighted_v4_8"] = v48.get("weighted")
    out["idle_power_end_weighted_v4_8"] = v48.get("idle_power_end_weighted")
    out["who_binds_v4_8"] = v48.get("who_binds", {}).get("weighted")
v47_path = os.path.join(HERE, "results", "gap_results_v4_7.json")
if os.path.exists(v47_path):
    v47 = json.load(open(v47_path))
    out["vs_v4_7"] = [{"year": a["year"], "grid_p50": [b7["grid"][1], a["grid"][1]],
                       "grid_p10_p90": [[b7["grid"][0], b7["grid"][2]], [a["grid"][0], a["grid"][2]]],
                       "power_ai_p50": [b7["power_ai"][1], a["power_ai"][1]],
                       "gap_p50": [b7["gap"][1], a["gap"][1]], "gap_p10_p90": [[b7["gap"][0], b7["gap"][2]], [a["gap"][0], a["gap"][2]]],
                       "cum_gap_p50": [b7["cum_gap"][1], a["cum_gap"][1]], "p_chips_bind": [b7["p_chips_bind"], a["p_chips_bind"]],
                       "energized_p50": [b7["energized"][1], a["energized"][1]],
                       "idle_chips_end_p50": [b7["idle_chips_end"][1], a["idle_chips_end"][1]],
                       "idle_power_end_p50": [b7["idle_power_end"][1], a["idle_power_end"][1]],
                       "idle_power_end_p90": [b7["idle_power_end"][2], a["idle_power_end"][2]],
                       "p_idle_power_end": [b7["p_idle_power_end"], a["p_idle_power_end"]]}
                      for a, b7 in zip(out["base"], v47["base"])]
    out["weighted_v4_7"] = v47.get("weighted")
    out["idle_power_end_weighted_v4_7"] = v47.get("idle_power_end_weighted")
    out["who_binds_v4_7"] = v47.get("who_binds", {}).get("weighted")
v46_path = os.path.join(HERE, "results", "gap_results_v4_6.json")
if os.path.exists(v46_path):
    v46 = json.load(open(v46_path))
    out["vs_v4_6"] = [{"year": a["year"], "btm_load_p50": [b6["btm_load"][1], a["btm_load"][1]],
                       "total_on_p50": [b6["total_on"][1], a["total_on"][1]],
                       "power_ai_p50": [b6["power_ai"][1], a["power_ai"][1]],
                       "power_ai_p10_p90": [[b6["power_ai"][0], b6["power_ai"][2]], [a["power_ai"][0], a["power_ai"][2]]],
                       "dc_p50": a["dc"][1], "ob_p50": a["ob"][1],
                       "gap_p50": [b6["gap"][1], a["gap"][1]], "gap_p10_p90": [[b6["gap"][0], b6["gap"][2]], [a["gap"][0], a["gap"][2]]],
                       "cum_gap_p50": [b6["cum_gap"][1], a["cum_gap"][1]], "p_chips_bind": [b6["p_chips_bind"], a["p_chips_bind"]],
                       "energized_p50": [b6["energized"][1], a["energized"][1]],
                       "idle_chips_end_p50": [b6["idle_chips_end"][1], a["idle_chips_end"][1]],
                       "idle_power_end_p50": [b6["idle_power_end"][1], a["idle_power_end"][1]],
                       "idle_power_end_p90": [b6["idle_power_end"][2], a["idle_power_end"][2]],
                       "p_idle_power_end": [b6["p_idle_power_end"], a["p_idle_power_end"]]}
                      for a, b6 in zip(out["base"], v46["base"])]
    out["weighted_v4_6"] = v46.get("weighted")
    out["idle_power_end_weighted_v4_6"] = v46.get("idle_power_end_weighted")
    out["who_binds_v4_6"] = v46.get("who_binds", {}).get("weighted")
    out["scenarios_v4_6_gap_p_2027_2028"] = {n: [[r["gap"][1], r["p_chips_bind"]] for r in rows[1:3]] + [rows[2]["cum_gap"][1]]
                                             for n, rows in v46["scenarios"].items()}
v44_path = os.path.join(HERE, "results", "gap_results_v4_4.json")
if os.path.exists(v44_path):
    v44 = json.load(open(v44_path))
    out["vs_v4_4"] = [{"year": a["year"], "power_ai_p50": [b4["power_ai"][1], a["power_ai"][1]],
                       "power_ai_p10_p90": [[b4["power_ai"][0], b4["power_ai"][2]], [a["power_ai"][0], a["power_ai"][2]]],
                       "gap_p50": [b4["gap"][1], a["gap"][1]], "gap_p10_p90": [[b4["gap"][0], b4["gap"][2]], [a["gap"][0], a["gap"][2]]],
                       "cum_gap_p50": [b4["cum_gap"][1], a["cum_gap"][1]], "p_chips_bind": [b4["p_chips_bind"], a["p_chips_bind"]],
                       "energized_p50": [b4["energized"][1], a["energized"][1]],
                       "idle_chips_end_p50": [b4["idle_chips_end"][1], a["idle_chips_end"][1]],
                       "idle_power_end_p50": [b4["idle_power_end"][1], a["idle_power_end"][1]],
                       "idle_power_end_p90": [b4["idle_power_end"][2], a["idle_power_end"][2]],
                       "p_idle_power_end": [b4["p_idle_power_end"], a["p_idle_power_end"]]}
                      for a, b4 in zip(out["base"], v44["base"])]
    out["weighted_v4_4"] = v44.get("weighted")
    out["idle_power_end_weighted_v4_4"] = v44.get("idle_power_end_weighted")
    out["who_binds_v4_4"] = v44.get("who_binds", {}).get("weighted")
    out["scenarios_v4_4_gap_p_2027_2028"] = {n: [[r["gap"][1], r["p_chips_bind"]] for r in rows[1:3]] + [rows[2]["cum_gap"][1]]
                                             for n, rows in v44["scenarios"].items()}
v43_path = os.path.join(HERE, "results", "gap_results_v4_3.json")
if os.path.exists(v43_path):
    v43 = json.load(open(v43_path))
    out["vs_v4_3"] = [{"year": a["year"], "chip_us_p50": [b3["chip_us"][1], a["chip_us"][1]],
                       "chip_us_p10_p90": [[b3["chip_us"][0], b3["chip_us"][2]], [a["chip_us"][0], a["chip_us"][2]]],
                       "gap_p50": [b3["gap"][1], a["gap"][1]], "gap_p10_p90": [[b3["gap"][0], b3["gap"][2]], [a["gap"][0], a["gap"][2]]],
                       "cum_gap_p50": [b3["cum_gap"][1], a["cum_gap"][1]], "p_chips_bind": [b3["p_chips_bind"], a["p_chips_bind"]],
                       "energized_p50": [b3["energized"][1], a["energized"][1]],
                       "idle_chips_end_p50": [b3["idle_chips_end"][1], a["idle_chips_end"][1]],
                       "idle_power_end_p50": [b3["idle_power_end"][1], a["idle_power_end"][1]],
                       "idle_power_end_p90": [b3["idle_power_end"][2], a["idle_power_end"][2]]}
                      for a, b3 in zip(out["base"], v43["base"])]
    out["weighted_v4_3"] = v43.get("weighted")
    out["who_binds_v4_3"] = v43.get("who_binds", {}).get("weighted")
    out["scenarios_v4_3_gap_p_2027_2028"] = {n: [[r["gap"][1], r["p_chips_bind"]] for r in rows[1:3]] + [rows[2]["cum_gap"][1]]
                                             for n, rows in v43["scenarios"].items()}
v42_path = os.path.join(HERE, "results", "gap_results_v4_2.json")
if os.path.exists(v42_path):
    v42 = json.load(open(v42_path))
    out["vs_v4_2"] = [{"year": a["year"], "grid_p50": [b2["grid"][1], a["grid"][1]], "total_on_p50": [b2["total_on"][1], a["total_on"][1]],
                       "power_ai_p50": [b2["power_ai"][1], a["power_ai"][1]], "gap_p50": [b2["gap"][1], a["gap"][1]],
                       "gap_p10_p90": [[b2["gap"][0], b2["gap"][2]], [a["gap"][0], a["gap"][2]]],
                       "cum_gap_p50": [b2["cum_gap"][1], a["cum_gap"][1]], "p_chips_bind": [b2["p_chips_bind"], a["p_chips_bind"]],
                       "energized_p50": [b2["energized"][1], a["energized"][1]], "idle_chips_end_p50": [b2["idle_chips_end"][1], a["idle_chips_end"][1]],
                       "idle_power_end_p50": [b2["idle_power_end"][1], a["idle_power_end"][1]]}
                      for a, b2 in zip(out["base"], v42["base"])]
    out["weighted_v4_2"] = v42.get("weighted")
    out["who_binds_v4_2"] = v42.get("who_binds", {}).get("weighted")
v41_path = os.path.join(HERE, "results", "gap_results_v4_1.json")
if os.path.exists(v41_path):
    v41 = json.load(open(v41_path))
    out["vs_v4_1"] = [{"year": a["year"], "chip_global_p50": [b1["chip_global"][1], a["chip_global"][1]],
                       "chip_us_p50": [b1["chip_us"][1], a["chip_us"][1]], "gap_p50": [b1["gap"][1], a["gap"][1]],
                       "gap_p10_p90": [[b1["gap"][0], b1["gap"][2]], [a["gap"][0], a["gap"][2]]],
                       "cum_gap_p50": [b1["cum_gap"][1], a["cum_gap"][1]], "p_chips_bind": [b1["p_chips_bind"], a["p_chips_bind"]]}
                      for a, b1 in zip(out["base"], v41["base"])]
    out["weighted_v4_1"] = v41.get("weighted")
v40_path = os.path.join(HERE, "results", "gap_results_v4_0.json")
if os.path.exists(v40_path):
    v40 = json.load(open(v40_path))
    out["vs_v4_0"] = [{"year": a["year"], "chip_global_p50": [b0["chip_global"][1], a["chip_global"][1]],
                       "chip_us_p50": [b0["chip_us"][1], a["chip_us"][1]], "gap_p50": [b0["gap"][1], a["gap"][1]],
                       "cum_gap_p50": [b0["cum_gap"][1], a["cum_gap"][1]], "p_chips_bind": [b0["p_chips_bind"], a["p_chips_bind"]]}
                      for a, b0 in zip(out["base"], v40["base"])]
    out["weighted_v4_0"] = v40.get("weighted")
with open(os.path.join(HERE, "results", "gap_results_v4.json"), "w") as f:
    json.dump(out, f, indent=1)

print(f"{'yr':<5}{'chips global':<20}{'chips US':<20}{'grid':<20}{'btm load':<18}{'power AI':<20}{'gap':<22}{'cum p50':<9}{'P(chips)':<9}btm/new")
for r in b:
    print(f"{r['year']:<5}{str(r['chip_global']):<20}{str(r['chip_us']):<20}{str(r['grid']):<20}{str(r['btm_load']):<18}{str(r['power_ai']):<20}{str(r['gap']):<22}{r['cum_gap'][1]:<9}{r['p_chips_bind']:<9}{r['btm_share_of_new']}")
print()
for name, rows in out["scenarios"].items():
    print(f"{name:<22}", "  ".join(f"{r['year']}: gap {r['gap'][1]:>5} P {r['p_chips_bind']:.2f}" for r in rows[:3]), "| cum28", rows[2]["cum_gap"][1])
print(out["checks"])
print("weighted P(chips bind):", out["weighted"], "| v3:", out["weighted_v3"])
for n in HYB_CASES:
    print(f"  {n:<14}", [(r["year"], r["total_on"][1], r["dc"][1], r["gap"][1], r["p_chips_bind"], r["cum_gap"][1]) for r in out["scenarios"][n]])
print("v3 -> v4 (chip_us p50, gap p50, cum gap p50, P(chips bind)):")
for r in out["vs_v3"]:
    print(" ", r)
if "vs_v4_0" in out:
    print("v4.0 -> now:", "weighted", out["weighted_v4_0"], "->", out["weighted"])
    for r in out["vs_v4_0"]:
        print(" ", r)
if "vs_v4_1" in out:
    print("v4.1 -> now:", "weighted", out["weighted_v4_1"], "->", out["weighted"])
    for r in out["vs_v4_1"]:
        print(" ", r)
if "vs_v4_10" in out:
    print("v4.10 -> v4.11:", "weighted", out["weighted_v4_10"], "->", out["weighted"])
    for r in out["vs_v4_10"]:
        print(" ", r)
    print("idle power end weighted v4.10 -> v4.11:", out["idle_power_end_weighted_v4_10"], "->", out["idle_power_end_weighted"])
    print("who binds (weighted) v4.11:", out["who_binds"]["weighted"])
    for n in WS22_CASES:
        print(f"  {n:<26}", [(r["year"], r["chip_us"][1], r["gap"][1], r["p_chips_bind"], r["cum_gap"][1], r["idle_chips_end"][1], r["idle_power_end"], r["p_idle_power_end"]) for r in out["scenarios"][n][3:]])
if "vs_v4_9" in out:
    print("v4.9 -> now:", "weighted", out["weighted_v4_9"], "->", out["weighted"])
    for r in out["vs_v4_9"]:
        print(" ", r)
    print("idle power end weighted v4.9 -> now:", out["idle_power_end_weighted_v4_9"], "->", out["idle_power_end_weighted"])
    print("who binds (weighted) now:", out["who_binds"]["weighted"])
    for n in WS21_CASES:
        print(f"  {n:<30}", [(r["year"], r["chip_global"][1], r["chip_us"][1], r["gap"][1], r["p_chips_bind"], r["cum_gap"][1], r["idle_chips_end"][1], r["idle_power_end"], r["p_idle_power_end"]) for r in out["scenarios"][n][3:]])
if "vs_v4_8" in out:
    print("v4.8 -> now:", "weighted", out["weighted_v4_8"], "->", out["weighted"])
    for r in out["vs_v4_8"]:
        print(" ", r)
    print("idle power end weighted v4.8 -> now:", out["idle_power_end_weighted_v4_8"], "->", out["idle_power_end_weighted"])
    print("who binds (weighted) v4.8:", out["who_binds_v4_8"])
    print("who binds (weighted) now:", out["who_binds"]["weighted"])
    for n in WS20_CASES:
        print(f"  {n:<28}", [(r["year"], r["btm_load"][1], r["total_on"][1], r["gap"][1], r["p_chips_bind"], r["cum_gap"][1], r["idle_power_end"], r["p_idle_power_end"]) for r in out["scenarios"][n][2:]])
if "vs_v4_7" in out:
    print("v4.7 -> now:", "weighted", out["weighted_v4_7"], "->", out["weighted"])
    for r in out["vs_v4_7"]:
        print(" ", r)
    print("idle power end weighted v4.7 -> now:", out["idle_power_end_weighted_v4_7"], "->", out["idle_power_end_weighted"])
    for n in WS19_CASES:
        print(f"  {n:<18}", [(r["year"], r["grid"][1], r["gap"][1], r["p_chips_bind"], r["cum_gap"][1], r["idle_power_end"]) for r in out["scenarios"][n][3:]])
if "vs_v4_6" in out:
    print("v4.6 -> v4.7:", "weighted", out["weighted_v4_6"], "->", out["weighted"])
    for r in out["vs_v4_6"]:
        print(" ", r)
    print("who binds (weighted) v4.6:", out["who_binds_v4_6"])
    print("who binds (weighted) v4.7:", out["who_binds"]["weighted"])
    print("idle power end weighted v4.6 -> v4.7:", out["idle_power_end_weighted_v4_6"], "->", out["idle_power_end_weighted"])
    for n in WS16_CASES:
        print(f"  {n:<18}", [(r["year"], r["gap"][1], r["p_chips_bind"], r["btm_load"][1], r["dc"][1], r["cum_gap"][1]) for r in out["scenarios"][n]])
if "vs_v4_5" in out:
    print("v4.5 -> now:", "weighted", out["weighted_v4_5"], "->", out["weighted"])
    for r in out["vs_v4_5"]:
        print(" ", r)
    print("who binds (weighted) v4.5:", out["who_binds_v4_5"])
    print("who binds (weighted) now:", out["who_binds"]["weighted"])
    print("idle power end weighted v4.5 -> now:", out["idle_power_end_weighted_v4_5"], "->", out["idle_power_end_weighted"])
if "vs_v4_4" in out:
    print("v4.4 -> now:", "weighted", out["weighted_v4_4"], "->", out["weighted"])
    for r in out["vs_v4_4"]:
        print(" ", r)
    print("who binds (weighted) v4.4:", out["who_binds_v4_4"])
    print("who binds (weighted) now:", out["who_binds"]["weighted"])
    print("who binds (base) now:", out["who_binds"]["base"])
    print("idle power end weighted v4.4 -> now:", out["idle_power_end_weighted_v4_4"], "->", out["idle_power_end_weighted"])
    for r in b:
        print("  ", r["year"], "AI share", r["ai_share"], "lag credit", r["lag_credit"], "reuse", r["reuse"], "power_ai", r["power_ai"])
if "vs_v4_3" in out:
    print("v4.3 -> now:", "weighted", out["weighted_v4_3"], "->", out["weighted"])
    for r in out["vs_v4_3"]:
        print(" ", r)
if "vs_v4_2" in out:
    print("v4.2 -> now:", "weighted", out["weighted_v4_2"], "->", out["weighted"])
    for r in out["vs_v4_2"]:
        print(" ", r)
    print("who binds (weighted) v4.2:", out["who_binds_v4_2"])
    print("who binds (weighted) now:", out["who_binds"]["weighted"])
