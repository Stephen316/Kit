# Adjacent-tangent fillet fixture

Use `SolidWorksCapture.PrepareTangentFilletFixture(requestPath)` with the
compiled catalogue host to inspect the generated profile and selected
edge. The request names `kit-solidworks-tangent-fillet-fixture/1`, has
role `native-switch-challenge`, and supplies dimensions in millimetres in the request fields `width_mm`,
`height_mm`, `depth_mm`, `corner_radius_mm`, and `fillet_radius_mm`.
The plan returns metre coordinates, a closed line–arc–line chain, and
the analytical seed volume in cubic millimetres.

The fixture's authoring and reopen methods take existing owned native
processes. Authoring saves the seed and both propagation states using the
same single selected top edge and radius. Reopen requires a different
process on the same build. It checks each archive hash, both stock
controls, the persisted switch and radius, and the same selected edge.
A discriminating result requires incremental volume removal and a blend
along the adjacent straight edge and circular corner. A completed
reopen with indistinguishable geometry retains its measurements as held.

At `62288b4d801827585af05a8ad5a973e410e9ee63`, two fresh catalogue
compile-only processes returned identical plans with SHA-256
`f31df6151fd6a5e2b49f0fcdc7827919cc79b38fdeac3e431119e886a858f5fe`.
The fixture parser refused an oversized radius, and the compiled
selector refused missing or duplicate matches. The checked plan described
two tangent junctions and a seed volume of 11907.292006587697 mm³.
The vendor process inventory was unchanged. Native fixture authoring
and reopen measurements remain pending.
