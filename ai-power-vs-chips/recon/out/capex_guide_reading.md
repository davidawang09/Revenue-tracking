# The January capex guides as a reading (WP98)

As of 2026-12-19. Written by recon/capex_guide_reading.py; do not edit by hand. [E] throughout: the weights are our judgment, and this file only measures what one guide sum does to them.

Reading: the sum of the 2027 capex guides of Alphabet, Amazon, Meta and Microsoft (each on the company's own definition; Microsoft's on a calendar year). Guide error s_g = 5% central; the guide is read at face value unless the row says otherwise.

## 1. The link from the guide sum to chips

In the money model the four companies' 2027 capex sums to $996B (P10), $1,062B (P50) and $1,131B (P90); $953B to $1,178B at P1 and P99. Its normal score correlates 0.70 with the score of the 2027 money ceiling; once that is known, the 2028 ceiling adds nothing (coefficient 0.003).

## 2. The capex each chip world needs for 2027

| Chip world | P10 | P50 | P90 |
|---|---|---|---|
| low (memory tax, substrates short) | $996B | $1,062B | $1,131B |
| ours | $996B | $1,062B | $1,131B |
| money x 1.3 | $1,295B | $1,381B | $1,471B |
| at capacity | $1,039B | $1,112B | $1,225B |
| at capacity, no extra capex (sensitivity) | $996B | $1,062B | $1,131B |

## 3. Two readings

Reading A (central): The guide moves chips only: each chip world's chip triple moves to its posterior given the guide; the power draws stay (the method of WP62's money ladder). A January guide changes chip orders within the year, while most of the power that switches on in 2027 is built or under way [I].

Reading B (bound): The guide moves chips and power together: the gap model's runs are read by their chip ranks, so the gap model's link between the chip and power draws (0.3) carries a weak guide into slower power as well. The bound for 'a weak guide slows the power build too'.

## 4. What one guide sum does (reading A)

Prior (no reading): 2027 46%, 2028 57%; weight on ample money 45%.

| Guide sum | Weight on ample money | 2026 | 2027 | 2028 | 2029 | 2030 | Reading B: 2027 | Reading B: 2028 |
|---|---|---|---|---|---|---|---|---|
| $900B | 6.5% | 6% | 61% | 73% | 73% | 70% | 49% | 67% |
| $950B | 10% | 6% | 57% | 69% | 70% | 66% | 49% | 66% |
| $1,000B | 15% | 6% | 52% | 66% | 67% | 63% | 48% | 64% |
| $1,050B | 20.5% | 6% | 49% | 62% | 64% | 60% | 48% | 62% |
| $1,055B | 21% | 6% | 48% | 62% | 63% | 59% | 48% | 62% |
| $1,100B | 27% | 6% | 46% | 58% | 60% | 56% | 47% | 59% |
| $1,150B | 36% | 6% | 43% | 55% | 56% | 53% | 47% | 56% |
| $1,200B | 54% | 6% | 41% | 51% | 53% | 49.7% | 45% | 52% |
| $1,225B | 68% | 6% | 40% | 49% | 51% | 48% | 44% | 50.1% |
| $1,250B | 82% | 6% | 40% | 49% | 51% | 48% | 42% | 49% |
| $1,300B | 97% | 6% | 40% | 49% | 51% | 48% | 41% | 48% |
| $1,350B | 100% | 6% | 41% | 48% | 50.2% | 47% | 41% | 48% |
| $1,400B | 100% | 6% | 40% | 47% | 49% | 46% | 41% | 48% |

## 5. The guide sum at which each year turns

Reading A (central):

| Case | 2027 turns to chips at or below | 2028 turns to power at or above |
|---|---|---|
| s_g 0.05, face | $1,033B | $1,212B |
| s_g 0.03, face | $1,042B | $1,171B |
| s_g 0.10, face | $986B | $1,316B |
| s_g 0.03, guides_10pct_low | $937B | $1,054B |
| s_g 0.05, guides_10pct_low | $930B | $1,091B |
| s_g 0.10, guides_10pct_low | $888B | $1,185B |

Reading A, central case, all years: 2026 none (6% to 6%); 2027 $1,033B; 2028 $1,212B; 2029 $1,359B; 2030 $1,196B. Grid $800B to $1,500B.

Reading B (bound):

