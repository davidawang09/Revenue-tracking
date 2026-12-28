# Broadcom: what the share price pays for, against our money path (inputs as of 2026-12-27; price of 2026-12-18)

Inputs: supply/power_street/inputs/avgo_street.json (labels F2, E, S there); every number computed here is E. Source: supply/power_street/avgo_check.py. Numbers here are rounded half-up once, from the raw values.

Price $391.05 (close of 2026-12-18), 4,930 million shares (E): market value $1,928B; net debt $28.6B; the cash from 2 November to 31 December 2026 less the December dividend $7.7B (E). k = the share of the 2030 AI excess margin (the rent) that lasts after 2030; k = 0: the AI margin returns to normal (25%); k = 1: the 2030 AI margin (59%) is kept for good. After 2030 AI growth fades to g over 5 years. Central: cost of equity 10%, growth 2%, tax 17%, cash conversion 0.80.

## Result (E)

- What the price pays for at a 10% cost of equity, on our money path: k = 1.08 (about the 2030 AI rent kept for good); a steady AI operating margin after 2030 of 62%, against the normal 25% and 59% in 2030 on our path. On Broadcom's own outlook path: k = 0.52.
- The return at today's price on our money path: 6.6% if the AI margin returns to normal after 2030; 9.8% if the 2030 AI rent is kept for good. On the outlook path: 7.8% and 11.8%. Weighted over the four worlds: 6.6% and 10.1%. With no fade after 2030 (a perpetuity at g from 2031): 5.9% and 8.4% on our money path.
- Entry levels at 10% (WP78; the value per share at the hurdle, which does not depend on the price): $231 with no AI rent after 2030 on our money path ($234 weighted over the four worlds; $201 in the worst world) and $380 with the 2030 AI rent kept for good. A buyer at or below a level earns at least 10% a year on it.
- Entry levels by hurdle (WP79; our money path, k = 0 / k = 1): 8% $304 / $517; 9% $262 / $438; 10% $231 / $380; 11% $206 / $334; 12% $187 / $298.
- Parts of the $1,928B price on our money path at 10%: the normal business (the normal AI margin in every year; other semiconductors and software at their margins) $989B (51%); the AI rent of 2027-2030 $148B (8%); the AI rent after 2030 that the price pays for $791B (41%).
- P/E at $391.05: 19.2x our calendar-2027 EPS on the money path ($20.38); 19.6-20.1x the Street's FY2027 EPS ($19.48-19.96); 13.0x Broadcom's FY2028 view of EPS above $30; 15.7x our calendar-2028 EPS ($24.87) and 12.4x on the outlook path ($31.45). Our 2027 EPS is -3% to -5% against the Street's put on a calendar basis ($21.04-21.56).
- The AI margin: the rent model's 60% now (P50) lies inside the 57%-63% that the reported 61% segment margin allows for other semiconductors at 50-80%; the other semiconductors then earn 66%.
- Reading rules: a Q2 FY2027 AI revenue guide (early March 2027) of about $29.3B tracks our 2027 path and Broadcom's own outlook (they agree in 2027); about $27.5B points to our P10 and $31.2B to our P90. For 2028 our money path means about $166B of FY2028 AI revenue, against Broadcom's September view of $230B.

## Paths (AI revenue $B and AI operating margin)

| Path | 2027 | 2028 | 2029 | 2030 | AI growth 2030 | Return k = 0 | Return k = 1 | k at 10% |
|---|---|---|---|---|---|---|---|---|
| our money path, served custom spend at P10 | 118 (60%) | 145 (60%) | 177 (59%) | 211 (59%) | 19% | 6.0% | 8.6% | 1.59 |
| our money path (served custom spend, P50) | 137 (60%) | 179 (60%) | 220 (59%) | 262 (59%) | 19% | 6.6% | 9.8% | 1.08 |
| our money path, served custom spend at P90 | 158 (60%) | 219 (60%) | 269 (59%) | 320 (59%) | 19% | 7.3% | 11.1% | 0.69 |
| the rent model's link path (Broadcom keeps its 2026 share of all custom spend) | 151 (60%) | 194 (60%) | 238 (59%) | 284 (59%) | 19% | 6.9% | 10.3% | 0.91 |
| world: Money caps chips, power is slow | 134 (60%) | 171 (55%) | 201 (51%) | 230 (48%) | 14% | 6.0% | 7.8% | 2.40 |
| world: Money caps chips, power arrives | 134 (60%) | 179 (59%) | 219 (59%) | 258 (59%) | 18% | 6.5% | 9.6% | 1.14 |
| world: Money is ample, power is slow | 144 (60%) | 208 (59%) | 240 (59%) | 271 (59%) | 13% | 6.5% | 9.5% | 1.18 |
| world: Money is ample, power arrives | 144 (60%) | 221 (65%) | 269 (71%) | 314 (79%) | 17% | 7.3% | 12.6% | 0.47 |
| Broadcom's outlook for 2027-2028, then all buyers' custom spend | 137 (60%) | 245 (60%) | 301 (59%) | 358 (59%) | 19% | 7.8% | 11.8% | 0.52 |

