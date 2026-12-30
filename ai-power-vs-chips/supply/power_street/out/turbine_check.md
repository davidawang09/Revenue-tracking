# Turbine makers: what the share prices pay for, against our turbine path (as of 2026-12-30)

Inputs: supply/power_street/inputs/turbine_street.json (labels F, F2, E there); every number computed here is E. Source: supply/power_street/turbine_check.py. Numbers here are rounded half-up once, from the raw values.

k = the share of the covered segments' 2030 rent that the price keeps for good after the order book (2033 on). k = 0: margins fall to normal after 2032; k = 1: the 2030 rent kept for good. Central: discount rate 9%, growth 3%, cash conversion at the mid, no net cash.

## GE Vernova (price $796.57; market value $208.7B)

| Case | 2030 margin (covered segment) | 2030 rent (B) | k | Implied steady margin | Value a share, k = 0 | Value a share, k = 1 | Price / value at k = 0 |
|---|---|---|---|---|---|---|---|
| Our turbine path (P50); other segments at the company's targets | 28.4% | 6.77 | 1.16 | power 31.2% | $525 | $759 | 1.52 |
| Our turbine path (P10) | 26.4% | 6.01 | 1.34 | power 31.7% | $518 | $725 | 1.54 |
| Our turbine path (P90) | 31.2% | 7.85 | 0.96 | power 30.4% | $535 | $806 | 1.49 |
| Our turbine and grid-gear paths (P50) | 28.4% | 8.91 | 1.26 | power 32.9%, electrification 20.5% | $409 | $717 | 1.95 |
| Rent model case: power orders stop in 2028 (order-book multiple 1.3, not 1.7) | 24.4% | 5.21 | 1.60 | power 32.5% | $508 | $688 | 1.57 |
| The company's own margins (held after its last target year) | 22.0% | 4.28 | 2.02 | power 33.2% | $498 | $646 | 1.60 |

Buyer's return a year at today's price (WP77; central growth and cash conversion, no net cash), k = 0 / k = 1: ours_p50 6.7% / 8.7%; ours_p10 6.7% / 8.5%; ours_p90 6.8% / 9.1%; ours_both_links 5.7% / 8.4%; orders_stop_2028 6.7% / 8.2%; company 6.6% / 7.9%.
k at a 10% rate (the hurdle of the other market checks; WP77): ours_p50 1.77; ours_p10 2.04; ours_p90 1.48; ours_both_links 1.73; orders_stop_2028 2.41; company 3.02.
Entry levels at 10% (WP78; the value per share at the hurdle, which does not depend on the price), k = 0 / k = 1: ours_p50 $459 / $650; ours_p10 $453 / $622; ours_p90 $470 / $690; ours_both_links $364 / $615; orders_stop_2028 $443 / $590; company $433 / $554.
Entry levels by hurdle (WP79; our P50 case, k = 0 / k = 1): 8% $616 / $911; 9% $525 / $759; 10% $459 / $650; 11% $410 / $568; 12% $371 / $505.

Long-run growth at which the price needs no rent after the order book (and the full 2030 rent), at r = 9%: ours_p50 5.5% (3.3%); ours_both_links 6.6% (3.7%); company 5.6% (4.3%).

Sensitivities on our P50 path:

- net_cash_counted: k 0.93 (implied steady margin 27.2%; price $796.57).
- services_tail_g5: k 0.21 (implied steady margin 14.7%; price $796.57).
- price_low: k 1.16 (implied steady margin 31.2%; price $796.57).
- price_high: k 1.26 (implied steady margin 32.8%; price $818.55).
- conversion_low: k 1.39 (implied steady margin 35.2%; price $796.57).
- conversion_high: k 0.96 (implied steady margin 27.7%; price $796.57).
- record_price_on_todays_path: k 2.78 (implied steady margin 59.4%; price $1174.86).
- normal_at_2024_margin: k 1.28 (implied steady margin 31.5%; price $796.57). Normal margin 12.5%; our 2030 margin 27.4%; value a share $541 at k = 0 and $741 at k = 1; growth needed with no rent after the order book 5.3%.
- normal_at_2025_margin: k 1.54 (implied steady margin 32.0%; price $796.57). Normal margin 14.7%; our 2030 margin 25.9%; value a share $565 at k = 0 and $715 at k = 1; growth needed with no rent after the order book 5.1%.

