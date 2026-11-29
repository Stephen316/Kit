# Independent RPC recovery accounting

The supervisor counts prior recorded RPC failures for the current job generation and fingerprint.
An unrelated runner failure or shutdown timeout does not consume the single RPC recovery allowance.
The existing total attempt budget still applies.

The A03 adapter reads historical attempt receipts in a fenced read transaction.
It verifies receipt identities and content hashes before inspecting recorded exit status 71.
History survives supervisor restarts and separate supervisor state directories.
Custom adapters must supply `CountRpcLoss(claim)` for this recovery policy.
Without that method, the supervisor rejects an RPC failure explicitly instead of assuming unused recovery credit.

The existing process scenario now includes runner failure followed by RPC loss, shutdown timeout followed by RPC loss, and repeated RPC loss.
The scenarios use the actual controller, supervisor, and owned child processes.
The process scenario passed on Python 3.14.7 using the pinned environment: one test passed in 21.83 seconds.
Command: `uv run --locked --extra dev --python 3.14 python -m pytest tests/Research/CaptureResilience/CaptureRecoveryTests.py -q`.
Black, whitespace checks, deterministic planning generation and planning freshness passed locally.
Remote PR CI and merge-group execution remain pending.
No native SOLIDWORKS run or CAD acceptance is claimed.

The bounded planning task is `CaptureRpcRecovery`, delivered through PR #381.

The first remote steering pass rejected the expanded fixture's declaration size.
Failure sequences now live in a focused `SelectMode` module.
The changed three-file steering check and Black check pass locally.
The same process scenario passed after the split: one test in 23.37 seconds on Python 3.14.7.

## Bounded task register

#### CaptureRpcRecovery

Status: active. Task `CaptureRpcRecovery` repairs PR #381 on `codex/capture-resilience`.
The original PR author is usehoplite. jdharcourt owns this bounded review repair.
Agent: T3 Code Codex session `d4a0abca-0c36-4016-86a6-6e5046edcfe1`, gpt-6.1-sol high. Runner: OpenAI.
Dependencies: A03 durable attempt receipts and A08 supervisor ownership. No native resource is reserved.
Scope: count recorded RPC failures separately from other retries, with the existing total attempt limit unchanged.
Exit: real-process unrelated-failure and repeated-RPC scenarios, current-head CI and configured approval.
Historical review head: `d7a7304c84b015e3c20e2ea336edfe508e2e713b`.
The implemented code at `6ace52426b895d550f4a10813e359e8734ddabfa` passed the recorded process scenario and all nonreview PR checks.
Current-head configured approval and merge-group acceptance remain pending.
Project access lacks project scopes. Native status, ownership and assignment synchronization remain pending.
Native SOLIDWORKS capture acceptance and the parent automation scope remain open.

The task originally appeared as an appendix to the shared automation register at revision `6ace52426b895d550f4a10813e359e8734ddabfa`.
This focused record retains that bounded scope without modifying the shared generator dependency.
The current bot preparation failed before model review because its encoded input exceeded the supported budget.
The recorded native report identifies mention `7256511379` and snapshot `7c7483299a8dea0f2614842778c64829534588f106c5efc2fe1f45706e4c9b75`.

## Review coverage limit

A local process replay used Git-derived patches and the proposed PR description at documentation revision `e7fc5e3789a7ceeacd6948bd69865b5dd00b8c1d`.
It is not a byte-identical replay of the hosted review request.
The trusted default collector returned 896,156 encoded bytes with incomplete coverage.
The proposed PR #409 collector returned 890,285 bytes with incomplete coverage.
Both verified the two large generated board files after the focused register move.
Other generated views still exceeded the available context space.
The focused record therefore improves coverage but does not establish automatic approval.
Current-head configured review remains an explicit blocker.

## Focused review preparation

The process scenario passed again on exact source revision `c5408dc7bf2b14ac0089bfef936a0fc3c44c3775`: one test in 18.94 seconds with Python 3.14.7.
All 69 remote PR checks passed on that revision, while native review remained COMMENTED, 3/5 and incomplete.
The eight omitted generated views and the missing caller context remained genuine approval blockers.

The follow-up preserves the trusted-base historical PR inventory byte-for-byte and retains the superseded full snapshot at `c5408dc7bf2b14ac0089bfef936a0fc3c44c3775`.
The [scoped forge observation](../../../../Planning/CaptureRepairObservation.json) records this task's live delivery, repair owner, checks and unfinished acceptance without restamping the broader inventory.
The [focused recovery guide](../../../../Tasks/SolidWorksCaptureRecovery.md) retains the bounded usage and limits while the shared research CLI guide stays unchanged from the trusted base.
See the [complete snapshot budget gotcha](../../../../Gotchas/Research/Planning/FocusedRepairGuides.md).
No source or test code changes in this documentation follow-up.
Context verification, current-head CI, native approval and merge-group acceptance remain pending.

Candidate `7b2eaa32d882a31885b3b7c8db6a914fd227c4a6` reduces the trusted collector's omissions to `Tasks.md` alone: 871,247 encoded bytes, still explicitly incomplete.
The description also supplies the full unchanged `ResourceOccupancy.py` and `StoreRead.py` contracts, with pinned Git identities.
An experiment using only PR #414's two eligibility modules with the unchanged trusted generator returns complete coverage in 871,613 bytes, including exact before/after reconstruction for `Tasks.md`.
The [process and context receipt](SolidWorksCaptureReviewContext.json) retains revisions, omissions, collector identities and limits.
This experiment is not deployed policy and does not establish native approval.
PR #414's approval, native queue acceptance and protected deployment therefore remain a review prerequisite; PR #381 is not a Git stack on that branch.

## Integration with the deployed review repairs

Integrated accepted main `78a22a3df6eafb54b6b2eba36e462bbec9e8f27c` without changing the RPC accounting implementation or recovery assertions. The real controller and supervisor process scenario passed in 27.86 seconds on Python 3.14.7. Planning views were regenerated and the locked freshness check passed. Fresh remote CI, review and native queue acceptance remain pending. This evidence does not claim Windows COM or native CAD acceptance.
