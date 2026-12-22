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
