# On-time check (WP117)

The gap model, the reconciliation and the site scripts (ledger, back-test, on-time rates), run again in a copy of this folder for the model's own seed and links, the 10 seeds of the seed check and the 12 link settings of the link check. Written by rebuild/ontime_check.py; every value is in rebuild/out/ontime_check.json.

- The run with our seed and links gives the stored outputs: gap results yes; reconciliation yes; ledger yes; back-test yes; on-time rates yes.
- The runs give the numbers of the seed and link checks' records: yes.
- Runs that failed: 0. Runs that changed a file other than their outputs: 0.
- Cells of the call table that show the same text in every run: 0 of 6.
- Largest move, on-time power, seed: 0.09 GW (high case, 2028; seed).
- Largest move, on-time power, links: 0.24 GW (high case, 2028; grid-onsite).
- Largest move, on-time odds, seed: 0.20 points (back-test, 2027; seed).
- Largest move, on-time odds, links: 5.70 points (mid case, 2027; held).
- Largest move, simple break-even, seed: 0.11 GW (simple, 2028; seed).
- Largest move, simple break-even, links: 0.12 GW (simple, 2028; chip-power).
- On-time odds whose whole percent changes: 4 (mid case, 2027; back-test, 2027; mid case, 2028; back-test, 2028). Odds on the same side of one half in every run: yes.
- The model's median total less the sum of the medians of its grid and on-site lines: -0.2 to 0.1 GW in 2027 (not zero in 5 runs) and -0.2 to 0.3 GW in 2028 (not zero in 20 runs). Grade 4 of the ledger takes it.

## Cells of the call table

| Row | Year | Ours | Shown in the runs (count) |
|---|---|---|---|
| Power switched on at on-time base rates (low-high case; back-test) | 2027 | 21.1 (17.6-23.7; 19.6) | 21.1 (17.6-23.7; 19.6) x21; 21.1 (17.6-23.8; 19.6) x1; 21.0 (17.5-23.6; 19.55) x1 |
| Chips are the limit at on-time base rates (back-test), reconciled chip mix | 2027 | 15% (8%) | 15% (8%) x13; 17% (10.5%) x1; 16% (9%) x1; 14% (7%) x1; 13.5% (7%) x1; 11% (5%) x1; 14% (7.5%) x1; 16.5% (10%) x1; 19% (12%) x1; 12% (6%) x1; 9% (4%) x1 |
| Break-even power switched on: simple; chips the limit in half of runs | 2027 | 25.1; 25.9 | 25.1; 25.9 x16; 25.0; 25.9 x7 |
| Power switched on at on-time base rates (low-high case; back-test) | 2028 | 34.0 (28.5-36.7; 33.2) | 34.0 (28.5-36.7; 33.2) x16; 34.0 (28.5-36.6; 33.15) x2; 33.9 (28.5-36.6; 33.1) x2; 33.9 (28.5-36.5; 33.1) x1; 34.1 (28.6-36.8; 33.3) x1; 33.8 (28.4-36.4; 33.0) x1 |
| Chips are the limit at on-time base rates (back-test), reconciled chip mix | 2028 | 70% (68%) | 70% (68%) x13; 68.5% (67%) x1; 69% (67%) x1; 71% (69%) x1; 69.5% (67.5%) x1; 73% (71%) x1; 71% (68.5%) x1; 68% (66.5%) x1; 67% (65%) x1; 71.5% (69%) x1; 73.5% (71%) x1 |
| Break-even power switched on: simple; chips the limit in half of runs | 2028 | 26.8; 27.9 | 26.8; 27.9 x12; 26.9; 27.9 x10; 26.9; 28.0 x1 |

## Every number

A move is in points for a share and in GW for a GW number; "read" says whether it is of the raw value or of the stored value.

