# PJM plant owners: what the share prices pay for, against our capacity path (as of 2026-12-31)

Inputs: supply/power_street/inputs/ipp_street.json (labels F, F2, E, S there); every number computed here is E. Source: supply/power_street/ipp_check.py. Numbers here are rounded half-up once, from the raw values.

k = the share of the capacity rent at the cap that lasts after the collar ends on 2030-05-31. k = 0: the price returns to normal ($95/MW-day); k = 1: it stays at the cap ($325) for good. The rent model's 2030 multiplier is 0.5 / 0.9 / 1.5 (P10 / P50 / P90); PJM's own run of the 2029/30 auction without the collar cleared at $594.48, which is k = 2.17. Central: cost of equity 10%, growth 1%, tax 25%. The 2029/30 price is $337.83 (F) until the result of 22 December.

## Result (E)

- The return at today's price if the rent model's P50 holds after the collar (k = 0.9), against a return to normal (k = 0): Constellation 7.1% against 6.2% (+0.9 points); Vistra 11.0% against 9.8% (+1.2 points); Talen 12.3% against 10.1% (+2.2 points); NRG 15.9% against 14.7% (+1.2 points).
- What each price pays for at a 10% cost of equity: Constellation k = 3.95 (more than the cap held for good; k is not a useful reading); Vistra k = 0.14 (about none of the rent after the collar); Talen k = -0.02 (about none of the rent after the collar); NRG k = -2.86 (below the value with no rent after the collar; k is not a useful reading).
- Most exposed: Talen. The capacity rent is 41% of its 2027 cash flow, and 29% of its market value rests on the rent after the collar (the value at k = 1 less the value at k = 0).
- Outside readings: PJM's own uncapped run of 2029/30 means k = 2.2; the 2026 private plant sales mean k of about 0.4 to 1.9 (rough). Both are above the k that the prices of Vistra and Talen pay for.

## The four companies

| Company | Price (date) | Market value ($B) | 2027 cash-flow guide, mid ($B) | Yield | Cleared MW used | Capacity rent at the cap ($B a year, before tax) | Rent after tax / 2027 cash flow |
|---|---|---|---|---|---|---|---|
| Constellation | $270.99 (2026-12-30) | 97.9 | 4.200 | 4.3% | 18,875 | 1.58 | 29% |
| Vistra | $142.48 (2026-12-30) | 48.3 | 4.700 | 9.7% | 13,074 | 1.10 | 18% |
| Talen | $437.03 (2026-12-30) | 19.0 | 1.625 | 8.5% | 10,180 | 0.85 | 41% |
| NRG | $106.74 (2026-12-30) | 22.4 | 3.150 | 14.1% | 6,839 | 0.57 | 14% |

Together: 46,818 MW reported, 34% of PJM's cleared 2028/29 capacity; capacity rent at the cap $4.11B a year before tax, 36% of the rent model's P50 capacity rent ($11.5B).

## The return at today's price, by the path after the collar

| Company | normal after the collar (k = 0) | rent model 2030 P10 held (k = 0.5) | rent model 2030 P50 held (k = 0.9) | cap held for good (k = 1) | rent model 2030 P90 held (k = 1.5) | PJM's uncapped 2029/30 price held (k = 2.17) |
|---|---|---|---|---|---|---|
| Constellation | 6.2% | 6.7% | 7.1% | 7.2% | 7.7% | 8.4% |
| Vistra | 9.8% | 10.5% | 11.0% | 11.2% | 11.8% | 12.7% |
| Talen | 10.1% | 11.3% | 12.3% | 12.5% | 13.6% | 15.0% |
| NRG | 14.7% | 15.4% | 15.9% | 16.0% | 16.7% | 17.6% |

Grid of returns (growth 0% / 1% / 2%, price +/-7%, variants): Constellation k = 0 4.9% to 7.5%, our P50 5.8% to 8.5%; Vistra k = 0 8.2% to 11.8%, our P50 9.3% to 12.9%; Talen k = 0 8.6% to 12.4%, our P50 10.7% to 14.8%; NRG k = 0 12.6% to 16.9%, our P50 13.8% to 18.2%.

