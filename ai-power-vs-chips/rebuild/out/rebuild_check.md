# Rebuild check (WP102), 2026-12-24

Every python line of the README "How to run" block, run from the repo's own inputs by `rebuild/rebuild_check.py`, with the files each script reads and writes traced. Later passes re-run only the lines whose inputs changed.

- Lines: 131; run: 113; skipped: 18; failed: 129.
- Passes: 2. Fixed point: yes.
- Download folders: data/census_ft900 = data/wp102_ft900; data/epoch = data/epoch_20261215; data/epoch_chips = data/epoch_chips_20261218_s17; data/epoch_imports = data/wp102_epoch_imports; data/gov = data/wp102_gov.
- Files that differed from the last commit at the start: 4.

## Files that changed against the tree at the start

| File | Changed by (pass, line, script) | Why (first change) |
|---|---|---|
| `catalog/out/catalog.json` | 1, 89, `catalog/build_catalog.py`; 1, 123, `catalog/build_catalog.py` | cascade: reads `recon/out/mix_check.json`, `sites/out/arrival_base_rates.json`, `sites/out/ontime_backtest.json` |
| `recon/out/mix_check.json` | 1, 67, `recon/mix_check.py` | cascade: reads `sites/out/site_ledger.json` |
| `recon/out/one_sided_run.json` | 1, 109, `recon/one_sided_run.py` | cascade: reads `sites/out/arrival_base_rates.json` |
| `recon/out/one_sided_run.md` | 1, 109, `recon/one_sided_run.py` | cascade: reads `sites/out/arrival_base_rates.json` |
| `report/ai_power_vs_chips_summary.html` | 1, 127, `docgen/gen_summary_report.py` | cascade: reads `catalog/out/catalog.json`, `recon/out/mix_check.json`, `recon/out/one_sided_run.json` |
| `report/site_ledger_2027.html` | 1, 62, `sites/site_ledger.py`; 1, 66, `sites/site_ledger.py` | stale on its own |
| `sites/out/arrival_base_rates.json` | 1, 65, `sites/arrival_rates.py` | cascade: reads `sites/out/ontime_backtest.json`, `sites/out/site_ledger.json` |
| `sites/out/ontime_backtest.json` | 1, 63, `sites/ontime_backtest.py` | cascade: reads `sites/out/site_ledger.json`, `sites/out/site_ledger.tsv` |
| `sites/out/site_ledger.json` | 1, 62, `sites/site_ledger.py`; 1, 66, `sites/site_ledger.py` | stale on its own |
| `sites/out/site_ledger.tsv` | 1, 62, `sites/site_ledger.py` | stale on its own |
| `supply/credit/out/credit_balance.json` | 1, 69, `supply/credit/build_credit.py` | cascade: reads `sites/out/arrival_base_rates.json` |
| `supply/credit/out/debt_by_site.json` | 1, 70, `supply/credit/debt_by_site.py` | cascade: reads `sites/out/ontime_backtest.json`, `sites/out/site_ledger.json`, `sites/out/site_ledger.tsv` |
| `supply/credit/out/market_check.json` | 1, 71, `supply/credit/market_check.py` | cascade: reads `supply/credit/out/credit_balance.json`, `supply/credit/out/debt_by_site.json` |
| `supply/credit/out/market_check.md` | 1, 71, `supply/credit/market_check.py` | cascade: reads `supply/credit/out/credit_balance.json`, `supply/credit/out/debt_by_site.json` |

## Lines that read a file before the line that first writes it

In one pass such a line uses the file as it was; the next pass re-runs the line if the file changed. Inside a loop this cannot be avoided.

| Line | Script | Reads a file first written by line | Inside a loop |
|---|---|---|---|
| 52 | `supply/money/build_money.py` | 57 | yes |
| 55 | `supply/labor/build_labor.py` | 56 | yes |
| 62 | `sites/site_ledger.py` | 63, 64, 65 | yes |
| 89 | `catalog/build_catalog.py` | 90, 91, 93, 94, 103, 104, 107, 108, 111, 112, 113, 114, 115, 116, 118, 122 | yes |
| 90 | `supply/rent/build_rent.py` | 93, 99 | yes |
| 102 | `catalog/build_catalog.py` | 103, 104, 107, 108, 111, 112, 113, 114, 115, 116, 118, 122 | yes |

## Loops: scripts that read each other's outputs

