# Supported builder exhaustion leaves catalogue gaps

An unattended scheduler can expect an empty recipe batch to mean that every feature is decoded.
The existing authoring planner only generates cases for reviewed builders in the selected capture mode.
Missing recipes, missing builders, reserved modes, exclusions, and prior sample identities can leave no eligible case.

The offline discovery check found 560 entries without a runnable builder across 585 catalogue features.
Another 15 entries were reserved outside discovery mode.
An empty generated batch therefore cannot establish catalogue completion.

Read `inventory.counts`, individual entry statuses, `generation_errors`, and `remaining` before reporting completion.
Retain `supported_builders_exhausted` as a bounded planning state.
Send unsupported entries to the separately owned implementation workflow.
Preserve reserved modes and owner exclusions.

The [guide](../../../Reference/Research/SolidWorksRecipeDiscovery.md) defines the report contract.
The [change entry](../../../Changes/Research/Recipes/SolidWorksRecipeDiscovery.md) records process evidence and acceptance limits.
