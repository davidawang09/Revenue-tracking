# Raw-store check (WP110)

Each python line of the rebuild record, run on a scratch copy under rebuild/raw_runner.py (the script's own roundings to 1-4 decimals kept at 9 decimals), each JSON output compared leaf by leaf with the stored file.

- Lines run: 98; failed: 0; skipped: 0; 43.9 minutes.
- Stored numbers compared: 101563; raw value differs by the store's rounding: 61412.
- Flags (the stored and the raw value round differently at 1-3 fewer decimals): 3445 in 75 files.
- Text outputs with lines that change under the runner (text built from stored, rounded values): 31 files, 612 lines.
- Doc candidates (main, supply, rent, recon, db, report, ledger): 96 lines; read each by hand.
- Chart numbers read: 3324; flagged (only a stored value rounds to it): 0.
- Stored numbers that are not their raw value rounded once (the raw value is more than half a unit away, so the store was built from rounded parts or a rounded value changed a branch): 0 in 0 files.

## Doc candidates

| Doc | Line | Shows | Raw shows | Stored | Raw | Output and path | Flags on the line |
|---|---|---|---|---|---|---|---|
| db | 214 | 1.3 | 1.2 | 1.25 | 1.249880035 | supply/rent/out/rent_balance.json /rent_links[7]/volume_index_p50/2027 | 2 |
| ledger | 331 | 4.8 | 4.7 | 4.75 | 4.74731948 | supply/accelerators/out/epoch_rollup.json /by_year_vendor/2024/Nvidia/facility_gw_ours | 1 |
| ledger | 334 | 3 | 2 | 2.5 | 2.4985248294 | supply/power_street/out/vrt_check.json /paths/lead_ai_p90/rent_b/2030 | 1 |
| ledger | 350 | 1 | 0 | 0.5 | 0.49625625 | supply/accelerators/out/epoch_rollup.json /quarterly_2026/Q3/Amazon/facility_gw_ours | 1 |
| ledger | 589 | 2.8 | 2.7 | 2.75 | 2.746824839 | supply/chains/out/chains_balance.json /chips_2027_2028_by_buyer_mean_gw/OpenAI/Oracle | 2 |
| main | 86 | 4 | 3 | 3.5 | 3.484087204 | supply/rent/out/rent_balance.json /worlds/worlds/caps_arrives/by_link_p50_b/optics/2029 | 1 |
| main | 159 | 5.0 | 4.9 | 4.95 | 4.9474709345 | chain/out/chain.json /step3_chips_and_hbm/2029/hbm_in_chips_eb | 1 |
| main | 311 | 3 | 2 | 2.5 | 2.499537763 | supply/bridge_to_grid/out/bridge_balance.json /onsite_load_gw/2026/v4_6_ob_1_5[1] | 1 |
| main | 418 | 2.1 | 2.0 | 2.05 | 2.049997649 | supply/dram/out/dram_balance.json /ws25_2029_2030/nand/bits_sold_index/2030[0] | 1 |
| main | 461 | 2.5 | 2.4 | 2.45 | 2.445697758 | supply/credit/out/debt_by_site.json /instruments[3]/late_at_end_2028_b/low | 2 |
| main | 529 | 18 | 17 | 17.5 | 17.478834159 | supply/money/out/lab_payer_check.json /labs/OpenAI/live_gw_p10_p50_p90/2028[0] | 1 |
| main | 565 | 17 | 16 | 16.5 | 16.4711456 | supply/power_street/out/ipp_check.json /display/companies/tln/market_value_b | 1 |
| main | 763 | 1.15 | 1.14 | 1.145 | 1.1446341463 | supply/dram/out/street_check.json /cost_per_bit_index/hbm/2029 | 1 |
| main | 858 | -1.3 | -1.2 | -1.25 | -1.249365013 | supply/power_street/out/turbine_check.json /display/siemens_energy/sensitivity_k/price_low | 1 |
| main | 1011 | 14.7 | 14.6 | 14.65 | 14.649999999 | supply/power_street/out/vrt_check.json /display/r26_b | 1 |
| main | 1138 | 21 | 20 | 20.5 | 20.458556715 | model/results/gap_results_v4.json /scenarios/nonai_at_2018_2024_pace[0]/energized[2] | 1 |
| main | 1149 | 5.4 | 5.3 | 5.35 | 5.348284504 | supply/bridge_to_grid/out/hybrid_check_ercot.json /us_flat_rate_extreme/ratio_to_ercot_flow_p50/2028 | 1 |
| main | 1151 | 2 | 1 | 1.5 | 1.4950571448 | supply/power_street/out/turbine_check.json /display/gev/k_at_10pct/ours_p50 | 1 |
| main | 1152 | 21 | 20 | 20.5 | 20.458556715 | model/results/gap_results_v4.json /scenarios/nonai_at_2018_2024_pace[0]/energized[2] | 1 |
| main | 1617 | 1.4 | 1.3 | 1.35 | 1.349987316 | model/results/gap_results_v4.json /scenarios/v4_6_onsite[0]/ob[0] | 6 |
| main | 1668 | 2 | 1 | 1.5 | 1.456424875 | supply/transformers/out/transformers_balance.json /need/2028/gva/fuel_cell_padmount[0] | 1 |
| main | 1669 | 2 | 1 | 1.5 | 1.4610162216 | supply/money/out/backlog_check.json /sellers/CoreWeave/gw_booked_per_yr_12m_pace_p10_p50_p90[2] | 1 |
| rent | 9 | 645 | 644 | 644.5 | 644.49631636 | supply/rent/out/rent_balance.json /worlds/worlds/caps_arrives/pool_b/2029[0] | 1 |
| rent | 93 | 3.1 | 3.0 | 3.05 | 3.0464084047 | chain/out/chain.json /step3_chips_and_hbm/2026/hbm_in_chips_eb | 1 |
| rent | 110 | 1.7 | 1.6 | 1.65 | 1.646749975 | supply/ai_share/out/ai_share_balance.json /reuse[4]/total_gw[0] | 3 |
| rent | 111 | 1.7 | 1.6 | 1.65 | 1.646749975 | supply/ai_share/out/ai_share_balance.json /reuse[4]/total_gw[0] | 3 |
| rent | 112 | 3.1 | 3.0 | 3.05 | 3.048989028 | supply/turbines/out/turbines_balance.json /supply_lens/by_class/igts/2028[2] | 2 |
| rent | 145 | 4.2 | 4.1 | 4.15 | 4.1464551705 | supply/gas/out/gas_balance.json /by_year/2029/gas_grid_bcfd[1] | 1 |
| rent | 176 | 10 | 9 | 9.5 | 9.482304151 | model/results/gap_results_v4.json /scenarios/recon_power_17gw_pace[2]/btm_load[2] | 1 |
| rent | 205 | 3.9 | 3.8 | 3.85 | 3.849796003 | supply/credit/out/credit_balance.json /views/sets/outside_view/idle_power/2029/site_ledger_case_mean_cash_b/ig4 | 1 |
| rent | 229 | 0.81 | 0.80 | 0.805 | 0.80487572 | supply/us_share/out/us_share_balance.json /gap_model_cases/us_share_ws22_ledger_lens[3][2] | 5 |
| rent | 331 | 1 | 0 | 0.5 | 0.495996671 | supply/credit/out/credit_balance.json /views/base_rates/cases/mid/idle_chips_by_holder/2027/other/ebitda_delayed_b[0] | 2 |
| rent | 369 | 0.65 | 0.64 | 0.645 | 0.644641184 | supply/money/out/money_balance.json /ws21_2029_2030/ai_it_share_p50/2029/Sovereign, enterprise, other | 1 |
| report | 105 | 1 | 0 | 0.5 | 0.499293379 | model/results/gap_results_v4.json /recon_grid/cells/pace_25gw/ours[1]/mean_idle_power_end | 1 |
| report | 144 | 4 | 3 | 3.5 | 3.484087204 | supply/rent/out/rent_balance.json /worlds/worlds/caps_arrives/by_link_p50_b/optics/2029 | 1 |
| report | 236 | 5.0 | 4.9 | 4.95 | 4.9474709345 | chain/out/chain.json /step3_chips_and_hbm/2029/hbm_in_chips_eb | 1 |
| report | 720 | 2.1 | 2.0 | 2.05 | 2.049997649 | supply/dram/out/dram_balance.json /ws25_2029_2030/nand/bits_sold_index/2030[0] | 1 |
| report | 786 | 2.5 | 2.4 | 2.45 | 2.445697758 | supply/credit/out/debt_by_site.json /instruments[3]/late_at_end_2028_b/low | 2 |
| report | 968 | 1.8 | 1.7 | 1.75 | 1.74884068 | model/results/chip_inputs_v4.json /chip27_parts/substrate_parts/sap_growth_p10_p50_p90[1] | 2 |
| report | 1063 | 2.3 | 2.2 | 2.25 | 2.247625302 | supply/credit/out/credit_balance.json /views/base_rates/cases/base/idle_power/2029/site_ledger_case_mean_cash_b/other | 1 |
| report | 1125 | 2.2 | 2.1 | 2.15 | 2.1497569 | supply/accelerators/out/epoch_rollup.json /quarterly_2026/Q2/Nvidia/chip_gw | 2 |
| report | 1259 | 18 | 17 | 17.5 | 17.478834159 | supply/money/out/lab_payer_check.json /labs/OpenAI/live_gw_p10_p50_p90/2028[0] | 1 |
| report | 1318 | 17 | 16 | 16.5 | 16.4711456 | supply/power_street/out/ipp_check.json /display/companies/tln/market_value_b | 1 |
| report | 1460 | 0.81 | 0.80 | 0.805 | 0.80487572 | supply/us_share/out/us_share_balance.json /gap_model_cases/us_share_ws22_ledger_lens[3][2] | 4 |
| supply | 42 | 4 | 3 | 3.5 | 3.497935792 | supply/grid/out/grid_balance.json /regions/SERC/2028[1] | 1 |
| supply | 141 | 18.8 | 18.7 | 18.75 | 18.748994904 | supply/accelerators/out/plan_2027.json /plan_2027/by_vendor/Nvidia/products/R200/facility_gw_p10_p50_p90[1] | 1 |
| supply | 384 | 4.8 | 4.7 | 4.75 | 4.74731948 | supply/accelerators/out/epoch_rollup.json /by_year_vendor/2024/Nvidia/facility_gw_ours | 1 |
| supply | 515 | 45.6 | 45.5 | 45.55 | 45.545212755 | model/results/chip_inputs_v4.json /chip27[2] | 1 |
| supply | 591 | -13 | -12 | -12.5 | -12.46996599 | model/results/gap_results_v4.json /scenarios/v4_6_onsite[1]/gap[0] | 1 |
| supply | 610 | 2.2 | 2.1 | 2.15 | 2.1497569 | supply/accelerators/out/epoch_rollup.json /quarterly_2026/Q2/Nvidia/chip_gw | 1 |
| supply | 625 | 1.9 | 1.8 | 1.85 | 1.845228829 | supply/racks/out/racks_balance.json /by_year/2028/odm/supply_over_need_p10_p50_p90[1] | 1 |
| supply | 734 | 1.6 | 1.5 | 1.55 | 1.545454545 | supply/rent/out/rent_balance.json /rent_links[8]/volume_index_p50/2028 | 2 |
| supply | 764 | 4 | 3 | 3.5 | 3.4987499999 | supply/money/out/money_ladder.json /singles/labs_p50/2028_delta/reconciled_pts | 1 |
| supply | 858 | 21 | 20 | 20.5 | 20.458556715 | model/results/gap_results_v4.json /scenarios/nonai_at_2018_2024_pace[0]/energized[2] | 1 |
| supply | 862 | 2.4 | 2.3 | 2.35 | 2.347208649 | supply/money/out/money_balance.json /money_gw_by_buyer_p50/2028/Oracle | 1 |
| supply | 872 | 2 | 1 | 1.5 | 1.4950571448 | supply/power_street/out/turbine_check.json /display/gev/k_at_10pct/ours_p50 | 1 |
| supply | 873 | 4 | 3 | 3.5 | 3.4541826675 | supply/money/out/backlog_check.json /sellers/Microsoft/gw_booked_per_yr_12m_pace_p10_p50_p90[1] | 2 |
| supply | 877 | -1.3 | -1.2 | -1.25 | -1.249365013 | supply/power_street/out/turbine_check.json /display/siemens_energy/k/ours_p50 | 1 |
| supply | 878 | 2.0 | 1.9 | 1.95 | 1.947395324 | supply/accelerators/out/plan_2027.json /plan_2027/by_vendor/Other ASICs/chip_gw_p10_p50_p90[1] | 1 |
| supply | 880 | 1.7 | 1.6 | 1.65 | 1.646822227 | supply/accelerators/out/plan_2027.json /plan_2027/by_vendor/Google/products/TPU v7 (tail)/facility_gw_p10_p50_p90[2] | 5 |
| supply | 883 | 1.6 | 1.5 | 1.55 | 1.545269774 | supply/logic_wafers/out/logic_balance.json /calibration_2026/k_implied_sa_share_p10_p50_p90[2] | 1 |
| supply | 940 | 7.8 | 7.7 | 7.75 | 7.748058843 | supply/turbines/out/turbines_balance.json /grid_gas_eia860m/2027/realistic_gw_p10_p50_p90[2] | 1 |
| supply | 955 | 6 | 5 | 5.5 | 5.4958148131 | supply/power_street/out/vrt_check.json /paths/w_arrives/op_income_b/2028 | 1 |
| supply | 985 | 3 | 2 | 2.5 | 2.4999999999 | supply/money/out/lab_payer_check.json /cases/cases/labs_beat/2028_delta/p_chips_bind_pts | 1 |
| supply | 1137 | 15 | 14 | 14.5 | 14.4997334 | supply/labor/out/labor_balance.json /hot_spots/states[5]/share_2027_pct | 1 |
| supply | 1240 | 1.8 | 1.7 | 1.75 | 1.74884068 | model/results/chip_inputs_v4.json /chip27_parts/substrate_parts/sap_growth_p10_p50_p90[1] | 1 |
| supply | 1245 | 0.8 | 0.7 | 0.75 | 0.7451304115 | supply/standby/out/standby_balance.json /by_year/2028/ratio_us/grid_rules[0] | 1 |
| supply | 1248 | 0.65 | 0.64 | 0.645 | 0.644641184 | supply/money/out/money_balance.json /ws21_2029_2030/ai_it_share_p50/2029/Sovereign, enterprise, other | 1 |
| supply | 1258 | 5.8 | 5.7 | 5.75 | 5.74989134 | supply/credit/out/debt_by_site.json /totals/by_holder/developer/late_with_model_miso_cap_b/2027/mid | 1 |
| supply | 1259 | 2.8 | 2.7 | 2.75 | 2.7484529392 | supply/power_street/out/vrt_check.json /display/k_at_10pct/lead | 1 |
| supply | 1261 | 1.6 | 1.5 | 1.55 | 1.545269774 | supply/logic_wafers/out/logic_balance.json /calibration_2026/k_implied_sa_share_p10_p50_p90[2] | 4 |
| supply | 1302 | 1.2 | 1.1 | 1.15 | 1.14661787 | supply/credit/out/credit_balance.json /views/sets/inside_view/idle_power/2028/site_ledger_case_mean_cash_b/other | 5 |
| supply | 1381 | 2.3 | 2.2 | 2.25 | 2.247625302 | supply/credit/out/credit_balance.json /views/base_rates/cases/base/idle_power/2029/site_ledger_case_mean_cash_b/other | 1 |
| supply | 1492 | 14.7 | 14.6 | 14.65 | 14.649999999 | supply/power_street/out/vrt_check.json /display/r26_b | 1 |
| supply | 1535 | 2.4 | 2.3 | 2.35 | 2.347208649 | supply/money/out/money_balance.json /money_gw_by_buyer_p50/2028/Oracle | 1 |
| supply | 1718 | 2.0 | 1.9 | 1.95 | 1.947395324 | supply/accelerators/out/plan_2027.json /plan_2027/by_vendor/Other ASICs/chip_gw_p10_p50_p90[1] | 1 |
| supply | 1731 | 2.2 | 2.1 | 2.15 | 2.1497569 | supply/accelerators/out/epoch_rollup.json /quarterly_2026/Q2/Nvidia/chip_gw | 4 |
| supply | 1735 | 2.2 | 2.1 | 2.15 | 2.1497569 | supply/accelerators/out/epoch_rollup.json /quarterly_2026/Q2/Nvidia/chip_gw | 6 |
| supply | 1891 | 1.2 | 1.1 | 1.15 | 1.149923926 | supply/dram/out/dram_balance.json /prices/standard_dram_makers/rent_per_bit_2028_vs_now[0] | 3 |
| supply | 1925 | 12.5 | 12.4 | 12.45 | 12.445 | supply/census_imports/out/arrivals_gw.json /monthly[3]/ict_exports | 2 |
| supply | 2031 | 2.8 | 2.7 | 2.75 | 2.7484529392 | supply/power_street/out/vrt_check.json /display/k_at_10pct/lead | 1 |
| supply | 2189 | 0.2 | 0.1 | 0.15 | 0.1475000000 | supply/optics/out/fiber_gap_run.json /cases/bottom_up/own/points_by_chip_path/2027/low | 2 |
| supply | 2306 | 1 | 0 | 0.5 | 0.499823675 | supply/facility_power/out/facility_power_balance.json /components/nvidia_other_share_2027[1] | 1 |
| supply | 2312 | 0.14 | 0.13 | 0.135 | 0.13489403 | supply/chains/out/chains_balance.json /sites[11]/exp_add_2027_gw | 1 |
| supply | 2419 | 10 | 9 | 9.5 | 9.497337973 | supply/grid/out/grid_balance.json /ws19/regions/ERCOT/2030[2] | 1 |
| supply | 2421 | 3 | 2 | 2.5 | 2.494947278 | supply/grid/out/grid_balance.json /regions/MISO/2028[0] | 1 |
| supply | 2598 | 2.2 | 2.1 | 2.15 | 2.1497569 | supply/accelerators/out/epoch_rollup.json /quarterly_2026/Q2/Nvidia/chip_gw | 1 |
| supply | 2602 | 23.0 | 22.9 | 22.95 | 22.94856044 | supply/turbines/out/turbines_balance.json /ws20/blend_gw_p10_p50_p90/2030[1] | 2 |
| supply | 2612 | 1.2 | 1.1 | 1.15 | 1.145382318 | supply/credit/out/debt_by_site.json /totals/by_holder/neocloud/late_b/2027/high | 3 |
| supply | 2619 | 2.5 | 2.4 | 2.45 | 2.445697758 | supply/credit/out/debt_by_site.json /instruments[3]/late_at_end_2028_b/low | 1 |
| supply | 2623 | 1.6 | 1.5 | 1.55 | 1.545454545 | supply/rent/out/rent_balance.json /rent_links[8]/volume_index_p50/2028 | 2 |
| supply | 2628 | 2.8 | 2.7 | 2.75 | 2.746824839 | supply/chains/out/chains_balance.json /chips_2027_2028_by_buyer_mean_gw/OpenAI/Oracle | 1 |
| supply | 2631 | 2 | 1 | 1.5 | 1.4950571448 | supply/power_street/out/turbine_check.json /display/gev/k_at_10pct/ours_p50 | 1 |
| supply | 2722 | 3.8 | 3.7 | 3.75 | 3.747799826 | supply/credit/out/credit_balance.json /views/worlds/ample_arrives/idle_power/2030/site_ledger_case_mean_cash_b/neo | 1 |
| supply | 2750 | 1.6 | 1.5 | 1.55 | 1.545454545 | supply/rent/out/rent_balance.json /rent_links[8]/volume_index_p50/2028 | 2 |
| supply | 2919 | 0.65 | 0.64 | 0.645 | 0.644641184 | supply/money/out/money_balance.json /ws21_2029_2030/ai_it_share_p50/2029/Sovereign, enterprise, other | 1 |

## Flags by output file

| File | Flags |
|---|---|
| model/results/gap_results_v4.json | 653 |
| supply/credit/out/credit_balance.json | 437 |
| recon/out/capex_guide_reading.json | 317 |
| supply/rent/out/rent_balance_raw.json | 166 |
| recon/out/weights_breakeven.json | 165 |
| supply/rent/out/rent_balance.json | 146 |
| supply/power_street/out/guide_book.json | 118 |
| supply/dram/out/dram_balance.json | 99 |
| supply/chains/out/chains_balance.json | 80 |
| gov/out/ercot_gen_forecast.json | 76 |
| supply/turbines/out/turbines_balance.json | 67 |
| gov/out/nerc_margins.json | 63 |
| supply/us_share/out/us_share_balance.json | 56 |
| supply/power_street/out/turbine_check.json | 54 |
| supply/money/out/money_balance.json | 52 |
| supply/power_street/out/ipp_check.json | 47 |
| supply/power_street/out/vrt_check.json | 43 |
| supply/power_street/out/avgo_check.json | 39 |
| recon/out/recon.json | 37 |
| supply/census_imports/out/arrivals_gw.json | 36 |
| supply/facility_power/out/facility_power_balance.json | 35 |
| supply/accelerators/out/epoch_rollup.json | 34 |
| supply/credit/out/debt_by_site.json | 34 |
| gov/out/eia_pipeline.json | 33 |
| supply/dram/out/street_check.json | 33 |
| chain/out/chain.json | 31 |
| gov/out/ercot_gis.json | 27 |
| supply/ai_share/out/ai_share_balance.json | 27 |
| supply/bridge_to_grid/out/bridge_balance.json | 25 |
| model/results/gap_results_v3.json | 23 |
| supply/standby/out/standby_balance.json | 23 |
| supply/optics/out/fiber_gap_run.json | 23 |
| supply/grid/out/grid_balance.json | 22 |
| supply/racks/out/racks_balance.json | 21 |
| supply/power_street/out/nvda_check.json | 18 |
| supply/us_share/inputs/epoch_imports_extract.json | 17 |
| sites/out/ontime_backtest.json | 15 |
| supply/optics/out/optics_balance.json | 15 |
| supply/money/out/lab_payer_check.json | 13 |
| supply/money/out/money_ladder.json | 13 |
| supply/bridge_to_grid/out/hybrid_check_ercot.json | 12 |
| sites/out/arrival_base_rates.json | 12 |
| supply/money/out/backlog_check.json | 12 |
| supply/accelerators/out/plan_2027.json | 11 |
| supply/transformers/out/transformers_balance.json | 11 |
| model/results/chip_inputs_v4.json | 11 |
| supply/binding_map/out/binding_map.json | 11 |
| supply/optics/out/fiber_check.json | 11 |
| supply/hbm/out/hbm_balance.json | 9 |
| sites/out/nerc_check.json | 9 |
| supply/labor/out/labor_balance.json | 8 |
| supply/grid/out/room_2029_2030.json | 8 |
| supply/grid/out/risks_2029_2030.json | 8 |
| supply/gas/out/gas_balance.json | 7 |
| supply/money/out/funding_check.json | 7 |
| supply/logic_wafers/out/logic_balance.json | 6 |
| sites/out/site_ledger.json | 6 |
| supply/credit/out/gpu_rent_check.json | 6 |
| demand/out/openrouter_bridge.json | 5 |
| gov/out/ercot_large_load_monthly.json | 5 |
| supply/labor/out/mechanical_check.json | 5 |
| gov/out/gov_ledger.json | 4 |
| catalog/out/audit_2027_2028.json | 4 |
| recon/out/mix_check.json | 3 |
| gov/out/pjm_newer_lists.json | 3 |
| supply/dram/out/signals_check.json | 3 |
| supply/power_street/out/book_check.json | 3 |
| gov/out/census_dc.json | 2 |
| supply/credit/out/market_check.json | 2 |
| supply/screen/out/shocks.json | 2 |
| gov/out/miso_spp_newer_lists.json | 2 |
| supply/labor/inputs/state_customers.json | 1 |
| gov/out/ercot_side_run.json | 1 |
| gov/out/doe_held_units.json | 1 |
| supply/labor/out/labor_outside_check.json | 1 |
