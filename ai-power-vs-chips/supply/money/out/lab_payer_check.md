# Lab payer check (WP60)

[I] OpenAI's and Anthropic's own plans pay for most of our 2027 lab build and for about three quarters of our 2028 lab build. 37-40% of the chips our money buys in 2027-2028 serve the two labs (WS18 shares). On our money view their compute bills grow 4.2x (OpenAI) and 4.5x (Anthropic) from 2026 to 2028, to about $224B and $191B; their plans grow spend (revenue plus cash burn) 3.1x and 3.4x. Scaled so that each lab's 2026 bill is paid, the plans cover 0.91 of the two labs' 2027 bill (0.81-1.01) and 0.74 of the 2028 bill (0.64-0.85). OpenAI is short in both years (0.76 and 0.74); Anthropic pays for 2027 (1.09) but not for 2028 (0.74): its plan takes burn to about zero in 2028 while its own TPU purchases rise by more than half. If the hosts cut purchases for the capacity the labs cannot pay for, our money falls 1.7 GW in 2027 (4%) and 4.8 GW in 2028 (10%; 2.6-6.6 GW), and the base chance that chips bind rises 3.6 points in 2027 (71% to 75%) and 4.3 points in 2028 (92% to 97%). This supports money capping chips (our base); it flips no year.
[I] The plans pay for our 2028 lab build only if 2028 revenue reaches about $252B at OpenAI (plan about $165B) and $278B at Anthropic (plan about $195B), or if the labs raise and burn about $167B and $84B in 2028 (plans about $80B and $5B). Revenue has run ahead of plan before (OpenAI raised its 2026 revenue about 16% during the year), and new money (OpenAI's IPO, targeted for 2027) cuts the 2028 money loss to 2.8 GW. We keep the call and the 45% money-ample weight until the labs' 2027 results show which way it goes.

| Lab | Year | Purchases GW (P50) | Live GW (P50) | Bill $B (P10-P50-P90) | Can pay $B (P50) | Coverage raw | Coverage scaled |
|---|---|---|---|---|---|---|---|
| OpenAI | 2026 | 5.78 | 4.6 | 47-53-60 | 60 | 1.12 | 1 (scaled) |
| OpenAI | 2027 | 8.20 | 10.8 | 119-131-144 | 113 | 0.86 | 0.76 (0.67-0.86) |
| OpenAI | 2028 | 8.59 | 18.9 | 205-224-244 | 186 | 0.83 | 0.74 (0.62-0.86) |
| Anthropic | 2026 | 4.90 | 3.4 | 38-42-46 | 50 | 1.18 | 1 (scaled) |
| Anthropic | 2027 | 7.93 | 9.1 | 96-105-114 | 135 | 1.29 | 1.09 (0.92-1.28) |
| Anthropic | 2028 | 9.76 | 17.5 | 175-191-207 | 168 | 0.88 | 0.74 (0.59-0.92) |

Both labs: {"purchases_gw_p10_p50_p90": {"2026": [10.08, 10.69, 11.29], "2027": [15.28, 16.12, 16.97], "2028": [17.48, 18.34, 19.2]}, "money_gw_p50_all_buyers": {"2026": 29.24, "2027": 43.08, "2028": 46.0}, "bill_b_p10_p50_p90": {"2026": [86.0, 95.0, 105.0], "2027": [218.0, 236.0, 255.0], "2028": [386.0, 414.0, 444.0]}, "can_pay_b_p10_p50_p90": {"2026": [104.0, 110.0, 116.0], "2027": [223.0, 248.0, 275.0], "2028": [310.0, 354.0, 402.0]}, "coverage_raw_p10_p50_p90": {"2026": [1.03, 1.15, 1.29], "2027": [0.92, 1.05, 1.2], "2028": [0.73, 0.85, 0.99]}, "coverage_scaled_p10_p50_p90": {"2027": [0.81, 0.91, 1.01], "2028": [0.64, 0.74, 0.85]}, "p_scaled_coverage_below_1": {"2027": 0.872, "2028": 0.999}, "excess_gw_p10_p50_p90": {"2027": [1.58, 2.69, 3.86], "2028": [3.88, 7.28, 10.0]}, "money_cut_gw_p10_p50_p90": {"2027": [1.0, 1.71, 2.45], "2028": [2.55, 4.82, 6.61]}, "money_cut_raw_gw_p10_p50_p90": {"2027": [0.0, 0.98, 1.96], "2028": [0.78, 2.7, 5.18]}, "money_factor_p10_p50_p90": {"2027": [0.9432, 0.9604, 0.9767], "2028": [0.8563, 0.8952, 0.9445]}}

Cases (base model, P50 change):

| Case | Cut 2027 GW | Cut 2028 GW | Chips bind 2027 (pts) | Chips bind 2028 (pts) | US chips 2028 P50 (GW) | Idle power end-2028 P50 (GW) |
|---|---|---|---|---|---|---|
| Median cut (spend scaled to 2026) | 1.71 | 4.82 | +3.6 | +4.3 | -3.0 | +3.5 |
| Labs fall short: 90th percentile of the cut | 2.45 | 6.61 | +5.3 | +5.3 | -4.1 | +5.0 |
| Labs at the good end: 10th percentile of the cut | 1.00 | 2.55 | +2.0 | +2.5 | -1.6 | +1.8 |
| Median cut without the 2026 scaling | 0.98 | 2.70 | +2.0 | +2.6 | -1.7 | +1.9 |
| OpenAI raises no new money: 2027 burn at most $40B and 2028 at most $25B (median cut) | 1.95 | 6.59 | +4.2 | +5.3 | -4.1 | +4.8 |
| Both labs raise more: burn at the top of its range in 2027-2028 (OpenAI $70B and $115B; Anthropic $60B and $45B) (median cut) | 0.79 | 2.82 | +1.6 | +2.8 | -1.8 | +1.9 |

Reading rule:
- [I] OpenAI, 2027: our money view needs about $150B of 2027 revenue at the planned $40B burn (plan about $105B), or about $93B of burn at the planned revenue. Its IPO (targeted for the first half of 2027) and the revenue in its filing are the test. Revenue on a path toward $150B, or a raise that funds a burn near $93B, pays for our OpenAI build; a burn held near $40B supports the cut (1.6 GW of money in 2027 and 1.8 GW in 2028 at P50).
- [I] Anthropic, 2028: its first annual report as a public company (for 2026, due by about the end of March 2027) gives the commitments by year, the compute share and the cash. Guidance for 2028 revenue near $278B, or a plan to keep burning about $84B in 2028, pays for our 2028 build; a plan that holds burn near zero supports the cut (3.0 GW of 2028 money at P50).
- [I] Each 10 points taken off the money-ample weight adds 2.1 points to the reconciled 2028 chance that chips are the limit (WP57). This test argues for less weight on the money-ample side; we keep 45% until the labs' 2027 results show whether they beat their plans again.

Checks: {"anthropic_bill_12m_to_2027_09_b_p10_p50_p90": [82.0, 89.0, 97.0], "anthropic_commitments_12m_over_our_bill_p50": 0.78, "anthropic_2026_bill_without_own_chip_purchases_b_p50": 25.0, "anthropic_epoch_q3_2026_rate_over_that_p50": 1.56, "openai_bill_2026_2028_b_p10_p50_p90": [373.0, 408.0, 447.0], "openai_can_pay_2026_2028_b_p10_p50_p90": [313.0, 358.0, 407.0], "openai_ft_compute_2026_2030_b": 856, "openai_bill_2026_2028_share_of_ft_five_years_p50": 0.48, "lab_share_of_money_gw_p50": {"2026": 0.366, "2027": 0.374, "2028": 0.399}, "pre_2026_capacity_bill_2028_b_p50": 31.0}

Caveats:
- [E] The labs' shares of each buyer's chips are WS18's (set for 2027-2028); 2026 uses the same shares.
- [E] The 2026 scaling assumes that the 2026 ratio of the labs' spend to our bill holds. If part of the 2026 gap is short-term compute bought at a premium (half of Anthropic's Q3 compute), the scaling is too harsh for 2027-2028: without it the 2028 cut is 2.7 GW, not 4.8 GW.
- [E] The plans are the labs' own, reported second hand. OpenAI's 2028 figures are our path between its 2027 plan and the FT's 2030 figure; Anthropic's 2027 figures lie between its 2026 run rate and its 2028 projection.
- [E] One for one: a GW of capacity that a lab cannot pay for replaces a GW of new purchases in the same year. Hosts may instead carry the capacity idle, or re-let it at lower rents (WP58).
- [E] Rents are WP59's contract values (its P10-P90 used as a range). The labs' deals may carry discounts, prepayments or equity-for-compute terms that change the cash timing.
- [F, secondary] / [E] Anthropic's amended S-1 lists $69.8B due in the 12 months to September 2027: 78% of our bill for that period ($89B at P50); short-term compute fits the rest.
- [E] Capacity live before 2026 is kept through 2028 at the 2026 rent. If those older contracts run off by 2028, the two labs' 2028 bill falls by up to $31B (P50), 7% of it.

