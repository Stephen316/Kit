# Native capture request for saved rectangular Boss ownership

Status is prepared offline. The sole native owner runs this request if the
shared SOLIDWORKS lease and the current controller are available. The first
question is whether SOLIDWORKS keeps, discards or replaces a byte-different
but congruent active partition before the first public body query. The second
question is whether the same route admits a mismatched shell with the same
typed numeric owners. Source tracing alone leaves both outcomes open.

## Frozen input and control sequence

Use the immutable `SavedReadAudit.json` with SHA-256
`c1ed46dabbcd3705c4a8f17e6bf8a8aa233dbcbaca5a4bc90367e538b56f4465`.
Resolve the original archive paths from its `saved_reads` rows, and verify
each original and its fresh reopen receipt. The exact [offline comparison](WarmSavedBossPrismEvidence.md)
pins the relevant controls and the source of each replacement.
On the research host, the private `WarmBodyLoaderInputs01/InputManifest.json`
under `.rescratch/SwarmSwSavedBodyStaticSource20261201` pins the four staged
research copies and their member digests. Two independent materializations
gave manifest SHA-256 `cffea184ab742f5b25d06b34207c571f14fcd7b8e19fd94ff1cef76b24c68edd`.
The adjacent `PrepareWarmBodyLoaderInputs.py` reproduces it with
`--audit <frozen-audit> --output <unused-private-directory>`.

| Input/archive SHA-256 | Only replaced member, if applicable | Authored volume and cached volume (mm³) |
| --- | --- | --- |
| Probe1Restored `00ce782a8eeb27234084dd9ab59d901870155904afc36f80d05ba4760d9363e0` | Original | 8000, 8000 |
| Congruent replacement `1454bd824c60399966efd520a82151f657614708e390f24ef352ca551f83e171` | Probe1Restored with Probe2Restored `374facb1c31ee7a06feb9ac2166e0e4d4c0039bc73e29b07c01460d1b6111383` active partition | 8000, 8000 |
| Probe1Edited `5af54aff1d9d677432f86f8eb3651c5f1a90c0e6ddf19ff5de47e81e94979b62` | Original | 8200, 8200 |
| Same-mark replacement `8b9cd627dec0f142d530d8cf787e031be9f3add1ddbb5a928ad050fc75e049e1` | Probe1Edited with Probe2Edited `fa5c3885cb820a804f62f104ce1a4bcb6dd4758f7caa6536686a650e2613e61c` active partition | 8200, 9200 |
| Stale replacement `73560f4969fd3b7b86fa58b0c9974d4fb1e9cddc1d6dbc77b5d8e7a84bb9a4ab` | Probe1Edited with Probe1Restored active partition | 8200, 8000 |
| Foreign Cut replacement `3af1484db3171cf8c7bfbc0d042aaf5b9fb7c95c0b30dac8c97f234e030edb3c` | Probe1Edited with P04 baseline-a `c1986308375aaf68ebac6f8de61e70a47b9b33535c94271bab2e4bd00504c59d` active partition | 8200, 7680 |

Use the first three-process bracket for the lineage question:
Probe1Restored, its congruent replacement, Probe1Restored again. The
second bracket is Probe1Edited, its same-mark replacement, Probe1Edited
again. The stale and foreign replacements are follow-up controls for
distinguishing marks or output membership after an actual divergent event
is found. Reuse an independently measured P04 original for the foreign
follow-up bracket. Each replacement changes only
`Contents/Config-0-Partition`. Keep the edited and restored originals as
immutable inputs. Verify the raw member inventory and digests before each
open. The replacement files are research controls.

The pre-open expectations for the congruent pair are six faces, twelve edges,
eight vertices, center `(20, 10, 5)` mm, physical body/solid-region/solid-shell
wire ordinals `(3, 38, 7)`, producer/atom `(71, 101)`, feature/activation
marks `(10, 2)`, body timestamp 292 and config stamp words `(2101, 2101)`.
The original and replacement partition SHA-256 values are
`1865217d1273c2de970f02975a8a38e12dcab6ae8e1cb8d3fe1865a124d6c4e2` and
`76802523b7a128a51ba5db74d50961bf13f5bbaa4e54e0b4e45ead1da8667101`.
For the same-mark divergent pair the corresponding owner tuple is
`(71, 101), (8, 2), 289, (1551, 1551)`. The original center is
`(20.5, 10, 5)` mm. The carried shell has center `(20, 11.5, 5)` mm.
These are offline inputs for classification. Initial-open behavior for
the substituted files remains unmeasured.

## Existing controller and selected observation sites