## Entry levels at 10% (WP78)

The value per share at the hurdle on each path: the price at or below which a buyer earns at least 10% a year on that path. The levels do not depend on the share price.

| Company | Price | normal after the collar (k = 0) | rent model 2030 P10 held (k = 0.5) | rent model 2030 P50 held (k = 0.9) | cap held for good (k = 1) | rent model 2030 P90 held (k = 1.5) | PJM's uncapped 2029/30 price held (k = 2.17) |
|---|---|---|---|---|---|---|---|
| Constellation | $270.99 | $161 | $175 | $186 | $189 | $203 | $222 |
| Vistra | $142.48 | $140 | $150 | $158 | $160 | $170 | $184 |
| Talen | $437.03 | $440 | $502 | $552 | $564 | $627 | $710 |
| NRG | $106.74 | $156 | $165 | $172 | $174 | $182 | $194 |

## Entry levels by hurdle (WP79)

The value per share at hurdles of 8-12% a year with no capacity rent after the collar (k = 0) and with our P50 held (k = 0.9): k = 0 / our P50.

| Company | Price | 8% | 9% | 10% | 11% | 12% |
|---|---|---|---|---|---|---|
| Constellation | $270.99 | $204 / $238 | $180 / $209 | $161 / $186 | $146 / $168 | $134 / $153 |
| Vistra | $142.48 | $176 / $201 | $156 / $177 | $140 / $158 | $127 / $143 | $116 / $131 |
| Talen | $437.03 | $563 / $715 | $494 / $623 | $440 / $552 | $397 / $495 | $361 / $448 |
| NRG | $106.74 | $198 / $219 | $174 / $192 | $156 / $172 | $142 / $155 | $130 / $142 |

## What the price pays for at a 10% cost of equity

| Company | k | Reading | Steady capacity price ($/MW-day) | Value at stake after the collar (share of market value) | Each $10/MW-day after the collar | AI part of the stake (x 0.64) | Grid k (27 points) | Share of grid points at k >= 0 |
|---|---|---|---|---|---|---|---|---|
| Constellation | 3.95 | more than the cap held for good; k is not a useful reading | $1003 | 10% | 0.4% | 7% | 1.37 to 7.00 | 100% |
| Vistra | 0.14 | about none of the rent after the collar | $126 | 14% | 0.6% | 9% | -2.17 to 2.47 | 50% |
| Talen | -0.02 | about none of the rent after the collar | $90 | 29% | 1.2% | 18% | -1.09 to 1.03 | 39% |
| NRG | -2.86 | below the value with no rent after the collar; k is not a useful reading | below $0 | 16% | 0.7% | 10% | -4.31 to -1.11 | 0% |

- Constellation (I): Constellation's price rests on its nuclear contracts, its growth outlook and a low required return more than on the capacity rent: at a 10% cost of equity it needs far more than the cap held for good, so k is not a useful reading; read the return on each path.
- NRG (I): Most of NRG's cash flow is retail power and home services, which the market prices at a higher return than plants: the price is below the value with no capacity rent after the collar, so k is not a useful reading; read the return on each path.

Normal sensitivity (k and the steady price are redefined around each normal):

- Constellation: normal $50: k 3.47, steady price $1004, return 6.0% (k = 0) to 7.2% (k = 1), stake 12%; normal $95: k 3.95, steady price $1003, return 6.2% (k = 0) to 7.2% (k = 1), stake 10%; normal $140: k 4.66, steady price $1003, return 6.4% (k = 0) to 7.2% (k = 1), stake 8%.
- Vistra: normal $50: k 0.28, steady price $128, return 9.5% (k = 0) to 11.2% (k = 1), stake 17%; normal $95: k 0.14, steady price $126, return 9.8% (k = 0) to 11.2% (k = 1), stake 14%; normal $140: k -0.08, steady price $125, return 10.1% (k = 0) to 11.2% (k = 1), stake 12%.
- Talen: normal $50: k 0.15, steady price $90, return 9.5% (k = 0) to 12.5% (k = 1), stake 34%; normal $95: k -0.02, steady price $90, return 10.1% (k = 0) to 12.5% (k = 1), stake 29%; normal $140: k -0.27, steady price $89, return 10.6% (k = 0) to 12.5% (k = 1), stake 23%.
- NRG: normal $50: k -2.22, steady price below $0, return 14.4% (k = 0) to 16.0% (k = 1), stake 19%; normal $95: k -2.86, steady price below $0, return 14.7% (k = 0) to 16.0% (k = 1), stake 16%; normal $140: k -3.80, steady price below $0, return 14.9% (k = 0) to 16.1% (k = 1), stake 13%.

