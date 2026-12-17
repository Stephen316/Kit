# Settled guard checkpoint owns generated successors

The combined deployment lists the cohorts present at installation. The running guard appends each new sealed successor and its progress counters to Status.json. On the reviewed runtime, the deployment ended at Run11 with counter 289. The settled checkpoint also contained Run12 through Run15 and counter 1603.

When restoring the guard after an owner drain, read the settled checkpoint, verify its source and sealed cohort hashes, and preserve its counters and settled states. Drop ended process adoption records. Refuse an incomplete checkpoint. The discovery-default process check exercises this difference against the live records read-only.
