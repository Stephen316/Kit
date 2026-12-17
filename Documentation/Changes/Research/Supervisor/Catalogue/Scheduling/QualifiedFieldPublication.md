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

At 386a7fe2c24b00a6b0900c186733b5171c943692 the completed follow-up
from #666 supplied validation digest
`2380e0a116ef65f4c251ea771564b8e3b07860abd95dcd049ca256802b2a06a5`.
All five projected values matched the reopened controls after unit conversion.
The hole diameter was 7.8 mm, X displacement 7 mm, scale factor 2.6
and revolve angles 90 and 45 degrees. A fifth request with a changed
source digest stayed held. Eight frozen rules lacked independent evidence.

- move-body receipt `15fbd4074e32bc431e88c132f932e91c871d1868ff395bf19c4566b630631321`
- revolve-two-direction receipt `32e59f967e8dbe5d30ebc1740f27b85d970ace7d74eb99ea44afcec3687184f6`
- hole-simple receipt `7ff1e105104ca0141bbc9f9224aae44de514303a1f3103565a53931a6b017112`
- scale-body receipt `4fe1eb18074abb13dfbfd5d29cc350c84a496b6294516c4badac4e5f808269d8`
