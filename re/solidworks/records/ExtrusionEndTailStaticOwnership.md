# Extrusion end tail ownership on SOLIDWORKS 34.4.1.1011

This pass uses the original `sldmodu.dll` with SHA-256
`2201734ebe0106efde5a93e306067b4b5e2fdb0ba70bf38ce9a59242b283cb99`
and original `sldgcu.dll` with SHA-256
`797f81cba7080ea6edd37eca36abeaa9a2c0539f9319b980b92abc5a875edf24`.
It verifies the exact build rather than relying on the symbol addresses
from the [34.5.2.0604 source study](https://github.com/TryUniCAD/Kit/blob/9e622542ab662366a47eb45f7b4761c2e5682694/re/solidworks/records/SdkWarmNestedLeaf2026.md).

The primary `moExtrusion_c` table `0x4cf3a468` resolves serializer
`+0x28` to `0x4bb10930`. Both sides of the serializer use the end
object at `f818`. The named extrusion constructor at `0x4bad2da0`
allocates it via the model-attached end constructor `0x4bad28b0`.
The exported pointer setter at `0x4baf85b0` writes the same field.
The `moEndSpec_c` locator `0x4d32a828` and primary table `0x4cf3a3d8`
bind end serializer `+0x28` to `0x4bb0f540`.

The default end constructor `0x4bad20b0` and attached constructor
`0x4bad28b0` each clear all five words. The serializer stores signed
i32 values. For file versions below 4460 the loader clears the first
four words. For versions below 15105 it supplies one for `f158`.
Those loader defaults are distinct from the values actually persisted in
the measured ordinary saves. Preserve all five original words in source
qualification.

| End field | Exact getter and setter | Established geometry scope |
| --- | --- | --- |
| `f148/f14c` | `0x4b30ba60` / `0x4b30fa90` use the directional CapEnd array | The translator passes both to `gcEndSpec_c::setCapped` at `0x43ce99a0`, which stores them at `+0x128/+0x12c`. |
| `f150` | `0x4b2a30e0` / `0x4b30fa60` bind DelInitFace | The translator stores it at geometry `+0x11c`. |
| `f154` | `0x4b30c870` / `0x4b30fc80` bind KnitRes | The translator stores it at geometry `+0x120`. |
| `f158` | `0x4b2c6210` / `0x4b2c67e0` expose CreateSolidFrmCappedMidPlaneSurfExt | The named accessors bind its archival word. The ordinary geometry translator leaves it untransferred. An ordinary or special-surface consumer is unproved here. |

## Direct ordinary geometry dispatch

The ordinary dispatcher at `0x4baeceb0` reads the actual `f818` owner,
passes zero for both extra selectors to the end translator at
`0x4badda40`, and calls the imported `ram_MakeExtrudedBody`. The
translator routes the two selector values to geometry `+0x118/+0x130`.
The original kernel export is `0x43cd9570`, with SHA-256
`9fa32aaa2eeb6983d666dd9b97bac7f0354e4df39b7c69c892fb630b1e344b5e`
for the unwind span ending at `0x43cda8a9`.

An unrestricted direct branch walk visits 1233 instructions and all four
of the observed DelInitFace and KnitRes comparisons. Constraining the four
verified zero-selector jumps at `0x43cd98f7`, `0x43cd9a05`,
`0x43cd9a40` and `0x43cd9ac7` visits 1035 instructions and none of
those four comparisons. Both walks resolve every in-function direct jump.
This proves the inactivity of the two words only in this direct ordinary
geometry function and input domain.

Four CapEnd comparisons at `0x43cd9d5f`, `0x43cda5de`,
`0x43cda633` and `0x43cda63e` remain reachable in the same constrained
walk. Additional runtime conditions may narrow those paths for a
specific body. Zero selectors alone do not prove CapEnd inactivity.
Direct calls to the f158 setter address include unrelated drawing receivers
because several narrowly identical setters share this address. These
calls cannot establish a semantic extrusion consumer. The source batch
still needs owner-specific evidence to distinguish the remaining cap
conditions and the origin of noncanonical persisted values.

## Independent native source contrast

The existing concentric source verifier was run twice with identical
report SHA-256 `f1868ddea6a9d0f093735225016669f6eb74623028ad1870f2aa0d616c0f422c`.
It resolves each actual extrusion's 20-byte end tail through `f818`
in two independently authored source brackets with six saves each.
The words are stable across each bracket's baseline, unchanged rebuild,
depth edit, inner radius edit, outer radius edit and restored save.
Discovery retains `(-206319630, 0, 1166507257, 230235952, 0)` and
the held-out source retains `(-206319630, 0, 1166507257, 71950864, 0)`.
Only `f154` differs between the two brackets. This supports archival
retention and the narrow separation between that persisted value and
ordinary geometry, while leaving its source constructor or later
producer unresolved. [Concentric source verifier](VerifyConcentricEndFields.py)

## Verification

The read-only Ghidra passes exited zero and left no snapshot lock or
analysis process. The independent AMD64 branch walk read the original PE
using pinned verifier SHA-256
`8580bf461e0d2c146f5b93414b991c1d466d9f77a6acc36c08f12cbcbb318fa9`
and Capstone 5.0.6 wheel SHA-256
`761c3deae00b22ac697081cdae1383bb90659dd0d79387a09cf5bdbb22b17064`.
The independent private branch-walk script `TraceExtrudeEndStatic.py` has
SHA-256 `37a8d6601a431b1aa53a9bed8e1a9c9df86d6a0289884147584a138f94b1eec2`.
The private reports stay outside the repository.

- `ExtrudeEndTailVerified.private.txt` SHA-256 `15a40f71627edb7ea72314d566a8db8e61c3229e3cc59a47c74d49d97ae414ed`
- `ExtrudeEndSolidConsumers.private.txt` SHA-256 `5b18688037fc7ac9c337a58aa46b05450cdb000423c04be4dd96c87ff48496d7`
- `ExtrudeEndMidplaneCallers.private.txt` SHA-256 `7547790447da1d89badb971492c94e99b4d4f9f941fef0b15707054c3582151c`
