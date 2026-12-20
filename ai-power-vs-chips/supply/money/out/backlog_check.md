# The five cloud sellers' backlog against our 2027-2028 money (WP59, 2026-12-18)

[I] The cloud backlog supports our 2027-2028 money for the five cloud sellers; it shows no shortfall. Microsoft, Alphabet, Amazon, Oracle and CoreWeave held $2,586.5B of contracted backlog at their latest quarter, 69% of it AI ($1,778B), up $1,262B in 12 months. At contract values built from our own costs ($68B per GW for 5 years of Nvidia capacity, $40B for custom chips) the AI backlog pays for 29.9 GW on full contracts: 1.18x the 25.4 GW that our money builds for these sellers under contract in 2026-2027, so 4.6 GW is already sold into 2028. Net adds slowed to $130B in the latest quarter from $315B a quarter over the year. Bookings ran at 21.3 GW a year over 12 months and 15.3 GW a year in the latest quarter, against a 2028 contracted build of 14.7 GW (1.45x and 1.05x). At the latest pace the chance that chips are the limit in 2028 moves -0.8 points (base model; +1.0 at the P10 of that pace); back at the 12-month pace, -8.5 points, with +3.5 GW of US chips. So the risk this test shows for 2028 is on the money-ample side. Microsoft is the weak seller: its RPO was flat in the latest quarter and it books about 0.8 GW a year against a 2.8 GW contracted 2028 build.

| Seller | As of | Backlog $B | 12-month change | Latest quarter | AI part P50 | GW sold P50 | Contracted build 2026 / 2027 / 2028 GW | Sold beyond 2026-27 build | GW booked a year: 12-month pace / latest quarter | Flow k 2028: latest quarter / 12-month |
|---|---|---|---|---|---|---|---|---|---|---|
| Microsoft | 2026-09-30 | 677 | +286.0 | -1.0 | 317 | 4.0 | 2.0 / 2.57 / 2.78 | -0.6 | 3.5 / 0.8 | 0.3 / 1.24 |
| Alphabet | 2026-09-30 | 561 | +406.0 | +47.0 | 399 | 8.6 | 2.63 / 4.11 / 4.13 | 1.9 | 8.3 / 4.6 | 1.12 / 2.03 |
| Amazon | 2026-09-30 | 578 | +378.0 | +82.0 | 381 | 6.6 | 2.88 / 3.95 / 4.0 | -0.2 | 6.1 / 5.5 | 1.38 / 1.53 |
| Oracle | 2026-11-30 | 638 | +115.0 | -26.0 | 549 | 8.7 | 2.19 / 2.38 / 2.25 | 4.2 | 2.1 / 2.5 | 1.11 / 0.92 |
| CoreWeave | 2026-09-30 | 132.5 | +76.9 | +28.3 | 132.5 | 2.0 | 1.16 / 1.52 / 1.51 | -0.7 | 1.3 / 1.9 | 1.27 / 0.88 |

Five sellers: {"backlog_b": 2586.5, "change_12m_b": 1261.9, "change_latest_q_b": 130.3, "change_per_q_avg_12m_b": 315.48, "ai_backlog_b_p10_p50_p90": [1731.517, 1778.1948, 1824.9514], "ai_share_p50": 0.687, "gw_sold_p10_p50_p90": [27.4, 29.9, 32.9], "contracted_build_gw_p10_p50_p90": {"2026": [10.1, 10.9, 11.6], "2027": [13.4, 14.5, 15.6], "2028": [13.6, 14.7, 15.8]}, "money_gw_p50_all_buyers": {"2026": 29.24, "2027": 43.08, "2028": 46.0}, "contracted_share_of_money_gw_p50": {"2026": 0.371, "2027": 0.337, "2028": 0.319}, "cover_of_2026_2027_build_p10_p50_p90": [1.06, 1.18, 1.33], "sold_beyond_2026_2027_build_gw_p10_p50_p90": [1.5, 4.6, 8.0], "gw_booked_per_yr_12m_pace_p10_p50_p90": [19.5, 21.3, 23.5], "gw_booked_per_yr_latest_q_pace_p10_p50_p90": [14.1, 15.3, 16.9], "gw_booked_per_yr_latest_q_pace_oracle_net_of_removals_p10_p50_p90": [10.7, 11.7, 13.0], "k_flow_2028_latest_q_pace_p10_p50_p90": [0.93, 1.05, 1.18], "k_flow_2028_12m_pace_p10_p50_p90": [1.29, 1.45, 1.64], "k_flow_2028_latest_q_pace_oracle_net_p10_p50_p90": [0.71, 0.8, 0.91], "k_upper_2028_latest_q_pace_p10_p50_p90": [1.03, 1.36, 1.75], "p_k_flow_below_1_latest_q_pace": 0.308, "p_k_flow_below_1_12m_pace": 0.0, "p_k_flow_below_1_latest_q_pace_oracle_net": 0.99, "change_latest_q_b_four_without_oracle": 156.3, "contract_value_b_per_gw_avg_p10_p50_p90": [52.3, 57.4, 62.2], "gw_per_100b_of_ai_bookings_p10_p50_p90": [1.61, 1.74, 1.91], "contract_value_5yr_b_per_gw_nvidia_custom_p50": [68.3, 39.8], "contract_per_dollar_of_it_5yr_nvidia_custom_p50": [2.18, 2.86], "ai_revenue_q_b_p10_p50_p90": [44.0, 48.0, 51.0], "signpost_net_adds_needed_per_q_b_p10_p50_p90": [160.0, 188.0, 217.0]}

