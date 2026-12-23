#!/usr/bin/env bash
# organize-named-pdfs.sh
# Run from the directory that contains your folder of named PDFs.
# Normalizes names into slugs and copies them into the pipeline.

set -euo pipefail

SRC="${1:-.}"                          # folder with the named PDFs
DEST_RAW="02-raw-slash-sheets"
DEST_ORG="05-slash-sheets-organized"

mkdir -p "$DEST_RAW" "$DEST_ORG"

slugify() {
  # lowercase, replace non-alnum with -, collapse dashes, trim
  echo "$1" \
    | tr '[:upper:]' '[:lower:]' \
    | sed -E 's/[^a-z0-9]+/-/g; s/^-+|-+$//g; s/-+/-/g'
}

find "$SRC" -type f -iname '*.pdf' -print0 | while IFS= read -r -d '' f; do
  base=$(basename "$f" .pdf)
  # skip pure numbered files if you want only the named ones
  if [[ "$base" =~ ^11589-[0-9]+$ ]]; then
    continue
  fi
  slug=$(slugify "$base")
  dest="$DEST_RAW/${slug}.pdf"
  # avoid overwriting; append a counter if collision
  if [[ -e "$dest" ]]; then
    n=2
    while [[ -e "$DEST_RAW/${slug}-${n}.pdf" ]]; do
      ((n++))
    done
    dest="$DEST_RAW/${slug}-${n}.pdf"
  fi
  cp -n "$f" "$dest"
  echo "$(basename "$dest")  ←  $(basename "$f")"
done

# Build lookup of the resulting slugs
python3 - << 'PY'
import json, glob, os
files = sorted(glob.glob("02-raw-slash-sheets/*.pdf"))
lookup = {
    "source": "named PDFs",
    "count": len(files),
    "files": [os.path.basename(f) for f in files]
}
with open("05-slash-sheets-organized/lookup-named.json", "w") as out:
    json.dump(lookup, out, indent=2)
print(f"\n{len(files)} named PDFs organized")
print("Lookup: 05-slash-sheets-organized/lookup-named.json")
PY

zip -r named-slash-sheets.zip 02-raw-slash-sheets 05-slash-sheets-organized
echo "Created named-slash-sheets.zip"