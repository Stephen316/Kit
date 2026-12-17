# Mixed-cohort native variant admission

Mixed cohorts can retain a small failing variant among otherwise passing queued batches.
The earlier majority-dominated cohort rule allowed those failing batches to continue consuming native time.
This candidate adds per-batch holds at the controller claim boundary.
The hold binds the completed-report token, source pin, job identity and sealed definition hash.
Held jobs remain queued with zero new attempts; definitions, attempt budgets and accounting are unchanged.
Passing batches and decoder pools continue.
If every remaining native batch is held, the cohort supersedes at a measured idle boundary and passing work can refill.

A mixed batch containing a held variant is held as a whole.
The guard does not rewrite it to remove cases.
Passing-only batches continue, and a new passing-only cohort can replace a fully held remainder.
The immutable hold receipt records why work is parked.

The guard publishes a visible `held_variants` list with counts, source and reason.
An excluded variant returns only after a source-bound native repair canary on a clean pin containing its declared fixes.
Historical passing observations cannot qualify another source pin.
An accepted canary enables the existing successor selector for that exact repaired source.
Failed canaries retain exclusion; new majority rejection revokes repair acceptance.
Canaries defer during serial probation or insufficient memory without blocking ordinary passing captures.
They retain the existing fresh-process, disk, mutex and measured-memory controls through seven workers.

The local candidate combines core `89b9313db` and PR #572, without #571 or #574.
The ready core bundle and source remain unchanged.
The full relevant local suite passed 215 checks with zero failures.
Affected gate checks additionally verify mixed-case progress, unchanged definitions, restart holds, visible status and serial probation continuity.
The exact combined guard transformation compiles while retaining custody, source selection and measured host recovery.
Native regression acceptance and live deployment remain unrun by this worker.