Cases (2028, base model):

| Case | k | Money factor 2028 | US chips P50 (GW) | Gap P50 (GW) | P(chips the limit) | Change (points) | Idle power end-2028 P50 |
|---|---|---|---|---|---|---|---|
| Base | - | 1 | 29.1 | -12.2 | 92.4% | 0 | 10.0 |
| q3 pace p50 | 1.047 | 1.0149 | 29.5 | -11.8 | 91.6% | -0.8 | 9.6 |
| q3 pace p10 | 0.934 | 0.979 | 28.5 | -12.8 | 93.4% | +1.0 | 10.5 |
| pace 12m p50 | 1.453 | 1.1445 | 32.6 | -8.8 | 83.9% | -8.5 | 6.5 |
| upper q3 p50 | 1.359 | 1.1146 | 32.0 | -9.4 | 85.8% | -6.6 | 7.2 |

Reading rule:
- [I] Signpost: net backlog adds of about $188B a quarter across the five sellers ($160-217B) keep bookings level with the 2028 contracted build. The latest quarter added $130B (the four without Oracle $156B; Oracle -$26B net, with $42B of new contracts). Two more quarters below about $160B support money short of the 2028 build for these sellers (our base: money caps chips). Two quarters back near the 12-month average ($315B) support the money-ample side, where power is more often the limit in 2028.
- [I] Read Microsoft on its own (10% of the 2028 money GW). If its commercial RPO stays flat for two more quarters, its 2028 AI capex goes to its own use (Copilot, its own models) or falls short of our money.
- [I] Each 10 points moved onto the money-ample weight takes about 2.1 points off the reconciled 2028 chance that chips are the limit (WP57); 2028 changes to power only at a money-ample weight of 78%, against 45% now.
- [I] Rule of thumb: $100B of AI bookings pays for about 1.74 GW on full contracts; each $1 of Nvidia cluster capex sold to a third party needs about $2.18 of 5-year contracts.

Caveats:
- [E] The test covers the contracted part of the five sellers' build, 32% of the 2028 money GW. Meta, SpaceX/xAI, the labs' own chips, sovereign buyers, other neoclouds and the sellers' own use are outside it.
- [E] Full-term equivalents: older contracts have fewer years left, so the stock understates the GW in service under contract; part of the stock also pays for chips bought before 2026, which the 2026-2027 build leaves out. The two errors run in opposite directions.
- [E] Contract value per GW rests on our IT costs and a markup anchored on Oracle-OpenAI and the GB300 rents; an error of 10% in it moves every GW figure here by about 10%.
- [E] A seller that books more than its contracted build (Alphabet, Amazon) may sell more of the same capacity to others instead of building more, so k above 1 is an upper bound on extra money.
- [F, secondary] Oracle's -$26B includes contracts removed under the November remote-access rule. Counted as negative bookings, the latest quarter books 11.7 GW a year (k 0.80).
- [E] Microsoft rents neocloud capacity (Nscale, Nebius, IREN, CoreWeave) to serve part of its backlog; 1.0 GW comes off Microsoft's GW sold and its 12-month bookings so that capacity is not counted twice.

Conviction: Medium-low. The backlogs are reported; the AI shares, contracted shares and contract values are our estimates (each about +/-15-25%). The test covers a third of the 2028 money.

Checks: {"oracle_openai_b_per_gw_yr": 13.33, "revenue_b_per_gw_yr_nvidia_5yr_p50": 13.67, "ai_revenue_vs_contracted_gw_in_service": "AI revenue of about $48B a quarter at about $11.5B per GW-year is 16.6 GW of contracted AI capacity in service (P50)"}

Observed:
- Microsoft commercial RPO [F, secondary]: $677B at 30 Sep 2026 (+73% y/y; weighted average duration 2.3 years) against $678B at 30 Jun 2026 (+84%); about 45% of the $625B at 31 Dec 2025 was OpenAI (an outside estimate puts it at $281B); Microsoft said all of the June-quarter sequential growth came from customers outside frontier model companies and warned that the large OpenAI contracts make backlog growth bumpy
- Google Cloud backlog [F, secondary]: $561B at 30 Sep 2026, up from $514B at 30 Jun, $460B at 31 Mar and $155B at 30 Sep 2025; just over 55% to be recognized within 24 months; Cloud revenue $30.7B, about double a year earlier
- AWS backlog [F, secondary]: $578B at 30 Sep 2026 (weighted average remaining life 6.1 years), up from $496B at 30 Jun (6.4 years) and about $200B a year earlier; AWS revenue $46.0B (+39%)
- Oracle RPO [F, secondary]: $638B at 30 Nov 2026, down $26B in the quarter and up $115B in a year; $42B of new contracts in the quarter (Meta and Google named) against contracts removed under the remote-access rule; 15% within 12 months, 39% in months 13-36
- CoreWeave backlog [F, secondary]: $132.5B at 30 Sep 2026, up from $104.2B at 30 Jun and $55.6B at 30 Sep 2025; more than half in contracts that start delivery by the end of 2026; revenue $3.66B (+168%)
- Oracle-OpenAI contract [F, secondary]: about $300B over about five years for about 4.5 GW, service from 2027 (about $60B a year)
