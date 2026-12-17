# SOLIDWORKS boss direction state

Confidence: partial for the supported generation-19000 boss scope.
`moEndSpec_c` stores `SingleEnd` as a signed 32-bit word at member
`0x08`, after the direction pointer. The authored BothDirections flag
is true for a raw word of zero. The first end type `0x0c` distinguishes
ordinary blind (0), up-to-plane (4), and symmetric midplane (6). The
loader sets `SingleEnd` to 1 for midplane. A second end condition is
meaningful in the two-direction form. In the retained form it is blind
(code 0) and owns its own display, native dimension ID and parameter.
The reverse flag uses member `0x8c`. Both switches use signed words.

Read the type-1 archive object associated with the requested feature,
then reconcile its raw header against the typed fields and active
owned displays. The existing scoped offset-start reader supplies the
complete owner when the generic typed graph holds the alternate start
branch. The earlier first-record corpus scan used a class-definition
marker. This route binds the end specification to its actual boss
owner, including a reused end class in an up-to-plane feature.

See the serializer trace in `re/solidworks/records/Serialize.md` and the
installed-build direction field in
`re/solidworks/WriterResearch/Display/EndOwner.md`. The checked baseline
was `7467f4220b5fa878c675521ec0845996ab0292af065ceb19d8d5c061ef3fb0bd` with
guard snapshot `4a0bdd64abbba8659c31f9ebca841cb93c6e5f2c7ee7912316c593f4e1d96f8a`.
The case IDs share the `solidworks:` prefix. All 477 tokens were owned
exclusively by training. The final column was excluded from derivation.

| Recipe | Derivation cases | Retained challenge |
| --- | --- | --- |
| P03 | `001a59d974105465`, `0bedc2efdef359a3` | `0f985fbf269ba2e8` |
| Midplane | `015a92b38ff4d853`, `0ac04f172fd65296` | `0e0f87971e1bb013` |
| Offset-start | `044b54c379b1d618`, `067b0fe439e1816f` | `0b580d6fd64fe112` |
| Thin | `0425c8a6d4ee7d12`, `0919ef26e0514d1a` | `0f3e2ab1b476743e` |
| Two-direction | `033f11972200ba6d`, `0a26a10e099d331d` | `10921ddf01dfa3c6` |
| Up-to-plane | `0cbc9db880315a9f`, `0d74e6d77875625e` | `15341bd9cf2448f9` |

Across 180 native comparisons, 30 owners had two directions, 24 had
midplane ends, and 24 used reverse direction. Isolated normalized
stream checks refused raw SingleEnd value 2 and a valid binary flag
that contradicted the saved termination or depth-owner state. No
archive was written or captured by this comparison. The retained
61 two-direction cases had no equal-depth base or configured edit.
Through-all-both and other alternate ends remain outside this scope.
