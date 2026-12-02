# P03 datum and Origin record differences

This analysis compares the licensed P03 baseline A with the exact source-order
candidate. It uses SDK `81427f5122ac5442a3e603ddd449d4c750cbaacd` and the
[frozen direct graph procedure](../../../Documentation/Changes/Research/Encoder/Promotion/SolidworksBossCandidateIntentCheck.md).
The source is `db1390476325f5817e6f80fb4067a3c6df5cc063315604c133ccbeaafdeac357`.
The candidate is `29b581feaf693b2a5e38e2f8bac70d2f3ab2b7f3f4f56be104e64701e0c0a62a`.
The selected stream is `Contents/Config-0-ResolvedFeatures`. Its source and
candidate SHA-256 values are `3ca4fba98bfa49213e53ee463bfd59a03e589d2ecc7253ab699bd7f21748ab72`
and `985328f8ebc5266c0442a54b48d7d0f60fe14239d3f86decbcea90c12666f191`.

The packaged typed walk and the existing [generative system grammar](../WriterResearch/OrdinaryResolved.py)
agree on the entire allocation map and the return before the authored profile.
The original saved prefix `[0, 5554)` regenerates exactly using each archive's own
typed field values and starting map. The stock map moves from 111 to 175 and
the candidate map from 109 to 173. The comparator substitutes one typed field
at a time in memory and checks that every changed byte equals its source
counterpart. For a changed class reference it checks the actual class at both
positions before reporting the slot change.

| Record | Typed byte span | Legacy retained span | Changed bytes in typed span | Attribution in this pair |
| --- | ---: | ---: | ---: | --- |
| Front Plane | `[2944, 3483)` | `[2962, 3485)` | 12 | Inherited update stamp, previous generation and build, FILETIME |
| Top Plane | `[3483, 4049)` | `[3485, 4051)` | 14 | Same inherited field families and two class-reference slots |
| Right Plane | `[4049, 4619)` | `[4051, 4649)` | 14 | Same inherited field families and two class-reference slots |
| Origin | `[4619, 5554)` | `[4649, 5578)` | 13 | Inherited update stamp and FILETIME, two `suObList` class-reference slots, datum `su_CTime`, and `ProfileState` |

The plane equations, local frames and derived display view agree in this pair.
The Origin point, type-17 relation, and signed 32-bit Front feature reference
at offset `5476` also agree. The legacy retained slices are exact source bytes
with different boundaries. The Front slice includes a changed Top class-reference
byte at `3483`. The Top slice similarly includes a changed Right class-reference
byte at `4049`. The Right and Origin slices also reach into the following records,
though the included following-record bytes agree in this pair.

The [datum store path](../WriterResearch/ResolvedPrincipal.md),
[Origin store path](../WriterResearch/ResolvedOrigin.md), and
[native reference trace](PrincipalSupportCandidates.md#feature-reference-timestamp)
provide the independent field authority. Slot changes identify the same
resolved class. The unsigned 32-bit Origin `ProfileState` starts at `5538` and changes from `102` to
`103`. The paired stock controls record `102`, `103`, `104`, `106`, `108` and
`110`, including differing no-op baseline states. This establishes the numeric
member's location and width through the guarded replay. Its effect on the model
remains unclassified. Preserve the observed value and provenance. The filetime,
reference time, other inherited numbers and opaque retained spans stay in the
comparison. This study establishes no semantic exclusion or whole-file parity.

## Replay

Run the following from the SDK checkout containing this probe using Windows
Python 3.14.6. Use the private graph handoff directory and the reproduced
source-order specimen, without changing either archive.

```powershell
$cohort = 're/automation/PairedCaptures/P03/solidworks-db1390476325'
python -I -B re/solidworks/records/CompareP03DatumSpans.py `
  --handoff $FrozenGraphHandoff `
  --manifest-sha256 b0de16262ee7a7ccd8490fa6f7c69ebc910405caa871f962ed8b2262a3bb52a4 `
  --source "$cohort/P03-solidworks-baseline-a.SLDPRT" `
  --candidate $ExactSourceOrder `
  --control-receipt "$cohort/receipt.json" `
  --control-receipt-sha256 f2308ae749f3d739746301873a49e997e2cf494f9d459e954403b66b17e22a94
python -B re/solidworks/WriterResearch/VerifyResolvedPlanes.py --read-only
python -B re/solidworks/WriterResearch/VerifyResolvedPlanes.py
```

Two fresh probe processes produced identical stdout with SHA-256
`0ac955935f55f0f0f4a4eceb49bb1174e802963f60e9dfd2d45672ef88b3f26e`.
The eight receipt-pinned P03 cases include both native baseline saves, all
three independent driver edits, reversed direction, YZ placement, and inch
display units. Each passed its typed prefix replay in the new probe. The
separate maintained verifier verified 14 P01/P03 native captures against
measured world bounds and datum identities in both read-only and generative
mode with replay SHA-256
`58ea10925023d080a670a3e10884043677ad584cca704864f52a47860bea86c2`.
Wrong manifest and control receipt digests, and a stock archive substituted into
the candidate role, each refused before report output.
The stock records and previous native observations provide offline controls.
No application session or new held-out native acceptance was performed.
