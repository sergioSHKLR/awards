# 12-ribbon-rack-builder

The memorial-facing web UI consumes `../11-awards-data/ribbon-catalog.json`.
Store recipient-specific award choices as stable catalog IDs; keep global
names, branches, precedence, and recipes in the shared catalog rather than
copying them into the memorial UI.

Keep recipient-specific display order and optional artwork in the memorial
project. Add non-ribbon art only when selected for a real memorial; a missing
optional asset must never block the shared ribbon from rendering.
