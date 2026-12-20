# Rebuild check (WP102), 2026-12-20

Every python line of the README "How to run" block, run from the repo's own inputs by `rebuild/rebuild_check.py`, with the files each script reads and writes traced. Later passes re-run only the lines whose inputs changed.

- Lines: 117; run: 102; skipped: 15; failed: none.
- Passes: 2. Fixed point: yes.
- Download folders: data/census_ft900 = data/wp102_ft900; data/epoch = data/epoch_20261215; data/epoch_chips = data/epoch_chips_20261218_s17; data/epoch_imports = data/wp102_epoch_imports; data/gov = data/wp102_gov.
- Files that differed from the last commit at the start: 8.

## Files that changed against the tree at the start

| File | Changed by (pass, line, script) | Why (first change) |
|---|---|---|
| `catalog/out/CATALOG.md` | 1, 84, `catalog/build_catalog.py` | cascade: reads `gov/out/ercot_side_run.json`, `model/results/gap_results_v4.json`, `sites/out/texas_freeze_2028.json` |
| `catalog/out/audit_2027_2028.json` | 1, 109, `catalog/build_audit_2027_2028.py` | cascade: reads `catalog/out/bottleneck_ledger.json`, `model/results/gap_results_v4.json`, `supply/rent/out/rent_balance.json` |
| `catalog/out/audit_2027_2028.md` | 1, 109, `catalog/build_audit_2027_2028.py` | cascade: reads `catalog/out/bottleneck_ledger.json`, `model/results/gap_results_v4.json`, `supply/rent/out/rent_balance.json` |
| `catalog/out/bottleneck_ledger.csv` | 1, 84, `catalog/build_catalog.py` | cascade: reads `gov/out/ercot_side_run.json`, `model/results/gap_results_v4.json`, `sites/out/texas_freeze_2028.json` |
| `catalog/out/bottleneck_ledger.json` | 1, 84, `catalog/build_catalog.py` | cascade: reads `gov/out/ercot_side_run.json`, `model/results/gap_results_v4.json`, `sites/out/texas_freeze_2028.json` |
| `catalog/out/catalog.json` | 1, 84, `catalog/build_catalog.py`; 1, 96, `catalog/build_catalog.py`; 1, 110, `catalog/build_catalog.py` | cascade: reads `gov/out/ercot_side_run.json`, `model/results/gap_results_v4.json`, `sites/out/texas_freeze_2028.json` |
| `gov/out/ercot_side_run.json` | 1, 63, `gov/ercot_side_run.py` | cascade: reads `model/results/gap_results_v4.json`, `supply/labor/out/labor_balance.json`, `supply/transformers/out/transformers_balance.json` |
| `model/results/gap_results_v4.json` | 1, 51, `model/gap_model_v4.py` | cascade: reads `supply/labor/out/labor_balance.json`, `supply/transformers/out/transformers_balance.json` |
| `report/ai_power_vs_chips_summary.html` | 1, 114, `docgen/gen_summary_report.py` | cascade: reads `catalog/out/audit_2027_2028.json`, `catalog/out/bottleneck_ledger.json`, `catalog/out/catalog.json` |
| `sites/out/texas_freeze_2028.json` | 1, 59, `sites/texas_freeze.py` | cascade: reads `model/results/gap_results_v4.json`, `supply/labor/out/labor_balance.json`, `supply/transformers/out/transformers_balance.json` |
| `supply/binding_map/out/binding_map.json` | 1, 72, `supply/binding_map/build_binding_map.py` | cascade: reads `model/results/gap_results_v4.json`, `supply/labor/out/labor_balance.json`, `supply/transformers/out/transformers_balance.json` |
| `supply/binding_map/out/binding_map_table.md` | 1, 72, `supply/binding_map/build_binding_map.py` | cascade: reads `model/results/gap_results_v4.json`, `supply/labor/out/labor_balance.json`, `supply/transformers/out/transformers_balance.json` |
| `supply/credit/out/market_check.json` | 1, 66, `supply/credit/market_check.py` | stale on its own |
| `supply/credit/out/market_check.md` | 1, 66, `supply/credit/market_check.py` | stale on its own |
| `supply/labor/out/labor_balance.json` | 1, 50, `supply/labor/build_labor.py` | stale on its own |
| `supply/labor/out/labor_outside_check.json` | 1, 107, `supply/labor/outside_check.py` | cascade: reads `model/results/gap_results_v4.json`, `supply/labor/out/labor_balance.json`, `supply/rent/out/rent_balance.json` |
| `supply/labor/out/labor_outside_check.md` | 1, 107, `supply/labor/outside_check.py` | cascade: reads `model/results/gap_results_v4.json`, `supply/labor/out/labor_balance.json`, `supply/rent/out/rent_balance.json` |
| `supply/labor/out/mechanical_check.json` | 1, 108, `supply/labor/mechanical_check.py` | cascade: reads `supply/labor/out/labor_balance.json`, `supply/labor/out/labor_outside_check.json` |
| `supply/labor/out/mechanical_check.md` | 1, 108, `supply/labor/mechanical_check.py` | cascade: reads `supply/labor/out/labor_balance.json`, `supply/labor/out/labor_outside_check.json` |
| `supply/rent/out/rent_balance.json` | 1, 85, `supply/rent/build_rent.py` | cascade: reads `catalog/out/bottleneck_ledger.json`, `model/results/gap_results_v4.json` |
| `supply/rent/out/rent_balance_raw.json` | 1, 85, `supply/rent/build_rent.py` | cascade: reads `catalog/out/bottleneck_ledger.json`, `model/results/gap_results_v4.json` |
| `supply/screen/out/shocks.json` | 1, 74, `supply/screen/build_shocks.py` | cascade: reads `model/results/gap_results_v4.json`, `sites/out/texas_freeze_2028.json`, `supply/labor/out/labor_balance.json` |
| `supply/screen/out/shocks_table.md` | 1, 74, `supply/screen/build_shocks.py` | cascade: reads `model/results/gap_results_v4.json`, `sites/out/texas_freeze_2028.json`, `supply/labor/out/labor_balance.json` |
| `supply/transformers/out/transformers_balance.json` | 1, 30, `supply/transformers/build_transformers.py` | stale on its own |

