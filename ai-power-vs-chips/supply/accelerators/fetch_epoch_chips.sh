#!/usr/bin/env bash
# Usage: fetch_epoch_chips.sh <out_dir>
# Downloads Epoch AI's "Data on AI chip sales" (CC BY 4.0, https://epoch.ai/data/ai-chip-sales)
# with a plain HTTP GET and unzips it into <out_dir>. epoch_units.py reads timelines_by_chip.csv and chip_types.csv.
set -euo pipefail
out=${1:?usage: fetch_epoch_chips.sh <out_dir>}
mkdir -p "$out"
curl -sSfL --max-time 60 -o "$out/ai_chip_sales.zip" https://epoch.ai/data/ai_chip_sales.zip
unzip -o -q "$out/ai_chip_sales.zip" -d "$out"
ls "$out"
