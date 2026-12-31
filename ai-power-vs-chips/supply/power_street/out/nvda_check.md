# Nvidia: what the share price pays for, against our money path (as of 2026-12-31)

Inputs: supply/power_street/inputs/nvda_street.json (labels F2, E, S there); every number computed here is E. Source: supply/power_street/nvda_check.py. Numbers here are rounded half-up once, from the raw values.

Price $136.67 (close of 2026-12-30), 24,200 million shares (E): market value $3,307B; net cash $45.0B; the cash from 26 October to 31 December 2026 less the December dividend $33.7B (E). k = the share of the 2030 excess margin (the rent) that lasts after 2030; k = 0: the margin returns to normal (39%); k = 1: the 2030 margin (54%) is kept for good. Central: cost of equity 10%, growth 2%, tax 17%, cash conversion 0.85.

## Result (E)

- What the price pays for at a 10% cost of equity, on our money path: k = 1.27 (more than the 2030 rent kept for good); a steady operating margin after 2030 of 58%, against the normal 39% and 54% in 2030 on our path.
- The return at today's price on our money path: 7.9% if the margin returns to normal after 2030; 9.6% if the 2030 rent is kept for good. Weighted over the four worlds: 8.2% and 10.2%. (The rent model's own path is now the money path: $576B in 2027 against $576B, WP72.)
- Entry levels at 10% (WP78; the value per share at the hurdle, which does not depend on the price): $106 with no rent after 2030 on our money path ($110 weighted over the four worlds; $96 in the worst world) and $130 with the 2030 rent kept for good. A buyer at or below a level earns at least 10% a year on it.
- Entry levels by hurdle (WP79; our money path, k = 0 / k = 1): 8% $135 / $170; 9% $118 / $147; 10% $106 / $130; 11% $96 / $117; 12% $88 / $106.
- Parts of the $3,307B price on our money path at 10%: the normal business (normal margin in every year) $2,286B (69%); the rent of 2027-2030 $271B (8%); the rent after 2030 that the price pays for $750B (23%).
- P/E at $136.67: 10.6x our 2027 EPS on the money path ($12.91); 9.1x on Nvidia's outlook ($14.96); 8.2-8.9x the Street's FY2028 EPS ($15.33-16.65, before the fall). Our 2027 EPS is 13% to 20% below the Street's put on a calendar basis ($14.84-16.12).
- Reading rule for the Q1 FY2028 revenue guide (late February 2027): about $134B tracks our money path; about $142B tracks Nvidia's own 2027 outlook ($576B and $671B of calendar-2027 data-center revenue).

## Paths (data-center revenue $B and operating margin)

| Path | 2027 | 2028 | 2029 | 2030 | Return k = 0 | Return k = 1 | k at 10% |
|---|---|---|---|---|---|---|---|
| our money path, funded revenue at P10 | 491 (63%) | 483 (59%) | 475 (56%) | 451 (54%) | 6.4% | 7.7% | 3.03 |
| our money path (funded revenue, P50) | 576 (63%) | 601 (59%) | 606 (56%) | 613 (54%) | 7.9% | 9.6% | 1.27 |
| our money path, funded revenue at P90 | 675 (63%) | 732 (59%) | 767 (56%) | 833 (54%) | 10.0% | 12.1% | -0.00 |
| world: Money caps chips, power is slow | 564 (63%) | 574 (59%) | 556 (56%) | 536 (54%) | 7.2% | 8.7% | 1.91 |
| world: Money caps chips, power arrives | 564 (63%) | 597 (59%) | 602 (56%) | 601 (54%) | 7.8% | 9.5% | 1.35 |
| world: Money is ample, power is slow | 603 (63%) | 698 (59%) | 660 (56%) | 632 (54%) | 8.2% | 9.9% | 1.03 |
| world: Money is ample, power arrives | 603 (63%) | 741 (62%) | 742 (62%) | 733 (62%) | 9.3% | 12.2% | 0.22 |
| Nvidia's 2027 outlook held flat at the 2027 margin | 671 (63%) | 671 (63%) | 671 (63%) | 671 (63%) | 8.8% | 11.5% | 0.42 |

Rent model (P50): rent now $122.1B; path 2027 $137.0B, 2028 $121.3B, 2029 $105.0B, 2030 $92.1B; excess margin now 28.3%, then 2027 23.8%, 2028 20.2%, 2029 17.4%, 2030 15.0%.

Worlds (probability; return at k = 0 / k = 1): Money caps chips, power arrives (35.8%): 7.8% / 9.5%; Money is ample, power arrives (29.3%): 9.3% / 12.2%; Money is ample, power is slow (15.8%): 8.2% / 9.9%; Money caps chips, power is slow (19.3%): 7.2% / 8.7%.

## Grid (money path)

243 points (cost of equity 9% / 10% / 11%; growth 1% / 2% / 3%; normal margin 34% / 39% / 47%; cash conversion 0.75 / 0.85 / 0.95; price +/-10%): k from -1.38 to 4.82 (median 1.16); share of points with k >= 0: 86%; with k >= 1: 58%. Returns (81 points, no cost of equity): k = 0 5.1% to 12.0%; k = 1 6.5% to 13.9%.

