# Turbine makers: what the share prices pay for, against our turbine path (as of 2026-12-31)

Inputs: supply/power_street/inputs/turbine_street.json (labels F, F2, E there); every number computed here is E. Source: supply/power_street/turbine_check.py. Numbers here are rounded half-up once, from the raw values.

k = the share of the covered segments' 2030 rent that the price keeps for good after the order book (2033 on). k = 0: margins fall to normal after 2032; k = 1: the 2030 rent kept for good. Central: discount rate 9%, growth 3%, cash conversion at the mid, no net cash.

## GE Vernova (price $807.05; market value $211.4B)

| Case | 2030 margin (covered segment) | 2030 rent (B) | k | Implied steady margin | Value a share, k = 0 | Value a share, k = 1 | Price / value at k = 0 |
|---|---|---|---|---|---|---|---|
| Our turbine path (P50); other segments at the company's targets | 28.4% | 6.77 | 1.20 | power 31.8% | $526 | $761 | 1.53 |
| Our turbine path (P10) | 26.4% | 6.01 | 1.38 | power 32.3% | $519 | $727 | 1.55 |
| Our turbine path (P90) | 31.2% | 7.85 | 0.99 | power 31.0% | $537 | $809 | 1.50 |
| Our turbine and grid-gear paths (P50) | 28.4% | 8.91 | 1.29 | power 33.3%, electrification 20.7% | $411 | $719 | 1.97 |
| Rent model case: power orders stop in 2028 (order-book multiple 1.3, not 1.7) | 24.4% | 5.21 | 1.65 | power 33.1% | $510 | $690 | 1.58 |
| The company's own margins (held after its last target year) | 22.0% | 4.28 | 2.08 | power 33.8% | $499 | $648 | 1.62 |

Buyer's return a year at today's price (WP77; central growth and cash conversion, no net cash), k = 0 / k = 1: ours_p50 6.7% / 8.7%; ours_p10 6.7% / 8.4%; ours_p90 6.8% / 9.0%; ours_both_links 5.6% / 8.3%; orders_stop_2028 6.6% / 8.1%; company 6.6% / 7.8%.
k at a 10% rate (the hurdle of the other market checks; WP77): ours_p50 1.81; ours_p10 2.08; ours_p90 1.52; ours_both_links 1.76; orders_stop_2028 2.46; company 3.08.
Entry levels at 10% (WP78; the value per share at the hurdle, which does not depend on the price), k = 0 / k = 1: ours_p50 $461 / $652; ours_p10 $454 / $624; ours_p90 $471 / $693; ours_both_links $365 / $616; orders_stop_2028 $445 / $592; company $435 / $555.
Entry levels by hurdle (WP79; our P50 case, k = 0 / k = 1): 8% $618 / $913; 9% $526 / $761; 10% $461 / $652; 11% $411 / $570; 12% $372 / $507.

Long-run growth at which the price needs no rent after the order book (and the full 2030 rent), at r = 9%: ours_p50 5.5% (3.4%); ours_both_links 6.6% (3.7%); company 5.7% (4.3%).

Sensitivities on our P50 path:

- net_cash_counted: k 0.97 (implied steady margin 27.9%; price $807.05).
- services_tail_g5: k 0.24 (implied steady margin 15.1%; price $807.05).
- price_low: k 1.20 (implied steady margin 31.8%; price $807.05).
- price_high: k 1.24 (implied steady margin 32.5%; price $816.09).
- conversion_low: k 1.43 (implied steady margin 35.8%; price $807.05).
- conversion_high: k 1.00 (implied steady margin 28.3%; price $807.05).
- record_price_on_todays_path: k 2.77 (implied steady margin 59.1%; price $1174.86).
- normal_at_2024_margin: k 1.32 (implied steady margin 32.1%; price $807.05). Normal margin 12.5%; our 2030 margin 27.4%; value a share $543 at k = 0 and $743 at k = 1; growth needed with no rent after the order book 5.4%.
- normal_at_2025_margin: k 1.60 (implied steady margin 32.6%; price $807.05). Normal margin 14.7%; our 2030 margin 25.9%; value a share $566 at k = 0 and $717 at k = 1; growth needed with no rent after the order book 5.1%.

Grid (486 points): our P50 path k -0.09 to 2.86 (P10 0.30, median 1.11, P90 2.05; 56% of points at k >= 1); company case k -0.03 to 4.77 (median 1.93).

