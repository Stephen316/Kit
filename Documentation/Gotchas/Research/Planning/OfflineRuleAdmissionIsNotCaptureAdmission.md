# Offline rule admission is not capture admission

A selected recipe can have retained rule evidence even when its selection is
`executable`. That decision means native owner admission and exposure checks
are still required; it is not a GapProgress offline decision. Configuring a
worker under `executable` is refused. Changing the selection to an offline
decision merely to launch a rule misrepresents its evidence and is not a safe
workaround. Configure the recipe under `rule_workers` instead. That adds a
distinct `offline_rule` job and leaves the capture decision untouched. See
[UnattendedGapCycle](../../../Changes/Research/Working/UnattendedGapCycle.md).

A job identity covers its gap, sources, reader, ranking rule and experiment. A new
part therefore repeats the experiments of every gap it shares, even when the
retained controls did not change.