| Row | Number | Year | Ours | Shown in the runs (count) | Read | Largest move: seed | Largest move: chip-power | Largest move: year | Largest move: grid-onsite | Largest move: held |
|---|---|---|---|---|---|---|---|---|---|---|
| on-time power | mid case | 2027 | 21.1 | 21.1 x22; 21.0 x1 | stored | 0.03 | 0.03 | 0.00 | 0.07 | 0.00 |
| on-time power | low case | 2027 | 17.6 | 17.6 x22; 17.5 x1 | stored | 0.02 | 0.02 | 0.00 | 0.04 | 0.00 |
| on-time power | high case | 2027 | 23.7 | 23.7 x21; 23.8 x1; 23.6 x1 | stored | 0.05 | 0.05 | 0.00 | 0.10 | 0.00 |
| on-time power | back-test | 2027 | 19.6 | 19.6 x22; 19.55 x1 | stored | 0.03 | 0.03 | 0.00 | 0.06 | 0.00 |
| on-time odds | mid case | 2027 | 15% | 15% x13; 14% x2; 17% x1; 16% x1; 13.5% x1; 11% x1; 16.5% x1; 19% x1; 12% x1; 9% x1 | stored | 0.10 | 2.50 | 0.20 | 4.00 | 5.70 |
| on-time odds | back-test | 2027 | 8% | 8% x13; 7% x2; 10.5% x1; 9% x1; 5% x1; 7.5% x1; 10% x1; 12% x1; 6% x1; 4% x1 | stored | 0.20 | 2.30 | 0.20 | 3.50 | 4.40 |
| break-even | simple | 2027 | 25.1 | 25.1 x16; 25.0 x7 | raw | 0.10 | 0.11 | 0.11 | 0.11 | 0.00 |
| break-even | chips the limit in half of runs | 2027 | 25.9 | 25.9 x23 | stored | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 |
| on-time power | mid case | 2028 | 34.0 | 34.0 x18; 33.9 x3; 34.1 x1; 33.8 x1 | stored | 0.08 | 0.11 | 0.00 | 0.19 | 0.00 |
| on-time power | low case | 2028 | 28.5 | 28.5 x21; 28.6 x1; 28.4 x1 | stored | 0.06 | 0.08 | 0.00 | 0.13 | 0.00 |
| on-time power | high case | 2028 | 36.7 | 36.7 x16; 36.6 x4; 36.5 x1; 36.8 x1; 36.4 x1 | stored | 0.09 | 0.14 | 0.00 | 0.24 | 0.00 |
| on-time power | back-test | 2028 | 33.2 | 33.2 x16; 33.1 x3; 33.15 x2; 33.3 x1; 33.0 x1 | stored | 0.07 | 0.10 | 0.00 | 0.18 | 0.00 |
| on-time odds | mid case | 2028 | 70% | 70% x13; 71% x2; 68.5% x1; 69% x1; 69.5% x1; 73% x1; 68% x1; 67% x1; 71.5% x1; 73.5% x1 | stored | 0.10 | 1.40 | 0.80 | 3.10 | 3.60 |
| on-time odds | back-test | 2028 | 68% | 68% x13; 67% x2; 69% x2; 71% x2; 67.5% x1; 68.5% x1; 66.5% x1; 65% x1 | stored | 0.20 | 1.30 | 0.80 | 2.90 | 3.30 |
| break-even | simple | 2028 | 26.8 | 26.8 x12; 26.9 x11 | raw | 0.11 | 0.12 | 0.11 | 0.11 | 0.11 |
| break-even | chips the limit in half of runs | 2028 | 27.9 | 27.9 x22; 28.0 x1 | stored | 0.00 | 0.10 | 0.00 | 0.00 | 0.00 |

## Runs

The last column is the model's median total less the sum of the medians of its grid and on-site lines; grade 4 of the ledger takes it.

| Run | What | Seconds | Power cut k (mid, 2027 and 2028) | Total less its two lines, GW (2027, 2028) |
|---|---|---|---|---|
| own | the model's own seed (20261208) and links | 175.6 | 0.732, 0.8546 | 0.0, 0.1 |
| seed_20270101 | seed 20270101 | 198.3 | 0.732, 0.8546 | 0.0, 0.1 |
| seed_20270102 | seed 20270102 | 207.2 | 0.732, 0.8556 | 0.0, 0.1 |
| seed_20270103 | seed 20270103 | 382.2 | 0.732, 0.8546 | 0.0, 0.1 |
| seed_20270104 | seed 20270104 | 383.4 | 0.7334, 0.8547 | -0.1, 0.0 |
| seed_20270105 | seed 20270105 | 386.6 | 0.732, 0.8546 | 0.0, 0.1 |
| seed_20270106 | seed 20270106 | 383.7 | 0.732, 0.8546 | 0.0, 0.1 |
| seed_20270107 | seed 20270107 | 389.1 | 0.732, 0.8546 | 0.0, 0.1 |
| seed_20270108 | seed 20270108 | 390.0 | 0.732, 0.8546 | 0.0, 0.1 |
| seed_20270109 | seed 20270109 | 384.7 | 0.732, 0.8546 | 0.0, 0.1 |
| seed_20270110 | seed 20270110 | 382.1 | 0.732, 0.8546 | 0.0, 0.1 |
| cp_0 | chip-power link 0 | 402.3 | 0.732, 0.8546 | 0.0, 0.1 |
| cp_0.15 | chip-power link 0.15 | 399.5 | 0.732, 0.8546 | 0.0, 0.1 |
| cp_0.5 | chip-power link 0.5 | 370.4 | 0.732, 0.8558 | 0.0, 0.0 |
| cp_0.7 | chip-power link 0.7 | 367.7 | 0.7334, 0.856 | -0.1, -0.1 |
| year_0.5 | year-to-year link 0.5 | 367.6 | 0.732, 0.8546 | 0.0, 0.1 |
| year_0.9 | year-to-year link 0.9 | 367.2 | 0.732, 0.8546 | 0.0, 0.1 |
| go_-0.3 | grid-on-site link -0.3 | 367.9 | 0.7307, 0.8532 | 0.1, 0.3 |
| go_0 | grid-on-site link 0 | 368.3 | 0.732, 0.8546 | 0.0, 0.1 |
| go_0.3 | grid-on-site link 0.3 | 347.2 | 0.7334, 0.8547 | -0.1, 0.0 |
| go_0.6 | grid-on-site link 0.6 | 346.9 | 0.7347, 0.8561 | -0.2, -0.2 |
| held_0.5 | chip-power link 0.5, grid-on-site link held at 0.09 | 391.9 | 0.732, 0.8546 | 0.0, 0.1 |
| held_0.7 | chip-power link 0.7, grid-on-site link held at 0.09 | 392.0 | 0.732, 0.8546 | 0.0, 0.1 |