## The 2029/30 result (PJM, 2026-12-22)

Facts (F): all of PJM cleared at the cap of $337.83/MW-day; the auction is 16.3 GW short of the reliability requirement (6.8 GW a year before, 2.39x); new generation and uprates 1.34 GW (0.52 GW); reserve margin 7.1% against a 20.4% target; supply offered fell by 6.1 GW.

Lock effect (E): the result price is $12.83 above the $325 scale that k uses, so the rent for June 2029 to May 2030 changes by Constellation 88; Vistra 61; Talen 48; NRG 32 ($M, before tax). The returns and levels above already use the result price.

Reading by the rule (I): k after the collar: at the cap: our P50 (0.9) stays. Plant owners' 2029 rent in the rent model: capped. Shortfall: above 10 GW: the risk of a state hold rises.

## Reading rule for the 2029/30 result (written before 22 December 2026; the rows are on the $325 scale)

Lock effect: the rent for June 2029 to May 2030 at the clearing price. Signal effect: k after the collar = our P50 (0.9) x (price - normal) / (cap - normal) (S).

| Company | Clearing price | Rent change for 2029/30 ($M, before tax) | Return, k = 0 | Return, our P50 held | k after the collar on the signal | Return on the signal | Buy level at 10%, k = 0 (WP78) | Level at 10% on the signal (WP78) |
|---|---|---|---|---|---|---|---|---|
| Constellation | $325 | 0 | 6.2% | 7.1% | 0.90 | 7.1% | $161 | $186 |
| Constellation | $300 | -172 | 6.2% | 7.1% | 0.80 | 7.0% | $161 | $183 |
| Constellation | $250 | -517 | 6.2% | 7.1% | 0.61 | 6.8% | $160 | $177 |
| Constellation | $175 | -1,033 | 6.2% | 7.1% | 0.31 | 6.5% | $159 | $168 |
| Vistra | $325 | 0 | 9.8% | 11.0% | 0.90 | 11.0% | $140 | $158 |
| Vistra | $300 | -119 | 9.8% | 11.0% | 0.80 | 10.9% | $139 | $156 |
| Vistra | $250 | -358 | 9.8% | 11.0% | 0.61 | 10.6% | $139 | $151 |
| Vistra | $175 | -716 | 9.7% | 11.0% | 0.31 | 10.2% | $138 | $145 |
| Talen | $325 | 0 | 10.0% | 12.3% | 0.90 | 12.3% | $439 | $551 |
| Talen | $300 | -93 | 10.0% | 12.2% | 0.80 | 12.0% | $438 | $538 |
| Talen | $250 | -279 | 10.0% | 12.2% | 0.61 | 11.5% | $436 | $511 |
| Talen | $175 | -557 | 9.9% | 12.1% | 0.31 | 10.7% | $432 | $471 |
| NRG | $325 | 0 | 14.6% | 15.9% | 0.90 | 15.9% | $156 | $172 |
| NRG | $300 | -62 | 14.6% | 15.9% | 0.80 | 15.7% | $156 | $170 |
| NRG | $250 | -187 | 14.6% | 15.8% | 0.61 | 15.4% | $156 | $166 |
| NRG | $175 | -374 | 14.5% | 15.8% | 0.31 | 15.0% | $155 | $161 |

