# Ribbon QC Guide

This document is the gate. Do not present a QC page, ribbon batch, or related artifact unless it passes every item below.

## Precedence
- Source of truth: the original awards page order stored in `03-classify/combined-index.json`.
- Medal of Honor is #1.
- Numbers are fixed. Filtering by branch or sorting by name must not change the # column.

## Required Columns
A QC page must include all of these:
1. # (fixed DOD precedence)
2. Long Name
3. Abbrev
4. Branch
5. Generated (recipe SVG)
6. MIL-STD source confirmation or other-source selector
7. Geometry, Color, and Devices (G/B controls)
8. Haskins reference (open mapped guide page)
9. Ribbon class (A symmetry, B orientation, C framed)

## Required Input Controls
- A: choose Symmetric or Asymmetric with one radio selection.
- B: choose Vertical, Horizontal, Diagonal, or Other with one radio selection.
- C: use the Framed checkbox; unchecked means not framed.
- Confirm the suggested MIL-DTL source with its checkbox, or choose another source in the dropdown.
- The alternate-source dropdown lists only PDFs not linked to another award and displays its current available count.
- Each source PDF and ribbon image may be linked to only one award. Local images are checked by file digest; duplicated assignments must be resolved rather than silently reused.
- G and B QC ratings turn green and red when selected, and can be filtered from the toolbar.
- Symmetry, orientation, frame status, and G/B ratings must each have toolbar filters.
- Local reference images may fill missing Wikimedia previews. Accept PNG, JPEG, and WebP files named with the exact award abbreviation; keep them local and never imply they are Wikimedia files.
- The cable palette provides browser-saved color candidates. Candidate edits update previews and QC export data only; they do not silently change the source palette or mark a color approved.

## Visual References
- Haskins 2024 Illustrated Guide is the preferred visual reference.
- Wikimedia SVGs are secondary.
- Generated recipe SVGs must be shown side-by-side with the reference for geometry and color judgment.
- When local crops are loaded, the Haskins cell shows the full-size ribbon crop beside the generated preview.
- The PDF may be loaded automatically from the git-ignored `haskins-local/guide.pdf`, or selected at runtime, and remains local to the browser. Do not add the copyrighted guide or extracted artwork to the repository.
- With reuse permission, local-only full-size crops may be generated in the git-ignored `haskins-local-crops/` directory and load automatically when the server exposes directory indexes.
- Local images named by exact award abbreviation in `missing-ribbon-images/` load automatically when directory indexes are available; manual folder pickers remain as fallback.
- A Haskins page candidate follows the selected slash-sheet source. A suggested source mapping is not verified; confirm it before treating the page as the award's reference.
- Slash sheet `/1` is the Air and Space Commendation Medal. The August 2024 guide still titles that page as the U.S. Air Force Commendation Medal.
- This QC stage covers regular and miniature ribbon bars only. Neck ribbons and medal suspension drapes are out of scope.

## Pass Criteria
- Precedence matches the original page order.
- All required columns are present.
- Numbers remain stable under filter and sort.
- Haskins page links (or a clear unresolved state) are wired; comparison requires the user-provided guide PDF.
- Geometry and Color judgment controls are present.
- Ribbon class and source confirmation use the specified fixed-choice controls.
- G/B ratings are colored and filterable.
- No truncated or garbled award names.

## Process
1. Build or update the artifact.
2. Check it against this guide.
3. Only then present it.
4. If any item fails, fix it before showing.

## Ribbon-bar review

Accepted on 2026-12-20. Later ribbon changes still have to pass this gate.

## Scope and Future Medal Drapes
- This QC page covers the fixed U.S. award order and the keyed MIL-DTL-11589 source PDFs. Foreign-award candidates in `../supplemental-awards/candidate-registry.json` are not part of that precedence or QC count.
- Candidate foreign awards require an authoritative name, issuer, variant, visual reference, and authorization review before becoming production award data; a candidate is not evidence that an individual veteran received it.
- Suspension drapes are a separate future stage: apply a ribbon recipe to medal-blank geometry without conflating the two.
- The six supplied medal blanks do not cover every silhouette. Preserve the registry's explicit geometry exceptions; do not map a cross/quatrefoil to a snipped square or filter records because the award name contains "medal".

Last updated: 2026-12-20
