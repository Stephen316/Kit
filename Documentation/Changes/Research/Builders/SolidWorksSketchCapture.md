# Capture bounded SOLIDWORKS line and arc sketches

Native acceptance remains unmeasured. This change adds research capture code and offline checks, not production conversion support.

Task `SW-AUTO-PIPELINE-SketchCapture` belongs to the existing In Progress programme `SW-AUTO-PIPELINE`.
Codex owns `codex/sw-auto-sketch-builders`, based on PR #653 at `9b85cab40aee21cc0565127e44352662ab29ae31`.
Dependencies are the written recipes, typed compiler, installed interop metadata and existing capture lifecycle.
No native resource is claimed. Supervisor configuration and external ledgers remain unchanged.
Delivery is [PR #657](https://github.com/TryUniCAD/Kit/pull/657), stacked on #653.
Its exit requires planner and host compilation evidence, CI and configured review.
Controlled native authoring, held-out edits and reopen measurements remain a separate required qualification stage.

## Available recipes

The qualification capture mode exposes 15 exact written recipes:

- `line`, `midpoint-line`, `sketch-point`, `centerpoint-arc`
- `centerline`, `sketch-open`, `sketch-closed`, `sketch-multi`, `sketch-construction`
- `three-point-corner-rectangle`, `three-point-center-rectangle`, `parallelogram`
- `perimeter-circle`, `three-point-arc`, `tangent-arc`

Each binding pins its written recipe hash. Inputs support XY, positive direction and baseline or inch display units.
The four parameterized recipes retain their written defaults and edits. The provisional driving-length domain is 1–1000 mm.
Other recipes have fixed coordinates and no invented driving parameters.
Fixed geometry receives native fixing relations. Parameterized geometry receives driving dimensions and geometric constraints.
The oblique line includes a fixed construction reference for its angular dimension.
The tangent arc receives an actual tangent relation between its line and arc.
The perimeter circle computes its circumcentre from the three written points before native circle creation.

## Use the existing capture workflow

Select the matching feature identities in an authoring cases file.
Use `--author-samples --capture-mode qualification --prepare-only` with the existing feature catalogue planner.
Remove `--prepare-only` only when the native owner authorizes execution with the configured host.
See [the catalogue authoring procedure](../../../Tasks/ResearchCommandLine.md).

The existing first and second phases author, save, reopen, edit each driving dimension, restore and save unit variants.
Every saved archive receives native reopen measurements. Existing controls, hashes and owner-process checks remain required.
The new collector handles standalone sketches without requesting solid mass or open-profile section properties.
It records native line endpoints, arc endpoints, centres, radii, lengths, points, relations and dimension owners.
The verifier checks complete geometry, construction flags, closed-region counts, areas, support, constraints and driving values.
It requires the tangent relation to reference the measured line and arc.
These records do not promote decoder fields or bypass source-pinned acceptance.

## Offline verification

Python 3.14.6 passed all 24 selected process checks on code revision `8f5ae6a7dc5a8484e719552065d0bd6dd4ac61b1`.
These include three new planner mode checks and two installed-interop host compilation batches.
The host batches accepted all 15 configured recipes through the real compile-only launcher without starting SOLIDWORKS.
The final combined run includes the existing registry and planner compatibility checks.
The [offline receipt](../../../../re/automation/Acceptance/SketchCapture/Offline.json) records the source revision, recipe scope and report hash.
The first compiler failure and correction are described in the [perimeter-circle API gotcha](../../../Gotchas/Research/Authoring/PerimeterCircleApi.md).
Native authoring and reopened observations were not executed in this offline batch.
No vendor-loadable, application-usable, decoder qualification or merge-queue acceptance claim is made.

The interop revision checks required COM interfaces at runtime, accepts
optional line and arc interfaces only where appropriate, and refuses a
missing section result before accessing its area. The section status and
finite driver values still require exact equality.
