# Dedicated SOLIDWORKS catalogue revolve cut

The SOLIDWORKS research catalogue creates its single-stock `revolve-cut`
recipe through the dedicated `FeatureRevolveCut2` entry. The recipe selects
the sketch profile, its construction axis and the only solid stock with
marks 0, 4 and 1. It checks the selection counts before starting the cut.
Boss, thin, two-direction and midplane revolution recipes keep their
existing creation path.

Use the existing SOLIDWORKS catalogue capture workflow. The cut requires a
solid one-direction sweep and exactly one stock body. A selection or feature
creation failure produces a failed capture. Sealed runs and automatic
capture admission remain unchanged.

The registered SOLIDWORKS interop compiler passed the cut, thin, two-direction
and midplane recipe checks without starting the application. The dedicated
method has [measured native precedent](https://github.com/TryUniCAD/Kit/blob/8d8e54c3dde5d8f5b96f4287029b31edc6da6db2/re/solidworks/records/RevolveFamilySources2026.md)
on explicitly selected stock. The catalogue's cylinder and coincident-face
profile still require a fresh controlled canary, with geometry measurements,
a live edit, fresh reopen and healthy controls before and after the batch.

See the [selection and capture failure gotcha](../../../Gotchas/Research/Workers/SolidWorks/Revolve/CatalogueRevolveCutSelection.md).
