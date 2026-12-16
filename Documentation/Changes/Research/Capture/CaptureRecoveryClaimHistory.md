# Capture recovery claim history

The [planning links](../../../Planning/Links.json) hold concise claims for
owned attachment recovery, the startup retry profile and the serial capture
run. The following values preserve the displaced details exactly. The IDs,
owning records, dependencies, project items and delivery links stay in planning.

```json
[
  {
    "Id": "SolidWorksSerialTen",
    "Verification": "At 1940c5dbc6ca110be8a48e783889ff5ecdf0d4a5 all 10 serial executions finished; 20 generated candidates passed native semantic/edit/reopen comparison, 20 native-built controls failed saved-edit reader semantics, 40 edit/save/reopen cycles completed, all 10 control pairs healthy; one reader PID, one initialization, 10 requests, exit 0; all 20 failed controls trace to BODY_MATCH; archive and source attestation in re/solidworks/measurements/2026/SerialTen20261203"
  },
  {
    "Id": "A08-OwnedAttachRecovery",
    "Name": "Per-group recovery for owned catalogue attachment failures",
    "Agent": "T3 Code owned attach recovery worker",
    "Runner": "OpenAI",
    "Exit": "Controlled process recovery and refusal scenarios plus current-head CI and actual configured approval",
    "Blocker": "Native canary prohibited by operator hold; deployment and merge-queue acceptance remain separate",
    "Evidence": "re/automation/Acceptance/CatalogueOwnedAttach/RunTwentyEvidence.json"
  },
  {
    "Id": "A08-StartupRetryProfile",
    "Name": "Successful startup retry policy and reversible capture profile",
    "Agent": "T3 Code Codex /root gpt-6.1-sol high worktree t3-70ed16c8-242cba844b4e567a",
    "Runner": "OpenAI",
    "Area": "Infrastructure",
    "TestedRevision": "274b73ed27f94428e0dbd030f529f6a9e731c136",
    "ExternalResource": "No native resource used; later dedicated licensed Windows capture account and operator-owned drained window",
    "Exit": "Bounded implementation preparation has process and private upgrade evidence; current-head configured review and CI remain pending; live deployment and crash prevention are separate unclaimed stages",
    "Verification": "47 filesystem scenarios and 3 profile command refusals through 2 shared-suite wrappers; 2 ladder/memory probes; private upgrades and restoration from 3 predecessor builds",
    "Blocker": "CI reviewer process compatibility CheckPlanBudget input_complete=false; current-head configured review; independent Opus P1/P2 bundle review; dedicated capture account and operator-scheduled drained migration",
    "ScheduleBasis": "No deployment date assigned; operator holds no_canary and will schedule a drained window",
    "Details": "re/automation/Operations/CaptureGuard/Profiles/StartupProfile.md"
  }
]
```

The full-source process check requires both board reconstructions and compares
all generated receipts with their pinned Git objects. The stacked branch can
reconstruct an additional task view when the context reaches its byte budget.
The source limit, context limit and completeness checks still apply.
