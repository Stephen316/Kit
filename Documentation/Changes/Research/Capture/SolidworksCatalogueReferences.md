# SOLIDWORKS catalogue reference capture

Task `SW-AUTO-PIPELINE-References` adds qualification-only catalogue routes for nine plane recipes and six adjacent reference recipes.
The parent `SW-AUTO-PIPELINE` task owns project status, the live oracle, and the shared register.
This child depends on PR #657 at `86073ce86a36dc50adfc8b1dd278d0114c0eb061`.

## Behavior

The catalogue compiler now binds the existing standalone reference builders to exact written recipe hashes.
The native runner compiles the reference builder and reader with its installed SOLIDWORKS interop assembly.
The configured-case preflight checks recipe identity, fixed seeds, driver ownership, edit challenges, and display-unit variants.
The baseline measurement retains authoring API arguments and selections.
A build failure retains its original exception through document cleanup.

Each reference uses the existing baseline, fresh reopen, rebuild, edit, restore, variant, and saved-archive pipeline.
Independent checks compare plane incidence, orientation, defining entities, constraints, persistent references, driving dimensions, body measurements, and display units.
Archive and process receipts remain required by the existing verifier.
The new routes do not change guards, the ledger, the supervisor, or shared planning files.

## Scope and usage

See the [reference capture guide](../../../Reference/Research/SolidWorksCatalogueReferences.md) for recipes, limits, and preparation commands.
Discovery and holdout modes do not admit these recipes.
Qualification preparation records pending native work, not successful capture.

Center-of-mass capture remains unavailable because its existing reader assumes an interface that previously failed.
Signed offsets, extra instances, normal flips, alternate supports, and seed-size sweeps are outside this catalogue contract.
The standalone reference harness retains its separate controls and domains.

## Verification

The [offline evidence](../../../../re/automation/Acceptance/ReferenceCatalogue/Offline.json) records process checks and actual interop compilation.
The [serialized offset fixture](../../../../re/automation/Acceptance/ReferenceCatalogue/OffsetFixture.json) is synthetic verification input.
It is not a native measurement or an acceptance receipt.
No live vendor call or capture ran for this child.
Native loadability, source decoding, conversion, and merge-group acceptance remain unverified.

The [catalogue routing gotcha](../../../Gotchas/Research/Workers/SolidWorks/Reference/StandaloneCaptureDoesNotRegisterCatalogue.md) explains the missing integration boundary.
