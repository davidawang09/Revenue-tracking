# Die-level build of the logic-wafer step (WP133)

One 300 mm wafer, step by step. Low = largest die, most defects, worst packaging yield.

| Step | Blackwell (4 nm) | Main 2027 GPU (3 nm) |
|---|---|---|
| Die area, mm2 | 814-850 [Fs] | 814-850 [E] |
| Gross dies per wafer (formula) | 61.9 (60.3-63.5) | 61.9 (60.3-63.5) |
| Gross dies per wafer (grid count, check) | 64 (64-66) | 64 (64-66) |
| Dies per package | 2 [F] | 2 [Fs] |
| Packages by die area alone | 30.9 | 30.9 |
| Fab yield (Murphy) [E] | 0.575 (0.454-0.675) | 0.461 (0.319-0.581) |
| Good dies per wafer | 35.5 (27.4-42.8) | 28.5 (19.3-36.9) |
| Packages after fab yield | 17.8 (13.7-21.4) | 14.3 (9.6-18.4) |
| Packaging and test yield [E] | 0.93 (0.85-0.97) | 0.93 (0.85-0.97) |
| Physical packages per wafer | 16.5 (11.6-20.8) | 13.3 (8.2-17.9) |
| Packages per wafer in the model | 8.0 (7.0-9.5) | 6.4 (5.5-7.5) |
| Model over physical (modes) | 0.48 | 0.48 |

## What a tracker counted per wafer bought (Nvidia, 4 nm, wafers of 2025)

Wafers: 535k [Fs; a February 2025 projection]. Physical good dies per wafer: 33.0.

| Lag, months | Dies counted, M | Dies per wafer | Package equivalents per wafer | Share of gross dies | Share of physical | Share of the gap closed by timing |
|---|---|---|---|---|---|---|
| 0 | 7.7 | 14.4 | 7.2 | 0.233 | 0.44 | 0.0 |
| 3 | 8.64 | 16.1 | 8.1 | 0.261 | 0.49 | 0.09 |
| 4 | 9.12 | 17.0 | 8.5 | 0.276 | 0.52 | 0.14 |
| 6 | 10.08 | 18.8 | 9.4 | 0.305 | 0.57 | 0.24 |
| 8 | 10.93 | 20.4 | 10.2 | 0.33 | 0.62 | 0.32 |

B200 alone: 1.719M counted in 2025 on 220k wafers = 7.8 packages per wafer (the basis of the model's 8.0).

## Reading

- By die area alone one wafer holds about 31 Blackwell packages (62 gross dies, two per package).
- After fab yield and packaging yield the physical figure is 16.5 packages (11.6 to 20.8).
- The tracker counted 7.2 package equivalents per wafer bought in 2025; with a lag of 4 months, 8.5.
- Timing closes 14% of the gap at a 4-month lag and 32% at 8 months. The rest is not explained by public data: real losses, chips not counted, dies held in stock, or a wafer count that was a projection.
