# Training-only revolve sketch dimensions

`SketchRevolveDetail.Learn(store, baseline, build)` revisits the exact
training-only revolve rectangle cases and their separately frozen challenge
cases. It compares three typed profile scalars and their driving states with
native edited observations, requiring each scalar to vary in training. Source,
checkpoint, exposure and build checks precede observation. `FreezeCandidate`
freezes those bindings with the geometry candidate, and `Project` decodes the
scalars and geometry using the pinned working reader. The source build remains
the caller's attestation. Results are provisional and require independent
unexposed validation before qualification.

The retained reader used by this corpus represents the construction line as an
opaque native entity. The newer working reader can expose a typed construction
line, but no training comparison binds that newer representation to these native
observations. Projection therefore holds construction and axis linkage. It also
does not claim dimension-to-entity reference semantics or production
acceptance.

Offline verification used two disjoint training and two disjoint training
challenge cases with native edits. The learned scalar roster contained
`inner_radius_mm`, `outer_radius_mm` and `height_mm`. Two further previously
exposed revolve controls projected all three scalars in a fresh pinned-reader
process; a P01 source held and the construction line stayed held. No native
capture or independent validation was made.
