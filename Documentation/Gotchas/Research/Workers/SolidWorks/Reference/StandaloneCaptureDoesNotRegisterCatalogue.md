# Standalone reference capture does not register catalogue routes

## Expectation

A reference builder in the standalone harness might already be available through catalogue capture.

## Observed behavior

At PR #657 revision `86073ce86a36dc50adfc8b1dd278d0114c0eb061`, the standalone harness defined 16 reference recipes.
The catalogue recipe registry and native configured-case dispatch admitted none of them.
The catalogue native runner also omitted the reference builder and reader from its compiler inputs.

## Workaround

Register each reviewed recipe explicitly and pin its written specification.
Include its builder and reader in native compilation.
Use independent reference verification through the existing saved-reopen pipeline.
Preserve mode reservations and native evidence requirements.

The [catalogue change](../../../../../Changes/Research/Capture/SolidworksCatalogueReferences.md) adds 15 bounded routes.
Center-of-mass capture remains excluded because its interface failure is unresolved.
