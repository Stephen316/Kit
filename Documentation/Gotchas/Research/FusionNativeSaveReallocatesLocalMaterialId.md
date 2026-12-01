# Fusion can reallocate a local material ID on archive save

In Fusion 2706.1.17, exporting a source-free two-sided circular part after
either driver was edited and restored changed the document-local material
ID. The strict SDK then reported changes at the body material reference and
the corresponding material record ID. The restored driver, feature
inventory, material name, appearance, density and checked geometry
matched the expected model.

Keep the original candidate and each save, and pin the SDK that reads them.
Inspect the local material record and the body references together. A
matching name, appearance, or density alone cannot establish that the same
material binding survived across saves. Retain the identity differences in
an exact graph comparison.

[Measured native bracket and retained graph differences](../../Changes/Fusion/Adapter/FusionDirectOwnedNativeContrastLifecycle.md)
