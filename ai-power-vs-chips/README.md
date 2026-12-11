# US AI power build-out vs. chip supply, 2026–2030

This folder holds the model, the site data and the government data behind the
research doc "US AI power build-out vs. chip supply chain, 2026–2030"
(Claude doc, private: https://claude.ai/artifact/R99aBXCYACC5Cx6ohLAihD).

## What the model does

- Unit: new US facility GW per calendar year. Facility GW = IT GW × PUE of 1.2.
- Chips: global chip-fillable GW × US share × power-capping factor.
- Power: grid GW energized + on-site (behind-the-meter, BTM) nameplate ÷ 1.5,
  then × AI share × install-lag credit, + reused MW.
- Gap = chips − power. Positive: power binds. Negative: chips bind.
- Monte Carlo with 200,000 draws. Shocks carry across years (AR(1)); chip and
  power shocks correlate. Seeds are fixed, so the results reproduce exactly.
- All inputs are analyst estimates built from cited anchors. The doc gives the
  anchors, sources and dates.

## What the government data adds (2026-12-09)

Five lenses test our power path from the bottom up: grid-operator load
forecasts (PJM, MISO, ERCOT), EIA's Short-Term Energy Outlook, EIA-861M state
meter data, Census construction spending and EIA-860M planned plants. They
agree with the model on where power is short (Texas, PJM, MISO in 2028). They
do not agree on the pace: meters, the STEO and Census show about half of it so
far. Model v3 keeps the v2 base and adds two cases:

| Case | Grid power vs base, 2026–2030 | P(chips bind) 2026 / 2027 / 2028 |
|---|---|---|
| Base (v2, unchanged) | 1.00 each year | 24% / 64% / 83% |
| ERCOT pause to mid-2027 | 0.88, 0.88, 1.07, 1, 1 | 6% / 49% / 87% |
| Power at the government pace | 0.75, 0.70, 0.80, 0.85, 0.85 | 1% / 23% / 71% |
| Weighted: 70% base, 30% government pace | — | 17% / 52% / 79% |

`gov/out/gov_ledger.json` sets Epoch's frontier campuses and chips against
EIA-860M firm plants (gas and nuclear), EIA-861M meters and PJM's large-load
adjustments, by grid region.

## What the OpenRouter data adds (2026-12-09)

OpenRouter's "State of AI 2026" (data through 2026-11-30) is a demand check. It
changes no model input. `demand/openrouter_bridge.py` turns the report's
figures into a rough bridge from tokens to dollars, GPUs and megawatts:

| Measure | Result [E] |
|---|---|
| Growth, week of Jan 5 to week of Nov 23 | paid tokens 52×, paid spend 8.4× (report); compute about 6–12× (ours) |
| Late-November run-rate | $1.1–1.6B a year of spend; 20,000–90,000 H100e; 17–150 MW (central about 54 MW) |
| Size against new US AI capacity in 2026 (about 20 GW) | 0.1–0.8% (central about 0.3%) |
| Price elasticity of paid tokens | about −2.2 (Jan–Nov); about −1.0 (Oct 5 to Nov 23, the spend pause) |
| One agentic token, in cached-input units | 4.5 (Dec–Jan) to 1.9 (Nov); re-reading cached context is now 47% of the cost |

The report's figures come from its text only: openrouter.ai was not reachable
from our network, so they are not checked against its chart data. They carry
the label F, secondary. The assumptions (paid share, margins, GPU-hour prices,
active parameters, kW per GPU) are ours and sit in the inputs file.

## What the Census import data add (2026-12-10)

Supply-chain workstream 1. Census FT-900 releases, January 2022 to October 2026.

| Result | Value |
|---|---|
| Net imports of computers, parts, chips and telecom gear, October 2026 | $85.6B a month, 6.4x the 2023 average [F] |
| AI hardware arriving in the US in 2026 | about 20 GW (range 13-30) [E]; model: chips 20.8, power 18.7 |
| Arrival pace, October 2026 | about 30 GW a year at 2026 prices, 25 at Vera Rubin prices [E] |
| Power gear imports, October 2026 vs 2023 | 1.4x, against 4.5x for AI hardware [F] |
| Duty paid in 2026 | computers and electronics 1.6%; electrical equipment 13.8%; machinery 12.6% [F] |
| Taiwan plus Mexico share of advanced-technology imports, Jan-Oct 2026 | 38% ($425B of $1,115B) [F] |

## What the accelerator count adds (2026-12-10)

Supply-chain workstream 2. Epoch AI chip-sales data (CC BY 4.0) for 2024-2026, vendor plans for 2027.
Facility GW = chip power x 1.9, the model's basis. Non-China vendors.

| Result | Value |
|---|---|
| 2026 shipped | 12.7M accelerators, 27.9 GW (model: 28) [E] |
| 2027 plan | 18.7M accelerators, 50.1 GW (46.0-54.6) [E]; model: 44 (37-53) |
| 2027 by vendor | Nvidia 28.2, Google TPU 9.8, Amazon 4.7, AMD 3.6, other ASICs 3.6 GW [E] |
| Nvidia check | FY28 data-center revenue ~$693B / $22-27B per GW = 28 GW (27-30) [E] |
| CoWoS use | 95% in 2026; 83% (73-94%) in 2027; P(CoWoS binds 2027) ~2% [E] |
| HBM needed | 2.9 EB (2026) -> 4.9 EB (2027), +71% [E]; tested in workstream 3 |
| 2028 | packaging capacity ~83 GW (75-91) and vendor plans 76-116 GW, against ~46 GW in the model and SemiAnalysis [E] |

## What the HBM count adds (2026-12-10)

Supply-chain workstream 3. HBM supply by maker (wafers x bits per wafer) against
the workstream-2 product plan, on a shipment basis (pipeline, assembly loss,
China, stock). 20,000 draws. 1 EB = 1 billion GB.

| Result | Value |
|---|---|
| 2026 HBM shipped | 4.27 EB (4.14-4.41): TrendForce supply and SemiAnalysis demand, blended [E] |
| 2026 bridge | 2.89 EB in the chips we count; 0.62 pipeline and loss; 0.11 China; 0.16 stock; 0.48 (0.24-0.73) not explained [E] |
| 2027 supply | 6.63 EB (6.17-7.11), +55%: SK hynix 3.12, Samsung 2.20, Micron 1.28 [E] |
| 2027 need, shipment basis | 6.27 EB (5.76-6.82), +47%; content in chips 4.86 EB, +68% [E] |
| 2027 balance | surplus of 5.5% of need at the median (p10-p90: 17% surplus to 5% short); P(short) 0.25; P(short > 10%) 0.02 [E] |
| 2027 ceilings, facility GW | HBM at plan specs 53 (48-58); with an 8-high shift 59 (53-65); CoWoS 61 (54-67); plan 50 [E] |
| Price | $15/GB in 2026 to $31.5/GB in 2027; HBM revenue $64B to $208B; about $80B more spend from price alone [E] |
| Who pays | HBM cost per facility GW: Rubin $1.1B to $2.3B (+4% on IT cost); custom ASICs $1.9B to $4.4B (+21%) [E] |
| 2028 | supply 9.3 EB (8.5-10.1); GW cap 74 (65-84) with 12-high, 106 (90-125) with 8-high, against ~46 in the model [E] |

The 0.48 EB that the 2026 bridge does not explain is about 17% of our count. If
it sits in chips that Epoch does not list, 2026 chips were about 32 GW (30-34),
not 28. Model v4 puts only about a quarter of it in chips (+1.1 GW): the rest is
more likely HBM4 build-ahead and stock. The WS2 Nvidia revenue check (21 vs 17.6
GW) used $18.5B of Nvidia revenue per GW; on units, Nvidia earns about $21-22B
per GW, and then revenue fits the count.

## What the substrate check adds (2026-12-10)

Supply-chain workstream 4. ABF film, T-glass and FC-BGA substrate capacity by
maker; facts in `supply/substrates/inputs/substrate_facts.json`, model ranges in
`model/inputs/chip_inputs_v4.json` (block `substrate`).

| Result | Value |
|---|---|
| 2027 substrate and T-glass ceiling | 45.8 GW (40.1-52.2) of facility power, worldwide [E] |
| Against other 2027 limits | purchases after execution 46.7; HBM 57 (with part of the 8-high lever); CoWoS 61; vendor plans 50 [E] |
| Which limit sets 2027 | substrates 55% of runs, purchases 43%, HBM 1%, CoWoS under 1% [E] |
| P(substrates below vendor plans) | 79% [E] |
| Tighter of the two | T-glass in 59% of runs: Nittobo (about 90% share) adds capacity only from mid-2027 [F2] |
| 2028 substrate ceiling | 65.5 GW (55.4-77.5), above the ~46 GW that buyers fund [E] |
| 2027 chips across input cases | 41.0 (T-glass slow) to 45.9 (substrates and T-glass both fast) [E] |

With the N3 logic cap in the model (v4.1, below), substrates set the 2027 level
in 40% of runs, and the input cases give 40.8 (T-glass slow) to 44.2 (both fast):
when substrates deliver, N3 logic caps 2027 instead.

## What the N3 logic check adds (2026-12-11)

Supply-chain workstream 4b. TSMC N3 and N2 wafer starts by month, the AI share
of them, and the logic wafers that each accelerator and its system silicon
(host CPUs, switches, NICs, optical DSPs) need. Inputs with sources in
`supply/logic_wafers/inputs/logic_inputs.json`; model
`supply/logic_wafers/build_logic.py`; output `supply/logic_wafers/out/logic_balance.json`.

| Result | Value |
|---|---|
| N3 wafer starts | 1.87M in 2026, 2.49M in 2027, 2.86M in 2028; about 185k a month at end-2026 and 222k at end-2027 (TrendForce anchors) [F/E] |
| AI share of N3 | 58% in 2026 and 86% in 2027 (SemiAnalysis) [F] |
| AI N3 starts for 2027 shipments | 1.75M (1.67-1.83) with a 4-month lag, plus about 0.07M dies banked in 2026 [E] |
| N3 that the 50 GW plan needs | 1.93M at the trackers' per-wafer figures: 1.52M for accelerators, 0.40M for system silicon. 42.9 GW of the plan is on N3 or N2; 7.2 GW is B300 on 4nm [E] |
| Why it is tight | N3-dependent GW grows 4.2x (10.3 GW in 2026 to 42.9 in the plan) while AI N3 starts for shipments grow 2.5x: Nvidia moves from Blackwell on 4nm to Rubin on N3 [E] |
| 2027 logic ceiling | 46.1 GW (41.8-50.6) of facility power, worldwide; below the 50 GW plan in 85% of runs [E] |
| Cases | trackers' figures only 45.7; all of the 2026 excess counted as need 35.1 (too low against TSMC's CoWoS plan); none of it, with the 2027 yield gain, 50.6 [E] |
| What moves it | wafers per GW, not TSMC capacity: Rubin at 10 per wafer 50.2; all per-wafer figures x1.5 53.1; system silicon x1.5 43.7, x0.5 48.5; N3 slow or fast 46.0-46.2; lag 3-6 months 44.9-46.8 [E] |
| 2028 logic ceiling | 61.9 GW (54.1-70.3); below the 65.5 GW substrate ceiling in 64% of runs [E] |

