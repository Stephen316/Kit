# Warm part body return and revolve field ownership

The original SOLIDWORKS 34.4.1.1011 model image `sldmodu.dll` has SHA-256
`2201734ebe0106efde5a93e306067b4b5e2fdb0ba70bf38ce9a59242b283cb99`.
An AMD64 original-PE read pinned class RTTI, virtual slots, exports and
function ranges. Ghidra 12.1.2 independently followed the identified
functions in the existing snapshot of that exact image. Each run opened
the snapshot read-only, exited zero and left no project lock or analysis
process. Proprietary listings remain outside the repository.

## First model-level body return

The primary `moPart_c` vtable at `0x4d1222a8` resolves `+0x12a0` to
`0x4c1a9450`. The PE unwind range
`[0x4c1a9450, 0x4c1a963d)` has SHA-256
`489c3a19b1236ccb8b92619b24880c1763b59f620a316301095acc564de00e8c`.
This function exposes four ways to populate the caller's body array.

| Route | Selection and owner |
| --- | --- |
| Keyed cache hit | If the part's `+0x1d28` state enables the cache, look up the requested feature and mode in the part map at `+0x1d40`. A hit appends the stored array and returns immediately. |
| Alternate receiver | The predicate at `0x4b27e180` and virtual `+0x870` of the non-null receiver at part `+0xea8` gate this route. The getter refreshes that receiver through `0x4c086d10` and appends the receiver's array at `+0x10a0`. |
| Ordered cache | Helper `0x4b53dea0` uses the part array at `+0x1d58` when `+0x1d50` is set, the keyed cache is disabled, the queried feature is null and the ordered array exists. The caller's count bound selects the whole array or a prefix. A handled result bypasses atom enumeration. |
| Manager fallback | The call at RVA `0x10695b5` passes the manager at part `+0xd88`, caller output array, requested feature and count, type filter 3, flags 1 and ID type 0 to exported `moAtomManager_c::getBodies` at `0x4bcf22a0`. Return is RVA `0x10695ba`. |

A cache-enabled miss can store the populated caller array in the keyed map.
A first-body comparison must therefore observe the output collection and
which route filled it. A missed fallback breakpoint alone says nothing
about whether the first collection was populated. None of the observed
routing keys binds a congruent physical partition to its original
producer. The direct application-API bridge and the actual reached route
on this build still require the [separate native bracket](WarmSavedBodyLoaderCapturePlan.md).
The SDK retains the no-attachment result for these warm records while
their physical ancestry remains unresolved. [Offline swap controls](WarmSavedBossPrismEvidence.md)

## Two separate revolve fields

The primary `moRevolution_c` table at `0x4d182888` resolves its
serialization slot `+0x28` to `0x4bb1da90`. The current authoring
constructor exported at `0x4c388060` initializes feature `f870` to
signed i32 1. The regular serializer writes that i32 directly and the
reader loads it after format version `0x7de`. The alternate body
receiver's virtual slot with displacement `+0x870` is on a different
object and serves the collection route described above. Feature direction
has its own getter and setter at `0x4b37f7c0` and `0x4b383ad0`, using
feature `f824`.

