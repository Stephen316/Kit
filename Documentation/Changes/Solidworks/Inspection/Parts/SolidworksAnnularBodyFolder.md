# SOLIDWORKS annular body name and visibility

The public SOLIDWORKS reader exposes the saved design body name and visibility
for an ordinary annular Boss with one active configuration and one solid.
The Boss must own the solid's resolved output atom, and both saved body-folder
records must refer to that atom in the active configuration. Provenance retains
the separate source spans for the name and visibility.

Use the ordinary SDK full or design-only read, or `kit decode`. The saved name
appears on the design body, and `solidworks.body_visible` holds the visibility
flag. An unmatched owner or configuration leaves the existing body projection.
The body folder contributes no B-rep, topology, mass or public output-body IDs.

The tracked D19 archive exposes the body name `CurveBoss`. The two independent
native-authored annuli expose `ConcentricBoss` in both baseline and restored
saves. All five are visible. The same existing flag reader serves rectangles
and annuli. The annular corpus adds no new evidence about hidden bodies.
The D19 regression passed both SDK modes, document JSON and the CLI. Its
three negative controls separately changed the name owner, visibility owner
and content configuration count. Each preserved every other stream and
left the body folder unbound while retaining the configured Boss output.
The existing rectangle body-folder regression passed.

Run the [annular archive verifier][annular-proof] with `--expect-body`
to check the saved body name, solid owner, visibility and both spans across
the independent native-authored archives.

[annular-proof]: ../../../../../re/solidworks/records/ConcentricSketchOwnership.md
