# Collect concentric-circle SOLIDWORKS sources

The research collector authors two independent Front-plane sketches with
nested circular boundaries and a one-sided blind boss. Both requests
use radii of 3.25 and 8.75 mm and depth of 16.5 mm. Discovery creates the
outer circle first at the document origin. The held-out case creates the
inner circle first at (4.125, -2.75) mm and stays separate from discovery.

Each case selects the actual segment when creating each radial display
dimension. The reported native segment IDs, fully qualified dimension names,
driving state, annotation location and returned attachment IDs let later
analysis distinguish radius, segment insertion order and annotation ownership.
An unavailable attachment projection stays explicit in the receipt. The
collector records annotation positions as returned by the native API and
creates no annotation-only moved save.
[Frozen cases and one-factor edits](../../../../../re/solidworks/WriterResearch/AnnularLifecycleWitness/ConcentricCases.json)
· [Native radial dimensions](https://help.solidworks.com/2016/English/api/sldworksapi/SOLIDWORKS.Interop.sldworks~SOLIDWORKS.Interop.sldworks.IModelDoc2~IAddRadialDimension2.html)
· [Attachment readback behavior](https://help.solidworks.com/2023/english/api/sldworksapi/SolidWorks.Interop.sldworks~SolidWorks.Interop.sldworks.IAnnotation~GetAttachedEntityTypes.html)

Three fresh owned processes separately author, edit and reopen each case.
The edit process saves an unchanged rebuild control, changes and restores
each of two radii and the blind depth independently, and saves after the
last restoration. The final process checks each saved edit and both
controls before and after rebuild. The verifier checks the actual sketch
support, region and section area, circle centers, owned dimensions, blind
extrusion parent and settings, solid count, volume, area, centroid and
the two healthy stock readings. It verifies save hashes, receipt links
and native process creation and exit evidence.

## Offline preparation and designated native owner

Use a clean checkout containing the collector and choose two unused,
short private directories outside it. Each prepared packet records the
exact repository revision, normalized intent, and a published launcher
revision available to fresh clones. It records SOLIDWORKS build
`34.4.1.1011`, image pin, and all rendered source hashes. The overlay
reuses the existing catalogue launcher, native-owner mutex, Windows job,
and receipt fields. The generic catalogue has no two-circle recipe,
so these phases currently run as an explicitly selected owned operation
outside catalogue job submission. Keep the held-out packet separate from
the discovery correlation run.

```powershell
$Collector = 're/solidworks/WriterResearch/AnnularLifecycleWitness/ConcentricCollector.py'
python -B $Collector prepare $Discovery --case same_solid_circle_extrusion
python -B $Collector prepare $HeldOut --case offset_circle_extrusion
python -B $Collector check $Discovery
python -B $Collector check $HeldOut
python -B $Collector collect $Discovery --host $PrivateFreshProcessHost
python -B $Collector verify $Discovery
```

Only the designated owner with the exact installed build may use
`collect`. Run collection on the held-out package separately after the
discovery rule and evidence are frozen. The private host JSON follows
the existing `fresh_process` catalogue settings. A failed native attempt
retains its capture files. Prepare a new directory for the next attempt.

The offline verification renders both exact cases and parses the
generated PowerShell launcher and the changed C# source. It exercises
the existing Python launch command with an intercepted process boundary.
The 17 collector sources also compiled against the installed 34.4.1.1011
managed reference assembly. The SOLIDWORKS process list stayed unchanged.
The exact native lifecycle measurements remain pending.
The packet produces independently authored research sources. It grants
no acceptance to the Kit reader or writer.
