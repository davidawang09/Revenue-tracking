# GPU rents against the unit economics of a rented GB300 (WP58, 2026-12-18)

[I] The fall in Blackwell rents fits the call and moves it little. At our 2026 cluster price ($26.9B per facility GW, about $71,615 per GB300) a new GB300 earns its cost of capital at $2.75 an hour on backstopped debt (5.9%, 5 years), $2.97 at the neocloud P50 rate (10%) and $3.42 at CoreWeave's bond yield (17.9%). The 6-year rate before the fall ($4.00) cleared all three. After a 20% fall ($3.20) the new GB300 misses its cost of capital in 2% of draws on backstopped money, 24% at a neocloud's own cost of capital and 88% at CoreWeave's bond yield; after 35% ($2.60), in 82%, 98% and 100%. Nvidia's floor ($2.36) covers the lender (debt service cover 1.06x on a 75% loan) but not the owner. Before the fall a buyer at 10% could pay +48% over our cluster price; at $3.20, +11%; at $2.60, -17%. Even neocloud capex at its P10 in 2027 and 2028 moves the chance that chips are the limit by +2.2 points in 2027 and +2.1 in 2028 (base model). The 2027 vintage is not at risk from the GB300 rent: at the chain's throughput (Rubin 2.4x GB300 per MW) it clears 10% money unless the price per token falls more than 57% from today's GB300 rate.

Break-even rent, $ per GB300-hour, at the modes (IT $26.9B per facility GW; opex $2.69B per facility GW-year: lease 1.23, power 0.56, other 0.90)

| Funding | Rate | 4 years | 5 years | 6 years |
|---|---|---|---|---|
| ig hyperscaler | 5.2% | 3.13 | 2.71 | 2.44 |
| backstopped ddtl | 5.9% | 3.17 | 2.75 | 2.47 |
| neocloud p50 | 10.0% | 3.39 | 2.97 | 2.69 |
| neocloud p90 | 16.0% | 3.74 | 3.31 | 3.03 |
| coreweave bonds nov26 | 17.9% | 3.85 | 3.42 | 3.15 |

Monte Carlo (life 4-6 years): neocloud funding [2.76, 3.03, 3.34] ; backstopped [2.54, 2.76, 3.02] ; CoreWeave bond yield [3.17, 3.43, 3.72] (P10, P50, P90).

| Rent level | $ per GPU-hour | Revenue, $B per facility GW-year | Misses, neocloud funding | Misses, backstopped | Buyer room at 10%, 5 years |
|---|---|---|---|---|---|
| gb300 6yr fixed before | 4.00 | 13.17 | 0% | 0% | +48% |
| after 10pct nov | 3.60 | 11.86 | 1% | 0% | +29% |
| after 20pct | 3.20 | 10.54 | 24% | 2% | +11% |
| after 35pct | 2.60 | 8.56 | 98% | 82% | -17% |
| nvidia backstop floor | 2.36 | 7.77 | 100% | 99% | -28% |

| Vintage | IT, $B per facility GW | Break-even revenue at 10%, 5 years | At 17.9% | As a GB300 rent |
|---|---|---|---|---|
| 2026 | 26.9 | 9.79 | 11.28 | 2.97 |
| 2027 | 31.4 | 10.97 | 12.71 | 3.33 |
| 2028 | 33.3 | 11.48 | 13.32 | 3.49 |

Money cases (base model; neocloud share of the money GW at P50: 2027 9.7%, 2028 9.1%):

| Case | Year | Money factor | US chips P50 (GW) | Gap P50 (GW) | P(chips the limit) | Change (points) |
|---|---|---|---|---|---|---|
| Base | 2027 | 1 | 28.6 | -3.6 | 71.2% | 0 |
| Base | 2028 | 1 | 29.1 | -12.2 | 92.4% | 0 |
| neo minus 20 | 2027 | 0.9805 | 28.3 | -3.9 | 72.9% | +1.7 |
| neo minus 20 | 2028 | 0.9818 | 28.6 | -12.7 | 93.3% | +0.9 |
| neo p10 path | 2027 | 0.974 | 28.2 | -4.0 | 73.4% | +2.2 |
| neo p10 path | 2028 | 0.9545 | 27.8 | -13.5 | 94.5% | +2.1 |
| neo minus 50 | 2027 | 0.9513 | 27.8 | -4.4 | 75.7% | +4.5 |
| neo minus 50 | 2028 | 0.9545 | 27.8 | -13.5 | 94.5% | +2.1 |
| neo delay q | 2027 | 0.9756 | 28.2 | -3.9 | 73.3% | +2.1 |
| neo delay q | 2028 | 1.0 | 29.1 | -12.2 | 92.4% | +0.0 |
| neo delay q once | 2027 | 0.9756 | 28.2 | -3.9 | 73.3% | +2.1 |
| neo delay q once | 2028 | 1.0228 | 29.7 | -11.6 | 91.2% | -1.2 |