Grid (486 points): our P50 path k -0.11 to 2.89 (P10 0.28, median 1.09, P90 2.02; 55% of points at k >= 1); company case k -0.06 to 4.82 (median 1.90).

k by discount rate (rows) and growth (columns), our P50 path:

| r \ g | 2% | 3% | 4% | 5% |
|---|---|---|---|---|
| 8% | 1.09 | 0.61 | 0.17 | -0.26 |
| 9% | 1.68 | 1.16 | 0.68 | 0.21 |
| 10% | 2.33 | 1.77 | 1.24 | 0.74 |

## Siemens Energy (price EUR 136.84; market value EUR 115.6B)

| Case | 2030 margin (covered segment) | 2030 rent (B) | k | Implied steady margin | Value a share, k = 0 | Value a share, k = 1 | Price / value at k = 0 |
|---|---|---|---|---|---|---|---|
| Our turbine path (P50); other segments at the company's targets | 20.7% | 2.95 | -0.79 | gas_services 1.5% | EUR 161 | EUR 191 | 0.85 |
| Our turbine path (P10) | 19.5% | 2.62 | -0.86 | gas_services 1.8% | EUR 160 | EUR 187 | 0.86 |
| Our turbine path (P90) | 22.4% | 3.42 | -0.72 | gas_services 1.1% | EUR 162 | EUR 197 | 0.84 |
| Our turbine and grid-gear paths (P50) | 20.7% | 5.11 | 0.23 | gas_services 12.5%, grid_technologies 10.2% | EUR 125 | EUR 177 | 1.10 |
| Rent model case: power orders stop in 2028 (order-book multiple 1.3, not 1.7) | 18.2% | 2.27 | -0.94 | gas_services 2.3% | EUR 159 | EUR 182 | 0.86 |
| The company's own margins (held after its last target year) | 25.0% | 4.14 | -0.64 | gas_services 0.5% | EUR 164 | EUR 206 | 0.84 |

Buyer's return a year at today's price (WP77; central growth and cash conversion, no net cash), k = 0 / k = 1: ours_p50 10.1% / 11.3%; ours_p10 10.1% / 11.2%; ours_p90 10.2% / 11.6%; ours_both_links 8.4% / 10.7%; orders_stop_2028 10.0% / 11.0%; company 10.3% / 12.0%.
k at a 10% rate (the hurdle of the other market checks; WP77): ours_p50 -0.08; ours_p10 -0.05; ours_p90 -0.11; ours_both_links 0.66; orders_stop_2028 0.01; company -0.14.
Entry levels at 10% (WP78; the value per share at the hurdle, which does not depend on the price), k = 0 / k = 1: ours_p50 EUR 139 / EUR 163; ours_p10 EUR 138 / EUR 160; ours_p90 EUR 140 / EUR 169; ours_both_links EUR 109 / EUR 151; orders_stop_2028 EUR 137 / EUR 156; company EUR 142 / EUR 176.
Entry levels by hurdle (WP79; our P50 case, k = 0 / k = 1): 8% EUR 192 / EUR 230; 9% EUR 161 / EUR 191; 10% EUR 139 / EUR 163; 11% EUR 122 / EUR 143; 12% EUR 109 / EUR 127.

Long-run growth at which the price needs no rent after the order book (and the full 2030 rent), at r = 9%: ours_p50 1.7% (0.2%); ours_both_links 3.7% (0.9%); company 1.5% (-0.6%).

Sensitivities on our P50 path:

- net_cash_counted: k -1.11 (implied steady margin -1.8%; price EUR 136.84).
- services_tail_g5: k -1.90 (implied steady margin -10.3%; price EUR 136.84).
- price_low: k -0.99 (implied steady margin -0.6%; price EUR 130.94).
- price_high: k -0.79 (implied steady margin 1.5%; price EUR 136.84).
- conversion_low: k -0.47 (implied steady margin 5.0%; price EUR 136.84).
- conversion_high: k -1.08 (implied steady margin -1.5%; price EUR 136.84).
- record_price_on_todays_path: k 0.89 (implied steady margin 19.5%; price EUR 187.62).
- normal_at_fy2025_margin: k -1.92 (implied steady margin 2.1%; price EUR 136.84). Normal margin 13.0%; our 2030 margin 18.7%; value a share EUR 168 at k = 0 and EUR 184 at k = 1; growth needed with no rent after the order book 1.4%.

