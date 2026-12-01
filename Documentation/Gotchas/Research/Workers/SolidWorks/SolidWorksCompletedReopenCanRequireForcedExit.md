# SOLIDWORKS completed reopen can require forced exit

The first partial annular reopen published its native model record
and requested ExitApp with zero open documents. The owned process
stayed alive through the configured 10-second and 20-second waits
and needed forced termination. The native process gate refused the
attempt even though the geometry and measurements passed offline.

Keep the completed model and failed lifecycle receipts. A separate
read-only retry can use the byte-identical final saved archive and
same gates after independent stock checks and process release.
The measured retry exited normally and required no replay of the
document's authoring, editing or restoration.

[Exact forced and normal reopen evidence](../../../../Changes/Research/Workers/SolidWorks/Verification/SolidWorksAnnularPartialNativeLifecycle.md)
