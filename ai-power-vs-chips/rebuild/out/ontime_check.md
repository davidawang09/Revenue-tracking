# On-time check (WP117)

The gap model, the reconciliation and the site scripts (ledger, back-test, on-time rates), run again in a copy of this folder for the model's own seed and links, the 10 seeds of the seed check and the 12 link settings of the link check. Written by rebuild/ontime_check.py; every value is in rebuild/out/ontime_check.json.

- The run with our seed and links gives the stored outputs: gap results yes; reconciliation yes; ledger yes; back-test yes; on-time rates yes.
- The runs give the numbers of the seed and link checks' records: yes.
- Runs that failed: 0. Runs that changed a file other than their outputs: 0.
- Cells of the call table that show the same text in every run: 0 of 6.
- Largest move, on-time power, seed: 0.09 GW (high case, 2028; seed).
- Largest move, on-time power, links: 0.24 GW (high case, 2028; grid-onsite).
- Largest move, on-time odds, seed: 0.20 points (mid case, 2027; seed).
- Largest move, on-time odds, links: 5.80 points (mid case, 2027; held).
- Largest move, simple break-even, seed: 0.11 GW (simple, 2028; seed).
- Largest move, simple break-even, links: 0.12 GW (simple, 2028; chip-power).
- On-time odds whose whole percent changes: 4 (mid case, 2027; back-test, 2027; mid case, 2028; back-test, 2028). Odds on the same side of one half in every run: yes.
- The model's median total less the sum of the medians of its grid and on-site lines: -0.2 to 0.1 GW in 2027 (not zero in 5 runs) and -0.2 to 0.3 GW in 2028 (not zero in 20 runs). Grade 4 of the ledger takes it.

## Cells of the call table

| Row | Year | Ours | Shown in the runs (count) |
|---|---|---|---|
| Power switched on at on-time base rates (low-high case; back-test) | 2027 | 21.2 (17.7-23.8; 19.7) | 21.2 (17.7-23.8; 19.7) x18; 21.1 (17.6-23.8; 19.6) x3; 21.2 (17.7-23.9; 19.7) x1; 21.1 (17.6-23.7; 19.6) x1 |
| Chips are the limit at on-time base rates (back-test), reconciled chip mix | 2027 | 15% (8%) | 15% (8%) x11; 15% (8.5%) x2; 18% (11%) x1; 16% (9%) x1; 14% (7.5%) x1; 14% (7%) x1; 11% (5%) x1; 14% (8%) x1; 17% (10%) x1; 19% (12%) x1; 13% (6%) x1; 9% (4%) x1 |
| Break-even power switched on: simple; chips the limit in half of runs | 2027 | 25.1; 25.9 | 25.1; 25.9 x16; 25.0; 25.9 x7 |
| Power switched on at on-time base rates (low-high case; back-test) | 2028 | 34.0 (28.5-36.6; 33.1) | 34.0 (28.5-36.6; 33.1) x16; 33.9 (28.5-36.5; 33.1) x2; 33.9 (28.4-36.5; 33.1) x2; 33.8 (28.4-36.4; 33.0) x1; 34.1 (28.6-36.7; 33.2) x1; 33.8 (28.4-36.3; 33.0) x1 |
| Chips are the limit at on-time base rates (back-test), reconciled chip mix | 2028 | 70% (68%) | 70% (68%) x9; 69.5% (67.5%) x5; 68% (66%) x2; 69% (67%) x2; 73% (71%) x2; 70.5% (68.5%) x1; 66.5% (65%) x1; 71% (69%) x1 |
| Break-even power switched on: simple; chips the limit in half of runs | 2028 | 26.8; 27.9 | 26.8; 27.9 x12; 26.9; 27.9 x10; 26.9; 28.0 x1 |

## Every number

A move is in points for a share and in GW for a GW number; "read" says whether it is of the raw value or of the stored value.

