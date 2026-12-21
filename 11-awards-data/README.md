# 11-awards-data

`ribbon-catalog.json` is the shared award/ribbon data contract for the chart
and memorial application. It contains 150 stable records with names,
abbreviations, precedence, branch, recipe status, optional ribbon recipes, and
source references. The root chart consumes this file directly.

The first 140 entries follow the U.S. precedence chart. The final ten are
Phase 3 foreign/multinational entries; identity, authorization, and placement
remain unverified. Do not treat their appended chart positions as official
precedence.

Consumers should reference awards by `id` or `abbreviation`, preserve the
official display name, and treat a `null` recipe / `pending` recipe status as
missing evidence rather than inventing ribbon colors. Optional `recipe_note`
values explain why a recipe is pending when the evidence gap is known.
Recipient-specific award selection belongs in the memorial app, not in this
global catalog.
Source records are unique; known conflicting assignments are kept in
`source_conflicts` for review rather than linked to multiple awards.

`UNM` is a mission-unspecified United Nations medal candidate, not the Korean
War United Nations Service Medal. UN mission medals have mission-specific
ribbons, so no single recipe can be assigned until the mission is identified
and its ribbon is verified. The Korean War medal is the separate `UNKSM` record
with a recipe sourced from MIL-DTL-11589/146.

`allowed-devices.json` lists the devices a ribbon may carry. Anything absent
from that list stays off the drawing.