k by discount rate (rows) and growth (columns), our P50 path:

| r \ g | 2% | 3% | 4% | 5% |
|---|---|---|---|---|
| 8% | 1.12 | 0.64 | 0.19 | -0.24 |
| 9% | 1.72 | 1.20 | 0.70 | 0.24 |
| 10% | 2.38 | 1.81 | 1.28 | 0.77 |

## Siemens Energy (price EUR 139.96; market value EUR 118.3B)

| Case | 2030 margin (covered segment) | 2030 rent (B) | k | Implied steady margin | Value a share, k = 0 | Value a share, k = 1 | Price / value at k = 0 |
|---|---|---|---|---|---|---|---|
| Our turbine path (P50); other segments at the company's targets | 20.7% | 2.95 | -0.69 | gas_services 2.6% | EUR 161 | EUR 191 | 0.87 |
| Our turbine path (P10) | 19.5% | 2.62 | -0.75 | gas_services 2.9% | EUR 160 | EUR 187 | 0.87 |
| Our turbine path (P90) | 22.4% | 3.42 | -0.64 | gas_services 2.1% | EUR 162 | EUR 198 | 0.86 |
| Our turbine and grid-gear paths (P50) | 20.7% | 5.11 | 0.29 | gas_services 13.1%, grid_technologies 10.7% | EUR 125 | EUR 177 | 1.12 |
| Rent model case: power orders stop in 2028 (order-book multiple 1.3, not 1.7) | 18.2% | 2.27 | -0.81 | gas_services 3.3% | EUR 159 | EUR 182 | 0.88 |
| The company's own margins (held after its last target year) | 25.0% | 4.14 | -0.57 | gas_services 1.5% | EUR 164 | EUR 207 | 0.85 |

Buyer's return a year at today's price (WP77; central growth and cash conversion, no net cash), k = 0 / k = 1: ours_p50 9.9% / 11.2%; ours_p10 9.9% / 11.0%; ours_p90 10.0% / 11.4%; ours_both_links 8.3% / 10.6%; orders_stop_2028 9.8% / 10.8%; company 10.1% / 11.8%.
k at a 10% rate (the hurdle of the other market checks; WP77): ours_p50 0.04; ours_p10 0.09; ours_p90 -0.01; ours_both_links 0.73; orders_stop_2028 0.16; company -0.05.
Entry levels at 10% (WP78; the value per share at the hurdle, which does not depend on the price), k = 0 / k = 1: ours_p50 EUR 139 / EUR 164; ours_p10 EUR 138 / EUR 160; ours_p90 EUR 140 / EUR 169; ours_both_links EUR 109 / EUR 152; orders_stop_2028 EUR 137 / EUR 156; company EUR 142 / EUR 177.
Entry levels by hurdle (WP79; our P50 case, k = 0 / k = 1): 8% EUR 192 / EUR 230; 9% EUR 161 / EUR 191; 10% EUR 139 / EUR 164; 11% EUR 122 / EUR 143; 12% EUR 109 / EUR 127.

Long-run growth at which the price needs no rent after the order book (and the full 2030 rent), at r = 9%: ours_p50 1.9% (0.4%); ours_both_links 3.8% (1.1%); company 1.7% (-0.4%).

Sensitivities on our P50 path:

- net_cash_counted: k -1.01 (implied steady margin -0.8%; price EUR 139.96).
- services_tail_g5: k -1.84 (implied steady margin -9.6%; price EUR 139.96).
- price_low: k -0.80 (implied steady margin 1.5%; price EUR 136.84).
- price_high: k -0.68 (implied steady margin 2.7%; price EUR 140.34).
- conversion_low: k -0.37 (implied steady margin 6.1%; price EUR 139.96).
- conversion_high: k -0.98 (implied steady margin -0.5%; price EUR 139.96).
- record_price_on_todays_path: k 0.88 (implied steady margin 19.4%; price EUR 187.62).
- normal_at_fy2025_margin: k -1.73 (implied steady margin 3.2%; price EUR 139.96). Normal margin 13.0%; our 2030 margin 18.7%; value a share EUR 168 at k = 0 and EUR 184 at k = 1; growth needed with no rent after the order book 1.6%.

Grid (486 points): our P50 path k -2.37 to 1.35 (P10 -1.83, median -0.89, P90 0.25; 2% of points at k >= 1); company case k -1.73 to 0.87 (median -0.71).

