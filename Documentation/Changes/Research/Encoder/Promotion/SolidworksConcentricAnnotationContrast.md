# Capture an isolated radial annotation move

This SOLIDWORKS discovery contrast starts from the immutable, verified
final-restored archive of the published concentric discovery collector.
It targets the outer driving radius on the active ConcentricProfile sketch.
The requested displacement is +2.5 mm in sketch X and -1.25 mm in sketch Y.
The native sketch transform converts the offset to model coordinates before
calling the official annotation API. The original source and held-out request
remain independently pinned.

The first owned process checks the stock control and reads the native outer
and inner annotation positions, dimension value, driving state and attached
outer segment. It moves only the outer display annotation, saves the changed
part, restores its original position, rebuilds and saves a second part. The
next owned process independently opens, measures, rebuilds and inspects
both saved parts before measuring the trailing stock control.

The verified receipt needs the actual native outer arc binding, the expected
text displacement and restore, an unchanged inner annotation, and the same
two-circle sketch, blind extrusion and analytic measurements at every stage.
Missing native attachment readback or a position that snaps away from the
requested offset is an unsuccessful observation. The position and geometry
are verified separately. [Official sketch annotation example](https://help.solidworks.com/2023/english/api/sldworksapi/Traverse_Annotations_Example_CSharp.htm) · [Position readback](https://help.solidworks.com/2022/english/api/sldworksapi/SolidWorks.Interop.sldworks~SolidWorks.Interop.sldworks.IAnnotation~GetPosition.html) · [Attachment limitations](https://help.solidworks.com/2023/english/api/sldworksapi/SolidWorks.Interop.sldworks~SolidWorks.Interop.sldworks.IAnnotation~GetAttachedEntityTypes.html)

## Prepare and verify

Use the published concentric discovery packet from revision
`dd53f8a7c7dd5bf6174bb9b3ee9a5ce77b4b6ee3` after its own native lifecycle has
passed. Retain the original receipt files and source archive. Give the
annotation collector the exact original packet SHA-256. Use unused private
paths outside the checkout. The collector renders a private extension of the
published catalogue owner and leaves the original packet intact. The verifier
reconstructs that prior overlay using the exact published concentric capture
source from Git. New annotation runs pin their current collector sources
independently.
[Original discovery collector](SolidworksConcentricSourceCollector.md)

```powershell
$Collector = 're/solidworks/WriterResearch/AnnularLifecycleWitness/ConcentricAnnotationCollector.py'
python -B $Collector render $OfflineOverlay
python -B $Collector prepare $NewPrivateRun --prior $VerifiedDiscovery --prior-pin $DiscoveryPacketSha
python -B $Collector check $NewPrivateRun --prior $VerifiedDiscovery --prior-pin $DiscoveryPacketSha
python -B $Collector collect $NewPrivateRun --prior $VerifiedDiscovery --prior-pin $DiscoveryPacketSha --host $FreshHost
python -B $Collector verify $NewPrivateRun --prior $VerifiedDiscovery --prior-pin $DiscoveryPacketSha
```

Only the designated owner with the pinned `34.4.1.1011` installation
runs `collect`. It reuses the established native process owner and per-phase
mutex. The initial discovery source must have three clean owned exits. The
new evidence requires two distinct later lifetimes and binds both receipt
chains and all archive hashes.

Offline checks rendered the published source overlay twice, parsed the
PowerShell and C# sources, and checked command assembly for both new phases
without launching Windows PowerShell or SOLIDWORKS. All 18 C# sources compiled
against the installed 34.4.1.1011 managed reference assembly. The SOLIDWORKS
process list stayed unchanged. The native displaced and restored observations
remain pending.
Neither source collection nor offline inspection qualifies a Kit writer.
