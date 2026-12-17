# Record why a typed revolution fails

## Behavior

The SOLIDWORKS catalogue author calls `FeatureRevolve2` with the same arguments as before.
The profile sketch is still the only selection, at mark 0.
This change does not add the construction-axis selection at mark 4.

`FeatureRevolve2` returns null without a reason.
When it does, the author records a revolution probe and then reports the original `Create typed revolution` failure:

- The selection count, marks and types before the call.
- The sketch constraint status, region count, segments in world millimetres, relations with their entity types, and each sketch dimension with its driven state.
- The volume of every body before the call.
- For a cut only: the same profile is revolved as a new body, without a cut.
  The probe records whether that body was created and its volume.
  It then intersects and subtracts temporary copies of that tool body and the seed body with `IBody2.Operations2`.
  It records each `swBodyOperationError_e` code and the volumes of the results.

The probe is written to `first-timings.json` as `revolution_probe` and to the worker log.
The probe runs only after a failure, in a document that is then discarded.
A probe error is recorded in the probe. It does not replace the original failure.

## Usage

Run the revolve-cut canary at a capture batch boundary.
The [evidence record](../../../../../../re/solidworks/records/RevolveCutAuthoring.md) gives the cases and how to read the result.
Error code 1040 (`swBodyOperationPartialCoincidence`) names coincident tool and seed faces.

## Limitations

This change does not repair the cut. It makes the native failure measurable.
The cause remains unproven until the canary runs.
The recipe holds the cut bottom at z = 0, so parameter changes cannot remove the bottom-face coincidence.

## Verification

Local Windows checks with Python 3.14.6 compiled the C# sources against the installed SOLIDWORKS 34.4.1 interop.
They did not start SOLIDWORKS.
The four revolve compile cases and the compiled failure-receipt process check passed.
That check now also requires `revolution_probe` in the receipt.
No native result supports this change yet.