- Backstop (F): if 2029/30 also clears more than one percentage point below the installed reserve margin (2027/28 and 2028/29 both did), PJM's tariff requires a Reliability Backstop Auction. PJM has asked FERC to waive it and to run its Reliability Backstop Procurement instead, from 1 March 2027 (filing ER27-454, 9 November 2026): charges go to the load-serving entities of new large loads, which can offset them with contracts of five years or more for new capacity. Either way new supply comes outside the auction, which lowers k.
- The rent model's own rule (WP46, README): at the cap with a shortfall of up to about 7 GW, no change; 10-15 GW short, the risk of a state hold rises; below about $300/MW-day, or more than about 2 GW of new generation, the plant owners' 2029 rent goes from capped to open.
- After the result (done in WP132 and WP144): the clearing price is in ipp_street.json (delivery year 2029/30, label F), and each company's 2029/30 cleared MW is in its cleared_mw_2029_30 block (F2); see the WP144 section.

## Private-market cross-check (rough)

Prices per kW (deal value over nameplate): Constellation's five PJM gas plants (to LS Power) $1,136; Cogentrix (to Vistra; about 56% in PJM) $727; NRG's six plants outside PJM (to LS Power) $816.

PJM premium of the all-PJM plants: against Cogentrix (to Vistra; about 56% in PJM) $409 per kW (scaled to a fleet with no PJM plants: $930); against NRG's six plants outside PJM (to LS Power) $320 per kW.

Capacity rent per kW of nameplate: $63.0 a year before tax; to May 2030, worth $161 per kW after tax at the deal date; after the collar, kept for good, $411 per kW. Rough k paid by the private buyers (premium less the rent to May 2030, over the rent after it): against Cogentrix (to Vistra; about 56% in PJM) 0.60 (scaled 1.87); against NRG's six plants outside PJM (to LS Power) 0.39; range 0.39 to 1.87. Rough (I): deal prices are enterprise values for fleets of different age, efficiency and market, and the PJM sale was required by FERC and DOJ (a forced sale may be cheap). The scaled premium divides by the other fleet's share outside PJM (Cogentrix is about 56% PJM). Capacity rent per kW = (cap - normal) x 365 x 0.75 (accredited factor, E); after tax 25%; discounted at 9% from 2026-03-18; the rent after the collar kept for good grows at 1%.

## Signals

