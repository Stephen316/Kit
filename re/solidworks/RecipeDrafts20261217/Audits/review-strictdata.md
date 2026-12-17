# Review of strictdata.draft.json (reviewer report recorded by coordinator)
Verdict: 0 ok, 10 needs_fix; 14 P1, 13 P2.
- All ten recipes lack numeric measurement tolerances and do not unambiguously require the driving edit on the converted output.
- Native metadata and external embedded data recipes lack a geometry-driving edit.
- Annotation-layout holdout 23 and font-and-arrow holdout 8 are linear extrapolations of the examples; use independent values such as 24 mm and 9 mm.
- P2: arrow settings never vary across examples; marker counts do not establish distinct unresolved records (unknown-record retention); the thumbnail recipe places a proposed omission experiment under evidence.measured (move to proposed).
- Suggested tolerances: exact counts and identities, 0.001 mm^3 volume, 0.000001 mm centre of mass, scope-specific presentation thresholds calibrated against healthy controls.
- Measured claims checked at 218701b0; live PR state and native CAD behaviour unverified.
