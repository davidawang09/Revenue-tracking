# US AI power build-out vs. chip supply, 2026–2030

This folder holds the model and the site data behind the research doc
"US AI power build-out vs. chip supply chain, 2026–2030"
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

## Files

| Path | What it is |
|---|---|
| `model/gap_model_v1.py` | Version 1 (2026-12-06) |
| `model/gap_model_v2.py` | Version 2 (2026-12-08): SemiAnalysis's Nov 13 chip cut, faster BTM ramp, scenarios with common random numbers |
| `model/results/` | Model outputs (JSON) |
| `sites/fetch_epoch.sh` | Downloads Epoch AI's data-center data (CC BY 4.0) |
| `sites/epoch_sites.py` | Builds a per-site table of US AI campuses |
| `sites/site_rollup.py` | Rolls the sites up by grid region and buyer group |
| `sites/site_detail.py` | Named-chip coverage per site and "MW with no named chips" |
| `sites/epoch_explore.py` | Quick look at the Epoch files |
| `sites/out/` | Derived site tables (Epoch data as of 2026-12) |
| `tools/` | Fetch helpers: plain HTTP GET, no browser spoofing |

## How to run

```
pip install numpy
python3 model/gap_model_v2.py
bash sites/fetch_epoch.sh data/epoch
python3 -I sites/epoch_sites.py data/epoch sites/out/epoch_us_sites.tsv
python3 -I sites/site_rollup.py sites/out/epoch_us_sites.tsv data/epoch
python3 -I sites/site_detail.py sites/out/epoch_us_sites.tsv data/epoch sites/site_rollup.py sites/out/site_detail.json
```

Epoch updates its data often, so a new download can give other numbers.

## Data credit

Epoch AI, "AI data centers", https://epoch.ai/data/ai-data-centers, CC BY 4.0.
Grid regions, buyer groups and "MW with no named chips" are our mapping, not Epoch's.