| Signal | Label | Reading |
|---|---|---|
| PJM (22 December 2026): 2029/30 cleared at the cap and 16,313 MW short; the cap is 'apparently less than existing generation can get in bilateral contracts and far less than the cost of securing new generation'; existing plants keep leaving the auction for contracts with new large loads, and supply offered fell by 6,061 MW | F | Contracts above the cap support k at or above our P50 after the collar. The risk the other way is a longer collar or new supply paid for outside the auction (the backstop procurement), which lowers k. |
| PJM: without the collar, 2028/29 would have cleared at $554.72 ($776.69 in ComEd), on the same offers | F | On PJM's own numbers the uncapped price is about 2x the cap rent (k about 2.0 on a $95 normal). Compare the k that each share price pays for, in the check. |
| PJM (detailed report of 22 December 2026): without the collar, 2029/30 would have cleared at $594.48 ($892.16 in ComEd; $674.08 in MAAC), on the same offers; $32.4B against $16.2B | F | The price without the collar rose in each of the three simulated years. The check computes the k of each. PJM does not know how offers would have changed without the collar. |
| PJM (detailed report): the shortfall of 16,313.3 MW 'excludes the amount of capacity committed in the FRR plan above the current FRR obligation'; the utilities with their own capacity plans committed 'a significant amount of MWs above the current obligation to serve future expected load above the 2026 long term load forecast'; 'much of the reduction in supply is due to resources committing to serve counterparties outside of the RPM auction' | F | Part of the fall in offered supply is capacity that moved into utility plans; it still exists, and it is held for load that the forecast does not count. The check sizes it from PJM's tables. |
| Talen (11 November and 22 December 2026): capacity agreements outside the auction of about 2.9 GW for 2029/30, among them 750 MW from Guernsey for seven delivery years (2029/30 to 2035/36) for about $100M a year; Guernsey County and Waterford are in PJM's list of resources in utility plans for 2029/30 and were not in the list for 2028/29 | F2 | The first stated price for PJM capacity after the collar: a buyer pays for seven years. The check converts the stated revenue to $ per MW-day and to k. |
| Aurora Energy Research: new generation needs 'significantly more' than the $325 cap to be built (Utility Dive, 15 July 2026) | F | If prices after the collar must pay for new plants, k is above 1. |
| Jefferies equity analysts expect long-term reforms of the auction 'toward a continuing operating cost model with materially lower prices' (Utility Dive, 15 July 2026) | F | A reform of this kind takes k toward 0; on 19 December 2026 the Vistra and Talen prices paid for about this path at a 10% cost of equity (E). |
| PJM's board started a reliability backstop procurement in January 2026 as a 'transitional measure'; Jefferies estimated that more than 12.5 GW of gas combined-cycle plants could be built to cover the 2028/29 and 2029/30 shortfalls (Utility Dive, 20 January 2026) | F | New supply paid for by large loads lowers the price after the collar; the timing (plants built in 2029-2032) matters more than the size. |
| FERC: a 'time-limited price collar' for 2028/29 and 2029/30, backed by all 13 governors, the White House council and DOE (PJM Inside Lines) | F | The collar ends after 31 May 2030 unless it is extended again; a third extension is the main risk to k above 0. |
| In the 12 months to late September 2026 the shares of Vistra, Constellation, NRG and Talen fell 30%, 22%, 41% and 28% (S&P Global, 1 October 2026) | F2 | The fall came while the auctions cleared at the cap, so the market did not price the cap as lasting (I). |
| Texas commission (11 December 2026): approved a net metering arrangement for 1.2 GW from Vistra's 2.4 GW Comanche Peak nuclear plant to Amazon data centers; the load ramps from 100 MW at the end of 2027 to 1.2 GW at the end of 2031. Among the six conditions: the load curtails within 30 minutes on ERCOT's call; the plant's full output is available to the grid unless the plant is in an outage; the load takes no part in demand-response programs and buys no power from the grid; when the plant is unavailable, the load relies on on-site backup that runs independent of the grid. ERCOT's study found no planning-criteria violations and a negative effect on planning reserve margins (Utility Dive, 22 December 2026) | F2 | Texas approves nuclear co-location on the condition that the load brings its own backup and gives the plant back to the grid in an emergency. For Vistra this is contracted nuclear output outside PJM with the regulator's approval; the check sizes it per $10/MWh of premium (contracts approved after the guides). By its ramp it does not move the 2027-2028 cash flow or our levels. The backup condition adds demand for on-site generators (I). |
| NRG (30 December 2026; search text of several news pages, the company's own filing was not read): a 15-year power purchase agreement with an investment-grade cloud and AI company that NRG does not name, for about 1 GW of new data-center load in Texas, from a planned 1.2 GW combined-cycle gas plant near Donie, Texas (cost $3.2B); about 200 MW of the plant goes to ERCOT's grid; the first unit is expected in late 2029 and the full contracted supply in early 2030; NRG expects about $500M a year of adjusted EBITDA at full operation; NRG is in talks on another 2.4 GW with the same customer at a second Texas site. With its second-quarter results NRG had described the plant as agreed on its main terms and subject to final documents. | F2 | Outside PJM, so it does not move the capacity rent of this check. It is a price for new firm supply: a buyer of power pays for a new plant under a long contract (I). The plant is not in the guides that this check uses, and the check does not value it; sizing it is an open item (WORKPLAN row 168). |

## Contracts approved after the guides (sized per $10/MWh of premium; not in the valuation)

| Company | Contract | MW at full ramp | TWh a year | $M a year per $10/MWh | $ a share | Share of the 2027 guide mid | $M a year at the first step |
|---|---|---|---|---|---|---|---|
| Vistra | Comanche Peak nuclear plant to Amazon data centers (Texas, outside PJM) (approved 2026-12-11; 100 MW at 2027-12 to 1200 MW at 2031-12) | 1200 | 9.78 | 97.8 | 0.29 | 2.1% | 8.1 |

Basis [E]: MW x 8,760 hours x the capacity factor x $10/MWh, before tax. The contract prices are not public.

## PJM's detailed report on the 2029/30 auction (WP144, read on 28 December 2026)

Inputs: PJM's auction report, results workbook, planning parameters and lists of resources in utility plans (F); the companies' own 2029/30 figures from search text (F2). Every number computed from them is E. The central valuation above keeps the 2028/29 cleared MW.

Price without the collar, on the same offers (F; the ratio and k are E):

| Delivery year | Price without the collar ($/MW-day) | Clearing price | Ratio | k on the $325 scale |
|---|---|---|---|---|
| 2027/28 | 529.80 | 333.44 | 1.59 | 1.9 |
| 2028/29 | 554.72 | 325.00 | 1.71 | 2.0 |
| 2029/30 | 594.48 | 337.83 | 1.76 | 2.2 |

For 2029/30 the run gives $892.16 in ComEd and $674.08 in MAAC and its child areas, and $32.4B in all against $16.2B. PJM does not know how offers would have changed without the collar.

Capacity in utility plans (FRR), MW of UCAP (E from PJM's tables; PJM gives whole MW before 2029/30):

| Delivery year | Auction offers | Auction offers plus all FRR commitments | All FRR commitments | FRR obligation | Above the obligation |
|---|---|---|---|---|---|
| 2026/27 | 135,191.8 | 147,125 | 11,933.2 | n/a | n/a |
| 2027/28 | 136,147.6 | 147,786 | 11,638.4 | n/a | n/a |
| 2028/29 | 139,594.6 | 150,790 | 11,195.4 | 10,863.8 | 331.6 |
| 2029/30 | 133,533.5 | 148,799.8 | 15,266.3 | 10,932.9 | 4,333.4 |

PJM's shortfall of 16,313.3 MW 'excludes the amount of capacity committed in the FRR plan above the current FRR obligation'. Counting that capacity, the shortfall is 12.0 GW (2028/29: 6.5 GW against 6.8 GW as PJM states it). The capacity above the obligation would carry 4.7 GW of forecast peak at the pool requirement (0.9232); PJM says the plans hold it 'to serve future expected load above the 2026 long term load forecast'. Installed capacity in the plans: 19.5 GW, from 13.8 GW (F).

Bridge of the shortfall (MW of UCAP): 6,831.3 for 2028/29; requirement up 2,699.5; FRR obligation up 69.1 (it lowers the shortfall); auction cleared down 6,851.6 (offered down 6,061.1, not cleared up 790.5); 16,313.3 for 2029/30. The capacity that the plans hold above the obligation rose by 42% of the rise of the shortfall.

Why offers fell, in PJM's words (F): 'The decrease in the offered amount of capacity resources in RPM is primarily from: i) resources changed commitments from RPM to the FRR entities' capacity commitment above the FRR obligation to serve load above the current 2026 load forecast, ii) decrease in the pool wide accredited UCAP factor because of increased severe winter weather risk where resource performance is lower, and (iii) a decline in DR resource offers and iv) other miscellaneous factors.' The pool-wide accredited UCAP factor fell from 78.3% to 76.7% (F). PJM's statements in the press (F2, 2026-12-23): about 7 GW less supply cleared than in the auction before, of which 3 GW from lower average accreditation; demand response offered and cleared down about 1 GW; PJM warned in December 2026 that areas of its system with limited transmission and generation could face controlled outages on peak load days as early as summer 2027; PJM is most concerned about the Baltimore, Washington, D.C. and Northern Virginia areas.

Resources named in the 2029/30 plans (2026-11-10) and not in the 2028/29 plans (2026-06-02): BEDINGTON SOLAR; CAMP GROVE 2 WF; CAMP GROVE WF; CRITERION WF; FOUR MILE RIDGE WF; GUERNSEY COUNTY CC 1; GUERNSEY COUNTY CC 2; GUERNSEY COUNTY CC 3; HONEY CREEK SOLAR; KELSO GAP WF; LAKE TROUT SOLAR; PRAIRIE CREEK WF; RIVERSTART SOLAR V; SKYCREST SOLAR; SYCAMORE CT 1; SYCAMORE CT 2; WATERFORD 1; WATERFORD 2; WATERFORD 3; WATERFORD 4; WOLFHILLS CT 1; WOLFHILLS CT 2; WOLFHILLS CT 3; WOLFHILLS CT 4; WOLFHILLS CT 5; ZION 1. No longer named: FOWLER RIDGE 2 WF; FOWLER RIDGE 3 WF; FOWLER RIDGE WF; HANDSOME LAKE 1; HANDSOME LAKE 2; HANDSOME LAKE 3; HANDSOME LAKE 4; HANDSOME LAKE 5. Resource names as PJM lists them. The lists give no MW, no owner and no utility, and a resource may have only a portion of its capacity in a plan.

Local balance (F; the gap and the cover are E): internal resources cleared against the area's base obligation (PS, DPL and ATSI are PJM's 'equivalent' areas in the workbook).

