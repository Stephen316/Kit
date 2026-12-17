# Retained blind extrusion controls

`BlindExtrusionControls.Discover` compares already exposed retained controls against
native reopened, single-direction blind extrusion depths. It accepts candidate
groups, working findings, the required build and exposure tokens. It returns
comparison observations and held reasons without capturing or publishing rules.
Only single owner-local scalar controls with at least two observed depths qualify.
The scalar name remains part of the observed shape: a renamed `depth_mm` control
does not establish a `D1` mapping for another owner.

An offline smoke run against the retained evidence store on 20 P03 cases returned
20 comparisons. This is comparison evidence, not independent qualification or
native acceptance of a working file.
