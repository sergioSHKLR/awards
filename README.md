# Awards

Pipeline that turns MIL-DTL-11589 slash sheets, Wikimedia SVGs, and the Haskins 2024 Illustrated Guide into a coherent, recipe-driven ribbon set for a U.S. military ribbon rack builder. The builder will later fold into the memorial / Shadowbox repo.

Scope: ~125 awards a veteran up to roughly 100 years of age might have. Initially ribbons only; suspension ribbons and medal shapes come later.

## Intentions

- Prefer recipes over static SVGs. One palette of cable-to-hex values plus a stripe array builds every ribbon. Static SVGs from Wikimedia are inconsistent (different authors, different software, different patterns) and are used only as reference.
- Slash sheets are the primary source for stripe counts, widths, and cable numbers. Haskins 2024 is the preferred visual check for geometry and color.
- One sequential pipeline. Each step consumes the output of the previous step. Do not stop mid-process and reinvent the approach.
- The QC page is the gate. Nothing is shown as finished that fails the locked QC requirements (see below).
- Print-ready. Primary output is vector (SVG/PDF) for premium stock. Raster, if needed, is minimum 300 DPI. Fabric texture is decided at print time, not baked as the only representation.
- Allowances are explicit: non-symmetric rhythms (horizontal, diagonal, irregular), frames, E/S devices, and other metal devices (stars, oak leaves, letters) are first-class, not afterthoughts.

## SVG Template

Generated ribbons use a fixed canvas:

- 1024 × 280 with square corners.
- Base layer: solid-color stripes or another pattern from the recipe.
- Middle layer: faux fabric mask with 10 px horizontal bars, 25% black opacity,
  and a cross-hatch at the ends.
- Top layer: customizable outline and optional frames, stars, oak leaves, E/S,
  or other devices.

The outline and fabric mask can be external or baked so print and screen output
can differ. This is the ribbon-bar template; medal-blank geometry is separate
future work.

## Sequential Pipeline

Follow the numbered folders in order; each folder has its own instructions.

1. **01-raw-svgs** — Unedited source SVGs, including Wikimedia references.
2. **02-raw-slash-sheets** — Original MIL-DTL-11589 PDF slash sheets.
3. **03-classify** — Ribbon pattern classification and stable precedence in
   `combined-index.json` (Medal of Honor is #1).
4. **04-normalized-svgs** — Collected SVGs normalized to the common canvas.
5. **05-slash-sheets-organized** — Source registry keyed by slash-sheet number.
6. **06-recipes-draft** — First-pass recipes extracted from source PDFs.
7. **07-recipes-validated** — Recipes checked against visual references.
8. **08-cookbook** — Final locked recipes used for generation.
9. **09-palette** — Cable-to-hex candidates, with unresolved values flagged.
10. **10-final-ribbons** — Generated ribbon SVGs and the QC page.
11. **11-awards-data** — Fixed precedence, names, abbreviations, branches, and
    document numbers.
12. **12-ribbon-rack-builder** — UI consuming the final ribbons and award data.

## QC Gate

The root `index.html` is the source-driven QC page and GitHub Pages landing
page. It preserves fixed U.S. precedence and shows generated ribbon previews,
source-document evidence, and visual references.

The QC page now includes a metadata-only Haskins page index for 124 source
records; the general-specification `/1` is deliberately excluded because the
guide uses `/1` for the U.S. Air Force Commendation Medal. The page reference
follows each row's selected source record, so an unconfirmed source suggestion
also means an unconfirmed Haskins page candidate. Load your copy of the August
2024 PDF in the page to compare it locally; the guide itself is not included in
this repository. These references are not verified until the source mapping
and visual comparison are checked.

Wikimedia filenames are mapped for 99 of the 122 precedence rows; 23 have no
current mapping, and two stale keys do not match a current award abbreviation.
External previews may not load. Do not approve geometry or color without a
usable comparison. Generated previews use provisional colors and normalized
stripe widths, not print dimensions.

The locked QC minimum is 120+ awards, stable precedence numbers, long name,
abbreviation, branch, slash-sheet number, generated recipe preview, a visual
reference, and Geometry/Color GOOD/BAD ratings. Filtering must not change the
precedence number. A Haskins page candidate is not visual evidence until the
correct guide file is loaded and its source-to-award mapping is confirmed.

The QC page reviews the document-keyed source registry and extracted PDF recipe
drafts. Serve the repository over HTTP to load local JSON files:

```sh
python3 -m http.server 8000
```

Open `http://localhost:8000/`. Ratings and pattern tags are stored in the
browser; use **Export QC** to back up or transfer them.

To compare Haskins pages, click **Load Haskins PDF** and choose the August 2024
guide. The PDF is read as a local browser file and is neither uploaded nor
saved by this page. The page index can be regenerated with Poppler's
`pdftotext` and `pdfinfo` tools:

```sh
python3 10-final-ribbons/build_haskins_page_map.py --pdf /path/to/your-guide.pdf
```

## Supplemental Awards and Future Medal Drapes

`supplemental-awards/candidate-registry.json` records user-suggested foreign
and multinational awards for deceased-veteran reconstruction. It is an
unverified research queue, not evidence that a veteran received an award or
that an award was authorized for wear. Keep it separate from the fixed U.S.
MIL-DTL-11589 precedence until names, variants, visual references, and
applicable authorization are verified.

The registry also records medal shapes outside the six supplied blank
templates. Those templates are expected to cover about 95% of cases; preserve
the listed cross/quatrefoil, star, heart/shield, and neck-ribbon exceptions.
A future drape builder should treat medal-blank geometry as separate from the
ribbon recipe and must not exclude an award because its name contains "medal".

## Sources

- MIL-DTL-11589 slash sheets: primary recipe source.
- Haskins 2024 Illustrated Guide: preferred visual reference.
- Wikimedia Commons SVGs: secondary visual reference.

## Future

- Visually verify Haskins page candidates against the source-to-award mappings.
- Fill the 23 missing Wikimedia references and remove the two stale keys.
- Validate the supplemental foreign-award candidates.
- Build medal suspension drapes from verified ribbon recipes and medal blanks.
- Fold the finished ribbon set and builder into the memorial / Shadowbox repo.
