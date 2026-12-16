# Catalogue revolve cuts can return no feature with the general API

The general `FeatureRevolve2` call returned no cut in the sealed Run09
catalogue attempts. Correcting axis selection to mark 4 alone also returned
no cut in eight later cases. The
[failure investigation](https://github.com/TryUniCAD/Kit/blob/5006a69eecf27a1f406c0759200409d683decc86/re/solidworks/records/RevolveCutAuthoring.md)
leaves the role of coincident stock and cut faces open.

A separate two-stock experiment observed the same null feature before
switching to `FeatureRevolveCut2`. Two explicitly scoped controls passed
native save, edit and fresh reopen with that method. Use the same
profile, axis and stock selection marks for the single-stock catalogue
candidate. Confirm the catalogue geometry in a fresh controlled run before
admitting new cases.
[Measured source study](https://github.com/TryUniCAD/Kit/blob/8d8e54c3dde5d8f5b96f4287029b31edc6da6db2/re/solidworks/records/RevolveFamilySources2026.md)