Rent model (P50): rent now $31.2B; path 2027 $52.3B, 2028 $67.0B, 2029 $82.0B, 2030 $97.6B; excess margin now 35.0%, then 2027 34.7%, 2028 34.5%, 2029 34.4%, 2030 34.4%.

Money view: the XPUs take 59% of the served buyers' custom-chip spend in 2027 (band 45%-70%; P(above) 8.5%); Broadcom's 2028 view needs 80% (P(above) 78.5%). Served spend P50: 2027 $174B, 2028 $227B, 2029 $279B, 2030 $332B.

Worlds (probability; return at k = 0 / k = 1): Money caps chips, power arrives (35.8%): 6.5% / 9.6%; Money is ample, power arrives (29.3%): 7.3% / 12.6%; Money is ample, power is slow (15.8%): 6.5% / 9.5%; Money caps chips, power is slow (19.3%): 6.0% / 7.8%.

## Grid (money path)

243 points (cost of equity 9% / 10% / 11%; growth 1% / 2% / 3%; normal margin 20% / 25% / 30%; cash conversion 0.72 / 0.80 / 0.88; price +/-10%): k from -0.04 to 2.65 (median 1.07); share of points with k >= 0: 100%; with k >= 1: 53%. Returns (81 points, no cost of equity): k = 0 4.4% to 9.2%; k = 1 7.2% to 12.7%.

Normal margin: 20%: k 1.25, steady AI margin 63%, return 6.0% (k = 0) to 9.3% (k = 1); 25%: k 1.08, steady AI margin 62%, return 6.6% (k = 0) to 9.8% (k = 1); 30%: k 0.90, steady AI margin 61%, return 7.2% (k = 0) to 10.3% (k = 1).

Share count: 4,880 million: k 1.05, return at k = 0 6.7%; 4,940 million: k 1.08, return at k = 0 6.6%.

## Reading rules

