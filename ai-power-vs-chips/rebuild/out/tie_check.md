# Tie check (WP109)

Each python line of the rebuild record, run under rebuild/tie_watch.py. A tie point is a rounding point where a value sat on a half and the result was not half-up. Lines run: 109; failed: 0; skipped: 0. Tie points: 5 (kept on purpose: 1; others outside print() calls: 0).

| Script | Line | Kind | Print | Kept | Count | Example: value, decimals, result, half-up |
|---|---|---|---|---|---|---|
| supply/binding_map/build_binding_map.py | 64 | round | no | yes | 1 | 54.15, 1, 54.1, 54.2 |
| model/gap_model_v4.py | 946 | fstring | yes | no | 7 | 0.435, 2, 0.43, 0.44 |
| supply/accelerators/epoch_units.py | 142 | fstring | yes | no | 1 | 2.65, 1, 2.6, 2.7 |
| supply/credit/build_credit.py | 607 | percent_op | yes | no | 2 | 0.3575, 3, 0.357, 0.358 |
| supply/rent/build_rent.py | 781 | percent_op | yes | no | 2 | 0.3575, 3, 0.357, 0.358 |

Kept on purpose:
- supply/binding_map/build_binding_map.py: d = {"ceiling_p10_p50_p90": [round(c, 1) for c in ceiling]: the chip ceilings are 2-decimal stores of model/results/chip_inputs_v4.json; rounding a store again at a tie follows the store, not the raw value (54.15 is stored for a raw 54.148), so the line keeps Python's round() until it can read raw values (the raw-store check, WP110, lists it)
