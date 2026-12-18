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
8. Haskins reference (click to enlarge)

## Visual References
- Haskins 2024 Illustrated Guide is the preferred visual reference.
- Wikimedia SVGs are secondary.
- Generated recipe SVGs must be shown side-by-side with the reference for geometry and color judgment.

## Pass Criteria
- Precedence matches the original page order.
- All required columns are present.
- Numbers remain stable under filter and sort.
- Haskins images (or clear placeholder) are wired.
- Geometry and Color judgment controls are present.
- No truncated or garbled award names.

## Process
1. Build or update the artifact.
2. Check it against this guide.
3. Only then present it.
4. If any item fails, fix it before showing.

Last updated: 2026-12-18
