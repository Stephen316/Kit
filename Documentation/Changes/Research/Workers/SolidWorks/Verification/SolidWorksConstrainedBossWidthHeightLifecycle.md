# Measure the P03 width and height in SOLIDWORKS

The source-order P03 candidate passed independent width and height edits in
SOLIDWORKS 2026 SP04.1 build 34.4.1.1011. The candidate SHA-256 was
`29b581feaf693b2a5e38e2f8bac70d2f3ab2b7f3f4f56be104e64701e0c0a62a`.
The measurement retained both healthy stock controls and ten distinct,
normally exited application processes with empty document inventories.

| Driving parameter | Baseline | Edited | Restored |
| --- | ---: | ---: | ---: |
| Width (mm) | 40 | 41 | 40 |
| Width probe volume (mm³) | 8,000 | 8,200 | 8,000 |
| Height (mm) | 20 | 23 | 20 |
| Height probe volume (mm³) | 8,000 | 9,200 | 8,000 |

The width edit moved centroid X from 20 mm to 20.5 mm. The height edit moved
centroid Y from 10 mm to 11.5 mm. The other centroid coordinates remained
constant. Both measurements agreed with the independent native source references.

Each edit started again from the exact candidate bytes. SOLIDWORKS saved
both the changed and restored states. Each fresh reopen rebuilt the expected
state. The sketch retained four entities, seven constraints and two
dimensions. The candidate's measured feature tree remained stable.

The pinned SDK revision `c0a401a607759fb0c2589647c2a22af65ebb7ce1` read the
four saved variants in fresh processes. Default strict reads returned three
Parasolid payloads and projected B-rep. Explicit model-only reads returned
without B-rep or payloads. These observations apply to these four saves.

An earlier width attempt measured the same states but required forced
process cleanup. It remains rejected and has its own receipt. The successful
run used the previously measured direct COM launcher, which observed each
normal exit through the retained process handle.

Independent held-out behavior, whole-source preservation, operation identity,
and public writer qualification remain open.

[Measured states, process chronology and byte digests](../../../../../../re/solidworks/measurements/2026/P03WidthHeightLifecycle.json) ·
[Forced exit gotcha](../../../../../Gotchas/Research/Workers/SolidWorks/SolidWorksSaveCanRequireForcedCleanup.md)