## Lines that read a file before the line that first writes it

In one pass such a line uses the file as it was; the next pass re-runs the line if the file changed. Inside a loop this cannot be avoided.

| Line | Script | Reads a file first written by line | Inside a loop |
|---|---|---|---|
| 47 | `supply/money/build_money.py` | 52 | yes |
| 50 | `supply/labor/build_labor.py` | 51 | yes |
| 57 | `sites/site_ledger.py` | 58, 59, 60 | yes |
| 84 | `catalog/build_catalog.py` | 85, 86, 87, 88, 97, 98, 99, 100, 101, 102, 103, 104, 106, 109 | yes |
| 85 | `supply/rent/build_rent.py` | 87, 93 | yes |
| 96 | `catalog/build_catalog.py` | 97, 98, 99, 100, 101, 102, 103, 104, 106, 109 | yes |

## Loops: scripts that read each other's outputs

1. `supply/money/build_money.py`, `supply/us_share/build_us_share.py`, `supply/labor/build_labor.py`, `model/gap_model_v4.py`, `supply/dram/build_dram.py`
2. `sites/site_ledger.py`, `sites/ontime_backtest.py`, `sites/texas_freeze.py`, `sites/arrival_rates.py`
3. `catalog/build_catalog.py`, `supply/rent/build_rent.py`, `chain/build_chain.py`, `supply/standby/pjm_backup_check.py`, `supply/credit/gpu_rent_check.py`, `supply/money/backlog_check.py`, `supply/money/lab_payer_check.py`, `supply/money/funding_check.py`, `supply/money/money_ladder.py`, `supply/optics/fiber_check.py`, `supply/dram/street_check.py`, `supply/dram/signals_check.py`, `supply/power_street/turbine_check.py`, `supply/power_street/ipp_check.py`, `supply/power_street/nvda_check.py`, `supply/power_street/avgo_check.py`, `supply/power_street/vrt_check.py`, `supply/power_street/book_check.py`, `recon/capex_guide_reading.py`, `supply/power_street/guide_book.py`, `catalog/build_audit_2027_2028.py`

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
20. `supply/substrates/run_sensitivity.py`
21. `supply/turbines/build_turbines.py`
22. `supply/transformers/extract_census.py`
23. `supply/transformers/build_transformers.py`
24. `supply/grid/build_grid.py`
25. `gov/ercot_moo.py`
26. `gov/ercot_gen_forecast.py`
27. `gov/ercot_gis.py`
28. `gov/eia_pipeline.py`
29. `supply/us_share/extract_epoch_imports.py`
30. `supply/ai_share/build_ai_share.py`
31. `supply/facility_power/build_facility_power.py`
32. `supply/bridge_to_grid/build_bridge.py`
33. `supply/bridge_to_grid/check_hybrid_ercot.py`
34. `supply/labor/extract_state_customers.py`
35. `model/chip_inputs_v4.py`
36. `supply/money/build_money.py` (loop 1)
37. `supply/us_share/build_us_share.py` (loop 1)
38. `supply/labor/build_labor.py` (loop 1)
39. `model/gap_model_v4.py` (loop 1)
40. `supply/dram/build_dram.py` (loop 1)
41. `supply/us_share/bis_check.py`
42. `recon/build_recon.py`
43. `supply/chains/build_chains.py`
44. `sites/nerc_check.py`
45. `sites/site_ledger.py` (loop 2)
46. `sites/ontime_backtest.py` (loop 2)
47. `sites/texas_freeze.py` (loop 2)
48. `sites/arrival_rates.py` (loop 2)
49. `recon/mix_check.py`
50. `gov/ercot_side_run.py`
51. `supply/credit/build_credit.py`
52. `supply/credit/debt_by_site.py`
53. `supply/credit/market_check.py`
54. `supply/optics/build_optics.py`
55. `supply/racks/build_racks.py`
56. `supply/trackers/build_trackers.py`
57. `supply/standby/build_standby.py`
58. `supply/gas/build_gas.py`
59. `supply/binding_map/build_binding_map.py`
60. `supply/screen/build_screen.py`
61. `supply/screen/build_shocks.py`
62. `supply/grid/room_2029_2030.py`
63. `supply/grid/valley_link_check.py`
64. `supply/grid/risks_2029_2030.py`
65. `gov/nerc_margins.py`
66. `gov/pjm_newer_lists.py`
67. `gov/miso_spp_newer_lists.py`
68. `gov/doe_held_units.py`
69. `recon/weights_breakeven.py`
70. `catalog/build_catalog.py` (loop 3)
71. `supply/rent/build_rent.py` (loop 3)
72. `chain/build_chain.py` (loop 3)
73. `supply/standby/pjm_backup_check.py` (loop 3)
74. `supply/credit/gpu_rent_check.py` (loop 3)
75. `supply/money/backlog_check.py` (loop 3)
76. `supply/money/lab_payer_check.py` (loop 3)
77. `supply/money/funding_check.py` (loop 3)
78. `supply/money/money_ladder.py` (loop 3)
79. `supply/optics/fiber_check.py` (loop 3)
80. `supply/dram/street_check.py` (loop 3)
81. `supply/dram/signals_check.py` (loop 3)
82. `supply/power_street/turbine_check.py` (loop 3)
83. `supply/power_street/ipp_check.py` (loop 3)
84. `supply/power_street/nvda_check.py` (loop 3)
85. `supply/power_street/avgo_check.py` (loop 3)
86. `supply/power_street/vrt_check.py` (loop 3)
87. `supply/power_street/book_check.py` (loop 3)
88. `recon/capex_guide_reading.py` (loop 3)
89. `supply/power_street/guide_book.py` (loop 3)
90. `catalog/build_audit_2027_2028.py` (loop 3)
91. `supply/optics/fiber_gap_run.py`
92. `supply/labor/outside_check.py`
93. `supply/labor/mechanical_check.py`
94. `docgen/gen_rent_tab.py`
95. `docgen/gen_db_tab.py`
96. `docgen/gen_rent_chart.py`
97. `docgen/gen_summary_report.py`
98. `docgen/check_call_table.py`

