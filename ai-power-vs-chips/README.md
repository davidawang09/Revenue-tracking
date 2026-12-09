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

## Files

| Path | What it is |
|---|---|
| `model/gap_model_v1.py` | Version 1 (2026-12-06) |
| `model/gap_model_v2.py` | Version 2 (2026-12-08): SemiAnalysis's Nov 13 chip cut, faster BTM ramp, scenarios with common random numbers |
| `model/gap_model_v3.py` | Version 3 (2026-12-09): v2 base, plus the ERCOT-pause and government-pace cases and a weighted view |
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
python3 -I gov/gov_ledger.py sites/out/epoch_us_sites.tsv sites/site_rollup.py gov/out/eia_region.json gov/out/eia861m_states.json gov/out/pjm_b9b.json gov/out/gov_ledger.json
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