Calendar-2027 AI revenue = Q1 FY2027 AI revenue ($26B guide) x (1/3 for January 2027 + q + q^2 + q^3 + 2/3 x q^4 for November-December 2027), where q is a steady quarter-on-quarter growth (E). Solve q for each 2027 path; the Q2 FY2027 AI revenue guide (early March 2027) that each path needs = $26B x q. For 2028 the test is Broadcom's next FY2028 AI view: our money path's calendar-2028 AI revenue / 1.08 (the money model's FY2028-to-calendar factor, E) against the $230B of September.

| Calendar-2027 AI revenue | Growth a quarter | Q2 FY2027 AI guide | FY2027 AI revenue |
|---|---|---|---|
| $118B (money_p10) | 5.8% | $27.5B | $113B |
| $137B (money) | 12.8% | $29.3B | $126B |
| $158B (money_p90) | 19.9% | $31.2B | $139B |
| $137B (outlook) | 13.0% | $29.4B | $126B |

FY2028 AI revenue: money_p10 $134B; money $166B; money_p90 $203B; broadcom_view $230B.

## The FY2026 10-K (WP143; inputs from search text, F2; the ratios are E)

| Segment | FY2025 revenue | FY2025 operating margin | FY2026 revenue | FY2026 operating margin |
|---|---|---|---|---|
| Semiconductor solutions | $36.9B | 57.6% | $74.9B | 61.0% |
| Infrastructure software (operating income by difference, E) | $27.0B | 76.8% | $31.6B | 81.3% |

- AI was 77% of the segment in FY2026 and 84% in Q4. At the other-semiconductor margin of this check (66%) the full-year figures give an AI margin of 59.5%, inside the 57%-63% that the Q4 figures allow. For other semiconductors at 50-80% the full-year figures allow 55.5%-64.2%.
- Long-term supply commitments: $130.5B at 1 November 2026: $27.3B for FY2027 (-$27.9B since 3 May), $96.5B for FY2028 (+$23.6B) and $5.8B for FY2029. The FY2028 line is 42% of Broadcom's FY2028 AI view ($230B) and 58% of our money path ($166B; 72% at P10 and 48% at P90).
- At the segment's Q4 cost share (35% of revenue) the FY2028 line is 112% of the segment's cost of sales on Broadcom's view and 151% on our money path. It equals the cost of sales at a cost share of 39% (the view) or 53% (our path).
- If the FY2028 line is sized for Broadcom's view, then on our money path $25B of it is ahead of need ($11B at P90, $38B at P10). The FY2027 and FY2028 lines together were $128.1B at 3 May and $123.8B at 1 November; the FY2027 line went from 44% to 22% of the FY2027 AI revenue on our money path ($125.8B). The whole of the commitments is 2.9x the FY2026 free cash flow ($45.3B). It supports $373B of sales at a cost share of 35% and $334B at 39%: 2.0x and 1.8x the performance obligations.
- Performance obligations (contracted future sales): $186.0B. One distributor: 49% of revenue (32% in FY2025); the top five end customers: about 50% (about 40%).

## Vendor financing

Bank of America, Blackstone, Citi and Morgan Stanley committed $63B to a special-purpose vehicle that buys Broadcom's XPUs and networking products and leases them to Anthropic, with deliveries from 2027 (October 2026; Benzinga; InvestTimes; Yahoo Finance). The FY2026 10-K (search text) gives the terms of Broadcom's residual-value guarantees for that vehicle: five-year leases; a maximum potential liability capped at $43B (the press had put the first-lien part at about $43.5B); the contingent liability rises as AI racks are deployed and falls as the lessee pays, with an estimated peak of $40B in the second quarter of fiscal 2028; on a lease default Broadcom owes 72.5% of the amounts still owed on the lease, less the value received from a re-lease or sale of the racks; nothing was owed at 1 November 2026 because no rack had been deployed. Secondary reports of the filings add an earlier arrangement of June 2026 with an undiscounted maximum of about $29B at an 85% threshold, a combined ceiling of $72B, $1.5B of exposure at the fiscal year-end, and up to $15.7B of secured loan commitments for rack purchases, none drawn at 1 November 2026. [F2] Broadcom carries part of the value risk of the racks it sells: it pays only if a lessee defaults and the racks then fetch less than 72.5% of what is still owed (85% in the June arrangement). The caps are small against the market value (the check computes the shares), but vendor credit is now a programme (two guarantees, loan commitments, and the 10-K's words that some customers seek to lease), not one deal. It sits in our money caps chips worlds, not in our P50.

- The October guarantee's cap ($43B) is 2.2% of the market value; the two caps ($72B) are 3.7%; with the loan commitments ($87.7B) 4.5%.
- At the estimated peak ($40B) the lease amounts still owed are about $55.2B (the peak / 72.5%). On a default Broadcom pays $40.0B if the racks fetch nothing, $26.2B if they fetch 25% of what is owed, $12.4B at 50%, and nothing at 72.5% or more (2.1%, 1.4%, 0.6% and 0% of the market value).

## Signals

| Signal | Label | Reading |
|---|---|---|
| Q4 FY2026 revenue $35.4B and AI revenue $22.3B (+245%); FY2027 AI outlook raised to $125B from $115B; Q1 FY2027 AI guide $26B (+209%) (Broadcom; Futurum) | F2 | On a calendar basis the FY2027 outlook is about our 2027 path: the money model's vendor lens puts it at $137B, inside the plausible share of the custom-chip spend of the buyers Broadcom serves (0.59; P(above the band) 8.5%). |
| Broadcom's September view of about $230B of FY2028 AI revenue and FY2028 EPS above $30; not restated in December (Dataconomy; AI Stock Wire) | F2 | The 2028 test. On our money path the XPUs take 59% of the served buyers' custom-chip spend; the $230B needs about 80%, above the plausible 45-70% in 78.5% of draws (vendor lens). Our path gives about $166B for FY2028. |
| Gross margin 73% in Q4 FY2026 and about 71% guided for Q1 FY2027 as more AI revenue carries memory content; operating margin held at about 66% (Broadcom; Futurum) | F2 | The segment figures put the AI operating margin near 60% now (E), not the 40-54% that the rent model used before WP73. Rack systems with more pass-through memory would take it lower; the check's normal-margin grid covers part of that. |
| A $63B vehicle buys Broadcom XPUs and networking for lease to Anthropic from 2027; the FY2026 10-K caps Broadcom's residual-value guarantees for it at $43B (an estimated peak of $40B in Q2 FY2028; 72.5% of the lease amounts still owed, less the value recovered); an earlier June arrangement has a maximum of about $29B (Benzinga; InvestTimes; the 10-K through search text; FourWeekMBA) | F2 | Vendor credit: the buyer's money is not all its own. It fits our money caps chips worlds; it is a tail risk (the check gives its size against the market value), not a P50 cost. |
| A November report said Google cut its planned 2027 TPU orders from Broadcom; Citi said in December that Google is asking for more, not less, and puts Broadcom's sales to Google at $34.4B in FY2027 and $43.6B in FY2028 (Stocktwits) | F2 | Alphabet is the largest served buyer in the vendor lens. Our path holds the XPU share of served spend at 0.59; a share lost to another design partner at Google moves Broadcom toward the money P10, not the custom-chip spend. |
| After the results: FY2027 EPS $19.96 (Citi, raised 8%) and $19.48 (Bernstein, from $18.63); FY2027 revenue $179B and $176.1B; targets $515 (Citi), $475 (Bernstein, cut from $575), $420 (Melius, about 12x its FY2029 EPS of $34.25) (Stocktwits; TechFlow Post; Investing.com) | F2 | The Street raised its estimates and cut its multiples. Compare our calendar-2027 EPS and the P/E in the check. |
| FY2026 free cash flow $45.3B; dividend up 11% to $0.72 a quarter; a new $20B buyback through 2027; $8.3B of debt repaid in FY2026; net debt about $28.6B (Broadcom; GuruFocus) | F2 | The payout does not change the path. Net debt is about 1.5% of the market value. |
| FY2026 10-K: semiconductor solutions revenue $74,897M with operating income of $45,688M (FY2025: $36,858M and $21,232M); infrastructure software revenue $31,634M (FY2025: $27,029M); non-GAAP operating income $71,400M (the 10-K through search text; Broadcom release) | F2 | The segment margin for the year equals the Q4 margin while the AI share of the segment rose, so the AI margin is close to the segment margin. The check tests the rent model's AI margin against the full-year figures (E). |
| FY2026 10-K: long-term supply commitments of $130.5B at 1 November 2026 ($132M a year before): $27.3B in FY2027, $96.5B in FY2028 and $5.8B in FY2029; at 3 May 2026 the lines were $55.2B for FY2027 and $72.9B for FY2028. Performance obligations (contracted future sales) $186.0B. One distributor 49% of revenue (32% in FY2025); the top five end customers about 50% (about 40%) (FourWeekMBA; Crowdfunded Wealth) | F2 | Broadcom has bought supply for FY2028 ahead of its sales: the FY2028 line is sized for its own view, not for our money path (the check gives the ratios). Between May and November the FY2027 line fell and the FY2028 line rose; the search text does not say whether supply moved to FY2028 or was taken early. In the money caps chips worlds the commitments are a cost that Broadcom carries. |

## Limits

- AI revenue is calendar-year; Broadcom's fiscal year ends in early November. The Street's FY2027 EPS is put on a calendar basis with one factor (E).
- The rent model's margin path is P50 only and holds the AI margin while the link is tight; a shift to rack systems with more pass-through memory would lower it. The spread comes from the served spend (P10-P90), the worlds and the normal-margin grid.
- The fade after 2030 is ours (E): on every path AI revenue still grows in 2030. The check shows the value with no fade beside it.
- The residual-value guarantees (caps of $43B and about $29B) and the long-term supply commitments ($130.5B) are not in the value; they are tail costs in the money caps chips worlds.
- Other semiconductors and software are held simple: flat and +5% a year to 2030, then g (E).

Checks failed: 0
