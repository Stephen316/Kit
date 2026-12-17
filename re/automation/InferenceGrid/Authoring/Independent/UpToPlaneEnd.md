# SOLIDWORKS up-to-plane boss reference

Confidence: partial. The reference is decoded from generation 19000
`Contents/Config-0-ResolvedFeatures`. Independent retarget and rename
controls have yet to run. The parser is scoped to the ordinary local
single-direction `moICE_c` join and rejects fixed depth, drafts, unused
second-direction references, and transformed or external references.

`moEndSpec_c` has first end type 4, second end type 0, and absent depth
`moDisplayDim_c` pointers. Its first `suObArray` at member `0x28` contains
one `moPlaneRef_w` instance. The wrapper's `f58` is an inline
`moCompRefPlane_c` with local `moUnitComponent_c` ownership. Its `ff0`
(`moFRData_c`) holds the native ID of the datum in `f00`. The wrapper's
`fd0` and `fe8` are the metre-space point and unit normal. Confirm the
ID resolves to the current source's nonprincipal plane with matching
geometry. The name belongs to the resolved plane, independently of the
stored reference. The second direction has an empty `suObArray`.

The existing serializer trace records both directional arrays and the
absence of a dimension pointer for end modes without a scalar. Its
assembly order is documented in the loader findings under
`re/solidworks/records/Serialize.md` and the installed build ownership
notes under `re/solidworks/WriterResearch/Display/EndOwner.md`.

The comparison used the read-only frozen baseline
`7467f4220b5fa878c675521ec0845996ab0292af065ceb19d8d5c061ef3fb0bd` and guard
snapshot `4a0bdd64abbba8659c31f9ebca841cb93c6e5f2c7ee7912316c593f4e1d96f8a`.
The 132 archive, operation, checkpoint, and resolved-stream tokens were
owned exclusively by training. Derivation used `solidworks:0cbc9db880315a9f`,
`solidworks:0d74e6d77875625e`, and `solidworks:15341bd9cf2448f9`.
`solidworks:1bc9a9d213c32b00`, `solidworks:207b709c11153aa1`, and
`solidworks:211578ea113261b4` were reserved from derivation before replay.
Each case included seven native saves. All 42 reported the selected
plane and absent fixed depth. The source pin and blind seed controls
were refused. These are retained comparisons on SOLIDWORKS 34.4.1.

Every retained case selected the same `EndPlane`, ID 41. The code reads
that identity from the reference. The controlled two-datum switch and
rename outlined in `ExperimentPlan.REFERENCE_CONTROLS` remain necessary
to establish coverage across changing target identity.
