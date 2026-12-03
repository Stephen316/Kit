# Direct modern body appearance across save and reopen

The [replay](Audit.py) reads five digest-pinned Fusion archives with the SDK
at `73478d86b9e16d2384b2fbbab5fc0fffddc694bd`. It also binds fourteen
observations to six retained native stages, dispatches, tasks, and transports.
The [report](Evidence.json) lists exact IDs, per-role property digests and
typed changes, manager/body links, texture mappings, live appearance data,
and API bounding boxes. The private evidence root contains the recorded
artifacts named in the report. This directory contains no Fusion archives.

| Role | Initial split archive | Edited and restored saves |
| --- | --- | --- |
| Physical and structural | One body-selected physical asset with exactly two ordered and enabled aspect targets, structural then intrinsic | Physical instance and definition retained. The structural instance and aspect target remap together. Structural definition and full typed fields stay exact. |
| Intrinsic | One `PrismOpaqueSchema` asset named `Preparation endpoint cyan Intrinsic`, magenta | Instance remaps with the physical aspect edge. Definition, library, version, properties and UI name remain exact. |
| Active | Distinct body-selected `PrismOpaqueSchema` named `Preparation endpoint cyan Appearance`, cyan | Body reference and singleton manager visual vector remap together to a new unsuffixed Generic instance. The active asset is its exact `_Post2015` partner. Active definition and library remain exact. The active version GUID changes after the color edit and restoration. |
| Legacy alias | Absent | Exact `GenericSchema` asset and associated `RenderMaterialSchema` package addition. `generic_diffuse` equals modern `opaque_albedo` in each save. `generic_reflectivity_at_0deg` equals modern `opaque_f0`, 0.02 in both. |

The full role comparison finds only the physical aspect target remap, the
active version GUID, and the edited active `opaque_albedo` difference after
mapping instance identities. Edited albedo is yellow and restored albedo
exactly matches cyan. The Generic asset has identical definitions and all
properties except its color between the two saves. This is a paired-save
comparison. There is no independent witness for the alias's complete
initial materialization or a no-color-edit save's version GUID handling.

The manager remains `fusion:0:1001` and the selected body remains
`fusion:0:1140` throughout the split archive and its saves. Both typed
body reference groups keep the same manager. Their asset definition and
library fields agree with their respective resolved typed records. There
is one physical and one visual manager reference with count 1 each.
Package part names change. The component default physical value is empty
in the generated and split-save files. The body appearance map for faces
is empty. The visual group retains an empty name, rotation +0, scale 1,
and `UseCustomizedColor=False`. Its inactive custom-color cache changes
from cyan to opaque black in both saves.

Both saves add one body-linked layered texture mapping. Keys 2 and 3
point to ASM and procedural wood mapping nodes. Their typed boxes,
transforms, axis, origin and ownership links are recorded in the report.
Native appearance remains texture-free. These observed nodes must be
checked by field and owner in a version-specific verifier. Their presence
alone does not establish a general texture mapping or vendor default rule.

The two shared observations use source 0 on the body and all three faces.
All eight split observations use source 1 on the body and all faces.
Their active ID is the stable modern definition ID even when persisted
instances remap. The magenta intrinsic asset continues to resolve from
the physical record although it reports unused and is absent from the
API's one-entry appearance collection. The active asset reports used.
The body and all faces resolve to its ID. Thus visual source, API
inventory, usage, and raw `UseCustomizedColor` describe different state.

The stock source-1 contrast has an independently authored cyan display
appearance and unrelated off-white ABS intrinsic appearance. Its
component-default physical link selects a separate steel material.
Its live IDs, physical name and density, structural schema, intrinsic
finish, package libraries and complete asset inventory differ from the
split candidate. The same contrast archive brackets this diagnostic.
Neither it nor the generated shared source-0 run supplies a matching
independently authored source-1 control for publication.

All fourteen observations retain the direct `boundingBox` coordinates
and geometric cap trace from the original capture. The planned second
API accessor, `preciseBoundingBox`, has no recorded result in these
six stages. The saved mapping cache box is separate evidence. This
diagnostic edits an appearance color and does not provide held-out
two-driver geometry acceptance or qualify a public writer.

```text
python re/Fusion/SwarmSpanNativeAudit/SpanPreparation/DistinctModernAppearance/NativeSemantics/Audit.py --sdk <pinned-checkout> --evidence-root <evidence-root>
```