The 2026 calibration is the open question. On the trackers' per-wafer figures,
the chips Epoch counts in 2026 needed about 0.51M N3 wafers, but about 0.71M AI
N3 wafers were started for them (SemiAnalysis's share). If all of that excess
is real need per chip, 2027 logic carries only 35 GW. In 2026, CoWoS was the
limit (95% used, WS2), so most of the excess is more likely dies that waited
for packaging; the model counts 0-80% of it as need (mode 30%) and carries part
of the rest into 2027 as a die bank. Textbook die yields give two to three times
more packages per wafer than the trackers; the model keeps the trackers' figures.

## Model v4: the chip side, counted bottom-up (2026-12-10)

`model/chip_inputs_v4.py` turns workstreams 2-4 into chip inputs;
`model/gap_model_v4.py` runs them with the v3 power side and the same seed, so
the change from v3 comes from the inputs, not from noise. The case
`v3_chip_inputs` reproduces v3.

| Year | Global chips, GW (v3 → v4) | US chips, GW | Gap, GW | P(chips bind) | Weighted (30% government pace) |
|---|---|---|---|---|---|
| 2026 | 28.0 → 29.3 | 20.8 → 21.7 | +2.0 → +3.0 | 24% → 11% | 17% → 8% |
| 2027 | 44.0 → 44.1 | 30.0 → 30.0 | −2.6 → −2.9 | 64% → 66% | 52% → 53% |
| 2028 | 46.3 → 46.1 | 29.3 → 29.2 | −9.6 → −9.8 | 83% → 85% | 79% → 81% |

2027: vendor plans of 50 GW, less execution slips by vendor (Nvidia 96%,
Google 99%, Amazon 94%, AMD 84%, other ASICs 79% at the median) and a 10%
chance of a demand shock, give 46.7 GW of purchases; the substrate ceiling cuts
that to 44.1 (39.1-49.1). 2028: supply could carry 65-83 GW, so money sets the
level; v3's growth is kept and the median stays near SemiAnalysis's 45.6 GW.

Chip cases (US gap p50, GW, and P(chips bind); 2027 / 2028):

| Case | What changes | 2027 | 2028 | Cumulative to end-2028 |
|---|---|---|---|---|
| Base | — | −2.9 (66%) | −9.8 (85%) | −10.0 |
| `chips_up` | buyers take all that HBM, CoWoS and substrates allow in 2027 (45.3 GW); 2028 growth 1.15 | −2.1 (61%) | −6.3 (74%) | −5.6 |
| `chips_at_capacity_2028` | as `chips_up` in 2027; 2028 at the substrate ceiling, the lowest supply ceiling (65.5 GW, 55-77) | −2.1 (61%) | +2.2 (42%) | +2.9 |
| `substrates_deliver` | upper bound: no substrate cap in 2027 (49.7 GW); 2028 at the HBM 12-high ceiling (74.3 GW) | +1.0 (45%) | +7.6 (25%) | +11.3 |

So even if buyers fund all that supply can make, 2028 is near balance (+2 GW),
because substrates cap it near 65 GW. Power binds hard again only if substrates
also deliver. (Until 2026-12-11 `chips_at_capacity_2028` held what is now
`substrates_deliver`.) These are v4.0 numbers; v4.1 follows.

## Model v4.1: N3 logic inside the chip model (2026-12-11)

`model/chip_inputs_v4.py` now caps 2027 chips at the lowest of purchases, HBM,
CoWoS, substrates and N3/N2 logic, and the capacity cases use the lower of the
2028 substrate and logic ceilings. The v4.0 outputs are kept in
`model/results/chip_inputs_v4_0.json` and `model/results/gap_results_v4_0.json`.

| Year | Global chips, GW (v4.0 → v4.1) | US chips, GW | Gap, GW | P(chips bind) | Weighted (30% government pace) |
|---|---|---|---|---|---|
| 2026 | 29.3 → 29.3 | 21.7 → 21.7 | +3.0 → +3.0 | 11% → 11% | 8% → 8% |
| 2027 | 44.1 → 43.1 | 30.0 → 29.3 | −2.9 → −3.5 | 66% → 69% | 53% → 57% |
| 2028 | 46.1 → 45.1 | 29.2 → 28.5 | −9.8 → −10.5 | 85% → 87% | 81% → 84% |
| 2029 | 49.7 → 48.6 | 29.9 → 29.2 | −13.6 → −14.2 | 85% → 87% | 84% → 85% |
| 2030 | 53.6 → 52.4 | 30.9 → 30.2 | −16.6 → −17.3 | 84% → 86% | 83% → 84% |

Which limit sets 2027: substrates in 40% of runs, N3 logic 34%, purchases 26%,
HBM and CoWoS under 1%. The lowest physical ceiling is 43.8 GW (39.6-48.1) and
sits below purchases (46.7) in 74% of runs. Substrates and logic bind at about
the same level, so lifting one of them adds little: 2027 is 44.5 GW without the
substrate cap, 44.1 without the logic cap and 46.6 without both.

Chip cases (US gap p50, GW, and P(chips bind); 2027 / 2028):

| Case | What changes | 2027 | 2028 | Cumulative to end-2028 |
|---|---|---|---|---|
| Base | — | −3.5 (69%) | −10.5 (87%) | −11.3 |
| `chips_up` | buyers take all that supply allows in 2027 (43.7 GW); 2028 growth 1.15 | −3.1 (67%) | −7.4 (78%) | −7.7 |
| `chips_at_capacity_2028` | as `chips_up` in 2027; 2028 at the lower of the substrate and logic ceilings (59.6 GW, 52-67) | −3.1 (67%) | −1.7 (56%) | −2.0 |
| `substrates_deliver` | substrates stop binding, N3 logic still caps: 2027 45.7 GW; 2028 at the logic ceiling (62 GW) | −1.7 (60%) | −0.1 (50%) | +0.9 |
| `supply_delivers` | upper bound (the v4.0 `substrates_deliver`): no substrate or logic cap; 2027 49.7 GW; 2028 at the HBM 12-high ceiling (74.3 GW) | +1.0 (45%) | +7.6 (25%) | +11.3 |

So if buyers fund all that supply can make, 2028 is now a coin flip (−1.7 GW,
chips short in 56% of runs), not +2.2 GW. Power binds clearly in 2028 only if
substrates and N3 both deliver.

## Files

| Path | What it is |
|---|---|
| `model/gap_model_v1.py` | Version 1 (2026-12-06) |
| `model/gap_model_v2.py` | Version 2 (2026-12-08): SemiAnalysis's Nov 13 chip cut, faster BTM ramp, scenarios with common random numbers |
| `model/gap_model_v3.py` | Version 3 (2026-12-09): v2 base, plus the ERCOT-pause and government-pace cases and a weighted view |
| `model/gap_model_v4.py` | Version 4.1 (2026-12-11; v4.0 2026-12-10): v3 power side; chip inputs from the supply-chain workstreams; cases `v3_chip_inputs`, `chips_at_capacity_2028`, `substrates_deliver` and (v4.1) `supply_delivers` |
| `model/chip_inputs_v4.py` | Builds the v4 chip inputs: 2026 count and checks, 2027 plan x execution x demand shock, capped by HBM, CoWoS, substrate and (v4.1) N3/N2 logic ceilings; 2028 substrate, logic and capacity ceilings |
| `model/inputs/chip_inputs_v4.json` | Inputs for the script above, each with its basis and label |
| `model/results/` | Model outputs (JSON) |
| `sites/fetch_epoch.sh` | Downloads Epoch AI's data-center data (CC BY 4.0) |
| `sites/epoch_sites.py` | Builds a per-site table of US AI campuses |
| `sites/site_rollup.py` | Rolls the sites up by grid region and buyer group |
| `sites/site_detail.py` | Named-chip coverage per site and "MW with no named chips" |
| `sites/epoch_explore.py` | Quick look at the Epoch files |
| `sites/out/` | Derived site tables (Epoch data as of 2026-12) |
| `gov/fetch_gov.sh` | Downloads the EIA, Census, PJM, MISO, ERCOT and Texas PUC files |
| `gov/eia_region.py` | EIA-860M: planned and recent plants by region, year and technology |
| `gov/eia_dc.py` | EIA-860M: plants whose names or notes tie them to data centers |
| `gov/eia861m_states.py` | EIA-861M: load growth by state (average MW, trailing 12 months) |
| `gov/steo_sales.py` | EIA STEO: retail sales by sector and the implied change in average load |
| `gov/census_dc.py` | Census C30: data-center construction spending |
| `gov/pjm_b9b.py` | PJM 2026 load forecast, Table B-9b: large-load adjustments by zone |
| `gov/gov_ledger.py` | Region ledger: campuses and chips vs firm plants, meters and PJM adjustments |
| `gov/eia_peek.py`, `gov/pjm_ll.py`, `gov/pjm_mid.py` | Helpers that print a quick look at a file |
| `gov/inputs/manual_facts.json` | Facts read by hand from PDFs and filings, each with its source and a label (F fact, F2 secondary, E estimate) |
| `gov/out/` | Outputs of the scripts above (data downloaded on 2026-12-09) |
| `demand/openrouter_bridge.py` | OpenRouter State of AI 2026: tokens to dollars, GPUs and MW; agentic token cost; price elasticity; spend-pause thresholds |
| `demand/inputs/openrouter_soai2026.json` | The report's figures as stated in its text (F, secondary) and our assumptions (E), each as a low/mid/high list |
| `demand/out/openrouter_bridge.json` | Output of the bridge script |
| `supply/census_imports/fetch_ft900.sh` | Downloads Census FT-900 monthly Excel releases and keeps exhibits 7, 8, 14, 16a and the NAICS exhibit 1 |
| `supply/census_imports/build_series.py` | Monthly series 2022-2026: imports and exports by end-use line, advanced-technology imports by country, NAICS imports and duty |
| `supply/census_imports/arrivals_to_gw.py` | Turns net imports of computers, parts, chips and telecom gear into GW of AI hardware arriving in the US (low/central/high) |
| `supply/census_imports/inputs/arrivals_assumptions.json` | Baseline, accelerator share and $ per GW assumptions (E), with their basis |
| `supply/census_imports/out/` | Monthly series (CSV, JSON) and the GW bridge (Census data through October 2026) |
| `supply/accelerators/fetch_epoch_chips.sh` | Downloads Epoch AI's chip-sales data (CC BY 4.0) |
| `supply/accelerators/epoch_units.py` | Units, chip GW, H100e and cost by product, vendor and year from Epoch; fills late 2026 from stated trends |
| `supply/accelerators/inputs/epoch_fill_assumptions.json` | Late-2026 fill and missing TDPs (E) |
| `supply/accelerators/build_2027.py` | 2027 plan by vendor and product (Monte Carlo), CoWoS wafers needed vs supply, HBM exabytes, Nvidia revenue check, 2028 capacity check |
| `supply/accelerators/inputs/plans_2027.json` | Vendor plans, product mix, chip power, HBM per unit, packages per wafer, with sources and labels |
| `supply/accelerators/out/` | epoch_rollup.json and plan_2027.json |
| `supply/hbm/build_hbm.py` | HBM by maker (Monte Carlo): 2026 anchors and bridge, 2027 supply vs need on a shipment basis, responses (pro rata, 8-high, Nvidia first), GW ceilings vs CoWoS, GB per kW, price and cost per GW, 2028 caps |
| `supply/hbm/inputs/hbm_inputs.json` | TrendForce and SemiAnalysis anchors, maker shares, wafers and bits per wafer, 8-high switch, prices, 2028 growth, each with its source and label |
| `supply/hbm/out/hbm_balance.json` | Output of the HBM script |
| `supply/substrates/inputs/substrate_facts.json` | ABF film, T-glass and substrate-maker facts with sources and dates (workstream 4) |
| `supply/substrates/run_sensitivity.py` | Workstream 4 sensitivity: 2027 chips under each substrate input change; output `supply/substrates/out/sensitivity.txt` |
| `supply/logic_wafers/build_logic.py` | Workstream 4b (Monte Carlo): TSMC N3 and N2 starts by month, AI share, lag to shipments, 2026 calibration, 2027 ceiling at the WS2 plan's mix, 2028 ceiling |
| `supply/logic_wafers/inputs/logic_inputs.json` | N3/N2 capacity anchors, AI shares, packages per wafer, system silicon per package, calibration, each with its source and label |
| `supply/logic_wafers/run_sensitivity.py` | Workstream 4b sensitivity: 2027 and 2028 logic ceilings under one input change at a time; output `supply/logic_wafers/out/sensitivity.txt` |
| `tools/` | Fetch helpers: plain HTTP GET, no browser spoofing |

## How to run

```
pip install numpy pandas openpyxl
python3 model/gap_model_v3.py
bash sites/fetch_epoch.sh data/epoch
python3 -I sites/epoch_sites.py data/epoch sites/out/epoch_us_sites.tsv
python3 -I sites/site_rollup.py sites/out/epoch_us_sites.tsv data/epoch
python3 -I sites/site_detail.py sites/out/epoch_us_sites.tsv data/epoch sites/site_rollup.py sites/out/site_detail.json

bash gov/fetch_gov.sh data/gov
python3 -I gov/eia_region.py data/gov/eia860m/oct2026.xlsx gov/out/eia_region.json
python3 -I gov/eia_dc.py data/gov/eia860m/oct2026.xlsx gov/out/eia_dc_candidates.tsv
python3 -I gov/eia861m_states.py data/gov/eia861m/sales_revenue.xlsx gov/out/eia861m_states.json
python3 -I gov/steo_sales.py data/gov/steo/STEO_m.xlsx gov/out/steo_sales.json
python3 -I gov/census_dc.py data/gov/census/privsatime.xlsx gov/out/census_dc.json
python3 -I gov/pjm_b9b.py data/gov/pjm_zone/total-load-adjustments-breakdown.xlsx gov/out/pjm_b9b.json

# Census imports (supply chain, workstream 1)
supply/census_imports/fetch_ft900.sh data/census_ft900 2201 2610
python3 -I supply/census_imports/build_series.py data/census_ft900 supply/census_imports/out
python3 -I supply/census_imports/arrivals_to_gw.py supply/census_imports/out/census_imports_monthly.json supply/census_imports/inputs/arrivals_assumptions.json supply/census_imports/out/arrivals_gw.json
# Accelerators by product (supply chain, workstream 2)
bash supply/accelerators/fetch_epoch_chips.sh data/epoch_chips
python3 -I supply/accelerators/epoch_units.py data/epoch_chips supply/accelerators/inputs/epoch_fill_assumptions.json supply/accelerators/out/epoch_rollup.json
python3 -I supply/accelerators/build_2027.py supply/accelerators/out/epoch_rollup.json supply/accelerators/inputs/plans_2027.json supply/accelerators/out/plan_2027.json
# HBM by maker (supply chain, workstream 3)
python3 -I supply/hbm/build_hbm.py supply/accelerators/out/plan_2027.json supply/hbm/inputs/hbm_inputs.json supply/hbm/out/hbm_balance.json
# N3/N2 logic wafers (supply chain, workstream 4b); copy the ceilings into the 'logic' block of model/inputs/chip_inputs_v4.json
python3 -I supply/logic_wafers/build_logic.py supply/logic_wafers/inputs/logic_inputs.json supply/accelerators/inputs/plans_2027.json supply/accelerators/out/epoch_rollup.json supply/logic_wafers/out/logic_balance.json
python3 -I supply/logic_wafers/run_sensitivity.py
# Model v4.1: chip inputs from workstreams 2-4b (substrate and logic ceilings inside), then the gap model
python3 -I model/chip_inputs_v4.py supply/accelerators/out/plan_2027.json supply/hbm/out/hbm_balance.json model/inputs/chip_inputs_v4.json model/results/chip_inputs_v4.json
python3 -I model/gap_model_v4.py
# Workstream 4 sensitivity (runs chip_inputs_v4.py once per case)
python3 -I supply/substrates/run_sensitivity.py
python3 -I gov/gov_ledger.py sites/out/epoch_us_sites.tsv sites/site_rollup.py gov/out/eia_region.json gov/out/eia861m_states.json gov/out/pjm_b9b.json gov/out/gov_ledger.json

python3 -I demand/openrouter_bridge.py demand/inputs/openrouter_soai2026.json demand/out/openrouter_bridge.json
```

Epoch and the agencies update their data often, so a new download can give
other numbers. With the files of 2026-12-09, every script above gives the
outputs in this folder byte for byte.

The PDFs (PJM utility notes, MISO forecast, ERCOT and PUC filings) are read by
hand; their numbers are in `gov/inputs/manual_facts.json`. The Georgia PSC site
refused automated requests (HTTP 403), so Georgia figures come from secondary
sources and carry the label F2.

## Data credit

Epoch AI, "AI data centers", https://epoch.ai/data/ai-data-centers, CC BY 4.0.
Grid regions, buyer groups and "MW with no named chips" are our mapping, not Epoch's.
US Energy Information Administration (EIA-860M, EIA-861M, Short-Term Energy
Outlook) and US Census Bureau (construction spending): US government data.
PJM, MISO, ERCOT and the Public Utility Commission of Texas: their published
forecasts and filings, linked in `gov/fetch_gov.sh`.
OpenRouter, "State of AI 2026" (December 2026): figures as stated in the report
text. Patel et al., "POLCA: Power Oversubscription in LLM Cloud Providers"
(Microsoft, https://arxiv.org/abs/2308.12908): inference clusters draw at most
about 80% of their provisioned power.
