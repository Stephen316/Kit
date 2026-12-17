# Axial depth cache cancellation

## Finding

The 2-ULP hypothesis is **refuted** by a retained, independently reopened SOLIDWORKS 2026 SP04.1 source.
Source SHA-256: `a4f45fe99d0352cd046550db97b2156a92579f5eedb8accb01b123fd77a4e38b`.
Checkpoint: `7d592e2b01488ac3f6de4f5b2ab1d07e62571b8dc2d7c6480085dcd0f0ae1471`.
The old SDK `4a5b2156bb94a93b696080f55a1436f877cd62a3` refuses at cursor 14836 before the start-offset owner.
The original [refusal](../../automation/Acceptance/OffsetOwnership/Refusal.json) was reproduced without changing its checks.

| Field | Resolved offset | Value in metres |
| --- | --- | --- |
| `moLengthParameter_c`, D1, object 301 | 14240 | `0.0011875`, `0x1.374bc6a7ef9dbp-10` |
| `ParallelPlaneDistanceDim_c`, first endpoint Z | 14288 | `0.008` |
| Same owner, second endpoint Z | 14312 | `0.0091875` |
| `moDisplayDim_c.BreakValue` | 14800 | `0.0011874999999999993`, `0x1.374bc6a7ef9d8p-10` |
| Same display, `CacheValueArray[0]` | 14824 | `0.0011875` |

The endpoints share X=0.04 and Y=0.02. The first vector is (0,0,1).
Binary64 subtraction `0.0091875 - 0.008` exactly produces BreakValue, three ULP below the parameter.
The endpoint is exactly the binary64 sum of start and parameter. Increasing a parameter-relative tolerance would misdescribe cancellation.

## Ownership and confidence

Field ownership is **confirmed** by the existing build-bound loader analysis and retained typed spans.
The [cache analysis](../WriterResearch/DisplayCache.md) identifies BreakValue's write at `0x4c82b182` and update at `0x4c89e3d5`.
It separately identifies the cache-array write at `0x4bd02b72` and update at `0x4c89e413`.
The [owned dimension analysis](../WriterResearch/DisplayHandle.md#where-the-owned-dimension-ends) binds the three points and vector pair to the dimension serializer at `0x4c831c60`.
These are preferred addresses for `sldmodu.dll` SHA-256 `2201734ebe0106efde5a93e306067b4b5e2fdb0ba70bf38ce9a59242b283cb99`, build 34.4.1.1011.
No address from another build is substituted. No new vendor execution or binary analysis is claimed.

The bounded reader invariant is **confirmed** by those owners, exact source arithmetic and independent native readback across the retained roster.
It admits only exact parameter equality or an axial geometric distance constructed from that parameter and the saved endpoint pair.
Both forward endpoint construction and inverse start construction are allowed. Nonfinite coordinates, non-unit or non-axial normals, lateral drift, inverted displacement and unexplained nearby caches fail that geometric branch.
The separate cache-array element must still equal the authored parameter exactly.
The vendor's complete recomputation algorithm for arbitrary oblique dimensions is **not found** here. No generative writer rule or general derived-cache support is claimed.

## Native evidence and validation

The original healthy-control checkpoint measured one body, volume `949.9999999999994 mm3`, centroid `(20,10,8.593749999999998) mm` and no feature warning/error.
Native `depth1_m` is `0.0011875`, `offset_m` is `0.008`, and both reverse flags are false.
These are retained source measurements, not newly executed output acceptance.

The [replay summary](../../automation/Acceptance/DepthCache/Evidence.json) binds the complete 580-source roster, unchanged receipts/checkpoints, clean SDK revision and probe hashes.
Discovery uses the ten-save case containing the refusal; the remaining 570 saves are independent cases, including all three previously reserved cases.
The complete archive integration checks also refuse 12 corruptions: nearby unrelated caches, changed exact copy, nonfinite caches, changed endpoint, lateral drift, invalid normal and matching infinite parameter/cache words.
The decoder preserves D1 as the live parameter and the two caches as distinct source observations.
Full native conversion acceptance and general start-direction qualification remain open.
