# Durable investigator progress and objective admission

## Behavior

Checked controller upgrades retain every reachable archived configuration scope.
Completed tool receipts are reconstructed from the existing ledger without moving or rewriting charges.
`Progress.json` indexes distinct actions and results, with receipt counts and explicit omissions.
The model can request four retained receipts per `progress_history` page.
Large results have structured projections, original digests and explicit truncation flags.
The original records remain in their original scopes.

Source applicability requires matching source bytes.
Evidence applicability requires matching catalogue descriptors, decoder and evidence code, native pins and recorded owned-capture state.
Loader applicability requires the same operator binding.
Historical availability statements and proposals require current validation.
Matching input identity does not qualify a correlation, decoder proposal or CAD output.
Applicable prior actions contribute to the existing repetition limit.
Upgrades do not erase old decisions or authorize additional calls.

## Operator objective admission

Prepare a separate private profile with the checked `controller_revision` and proposed `objective`.
Keep the directory, ledger, native executor, evidence and authorization unchanged.
Compute `Investigator.Storage.digest` over this exact object:

```json
{
  "previous_configuration_sha256": "EXACT_SAVED_CONFIGURATION_DIGEST",
  "controller_revision": "EXACT_CHECKED_NEW_REVISION",
  "objective": "EXACT_NEW_OBJECTIVE"
}
```

Use the digest with `run --upgrade-from OLD_REVISION --admit-objective DIGEST`.
Existing ancestry and unchanged-decoder checks still apply.
The digest authorizes only this additional objective change.
Loader admissions still require their separate exact digests.
No model tool can change the objective.
Rejected admission saves no new manifest, status, progress index, upgrade archive or charge.
The operator must verify the selected revision before running the command.
Admission does not establish that remote CI passed.

## Checkout materialization

New proposal worktrees use command-scoped `core.longpaths=true`.
Their sparse patterns exclude asset directory names that the source broker already denies, including `Acceptance`.
The Git revision still identifies the complete repository tree.
`Checkout.json` records the revision, branch and actual sparse patterns after successful materialization.
Startup checks every materialized index entry before a model decision.
Missing files or failed Git commands stop startup without reserving another call.
Existing worktrees and user changes remain intact for local inspection.
The controller does not repair or remove an incomplete worktree automatically.

## Verification and limits

The registered lifecycle process case exercises the real CLI and Git processes with independently authored fixtures.
It covers ten upgrades, history beyond twelve decisions, accepted and rejected objective migration, old private history rejection and long-path asset exclusion.
It also checks retained charge bytes, history paging, repetition stopping and incomplete-checkout refusal.
The registered selection passed at `9f45286046edaf41cac342b905f046ee28a5d56f` through the existing planner, shard and completeness report.
Three process tests passed in 352.34 seconds; the existing POSIX-only transport case was skipped on Windows.
The extended fixture preserved 60 completed receipts across ten upgrades, exercised seven rejected admissions and checked both first and omitted tail pages.
It verified accepted admission, obsolete source labels, bounded structured projections, repeat stopping, real Git failure and partial-checkout refusal.
Retained-loader and inventory process regressions also passed.
The [sanitized proof](../../../../re/automation/Investigator/LifecycleAcceptance.json) binds the tested revision and report digests.

The Windows legacy reproduction measured sparse-checkout exit 0 despite a long-path error, followed by checkout exit 128.
The existing Git helper already rejected nonzero exits.
The repair additionally checks reused worktrees, where directory existence previously bypassed materialization.
This measurement does not establish every command status from the original campaign's first attempt.
Early suite attempts encountered an inaccessible existing pytest directory and correctly refused private fixtures beneath a Git checkout.
The passing run used a fresh external temporary directory; those earlier failures remain recorded locally.

A read-only projection recovered 41 receipts across five real scopes and 30 distinct results, without index omissions.
All 174 existing charge records, the original manifest and original status remained byte-identical.
No live model, analyzer or CAD call was made.
This controller repair changes no SDK or native semantics and establishes no CAD acceptance.
Current-head CI, configured approval and merge-group acceptance remain separate gates.

Independent P1/P2 review found two restoration gaps. Restored action fingerprints now use the effective catalogue count after owned native evidence imports, matching live execution. Unchanged native capability inputs and source retain their failure/repetition evidence. A restored failure streak stops before another provider reservation; a demonstrated host/configuration/source change invalidates that capability history. New real CLI regressions use authenticated capture artifacts and preseeded decisions, with no native or model calls.

Full-candidate regression also exposed global sparse exclusions matching capitalized Data and Corpus documentation on Windows. Exclusions now target known research artifact roots; required SDK and documentation files remain materialized and checked. Failed setup artifacts were retained before a fresh regression output was selected.

Parent review corrections were verified at `936402b9abddbd9758fa94f1ce446db083639c13`: three process cases passed and one existing POSIX-only case skipped. The new imported-progress case initially failed because the task research checkout lacked its retained fixture; after add-only fixture materialization, that case passed through the same planner and completeness report in 61.61 seconds. Earlier failures remain retained. Both imported-evidence repetition and unchanged-capability stop guards passed without model or native launches. This is local process evidence, not hosted CI, configured approval or CAD acceptance.
