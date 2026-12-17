# Prepare SOLIDWORKS catalogue reference captures

## Purpose

This research workflow prepares plane and reference-geometry cases for the existing catalogue capture pipeline.
It requires the trusted research checkout and its pinned Python environment.
Only the designated parent owner may dispatch the licensed application.

## Available recipes

| Group               | Recipe identifiers                                                                                                                                        |
| ------------------- | --------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Planes              | `plane-coincident`, `plane-offset`, `plane-mid`, `plane-angle`, `plane-parallel`, `plane-perpendicular`, `plane-tangent`, `plane-projected`, `plane-view` |
| Adjacent references | `ref-plane-three-points`, `ref-axis`, `ref-point`, `ref-csys`, `ref-bounding-box`, `ref-mate-reference`                                                   |

Every route is reserved for `qualification` mode.
Block seeds measure 40 ? 20 ? 10 mm.
Cylinder seeds have a 10 mm radius and a 10 mm height.
Only `plane-offset` and `plane-angle` expose catalogue driving parameters.
Their provisional positive domains are 0.0001?1000 mm and 0.01?179.99 degrees.
Every route supports the display-unit variant `units-inch`.
Other written variations remain unsupported.

## Prepare a plan

Choose a new output directory outside the checkout.
Pass the trusted SOLIDWORKS taxonomy to the existing planner.
The following command prepares inputs without starting CAD:

```powershell
python -B re/automation/InferenceGrid/RunFeatureCatalogue.py --solidworks-catalogue C:/Research/SolidWorksCatalogue.json --directory C:/Research/ReferencePlan --author-samples --prepare-only --capture-mode qualification
```

Expected result: `AuthoringPlan.json` contains planned cases and unresolved native status.
The planner rejects a reference-only request in discovery or holdout mode.
A prepared plan supplies no native acceptance evidence.
The parent owner must retain source pins, controls, ownership receipts, and independent reopen measurements during execution.

## Verification and failure handling

The runner checks native reference definitions and defining entity identities after reopen.
The verifier compares these observations with analytical expectations from the requested recipe.
Successful API calls and matching body volume alone cannot qualify a reference.
A changed plane, missing defining entity, wrong constraint, stale edit, or incomplete reopen roster fails verification.
Preserve the rejected evidence and repair the affected recipe before redispatch.

`ref-com` remains unavailable because its feature-specific interface is unresolved.
Do not replace that missing reference measurement with the body's center of mass.
The [interface finding](../../Gotchas/Research/Workers/SolidWorks/Reference/CenterOfMassReferencePointInterface.md) records the failure.

## Evidence boundary

The [change entry](../../Changes/Research/Capture/SolidworksCatalogueReferences.md) links offline compiler and process evidence.
The offset fixture is synthetic and cannot establish native capture, decoding, or production conversion support.
Fresh native measurements remain the parent's responsibility.
