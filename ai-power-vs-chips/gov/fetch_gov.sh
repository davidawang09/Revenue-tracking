#!/usr/bin/env bash
# Usage: fetch_gov.sh <out_dir>
# Downloads the government and grid-operator files behind the doc section
# "Bottom-up from government data". Plain HTTP GET, no browser spoofing.
# Each source goes into its own folder under <out_dir>. Run the parsers with
# python3 -I and pass these paths as arguments (see ../README.md).
#
# Agencies replace these files when they publish a new edition. The outputs in
# gov/out come from the editions listed here, downloaded on 2026-12-09.
# Not fetched: the Georgia PSC site refused automated requests (HTTP 403), so
# Georgia Power figures in inputs/manual_facts.json come from secondary sources.
set -uo pipefail
out=${1:?usage: fetch_gov.sh <out_dir>}

get() {  # get <folder> <file name> <url>
  mkdir -p "$out/$1"
  code=$(curl -sSL --max-time 120 -o "$out/$1/$2" -w '%{http_code}' "$3")
  echo "$code  $1/$2"
}

# EIA-860M: monthly inventory of operating and planned generators (October 2026 edition)
get eia860m oct2026.xlsx https://www.eia.gov/electricity/data/eia860m/xls/october_generator2026.xlsx

# EIA-861M: monthly retail electricity sales by state and sector
get eia861m sales_revenue.xlsx https://www.eia.gov/electricity/data/eia861m/xls/sales_revenue.xlsx

# EIA Short-Term Energy Outlook (December 2026): data workbook and text
get steo STEO_m.xlsx https://www.eia.gov/outlooks/steo/xls/STEO_m.xlsx
get steo steo_text.pdf https://www.eia.gov/outlooks/steo/pdf/steo_text.pdf

# Census C30 construction spending, private, seasonally adjusted (has a data-center column)
get census privsatime.xlsx https://www.census.gov/construction/c30/xls/privsatime.xlsx

# PJM 2026 load forecast: large-load adjustments by zone (Table B-9b) and the utilities' notes
P=https://www.pjm.com/-/media/DotCom/planning/res-adeq/load-forecast
get pjm_zone total-load-adjustments-breakdown.xlsx "$P/total-load-adjustments-breakdown.xlsx"
for z in aep dominion exelon ppl fe dayton pseg; do
  get pjm_zone "$z-documentation.pdf" "$P/$z-documentation.pdf"
done
get pjm_files 2026-load-report-tables.xlsx "$P/2026-load-report-tables.xlsx"
get pjm_files load-forecast-supplement-2026.pdf "$P/load-forecast-supplement-2026.pdf"
get pjm_files 2026-mid-year-update-informational-only.xlsx "$P/2026-mid-year-update-informational-only.xlsx"
get pjm_files 2026-load-adjustment-breakdown-for-capacity-obligations.xlsx "$P/2026-load-adjustment-breakdown-for-capacity-obligations.xlsx"

# MISO 2026 long-term load forecast (workshop summary, 2026-04-13)
get miso ltlf2026.pdf "https://cdn.misoenergy.org/20260413%20LTLF%20Workshop%202026%20Long%20Term%20Load%20Forecast%20Summary_UPDATED750524.pdf"

# ERCOT board papers and the Texas PUC filing on the large-load pause
get ercot_docs 14-Batch-Zero-Update.pdf https://www.ercot.com/files/docs/2026/09/11/14-Batch-Zero-Update.pdf
get ercot_docs 59142_52_1675838.PDF https://interchange.puc.texas.gov/Documents/59142_52_1675838.PDF
get ercot_docs 8-Interconnection-and-Grid-Analysis-Update.pdf https://www.ercot.com/files/docs/2026/05/24/8-Interconnection-and-Grid-Analysis-Update.pdf

# ERCOT outlook for February 2027 (MORA) and planned capacity changes (November 2026)
get ercot_mora MORA_February_2027.pdf https://www.ercot.com/files/docs/2026/11/06/MORA_February_2027.pdf
get ercot_mora MORA_February_2027.xlsx https://www.ercot.com/files/docs/2026/11/06/MORA_February_2027.xlsx
get ercot_mora Capacity-Changes-by-Fuel-Type-Charts_November_2026.xlsx https://www.ercot.com/files/docs/2026/12/07/Capacity-Changes-by-Fuel-Type-Charts_November_2026.xlsx
get ercot_mora Capacity-Changes-by-Fuel-Type-Charts_November_2026_PlannedMonthly.xlsx https://www.ercot.com/files/docs/2026/12/07/Capacity-Changes-by-Fuel-Type-Charts_November_2026_PlannedMonthly.xlsx
