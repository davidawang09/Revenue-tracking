# Raw-store check (WP110)

Each python line of the README run block (as the rebuild check plans it), run on a scratch copy under rebuild/raw_runner.py (the script's own roundings to 1-4 decimals kept at 9 decimals), each JSON output compared leaf by leaf with the stored file.

- Lines run: 104; failed: 0; skipped: 0; 82.5 minutes.
- Stored numbers compared: 107572; raw value differs by the store's rounding: 65347.
- Flags (the stored and the raw value round differently at 1-3 fewer decimals): 3695 in 82 files.
- Text outputs with lines that change under the runner (text built from stored, rounded values): 37 files, 703 lines.
- Doc candidates (main, supply, rent, recon, db, report, ledger): 98 lines; read each by hand.
- Chart numbers read: 3331; flagged (only a stored value rounds to it): 0.
- Stored numbers that are not their raw value rounded once (the raw value is more than half a unit away, so the store was built from rounded parts or a rounded value changed a branch): 0 in 0 files.

## Doc candidates

| Doc | Line | Shows | Raw shows | Stored | Raw | Output and path | Flags on the line |
|---|---|---|---|---|---|---|---|
| db | 259 | 1.3 | 1.2 | 1.25 | 1.249880035 | supply/rent/out/rent_balance.json /rent_links[7]/volume_index_p50/2027 | 2 |
| ledger | 331 | 4.8 | 4.7 | 4.75 | 4.74731948 | supply/accelerators/out/epoch_rollup.json /by_year_vendor/2024/Nvidia/facility_gw_ours | 1 |
| ledger | 334 | 3 | 2 | 2.5 | 2.4985248294 | supply/power_street/out/vrt_check.json /paths/lead_ai_p90/rent_b/2030 | 1 |
| ledger | 350 | 1 | 0 | 0.5 | 0.49625625 | supply/accelerators/out/epoch_rollup.json /quarterly_2026/Q3/Amazon/facility_gw_ours | 1 |
| ledger | 589 | 2.8 | 2.7 | 2.75 | 2.746824839 | supply/chains/out/chains_balance.json /chips_2027_2028_by_buyer_mean_gw/OpenAI/Oracle | 2 |
| main | 99 | 4 | 3 | 3.5 | 3.484087204 | supply/rent/out/rent_balance.json /worlds/worlds/caps_arrives/by_link_p50_b/optics/2029 | 1 |
| main | 177 | 5.0 | 4.9 | 4.95 | 4.9474709345 | chain/out/chain.json /step3_chips_and_hbm/2029/hbm_in_chips_eb | 1 |
| main | 366 | 3 | 2 | 2.5 | 2.499537763 | supply/bridge_to_grid/out/bridge_balance.json /onsite_load_gw/2026/v4_6_ob_1_5[1] | 1 |
| main | 474 | 2.1 | 2.0 | 2.05 | 2.049997649 | supply/dram/out/dram_balance.json /ws25_2029_2030/nand/bits_sold_index/2030[0] | 1 |
| main | 517 | 2.5 | 2.4 | 2.45 | 2.445697758 | supply/credit/out/debt_by_site.json /instruments[3]/late_at_end_2028_b/low | 2 |
| main | 587 | 18 | 17 | 17.5 | 17.478834159 | supply/money/out/lab_payer_check.json /labs/OpenAI/live_gw_p10_p50_p90/2028[0] | 1 |
| main | 623 | 17 | 16 | 16.5 | 16.4711456 | supply/power_street/out/ipp_check.json /display/companies/tln/market_value_b | 1 |
| main | 789 | 6.3 | 6.2 | 6.25 | 6.246473 | supply/accelerators/out/epoch_rollup.json /by_year_vendor/2024/Nvidia/facility_gw_epoch | 1 |
| main | 835 | 1.15 | 1.14 | 1.145 | 1.1446341463 | supply/dram/out/street_check.json /cost_per_bit_index/hbm/2029 | 1 |
| main | 930 | -1.3 | -1.2 | -1.25 | -1.249365013 | supply/power_street/out/turbine_check.json /display/siemens_energy/sensitivity_k/price_low | 1 |
| main | 1093 | 14.7 | 14.6 | 14.65 | 14.649999999 | supply/power_street/out/vrt_check.json /display/r26_b | 1 |
| main | 1223 | 21 | 20 | 20.5 | 20.458556715 | model/results/gap_results_v4.json /scenarios/nonai_at_2018_2024_pace[0]/energized[2] | 1 |
| main | 1237 | 5.4 | 5.3 | 5.35 | 5.348284504 | supply/bridge_to_grid/out/hybrid_check_ercot.json /us_flat_rate_extreme/ratio_to_ercot_flow_p50/2028 | 1 |
| main | 1239 | 2 | 1 | 1.5 | 1.4950571448 | supply/power_street/out/turbine_check.json /display/gev/k_at_10pct/ours_p50 | 1 |
| main | 1240 | 21 | 20 | 20.5 | 20.458556715 | model/results/gap_results_v4.json /scenarios/nonai_at_2018_2024_pace[0]/energized[2] | 1 |
| main | 1757 | 1.4 | 1.3 | 1.35 | 1.349987316 | model/results/gap_results_v4.json /scenarios/v4_6_onsite[0]/ob[0] | 6 |
| main | 1808 | 2 | 1 | 1.5 | 1.456424875 | supply/transformers/out/transformers_balance.json /need/2028/gva/fuel_cell_padmount[0] | 1 |
| main | 1809 | 2 | 1 | 1.5 | 1.4610162216 | supply/money/out/backlog_check.json /sellers/CoreWeave/gw_booked_per_yr_12m_pace_p10_p50_p90[2] | 1 |
| rent | 9 | 645 | 644 | 644.5 | 644.49631636 | supply/rent/out/rent_balance.json /worlds/worlds/caps_arrives/pool_b/2029[0] | 1 |
| rent | 93 | 3.1 | 3.0 | 3.05 | 3.0464084047 | chain/out/chain.json /step3_chips_and_hbm/2026/hbm_in_chips_eb | 1 |
| rent | 110 | 1.7 | 1.6 | 1.65 | 1.646749975 | supply/ai_share/out/ai_share_balance.json /reuse[4]/total_gw[0] | 3 |
| rent | 111 | 1.7 | 1.6 | 1.65 | 1.646749975 | supply/ai_share/out/ai_share_balance.json /reuse[4]/total_gw[0] | 3 |
| rent | 112 | 3.1 | 3.0 | 3.05 | 3.048989028 | supply/turbines/out/turbines_balance.json /supply_lens/by_class/igts/2028[2] | 2 |
| rent | 145 | 4.2 | 4.1 | 4.15 | 4.1464551705 | supply/gas/out/gas_balance.json /by_year/2029/gas_grid_bcfd[1] | 1 |
| rent | 176 | 10 | 9 | 9.5 | 9.482304151 | model/results/gap_results_v4.json /scenarios/recon_power_17gw_pace[2]/btm_load[2] | 1 |
| rent | 205 | 3.9 | 3.8 | 3.85 | 3.849796003 | supply/credit/out/credit_balance.json /views/sets/outside_view/idle_power/2029/site_ledger_case_mean_cash_b/ig4 | 1 |
| rent | 226 | 1.21 | 1.20 | 1.205 | 1.2047671066 | supply/dram/out/tool_price_check.json /cases/stored/price_2028/avg_2027_vs_3q26_p50 | 1 |
| rent | 229 | 0.81 | 0.80 | 0.805 | 0.80487572 | supply/us_share/out/us_share_balance.json /gap_model_cases/us_share_ws22_ledger_lens[3][2] | 6 |
| rent | 331 | 1 | 0 | 0.5 | 0.495996671 | supply/credit/out/credit_balance.json /views/base_rates/cases/mid/idle_chips_by_holder/2027/other/ebitda_delayed_b[0] | 2 |
| rent | 369 | 0.65 | 0.64 | 0.645 | 0.644641184 | supply/money/out/money_balance.json /ws21_2029_2030/ai_it_share_p50/2029/Sovereign, enterprise, other | 1 |
| report | 105 | 1 | 0 | 0.5 | 0.499293379 | model/results/gap_results_v4.json /recon_grid/cells/pace_25gw/ours[1]/mean_idle_power_end | 1 |
| report | 144 | 4 | 3 | 3.5 | 3.484087204 | supply/rent/out/rent_balance.json /worlds/worlds/caps_arrives/by_link_p50_b/optics/2029 | 1 |
| report | 236 | 5.0 | 4.9 | 4.95 | 4.9474709345 | chain/out/chain.json /step3_chips_and_hbm/2029/hbm_in_chips_eb | 1 |
| report | 724 | 2.1 | 2.0 | 2.05 | 2.049997649 | supply/dram/out/dram_balance.json /ws25_2029_2030/nand/bits_sold_index/2030[0] | 1 |
| report | 790 | 2.5 | 2.4 | 2.45 | 2.445697758 | supply/credit/out/debt_by_site.json /instruments[3]/late_at_end_2028_b/low | 2 |
| report | 972 | 1.8 | 1.7 | 1.75 | 1.74884068 | model/results/chip_inputs_v4.json /chip27_parts/substrate_parts/sap_growth_p10_p50_p90[1] | 2 |
| report | 1067 | 2.3 | 2.2 | 2.25 | 2.247625302 | supply/credit/out/credit_balance.json /views/base_rates/cases/base/idle_power/2029/site_ledger_case_mean_cash_b/other | 1 |
| report | 1131 | 2.2 | 2.1 | 2.15 | 2.1497569 | supply/accelerators/out/epoch_rollup.json /quarterly_2026/Q2/Nvidia/chip_gw | 2 |
| report | 1265 | 18 | 17 | 17.5 | 17.478834159 | supply/money/out/lab_payer_check.json /labs/OpenAI/live_gw_p10_p50_p90/2028[0] | 1 |
| report | 1324 | 17 | 16 | 16.5 | 16.4711456 | supply/power_street/out/ipp_check.json /display/companies/tln/market_value_b | 1 |
| report | 1466 | 0.81 | 0.80 | 0.805 | 0.80487572 | supply/us_share/out/us_share_balance.json /gap_model_cases/us_share_ws22_ledger_lens[3][2] | 5 |
| report | 1747 | 2.8 | 2.7 | 2.75 | 2.746824839 | supply/chains/out/chains_balance.json /chips_2027_2028_by_buyer_mean_gw/OpenAI/Oracle | 1 |
| supply | 42 | 4 | 3 | 3.5 | 3.497935792 | supply/grid/out/grid_balance.json /regions/SERC/2028[1] | 1 |
| supply | 145 | 18.8 | 18.7 | 18.75 | 18.748994904 | supply/accelerators/out/plan_2027.json /plan_2027/by_vendor/Nvidia/products/R200/facility_gw_p10_p50_p90[1] | 1 |
| supply | 413 | 4.8 | 4.7 | 4.75 | 4.74731948 | supply/accelerators/out/epoch_rollup.json /by_year_vendor/2024/Nvidia/facility_gw_ours | 1 |
| supply | 544 | 45.6 | 45.5 | 45.55 | 45.545212755 | model/results/chip_inputs_v4.json /chip27[2] | 1 |
| supply | 626 | -13 | -12 | -12.5 | -12.46996599 | model/results/gap_results_v4.json /scenarios/v4_6_onsite[1]/gap[0] | 1 |
| supply | 645 | 2.2 | 2.1 | 2.15 | 2.1497569 | supply/accelerators/out/epoch_rollup.json /quarterly_2026/Q2/Nvidia/chip_gw | 1 |
| supply | 660 | 1.9 | 1.8 | 1.85 | 1.845228829 | supply/racks/out/racks_balance.json /by_year/2028/odm/supply_over_need_p10_p50_p90[1] | 1 |
| supply | 769 | 1.6 | 1.5 | 1.55 | 1.545454545 | supply/rent/out/rent_balance.json /rent_links[8]/volume_index_p50/2028 | 2 |
| supply | 893 | 21 | 20 | 20.5 | 20.458556715 | model/results/gap_results_v4.json /scenarios/nonai_at_2018_2024_pace[0]/energized[2] | 1 |
| supply | 901 | 2.4 | 2.3 | 2.35 | 2.347208649 | supply/money/out/money_balance.json /money_gw_by_buyer_p50/2028/Oracle | 1 |
| supply | 911 | 2 | 1 | 1.5 | 1.4950571448 | supply/power_street/out/turbine_check.json /display/gev/k_at_10pct/ours_p50 | 1 |
| supply | 912 | 4 | 3 | 3.5 | 3.4541826675 | supply/money/out/backlog_check.json /sellers/Microsoft/gw_booked_per_yr_12m_pace_p10_p50_p90[1] | 2 |
| supply | 916 | -1.3 | -1.2 | -1.25 | -1.249365013 | supply/power_street/out/turbine_check.json /display/siemens_energy/k/ours_p50 | 1 |
| supply | 917 | 2.0 | 1.9 | 1.95 | 1.947395324 | supply/accelerators/out/plan_2027.json /plan_2027/by_vendor/Other ASICs/chip_gw_p10_p50_p90[1] | 1 |
| supply | 919 | 1.7 | 1.6 | 1.65 | 1.646822227 | supply/accelerators/out/plan_2027.json /plan_2027/by_vendor/Google/products/TPU v7 (tail)/facility_gw_p10_p50_p90[2] | 5 |
| supply | 922 | 1.6 | 1.5 | 1.55 | 1.545269774 | supply/logic_wafers/out/logic_balance.json /calibration_2026/k_implied_sa_share_p10_p50_p90[2] | 1 |
| supply | 979 | 7.8 | 7.7 | 7.75 | 7.748058843 | supply/turbines/out/turbines_balance.json /grid_gas_eia860m/2027/realistic_gw_p10_p50_p90[2] | 1 |
| supply | 994 | 6 | 5 | 5.5 | 5.4958148131 | supply/power_street/out/vrt_check.json /paths/w_arrives/op_income_b/2028 | 1 |
| supply | 1029 | 3 | 2 | 2.5 | 2.4999999999 | supply/money/out/lab_payer_check.json /cases/cases/labs_beat/2028_delta/p_chips_bind_pts | 1 |
| supply | 1181 | 15 | 14 | 14.5 | 14.4997334 | supply/labor/out/labor_balance.json /hot_spots/states[5]/share_2027_pct | 1 |
| supply | 1284 | 1.8 | 1.7 | 1.75 | 1.74884068 | model/results/chip_inputs_v4.json /chip27_parts/substrate_parts/sap_growth_p10_p50_p90[1] | 1 |
| supply | 1289 | 0.8 | 0.7 | 0.75 | 0.7451304115 | supply/standby/out/standby_balance.json /by_year/2028/ratio_us/grid_rules[0] | 1 |
| supply | 1292 | 0.65 | 0.64 | 0.645 | 0.644641184 | supply/money/out/money_balance.json /ws21_2029_2030/ai_it_share_p50/2029/Sovereign, enterprise, other | 1 |
| supply | 1302 | 5.8 | 5.7 | 5.75 | 5.74989134 | supply/credit/out/debt_by_site.json /totals/by_holder/developer/late_with_model_miso_cap_b/2027/mid | 1 |
| supply | 1303 | 2.8 | 2.7 | 2.75 | 2.7484529392 | supply/power_street/out/vrt_check.json /display/k_at_10pct/lead | 1 |
| supply | 1305 | 1.6 | 1.5 | 1.55 | 1.545269774 | supply/logic_wafers/out/logic_balance.json /calibration_2026/k_implied_sa_share_p10_p50_p90[2] | 4 |
| supply | 1346 | 1.2 | 1.1 | 1.15 | 1.14661787 | supply/credit/out/credit_balance.json /views/sets/inside_view/idle_power/2028/site_ledger_case_mean_cash_b/other | 5 |
| supply | 1430 | 2.3 | 2.2 | 2.25 | 2.247625302 | supply/credit/out/credit_balance.json /views/base_rates/cases/base/idle_power/2029/site_ledger_case_mean_cash_b/other | 1 |
| supply | 1549 | 14.7 | 14.6 | 14.65 | 14.649999999 | supply/power_street/out/vrt_check.json /display/r26_b | 1 |
| supply | 1592 | 2.4 | 2.3 | 2.35 | 2.347208649 | supply/money/out/money_balance.json /money_gw_by_buyer_p50/2028/Oracle | 1 |
| supply | 1780 | 2.0 | 1.9 | 1.95 | 1.947395324 | supply/accelerators/out/plan_2027.json /plan_2027/by_vendor/Other ASICs/chip_gw_p10_p50_p90[1] | 1 |
| supply | 1793 | 2.2 | 2.1 | 2.15 | 2.1497569 | supply/accelerators/out/epoch_rollup.json /quarterly_2026/Q2/Nvidia/chip_gw | 4 |
| supply | 1797 | 2.2 | 2.1 | 2.15 | 2.1497569 | supply/accelerators/out/epoch_rollup.json /quarterly_2026/Q2/Nvidia/chip_gw | 6 |
| supply | 1907 | 1.21 | 1.20 | 1.205 | 1.2047671066 | supply/dram/out/tool_price_check.json /cases/hbm_first_lost/by_elasticity/e0/price_2028/avg_2027_vs_3q26_p50 | 2 |
| supply | 1953 | 1.2 | 1.1 | 1.15 | 1.149923926 | supply/dram/out/dram_balance.json /prices/standard_dram_makers/rent_per_bit_2028_vs_now[0] | 3 |
| supply | 1987 | 12.5 | 12.4 | 12.45 | 12.445 | supply/census_imports/out/arrivals_gw.json /monthly[3]/ict_exports | 2 |
| supply | 2099 | 2.8 | 2.7 | 2.75 | 2.7484529392 | supply/power_street/out/vrt_check.json /display/k_at_10pct/lead | 1 |
| supply | 2379 | 1 | 0 | 0.5 | 0.499823675 | supply/facility_power/out/facility_power_balance.json /components/nvidia_other_share_2027[1] | 1 |
| supply | 2385 | 0.14 | 0.13 | 0.135 | 0.13489403 | supply/chains/out/chains_balance.json /sites[11]/exp_add_2027_gw | 1 |
| supply | 2492 | 10 | 9 | 9.5 | 9.497337973 | supply/grid/out/grid_balance.json /ws19/regions/ERCOT/2030[2] | 1 |
| supply | 2494 | 3 | 2 | 2.5 | 2.494947278 | supply/grid/out/grid_balance.json /regions/MISO/2028[0] | 1 |
| supply | 2687 | 2.2 | 2.1 | 2.15 | 2.1497569 | supply/accelerators/out/epoch_rollup.json /quarterly_2026/Q2/Nvidia/chip_gw | 1 |
| supply | 2691 | 23.0 | 22.9 | 22.95 | 22.94856044 | supply/turbines/out/turbines_balance.json /ws20/blend_gw_p10_p50_p90/2030[1] | 2 |
| supply | 2701 | 1.2 | 1.1 | 1.15 | 1.145382318 | supply/credit/out/debt_by_site.json /totals/by_holder/neocloud/late_b/2027/high | 3 |
| supply | 2708 | 2.5 | 2.4 | 2.45 | 2.445697758 | supply/credit/out/debt_by_site.json /instruments[3]/late_at_end_2028_b/low | 1 |
| supply | 2712 | 1.6 | 1.5 | 1.55 | 1.545454545 | supply/rent/out/rent_balance.json /rent_links[8]/volume_index_p50/2028 | 2 |
| supply | 2717 | 2.8 | 2.7 | 2.75 | 2.746824839 | supply/chains/out/chains_balance.json /chips_2027_2028_by_buyer_mean_gw/OpenAI/Oracle | 1 |
| supply | 2720 | 2 | 1 | 1.5 | 1.4950571448 | supply/power_street/out/turbine_check.json /display/gev/k_at_10pct/ours_p50 | 1 |
| supply | 2825 | 3.8 | 3.7 | 3.75 | 3.747799826 | supply/credit/out/credit_balance.json /views/worlds/ample_arrives/idle_power/2030/site_ledger_case_mean_cash_b/neo | 1 |
| supply | 2853 | 1.6 | 1.5 | 1.55 | 1.545454545 | supply/rent/out/rent_balance.json /rent_links[8]/volume_index_p50/2028 | 2 |
| supply | 3022 | 0.65 | 0.64 | 0.645 | 0.644641184 | supply/money/out/money_balance.json /ws21_2029_2030/ai_it_share_p50/2029/Sovereign, enterprise, other | 1 |

## Flags by output file

| File | Flags |
|---|---|
| model/results/gap_results_v4.json | 681 |
| supply/credit/out/credit_balance.json | 437 |
| recon/out/capex_guide_reading.json | 318 |
| recon/out/weights_breakeven.json | 181 |
| supply/rent/out/rent_balance_raw.json | 166 |
| supply/rent/out/rent_balance.json | 146 |
| supply/power_street/out/guide_book.json | 118 |
| supply/dram/out/dram_balance.json | 99 |
| supply/dram/out/tool_price_check.json | 88 |
| supply/chains/out/chains_balance.json | 80 |
| gov/out/ercot_gen_forecast.json | 76 |
| supply/turbines/out/turbines_balance.json | 67 |
| gov/out/nerc_margins.json | 65 |
| supply/us_share/out/us_share_balance.json | 56 |
| supply/power_street/out/turbine_check.json | 54 |
| supply/money/out/money_balance.json | 52 |
| supply/power_street/out/ipp_check.json | 47 |
| supply/power_street/out/vrt_check.json | 43 |
| recon/out/recon.json | 41 |
| supply/power_street/out/avgo_check.json | 39 |
| supply/dram/out/tool_slip_check.json | 38 |
| supply/census_imports/out/arrivals_gw.json | 36 |
| supply/facility_power/out/facility_power_balance.json | 35 |
| supply/accelerators/out/epoch_rollup.json | 34 |
| supply/credit/out/debt_by_site.json | 34 |
| gov/out/eia_pipeline.json | 33 |
| supply/dram/out/street_check.json | 33 |
| chain/out/chain.json | 31 |
| supply/optics/out/fiber_gap_run.json | 28 |
| gov/out/ercot_gis.json | 27 |
| supply/ai_share/out/ai_share_balance.json | 27 |
| recon/out/one_sided_run.json | 26 |
| supply/bridge_to_grid/out/bridge_balance.json | 25 |
| model/results/gap_results_v3.json | 23 |
| supply/standby/out/standby_balance.json | 23 |
| supply/grid/out/grid_balance.json | 22 |
| recon/out/two_sided_run.json | 22 |
| supply/racks/out/racks_balance.json | 21 |
| supply/power_street/out/nvda_check.json | 18 |
| supply/us_share/inputs/epoch_imports_extract.json | 17 |
| supply/grid/out/risks_2029_2030.json | 16 |
| sites/out/ontime_backtest.json | 15 |
| supply/optics/out/optics_balance.json | 15 |
| supply/money/out/lab_payer_check.json | 13 |
| supply/bridge_to_grid/out/hybrid_check_ercot.json | 12 |
| sites/out/arrival_base_rates.json | 12 |
| supply/money/out/backlog_check.json | 12 |
| supply/accelerators/out/plan_2027.json | 11 |
| supply/transformers/out/transformers_balance.json | 11 |
| model/results/chip_inputs_v4.json | 11 |
| supply/binding_map/out/binding_map.json | 11 |
| supply/grid/out/room_2029_2030.json | 11 |
| supply/optics/out/fiber_check.json | 11 |
| supply/hbm/out/hbm_balance.json | 9 |
| sites/out/nerc_check.json | 9 |
| supply/money/out/money_ladder.json | 9 |
| supply/hbm/out/hbm_gap_run.json | 9 |
| supply/labor/out/labor_balance.json | 8 |
| supply/gas/out/gas_balance.json | 7 |
| supply/logic_wafers/out/logic_balance.json | 6 |
| sites/out/site_ledger.json | 6 |
| supply/credit/out/gpu_rent_check.json | 6 |
| supply/money/out/funding_check.json | 6 |
| demand/out/openrouter_bridge.json | 5 |
| gov/out/ercot_large_load_monthly.json | 5 |
| gov/out/ercot_side_run.json | 5 |
| supply/labor/out/mechanical_check.json | 5 |
| gov/out/gov_ledger.json | 4 |
| catalog/out/audit_2027_2028.json | 4 |
| recon/out/mix_check.json | 3 |
| gov/out/pjm_newer_lists.json | 3 |
| supply/dram/out/signals_check.json | 3 |
| supply/power_street/out/book_check.json | 3 |
| gov/out/census_dc.json | 2 |
| supply/credit/out/market_check.json | 2 |
| gov/out/miso_spp_newer_lists.json | 2 |
| supply/labor/inputs/state_customers.json | 1 |
| sites/out/texas_freeze_2028.json | 1 |
| supply/grid/out/valley_link_check.json | 1 |
| gov/out/doe_held_units.json | 1 |
| supply/hbm/out/hbm_slip_check.json | 1 |
| supply/labor/out/labor_outside_check.json | 1 |
