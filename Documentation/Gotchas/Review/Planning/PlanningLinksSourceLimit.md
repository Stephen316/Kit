# A new planning task can exceed the review source limit

The source snapshot for `Documentation/Planning/Links.json` grew from
159,900 to 160,810 bytes when the desktop trial grouping task added an
`ExtraTasks` entry. The full-source reviewer uses a per-source limit of
160,000 bytes. It omitted the input and could no longer reconstruct the
generated planning views from the visible change.

Record bounded child claims in the owning backlog when they only depend on an
existing tracked task. The generated claim view reads those entries. Keep the
native project claim linked to the delivery pull request. Use a separate
planning change to reorganize a large source if new structured scope links
require more room.

See the [review compatibility failure](https://github.com/TryUniCAD/Kit/actions/runs/47452737223/job/145458398240)
and the [trial grouping claim](../../../Maintenance/ConversionBacklog.md#a08h-trialgroupedfreshreopens).