Grid (486 points): our P50 path k -2.48 to 1.18 (P10 -1.94, median -1.02, P90 0.05; 1% of points at k >= 1); company case k -1.81 to 0.74 (median -0.80).

k by discount rate (rows) and growth (columns), our P50 path:

| r \ g | 2% | 3% | 4% | 5% |
|---|---|---|---|---|
| 8% | -0.89 | -1.44 | -1.96 | -2.45 |
| 9% | -0.19 | -0.79 | -1.36 | -1.90 |
| 10% | 0.58 | -0.08 | -0.70 | -1.28 |

## Multiples

- GE Vernova P/E on the Street's EPS: 2026 (Barchart 14.99) 53.1x, 2027 (Barchart 24.38) 32.7x, 2027 (Erste 24.02) 33.2x.
- GE Vernova EV/EBITDA: Street 2027 22.2x; company 2028 outlook 18.6x; company case 2027 23.6x, 2028 18.3x, 2030 15.3x; our P50 2027 21.6x, 2028 16.3x, 2030 12.9x.
- Siemens Energy P/E on the FY2027 net income guide: 23.1x; EV/profit before special items, company case FY2027 15.2x, FY2028 11.9x, FY2030 7.6x; our P50 FY2027 15.6x, FY2028 12.3x, FY2030 8.3x.

## Backlog reading for the January 2027 call (WP69)

X = the 2026 change in the average contribution margin of Power's equipment backlog (2025: +11 points; 2024: +3). Power margin = the company's path + equipment share x weight x X, services margins and the fixed-cost ratio held. Weights 2027 0.0, 2028 0.5, 2029 1.0, 2030 1.0; equipment share 2026 42%, 2027 48%, 2028 53%, 2029 55%, 2030 57%. The company's own 2028 outlook implies a pass-through of 0.52 per point, against a 2028 equipment share of 0.53. Bar for our P50 path: 11.7 points (2029) and 11.2 points (2030).

| X (points) | Power margin 2027 / 2028 / 2029 / 2030 | Adjusted EBITDA 2028 / 2030 ($B) | k | Implied steady margin | Value a share, k = 0 | Growth needed, no rent after the order book |
|---|---|---|---|---|---|---|
| 5 | 21.0% / 23.3% / 24.8% / 24.9% | 11.9 / 14.8 | 1.55 | 32.4% | $508 | 5.6% |
| 11 | 21.0% / 24.9% / 28.1% / 28.3% | 12.4 / 16.1 | 1.19 | 31.5% | $521 | 5.5% |
| 15 | 21.0% / 26.0% / 30.3% / 30.6% | 12.7 / 17.0 | 1.02 | 30.9% | $529 | 5.5% |
| 20 | 21.0% / 27.3% / 33.1% / 33.4% | 13.2 / 18.1 | 0.85 | 30.1% | $540 | 5.4% |

Our P50 path for comparison: Power margin 23.9% / 26.1% / 28.5% / 28.4%; k 1.16.

GE Vernova's words (28 October 2026, F): the 2026 growth in margin dollars in its equipment backlog will be 'substantially larger' than 2025's (about $8B), and in the Q&A the margin in backlog will 'grow substantially more this year than last year'. The equipment backlog was $104B at 30 September 2026, up 92% in a year (Prolec included), so the dollars do not fix the points. Read in points (above +11), k is below 1.19 (I).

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
| Both shares fell about a third from their 2026 records (GE Vernova -37% from 30 June to 16 December; Siemens Energy -34% from 24 April to 11 December), on doubts about data-center financing and a buyer's charge on power equipment; both have risen since (the price entries hold the figures of 28 and 23 December) | F2 | k at each record price on today's path: GE Vernova 2.78, Siemens Energy 0.89. | The market's fear is our 'money caps chips' worlds (55% of the reconciled weight: 36% with power arriving, 19% with power slow). In our map it reaches turbine earnings after the order book, through new-order prices, not before. |

Rent model part rent at the P50 ($B): GE Vernova Power 2027 3.44, 2028 4.45, 2029 5.66, 2030 6.17; Siemens Energy Gas Services 2027 1.39, 2028 1.80, 2029 2.29, 2030 2.49.
The rent model's part rent at the P50: rent now x volume index x multiplier, in $B (Siemens Energy at EUR/USD 1.10). It grows revenue with the maker's capacity (10% a year) only; the revenue paths here also carry price, so the rent on our margin path is larger (GE Vernova Power 2030: $6.77B here).

Checks failed: 0
