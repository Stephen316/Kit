# Failure indexes can exceed the generic record limit

Expected: the generic private-record writer can persist the complete failure index.

Observed: combining retained capture cohorts exceeded its 1 MiB canonical-record limit.
The investigator stopped before publishing the expanded failure index.

Store each failure group in its own bounded record.
Keep only opaque group handles in the index.
Use the investigator's atomic 16 MiB writer for larger auditable tool records.
Keep bounded reads, duplicate-key rejection, structural validation, and nonfinite-number rejection.
Preserve earlier records and charges when a write fails.