## Lines not run

| Line | Command | Why |
|---|---|---|
| 1 | `pip install numpy pandas openpyxl` | install |
| 4 | `bash sites/fetch_epoch.sh data/epoch` | download |
| 8 | `bash gov/fetch_gov.sh data/gov` | download |
| 16 | `supply/census_imports/fetch_ft900.sh data/census_ft900 2201 2610` | download |
| 19 | `bash supply/accelerators/fetch_epoch_chips.sh data/epoch_chips` | download |
| 27 | `mkdir -p data/m3_ws8 && for s in vsp nop uop; do curl -sS -f -o data/m…` | download |
| 28 | `supply/census_imports/fetch_ft900.sh data/ft900_ws8 2212 2610` | download |
| 32 | `mkdir -p data/wp84_ercot && python3 -I -c "import json,sys; print('\n'…` | download |
| 34 | `mkdir -p data/wp85_ercot_cdr && for u in $(python3 -I -c "import json,…` | download |
| 36 | `mkdir -p data/wp86_ercot_gis && python3 -I -c "import json,sys; [print…` | download |
| 38 | `mkdir -p data/wp87_eia860m && python3 -I -c "import json,sys; [print(v…` | download |
| 40 | `bash supply/us_share/fetch_epoch_imports.sh data/epoch_imports` | download |
| 79 | `mkdir -p data/wp91_pjm && curl -sSL -o data/wp91_pjm/eit-request-statu…` | download |
| 115 | `node docgen/render_report_pdf.js` | PDF render (run it by hand; the PDF holds its creation time) |
| 117 | `python3 -I docgen/stale_scan.py <base_commit> <tab export.md> <max_lin…` | needs a base commit and tab exports |
