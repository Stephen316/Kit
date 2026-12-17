# Review of tables.draft.json (reviewer: gpt-6.1-terra, recorded by coordinator from the reviewer's final report)

Verdict: 0 ok, 10 needs_fix. Draft not edited by the reviewer.

Common blocker: held-out dimension 53 is a direct extrapolation of example values 17, 29 and 41. Use a separately reserved combination, e.g. count 5, dimension 37 mm, anchor 23 mm.

Measured citations: the eight measured citations describe configuration-level definitions, not table instances; the other two correctly have none. Controls have units and bounds; examples distinct; invalid counts violate bounds; no uncited API members.

Scope fixes:
- bill-of-materials: initialize Part-01 and add a driving geometry edit; measure descriptions and quantities exactly, including 2 -> 1 -> 2.
- hole-table / punch-table: compare tag associations and coordinates before, after and restored; expect first y coordinate 20 -> 27 -> 20 mm.
- revision-table / general-table: create the alternate configuration explicitly and add a driving geometry edit; compare ordered row text and counts exactly, plus row heights.
- weldment-cut-list-table: make the line dimension driving, not driven; the proposed first-length edit collides with member 8 in the nine-member case and may merge groups. Measure each body-to-group mapping and length.
- bend-table: define the angle convention and independently editable flange topology; compare 90 -> 75 -> 90 degrees and active bend identities.
- weld-table: specify a joint and editable length that accommodate the full range and edit; measure linked length and weld identity, or record unsupported association as unresolved.
- title-block-table: initialize DrawingTitle, create the alternate configuration, add a driving geometry edit; compare linked text and field widths.
- design-table-display: measure c01 depth d+1 -> d+8 -> d+1 mm and volume 300(d+1) -> 300(d+8) -> 300(d+1) mm^3; ensure the saved active configuration is not the temporarily empty c02.

Proposed tolerances: exact comparison for counts, text and associations; 0.01 mm for native lengths and positions; 0.01 degrees for angles; max(0.001 mm^3, 1e-6 relative) for volume, subject to measured control precision. Saved/reopened observations need explicit numeric tolerances; geometry edit/rebuild/restore sequence must be checkable.
