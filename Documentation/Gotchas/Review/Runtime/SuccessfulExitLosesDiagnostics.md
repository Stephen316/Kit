# Successful CLI exit does not establish complete review

An exit status of zero can accompany an honest incomplete model review.
PR #303 review 6105973763 reported incomplete coverage after four successful source reads.
The coverage artifact recorded 28 required identities; three of the four accessed sources retained unread bytes.
The runtime previously discarded stdout and deleted temporary stderr after a successful exit.
Those artifacts cannot explain the model's stopping decision.

Inspect `Diagnostics.json` in the coverage artifact for new runs.
Compare turn events, process outcome, report availability and recorded delivery counts with the independently validated review report.
The metadata contains no raw event text. It distinguishes observable execution boundaries without asserting an unrecorded service failure.
A zero exit, completed turn or delivery count never substitutes for complete review or current-head approval.
See [the diagnostic change](../../../Changes/Review/Runtime/ExecutionDiagnostics.md).
