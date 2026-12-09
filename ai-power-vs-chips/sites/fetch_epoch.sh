#!/usr/bin/env bash
# Usage: fetch_epoch.sh <out_dir>
# Downloads Epoch AI's data-center data (CC BY 4.0) with a plain HTTP GET and unzips it into <out_dir>.
set -euo pipefail
out=${1:?usage: fetch_epoch.sh <out_dir>}
mkdir -p "$out"
curl -sSfL --max-time 60 -o "$out/data_centers.zip" https://epoch.ai/data/data_centers/data_centers.zip
unzip -o -q "$out/data_centers.zip" -d "$out"
ls "$out"