| Area | Base obligation (MW) | Internal resources cleared (MW) | Cleared less obligation (MW) | Cover |
|---|---|---|---|---|
| PS | 8,239.2 | 4,176.9 | -4,062.3 | 51% |
| PJM WEST | 60,482.2 | 56,731.4 | -3,750.8 | 94% |
| SWMAAC | 9,825.9 | 6,526.9 | -3,299.0 | 66% |
| ATSI | 10,289.9 | 7,406.4 | -2,883.5 | 72% |
| BGE | 5,091.2 | 2,262.0 | -2,829.2 | 44% |
| DOM | 24,090.9 | 21,290.4 | -2,800.5 | 88% |
| PEPCO | 4,734.7 | 2,140.8 | -2,593.9 | 45% |
| JCPL | 4,646.9 | 2,582.7 | -2,064.2 | 56% |
| DAYTON | 2,906.5 | 969.3 | -1,937.2 | 33% |
| DEOK | 4,195.1 | 2,360.2 | -1,834.9 | 56% |
| EMAAC | 25,114.2 | 24,155.7 | -958.5 | 96% |
| DPL | 3,070.8 | 3,899.8 | +829.0 | 127% |
| PL | 7,356.3 | 8,706.0 | +1,349.7 | 118% |
| COMED | 17,643.7 | 20,146.4 | +2,502.7 | 114% |
| MAAC | 46,893.1 | 52,206.9 | +5,313.8 | 111% |

