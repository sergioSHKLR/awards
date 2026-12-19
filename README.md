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

## Intentions

- Prefer recipes over static SVGs. Slash sheets provide stripe counts, widths,
  and cable numbers; Wikimedia SVGs are secondary visual references.
- Use Haskins 2024 as the preferred visual check for geometry and color.
- Keep the pipeline sequential and the QC page as the gate before work is
  treated as finished.
- Keep print output vector-first (SVG/PDF). Fabric texture can be toggled for
  print and screen.
- Model irregular rhythms, frames, and devices explicitly.

## SVG Template

Generated ribbons use a fixed 1024 × 280 canvas with square corners and three
independently toggleable layers: recipe stripes, faux fabric texture, and an
outline with optional devices. This is the ribbon-bar template; medal-blank
geometry is separate future work.

## QC Gate

The root `index.html` is the source-driven QC page and GitHub Pages landing
page. It preserves fixed U.S. precedence and shows generated ribbon previews,
source-document evidence, and visual references.

The desired visual QC uses the Haskins 2024 guide as the preferred reference
and Wikimedia as secondary evidence. At present, Haskins per-award images are
not yet mapped in the page; those cells are placeholders, not visual evidence.
Wikimedia filenames are mapped for 101 of the 122 precedence rows, and external
previews may not load. Do not approve geometry or color without a usable
comparison. Generated previews use provisional colors and normalized stripe
widths, not print dimensions.

The QC page reviews the document-keyed source registry and extracted PDF recipe
drafts. Serve the repository over HTTP to load local JSON files:

```sh
python3 -m http.server 8000
```

Open `http://localhost:8000/`. Ratings and pattern tags are stored in the
browser; use **Export QC** to back up or transfer them.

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

- Map individual Haskins ribbon references to their source awards.
- Validate the supplemental foreign-award candidates.
- Build medal suspension drapes from verified ribbon recipes and medal blanks.
- Fold the finished ribbon set and builder into the memorial / Shadowbox repo.
