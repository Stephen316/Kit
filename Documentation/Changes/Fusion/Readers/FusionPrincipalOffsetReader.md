# Read circular offset-start extrusions on principal frames

The strict Fusion SDK reader and `kit decode` accept the measured XZ and YZ cases from the signed circular offset-start campaign. The sketch must be supported by the component's selected principal origin plane. The supported extrusion creates one solid from one full circle, with explicit start offset, positive unequal side distances and zero taper. Existing XY admission continues to use its original checks.

The reader preserves the actual support frame, signed offset and separately owned extent and taper parameters. It validates the saved frame through the plane selection and ownership graph, verifies the world-space body against the saved and live geometry records, and measures the expected world centroid and inertia against the native cache. The strict result retains the source material, analytic topology and editable parameter references for inspection.

```sh
kit decode PrincipalOffset.f3d --output PrincipalOffset.json
```

The SDK equivalent is `convert.open_document("PrincipalOffset.f3d")`. Inspect the sketch support in `Document.support_planes` and the extrusion's parameter references in `Document.feature_timeline`. The output retains `fusion.read_only`; the public conversion and native writer routes still refuse these documents.

The [offset campaign](../../../../re/Fusion/OffsetStart20261127/README.md) records independent measurements from Fusion 2706.1.17, including separate saved edits and held-out parameter combinations. The [XY reader](FusionOffsetStartReader.md) and [draft compatibility record](FusionReaderCompatibility.md) document the predecessor scope. Arbitrary planes, combined taper and nonzero offset, other operations and output-side native qualification remain separate work.

The offline research CLI replayed the pinned XZ `holdout_a_edit_offset` and YZ `holdout_c_restored` source files against predecessor `a0ef4d2e03`. Both retained the original strict identity-placement refusal. The [cross-process integration cases](../../../../tests/Convert/Integration/Fusion/SemanticClosure/OffsetFrameProcessTests.py) compare the strict SDK and CLI on those same immutable sources, restore the serialized document, and confirm a refused native destination is left unchanged. These checks cover source reading and inspection only.

The initial composed implementation replayed 139 committed archives through the deterministic offline CLI. All 109 XY neutral document hashes matched the predecessor, and all 15 XZ and 15 YZ files passed strict reading. The six measured frame groups include 20 held-out saves. The comparison checked 2,780 source bindings, geometry, material, and receipt observations. The research output retains its unqualified status. A 24-case integration run also passed on CPython 3.14.6 and pytest 9.1.1, including encoded profile-sheet transform and wrong-driver owner rejections. Fresh target application measurements remain required for native writing.

The [pinned replay and comparison](../../../../re/Fusion/OffsetFrames20261201/README.md) repeat all 139 strict reads at reader code `de19c73060bed5461883ad5f9efbdec9c32a5ed9`. The package contains byte-identical production SDK source for that result. The same reader code also passed 97 existing offset and draft-frame integration cases on pytest 9.1.1. The updated principal-frame and export guard checks join the existing complete integration suite.

The final composed reader and test source passed all 56 cases in the offset and semantic closure integration suites on the same runtime in 162.50 seconds.
