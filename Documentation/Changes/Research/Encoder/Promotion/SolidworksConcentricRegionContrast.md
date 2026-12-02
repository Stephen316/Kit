# Capture the native annular region selection contrast

This separate discovery operation starts from the exact final-restored
archive and native receipts of the previously published concentric
whole-sketch extrusion. It first saves a rebuilt whole-sketch control.
On the same active document, it asks SOLIDWORKS to select the shaded
annular region and set that selected object on the existing extrusion.
The sketch, support, feature order, two radii and blind depth are held
fixed for this comparison. The reversed-order held-out source stays
sealed and outside this request.

The native sketch exposes regions through `GetSketchRegions`. The
collector takes the uniquely identified two-loop region through
`ISketchRegion.Select2`, records the mark and actual selected owner,
and uses the managed `IExtrudeFeatureData2.Contours` property and
`ModifyDefinition` on the existing boss. It reopens selection access
to independently read the accepted member. A successful modification
return alone cannot qualify the contrast.
[Native region selection](https://help.solidworks.com/2014/English/api/sldworksapi/SolidWorks.Interop.sldworks~SolidWorks.Interop.sldworks.ISketchRegion~Select2.html) · [Native extrusion contour readback](https://help.solidworks.com/2023/English/api/sldworksapi/SolidWorks.Interop.sldworks~SolidWorks.Interop.sldworks.IExtrudeFeatureData2~Contours.html?format=P&value=)

The verifier traces both native loop roles and each coedge's sense
relative to the edge and underlying circle. It checks full-circle
span, co-centered radii, opposite oriented uses, the actual owner
and both driving radius values. The probe preserves separate
evidence for the whole-sketch and region cases. If the licensed
application rejects selection or already reports a region for the
whole-sketch control, keep the observation with status
`selection_unresolved` and leave the depth comparison pending.

Only a positive live selection distinct from the whole-sketch owner
can save the region and its depth-only derivative. The baseline uses
16.5 mm depth, one solid, volume 3421.194399759285 mm³ and centroid
(0, 0, 8.25) mm. The independent 21.625 mm derivative uses the same
two radii and region. It should have volume 4483.838114836032 mm³
and centroid (0, 0, 10.8125) mm within the declared tolerances.
A later owned process fresh-reopens every saved state and verifies
the same binding after rebuild. The two processes retain clean exits,
stock measurements and an immutable receipt/archive hash chain.
[Frozen request](../../../../../re/solidworks/WriterResearch/AnnularLifecycleWitness/ConcentricRegionRequest.json)

## Operator sequence

Use the verified discovery packet published from revision
`dd53f8a7c7dd5bf6174bb9b3ee9a5ce77b4b6ee3` and its exact packet digest.
Prepare this separate operation after discovery native verification and
before the held-out capture. Use fresh private outputs outside the
source checkout. The renderer uses the published #440 package at
`7df5d5f357d373bf7dd1336870663f1455128aa8` with the original catalogue
launcher, owned Windows job and native mutex.

```powershell
$Collector = 're/solidworks/WriterResearch/AnnularLifecycleWitness/ConcentricRegionCollector.py'
python -B $Collector render $OfflineOverlay
python -B $Collector prepare $NewPrivateRun --prior $VerifiedDiscovery --prior-pin $DiscoveryPacketSha
python -B $Collector check $NewPrivateRun --prior $VerifiedDiscovery --prior-pin $DiscoveryPacketSha
python -B $Collector collect $NewPrivateRun --prior $VerifiedDiscovery --prior-pin $DiscoveryPacketSha --host $FreshHost
python -B $Collector verify $NewPrivateRun --prior $VerifiedDiscovery --prior-pin $DiscoveryPacketSha
```

Only the designated owner with the exact `34.4.1.1011` installation
runs `collect`. Preserve the source and both receipts even if selection
is unresolved. If the interpretation passes, compare the exact
Config/Resolved ownership and the `f5d8`, `f598`, `d5c0`, `f3e8` and Boss
chooser fields of the fresh saves. No emitted wire classes or cache
layout are inferred here. [Open contour grammar](../../../../../re/solidworks/WriterResearch/AnnularBoss/EmptyContourCaches.md)

Two offline renders matched across all 43 overlay files. PowerShell syntax,
both owned command shapes, and refusal of a wrong or unmeasured discovery
packet passed. The designated owner also compiled all 18 managed sources
against the exact 34.4.1.1011 installed interop without starting SOLIDWORKS.
Native selection behavior,
settled region persistence and writer qualification remain pending.
