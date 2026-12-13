#!/usr/bin/env bash
# Usage: fetch_ws19.sh <list.tsv> <out_dir>
# Each line of list.tsv: name<TAB>url. Plain HTTP GET (no browser spoofing, no
# personal details). Each file goes into its own new folder <out_dir>/<name>/
# as file.bin, with file.txt from pdftotext (PDF) or a tag strip (HTML).
# Run any parser on these files with python3 -I and pass paths as arguments.
set -uo pipefail
list=${1:?usage: fetch_ws19.sh <list.tsv> <out_dir>}
out=${2:?usage: fetch_ws19.sh <list.tsv> <out_dir>}
while IFS=$'\t' read -r name url; do
  [ -z "${name:-}" ] && continue
  case "$name" in \#*) continue ;; esac
  d="$out/$name"; mkdir -p "$d"
  code=$(curl -sSL --max-time 120 -o "$d/file.bin" -w '%{http_code} %{content_type} %{size_download}' "$url" 2>"$d/err.txt")
  echo "$url" > "$d/url.txt"
  if [[ "$code" == 200* ]]; then
    if head -c 5 "$d/file.bin" | grep -q '%PDF'; then
      pdftotext -layout "$d/file.bin" "$d/file.txt" 2>/dev/null
    else
      sed -e 's/<script[^>]*>.*<\/script>//g' -e 's/<[^>]*>/ /g' "$d/file.bin" | tr -s ' \t' | grep -v '^\s*$' > "$d/file.txt"
    fi
    echo "$name  $code  words=$(wc -w < "$d/file.txt")"
  else
    echo "$name  $code  FAILED $(tail -c 200 "$d/err.txt")"
  fi
done < "$list"
