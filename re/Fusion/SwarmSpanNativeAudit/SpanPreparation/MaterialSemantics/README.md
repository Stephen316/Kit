# Body-linked material semantics in the circular span

`MaterialRecord` has four fields. In Fusion's strict auxiliary-bearing one-body
projection they represent a document-local identity, the physical material's label
(or definition UI name), positive finite structural density in kg/m³, and the
body's exact effective typed RGBA. The `physicalMaterial` reference selects the
physical asset and its density. The separate `visualMaterial` reference selects
the RGBA asset, with body custom color disabled. The body links exactly that
combined record through `DesignBody.material_id`. The neutral record has no
separate intrinsic appearance, finish, inheritance/source flag, texture,
supplier-library ID, material class, or thermal and mechanical property fields.
[Neutral record](../../../../../src/interchange/materials/MaterialRecord.py),
[strict material projector](../../../../../src/convert/adapters/Fusion/Native/Projection/ReadMaterial.py)

Model-only circular span preparation requires exactly one such material and the
reciprocal result-body graph. An absent, dangling, extra, or colliding material
identity is refused. A consistent neutral ID relabel preserves the same material
and body edge. An unsupported body attribute cannot introduce an inheritance
request. The independent physical name, SI density, and each binary64 RGBA channel
must match at strict readback. The projection creates a new local identity from
the native manager, physical asset instance, and **resolved active** visual asset
instance. The feature/body graph similarly relates the model's explicit
`OutputBodyIds` to the strict projection's inverse `final_feature_id`. These
comparisons follow verified edges while leaving stored ID differences visible.
[Span body admission](../../../../../src/convert/adapters/Fusion/Authoring/SpanAdmission/CheckSpanBody.py),
[result edge](../../../../../src/convert/adapters/Fusion/Authoring/SpanAdmission/CheckSpanEdge.py)

Preparation authors a shared intrinsic/body appearance for this bounded target.
It creates native material class, structural, and finish defaults through the
typed material schema. This is a target construction policy. It does not extend
the neutral input type. Fusion's separate typed `DocumentSpec` authoring and
strict version-one native-state paths carry a `MaterialSpec` with more fields:
class, type, mechanics, thermal, and finish. `MakeFusionDoc` exposes the same
compact material summary and retains the complete authoring spec in its metadata.
The version-one native profile derives its independent material spec from the
physical material's intrinsic aspects, then validates and persists the whole
native state. Version-two transferable prism graphs also retain typed native
state under their existing qualification. None of those transports makes native
source material metadata eligible for model-only span preparation.
[Typed authoring projection](../../../../../src/convert/adapters/Fusion/Authoring/MakeFusionDoc.py),
[intrinsic typed spec](../../../../../src/convert/adapters/Fusion/Projection/NativeMaterial.py),
[native-state writer](../../../../../src/convert/adapters/Fusion/Bridge/EncodeDocument.py)

The [six pinned archive observations](Evidence.json) include independently
authored stock inheritance and a cyan body override. Both controls have
1600 kg/m³ density and use the same physical asset definition. Their strict physical names are `Independent intrinsic cyan` for
the inherited stock archive and `Endpoint cyan feasibility` for the
body-override archive. The override's strict
material color is exactly cyan, sourced from the active asset with roughness 0.2
and surface color-space choice 0. Its intrinsic asset is off-white
`[0.963976232744, 0.963976232744, 0.954687171886, 1]` with roughness
0.264575131106 and surface color-space choice 1. In the native source-0 stock
control the active and intrinsic assets have different saved instance IDs but
equal typed color and finish. A retained in-memory attempt to edit its intrinsic
color instead changed the body's appearance source from 0 to 1. Its Fusion API
intrinsic and body IDs still compared equal while the body color changed and the
intrinsic color stayed stock. A matching color or API ID cannot establish
inheritance. The measured publication inheritance control and full material
archive gate remain in force.

The cyan and red preparation/restore pairs retain physical material name, exact
density and color, the body/feature IDs, and the typed active appearance fields in
this audit. The saved visual instance resolves through a `_Post2015` compatibility
partner, changing the projected material ID and its body link together. All six
strict native documents retain `fusion.read_only` through interchange JSON and
refuse model-only preparation and public F3D writing. In-memory destinations stay
unchanged. The independent model replay retains one successful coherent relabel
and eleven refusals for altered source custody, unqualified metadata, invalid
material links, or changed physical and visual fields. This is offline
correspondence evidence. It does not attest native publication, broaden admission,
or alter either writing guard.

With Python 3.14 and the locked SDK dependencies, replay against the clean
[revision and input pins](Inputs.json). The evidence root is a private directory
containing the named archive subpaths. No archive bytes are stored here.

```text
python re/Fusion/SwarmSpanNativeAudit/SpanPreparation/MaterialSemantics/Audit.py --sdk <pinned-checkout> --evidence-root <native-evidence-root>
```
