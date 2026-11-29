# A shared register edit can exceed review coverage limits

A small repair appendix changed the 178,897-byte automation register on PR #381.
The reviewer reads complete snapshots with a 160,000-byte limit, so it could not supply that changed register.
The same register is a trusted planning generator dependency.
Its unsupported change also prevented exact generated-output reconstruction from qualifying the large board files.

Keep the shared register byte-identical when the bounded task belongs in an existing focused change entry.
Retain the complete task ID, ownership, session, dependencies, branch, PR, exit and unfinished requirements in that focused record.
Point the explicit planning task at the record and regenerate the views.
This preserves the task while keeping the unchanged shared dependency eligible for trusted reconstruction.

The [task record](../../../Changes/Research/Supervisor/Catalogue/SolidWorksRpcAttemptHistory.md#bounded-task-register) retains the original appendix and its historical revision.
The native failed report on code revision `6ace52426b895d550f4a10813e359e8734ddabfa` states that review preparation exceeded the encoded input budget.
The local replay independently found incomplete coverage; it did not reproduce that exact service overflow.
