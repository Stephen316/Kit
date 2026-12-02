# Origin profile state on the ordinary SOLIDWORKS trailer

The system Origin feature owns one unsigned 32-bit word following the signed
`-7, 0` branch values in `Contents/Config-0-ResolvedFeatures`. The existing
[Origin system walk](../WriterResearch/ResolvedOrigin.md) and its independent
generative replay bracket the complete record. In the exact P03 candidate and
the 14 pinned stock P01/P03 inputs the word begins at byte `5538`. The typed SDK
reader records the actual cursor position, raw value, and unclassified meaning
on the Origin feature's provenance after the one-profile terminal boss proof
has resolved. The original source bytes are retained. The value carries no
portable model semantics or writer admission.

## Evidence and contrasts

The [authored rectangle trace](../WriterResearch/RectangleTrim.md) documents a
nearby homologous serializer branch after `-1, 0`. Its separate member at
profile data `+0x2a0` is exposed as `getDerivedTimeStamp`, with a proven store
call at `0x4bb1ba30` in the pinned module. The recorded Origin wrapper delegates
to the same enclosing profile serializer. The runtime member and use of the
Origin branch's archived word have not been independently traced. The
[generation-18000 constructor](../../../src/convert/adapters/solidworks/Resolved/Legacy.py)
supplies its own update value. That constructor is insufficient evidence about
the modern loader's interpretation.

The paired stock no-op A and B saves in both P01 and P03 move the Origin word
from 102 to 103 with the same authored dimensions and measured geometry. The
P03 reversed and YZ cases keep 102 while changing direction or placement.
Width, height, depth and inch-display contrasts populate the remaining sampled
values. The Origin inherited update stamp and support `su_CTime` are separate
fields. The Origin value is one less than the authored derived timestamp in all
14 stock files. That relationship fails in the exact `(103, 111)` P03 candidate
whose [native lifecycle](https://github.com/TryUniCAD/Kit/pull/338) retained
healthy bracketing controls and passed its rebuild, depth edit and fresh reopen.
The two offline holdout plans have the same `(103, 111)` pair. This refutes a
required one-step relationship in the archive and leaves native member meaning
unresolved.

## Reproduce the typed contrasts

```powershell
$env:GIT_NO_LAZY_FETCH = '1'
python -I -B re/solidworks/records/TraceOriginProfileState.py `
  --candidate $ExactSourceOrder `
  --candidate-sha256 29b581feaf693b2a5e38e2f8bac70d2f3ab2b7f3f4f56be104e64701e0c0a62a
```

The probe reuses the [receipt-pinned intake](../WriterResearch/VerifyConfigRoot.py)
and checks the package walk, research walk, archive map and exact little-endian
word. Two fresh executions returned identical 7,509-byte reports with SHA-256
`1f048f5bb82bfa6d9203debeb5e1073bf7db67ec036a1a85ef51047e176324e8`.
An invalid candidate pin produced no report. A strict SDK mutation at byte
`5538` retained `4294967295` as a raw unsigned value with the same geometry.
Changing only the `-7` branch marker at byte `5530` to `-1` withheld typed
provenance and the cold geometry. These mutations exercise the reader boundary.

## Native observation still required

Use the licensed SOLIDWORKS `34.4.1.1011` build and pinned `sldmodu.dll` SHA-256
`2201734ebe0106efde5a93e306067b4b5e2fdb0ba70bf38ce9a59242b283cb99`.
The designated shared owner can use the existing REA loader workflow. Open the
receipt-pinned P03 baseline A (`db1390476325f5817e6f80fb4067a3c6df5cc063315604c133ccbeaafdeac357`)
and capture the archive read at decompressed byte `5538`. Identify the receiving
Origin feature by tree ID 5 and `moOriginProfileFeature_c`. Record the four-byte
load and its destination or discard, then compare that runtime member and
caller to the authored-profile `getDerivedTimeStamp` accessor. Keep the two
feature identities separate. Repeat on the no-op baseline B
(`21624e4c194c8c7efd93df680fde35819e605fd9d26a710384accea24b62f5a5`)
to distinguish read versus constructor defaults. To distinguish preserved state
from regenerated state, trace the same runtime location before and after a no-op
rebuild and confirm its subsequent saved counterpart. Keep both bracketing
controls, input and output hashes, cursor positions, field values, measured
geometry and the REA evidence IDs. An application measurement is needed for
write-back behavior in addition to the loader read. This pass did not open a
native session or observe that runtime member.