Conviction: Low-medium. The plans are reported second hand and change often (OpenAI's 2026 burn ran 80% above plan); the shares and the 2026 scaling are our estimates. The direction (the labs' plans pay for less than our 2028 lab build) holds in more than 99% of draws within the plan ranges and in all six cases; the size (2.6-6.6 GW of 2028 money) does not.

Observed:
- OpenAI 2026 cash burn and plan: About $45B of cash burn in 2026, 80% above the $25B plan; 2026 revenue about $35B (raised about 16%); 2027 plan: revenue about $105B and burn about $40B; IPO slipped to H1 2027 (2026-12-01; [F, secondary]; oai_dec)
- OpenAI five-year plan: $278B of negative free cash flow over 2026-2030 (from about $305B in May); revenue from $36B (2026) to $350B (2030); $856B of compute and infrastructure; the cash raised could run out by 2028 without a new round (2026-09; [F, secondary]; oai_ft)
- OpenAI funding: $122B of committed capital closed 31 Mar 2026 at $852B post-money; revolving credit about $4.7B; confidential IPO filing 8 Jun 2026 (2026-06-08; [F, secondary]; oai_round)
- OpenAI capacity and revenue run rate: About 1.9 GW of compute at the end of 2025 (0.6 GW in 2024), annual recurring revenue above $20B then; near $70B in late September 2026 (Axios), about $50B by the FT's count (8 Oct) (2026-10-08; [F, secondary]; oai_capacity)
- Anthropic revenue: H1 2026 revenue $16.3B; Q3 $17B (Q2 $11.5B); run rate above $65B at end-July, about $81B at 31 October, above $100B expected by the end of 2026; internal 2028 projection $190-200B (2026-11; [F, secondary]; ant_rev)
- Anthropic compute cost: Compute was 58% of revenue in Q3 2026 (48% in Q2): $10B in the quarter, $5.0B of it bought under short-term commitments at a higher unit cost (2026-11-03; [F, secondary]; ant_compute)
- Anthropic commitments: About $895B of purchase commitments and leases in the amended S-1; $69.8B due in the 12 months after 30 Sep 2026; $447.5B before the end of 2030; about $213.8B subject to termination rights or conditions; $125-150B more of Google TPU expected for 2028-2031 outside the table (2026-11; [F, secondary]; ant_commit)
- Anthropic IPO: Priced 18 Nov 2026 at $83: $81.3B plus a $26B private placement (about $107B) (2026-11-18; [F, secondary]; ant_ipo)
- Lab compute spend growth (Epoch AI): Anthropic's compute and infrastructure spend grows about 4x a year, about $39B a year in Q3 2026; OpenAI's roughly 3x a year (2026-12; [F]; epoch_spend)

