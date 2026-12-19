# Registry repair worktrees can exceed Windows path limits

A plain Git worktree checkout can fail under a temporary repair directory.
The registry owner tree contains nested evidence paths that exceeded the
default Windows filename limit during the repair smoke run. Git exited
with status 128 before the agent could run.

The [repair worktree helper](../../../../../re/automation/RepairVerification.py)
sets `core.longpaths=true` per Git invocation. This keeps the setting scoped
to the repair processes and allows the checkout to include the owner evidence.