k by discount rate (rows) and growth (columns), our P50 path:

| r \ g | 2% | 3% | 4% | 5% |
|---|---|---|---|---|
| 8% | -0.79 | -1.36 | -1.90 | -2.40 |
| 9% | -0.07 | -0.69 | -1.28 | -1.84 |
| 10% | 0.72 | 0.04 | -0.60 | -1.20 |

## Multiples

- GE Vernova P/E on the Street's EPS: 2026 (Barchart 14.99) 53.8x, 2027 (Barchart 24.38) 33.1x, 2027 (Erste 24.02) 33.6x.
- GE Vernova EV/EBITDA: Street 2027 22.5x; company 2028 outlook 18.9x; company case 2027 23.9x, 2028 18.5x, 2030 15.5x; our P50 2027 21.9x, 2028 16.6x, 2030 13.1x.
- Siemens Energy P/E on the FY2027 net income guide: 23.7x; EV/profit before special items, company case FY2027 15.5x, FY2028 12.2x, FY2030 7.8x; our P50 FY2027 15.9x, FY2028 12.6x, FY2030 8.4x.

## Backlog reading for the January 2027 call (WP69)

X = the 2026 change in the average contribution margin of Power's equipment backlog (2025: +11 points; 2024: +3). Power margin = the company's path + equipment share x weight x X, services margins and the fixed-cost ratio held. Weights 2027 0.0, 2028 0.5, 2029 1.0, 2030 1.0; equipment share 2026 42%, 2027 48%, 2028 53%, 2029 55%, 2030 57%. The company's own 2028 outlook implies a pass-through of 0.52 per point, against a 2028 equipment share of 0.53. Bar for our P50 path: 11.7 points (2029) and 11.2 points (2030).

| X (points) | Power margin 2027 / 2028 / 2029 / 2030 | Adjusted EBITDA 2028 / 2030 ($B) | k | Implied steady margin | Value a share, k = 0 | Growth needed, no rent after the order book |
|---|---|---|---|---|---|---|
| 5 | 21.0% / 23.3% / 24.8% / 24.9% | 11.9 / 14.8 | 1.59 | 33.1% | $510 | 5.6% |
| 11 | 21.0% / 24.9% / 28.1% / 28.3% | 12.4 / 16.1 | 1.22 | 32.1% | $523 | 5.5% |
| 15 | 21.0% / 26.0% / 30.3% / 30.6% | 12.7 / 17.0 | 1.05 | 31.5% | $531 | 5.5% |
| 20 | 21.0% / 27.3% / 33.1% / 33.4% | 13.2 / 18.1 | 0.88 | 30.7% | $541 | 5.4% |

Our P50 path for comparison: Power margin 23.9% / 26.1% / 28.5% / 28.4%; k 1.20.

GE Vernova's words (28 October 2026, F): the 2026 growth in margin dollars in its equipment backlog will be 'substantially larger' than 2025's (about $8B), and in the Q&A the margin in backlog will 'grow substantially more this year than last year'. The equipment backlog was $104B at 30 September 2026, up 92% in a year (Prolec included), so the dollars do not fix the points. Read in points (above +11), k is below 1.22 (I).

## Signals

