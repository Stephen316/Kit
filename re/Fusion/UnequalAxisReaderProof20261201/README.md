# Unequal TwoPoints revolve source identity proof

This offline tool proves selected source operands and resulting BODY identity for the 46 F3D archives from the [unequal-axis campaign](../UnequalAxis20261127/README.md).
The cohort has a rectangular profile, positive unequal angles, and one solid NewBody.
It includes reversed axes and independently edited angle roles.
Public strict neutral projection and native output acceptance remain open.

## Typed provider

In the 178-byte method-10 DRPoint record, bytes 2–5 are the signed little-endian 32-bit field `boundingboxIndex`.
The original framing inventory and the typed reader agree on all 92 providers.
Twelve providers in eight archives have nonzero values. The observed signed field includes negative values, which refute an unsigned interpretation.
The other bytes of the inspected 23-byte prefix are zero in this cohort.
The byte assignment is confirmed for this cohort. The vendor runtime meaning of the field remains partial.

The proof resolves each ordered point through its scoped SketchEntityRecipe and the selected sketch's `pt_tag` metadata.
It checks component and update ownership, distinct point identities, the duplicate cache recipe, and the saved point geometry.
The ordered points must determine the saved axis line. The revolve's own axis recipe must select that WorkAxis.
No `boundingboxIndex` value selects a point or enters the axis calculation.
The existing research provider refusal and public admission checks remain in force.

## ASM4 result identity

The Design component and feature have reciprocal ownership of one result body.
The native history serializer binds their BODY to its explicit same-asset member and stored handle.
The width-aware ASM reader resolves the handle in the declared initial root table.
The typed journal must retain that BODY at the feature's current terminal state.
Its complete live closure has one shell, six faces, twelve edges, eight vertices, and 24 paired coedges.

The proof compares canonical live and snapshot records, preserving geometry, topology, and each retained attribute token.
It also checks complete disjoint snapshot root coverage and the passive scan order for the solid, closed-profile sheet, and sketch sheet.
The already-saved material, general sketch constraints, profile selection semantics, and broader source graph still require a complete neutral projection.

## Verification

[Report.json](Report.json) records 506 passing archived comparisons and exact member digests for all 46 sources.
It also records seven refusals from encoded contradictory archives.
These change a selection recipe, scope, prefix field, stored handle, active state, saved solid, or passive scan order.
The saved-solid case retains the original snapshot framing and changes its body records, so the geometry correspondence check rejects it.
A first whole-snapshot substitution was refused earlier on framing and was insufficient to test that check.

Eight archived saves belong to the campaign's two sealed parameter holdouts.
Their baselines were inspected for typed feasibility before this proof was frozen.
The six held-out angle edits and restored saves were first examined by the frozen comparison.
Each binds its original source digest and independently measured axis direction, origin, control values, and mass properties.

The official offline CLI verified the original Git blobs at source pin `233985bac73d454f6df22e44dd3cad06bb92f7da`.
It refused all 46 strict reads with the existing extrusion-only projection diagnostic.
Explicit fallback published all 46 as partial, unqualified documents with exact source and neutral hashes.
No live CAD process or model execution was used for this proof.

To reproduce, fetch the original [PR #393](https://github.com/TryUniCAD/Kit/pull/393) history if the source commit is absent.
Use its [original manifest](../UnequalAxis20261127/Evidence/Corpus.json) to select every asset with `kit research --offline`.
Write the strict replay to `Strict` and the replay with `--allow-partial` to `Fallback` in the same run folder.
From the checkout use Python 3.14 and run:

```sh
python re/Fusion/UnequalAxisReaderProof20261201/RunProof.py /path/to/run /path/to/Report.json
```

## Neutral source projection

[ProjectNeutral.py](ProjectNeutral.py) constructs a validated research subgraph with both sketches, ordered axis point references, selected profile, owned angular literals, and the analytic result body.
The construction axis remains a reference feature with linked point selections.
The projector retains distinct coincident sketch point identities and the signed axis even when native history reverses its direction.

[NeutralReport.json](NeutralReport.json) records 506 passing comparisons across 46 sources, including all eight campaign holdout saves.
Both independently edited angles and their restored states preserve the recorded literal text, role, owner, and directed interval.
The derived geometry matches archived volume, area, bounds, and centroid. All six inertia values agree with the saved cache.
Native live geometry and the neutral shape have bijective vertex, edge, and face incidence with matching carrier families.
The neutral JSON round trips on every source.
Two additional encoded probes refused a conflicting angle literal and a duplicated profile operand at their precise projection boundaries.

Full material and scene lifecycle observations, native trim parameterization, coedge orientation correspondence, a typed portable TwoPoints feature, and public strict admission remain open.
The file emits only an evidence report:

```sh
python re/Fusion/UnequalAxisReaderProof20261201/ProjectNeutral.py /path/to/NeutralReport.json
```