Sources:
- oai_dec: The Next Web https://thenextweb.com/news/openai-cash-burn-45-billion-2026-the-information ; Dealroom https://dealroom.co/news/177750-openai-s-2026-cash-burn-hits-45b-80-above-plan/ ; FourWeekMBA https://fourweekmba.com/ai-openais-2026-cash-burn-seen-at-45b-about-1-8x-its-plan/ ; TechNews https://finance.technews.tw/2026/12/03/openai-expects-to-burn-45bn-in-cash-this-year/
- oai_ft: Tom's Hardware https://www.tomshardware.com/tech-industry/artificial-intelligence/openai-projections-point-to-a-massive-usd278-billion-cash-burn-through-2030-that-exceeds-the-national-budgets-of-indonesia-and-norway-usd856-billion-compute-tab-outpaces-tenfold-revenue-surge ; TechRepublic https://www.techrepublic.com/article/news-openai-compute-costs-280-billion-cash-burn/ ; Crypto Briefing https://cryptobriefing.com/openai-projects-278b-cash-burn-through-2030/ ; The Decoder https://the-decoder.com/openai-adds-111-billion-to-its-cash-burn-forecast-as-ai-costs-spiral-beyond-projections/
- oai_round: OpenAI https://openai.com/index/accelerating-the-next-phase-ai/ ; Yahoo Finance https://finance.yahoo.com/markets/stocks/articles/openai-closes-122bn-funding-round-093126735.html ; TechCrunch https://techcrunch.com/2026/06/08/following-anthropic-openai-files-confidentially-for-ipo/
- oai_capacity: SiliconANGLE https://siliconangle.com/2026/01/19/openai-reveals-data-center-capacity-tripled-1-9gw-2025/ ; Yahoo Finance https://finance.yahoo.com/news/openai-computing-capacity-triples-1-183801881.html ; Axios https://axios.com/2026/09/29/scoop-openais-annual-recurring-revenue-nears-70b ; Bloomberg Law https://news.bloomberglaw.com/states-of-play/openais-annualized-revenue-nears-50-billion-ft-says
- ant_rev: Axios https://axios.com/2026/08/17/anthropic-revenue-run-rate-ipo-openai ; Gulf News https://gulfnews.com/world/americas/anthropic-on-track-to-top-100-billion-revenue-pace-ahead-of-potential-ipo-1.500680887 ; Stocktwits (Reuters) https://stocktwits.com/news-articles/markets/equity/anthropic-reportedly-projects-up-to-200-b-in-2028-revenue-as-ipo-draws-near/cZo6sAZRJKn ; Yahoo Finance https://finance.yahoo.com/technology/ai/articles/anthropic-ipo-valuation-hinges-190b-180823607.html
- ant_compute: TechCrunch https://techcrunch.com/2026/11/03/anthropic-is-still-grappling-with-the-economics-of-compute/ ; FourWeekMBA https://fourweekmba.com/ai-anthropic-runs-compute-as-one-pool-bill-is-48-of-revenue/
- ant_commit: FourWeekMBA https://fourweekmba.com/ai-anthropics-895b-compute-commitments-69-8b-due-in-a-year/ ; Bloomberg Law https://news.bloomberglaw.com/financial-accounting/anthropic-ipo-filing-reveals-nearly-900-billion-in-future-debt ; Fortune https://fortune.com/2026/10/26/anthropics-s-1-makes-clear-its-on-the-hook-for-billions-in-compute-its-customers-can-walk-at-any-time-2/ ; Unite.AI https://www.unite.ai/anthropic-details-long-term-compute-commitments-in-amended-ipo-filing/
- ant_ipo: The Next Web https://thenextweb.com/news/anthropic-ipo-prices-83-share-1-5-trillion-record-raise
- epoch_spend: Epoch AI https://epoch.ai/data-insights/anthropic-openai-compute-spend-growth
