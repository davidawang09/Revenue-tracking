# Rebuild check (WP102), 2026-12-24

Every python line of the README "How to run" block, run from the repo's own inputs by `rebuild/rebuild_check.py`, with the files each script reads and writes traced. Later passes re-run only the lines whose inputs changed.

- Lines: 129; run: 112; skipped: 17; failed: none.
- Passes: 2. Fixed point: yes.
- Download folders: data/census_ft900 = data/wp102_ft900; data/epoch = data/epoch_20261215; data/epoch_chips = data/epoch_chips_20261218_s17; data/epoch_imports = data/wp102_epoch_imports; data/gov = data/wp102_gov.
- Files that differed from the last commit at the start: 0.

## Files that changed against the tree at the start

| File | Changed by (pass, line, script) | Why (first change) |
|---|---|---|
| `catalog/out/catalog.json` | 1, 87, `catalog/build_catalog.py` | cascade: reads `recon/out/weights_breakeven.json`, `recon/out/weights_breakeven.md` |
| `recon/out/capex_guide_reading.json` | 1, 115, `recon/capex_guide_reading.py` | cascade: reads `recon/out/weights_breakeven.json` |
| `recon/out/capex_guide_reading.md` | 1, 115, `recon/capex_guide_reading.py` | cascade: reads `recon/out/weights_breakeven.json` |
| `recon/out/weights_breakeven.json` | 1, 86, `recon/weights_breakeven.py` | stale on its own |
| `recon/out/weights_breakeven.md` | 1, 86, `recon/weights_breakeven.py` | stale on its own |

## Lines that read a file before the line that first writes it

In one pass such a line uses the file as it was; the next pass re-runs the line if the file changed. Inside a loop this cannot be avoided.

| Line | Script | Reads a file first written by line | Inside a loop |
|---|---|---|---|
| 50 | `supply/money/build_money.py` | 55 | yes |
| 53 | `supply/labor/build_labor.py` | 54 | yes |
| 60 | `sites/site_ledger.py` | 61, 62, 63 | yes |
| 87 | `catalog/build_catalog.py` | 88, 89, 91, 92, 101, 102, 105, 106, 109, 110, 111, 112, 113, 114, 116, 120 | yes |
| 88 | `supply/rent/build_rent.py` | 91, 97 | yes |
| 100 | `catalog/build_catalog.py` | 101, 102, 105, 106, 109, 110, 111, 112, 113, 114, 116, 120 | yes |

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
31. `supply/us_share/extract_epoch_imports.py`
32. `supply/ai_share/build_ai_share.py`
33. `supply/facility_power/build_facility_power.py`
34. `supply/bridge_to_grid/build_bridge.py`
35. `supply/bridge_to_grid/check_hybrid_ercot.py`
36. `supply/labor/extract_state_customers.py`
37. `model/chip_inputs_v4.py`
38. `supply/money/build_money.py` (loop 1)
39. `supply/us_share/build_us_share.py` (loop 1)
40. `supply/labor/build_labor.py` (loop 1)
41. `model/gap_model_v4.py` (loop 1)
42. `supply/dram/build_dram.py` (loop 1)
43. `supply/us_share/bis_check.py`
44. `recon/build_recon.py`
45. `supply/chains/build_chains.py`
46. `sites/nerc_check.py`
47. `sites/site_ledger.py` (loop 2)
48. `sites/ontime_backtest.py` (loop 2)
49. `sites/texas_freeze.py` (loop 2)
50. `sites/arrival_rates.py` (loop 2)
51. `recon/mix_check.py`
52. `gov/ercot_side_run.py`
53. `supply/credit/build_credit.py`
54. `supply/credit/debt_by_site.py`
55. `supply/credit/market_check.py`
56. `supply/optics/build_optics.py`
57. `supply/racks/build_racks.py`
58. `supply/trackers/build_trackers.py`
59. `supply/standby/build_standby.py`
60. `supply/gas/build_gas.py`
61. `supply/binding_map/build_binding_map.py`
62. `supply/screen/build_screen.py`
63. `supply/screen/build_shocks.py`
64. `supply/grid/room_2029_2030.py`
65. `supply/grid/valley_link_check.py`
66. `supply/grid/risks_2029_2030.py`
67. `gov/nerc_margins.py`
68. `gov/pjm_newer_lists.py`
69. `gov/miso_spp_newer_lists.py`
70. `gov/doe_held_units.py`
71. `recon/weights_breakeven.py`
72. `catalog/build_catalog.py` (loop 3)
73. `supply/rent/build_rent.py` (loop 3)
74. `chain/build_chain.py` (loop 3)
75. `supply/standby/pjm_backup_check.py` (loop 3)
76. `supply/credit/gpu_rent_check.py` (loop 3)
77. `supply/money/backlog_check.py` (loop 3)
78. `supply/money/lab_payer_check.py` (loop 3)
79. `supply/money/funding_check.py` (loop 3)
80. `supply/money/money_ladder.py` (loop 3)
81. `supply/optics/fiber_check.py` (loop 3)
82. `supply/dram/street_check.py` (loop 3)
83. `supply/dram/signals_check.py` (loop 3)
84. `supply/dram/tool_slip_check.py` (loop 3)
85. `supply/dram/tool_price_check.py` (loop 3)
86. `supply/power_street/turbine_check.py` (loop 3)
87. `supply/power_street/ipp_check.py` (loop 3)
88. `supply/power_street/nvda_check.py` (loop 3)
89. `supply/power_street/avgo_check.py` (loop 3)
90. `supply/power_street/vrt_check.py` (loop 3)
91. `supply/power_street/book_check.py` (loop 3)
92. `recon/capex_guide_reading.py` (loop 3)
93. `supply/power_street/guide_book.py` (loop 3)
94. `catalog/build_audit_2027_2028.py` (loop 3)
95. `supply/node_allocation/build_node_allocation.py`
96. `supply/optics/fiber_gap_run.py`
97. `supply/hbm/hbm_slip_check.py`
98. `supply/hbm/hbm_gap_run.py`
99. `recon/one_sided_run.py`
100. `recon/two_sided_run.py`
101. `supply/labor/outside_check.py`
102. `supply/labor/mechanical_check.py`
103. `supply/logic_wafers/die_level_gap_run.py`
104. `docgen/gen_rent_tab.py`
105. `docgen/gen_db_tab.py`
106. `docgen/gen_rent_chart.py`
107. `docgen/gen_summary_report.py`
108. `docgen/check_call_table.py`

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
| 43 | `bash supply/us_share/fetch_epoch_imports.sh data/epoch_imports` | download |
| 82 | `mkdir -p data/wp91_pjm && curl -sSL -o data/wp91_pjm/eit-request-statu…` | download |
| 126 | `node docgen/render_report_pdf.js` | PDF render (run it by hand; the PDF holds its creation time) |
| 128 | `python3 -I docgen/stale_scan.py <base_commit> <tab export.md> <max_lin…` | needs a base commit and tab exports |
| 129 | `python3 -I docgen/chart_scan.py auto docgen/charts_manifest.json <out.…` | needs git history and the doc's chart code (WP103) |