Large-load adjustments in the 2029/30 forecast peak (the planning parameters' adder, F) against Table B-9b of the 2026 load forecast for summer 2029 (F): 22,300 MW against 27,371 MW. 8 zones are equal; these differ: PS 702 against 938; AEP 6,311 against 7,051; COMED 3,128 against 3,504; DOM 8,213 against 11,932. PJM's files do not say why (the workbook points to Manual 19, Attachment B). The FRR load in the forecast peak is 11,842.4 MW, all in the AEP zone; 1,690.9 MW of the adder is FRR load and 20,609.1 MW is in the auction's load.

The four companies in 2029/30 (F2; revenue and shares are E):

| Company | Cleared MW 2028/29 | Cleared MW 2029/30 | Change | Capacity revenue at $337.83 ($B) | Share of PJM's cleared |
|---|---|---|---|---|---|
| Constellation | 18,875 | 18,625 | -250 (-1%) | 2.30 | 14.2% |
| Vistra | 10,924 | 12,529 | +1,605 (+15%) | 1.54 | 9.5% |
| Talen | 10,180 | 7,827 | -2,353 (-23%) | 0.97 | 6.0% |
| NRG | 6,839 | 6,203 | -636 (-9%) | 0.76 | 4.7% |

Together: 45,184 MW, 34% of PJM's cleared 2029/30 capacity. Talen's figure leaves out capacity agreements of about 2.9 GW for 2029/30 (F2), of which the search text itemizes 2.04 GW.

Talen's seven-year agreement (F2; the price is E): 750 MW for 2029/30 to 2035/36 for about $100M a year is about $365 per MW-day (365 days), 8% above the 2029/30 cap, and k = 1.2 on the model's scale; 6 of its 7 delivery years are after the collar. The MW basis (UCAP or installed) is not stated.

Returns on the 2029/30 MW basis (a sensitivity; the same MW in every year, as in the central case):

| Company | MW, central | Basis | MW | Return at k = 0 (central) | Return at our P50 (central) | k at 10% |
|---|---|---|---|---|---|---|
| Constellation | 18,875 | 2029/30 cleared | 18,625 | 6.2% (6.2%) | 7.1% (7.1%) | 3.99 |
| Vistra | 13,074 | 2029/30 cleared | 12,529 | 9.9% (9.8%) | 11.1% (11.0%) | 0.10 |
| Talen | 10,180 | 2029/30 cleared | 7,827 | 10.7% (10.1%) | 12.3% (12.3%) | -0.33 |
| Talen | 10,180 | 2029/30 cleared plus capacity agreements | 10,727 | 9.9% (10.1%) | 12.3% (12.3%) | 0.03 |
| NRG | 6,839 | 2029/30 cleared | 6,203 | 14.8% (14.7%) | 15.9% (15.9%) | -3.26 |

No company changes side of the 10% hurdle on either path: false. For Talen the true case is between the two bases: the agreements are fixed for one, three and seven delivery years, so part of that revenue does not return to normal at k = 0.

## Limits

- The cash-flow guides include energy margins that rose with AI load (higher forward power prices) and nuclear contract premiums; the check treats all cash flow other than the capacity rent as lasting. If part of it is also temporary, the price pays for even less rent after the collar than k shows.
- k depends on the cost of equity: around 10%, one point on the cost of equity moves k by 0.69-0.73 for Vistra and 0.37-0.39 for Talen, against a gap of 1.0 between our P10 and P90 (see the grid). The return on each path needs no cost of equity; read it first. (Corrected on 2026-12-29, WP146: this line said before that one point moves k by more than that gap.)
- Prices are the newest dated figures found in search text (F2): Constellation 2026-12-30 (a close, two pages); Vistra 2026-12-30 (a close, two pages); Talen 2026-12-30 (a close, one page); NRG 2026-12-30 (a close, two pages). Share counts are from the latest filings found (Constellation's is from 30 April 2026).
- Constellation's and Talen's later-year cash flows are their own outlooks (F2) with our splits (E); Vistra's and NRG's later years grow at g from the 2027 guide (E).
- Cleared MW for 2028/29 stands in for every year; Vistra's figure adds an estimate for the Cogentrix plants (E). The 2029/30 figures, and the returns on that basis, are in the WP144 section.

## The share prices after the 2029/30 result (WP146)

Facts (F2, search text) are in the input; every move is computed here (E). The run-up is the move from the earlier price of the check to the last price before the result of 22 December; the reaction is the move from that price to the newest figure after the result.

| Company | Earlier price | Price of the check | Move | Before the result | Run-up | Reaction | Level at k = 0 | Price to the level |
|---|---|---|---|---|---|---|---|---|
| Constellation | $243.23 (2026-12-07) | $270.99 (2026-12-30; a close, two pages) | +11.4% | $280.73 (2026-12-22) | +15.4% | -3.5% | $161 | -40.6% |
| Vistra | $137.04 (2026-12-09) | $142.48 (2026-12-30; a close, two pages) | +4.0% | $148.84 (2026-12-21) | +8.6% | -4.3% | $140 | -2.0% |
| Talen | $378.56 (2026-12-09) | $437.03 (2026-12-30; a close, one page) | +15.4% | $421.49 (2026-12-22, implied) | +11.3% | +3.7% | $440 | +0.6% |
| NRG | $97.08 (2026-12-09) | $106.74 (2026-12-30; a close, two pages) | +10.0% | $107.82 (2026-12-22) | +11.1% | -1.0% | $156 | +46.4% |

Checks failed: 0
