# Replay original projection inputs after comparison

Use the existing [reservation](ProjectionReservations.md) and
[scoring](ProjectionScoring.md) commands. Create a fresh reservation with
the current code before collecting private evidence. Preserve previous
reservations and exclusions. There are no new arguments.

Reservation stores each exposed archive's recipe, report hash, strict
document hash, candidate document hash and recovered and preserved input
lists in `frozen.training.originals`. After comparing the private cases,
the scorer reopens the exposed files through the same pinned reader,
applies the candidate to copies and checks the measured parents. It
requires the entire training result to match the frozen record. The
publication transaction checks the original catalogue, manifest, report
and archive hashes again. Changed evidence prevents a new score.

Read `original_replay` alongside `projection_review`. Counts describe
input lists across distinct exposed saves, including repeat saves. A
matching replay can accompany a held private comparison. The indirect
plane path never proves a direct reference. Original documents and
production reader behavior remain unchanged.

On Windows at bf2df9f, two process runs replayed nine exposed recipes
and 18 saves. They recovered 22 input lists and preserved 48. A changed
candidate digest and a late archive change prevented publication.
The normal exclusion check refused reused streams. To exercise the
post-comparison path, an isolated fixture substituted the private
verification result and cohort identities. The original controls used
real pinned archives. Fresh and resumed working reads at a8af48a7f7
matched both document hashes on all 18 files after normalizing only
the source path. No independent or native acceptance was measured.
