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
on explicitly selected stock.

One fresh-process canary on authoring revision
`eb1313c7a50fe7e366698c8ba1d17ecbb6168316` cut the 8–9.5 mm radial profile
to a depth of 2.7535 mm. The baseline measured one body at
2914.5203000837314 mm³ and preserved the angle, height and both radii as
driving edits. Both controls measured 881814.3482038013 mm³. The initial
verifier refused the saved `RevCut` merge option. The corrected verifier
accepted all seven archives by replaying the unchanged measurements and
receipts. Changing the retained merge option, axis, angle, direction or
feature type caused refusal. The measurement SHA-256 is
`ef8cd1badcf3803be9b958aaea58a1177a4e940d722e92b92e74edeb6581236d`.

The original default profile coincides with the stock's outer cylinder
and remains unverified. This canary does not establish catalogue-family
qualification or admit new captures.

See the [selection and capture failure gotcha](../../../Gotchas/Research/Workers/SolidWorks/Revolve/CatalogueRevolveCutSelection.md)
and the [saved merge option gotcha](../../../Gotchas/Research/Workers/SolidWorks/Revolve/CatalogueRevolveCutMergeOption.md).
