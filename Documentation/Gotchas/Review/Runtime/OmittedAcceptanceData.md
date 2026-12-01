# Omitted acceptance data

An acceptance filename filter did not classify `Measurements.json` or a neutral
`Results.json` as material when its diff was omitted or truncated. Those files
can contain mandatory native acceptance evidence without being linked from the
PR description. A selected code excerpt does not establish that the omitted
data was assessed.

Treat omitted or truncated non-source files as material regardless of filename
keywords. Complete planning inputs and exact trusted generated views retain
their existing independent proof requirements. Source-code excerpts remain an
explicitly scoped assessment, without a claim that omitted code was reviewed.

The production bundle process cases include measurement-named and neutral data
paths alongside selected code. Native process execution remains pending queue
acceptance. [Review evidence](https://github.com/TryUniCAD/Kit/pull/432#pullrequestreview-6130441433).
