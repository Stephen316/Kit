# SOLIDWORKS sketch relation capture

Native qualification is not established. This change adds offline-verified research authoring and reopen verification for 16 written relation scopes.

## Ownership and boundary

Task `SW-AUTO-PIPELINE-SketchRelations` belongs to the existing In Progress programme `SW-AUTO-PIPELINE`.
Codex owns `t3/solidworks-sketch-relations`, based on PR #657 at `86073ce86a36dc50adfc8b1dd278d0114c0eb061`.
Dependencies are the pinned written recipes, existing capture lifecycle and installed matching interop metadata.
The parent owns live capture, project status and the owning register.
This task does not claim the native application or change its guard, ledger, supervisor or shared planning.
Delivery is [PR #662](https://github.com/TryUniCAD/Kit/pull/662), stacked on #657.
The exit requires executable catalogue planning, actual interop compilation, process checks and current-head CI and configured review.
Controlled native authoring, reopen measurements, held-out generalization and production CAD acceptance remain open.

## Behavior and use

The qualification mode now binds every written `family:sketchrelations` scope:

- Coincident, horizontal, vertical, parallel and perpendicular
- Tangent, concentric, equal, collinear and midpoint
- Symmetric, fixed, pierce, normal, equal curvature and along axis

Each exact written recipe has its own source hash.
The new `sketch_relation` operation has separate registry, compiler, host contract, builder, measurement and geometry verification modules.
Existing standalone sketch and solid builders retain their separate paths.
These recipes have no user driving parameters or invented edit challenges.
The equal fixture retains its written 20 mm driving reference dimension.
Every fixture also has an independently authored inch-display variant.

Use the [explicit cases file](../../../../re/automation/Acceptance/RelationCapture/Cases.json) with the existing catalogue planner.
Select `--author-samples --capture-mode qualification --authoring-grid baseline --prepare-only` for offline preparation.
The native owner must separately authorize execution on the configured host.
See [the research procedure](../../../Tasks/ResearchCommandLine.md).
Discovery and holdout modes refuse these qualification-only recipes.
Invalid source pins, controls, recipe identities and nested unit variants fail before native execution.

The builder uses `ISketchRelationManager.AddRelation` and checks the returned native relation type.
It authors near-solution inputs from the written coordinates, with fixed reference geometry or reference points where necessary.
The pierce fixture creates a separate fixed 3D support line.
The normal fixture creates the written block and selects its upward face by measured normal.
The along-axis fixture creates a 3D line and requests the native along-Z relation.
The equal-curvature fixture creates the written radius-10 arc and an open spline with a shared endpoint.

The existing first and second phases retain controls, source pins, save hashes and process ownership checks.
They collect baseline, fresh reopen, unchanged rebuild, unit variants and every saved archive.
The verifier requires the requested relation type and complete measured operands, including sketch owners and native entity identities.
It checks solved positions, directions, circles, lengths, support geometry, construction flags and healthy feature and constraint states.
For normal, it checks the block volume, centre of mass, exact bounds and top-face vertices.
For equal curvature, it checks the shared endpoint, tangent direction and curvature calculated from first and second native curve derivatives.
The curvature formula converts inverse metres to inverse millimetres.
Underdefined relation fixtures are accepted only with valid native solution status; dangling, overdefining and broken relations fail verification.
The [closure gotcha](../../../Gotchas/Research/Authoring/RelationFixtureConstraintState.md) explains why these fixtures need their own sketch closure.

## Verification and limits

Python 3.14.6 passed all 226 selected process checks on code revision `ec8a3423cd11296ee67fb4bdd0b115c0df225471`.
Two additional host batches passed against the exact committed LF bytes after Windows text normalization.
Actual installed-interop compilation accepted all 16 configured recipes without starting SOLIDWORKS.
Catalogue process checks preserved qualification-only selection and discovery and holdout refusal.
The [offline package](../../../../re/automation/Acceptance/RelationCapture/README.md) records revision-bound process evidence and source hashes.
The initial compiler rejected a nonexistent face `GetVertices` method; the collector now obtains vertices through face edges.

No native calls, saved native files, solver outcomes or reopened geometry were measured in this task.
Compilation proves API availability and preflight acceptance only.
Native relation operand conventions and solver behavior remain unconfirmed until the parent runs controlled capture.
These research fixtures do not qualify native conversion, promote decoder rules or change the supported production boundary.
No vendor software is included.