The selected-revolve controls from pinned PR #121 have `f870=0` on
the second independent stock boss and `f870=1` on the first boss and
scoped cut. The P05 control also has `f870=0`. These observations rule
out treating the saved word as a boss/cut discriminator. Its constructor,
serialization and independent stock contrast are established, while a
general current-build merge consumer or an isolated persisted merge
toggle with unchanged remaining owner graph remains open. The existing
`f870` admission guard stays in force.
[Selected control ownership](https://github.com/TryUniCAD/Kit/blob/9e622542ab662366a47eb45f7b4761c2e5682694/re/solidworks/records/SelectedRevolveCutRead2026.md) ·
[P05 source verification](P05TypedRevolveAxisBoundary.md)

## End spec owner and accessor scopes

The same image's `moRevEndSpec_c` primary RTTI locator and table are
`0x4d35a4f0` and `0x4d1827f8`. The serialization slot `+0x28`
resolves to `0x4bb1d610`. The named original authoring constructor is
`0x4c387ae0`. The exported `moRevolution_c::getEndSpec` at
`0x4b372490` returns the owning feature's pointer at `f8d8`.
In the current format branch the end serializer reads and writes
`f08/f138/f13c/f0c/f10`, wrapper and point reference pairs, `f38/f40`,
`f140/f144`, and the four typed display references. The modern display
path replaces the legacy numeric pair at format version `0x11c3`, and
reading the offset display pair requires a version greater than `0x11e1`.

| Current export | Typed end owner |
| --- | --- |
| `getType` `0x4b30d830`, `setType` `0x4b3100e0` | `f0c/f10` indexed by direction. |
| `getSingleEnd` `0x4c398230`, `setSingleEnd` `0x4b2913d0` | Setter writes `f08`. Getter returns 1 for first-direction type 6 and reads `f08` for other types. |
| `getOffsetReverse` `0x4b37f6c0`, `setOffsetReverse` `0x4b383940` | `f140/f144` indexed by direction. |
| `getISurfRef` `0x4c394f20` and `getUpToPointRef` `0x4b37fe00` | `f118/f120` own surface-reference wrappers and `f128/f130` own point-reference wrappers. |
| `getSurfOffsetDist` `0x4c398350` | Follows the direction-specific display reference `f28/f30` and its virtual value getter. The archived `f38/f40` doubles have a separate unresolved interpretation in this path. |

The pinned #121 source controls independently distinguish raw ordinary
single end `(f08,f0c,f10)=(1,0,0)`, midplane `(0,6,0)`, and two-end
`(0,0,0)`. The two-end reversed control changes feature `f824` to 1
with the same end values. The public end reader on that branch already
owns this bounded family. Its distinct writer holdout still reports
`H-Mid-01` failed and three passed. These exact owner accessors neither
qualify the writer nor establish any non-null surface or point wrapper
projection from the ordinary controls.
[Source contrasts](https://github.com/TryUniCAD/Kit/blob/9e622542ab662366a47eb45f7b4761c2e5682694/re/solidworks/measurements/2026/RevolveEndOwners01.json) ·
[SDK read controls](https://github.com/TryUniCAD/Kit/blob/9e622542ab662366a47eb45f7b4761c2e5682694/re/solidworks/measurements/2026/SdkOrdinaryRevolveEndRead01.json) ·
[Independent writer holds](https://github.com/TryUniCAD/Kit/blob/9e622542ab662366a47eb45f7b4761c2e5682694/re/solidworks/measurements/2026/SdkOrdinaryRevolveEndHeldout01.json)

## Local reproducibility

Use the original executable hash above and pinned original-PE verifier
SHA-256 `8580bf461e0d2c146f5b93414b991c1d466d9f77a6acc36c08f12cbcbb318fa9`.
Resolve virtual slots and named exports from this image before passing
their addresses to the read-only Ghidra probe. The private probe script
is `SavedBodyStaticProbe.java`, SHA-256
`c4c67946f7525d5cdb173ccd40c6af0002551065d6b0ffbc14d364df4d6ddd94`.

The exact private output basenames and SHA-256 values are:

| Output | SHA-256 |
| --- | --- |
| `PartBodyPublicFlow.private.txt` | `0178892e4903e1094ccd39cfeee41934a28e3b7053ac6da904d9737b6351dcee` |
| `PartBodyRevolveOwnerFields.private.txt` | `174d60b11be0708be880baf5c8eee4366120c98a0216787059d83d1d27e59906` |
| `RevolveEndStaticSourceVerified.private.txt` | `af3e318ea5c0d3881a802c17e551c5613674631c0181c48f3ac6d730145dc588` |
| `RevolveEndPrimitivesVerified.private.txt` | `1ae8686b23ec8b6b2bb2063469888621d61821921637e74e316d9ba5779902c4` |
