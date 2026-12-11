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
`substrates_deliver`.)

## Files

| Path | What it is |
|---|---|
| `model/gap_model_v1.py` | Version 1 (2026-12-06) |
| `model/gap_model_v2.py` | Version 2 (2026-12-08): SemiAnalysis's Nov 13 chip cut, faster BTM ramp, scenarios with common random numbers |
| `model/gap_model_v3.py` | Version 3 (2026-12-09): v2 base, plus the ERCOT-pause and government-pace cases and a weighted view |
| `model/gap_model_v4.py` | Version 4 (2026-12-10): v3 power side; chip inputs from the supply-chain workstreams; new cases `v3_chip_inputs`, `chips_at_capacity_2028` and `substrates_deliver` |
| `model/chip_inputs_v4.py` | Builds the v4 chip inputs: 2026 count and checks, 2027 plan x execution x demand shock, capped by HBM, CoWoS and substrate ceilings, 2028 substrate ceiling |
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
# Model v4: chip inputs from workstreams 2-4 (substrate ceiling inside), then the gap model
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
