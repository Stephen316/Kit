# Unequal revolve saved sheets and source-bound face identity

[ProveSheetIdentity.py](ProveSheetIdentity.py) checks the two passive sheets and the source-bound face identifiers in the 46 original [unequal-axis archives](../UnequalAxis20261127/README.md).
It reuses the frozen [body and axis proof](Report.json), [neutral projection](NeutralReport.json), and [solid trim comparison](TrimReport.json).
[SheetIdentityReport.json](SheetIdentityReport.json) records the source digest, sheet roles, local history occurrence, and scoped persistent key for each archive.

## Confirmed saved sheet rules

The passive serializer scan order assigns one solid, one double-sided profile sheet, and one single-sided sketch sheet.
Each sheet owns a separate XY plane and a four-curve loop with no partner or physical parameter curve.
The profile face stores `DoubleSided=True` and `Contained=False`.
The sketch face stores `DoubleSided=False` and no containment value.

An EDGE and its coedge each own one sketch attribution.
The edge direction field is 1 and the coedge direction field is 0.
The two records name the same saved source curve tag and retain the same unsplit identity.
Both carrier endpoints, direction, and the complete finite carrier interval agree with the source curve and owned edge trim.
The finite bounds distinguish these sheet carriers from the solid's unbounded straight carriers.

## Confirmed scoped identity rules

The feature allocator maps every operation ID back to its native owner and every owner to its operation.
The active BODY tag refers to the same operation and progenitor that resolve to the Design and DcBody UUID.
The snapshot leaves out that active BODY attribute, while its six face names agree with the active journal's exact trim owners.

The BodyProgenitor occurrence partitions its byte sequence into four swept side keys using the stored offset vector.
Each key joins to one SketchCurveRecipe whose primary tag and two neighboring tags identify the selected source profile.
Independent analytic reconstruction maps each swept face back to the same sketch segment by removing the first cap rotation.
The remaining two keys identify the physically distinct first and second angular caps in this family.

The asset UUID, body UUID, revolve operation, body progenitor key and six face roles persist through both angle edits and restoration.
The scoped key distinguishes unrelated cases that repeat the same local numeric operation and face identifiers.
The allocated ASM body handle and terminal history state change after every authored edit or restore.
Those values identify an occurrence inside one saved member and state.
The original rollback predecessor remains the same for each case.

## Verification and boundary

All 46 archives passed, including eight campaign holdouts.
They contain 92 saved sheets, 368 sheet coedge uses, 736 sheet attributions, and 276 correlated solid faces.
Eleven four-save groups retain the persistent key through 33 distinct changed handle and terminal-state occurrences.
Independent API body counts and volume agree with the identity-bearing analytic solid.
Four structurally readable encoded corruptions exercise a reattributed sheet segment, a detached sheet carrier bound, exchanged face names, and a mismatched body UUID.

The archives establish source-bound naming through the existing angle-only save lifecycle.
They leave native application object identity after reopen, profile topology changes, curved or repositioned sheets, and public strict admission open.
The original provider-prefix refusal and writer guards remain in effect.

Run the comparison from a trusted checkout holding the source campaign:

```sh
python re/Fusion/UnequalAxisReaderProof20261201/ProveSheetIdentity.py /path/to/SheetIdentityReport.json
```

## Prepared native contrast

The missing collective field is the native API association from each stored `TagAttrib.Groups[0].PrimaryId` and persisted BODY UUID to the BRepFace returned when its pre-edit token is resolved after rebuild and reopen.
The existing source lifecycle captures body count and geometry, but it contains no per-face token resolutions.

Use the original `baseline.f3d` digest `0bb3d6b63b3c4bb7df0a80364a65cada7d15e260aada77aee469d1f6b02f7cc9` and `holdout_a.f3d` digest `803ef2deaf9aa92f74c9a91463826cd8c5475afcd4290ddfe8ba83a5702bbaf8`.
Keep the existing licensed [reopen, edit and restore worker](../UnequalAxis20261127/Verify.py) and the two healthy controls.
At the first open, label each face by its unique analytic cap or swept sketch segment using the measured boundary.
Retain the six opaque face tokens and the result body token only as query inputs.
After each +7 degree edit, restoration, and fresh reopen, call `Design.findEntityByToken` with those original tokens.
Every accepted result must resolve to one currently owned face on the exact returned result body.
Independently match that face's geometry and source sketch role to the stored face attribute from the stage archive.
An unresolved or ambiguous query remains an explicit outcome.
Use `reversed.f3d` as a wrong-asset control with the same local numeric names.
Test identity by the resolved native objects within the observation, following the [token limitation](../../../Documentation/Gotchas/Research/FusionEntityTokenIdentity.md).
This contrast is prepared for the native owner and has no execution evidence in this package.
