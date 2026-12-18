# Memory signals of 17-18 December 2026 against our path (WP48, as of 2026-12-18)

Inputs: supply/dram/inputs/memory_signals.json (F, pages opened in full); every number computed here is E. No model input moves.

## Bit growth: Micron's view against ours

| Year | Ours: total DRAM bit supply growth, P10 / P50 / P90 | Micron: industry DRAM bit shipments | Gap at P50, points | Micron's 22% in our draws |
|---|---|---|---|---|
| 2027 | 16.4% / 20.6% / 24.8% | low-20% range (20-24%) | -1.4 | 66% of our draws are this low or lower |
| 2028 | 25.1% / 32.4% / 39.6% | low-20% range (20-24%) | +10.4 | 3% of our draws are this low or lower |

TrendForce sees +24% for 2027.

## 2028 at the makers' pace

| Total DRAM bit growth 2028 | Standard DRAM bit growth | Standard DRAM surplus 2028 | State |
|---|---|---|---|
| Ours (P50) 32.4% | 33.8% | +11.9% | loose |
| 20% | 19.9% | +0.2% | tight |
| 22% | 22.1% | +2.1% | loose |
| 24% | 24.4% | +4.0% | loose |

Price fall that clears the 2028 surplus at 22% growth (WS24 rule; the base path's own shape, average fall / exit fall = 0.60):

| Price elasticity of demand | Exit fall, 4Q28 on the 2027 average | 2028 average / 2027 average |
|---|---|---|
| 0.3 | 7.1% | 0.957 |
| 0.4 | 5.3% | 0.968 |
| 0.5 | 4.3% | 0.974 |

Our cases, 2028 average / 2027 average: base 0.812, bear 0.702, makers 1.025; at the makers' pace 0.968 (0.919-0.997), 73% of the way from the base to the makers' case.
Standard DRAM revenue in calendar 2028 against the base: 1.088 (1.052-1.100).
Standard DRAM operating profit in calendar 2028 against the base: 1.115 (1.072-1.133); cost per bit 0.137 of the 3Q26 price (from the base 2028 margin).
Micron FY2028 EPS in the street check: base 196.5, bear 162.5, makers 250.5; the Street 188.0-230.55.

## Spot against contract

| Measure | Value |
|---|---|
| 32 GB DDR5 RDIMM spot, $ per GB: autumn peak / 7 December | 68.75 / 42.62 |
| Our server DRAM contract, $ per GB: 4Q26 / 2027 average (P50) | 26.1 / 28.0 |
| Spot over our 4Q26 contract: peak / now | 2.63x / 1.63x |
| Module spot that meets our 2027 contract price, $ (P10-P90) | 896 (781-1,014) |
| Further fall from 7 December to meet it | 34% |

## Contract cover

- Micron: 80% of fiscal 2027 volume and about 50% of fiscal 2028 committed; 29 SCAs, 0 with China-based customers. FQ1 DRAM price about +10% on the quarter (our 4Q26 contract path: +12.5%).
- Chinese clouds (Alibaba, ByteDance, Tencent): seek to buy less DRAM and NAND than agreed under long-term agreements with Samsung, SK hynix, CXMT and YMTC; some also want lower prices; talks; none of the seven companies confirmed (The Information, via Tom's Hardware). The first test of the agreements signed since 2H25.

## Also read, no change in 2026-2030

- Micron: a $25B HBM packaging plant in Marcy, New York; output from 2031; a pilot line in leased Wolfspeed cleanroom space by 2028: none in 2026-2030 (output from 2031).
- Samsung: three more Taylor, Texas fabs (up to $133B in all); Fab 1 runs, 2 nm volume targeted for 2027; Fab 2 from 2030; the new fabs have no dates; 2 nm and finer logic, HBM base dies and packaging support: none in 2026-2029; Fab 2 can add base dies from 2030.
- AST (Broadcom and TOPPAN's Singapore substrate venture): a glass-substrate pilot line of about 15,000 sheets a month targeted for 2027; Phase 2 (larger, higher-layer FC-BGA, thick and glass cores) from TOPPAN's fiscal 2028 (April 2028-March 2029); Phase 1 standard FC-BGA started in December 2026: none on the 2026-2028 substrate ceiling (WS4); Phase 2 adds advanced substrates from 2028-2029.
- Nvidia (Bloomberg, via Tom's Hardware): multiyear offers to regional cloud partners outside the US to keep ownership of Vera Rubin servers and take about the first $5 per GPU-hour (the partner keeps $5-8; above $8 they split); may extend to some US sites; terms may change: chips, power and the gap do not change; where it applies, Nvidia's revenue per GPU moves from a sale to a rent stream, and Nvidia keeps rent that now goes to the cloud layer.

## NAND (WP49)

| Test | Ours [E] | At Micron's pace [E] |
|---|---|---|
| Bit growth 2027 (bits sold) | 25% (20-29%) | 21.5% (20-23%) |
| Bit growth 2028 (bits sold, P50) | 19% | 23.5% (22-25%) |
| NAND surplus 2027 | +3.8% (surplus in 81% of runs) | +4.9% (+3.7% to +6.2%) |
| NAND surplus 2028 | +4.3% | +2.0% (-0.5% to +4.5%) |
| 2028 average NAND price / 2027 average | 0.77 (our set pace; implied elasticity 0.15) | 0.96 at the WS24 rule (0.91 at our own surplus) |
| NAND revenue, calendar 2028, against the base | 1.00 | 1.29 (1.18 at our own surplus) |

Signals [F]: Micron: export licensing, data-center rules and financing, and consumer weakness weigh more heavily on near-term NAND demand, while DRAM supply stays very tight; inventories are elevated in some consumer segments, particularly NAND among Chinese customers. Japan: Buffalo cut the prices of 30 external SSD models sold only in Japan by up to 60% (MSRP models by 0.9-58.4%, open-price models by 7.0-60.1%) after a 20% drop in TLC 512Gb wafer spot prices; most consumer SSDs rose by more than 200% from mid-2025; the spot fall comes mainly from weak consumer demand and channel stock sold for cash; TrendForce: Chinese enterprise SSD demand slows while the US and other markets expect more in 2027.
Already in the model: dram_inputs.json prices.nand_basis: TrendForce, NAND contract +8-13% in 4Q26, -0-5% in 1Q27, every category falls from 2Q27; spot prices already fell more than 20%.

## Verdict

- Bit growth [E]: Micron's 'low-20%' view of industry DRAM bit shipments fits our 2027 (20.6% P50) but sits below our 2028 range (32.4% P50; P10 25.1%); only about 3% of our 2028 draws are that low.
- 2028 at the makers' pace [E]: the standard DRAM surplus falls from +11.9% to +2.1% (+0.2% to +4.0%), at the line between tight and loose (loose); the price that clears falls about 3% on the 2027 average, not 19% (base), near the makers' case (0.968 against 1.025).
- Revenue and profit [E]: standard DRAM revenue in calendar 2028 is 9% above our base at that pace (range +5% to +10%) and operating profit 12% above (+7% to +13%): fewer bits, much higher price.
- Spot [E]: server module spot fell 38% but is still 1.63x our 4Q26 contract price per GB; it meets our 2027 contract price near $896 a module, 34% below 7 December.
- NAND near term [E]: Micron's NAND risk flags, high NAND stock at Chinese consumer customers, a 20% fall in TLC wafer spot and Japan SSD price cuts of up to 60% fit our 2027 NAND surplus (+3.8% at P50; a surplus in 81% of runs; contract prices fall from 1Q27).
- NAND bit growth [E]: Micron's shape (2027 slower than 2028; read as 21.5% and 23.5%) is the reverse of ours (bits sold +25% in 2027, +19% in 2028). At Micron's pace 2027 is looser (+4.9%) and 2028 near balance (+2.0%, not +4.3%).
- NAND price [E]: our 2028 NAND path (2028 average 0.77 of 2027) is a set pace, not tied to our NAND balance: it implies a price elasticity of 0.15, against 0.3-0.5 in the DRAM rule. At the rule the 2028 average is 0.91 of 2027 at our own surplus (0.88-0.93) and 0.96 at Micron's pace; NAND revenue in calendar 2028 is then 18% or 29% above our base.

Checks: 6 of 6 pass.