Reading rule:
- [I] 2027: the model has 5.9 GW of US chips waiting for power at the end of 2026 and 3.5 GW at the end of 2027 (P50, credit model). As that stock gets power, rentable supply grows, so GB300 and B300 rents should keep easing through 2027. If 1-year and multiyear Blackwell rents rise back above the $4.00 6-year rate, either power is later than our 28.8 GW or tokens are scarce (the money-ample side of WP57).
- [I] 2028: multiyear GB300 rents that stay below about $2.97 (the neocloud break-even at 10%, 5 years) for two quarters would push neocloud orders to backstopped deals and toward the P10 of our neocloud capex; that supports money caps chips (our base). Each 10 points taken off the money-ample weight adds about 2.1 points to the reconciled chance that chips are the limit in 2028 (WP57).
- [I] Nvidia: GPU rents are the price that funds Nvidia's price. The buyer's room over our cluster price (at 10% money, 5 years) went from +48% at $4.00 to +11% at $3.20. Below about $2.97 the room is gone for the levered buyers (neoclouds and SpaceX/xAI, 16% of the 2028 money GW).

Observed:
- Blackwell contract rents, November 2026 [F, secondary]: B300 and GB300 contract prices fell about 10% month on month in November, as new supply freed up short-term contracts (SemiAnalysis); SpaceX cut spot prices on smaller Blackwell clusters from about $15 to $10-12 a GPU-hour, while its average price per GPU rose (large clusters)
- Multiyear Nvidia GPU rents, late November 2026 [F, secondary]: Multiyear rates for some leading Nvidia GPUs fell 20% or more in a few weeks (one inference-provider executive: 30-40%); sellers of GPU servers offered discounts and faster delivery; Chinese customers cancelled reserved capacity after the US rules of 19 November, and some of it is being resold; most existing contracts keep their rates (The Information, about 30 November 2026)
- H100 rent index [F, secondary]: Silicon Data H100 neocloud index $3.19 an hour on 8 December 2026, against $2.88 on 24 October and $2.00 in December 2025; Ornn, Silicon Data's neocloud series and CF Benchmarks spanned $2.93-3.65 in December
- Nvidia's view, November 2026 [F, secondary]: Nvidia said on its Q3 FY2027 call that GPU rental prices are rising across generations
- Token prices and spend [F, secondary]: a16z: average per-token inference prices fell 67% from May to October 2026 while total token spend rose 122-160%
- API list prices [F, secondary]: Google doubled Gemini 4 Carbon and Argon API prices on 1 December 2026 as launch discounts ended ($2 to $4 per million input tokens; $10 to $20 output); Gemini 3.8 and 3.6 Flash go from $0.75 to $1.50 input and $3.75 to $7.50 output on 1 January 2027
- Nvidia's customer checks for AI clouds, December 2026 [F]: Nvidia asks AI cloud providers to check their customers and the companies that buy compute through them, keep the records, show them to Nvidia on request, and report found or possible breaches of the US remote-access rule of 19 November 2026; two people told CNBC that neoclouds expect slower Nvidia deliveries because of the checks

Caveats:
- [E] Nobody publishes the new 6-year GB300 rate. The rent levels apply the reported falls to the $4.00 6-year rate.
- [E] The IT cost is the 2026 Nvidia cluster price per facility GW from our money inputs; a buyer who paid less (an earlier or bigger order) has a lower break-even.
- [E] No value at the end of the economic life, and every contracted hour billed. A residual value lowers the break-even; short contracts with idle hours raise it.
- [E] The opex here ($2.69B per facility GW-year at the modes) is below the credit model's revenue x (1 - margin) ($3.84B), which also carries short contracts at lower use. At the credit model's figure the break-evens rise by $0.35 an hour.
- [F, secondary] The 20% and 30-40% falls rest on one report and one executive; SemiAnalysis's 10% is a monthly index figure. Older chips (H100) kept rising into December.
