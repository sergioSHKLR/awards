# Awards

Pipeline for turning MIL-DTL-11589 slash sheets and source SVGs into a coherent ribbon set for a rack builder.

## Order of Work

1. **01-raw-svgs** — drop source SVGs here, unedited.
2. **02-raw-slash-sheets** — drop the original PDF slash sheets here.
3. **03-classify** — identify pattern category (horizontal, vertical, diagonal, irregular, framed, devices).
4. **04-normalized-svgs** — SVGs forced to the common 1024×280 template.
5. **05-slash-sheets-organized** — PDFs renamed and sorted by 11589 number.
6. **06-recipes-draft** — first-pass stripe recipes extracted from the sheets.
7. **07-recipes-validated** — recipes checked against Haskins and Wikimedia.
8. **08-cookbook** — final locked recipes.
9. **09-palette** — cable number to hex mapping.
10. **10-final-ribbons** — generated SVGs ready for the builder.
11. **11-awards-data** — precedence, names, abbreviations, branch, doc numbers.
12. **12-ribbon-rack-builder** — the web UI that consumes the above.

Each folder has its own README with the how-to for that step.

## Visual Reference

Haskins 2024 Illustrated Guide is the preferred check for geometry and color.
