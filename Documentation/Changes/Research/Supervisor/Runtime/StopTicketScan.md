# Stop historical ticket scans during registry handoff

The existing output `Stop.json` interrupts historical case enumeration
between files. An interrupted scan discards its partial cache and keeps
the published ticket index. Once ticket publication starts it finishes
as a group, with the index written last. Stopped finalization publishes
the summary without starting another scan or scheduling more learners.
A stop observed during the final scan leaves unfinished work pending and
withholds the drained catalogue. Active work can still delay shutdown.

In an offline process replay a stop during enumeration preserved all five
published files and the previous two cache entries. Resuming indexed all
seven entries. A separate retained linear-pattern replay reported partial
in both stopped and drained runs. Only the drained run published the
scalar runner. Live handoff with this revision remains unverified.

See [handoff delays](../../../../Gotchas/Research/Supervisor/Runtime/StopDuringTicketScan.md).