Use the current owned-worker `LaunchPhase(..., Command=...)` seam in
`re/automation/RunSolidWorksBossWitness.py`. The held collector emits
`Ready.json` with exact phase, plan and input digests before the controller
creates SOLIDWORKS. The controller supplies the actual owned PID, creation
identity, session and job in `Launch.json`. A trace collector can use those
identities and the read-only, scoped debugger witness pattern from
[#121 ProbePrismOpenBoundary.py](https://github.com/TryUniCAD/Kit/blob/9e622542ab662366a47eb45f7b4761c2e5682694/re/tooling/sw2026/ProbePrismOpenBoundary.py).
That example's binary pins and sites belong to a newer build. Run one fresh
process per bracket member, use the normal read-only open, and bound traces
to the native open transaction and first public body query. Retain the
controller's actual process identity and exit verification. If the collector
cannot arm against the owned process, classify the phase as unobserved.

Verify SOLIDWORKS 34.4.1.1011 image SHA-256
`200ac2597814daaead89c1de698a45341850fa2fe0d8c094debb316009e7ea7f`,
`sldmodu.dll` SHA-256 `2201734ebe0106efde5a93e306067b4b5e2fdb0ba70bf38ce9a59242b283cb99`,
and `sldgcu.dll` SHA-256 `797f81cba7080ea6edd37eca36abeaa9a2c0539f9319b980b92abc5a875edf24`.
Use loaded module base plus RVA. The [static source anchors](SavedBodyLoaderProbe.md)
and complete source ledger apply to this build.

| Event | RVA | Capture |
| --- | --- | --- |
| Selected storage receive | `sldgcu+0x2588f0` | Resolve actual stream name and caller provenance only for the target configuration. Pair with the original call's observed return and opaque partition identity. Capture null or alternate stream explicitly. |
| Active body enumeration | `sldmodu+0x10fc575` and return `+0x10fc57b` | Capture selected partition and array-output location, then the signed body count and each opaque body value. Read the output after return. |
| Existing body ID and replacement inputs | `sldmodu+0x10fc8c3`, `+0x10fc95d`; return `+0x10fc962` | Capture signed ID already returned in EAX, then actual part, body, mode arguments and fifth owner-map argument at the call site. Recheck the previously captured atom fields on return to detect replacement-side cleanup. |
| Exact output-owner join | `sldmodu+0x108d0a4`, `+0x108d0c7`, `+0x108d0cc` | Retain returned atom from the manager, actual candidate feature and output array before/after filling. Log whether that exact atom is present and the matching array index. |
| Producer/body install | `sldmodu+0x108d21f` and return `+0x108d224` | Record atom, carried body and producer, then check those captured identities against the original atom's runtime fields `+0x160` and `+0x148`. Record atom ID from `+0x140`. Use the earlier captured atom pointer on return. |
| First ordinary part body query | `sldmodu+0x1069450`; manager fallback call/return `+0x10695b5` and `+0x10695ba` | Capture the actual part and output collection before the query, then the returned body roster. Record whether the manager fallback ran. A cached or viewer path can skip the fallback. |

When producer values need further resolution, the same-build write sites
`sldmodu+0xbba4c9` and `+0xbba4e0` expose the existing setter arguments.
The mark enumeration and actual mark-ID lookup at `sldmodu+0x11f56fa` and
`+0x11f5749` are optional. If a distinction reaches the scene path,
capture only the actual sketch-block manager using its concrete serializer
`sldmodu+0x17c8d90`. The inherited node serializer is
`sldmodu+0x10389e0`. Correlate that actual manager and its owning
configuration. The observed flags `+0x0c` and link `+0x08` are separate
from partition identity. The offline swaps already preserve the entire
Config member. Capture a scene observation only to localize an observed
branch difference or confirm the same active configuration is selected.

Record per phase the bracket label, exact input hashes, configuration,
PID/creation, thread and sequence, stage, site/caller, secure process-local
identity aliases for selected partition/body/atom/producer, observed numeric
IDs/stamps, output-membership result, public body count/geometry and
open warnings/errors. Use opaque aliases assigned within each process.
Do not call getters from the probe. Preserve unknown hits and empty stages
as separate outcomes. Observe the first public body query before explicit
rebuild, then capture post-rebuild output as a separate epoch only if that
phase was planned. The numeric mass/center returned by the existing collector
are independent checks. They do not correlate the congruent pair to a
specific public handle. For that pair, confirm that the digest-bound receive
handle continues through the retained atom just before and after the first
public query, or record the first ordinary return that exposes the public
inventory and its actual owner. In the exact model DLL, the primary
`moPart_c` table `0x4d1222a8` resolves slot `+0x12a0` to the query at
`0x4c1a9450`. The PE unwind range ends at `0x4c1a963d`, with SHA-256
`489c3a19b1236ccb8b92619b24880c1763b59f620a316301095acc564de00e8c`.
The unique direct call to exported `moAtomManager_c::getBodies`
(`sldmodu+0xbb22a0`) is the fallback site listed above. The
[prior-build atom inventory source record](https://github.com/TryUniCAD/Kit/blob/9e622542ab662366a47eb45f7b4761c2e5682694/re/solidworks/records/AtomManagerBodyEnumeration2026.md)
gives the fallback semantics. Actual native traversal from the public
query into the same-build aperture still needs to be observed.

## Result classification

An attached congruent replacement using the retained swapped handle
refutes a distinct lineage requirement on the observed path. A same-mark
mismatched shell retained through the first public query means that path
can present stale geometry. If the application rejects or replaces either
handle, retain the first differing event and the actual reached comparison
operands with their archive field owners. Post-rebuild geometry cannot
identify which handle originally reached public output. An indistinguishable
handoff with an unobserved first public association leaves the question open.

The existing named-body rule uses a body-owned `BODY_MATCH` value. The
complete typed packets for the six saves contain no such attribute. Matching
atom IDs, feature IDs, geometric invariants, mark IDs and observed stamps
already survive a byte-different replacement. A reader change still needs
a separately evidenced field or a provenance contract for derived design
geometry. Keep the public raw-only/unresolved body-summary guard.
