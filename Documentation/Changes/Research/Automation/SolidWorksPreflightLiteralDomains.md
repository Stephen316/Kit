# SOLIDWORKS preflight literal domains

The capture preflight reports an `argument-domain` error for a resolved API
receiver when a literal is outside these documented parameter choices:

- `CreateArc.Direction`: -1 or 1, for clockwise or counter-clockwise
- `EqualSegment.SegmentPoints`: 2 through 100
- `FeatureExtrusionThin2.RevThinDir`: 0 through 3; `CapEnds`: 0 or 1
- `InsertNetBlend2.Type`: 0 through 3
- `InsertProtrusionBlend2` matching types: 0 through 4, and thin type: 0 through 3
- `FullyDefineSketch` dimension schemes: 0 through 2, and placements: 0 or 1

The rules use the parameter descriptions in the local SOLIDWORKS API help.
The loft descriptions label matching type 4 unavailable; the scan accepts it
conservatively rather than assuming that limitation applies to every version.
These checks do not evaluate computed expressions or establish that a valid
choice matches a recipe's intended feature.

The scan suppresses example comparisons for line and arc coordinates, which
are geometry inputs, and for `GetBodies2.BVisibleOnly`, which selects either
visible bodies or all bodies. It also suppresses comparisons for the solid and
sheet body types, the two documented display-dimension indices, and valid values
covered by the literal-domain rules. Other example differences remain warnings.
These suppressions do not establish correct geometry or selection.

## Verification

Against the local API help, the baseline reported 0 errors and 419 warnings.
A process-level scan with a temporary C# fixture reported errors for arc direction
0 and segment count 101. The fixture was removed after the scan. The final scan
reported 0 errors and 228 warnings; the C# compile check printed `compiled`.
Native capture and SOLIDWORKS were not run.
