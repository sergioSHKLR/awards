# Awards

Shared, recipe-driven military ribbon catalog for the awards chart and memorial / Shadowbox application. This repository maintains award identity, precedence, ribbon recipes, and source references; the memorial app can consume the same data without copying ribbon definitions into its UI.

The chart contains 150 award entries in fixed catalog order and renders ribbons only. Optional artwork beyond ribbons is created for a memorial only when needed.

The current QC preview includes regular and miniature ribbon bars only.
Neck-worn awards and suspension-drape artwork are outside this stage.

Ribbon-bar review was accepted on 2026-12-20.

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
can differ. This is the ribbon-bar template.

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
11. **11-awards-data** — Shared ribbon catalog, award identity, precedence,
    branches, and document numbers.
12. **12-ribbon-rack-builder** — UI consuming the final ribbons and award data.

## QC Gate

The root `index.html` renders the shared 150-entry ribbon catalog (GitHub Pages
landing page) in fixed order with no award filters. The source-driven QC page
lives at `qc.html` and shows generated ribbon previews, source-document
evidence, and visual references.

`11-awards-data/ribbon-catalog.json` is the integration contract for both the
chart and memorial app. Each record has a stable ID and abbreviation, official
name, precedence, category, branch, recipe status, optional ribbon recipe, and
source reference. Source references are unique per record; conflicting source
assignments are recorded in `source_conflicts` and left unlinked pending review.
The memorial should store recipient-specific award choices as references to
catalog IDs instead of duplicating recipe data. There are 149 recipes currently
available; `UNM` remains explicitly pending an authoritative ribbon source and
is shown as a placeholder rather than guessed.

The QC page now includes a metadata-only Haskins page index. Slash sheet `/1`
is the Air and Space Commendation Medal. The general-specification supplement
is kept beside the registry and is not indexed as a ribbon. The page reference
follows each row's selected source record, so an unconfirmed source suggestion
also means an unconfirmed Haskins page candidate. Load your copy of the August
2024 PDF in the page to compare it locally; the guide itself is not included in
this repository. These references are not verified until the source mapping
and visual comparison are checked.

The QC page's Wikimedia filename map covers 120 precedence rows; this is not
coverage for the full 150-entry catalog. The 1998–2001 Coast Guard Medal row
was removed. The current Coast Guard Medal remains `CGM`. The combined Air
Force Overseas row was removed; the short-tour and long-tour files stay on
`AFOSR-ST` and `AFOSR`. `DSSM` uses the Defense Superior Service Medal ribbon;
the distinguished-service file belongs to `DDSM`. Stale keys `CAB` and `CGE`
were removed because they do not match a current award.
External previews may not load. Do not approve geometry or color without a
usable comparison. Generated previews use provisional colors and normalized
stripe widths, not print dimensions.

The QC page remains a separate, filtered audit tool. Its locked minimum is
120+ awards with stable precedence numbers, long name, abbreviation, branch,
slash-sheet number, generated recipe preview, a visual reference, and
Geometry/Color GOOD/BAD ratings. This audit threshold is not the chart size:
the root chart always lists all 150 catalog entries. Filtering in the QC page
must not change an award's precedence number. A Haskins page candidate is not
visual evidence until the correct guide file is loaded and its source-to-award
mapping is confirmed.

The QC page reviews the document-keyed source registry and extracted PDF recipe
drafts. Serve the repository over HTTP to load local JSON files:

```sh
python3 -m http.server 8000
```

Open `http://localhost:8000/`. The bundled review at
`10-final-ribbons/awards-ribbon-qc.json` fills in review fields that are missing
from this browser's saved QC state, once per browser profile; existing values
take precedence. New ratings, source mappings, ribbon classifications, and
local palette candidates are stored in the browser; use **Export QC** to back
them up or transfer them.
Each alternate MIL-STD dropdown lists only PDFs not linked to another award and
shows the live count available for that award. A PDF or reference image cannot
be assigned to multiple awards. Existing duplicate PDF links are reduced to
one by fixed award precedence, with the duplicate called out in the QC notice;
duplicate local image files are rejected.

For automatic local loading, put your guide at
`10-final-ribbons/haskins-local/guide.pdf`, generated Haskins crops in
`10-final-ribbons/haskins-local-crops/`, and missing reference images in
`10-final-ribbons/missing-ribbon-images/`. Serve the repository with the local
HTTP server described above; the QC page discovers files in those folders at
startup. The guide, crops, and missing images are git-ignored and stay on your
machine. Automatic folder discovery requires a server that provides directory
indexes; if it is unavailable, the page keeps the manual **Load Haskins PDF**,
**Load Haskins crops**, and **Load missing ribbon images** controls as fallback.

Name local PNG, JPEG, or WebP images with exact award abbreviations (for
example `MOH.png`). They provide local-only references for unmapped or
unavailable Wikimedia images and are neither uploaded nor persisted; load
them again in a later browser session. In Cable palette, the color picker
records a local review candidate and updates previews without changing the
source palette JSON.

To compare Haskins pages, place the August 2024 guide in the local path above,
or click **Load Haskins PDF** and choose it manually. The PDF is read by the
browser and is neither uploaded nor saved by this page. The page index can be regenerated with Poppler's
`pdftotext` and `pdfinfo` tools:

```sh
python3 10-final-ribbons/build_haskins_page_map.py --pdf /path/to/your-guide.pdf
```

With permission for local-only reproduction, generate full-size ribbon crops
from the guide. The QC page loads them automatically from the output folder;
you can also select the folder manually with **Load Haskins crops**:

```sh
python3 10-final-ribbons/build_haskins_local_crops.py --pdf /path/to/your-guide.pdf
```

The generated `10-final-ribbons/haskins-local-crops/` directory is git-ignored;
do not commit or redistribute its images. The crops show regular/full-size
ribbon bars only, not neck ribbons or suspension drapes.

## Supplemental Awards and Memorial Integration

`supplemental-awards/candidate-registry.json` records user-suggested foreign
and multinational awards for deceased-veteran reconstruction. It is an
unverified research queue, not evidence that a veteran received an award or
that an award was authorized for wear. Phase 3 adds ten such rows to the
catalog; their placement and source status remain explicitly unverified.

The memorial app should use `ribbon-catalog.json` as the shared source of
global ribbon data. Recipient-specific selection, display arrangement, and
optional custom artwork remain memorial-owned data. Create non-ribbon artwork
only when a memorial needs it; do not make it a prerequisite for showing a
ribbon.

## Sources

- MIL-DTL-11589 slash sheets, from Defense Logistics Agency ASSIST: primary recipe source.
- Haskins 2024 Illustrated Guide: preferred visual reference.
- Wikimedia Commons SVGs: secondary visual reference.

## Acknowledgments

Wikimedia Commons, the Haskins 2024 Illustrated Guide, and the Defense Logistics Agency supplied the drawings, the visual check, and the specification sheets this pipeline is built from. The guide and the slash-sheet PDFs stay out of the repository.

CoPilot, Grok, and Gemini assisted with the pipeline, the recipe extraction, the palette, and the QC pages.

## Future

- Ribbon-bar review accepted 2026-12-20.
- Visually verify Haskins page candidates against the source-to-award mappings.
- Validate the supplemental foreign-award candidates.
- Integrate the shared catalog into the memorial app by stable award ID.
- Review the pending `UNM` ribbon against an authoritative source.
