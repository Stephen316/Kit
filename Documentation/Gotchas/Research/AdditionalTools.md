# Additional tools can be present without a top-level tools list

In a local Responses fixture on Windows, Codex CLI 0.179.0 omitted the
top-level `tools` field. Both requests instead carried `additional_tools`
entries in the input array. Inspect the tool names in each namespace
recursively. Skip message data and retain no prompt or credentials.

The old projection command included `--disable multi_agent`, yet advertised
`collaboration.spawn_agent`. Changing only `--no-subagents` removed the
collaboration namespace. The [revised command](../../Changes/Research/ProjectionSubagents.md)
also removed sleep. Both commands still advertised `functions.exec`.
This establishes what the fixture advertised. It does not show which host
tools could execute or which tools a signed-in provider would offer.

Use an isolated home, a synthetic request and a local rejecting endpoint
with no credentials. Check both the original and restricted commands
against the same binary and schema. An empty top-level list cannot establish
isolation. Keep the [Windows operator gate](AdviceExecutable.md) in place.
