# Review of interchange.draft.json (reviewer report recorded by coordinator)
Verdict: 0 ok, 16 needs_fix; 16 P1, 34 P2.
- All scopes edit the source and regenerate output instead of demonstrating a driving edit on the converted target. Static formats (e.g. STL, OBJ, PLY, 3MF, PDF, eDrawings, IGES, STEP without history) must state explicitly that they cannot satisfy strict parametric acceptance and define what is checked instead.
- All scopes use an invalid width that can fail before reaching the converter; add a converter-level invalid fixture (malformed or unsupported input file) with an observable converter refusal.
- Saved/reopened observations lack complete numeric tolerances. Provisional: 0.001 mm exact-solid lengths, 1e-6 relative volume; define separate mesh (vertex/facet count, chordal deviation) and page (sheet size, scale) tolerances.
- Both linked scopes (3D Interconnect, external link) need a stable linked source path across revisions so update and restore exercise the existing link.
- Examples and holdouts are distinct; measured evidence lists are empty; cited adjacent PRs are currently open.