1. `supply/money/build_money.py`, `supply/us_share/build_us_share.py`, `supply/labor/build_labor.py`, `model/gap_model_v4.py`, `supply/dram/build_dram.py`
2. `sites/site_ledger.py`, `sites/ontime_backtest.py`, `sites/texas_freeze.py`, `sites/arrival_rates.py`
3. `catalog/build_catalog.py`, `supply/rent/build_rent.py`, `chain/build_chain.py`, `supply/standby/pjm_backup_check.py`, `supply/credit/gpu_rent_check.py`, `supply/money/backlog_check.py`, `supply/money/lab_payer_check.py`, `supply/money/funding_check.py`, `supply/money/money_ladder.py`, `supply/optics/fiber_check.py`, `supply/dram/street_check.py`, `supply/dram/signals_check.py`, `supply/dram/tool_slip_check.py`, `supply/dram/tool_price_check.py`, `supply/power_street/turbine_check.py`, `supply/power_street/ipp_check.py`, `supply/power_street/nvda_check.py`, `supply/power_street/avgo_check.py`, `supply/power_street/vrt_check.py`, `supply/power_street/book_check.py`, `recon/capex_guide_reading.py`, `supply/power_street/guide_book.py`, `catalog/build_audit_2027_2028.py`

## A dependency order (a loop's scripts keep block order)

1. `model/gap_model_v3.py`
2. `demand/openrouter_bridge.py`
3. `sites/epoch_sites.py`
4. `sites/site_rollup.py`
5. `sites/site_detail.py`
6. `gov/eia_region.py`
7. `gov/eia_dc.py`
8. `gov/eia861m_states.py`
9. `gov/steo_sales.py`
10. `gov/census_dc.py`
11. `gov/pjm_b9b.py`
12. `gov/gov_ledger.py`
13. `supply/census_imports/build_series.py`
14. `supply/census_imports/arrivals_to_gw.py`
15. `supply/accelerators/epoch_units.py`
16. `supply/accelerators/build_2027.py`
17. `supply/hbm/build_hbm.py`
18. `supply/logic_wafers/build_logic.py`
19. `supply/logic_wafers/run_sensitivity.py`
20. `supply/logic_wafers/die_build.py`
21. `supply/substrates/run_sensitivity.py`
22. `supply/turbines/build_turbines.py`
23. `supply/transformers/extract_census.py`
24. `supply/transformers/build_transformers.py`
25. `supply/grid/build_grid.py`
26. `gov/ercot_moo.py`
27. `gov/ercot_gen_forecast.py`
28. `gov/ercot_gis.py`
29. `gov/eia_pipeline.py`
30. `gov/eia_monthly.py`
31. `gov/eia861m_monthly.py`
32. `supply/us_share/extract_epoch_imports.py`
33. `supply/ai_share/build_ai_share.py`
34. `supply/facility_power/build_facility_power.py`
35. `supply/bridge_to_grid/build_bridge.py`
36. `supply/bridge_to_grid/check_hybrid_ercot.py`
37. `supply/labor/extract_state_customers.py`
38. `model/chip_inputs_v4.py`
39. `supply/money/build_money.py` (loop 1)
40. `supply/us_share/build_us_share.py` (loop 1)
41. `supply/labor/build_labor.py` (loop 1)
42. `model/gap_model_v4.py` (loop 1)
43. `supply/dram/build_dram.py` (loop 1)
44. `supply/us_share/bis_check.py`
45. `recon/build_recon.py`
46. `supply/chains/build_chains.py`
47. `sites/nerc_check.py`
48. `sites/site_ledger.py` (loop 2)
49. `sites/ontime_backtest.py` (loop 2)
50. `sites/texas_freeze.py` (loop 2)
51. `sites/arrival_rates.py` (loop 2)
52. `recon/mix_check.py`
53. `gov/ercot_side_run.py`
54. `supply/credit/build_credit.py`
55. `supply/credit/debt_by_site.py`
56. `supply/credit/market_check.py`
57. `supply/optics/build_optics.py`
58. `supply/racks/build_racks.py`
59. `supply/trackers/build_trackers.py`
60. `supply/standby/build_standby.py`
61. `supply/gas/build_gas.py`
62. `supply/binding_map/build_binding_map.py`
63. `supply/screen/build_screen.py`
64. `supply/screen/build_shocks.py`
65. `supply/grid/room_2029_2030.py`
66. `supply/grid/valley_link_check.py`
67. `supply/grid/risks_2029_2030.py`
68. `gov/nerc_margins.py`
69. `gov/pjm_newer_lists.py`
70. `gov/miso_spp_newer_lists.py`
71. `gov/doe_held_units.py`
72. `recon/weights_breakeven.py`
73. `catalog/build_catalog.py` (loop 3)
74. `supply/rent/build_rent.py` (loop 3)
75. `chain/build_chain.py` (loop 3)
76. `supply/standby/pjm_backup_check.py` (loop 3)
77. `supply/credit/gpu_rent_check.py` (loop 3)
78. `supply/money/backlog_check.py` (loop 3)
79. `supply/money/lab_payer_check.py` (loop 3)
80. `supply/money/funding_check.py` (loop 3)
81. `supply/money/money_ladder.py` (loop 3)
82. `supply/optics/fiber_check.py` (loop 3)
83. `supply/dram/street_check.py` (loop 3)
84. `supply/dram/signals_check.py` (loop 3)
85. `supply/dram/tool_slip_check.py` (loop 3)
86. `supply/dram/tool_price_check.py` (loop 3)
87. `supply/power_street/turbine_check.py` (loop 3)
88. `supply/power_street/ipp_check.py` (loop 3)
89. `supply/power_street/nvda_check.py` (loop 3)
90. `supply/power_street/avgo_check.py` (loop 3)
91. `supply/power_street/vrt_check.py` (loop 3)
92. `supply/power_street/book_check.py` (loop 3)
93. `recon/capex_guide_reading.py` (loop 3)
94. `supply/power_street/guide_book.py` (loop 3)
95. `catalog/build_audit_2027_2028.py` (loop 3)
96. `supply/node_allocation/build_node_allocation.py`
97. `supply/optics/fiber_gap_run.py`
98. `supply/hbm/hbm_slip_check.py`
99. `supply/hbm/hbm_gap_run.py`
100. `recon/one_sided_run.py`
101. `recon/two_sided_run.py`
102. `supply/labor/outside_check.py`
103. `supply/labor/mechanical_check.py`
104. `supply/logic_wafers/die_level_gap_run.py`
105. `docgen/gen_rent_tab.py`
106. `docgen/gen_db_tab.py`
107. `docgen/gen_rent_chart.py`
108. `docgen/gen_summary_report.py`
109. `docgen/check_call_table.py`

