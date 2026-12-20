# 06-recipes-draft

Extract ordered recipe rows from the source PDFs. The extraction is keyed by
the MIL-DTL-11589 slash-sheet number; filenames are only source references.

After building `05-slash-sheets-organized/source-registry.json`, run:

```sh
python3 06-recipes-draft/extract_pdf_recipe_drafts.py
```

The script writes `pdf-recipe-drafts.json`. Each recipe starts with `branches`
before the stripe rows. The codes are `usa`, `usar`, `arng`, `usn`, `usnr`,
`usaf`, `usafr`, `ussf`, `usmc`, `usmcr`, `uscg`, `uscgr`, `dod`, and `all`.
They come from the sheet title, including a wrapped second line. Reserve and
combined-service phrases win over the shorter service name. Army Reserve
Components covers both `usar` and `arng`. Department of the Air Force covers
both `usaf` and `ussf`. `dod` is used when the title says Joint or Department
of Defense. `all` means the title names no service. The sentence that approves
the sheet for every Department of Defense agency is boilerplate and is ignored.
When the sheet title names no service, the general-specification index is used
if that index names one. The rest of the record has size variants (including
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
