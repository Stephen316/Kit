# Repair conflict recovery

Run RepairIntegrate.py with the existing arguments. An unmerged Git index
records the ticket, exact owner revision, accepted candidate and conflicting
paths in Repairs/Conflicts. Subsequent passes skip that combination before
allocating an integration checkout. A changed owner or candidate retries it.
Transient failures without unmerged files remain retryable. Conflict evidence
never promotes a repair or satisfies replay, review or capture gates.

Three process runs against a disposable Git repository produced one conflict,
no duplicate on unchanged inputs and a second conflict after the target
changed. This exercise used no native application or remote push.
