# Prose status corrections change generated planning data

A documentation-only register correction can appear unrelated to generated planning files. The planning builder also parses prose task claims and status language. Updating a delivered task from active to complete changes its claim and task records and board data.

PR #367 initially carried the register correction without regenerated views. Its native candidate failed the valid reconstruction process case because the trusted generator could not reproduce the stale baseline bytes. A locked freshness check reproduced five stale outputs.

Regenerate with the locked planning builder after editing an owning register, commit all derived outputs with the inputs, and verify freshness before the reconstruction process checks. Preserve the exact before/after comparison and refusal controls; a valid-fixture failure does not authorize relaxing provenance checks. [Revision-bound repair evidence](../../../Changes/Research/Automation/RegisterFreshnessVerification.json)
