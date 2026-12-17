# Creation order can change inferred relations

Expectation: changing line creation order preserves the same relation inventory.

The documented `CreateLine` behavior permits inference unless `AddToDB` suppresses it.
Thus a reordered authoring script cannot assume equivalent constraints from equivalent coordinates.
Installed exact-build metadata confirms the available methods, but it does not prove the resulting solver state.

The [creation-order recipe](../../../../../re/automation/Acceptance/SketchIdentity/CreationOrder/README.md)
disables inference while creating lines and then authors explicit constraints through direct endpoint references.
It independently measures the final relation roster and refuses discrepancies.
Logical labels and intended endpoint coordinates remain separate from native identity observations.

The optional endpoint reversal changes a second factor.
Use the default order-only pair when isolating creation order.
Shared endpoint merging and distinct coincident identity require separate controls.

Evidence: official [line creation reference](https://help.solidworks.com/2021/English/api/sldworksapi/SolidWorks.Interop.sldworks~SolidWorks.Interop.sldworks.ISketchManager~CreateLine.html)
and installed 34.4.1.1011 type metadata. Native solver qualification remains pending.
