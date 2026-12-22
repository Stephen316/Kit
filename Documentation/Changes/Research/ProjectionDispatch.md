# Verify the recorded projection advice command

Follow [supervised projection advice](SupervisedProjectionAdvice.md).
On initial publication and restart, the supervisor's advice process now
reconstructs the full provider command from the approved path, decision
folder and fixed Terra route. It compares all arguments and metadata in
`ProviderDispatch.json` and checks the charge's service tier and fast mode.
An inconsistent record holds the recommendation. Retain the charge and
investigate the original ledger before considering another call.

This comparison assumes trusted local storage. It does not attest to the
operating system process, its login or the tools offered by a live model.
Keep [Windows dispatch disabled](../../Gotchas/Research/AdviceExecutable.md)
until isolation and authorization are established.

## Windows replay

At `d1b1236514`, all ten altered records still produced a recommendation.
The [dispatch replay correction](../../Gotchas/Research/AdviceDispatchReplay.md)
at `cad0010e6f` refused all ten and passed eleven existing advice scenarios.
Eight supervisor scenarios ran twice. An unchanged recommendation reused
its one charge. A modified sandbox argument held the restarted decision
without another call. The matched training comparison used zero calls.
The provider was a compiled local fixture. The two investigator files are
byte-identical at `248e62e9d0` after incorporating an unrelated collector fix.
