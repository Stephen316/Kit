# Empty annular sketch and profile caches

The exact #121 linked reader reaches the end of both Config and Resolved
for D19Annulus, ControlCircle and D20TwoCircles. It identifies an allocated
`sgSketch.f5d8` region list with zero items, empty block/loop/slot managers,
and an empty profile `f3e8` contour list. The resolved graph contains no
`moSketchRegion_c`, `moSimpleSurfIdRep_c`,
`moSegmLeftTrimEdgeIdRep_c`, `moSegmRightTrimEdgeIdRep_c` or
`contourTrimData_c` objects. These archives retain their actual
[d5c0 contour chains](ContourChains.md). Chain order, body geometry and
optional region or trim cache presence are independent observations.

`write_empty_sketch_regions` allocates the empty `suObList` under the
display list's existing class and closes the witnessed ordinary sketch
trailer. `write_empty_profile_caches` follows the chain collection with the
ordinary absent in-line body branch, empty map and object/data arrays, and
empty `f3e8`. Profile selector `ca30.f10=3` and `f3e0=100000` agree
with both discovery controls and the existing [#121 ordinary profile
constructor](https://github.com/TryUniCAD/Kit/blob/9e622542ab662366a47eb45f7b4761c2e5682694/src/convert/adapters/solidworks/Archive/Construction/Profile/MakeProfileData.py).
The [sketch manager constructor](https://github.com/TryUniCAD/Kit/blob/9e622542ab662366a47eb45f7b4761c2e5682694/src/convert/adapters/solidworks/Archive/Construction/Sketch/MakeSketchMgr.py)
supplies the matching empty region, silhouette, block, loop and slot
framing. The writers require the model's actual sketch and allocated
owners. A populated cache state, foreign model, or missing owner
fails before writing. Fields from a populated rectangular trim are
outside this branch.

| Input | Sketch region list to EOF | Allocated list | Profile cache span |
| --- | --- | --- | --- |
| D19Annulus | `[10491,10525)` | 213 | `[10688,10709)` |
| ControlCircle | `[8582,8616)` | 204 | `[8711,8732)` |
| D20TwoCircles | `[10688,10722)` | 215 | `[10885,10906)` |

Both generated ranges compare exactly for all three native inputs.
D19's 34-byte sketch range has SHA-256
`b84ff6c681bee76d8533b7f3306fb645d60749a4ddc0abc7f699b05126e67404`.
The 21-byte profile range is common to all three and has SHA-256
`8ea332dac76e0b6e1d139f9b57ec6ac6ac50e723666b0eef92ce28ceb7c68d2d`.
The two disjoint circles change the shared region-list class slot without
changing the list contents. An independent translated/resized model with
different local archive allocations retains the profile bytes. The
verifier refuses wire mutations to the region count, loop count, in-line
body marker and profile contour count, alongside foreign and populated
model inputs.

## Separate body-ring orientation

The independent D19 full-source neutral disclosure identifies two planar
caps at 0 and 11.731 mm from the actual body. Its outer 23.719 mm ring
traverses positively about each cap's effective face normal. The inner
11.137 mm ring traverses negatively about the same normal. All four
circle rims have paired opposite cap/wall uses. This reproduces the
[separate native partition observation](https://github.com/TryUniCAD/Kit/blob/9e622542ab662366a47eb45f7b4761c2e5682694/re/solidworks/records/AnnularLocalImport2026.md).
The orientation lives in the B-rep's signed carrier/coedge and face
ownership, and the 11.731 mm spacing belongs to the extrusion. The
sketch/cache emitter has no sense or depth field. Assigning a
`LeftTrim` or `RightTrim` sketch subclass from those body fin signs
would invent a populated record.

## Reproduction and missing contrast

Use the three pinned blobs in `DiscoveryCorpus.json` and a trusted
exact #121 checkout. Regenerate the full-source disclosure with
[the annular disclosure command](../../records/AnnularDesignCandidate.md#reproduce-the-private-disclosure).
The verifier accepts the original full-source disclosure SHA-256
`d473920ac5c13776b74b408430a01466aaffa284c073caf55017985e7359bce1`
and the later disclosure SHA-256
`009615a2aeb0d764f93d7e2043b6987428da6cc83052d8e1a26ee2a9456214ad`.
The latter adds the empty configuration property owner and updates the
source semantic fingerprint. Their full B-rep objects agree.

```powershell
python re/solidworks/WriterResearch/AnnularBoss/VerifyEmptyContourCaches.py --source $d19Archive --circle $controlCircle --disjoint $d20Archive --reader $pinnedPr121Checkout --full-disclosure $sourceFull
```

Two fresh offline processes returned the same JSON record and LF with
SHA-256 `03f2a8af04e8a4269cd01521ad9c2595aa15bb5e1d23474c1cd22ee10801c763`
for the original disclosure. The later exact disclosure produced
`bf59dff8d7c5eefcb6d11eedecfd45e012a79e757b4b2ac5ac1262f59ea91dc5`.
The existing `VerifyRectTrim.py` separately verified all 14 rectangle
captures against the populated reader/writer, including eight extrusion
returns. Its existing trim evidence digest was
`772dc555b6cfbe4264ca8701b15da6787d881f3496457c2c816953fb13bf511c`.

A populated annular trim requires a paired save that keeps the same
shared-centre radii, principal plane, support, Boss depth, direction and
feature order while changing only how the annular area is selected.
Compare the whole-sketch Boss with an independently authored explicit
shaded-region selection in the annular band. Record whether the selector
was actually admitted, then read the exact `f5d8`, `f598`, `d5c0`,
`f3e8` and actual Boss chooser fields after reopen. If a family allocates
trim faces or edge-side classes, record their real profile, file,
member/slot and child sense links, and obtain a fresh save/reopen with a
depth-only change to isolate extrusion state. Until a populated typed
owner appears, keep its fields unresolved and avoid transferring the
rectangular `ReadTrimSurface` layout. The sealed reversed-order control
remains reserved. None of these offline comparisons establishes native
acceptance of generated output.
The [bounded terminal Boss records](BlindBossRecords.md) continue into
the following extrusion's actual profile, output, end and depth owners.
