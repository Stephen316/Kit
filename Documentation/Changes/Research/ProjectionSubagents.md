# Restrict projection advice to one agent

The [supervisor](SupervisedProjectionAdvice.md) requests `--no-subagents`
and disables `multi_agent_v2` and `sleep_tool` for projection advice.
The general investigator command stays unchanged. The [dispatch check](ProjectionDispatch.md)
reconstructs the same restrictions on replay. Preserve prior records and
their charges. Never edit an older command to make it satisfy the new check.

A Windows loopback comparison using CLI 0.179.0 found eleven advertised
tools on the previous command and three on the revised one. Subagent
creation and sleep disappeared. [Nested tool declarations](../../Gotchas/Research/AdditionalTools.md)
still include execution, wait and asynchronous input. Keep live dispatch
disabled. No model or native application was invoked.
