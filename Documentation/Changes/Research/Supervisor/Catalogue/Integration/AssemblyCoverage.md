# Reconcile assembly dependencies before settlement

When assembly_reads is enabled, the supervisor publishes Dependencies.json
and an assembly_dependencies worker result. A separate reader process inspects
native definition IDs against pinned siblings even for refused assemblies.
For published assemblies the check verifies both original reads, the document
identity, configuration and linked file hashes. Missing or unpublished
dependencies hold the result. A settled run may have held workers.

To audit a previous run without changing its state, use a clean checkout of
the original reader revision and the original config alongside its results.

```sh
python -B re/automation/InferenceGrid/Authoring/AssemblyCoverage.py --revision SUPERVISOR_SHA --config RUN/Config.json --reader PINNED_READER --output NEW_REPORT
```

Exit 3 indicates incomplete coverage. A changed config failed without output.
The [six-assembly audit](../../../../../../re/automation/Acceptance/AssemblyCoverage/Evidence.json)
confirmed 97 links including five assembly references. Eight references
lacked files and 49 were available only in the unpublished V8. A separate
two-assembly supervisor run confirmed two links and held the V8 with all six
missing references reported. Counts cover definitions in readable native
rosters. A failed native scan is held with unknown coverage. File identity
does not qualify feature semantics or native conversion.
