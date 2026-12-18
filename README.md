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

All generated ribbons use a fixed canvas:

- 1024 × 280
- Square corners
- Three layers, independently toggleable:
  1. Base: solid color stripes (or other pattern) from the recipe
  2. Middle: faux fabric mask — 10 px tall horizontal bars, 25% opacity black, criss-crossing at the ends
  3. Top: outline (thin black, customizable width) plus devices (frames, stars, oak leaves, E/S, etc.)

The outline and fabric mask can be external or baked; the pipeline supports both so print and screen can differ.

## Sequential Pipeline

Each numbered folder is one step. Do the steps in order. Each folder has its own README with the how-to for that step.

1. **01-raw-svgs** — Drop source SVGs here, unedited. Wikimedia and any other collected SVGs.
2. **02-raw-slash-sheets** — Drop the original MIL-DTL-11589 PDF slash sheets here.
3. **03-classify** — Identify each ribbon's pattern category (horizontal, vertical, diagonal, irregular, framed, devices). Prefer the slash sheet; use the visual when the sheet is ambiguous. Output: classification.json and combined-index.json (stable DOD precedence, Medal of Honor = 1).
4. **04-normalized-svgs** — Force collected SVGs to the common 1024×280 template (outline, square corners, fabric mask layer).
5. **05-slash-sheets-organized** — Rename and sort PDFs by 11589 number. Branch-first naming, title case, "RIBBON" removed. Output: numbered-inventory.json.
6. **06-recipes-draft** — First-pass stripe recipes extracted from the organized slash sheets. Ordered arrays of [width, cable-or-hex].
7. **07-recipes-validated** — Recipes checked against Haskins 2024 and Wikimedia for geometry and color. Judgment calls recorded.
8. **08-cookbook** — Final locked recipes. This is the source of truth for generation.
9. **09-palette** — Cable number to hex mapping. Locked values for known cables; flagged placeholders for the rest. Cross-checked against current Wikimedia choices with a separation delta.
10. **10-final-ribbons** — Generated SVGs from cookbook + palette + template. Ready for the builder and for QC.
11. **11-awards-data** — Precedence, long names, abbreviations, branch, doc numbers, categories. Branch-specific precedence is separate from the stable DOD number.
12. **12-ribbon-rack-builder** — Web UI that consumes the above. Dynamic resize. PDF preferred for print. Future: suspension ribbons and medal shapes (shape only at first, not inner design).

## QC Gate

The root `index.html` is the QC page and the GitHub Pages landing page.

Locked minimum before anything is shown as done:

- 120+ awards
- Fixed DOD precedence number (does not change when filtering by branch or sorting by name)
- Long name
- Abbreviation
- Branch (ALL CAPS)
- Slash sheet doc number (11589/xxx)
- Recipe visual (generated SVG)
- Haskins reference image
- Radio controls for Geometry and Color accuracy (GOOD/BAD)

Branch filter and precedence sorter are required. Numbers stay fixed.

## Sources

- MIL-DTL-11589 slash sheets (primary for recipes)
- Haskins 2024 Illustrated Guide (preferred visual reference)
- Wikimedia Commons SVGs (reference only; inconsistent)

## Future

- Suspension ribbons
- Medal shapes (outer shape first, inner design later)
- Fold the finished ribbon set and builder into the memorial / Shadowbox repo
