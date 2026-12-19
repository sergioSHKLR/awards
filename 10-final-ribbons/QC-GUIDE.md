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
6. Geometry (G/B radio)
7. Color (G/B radio)
8. Haskins reference (open mapped guide page)

## Visual References
- Haskins 2024 Illustrated Guide is the preferred visual reference.
- Wikimedia SVGs are secondary.
- Generated recipe SVGs must be shown side-by-side with the reference for geometry and color judgment.
- The PDF is user-selected at runtime and remains local to the browser. Do not add the copyrighted guide or extracted artwork to the repository.
- A Haskins page candidate follows the selected slash-sheet source. A suggested source mapping is not verified; confirm it before treating the page as the award's reference.
- The `/1` general-specification source is intentionally excluded: the guide's `/1` heading identifies the U.S. Air Force Commendation Medal.

## Pass Criteria
- Precedence matches the original page order.
- All required columns are present.
- Numbers remain stable under filter and sort.
- Haskins page links (or a clear unresolved state) are wired; comparison requires the user-provided guide PDF.
- Geometry and Color judgment controls are present.
- No truncated or garbled award names.

## Process
1. Build or update the artifact.
2. Check it against this guide.
3. Only then present it.
4. If any item fails, fix it before showing.

## Scope and Future Medal Drapes
- This QC page covers the fixed U.S. award order and the keyed MIL-DTL-11589 source PDFs. Foreign-award candidates in `../supplemental-awards/candidate-registry.json` are not part of that precedence or QC count.
- Candidate foreign awards require an authoritative name, issuer, variant, visual reference, and authorization review before becoming production award data; a candidate is not evidence that an individual veteran received it.
- Suspension drapes are a separate future stage: apply a ribbon recipe to medal-blank geometry without conflating the two.
- The six supplied medal blanks do not cover every silhouette. Preserve the registry's explicit geometry exceptions; do not map a cross/quatrefoil to a snipped square or filter records because the award name contains "medal".

Last updated: 2026-12-18