## Lines not run

| Line | Command | Why |
|---|---|---|
| 1 | `pip install numpy pandas openpyxl` | install |
| 4 | `bash sites/fetch_epoch.sh data/epoch` | download |
| 8 | `bash gov/fetch_gov.sh data/gov` | download |
| 16 | `supply/census_imports/fetch_ft900.sh data/census_ft900 2201 2610` | download |
| 19 | `bash supply/accelerators/fetch_epoch_chips.sh data/epoch_chips` | download |
| 28 | `mkdir -p data/m3_ws8 && for s in vsp nop uop; do curl -sS -f -o data/m…` | download |
| 29 | `supply/census_imports/fetch_ft900.sh data/ft900_ws8 2212 2610` | download |
| 33 | `mkdir -p data/wp84_ercot && python3 -I -c "import json,sys; print('\n'…` | download |
| 35 | `mkdir -p data/wp85_ercot_cdr && for u in $(python3 -I -c "import json,…` | download |
| 37 | `mkdir -p data/wp86_ercot_gis && python3 -I -c "import json,sys; [print…` | download |
| 39 | `mkdir -p data/wp87_eia860m && python3 -I -c "import json,sys; [print(v…` | download |
| 41 | `mkdir -p data/wp133_eia860m && curl -sSL -o data/wp133_eia860m/novembe…` | download |
| 43 | `mkdir -p data/wp137_eia861m && curl -sSL -o data/wp137_eia861m/sales_r…` | download |
| 45 | `bash supply/us_share/fetch_epoch_imports.sh data/epoch_imports` | download |
| 84 | `mkdir -p data/wp91_pjm && curl -sSL -o data/wp91_pjm/eit-request-statu…` | download |
| 128 | `node docgen/render_report_pdf.js` | PDF render (run it by hand; the PDF holds its creation time) |
| 130 | `python3 -I docgen/stale_scan.py <base_commit> <tab export.md> <max_lin…` | needs a base commit and tab exports |
| 131 | `python3 -I docgen/chart_scan.py auto docgen/charts_manifest.json <out.…` | needs git history and the doc's chart code (WP103) |