| Case | 2026 | 2027 | 2028 | 2029 | 2030 |
|---|---|---|---|---|---|
| s_g 0.03, face | none (5% to 7%) | none (41% to 49.6%) | $1,191B | $1,177B (crosses back) | $1,142B |
| s_g 0.03, guides_10pct_low | none (6% to 7%) | none (41% to 49%) | $1,072B | $1,059B (crosses back) | $1,028B |
| s_g 0.05, face | none (6% to 7%) | none (41% to 49%) | $1,227B | $1,350B | $1,172B |
| s_g 0.05, guides_10pct_low | none (6% to 7%) | none (41% to 48%) | $1,104B | $1,215B | $1,055B |
| s_g 0.10, face | none (6% to 6%) | none (41% to 48%) | $1,330B | $1,377B | $1,265B |
| s_g 0.10, guides_10pct_low | none (6% to 6%) | none (41% to 48%) | $1,197B | $1,239B | $1,138B |
| s_g 0.05, face, world level only | none (6% to 6%) | none (41% to 49.5%) | $1,244B | $1,291B (crosses back) | $1,230B |
| s_g 0.05, face, at capacity needs no extra capex | none (6% to 7%) | none (41% to 47%) | $1,288B | $1,384B | $1,307B |

Reading B grid: $900B to $1,500B; 2027 at low sums: $800B 49.6%; $810B 49.6%; $820B 49.5%; $830B 49.5%; $840B 49%; $850B 49%; $860B 49%; $870B 49%; $880B 49%; $890B 49%; $900B 49%. At B's 2028 turn ($1,227B) the weight on ample money is 69%; at the world-level turn ($1,244B) it is 79%, against WP97's 78%.

## 6. Check against WP62's money room

At reading A's 2027 turn ($1,033B), our 2027 money median falls from 43.3 GW to 42.3 GW (-2.2%) and the weight on ample money falls from 45% to 18.5%; our 2027 chip median falls from 41.4 GW to 41.0 GW. WP62 turns 2027 with a money factor of 0.9032 and the weights fixed. At the 2028 turn ($1,212B) the weight on ample money is 60%.

## 7. What our weights expect the guide sum to be

P10 $991B, P50 $1,110B, P90 $1,407B. Reading A: chance of a sum at or below the 2027 turn 22% (by world: low (memory tax, substrates short) 35%, ours 35%, money x 1.3 0%, at capacity 15%); at or above the 2028 turn 29% (by world: low (memory tax, substrates short) 3%, ours 3%, money x 1.3 97%, at capacity 16%). Reading B: at or above its 2028 turn 27.5%. Chance of $1,055B or less: 30%; of $1,100B or less: 47%; of $1,225B or more: 28%.

## 8. The guides and WP97's 2027 power count together

Count error s_m = 0.15; guide error s_g = 0.05. P(chips bind).

Reading A, 2028:

| Guide sum | no count | count 20 GW | count 23 GW | count 26 GW | count 29 GW |
|---|---|---|---|---|---|
| no guide | 57% | 37% | 49.8% | 61% | 69% |
| $1,000B | 66% | 48% | 62% | 72% | 79% |
| $1,100B | 58% | 39% | 52% | 63% | 71% |
| $1,200B | 51% | 30% | 42% | 53% | 62% |
| $1,300B | 49% | 26% | 39% | 50.1% | 60% |

Reading A, 2027:

| Guide sum | no count | count 20 GW | count 23 GW | count 26 GW | count 29 GW |
|---|---|---|---|---|---|
| no guide | 46% | 12% | 27% | 45% | 63% |
| $1,000B | 52% | 18% | 37% | 56% | 73% |
| $1,100B | 46% | 11% | 26% | 45% | 63% |
| $1,200B | 41% | 8% | 20% | 37% | 55% |
| $1,300B | 40% | 7% | 19% | 36% | 54% |

Reading B, 2028:

| Guide sum | no count | count 20 GW | count 23 GW | count 26 GW | count 29 GW |
|---|---|---|---|---|---|
| no guide | 57% | 37% | 49.8% | 61% | 69% |
| $1,000B | 64% | 48% | 62% | 72% | 79% |
| $1,100B | 59% | 38% | 52% | 63% | 72% |
| $1,200B | 52% | 29% | 41% | 52% | 62% |
| $1,300B | 48% | 25% | 38% | 49% | 59% |

Reading B, 2027:

| Guide sum | no count | count 20 GW | count 23 GW | count 26 GW | count 29 GW |
|---|---|---|---|---|---|
| no guide | 46% | 12% | 27% | 45% | 63% |
| $1,000B | 48% | 16% | 35% | 54% | 71% |
| $1,100B | 47% | 12% | 27% | 46% | 64% |
| $1,200B | 45% | 8% | 22% | 39% | 57% |
| $1,300B | 41% | 7% | 20% | 37% | 55% |
