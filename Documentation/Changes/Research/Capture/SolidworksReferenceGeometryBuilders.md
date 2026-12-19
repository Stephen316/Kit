# SOLIDWORKS reference geometry capture builders

## Behavior

The research capture tools add sixteen reference geometry and plane recipe branches.
They create native features through the SOLIDWORKS API and retain a parametric seed body.
The [task register](../../../../re/CadCampaignReferenceBuilders/Register.json) records their bounded ownership and qualification state.

The branches cover three-point planes, axes, points, coordinate systems, center of mass references, bounding boxes, and mate references.
Plane branches cover coincidence, offset, midpoint, angle, parallel, perpendicular, tangent, projection, and screen orientation.
These are research implementations awaiting native qualification, not additional production conversion support.

## Use

Commit the capture sources before preparation.
Select a new output directory outside the checkout.
Run the Python entry with the repository's pinned environment:

```sh
uv run --locked python re/automation/CaptureTools/Catalogue/SolidWorks/Reference/RunReference.py prepare --output /tmp/KitReferenceCapture --recipe plane-offset --case-index 0
```

Preparation writes the manifest, independent expectations, and source receipt.
It does not launch a CAD application.
The default discovery set contains three distinctive cases per recipe.
Use `--split holdout` to prepare a separate reserved case per recipe.
Keep held-out captures separate from rule derivation.

The root oracle owner executes `RunReference.ps1` on the licensed Windows host.
Use separate fresh processes for `first`, `second`, and `third`.
The script accepts `-CompileOnly` for compilation without application startup.
Its executable and interop inputs must match the registered installation.

The first phase creates and saves each baseline.
The second phase reopens the baseline, changes a driving dimension, restores it, and checks suppression.
The third phase independently reopens the baseline, edited, and restored native archives.
Each phase measures healthy controls before and after the cases.
The worker binds only its launched process through the exact process moniker.
It records and preserves unrelated native sessions.
The artifact roster includes native archives, STEP files, Parasolid text files, measurements, and hashes.

Run the independent verifier against the frozen expectations:

```sh
uv run --locked python re/automation/CaptureTools/Catalogue/SolidWorks/Reference/RunReference.py verify --output /tmp/KitReferenceCapture --frozen /tmp/KitReferenceCapture/FrozenExpectations.json
```

The verifier refuses absent evidence, changed source, unhealthy controls, diagnostics, missing references, invalid edits, and changed artifacts.
A native capture pass does not qualify decoding, writing, or conversion.

## Limits and evidence

The supported input domain is explicit in [ReferenceCases.py](../../../../re/automation/CaptureTools/Catalogue/SolidWorks/Reference/ReferenceCases.py).
Each case uses the XY seed orientation and one defining-reference arrangement.
Other orientations, reference combinations, option sweeps, and vendor versions remain unqualified.
Projection, view orientation, coordinate direction, and center of mass readback require particular native confirmation.

The [implementation findings](../../../../re/CadCampaignReferenceBuilders/Findings.md) retain source references and verification receipts.
Four process integration cases passed at `8cc8aa88e` with Python 3.14.6 and locked pytest 9.1.1.
Black 26.10.1 and Prettier 3.6.2 checks passed.
No native application was launched by this implementation worker.
No decoding data or native acceptance is claimed by this entry.
The parent campaign owns native dispatch, decoder execution, central integration, and planning synchronization.

Native Windows compilation exposed an interop signature mismatch at `IEntity.Select4`.
The selection helper now uses the installed interop's `SelectData` type for both entity and sketch-point selection.
The failed compile log remains in the parent campaign evidence.
A successful compile and measured native phases remain required.

The complete native compiler diagnostic pass identified one further coordinate-system selection signature mismatch.
That definition now receives the concrete `ModelDoc2` interface required by the installed interop.
Other selection calls keep their existing signatures.

[The catalogue API shape repairs](SolidworksApiShapeRepairs.md) describe the marked plane preflight and recorded native branches.