Normal margin: 34%: k 1.75, steady margin 60%, return 7.2% (k = 0) to 8.8% (k = 1); 39%: k 1.27, steady margin 58%, return 7.9% (k = 0) to 9.6% (k = 1); 47%: k 0.50, steady margin 55%, return 9.2% (k = 0) to 10.8% (k = 1).

Share count: 24,000 million: k 1.22, return at k = 0 8.0%; 24,391 million: k 1.31, return at k = 0 7.9%.

## Reading rule for the Q1 FY2028 guide

Q4 FY2027 data-center revenue on the guide: $121.2B over 14 weeks ($8.65B a week; per week the guide is 4.2% above Q3). Calendar 2027 data-center revenue = the weekly Q4 FY2027 rate w x (4.43 weeks of January 2027 + 13 weeks x (q + q^2 + q^3) + 8.71 weeks x q^4), where q is a steady quarter-on-quarter growth of the weekly rate (E). Solve q for our funded 2027 revenue and for Nvidia's outlook; the Q1 FY2028 revenue guide (13 weeks) that each path needs = 13 x w x q + Edge Computing ($8.2B). The report is due in late February 2027 (date not set on 19 December).

| Calendar-2027 data-center revenue | Weekly growth a quarter | Q1 FY2028 revenue guide (13 weeks) |
|---|---|---|
| $491B (money_p10) | 3.9% | $125B |
| $576B (money) | 11.5% | $134B |
| $675B (money_p90) | 19.2% | $142B |
| $671B (outlook) | 18.9% | $142B |

If Q4 FY2027 revenue comes in at the edges of the guide's band: at $126.1B (low end): money path $131B, outlook $139B; at $133.9B (high end): money path $136B, outlook $144B.

## China

Nvidia halted shipments to Chinese customers of four AI chips that meet US export rules (L20, RTX Pro 5000, RTX Pro 5500, RTX Pro 6000D); the reason and the length of the halt are not known (Reuters, through News Tribune and The Next Web, 15 December 2026). Chinese companies had ordered more than 3 million RTX Pro 5500 cards, more than $35B at list price (Reuters, October 2026). [F2] Outside our basis: the money path and the rent model leave China out, and the Q4 FY2027 guide already assumes no China data-center compute. A lasting halt removes upside that the price may have counted; it does not move our path.

## Signals

| Signal | Label | Reading |
|---|---|---|
| Nvidia closed at $119.22 on 15 December 2026, 50% below its record close of $239.24 (6 October 2026) after 49 trading days, and the lowest close since May 2025 (Gotrade; Stock Analysis; Wealth Professional); by the close of 24 December 2026 it was back at $141.83 (FourWeekMBA; Macrotrends) | F2 | The price fell without a new outlook from Nvidia (its last report was on 17 November); compare the return on each path in the check. |
| Street FY2028 EPS: $15.33 (Zacks, late August 2026); $16.65 average, range $12.27-18.78 (Yahoo Finance, date not shown); $15.68 (Motley Fool, 30 August 2026) | F2 | The check stores the price over each estimate (pe, street_fy2028). The estimates are from before the fall of December and may be stale. |
| Q4 FY2027 guide: revenue $130.0B +/-3% over 14 weeks, gross margin 71-72%, non-GAAP operating cost about $10.7B, no China data-center compute (Nvidia; Last10K) | F2 | An operating margin of about 63%: the rent model's 2027 margin starts there. Per week the guide is about 4% above Q3, so a flat-looking Q1 FY2028 guide (13 weeks) still means growth. |
| Nvidia's FY2028 revenue growth outlook of about 70-75% | F2 | About $671B of calendar-2027 data-center revenue, against our funded $576B (vendor lens, WP1): the price check runs both. |
| Supply commitments $390B at 25 October 2026 (from $279B), mostly multiyear memory; about $203B falls in FY2028 (FourWeekMBA; Magica) | F2 | Fixed purchases raise the cost to Nvidia of a fall in demand: if money caps chips harder than our P50, the margin falls below our path, not only the volume. |
| Nvidia halted shipments of four AI chips to Chinese customers (15 December 2026); the reason and the length are not known | F2 | Outside our non-China basis; no change to our path. |
| Q3 FY2027: $28.1B returned ($22.1B buybacks, $6.0B dividends); $227.3B of buyback authorization left, 4.2x the $53.5B of cash (FourWeekMBA) | F2 | Buybacks at $119 add value per share if the path holds; they do not change the path. |

## Limits

- The check values the whole company on data-center revenue (our paths) plus Edge Computing at the normal margin; it has no line for new businesses that our model does not count.
- The rent model's margin path is P50 only; the spread comes from the funded revenue (P10-P90) and the four worlds.
- Cash conversion carries stock pay, capital spending and working capital; the supply commitments ($390B) would cut it further if demand falls below our path.
- The price is the close of 30 December 2026 (F2); the Street's FY2028 EPS figures are from before the fall.
- China is outside the basis of the money path and the rent model.

Checks failed: 0
