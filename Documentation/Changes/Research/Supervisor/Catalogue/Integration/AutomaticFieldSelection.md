# Let the supervised field reader select an eligible rule

Use the existing `field_reads` list in the supervisor configuration.
Pin the automatic field reader at 3c62750fbd or a compatible revision.
Omit `slot` or specify `auto`. Retain the source path and hash, build,
reader root and revision, baseline and store. Supply the validation file
and its hash or use the supervisor's independent cohort.

The supervisor requires exactly one matching feature structure among
all eligible rules and two distinct training case digests for every
candidate. It checks the returned slot against the current report,
source and rule. Explicit slot requests retain their original selection.
Only the registered fields can be published as research observations.

The [process evidence](../../../../../../re/automation/Acceptance/AutoFieldSupervision/Evidence.json)
at 7007abca9a records a changed source, an unrelated part and a renamed
move-body input in one queue. The first two were held. The third receipt
was byte-identical to an independent invocation of the automatic reader.
No live capture or portable conversion was performed.