| Row | Number | Year | Ours | Shown in the runs (count) | Read | Largest move: seed | Largest move: chip-power | Largest move: year | Largest move: grid-onsite | Largest move: held |
|---|---|---|---|---|---|---|---|---|---|---|
| on-time power | mid case | 2027 | 21.2 | 21.2 x19; 21.1 x4 | stored | 0.03 | 0.03 | 0.00 | 0.07 | 0.00 |
| on-time power | low case | 2027 | 17.7 | 17.7 x19; 17.6 x4 | stored | 0.02 | 0.02 | 0.00 | 0.04 | 0.00 |
| on-time power | high case | 2027 | 23.8 | 23.8 x21; 23.9 x1; 23.7 x1 | stored | 0.05 | 0.05 | 0.00 | 0.10 | 0.00 |
| on-time power | back-test | 2027 | 19.7 | 19.7 x19; 19.6 x4 | stored | 0.03 | 0.03 | 0.00 | 0.05 | 0.00 |
| on-time odds | mid case | 2027 | 15% | 15% x13; 14% x3; 18% x1; 16% x1; 11% x1; 17% x1; 19% x1; 13% x1; 9% x1 | stored | 0.20 | 2.50 | 0.20 | 4.00 | 5.80 |
| on-time odds | back-test | 2027 | 8% | 8% x12; 8.5% x2; 11% x1; 9% x1; 7.5% x1; 7% x1; 5% x1; 10% x1; 12% x1; 6% x1; 4% x1 | stored | 0.10 | 2.30 | 0.20 | 3.60 | 4.50 |
| break-even | simple | 2027 | 25.1 | 25.1 x16; 25.0 x7 | raw | 0.10 | 0.11 | 0.11 | 0.11 | 0.00 |
| break-even | chips the limit in half of runs | 2027 | 25.9 | 25.9 x23 | stored | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 |
| on-time power | mid case | 2028 | 34.0 | 34.0 x16; 33.9 x4; 33.8 x2; 34.1 x1 | stored | 0.08 | 0.12 | 0.00 | 0.20 | 0.00 |
| on-time power | low case | 2028 | 28.5 | 28.5 x18; 28.4 x4; 28.6 x1 | stored | 0.06 | 0.08 | 0.00 | 0.13 | 0.00 |
| on-time power | high case | 2028 | 36.6 | 36.6 x16; 36.5 x4; 36.4 x1; 36.7 x1; 36.3 x1 | stored | 0.09 | 0.14 | 0.00 | 0.24 | 0.00 |
| on-time power | back-test | 2028 | 33.1 | 33.1 x20; 33.0 x2; 33.2 x1 | stored | 0.08 | 0.11 | 0.00 | 0.18 | 0.00 |
| on-time odds | mid case | 2028 | 70% | 70% x9; 69.5% x5; 68% x2; 69% x2; 73% x2; 70.5% x1; 66.5% x1; 71% x1 | stored | 0.10 | 1.30 | 0.90 | 3.20 | 3.60 |
| on-time odds | back-test | 2028 | 68% | 68% x9; 67.5% x5; 66% x2; 67% x2; 71% x2; 68.5% x1; 65% x1; 69% x1 | stored | 0.10 | 1.20 | 0.90 | 3.00 | 3.40 |
| break-even | simple | 2028 | 26.8 | 26.8 x12; 26.9 x11 | raw | 0.11 | 0.12 | 0.11 | 0.11 | 0.11 |
| break-even | chips the limit in half of runs | 2028 | 27.9 | 27.9 x22; 28.0 x1 | stored | 0.00 | 0.10 | 0.00 | 0.00 | 0.00 |

## Runs

The last column is the model's median total less the sum of the medians of its grid and on-site lines; grade 4 of the ledger takes it.

| Run | What | Seconds | Power cut k (mid, 2027 and 2028) | Total less its two lines, GW (2027, 2028) |
|---|---|---|---|---|
| own | the model's own seed (20261208) and links | 127.8 | 0.7348, 0.8532 | 0.0, 0.1 |
| seed_20270101 | seed 20270101 | 132.5 | 0.7348, 0.8532 | 0.0, 0.1 |
| seed_20270102 | seed 20270102 | 127.2 | 0.7348, 0.8542 | 0.0, 0.1 |
| seed_20270103 | seed 20270103 | 131.9 | 0.7348, 0.8532 | 0.0, 0.1 |
| seed_20270104 | seed 20270104 | 128.3 | 0.7361, 0.8533 | -0.1, 0.0 |
| seed_20270105 | seed 20270105 | 121.3 | 0.7348, 0.8532 | 0.0, 0.1 |
| seed_20270106 | seed 20270106 | 128.9 | 0.7348, 0.8532 | 0.0, 0.1 |
| seed_20270107 | seed 20270107 | 126.7 | 0.7348, 0.8532 | 0.0, 0.1 |
| seed_20270108 | seed 20270108 | 129.7 | 0.7348, 0.8532 | 0.0, 0.1 |
| seed_20270109 | seed 20270109 | 129.2 | 0.7348, 0.8532 | 0.0, 0.1 |
| seed_20270110 | seed 20270110 | 127.0 | 0.7348, 0.8532 | 0.0, 0.1 |
| cp_0 | chip-power link 0 | 130.1 | 0.7348, 0.8532 | 0.0, 0.1 |
| cp_0.15 | chip-power link 0.15 | 125.4 | 0.7348, 0.8532 | 0.0, 0.1 |
| cp_0.5 | chip-power link 0.5 | 129.4 | 0.7348, 0.8544 | 0.0, 0.0 |
| cp_0.7 | chip-power link 0.7 | 128.1 | 0.7361, 0.8546 | -0.1, -0.1 |
| year_0.5 | year-to-year link 0.5 | 132.3 | 0.7348, 0.8532 | 0.0, 0.1 |
| year_0.9 | year-to-year link 0.9 | 128.7 | 0.7348, 0.8532 | 0.0, 0.1 |
| go_-0.3 | grid-on-site link -0.3 | 119.9 | 0.7335, 0.8518 | 0.1, 0.3 |
| go_0 | grid-on-site link 0 | 122.6 | 0.7348, 0.8532 | 0.0, 0.1 |
| go_0.3 | grid-on-site link 0.3 | 128.9 | 0.7361, 0.8533 | -0.1, 0.0 |
| go_0.6 | grid-on-site link 0.6 | 129.9 | 0.7375, 0.8547 | -0.2, -0.2 |
| held_0.5 | chip-power link 0.5, grid-on-site link held at 0.09 | 126.2 | 0.7348, 0.8532 | 0.0, 0.1 |
| held_0.7 | chip-power link 0.7, grid-on-site link held at 0.09 | 130.3 | 0.7348, 0.8532 | 0.0, 0.1 |
