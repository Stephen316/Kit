# Supervised SOLIDWORKS field publication

In a clean research checkout run `python -B re/automation/InferenceGrid/Authoring/SuperviseResearch.py CONFIG`.
Add an ordered `field_reads` list to the existing supervisor JSON. Each object supplies
the absolute `source` part path and its `source_sha256`, exact native `build`,
frozen `baseline`, rule `slot`, absolute exposure `store` directory and a clean
`root` checkout at `revision` containing QualifiedRead.py from #663.

For a separate validation run supply the absolute `validation` report path and
`validation_sha256`. Otherwise the supervisor waits for its own independent
cohort verdict and passes only qualified slots to the reader. A partially
held cohort can publish fields for a qualified slot. Missing, changed or
withdrawn evidence cannot authorize a new projection.

The reader rechecks disjoint cases and ownership in a separate process.
The supervisor serializes these reads, checks the output against the source,
revision, rule, validation digest and build, then renames the checked file
to Field-<digest>.json. Inspect each qualified_read worker in Supervisor.json.
A settled run can contain held requests. An interrupted attempt stays held
for inspection. Preserve Attempts.json and original inputs when investigating.
A published field receipt is limited to the named research rule. It provides
no whole-document, conversion or vendor acceptance.

## Measured process results

On 57b142b293 with explicit validation and 7af5e595ff with the supervisor
reading the completed cohort, the #663 reader at 2cdb98c367 produced
identical receipts for a 7.8 mm hole diameter. Both runs held a scale
request lacking disjoint evidence and a changed source digest. The second
run used the existing cohort result in prepare mode with no live admission.
Receipt SHA-256 was
`bc7ba9f094e9d9de64b0615caf7012f3add17ff8d9bd8819d4182a40a861a518`.
