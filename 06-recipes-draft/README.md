# 06-recipes-draft

Extract ordered recipe rows from the source PDFs. The extraction is keyed by
the MIL-DTL-11589 slash-sheet number; filenames are only source references.

After building `05-slash-sheets-organized/source-registry.json`, run:

```sh
python3 06-recipes-draft/extract_pdf_recipe_drafts.py
```

The script writes `pdf-recipe-drafts.json` with size variants (including
streamers), finish, stripe
widths, function, color names, cable numbers, and source page/line evidence.
Stars and other device rows are kept distinct from stripes. Unusual tables
(such as warp-end counts), missing recipe rows, and uncertain parses are marked
for manual review. Every extracted recipe remains pending human QC.

Each record also has a pending, multi-label pattern classification for
`vertical_stripes`, `horizontal_stripes`, `diagonals`, `symmetric`,
`asymmetric`, and `other`. Orientation and symmetry may both apply to a
design, so they are not modeled as mutually exclusive values. This
classification will support later ribbon-to-medal-drape layout.

The earlier `recipes-draft.json` is a filename-keyed snapshot; it is retained
for reference, not used as the new extraction output.
