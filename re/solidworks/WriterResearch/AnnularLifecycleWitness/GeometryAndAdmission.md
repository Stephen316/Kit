# SOLIDWORKS annular geometry and editable history

The public process audit at [81669d72aa](https://github.com/TryUniCAD/Kit/commit/81669d72aaf919e3950f9ab47a0a5bda9162117f) admitted three native archives for strict inspection. It published no file through the writer. Two historical P05 cases use a rectangular meridian and a sketch-defined revolution axis. The other archive is a separately authored blind extrusion of concentric circles. The 360-degree revolution and the circular extrusion each project one global B-rep body with four faces, four edges and four vertices. Those counts cannot distinguish the two feature histories.

| Immutable control | Native or source evidence | Public inspection boundary |
| --- | --- | --- |
| Historical P05 initial 360° | Native fresh reopen measured 1 solid, 1206.3715789784806 mm³ and centroid at (0, 0, 6) mm within tolerance | Four typed boundary lines. Native angle 360° and profile ID 26 observed. Axis ownership is absent from the typed operation, so the public revolution remains a native feature definition. |
| Historical P05 90° edit | Native fresh reopen measured 1 solid, 301.59289474462014 mm³ and centroid at (2.75868568, 2.75868568, 6) mm | Same ownership gap with native angle 90°. Global B-rep has six faces, twelve edges and eight vertices. |
| D19Annulus | Exact reviewed privacy-normalized discovery bytes. This evidence does not provide an independent native mass or an editable two-radius lifecycle. | Typed blind extrusion at 11.73 mm and two concentric circular markers at (5.371, -7.193) mm with radii 23.719 and 11.137 mm. Both circle markers project as construction geometry. Editable outer and inner loops are still unresolved. |

The full SDK and fresh-process CLI decode agreed on the compact projection
for all three controls. Strict design-only SDK output retained the same
compact feature, sketch, driver and body summaries, with geometry and
payloads omitted. The public SDK refused both modes before mutation on the
existing optional property-ownership gate. The CLI refused on native
feature records and created no destination. No promotion follows from
either refusal. The ordinary production authoring selector currently
qualifies a Front-plane line-loop blind boss. [Process evidence](PublicAdmissionEvidence.json) · [D19 control admission](../../v2026/ControlAdmission.md) · [Ordinary writer scope](../../../../Documentation/Changes/Solidworks/Construction/SolidworksMeasuredPartPublication.md)

PR #244 independently measured two one-sided **partial** rectangular
revolutions with authenticated archives and SP05.2 `34.5.2.0604` receipts.
Its evidence binds a selected line, sketch relations and a driving angle.
PR #247 owns its distinct thin-revolution cases. The present P05 build and
both prospective source authoring requests use `34.4.1.1011`. The P03
current-partition findings retain their exact prior owner scope.
[Principal revolve #244](https://github.com/TryUniCAD/Kit/pull/244) · [Thin revolve #247](https://github.com/TryUniCAD/Kit/pull/247) · [Partition #340](https://github.com/TryUniCAD/Kit/pull/340) · [Trimmed curves #343](https://github.com/TryUniCAD/Kit/pull/343) · [Owner graph #345](https://github.com/TryUniCAD/Kit/pull/345)

## Frozen geometry controls

For angle θ in radians, height h, inner radius r and outer radius R,
the volume is θ(R²−r²)h/2. For a forward sector starting at +X and
sweeping toward +Y, the centroid's transverse components are
`k·sin(θ)` and `k·(1−cos(θ))`, with
`k = 2(R³−r³)/(3θ(R²−r²))`. The reverse controls negate Y. The
centroid Z is h/2. The cap and curved side area is
`θ·[R²−r²+(R+r)h]`. A partial sector adds two radial end faces,
total area `2(R−r)h`. The full-turn circular extrusion uses the same
solid formulas at θ = 2π and translates the centroid by the common
circle center.

The existing P05 requests and their eight independent edit states were
reused exactly. The baseline pair changes radii, height and angle
together. The added matched pair keeps radii and height fixed across
full and partial sweeps, then reverses direction at the same partial
angle. The new concentric-circle pair also keeps radii and height
fixed. Its centered member shares the full revolve's nominal solid and
its offset member exercises the shared center. The forward partial
contrast can use the existing general catalogue. The reversed P05 and
the two-loop extrusion cases require dedicated native collector hooks.
The four observations remain prospective. [Frozen inputs and values](GeometryControlObligations.json) · [Existing P05 baseline and edits](AcceptanceObligations.json) · [Existing P05 collector](../../../../Documentation/Changes/Research/Encoder/Promotion/SolidworksAnnularLifecycleCollector.md)

## Candidate admission

A future rectangular-revolution candidate must preserve its actual
sketch plane, linked fixed construction axis, closed meridian, sketch
drivers, signed sweep and body creator. A future concentric extrusion
candidate must instead retain the actual two nonconstruction circular
loops, shared-center constraints, independently editable radii, blind
depth and producing extrusion. Both require source semantics and full
and design-only SDK parity, strict CLI agreement, no dropped source
facts, and fail-closed writes for changed or unmeasured archives. Native
source controls and new Kit-written candidates require independent
custody and lifecycle records. Compare body count, analytic geometry
and exact editable feature ownership, and measure every independent
edit, its restoration, the saved final state and a fresh rebuild
between two healthy controls.

The measured raw active partitions and ghost stream flags are recorded
separately. D19's ghost member is absent. Both historical P05 ghost
members are present. This does not establish a generation omission rule.
Keep the P05 axis reference, full/partial end framing, D19 construction
and loop flags, and omission behavior open until independently observed.
No broad curved or annular geometry fallback is qualified.

The audit is rerunnable using the pinned checkout and Git's immutable
source objects. The output contains only compact evidence, with no
opaque payloads or source-machine paths.

```powershell
python -B re/solidworks/WriterResearch/AnnularLifecycleWitness/AuditPublicAdmission.py --root $Pinned81669Checkout
```
