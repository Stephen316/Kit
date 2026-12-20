# Overnight registry recovery

The registry isolates malformed result and ticket inputs by recipe. Inspect
Repairs/TicketErrors.json for the failing evidence and traceback. An unreadable
receipt cannot qualify a recipe. Guard, database and native ownership checks
remain in force.

Create PauseRepairs.json under the registry output to stop new dispatch and
integration passes after active work finishes. Remove only your own marker to
resume. A custom dispatcher agent command can exit 75 on temporary provider
unavailability. The dispatcher returns the attempt and checkpoints a 30 minute
cooldown in Repairs/ProviderRetry.json. The existing model and native call
limits still apply. The external command must protect edited workspaces.

A scratch registry with a truncated receipt and an independent rejection
recorded the first error and emitted the second ticket with zero charges.
This does not establish native conversion acceptance.
