# SOLIDWORKS boss Merge Result

Confidence: partial for the supported generation-19000 source scope.
`moEndSpec_c` stores Merge Result as a signed little-endian 32-bit word
from `this+0x128`. In the installed `34.4.1.1011` serializer, the store
at `0x4bb0f81a` writes it before `NormalCut` and the signed member at
`0x130`. For termination modes 0, 4 and 6 there is no intervening UpToBody
pointer, and the typed `moFromEndSpec_c` follows those three words.
`BossMergeResult.py` ties the read to the exact persistent boss owner
and exposes the absolute byte span and member. It accepts only raw
values 0 and 1. The source of this field is the end object, not the
neutral Boolean operation. A false source value is compatible with a
separate solid. A true source value expresses an authored request.

The local rectangle offset-start path uses its existing complete
reader for the offset start object. That route proves a zero merge
word in its single-body scope. The up-to-plane route uses the resolved
prefix's typed end class and the indexed local end specification.
Other unsupported owner or reference paths remain held.

The established serializer trace is in
`re/solidworks/WriterResearch/Display/EndOwner.md`. The checked baseline
was `7467f4220b5fa878c675521ec0845996ab0292af065ceb19d8d5c061ef3fb0bd` with
guard snapshot `4a0bdd64abbba8659c31f9ebca841cb93c6e5f2c7ee7912316c593f4e1d96f8a`.
The case IDs below share the `solidworks:` prefix. All 420 tokens were
owned solely by training. The final column was excluded from derivation.

| Recipe | Derivation cases | Retained challenge |
| --- | --- | --- |
| Midplane | `015a92b38ff4d853`, `0ac04f172fd65296` | `0e0f87971e1bb013` |
| Offset-start | `044b54c379b1d618`, `067b0fe439e1816f` | `0b580d6fd64fe112` |
| Thin | `0425c8a6d4ee7d12`, `0919ef26e0514d1a` | `0f3e2ab1b476743e` |
| Two-direction | `033f11972200ba6d`, `0a26a10e099d331d` | `10921ddf01dfa3c6` |
| Up-to-plane | `0cbc9db880315a9f`, `0d74e6d77875625e` | `15341bd9cf2448f9` |

Native reopen gave 135 false and 21 true values across 156 comparisons.
The up-to-plane part contains both flag values on two different owners.
The normalized mutation check changed only the four-byte flag, which
reversed the projection. A word of 2 was rejected. No writes to native
files or captures were used for this probe. A paired fresh native
Merge Result toggle on the same styled boss remains unmeasured.