| Signal | Label | Ours | Reading |
|---|---|---|---|
| GE Vernova: gas pricing on new contracts up 10-20 points on a like-for-like basis against the end of 2025, still the case on 3 December 2026 | F | Spot index (new-order price, 2026 = 1): 2027 1.15, 2028 1.00, 2029 0.87, 2030 0.76. | New-order prices still rise into 2027, as our spot index does (1.15 in 2027). From 2028 our index is flat, then falls (0.87 in 2029, 0.76 in 2030) as idle power builds; the test is the order price index GE Vernova gives in 2027-2028. |
| GE Vernova, 28 October 2026: full-year 2026 gas orders priced about 50% per kW above full-year 2025 orders; Q3 orders more than 20% above 4Q 2025 orders, on higher-priced turbines and more aeroderivatives; the 4Q price per kW expected below Q3; the year's guide 10-20 points above 4Q 2025 | F | Spot index (new-order price, 2026 = 1): 2027 1.15, 2028 1.00, 2029 0.87, 2030 0.76. | Both price figures are the company's own, on different bases: the 50% compares full years per kW and carries the mix and the price rise during 2025; the 10-20 points compare like for like against 4Q 2025. The rent model's text quotes the first. Neither enters our path directly: the backlog multiplier and the spot index do (I). |
| GE Vernova: at least 130 GW on contract at end-2026 and at least 150 GW at end-2027; 11 GW of new gas contracts in Q3 2026 and 15-20 GW expected in Q4 | F / E | Floor on 2027 new contracts: 150 - 130 + 22 shipped = about 42 GW (E). | With about 22 GW shipped in 2027 (E: 20 GW a year from mid-2026, toward 24 GW in 2028), the end-2027 floor needs at least about 40 GW of new contracts in 2027 (E): about the Q3 2026 pace (11 GW a quarter) and below the Q4 2026 pace (15-20 GW). The floor does not need the Q4 pace to last: the 'peak orders' debate. Our model has power binding in 2027 and loose from 2028, so new orders slow (I). |
| GE Vernova: the contribution margin in Power's equipment backlog rose 11 points in 2025, after 3 points in each of 2023 and 2024; the majority of the 2024-2025 orders deliver in 2027 and later | F | Our reported multiplier (P50): 2027 1.24, 2028 1.45, 2029 1.68, 2030 1.67. The 2026 change our 2029-2030 Power margin needs on the company's path (backlog reading): 11-12 points (E). | This is the order-book lag the rent model uses: reported excess margin rises toward the order-book level over about three years whatever new orders do (multiplier 1.23 in 2027, 1.47 in 2028, 1.7 in 2029-2030 at the P50). The January 2027 call gives the 2026 change; the backlog reading (WP69) sets the bar our path needs (Ours). A small rise says the 2026 price gains went to cost. |
| GE Vernova: sold out through 2032 by end-2027; customers pay about 20% of a contract about 6 years ahead; one buyer's charge on power equipment left its contract (a little under 8 GW) in place with more than half the cash paid | F / F2 | Locked share of the turbine rent (P50): 2027 1.00, 2028 1.00, 2029 1.00, 2030 1.00. | Turbine earnings through 2032 rest on orders already signed and part-paid. Idle power from 2028 in our model reaches the income statement only after the order book, unless buyers walk away from their deposits. |
| GE Vernova: 2028 Power margin outlook 22% (January 2026), against Q3 2026 at 21.4% and the 2026 guide of 19-21% | F | Our Power margin (P50): 2027 23.9%, 2028 26.1%, 2029 28.5%, 2030 28.4%; company case 2027 21.0%, 2028 22.0%, 2029 22.0%, 2030 22.0%. | Our P50 Power margin for 2028 is above the stale outlook; the January 2027 call (2027 Power guide and the change in margin in backlog) and the spring Capital Markets Day (2030 floor) test it. |
| Siemens Energy: Gas Services margin guide of 18-20% for FY2027 (one source), from 16.4% in FY2026; group margin target 20-22% by FY2030 | F2 | Our Gas Services margin (P50): FY2027 17.9%, FY2028 19.3%, FY2029 20.8%, FY2030 20.7%; company case FY2027 19.0%, FY2028 21.0%, FY2029 23.0%, FY2030 25.0%. | Siemens Energy's own FY2027 Gas Services guide sits at or above our P50 path; its FY2030 targets sit above our path for both gas and grid. |
| Both shares fell about a third from their 2026 records (GE Vernova -37% from 30 June to 16 December; Siemens Energy -34% from 24 April to 11 December), on doubts about data-center financing and a buyer's charge on power equipment; both have risen since (the price entries hold the figures of 28 and 23 December) | F2 | k at each record price on today's path: GE Vernova 2.77, Siemens Energy 0.88. | The market's fear is our 'money caps chips' worlds (55% of the reconciled weight: 36% with power arriving, 19% with power slow). In our map it reaches turbine earnings after the order book, through new-order prices, not before. |

Rent model part rent at the P50 ($B): GE Vernova Power 2027 3.44, 2028 4.45, 2029 5.66, 2030 6.17; Siemens Energy Gas Services 2027 1.39, 2028 1.80, 2029 2.29, 2030 2.49.
The rent model's part rent at the P50: rent now x volume index x multiplier, in $B (Siemens Energy at EUR/USD 1.10). It grows revenue with the maker's capacity (10% a year) only; the revenue paths here also carry price, so the rent on our margin path is larger (GE Vernova Power 2030: $6.77B here).

Checks failed: 0
